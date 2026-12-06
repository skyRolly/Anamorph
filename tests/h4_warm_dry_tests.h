#pragma once

namespace h4_warm_dry_tests
{
using Engine = anamorph::AnamorphEngine;
using Params = anamorph::EngineParameters;
using Band = anamorph::MultibandWidth;
using Factor = anamorph::OversampleFactor;

// Access is confined to this test. Inject a fault into a single dry filter
// without generating extreme Wet audio or disturbing either input history.
template<class Tag, auto Ptr> struct Access { friend auto get (Tag) { return Ptr; } };
struct Multiband { friend auto get (Multiband); };
struct Banks { friend auto get (Banks); };
struct DryState { friend auto get (DryState); };
struct RawRing { friend auto get (RawRing); };
struct CleanRing { friend auto get (CleanRing); };
struct AlignRing { friend auto get (AlignRing); };
struct RingWrite { friend auto get (RingWrite); };
struct MatchRef { friend auto get (MatchRef); };
template struct Access<Multiband, &Engine::multiband>;
template struct Access<Banks, &Band::bank>;
template struct Access<DryState, &anamorph::LR4Xover::s1>;
template struct Access<RawRing, &Engine::bypassDelayBuffer>;
template struct Access<CleanRing, &Engine::dryDelayBuffer>;
template struct Access<AlignRing, &Engine::dryAlignDelayBuffer>;
template struct Access<RingWrite, &Engine::dryDelayWrite>;
template struct Access<MatchRef, &Engine::loudnessRefScratch>;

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
                            error = std::max (error, std::abs (actual.getSample (c, i) - expected));
                            if (juce::exactlyEqual (settings.mix, 1.f) && seconds < .25)
                                matchError = std::max (matchError, std::abs (clean
                                    - (subject.get()->*get (MatchRef{})).getSample (c, i)));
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
            auto& bank = (subject.get()->*get (Multiband{})).*get (Banks{});
            (bank[0].dx[0].*get (DryState{}))[lane] = std::numeric_limits<float>::infinity();
            const int entry = subject.get()->*get (RingWrite{});
            tick();
            bool wetExact = true;
            for (int c = 0; c < 2; ++c)
                wetExact &= std::memcmp (a.getReadPointer (c), b.getReadPointer (c), sizeof (float) * block) == 0;
            const auto& aligned = subject.get()->*get (AlignRing{});
            const auto& clean = subject.get()->*get (CleanRing{});
            for (auto member : { get (RawRing{}), get (CleanRing{}) })
            {
                const auto& source = subject.get()->*member;
                const auto& expected = control.get()->*member;
                for (int c = 0; c < 2; ++c)
                    check (std::memcmp (source.getReadPointer (c), expected.getReadPointer (c),
                               sizeof (float) * static_cast<size_t> (source.getNumSamples())) == 0,
                           "H4: independently valid raw and conditioned rings are unchanged");
            }
            check (wetExact, "H4: a Dry-only fault preserves exact full-wet audio");
            check (std::isfinite ((bank[0].dx[0].*get (DryState{}))[lane]), "H4: hidden invalid Dry state is repaired");
            check (juce::exactlyEqual (aligned.getSample (lane, entry), clean.getSample (lane, entry)),
                   "H4: first lost reconstruction writes clean Dry at the same ring index");
            const auto& peer = control.get()->*get (AlignRing{});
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
                const int write = subject.get()->*get (RingWrite {});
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

static void test()
{
    std::puts ("H4: warm Dry phase and lane-specific finite recovery");
    juce::ScopedNoDenormals noDenormals;
    compareWarmBank();
    isolateDryFault();
}
}
