#pragma once

namespace anamorph
{
// Inject a fault into one Dry section without touching Wet or input history.
struct WarmDryTestAccess
{
    static float& dryState (AnamorphEngine& engine, int lane) { return engine.multiband.bank[0].dx[0].s1[lane]; }
    static int writeIndex (const AnamorphEngine& engine) { return engine.dryDelayWrite; }
    static const juce::AudioBuffer<float>& raw (const AnamorphEngine& engine) { return engine.bypassDelayBuffer; }
    static const juce::AudioBuffer<float>& clean (const AnamorphEngine& engine) { return engine.dryDelayBuffer; }
    static const juce::AudioBuffer<float>& aligned (const AnamorphEngine& engine) { return engine.dryAlignDelayBuffer; }
    static const juce::AudioBuffer<float>& match (const AnamorphEngine& engine) { return engine.loudnessRefScratch; }
    static float blend (float from, float to, float weight) { return AnamorphEngine::blendDryWetSample (from, to, weight); }
    static void setHistory (AnamorphEngine& engine, int slot, float cleanValue, float alignedValue)
    {
        engine.dryDelayBuffer.setSample (0, slot, cleanValue);
        engine.dryAlignDelayBuffer.setSample (0, slot, alignedValue);
    }
    static juce::SmoothedValue<float> mix (const AnamorphEngine& engine) { return engine.mixSmooth; }
    static float& activeDryState (MultibandWidth& bank, int lane) { return bank.bank[bank.active].dx[0].s1[lane]; }
    static int activeBank (const MultibandWidth& bank) { return bank.active; }
    static int dryRecovery (const MultibandWidth& bank, int lane) { return bank.dryRecoveryRemaining[lane]; }
};
}

namespace h4_warm_dry_tests
{
using Engine = anamorph::AnamorphEngine;
using Params = anamorph::EngineParameters;
using Band = anamorph::MultibandWidth;
using Factor = anamorph::OversampleFactor;
using Access = anamorph::WarmDryTestAccess;

static float finiteError (float actual, float expected)
{
    const float error = std::abs (actual - expected);
    return std::isfinite (error) ? error : std::numeric_limits<float>::infinity();
}

static void compareWarmBank()
{
    constexpr int maxBlock = 128, ringSize = 256;
    for (double rate : { 44100., 48000., 96000., 192000. })
        for (auto factor : { Factor::Off, Factor::x2, Factor::x4, Factor::x8 })
            for (int bands : { 2, 3, 4 })
            {
                Params p;
                p.mbEnable = true;
                p.mbBands = bands;
                p.mbFreqLow = bands == 3 ? 50.f : 20.f;
                p.mbFreqMid = 800.f;
                p.mbFreqHigh = 3500.f;
                p.oversample = factor;
                if (factor != Factor::Off)
                    p.driveDb = 6.f;
                if (bands == 4)
                    p.mbWidthLow = .4f;

                auto subject = std::make_unique<Engine>();
                auto wet = std::make_unique<Engine>();
                for (auto* engine : { subject.get(), wet.get() })
                {
                    engine->primeParameters (p);
                    engine->prepare (rate, maxBlock);
                }
                const int latency = subject->getLatencySamples();
                check (latency == wet->getLatencySamples() && latency < ringSize,
                       "H4: same reported latency for warm reference");

                // A separate bank is fed from sample zero, irrespective of Mix.
                Band reference;
                reference.prepare (rate, maxBlock);
                reference.setBandCount (bands);
                reference.setCrossovers (p.mbFreqLow, p.mbFreqMid, p.mbFreqHigh);
                reference.reset();
                juce::SmoothedValue<float> mix (1.f);
                mix.reset (rate, .02);

                juce::AudioBuffer<float> input (2, maxBlock), actual (2, maxBlock), wetAudio (2, maxBlock);
                juce::AudioBuffer<float> discard (2, maxBlock), phase (2, maxBlock);
                float cleanHistory[2][ringSize] {}, alignedHistory[2][ringSize] {};
                int t = 0, block = 0;
                float parkedError = 0.f, reentryError = 0.f, matchError = 0.f;
                while (t < static_cast<int> (.57 * rate))
                {
                    constexpr int lengths[] { 128, 91, 31, 67 };
                    const int n = bands == 2 ? maxBlock : lengths[block++ % 4];
                    for (auto* buffer : { &input, &actual, &wetAudio, &discard, &phase })
                        buffer->setSize (2, n, false, false, true);
                    for (int i = 0; i < n; ++i)
                    {
                        const auto theta = juce::MathConstants<double>::twoPi * p.mbFreqLow * (t + i) / rate;
                        const auto value = static_cast<float> (.45 * std::sin (theta));
                        input.setSample (0, i, value);
                        input.setSample (1, i, bands == 2 ? value : -.37f * value);
                    }
                    for (auto* buffer : { &actual, &wetAudio, &discard })
                        for (int c = 0; c < 2; ++c)
                            buffer->copyFrom (c, 0, input, c, 0, n);

                    const auto seconds = t / rate;
                    auto settings = p;
                    settings.mix = (seconds >= .25 && seconds < .38) || seconds >= .46 ? .5f : 1.f;
                    subject->setParameters (settings);
                    mix.setTargetValue (settings.mix);
                    subject->process (actual);
                    wet->process (wetAudio);
                    reference.processBlock (discard.getWritePointer (0), discard.getWritePointer (1), n,
                        input.getReadPointer (0), input.getReadPointer (1),
                        phase.getWritePointer (0), phase.getWritePointer (1));

                    for (int i = 0; i < n; ++i)
                    {
                        const float m = mix.getNextValue();
                        const int write = (t + i) % ringSize;
                        const int read = (write + ringSize - latency) % ringSize;
                        for (int c = 0; c < 2; ++c)
                        {
                            cleanHistory[c][write] = input.getSample (c, i);
                            alignedHistory[c][write] = phase.getSample (c, i);
                            const float clean = cleanHistory[c][read];
                            const float aligned = clean + (alignedHistory[c][read] - clean);
                            const float w = wetAudio.getSample (c, i);
                            const bool full = juce::exactlyEqual (m, 1.f);
                            const float expected = full ? w : aligned + m * (w - aligned);
                            auto& error = full ? parkedError : reentryError;
                            error = std::max (error, finiteError (actual.getSample (c, i), expected));
                            if (juce::exactlyEqual (settings.mix, 1.f) && seconds < .25)
                                matchError = std::max (matchError, finiteError (clean, Access::match (*subject).getSample (c, i)));
                        }
                    }
                    t += n;
                }
                std::printf ("  H4 %.0f Hz OS %d bands %d: full-wet %g re-entry %g clean reference %g\n",
                             rate, 1 << static_cast<int> (factor), bands,
                             double (parkedError), double (reentryError), double (matchError));
                check (parkedError <= 2.f * std::numeric_limits<float>::epsilon(),
                       "H4: valid full-wet trajectory matches the uninterrupted Wet control");
                check (reentryError <= 16.f * std::numeric_limits<float>::epsilon(),
                       "H4: repeated Mix re-entry matches continuously warm Dry");
                check (juce::exactlyEqual (matchError, 0.f), "H4: parked Measure follows latency-aligned clean Dry");
            }
}

static void isolateDryFault()
{
    constexpr int block = 128;
    for (auto factor : { Factor::Off, Factor::x4 })
        for (int lane : { 0, 1 })
        {
            Params p;
            p.mbEnable = true;
            p.mbBands = 2;
            p.mbFreqLow = 50.f;
            p.oversample = factor;
            if (factor != Factor::Off)
                p.driveDb = 6.f;
            auto subject = std::make_unique<Engine>();
            auto control = std::make_unique<Engine>();
            for (auto* engine : { subject.get(), control.get() })
            {
                engine->primeParameters (p);
                engine->prepare (48000., block);
            }
            juce::AudioBuffer<float> a (2, block), b (2, block);
            const auto tick = [&] {
                for (int c = 0; c < 2; ++c)
                    for (int i = 0; i < block; ++i)
                    {
                        const float value = c == 0 ? .25f : -.125f;
                        a.setSample (c, i, value);
                        b.setSample (c, i, value);
                    }
                subject->process (a);
                control->process (b);
            };
            for (int i = 0; i < 12; ++i)
                tick();
            Access::dryState (*subject, lane) = std::numeric_limits<float>::infinity();
            const int entry = Access::writeIndex (*subject);
            tick();
            bool wetExact = true;
            for (int c = 0; c < 2; ++c)
                wetExact &= std::memcmp (a.getReadPointer (c), b.getReadPointer (c), sizeof (float) * block) == 0;
            const auto& aligned = Access::aligned (*subject);
            const auto& clean = Access::clean (*subject);
            for (auto read : { &Access::raw, &Access::clean })
            {
                const auto& source = read (*subject);
                const auto& expected = read (*control);
                for (int c = 0; c < 2; ++c)
                    check (std::memcmp (source.getReadPointer (c), expected.getReadPointer (c),
                               sizeof (float) * static_cast<size_t> (source.getNumSamples())) == 0,
                           "H4: independently valid raw and conditioned rings are unchanged");
            }
            check (wetExact, "H4: a Dry-only fault preserves exact full-wet audio");
            check (std::isfinite (Access::dryState (*subject, lane)), "H4: hidden invalid Dry state is repaired");
            check (juce::exactlyEqual (aligned.getSample (lane, entry), clean.getSample (lane, entry)),
                   "H4: first lost reconstruction writes clean Dry at the same ring index");
            const auto& peer = Access::aligned (*control);
            check (std::memcmp (aligned.getReadPointer (1 - lane), peer.getReadPointer (1 - lane),
                       sizeof (float) * static_cast<size_t> (aligned.getNumSamples())) == 0,
                   "H4: valid opposite aligned history remains exact");
            p.mix = .5f;
            subject->setParameters (p);
            control->setParameters (p);
            Band rebuilt;
            rebuilt.prepare (48000., block);
            rebuilt.setBandCount (2);
            rebuilt.setCrossovers (p.mbFreqLow, p.mbFreqMid, p.mbFreqHigh);
            rebuilt.reset();
            float inL[block], inR[block], dryL[block], dryR[block], wetL[block], wetR[block];
            std::fill_n (inL, block, .25f);
            std::fill_n (inR, block, -.125f);
            constexpr int recoverySamples = 576;
            bool boundedRecovery = true;
            for (int k = 0; k < 12; ++k)
            {
                const int write = Access::writeIndex (*subject);
                tick();
                std::copy_n (inL, block, wetL);
                std::copy_n (inR, block, wetR);
                rebuilt.processBlock (wetL, wetR, block, inL, inR, dryL, dryR);
                for (int i = 0; i < block; ++i)
                {
                    const int slot = (write + i) % aligned.getNumSamples();
                    const int remaining = std::max (0, recoverySamples - (k * block + i + 1));
                    const double weight = double (remaining) / recoverySamples;
                    const float recovered = lane == 0 ? dryL[i] : dryR[i];
                    const float expected = static_cast<float> (weight * clean.getSample (lane, slot)
                                                               + (1.0 - weight) * recovered);
                    boundedRecovery &= std::abs (aligned.getSample (lane, slot) - expected) < 2.0e-7f;
                }
            }
            check (boundedRecovery, "H4: clean fallback rejoins the repaired lane in exactly 12 ms");
            check (std::isfinite (a.getSample (lane, block - 1)), "H4: partial Mix consumes finite recovered audio");
            check (std::memcmp (a.getReadPointer (1 - lane), b.getReadPointer (1 - lane), sizeof (float) * block) == 0,
                   "H4: re-entry does not reset the opposite lane");
        }
}

static void consumeDryHistory()
{
    const auto maximum = std::numeric_limits<float>::max();
    for (const float cleanValue : { maximum, -maximum })
    {
        const auto alignedValue = -cleanValue;
        for (const float weight : { 0.f, .125f, .5f, .875f, 1.f })
        {
            const auto expected = static_cast<float> ((1.L - weight) * cleanValue + weight * static_cast<long double> (alignedValue));
            check (juce::exactlyEqual (Access::blend (cleanValue, alignedValue, weight), expected),
                   "H4: exceptional finite blend matches independent wide reference");
        }
        for (const float weight : { 0.f, .125f, 1.f })
            check (juce::exactlyEqual (Access::blend (3.1f, -.2f, weight), 3.1f + weight * (-.2f - 3.1f)),
                   "H4: ordinary finite endpoints and interior retain historical float rounding");
    }
    check (std::isnan (Access::blend (.25f, std::numeric_limits<float>::quiet_NaN(), 0.f)),
           "H4: genuine invalid Wet remains visible to its owner");

    for (const bool ramp : { false, true })
        for (const bool badSlot : { false, true })
            for (const float polarity : { -1.f, 1.f })
            {
                Params p;
                p.mbEnable = true;
                p.mbBands = 2;
                p.mbFreqLow = 1000.f;
                p.mix = ramp ? 1.f : .5f;
                p.oversample = Factor::x4;
                p.driveDb = 3.f;
                auto subject = std::make_unique<Engine>();
                subject->primeParameters (p);
                subject->prepare (48000., 64);
                juce::AudioBuffer<float> input (2, 1);
                for (int i = 0; i < 16; ++i)
                {
                    input.clear();
                    subject->process (input);
                }
                const auto latency = subject->getLatencySamples();
                const auto& ring = Access::aligned (*subject);
                const int size = ring.getNumSamples();
                const int slot = (Access::writeIndex (*subject) + size - latency) % size;
                const int otherSlot = (slot + size - 1) % size;
                check (latency > 0, "H4: witness reads a preceding delay-history sample");
                const float clean = polarity * maximum * .75f;
                const float align = badSlot ? std::numeric_limits<float>::quiet_NaN() : -clean;
                Access::setHistory (*subject, slot, clean, align);
                Access::setHistory (*subject, otherSlot, .25f, -.125f);
                if (ramp)
                {
                    p.mix = .5f;
                    subject->setParameters (p);
                }
                input.clear();
                subject->process (input);
                const float expectedDry = badSlot ? clean : align;
                const float expected = expectedDry + Access::mix (*subject).getCurrentValue() * -expectedDry;
                check (juce::exactlyEqual (input.getSample (0, 0), expected),
                       "H4: Mix consumes the finite delayed Dry sample in settled and smoothing paths");
                check (juce::exactlyEqual (input.getSample (1, 0), 0.f),
                       "H4: delay repair preserves the opposite lane");
                check (juce::exactlyEqual (ring.getSample (0, slot), expectedDry)
                       && juce::exactlyEqual (ring.getSample (0, otherSlot), -.125f)
                       && juce::exactlyEqual (Access::clean (*subject).getSample (0, slot), clean),
                       "H4: only an isolated invalid aligned slot is replaced");
            }
}

static void recoverAcrossBankRetirement()
{
    Band affected, control;
    for (auto* bank : { &affected, &control })
    {
        bank->prepare (48000., 128);
        bank->setBandCount (2);
        bank->setCrossovers (50.f, 4000.f, 8000.f);
        bank->reset();
    }
    const auto process = [] (Band& bank, int samples) {
        std::array<float, 128> inL {}, inR {}, wetL {}, wetR {}, dryL {}, dryR {};
        inL.fill (.25f);
        inR.fill (-.125f);
        wetL = inL;
        wetR = inR;
        bank.processBlock (wetL.data(), wetR.data(), samples, inL.data(), inR.data(), dryL.data(), dryR.data());
        return std::array { dryL, dryR, wetL, wetR };
    };
    for (auto* bank : { &affected, &control })
    {
        process (*bank, 128);
        bank->setCrossovers (1500.f, 4000.f, 8000.f);
        for (int i = 0; i < 5; ++i) process (*bank, 112);
    }
    const int outgoing = Access::activeBank (affected);
    Access::activeDryState (affected, 0) = std::numeric_limits<float>::infinity();
    const auto a = process (affected, 128);
    const auto ref = process (control, 128);
    check (Access::activeBank (affected) != outgoing, "H4: cutoff fade retires the faulted bank inside this block");
    bool bounded = true;
    for (int i = 0; i < 128; ++i)
    {
        constexpr int lastFaultWithinBlock = 15;
        const double clean = i <= lastFaultWithinBlock ? 1. : 1. - double (i - lastFaultWithinBlock) / 576.;
        const auto expected = static_cast<float> (clean * .25 + (1. - clean) * ref[0][static_cast<size_t> (i)]);
        bounded &= std::abs (a[0][static_cast<size_t> (i)] - expected) < 2e-7f;
    }
    check (bounded, "H4: every consumed sample uses the matching fallback and bounded recovery");
    check (a[1] == ref[1] && a[2] == ref[2] && a[3] == ref[3],
           "H4: the surviving Wet and opposite Dry trajectories remain bit-exact");
    const int remaining = Access::dryRecovery (affected, 0);
    for (auto* bank : { &affected, &control }) bank->setCrossovers (30.f, 4000.f, 8000.f);
    const auto next = process (affected, 128);
    const auto nextRef = process (control, 128);
    check (std::all_of (next[0].begin(), next[0].end(), [] (float x) { return std::isfinite (x); })
           && next[1] == nextRef[1] && Access::dryRecovery (affected, 0) == remaining - 128,
           "H4: a repeated bank switch preserves recovery and cannot reactivate retired invalid state");
}

static void test()
{
    std::puts ("H4: warm Dry phase and lane-specific finite recovery");
    juce::ScopedNoDenormals noDenormals;
    const auto nan = std::numeric_limits<float>::quiet_NaN();
    const auto inf = std::numeric_limits<float>::infinity();
    check (std::isinf (finiteError (nan, .25f)) && std::isinf (finiteError (.25f, nan))
           && std::isinf (finiteError (inf, inf)), "H4: nonfinite subject or reference cannot disappear in a peak reduction");
    compareWarmBank();
    isolateDryFault();
    consumeDryHistory();
    recoverAcrossBankRetirement();
}
}
