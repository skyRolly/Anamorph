#pragma once
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <limits>
#include <numbers>

namespace anamorph
{
struct WetRecoveryTestAccess
{
    static bool isFading (const MultibandWidth& mb) { return mb.fading; }
    static LR4Xover& leaf (MultibandWidth& mb, bool incoming, int index, bool split)
    {
        auto& bank = mb.bank[incoming ? 1 - mb.active : mb.active];
        return split ? bank.x[index] : bank.ax[index];
    }
    static std::array<float, 4> state (const LR4Xover& leaf, int ch)
    {
        return { leaf.s1[ch], leaf.s2[ch], leaf.s3[ch], leaf.s4[ch] };
    }
    static void setSecondSection (LR4Xover& leaf, int ch, float value) { leaf.s4[ch] = value; }
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    static void loseFirstSection (LR4Xover& leaf, int ch) { leaf.s2[ch] = std::numeric_limits<float>::infinity(); }
    static LR4Xover& dryLeaf (MultibandWidth& mb) { return mb.bank[mb.active].dx[0]; }
    static LR4Xover& monitorLeaf (SoloMonitor& monitor) { return monitor.bank[monitor.active].x[0]; }
    static void loseWetBank (MultibandWidth& mb, bool incoming)
    {
        auto& bank = mb.bank[incoming ? 1 - mb.active : mb.active];
        bank.f[0] = bank.latched[0] = bank.x[0].cutoffFrequency = bank.x[0].g
            = std::numeric_limits<float>::quiet_NaN();
    }
#endif
};
}

namespace n2_mix_endpoint_tests
{
using Engine = anamorph::AnamorphEngine;
// Explicit return types match the portable access helper in the existing
// Multiband endpoint regression (MSVC cannot use an undeduced friend `auto`).
struct Mix { using type = juce::SmoothedValue<float> Engine::*; friend type member(Mix); };
struct Dry { using type = juce::AudioBuffer<float> Engine::*; friend type member(Dry); };
struct Write { using type = int Engine::*; friend type member(Write); };
struct OS { using type = bool Engine::*; friend type member(OS); };
struct DuckPhase { using type = float Engine::*; friend type member (DuckPhase); };
struct InputSilent { using type = bool Engine::*; friend type member(InputSilent); };
struct AppliedMatch { using type = juce::SmoothedValue<float> Engine::*; friend type member(AppliedMatch); };
struct CurrentOversampler
{
    using type = anamorph::LaneOversampling* (Engine::*)() noexcept;
    friend type member(CurrentOversampler);
};
using Chorus = anamorph::ChorusEngine;
struct Modulation { using type = Chorus Engine::*; friend type member (Modulation); };
struct Matcher { using type = anamorph::LoudnessMatch Engine::*; friend type member (Matcher); };
struct DryEnergy { using type = double anamorph::LoudnessMatch::*; friend type member (DryEnergy); };
struct WetEnergy { using type = double anamorph::LoudnessMatch::*; friend type member (WetEnergy); };
struct BetweenSlicesObserver
{
    using Callback = void (*) (const Engine&, void*) noexcept;
    using type = Callback Engine::*;
    friend type member (BetweenSlicesObserver);
};
struct BetweenSlicesContext
{
    using type = void* Engine::*;
    friend type member (BetweenSlicesContext);
};
struct LeftDelay { using type = std::vector<float> Chorus::*; friend type member (LeftDelay); };
struct RightDelay { using type = std::vector<float> Chorus::*; friend type member (RightDelay); };
struct LeftCursor { using type = int Chorus::*; friend type member (LeftCursor); };
struct RightCursor { using type = int Chorus::*; friend type member (RightCursor); };
struct DelayMask { using type = int Chorus::*; friend type member (DelayMask); };
struct ChorusBase { using type = double Chorus::*; friend type member (ChorusBase); };
template<class Tag, typename Tag::type Ptr> struct Access { friend typename Tag::type member(Tag) { return Ptr; } };
template struct Access<Mix, &Engine::mixSmooth>;
template struct Access<Dry, &Engine::dryDelayBuffer>;
template struct Access<Write, &Engine::dryDelayWrite>;
template struct Access<OS, &Engine::osRunning>;
template struct Access<DuckPhase, &Engine::switchPhase>;
template struct Access<InputSilent, &Engine::prevInputSilent>;
template struct Access<AppliedMatch, &Engine::matchGainSmooth>;
template struct Access<CurrentOversampler, &Engine::currentOversampler>;
template struct Access<Modulation, &Engine::chorus>;
template struct Access<Matcher, &Engine::loudness>;
template struct Access<DryEnergy, &anamorph::LoudnessMatch::meanSqDry>;
template struct Access<WetEnergy, &anamorph::LoudnessMatch::meanSqWet>;
template struct Access<BetweenSlicesObserver, &Engine::testBetweenSlices>;
template struct Access<BetweenSlicesContext, &Engine::testBetweenSlicesContext>;
template struct Access<LeftDelay, &Chorus::bufL>;
template struct Access<RightDelay, &Chorus::bufR>;
template struct Access<LeftCursor, &Chorus::writeL>;
template struct Access<RightCursor, &Chorus::writeR>;
template struct Access<DelayMask, &Chorus::bufMask>;
template struct Access<ChorusBase, &Chorus::chorusBase>;

static bool bits(float a,float b) { return std::memcmp(&a,&b,sizeof a)==0; }
static uint32_t randomState=0x81c31ab5u;
static float next()
{
    randomState=randomState*1664525u+1013904223u;
    return static_cast<float>(static_cast<int32_t>(randomState>>8)-8388608)*(1.0f/8388608.0f);
}

static void test()
{
    std::printf("N2-06: exact finite Mix=1 wet endpoint\n");
    juce::ScopedNoDenormals noDenormals;
    randomState=0x81c31ab5u;
    int endpointBad=0,interiorBad=0,legacyDifferent=0;
    for(float mix:{0.0f,0.125f,0.5f,0.875f,1.0f})
    {
        anamorph::EngineParameters p;p.algorithm=anamorph::Algorithm::Haas;p.algoAmount=0.0f;
        p.width=0.0f;p.mix=mix;p.mbEnable=false;p.autoGainMatch=false;
        auto engine=std::make_unique<Engine>();engine->primeParameters(p);engine->prepare(48000,128);
        juce::AudioBuffer<float> audio(2,128);
        for(int block=0;block<16;++block)
        {
            float expected[2][128],old[2][128];
            for(int i=0;i<128;++i)
            {
                const float l=next(),r=-l+std::ldexp(next(),-((block+i)%18));
                const float wet=(l+r)*0.5f,input[]={l,r};
                for(int ch=0;ch<2;++ch)
                {
                    old[ch][i]=input[ch]+mix*(wet-input[ch]);
                    expected[ch][i]=juce::exactlyEqual(mix,1.0f)?wet:old[ch][i];
                    audio.setSample(ch,i,input[ch]);
                }
            }
            engine->process(audio);
            for(int ch=0;ch<2;++ch)for(int i=0;i<128;++i)
            {
                if(juce::exactlyEqual(mix,1.0f))
                {
                    endpointBad+=!bits(audio.getSample(ch,i),expected[ch][i]);
                    legacyDifferent+=!bits(old[ch][i],expected[ch][i]);
                }
                else interiorBad+=!bits(audio.getSample(ch,i),expected[ch][i]);
            }
        }
    }
    check(legacyDifferent>0,"N2-06 premise: finite actual-engine inputs discriminate the old Mix=1 expression");
    check(endpointBad==0,"N2-06: settled production Mix=1 selects finite wet bits");
    check(interiorBad==0,"N2-06: settled non-endpoint Mix retains historical float arithmetic");

    anamorph::EngineParameters extremeP;extremeP.algorithm=anamorph::Algorithm::Haas;
    extremeP.algoAmount=0.0f;extremeP.width=0.0f;extremeP.mix=1.0f;extremeP.mbEnable=false;
    auto extreme=std::make_unique<Engine>();extreme->primeParameters(extremeP);extreme->prepare(48000,64);
    juce::AudioBuffer<float> extremeAudio(2,64);
    for(int i=0;i<64;++i){extremeAudio.setSample(0,i,1.0e8f);extremeAudio.setSample(1,i,-1.0e8f+8.0f);}
    extreme->process(extremeAudio);
    check(bits(extremeAudio.getSample(0,63),4.0f)&&bits(extremeAudio.getSample(1,63),4.0f),
          "N2-06: finite extreme cancellation witness preserves actual wet on both channels");

    anamorph::EngineParameters p;p.algorithm=anamorph::Algorithm::Haas;p.algoAmount=0.0f;
    p.width=0.0f;p.mix=.25f;p.mbEnable=false;p.autoGainMatch=false;
    auto engine=std::make_unique<Engine>();engine->primeParameters(p);engine->prepare(48000,127);
    p.mix=1.0f;engine->setParameters(p);auto clock=engine.get()->*member(Mix{});
    juce::AudioBuffer<float> audio(2,127);int rampBad=0,clockBad=0,terminalInside=0;
    for(int block=0;block<12;++block)
    {
        float expected[2][127];
        for(int i=0;i<127;++i)
        {
            const float l=next(),r=-l+std::ldexp(next(),-((block+i)%18));
            const float wet=(l+r)*.5f,previous=clock.getCurrentValue(),m=clock.getNextValue(),input[]={l,r};
            terminalInside+=i>0&&i<126&&!juce::exactlyEqual(previous,1.0f)&&juce::exactlyEqual(m,1.0f);
            for(int ch=0;ch<2;++ch)
            {
                expected[ch][i]=juce::exactlyEqual(m,1.0f)?wet:input[ch]+m*(wet-input[ch]);
                audio.setSample(ch,i,input[ch]);
            }
        }
        engine->process(audio);
        for(int ch=0;ch<2;++ch)for(int i=0;i<127;++i)rampBad+=!bits(audio.getSample(ch,i),expected[ch][i]);
        clockBad+=!bits(clock.getCurrentValue(),(engine.get()->*member(Mix{})).getCurrentValue());
    }
    check(terminalInside>0,"N2-06 premise: Mix reaches exact one within a processing block");
    check(rampBad==0,"N2-06: smoothing path selects finite wet and preserves interior arithmetic");
    check(clockBad==0,"N2-06: Mix smoother advances exactly once per sample");

    // Keep the old self-heal observable when a stale dry ring read is invalid.
    // The selected x4 factor supplies real latency via the stand-in; no wrap
    // is claimed in this case.
    p.width=1.0f;p.mix=1.0f;p.oversample=anamorph::OversampleFactor::x4;
    auto poison=std::make_unique<Engine>();poison->primeParameters(p);poison->prepare(48000,64);
    juce::AudioBuffer<float> delayed(2,64);
    for(int block=0;block<12;++block)
    {
        for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,.25f);
        poison->process(delayed);
    }
    const int latency=poison->getLatencySamples();auto& dry=poison.get()->*member(Dry{});
    int read=(poison.get()->*member(Write{}))-latency;if(read<0)read+=dry.getNumSamples();
    check(latency>0&&!(poison.get()->*member(OS{})),"N2-06 premise: selected-latency stand-in actually executes");
    dry.setSample(0,read,std::numeric_limits<float>::quiet_NaN());delayed.setSize(2,1);
    delayed.setSample(0,0,.25f);delayed.setSample(1,0,.25f);poison->process(delayed);
    check(bits(delayed.getSample(0,0),0.0f)&&bits(delayed.getSample(1,0),.25f),
          "N2-06: invalid dry reaches the existing self-heal without muting the valid opposite sample");
    delayed.setSize(2,64);for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,.25f);
    poison->process(delayed);
    check(bits(delayed.getSample(0,63),.25f),"N2-06: valid processing resumes after invalid dry recovery");
    p.oversample=anamorph::OversampleFactor::Off;
    auto wetBad=std::make_unique<Engine>();wetBad->primeParameters(p);wetBad->prepare(48000,64);
    for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,2.0e38f);
    wetBad->process(delayed);
    check(bits(delayed.getSample(0,63),0.0f),"N2-06: invalid wet still reaches the existing output self-heal");
    for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,.25f);
    wetBad->process(delayed);
    check(bits(delayed.getSample(0,63),.25f),"N2-06: valid processing resumes after invalid wet recovery");

    // Exercise the other OS path as well: the ramp remains base-sample-clocked
    // while the Drive wrap is actually running.
    p.mix=.25f;p.driveDb=6.0f;p.oversample=anamorph::OversampleFactor::x4;
    auto wrapped=std::make_unique<Engine>();wrapped->primeParameters(p);wrapped->prepare(48000,64);
    for(int block=0;block<12;++block)
    {
        for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,.125f);
        wrapped->process(delayed);
    }
    check(wrapped.get()->*member(OS{}),"N2-06 premise: nonlinear x4 wrapping actually executes");
    p.mix=1.0f;wrapped->setParameters(p);auto wrappedClock=wrapped.get()->*member(Mix{});
    int wrappedClockBad=0,invalidOutput=0;
    for(int block=0;block<20;++block)
    {
        for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)delayed.setSample(ch,i,.125f);
        for(int i=0;i<64;++i)wrappedClock.getNextValue();
        wrapped->process(delayed);
        wrappedClockBad+=!bits(wrappedClock.getCurrentValue(),(wrapped.get()->*member(Mix{})).getCurrentValue());
        for(int ch=0;ch<2;++ch)for(int i=0;i<64;++i)invalidOutput+=!std::isfinite(delayed.getSample(ch,i));
    }
    check(wrappedClockBad==0&&invalidOutput==0,"N2-06: wrapped Mix transition keeps its base-sample clock and finite output");
    // A one-band H4 twin supplies an actual wrapped Wet output while the
    // subject reaches Mix=1 inside a block, before its own H4 gate can engage.
    int wrappedEndpointSamples=0,wrappedEndpointBad=0,wrappedLegacyDifferent=0,wrappedTerminalSamples=0;
    bool wrappedPremise=true;int actualLatency=0;
    bool subjectSelectsX4 = true, referenceSelectsX4 = true;
    const auto selectsX4 = [](Engine& wrappedEngine)
    {
        const auto* oversampler = (wrappedEngine.*member(CurrentOversampler{}))();
        return oversampler != nullptr && oversampler->getOversamplingFactor() == 4u;
    };
    for(float amplitude:{0.125f,0.7f,12.345f,1234.567f,123456.7f,1.0e6f})
    {
        anamorph::EngineParameters wp;wp.algorithm=anamorph::Algorithm::Haas;wp.algoAmount=0.0f;
        wp.width=1.0f;wp.mix=.25f;wp.mbEnable=true;wp.mbBands=1;wp.autoGainMatch=false;
        wp.driveDb=6.0f;wp.oversample=anamorph::OversampleFactor::x4;
        auto subject=std::make_unique<Engine>(),wetReference=std::make_unique<Engine>();
        subject->primeParameters(wp);auto referenceP=wp;referenceP.mix=1.0f;
        wetReference->primeParameters(referenceP);subject->prepare(48000,127);wetReference->prepare(48000,127);
        juce::AudioBuffer<float> actualWet(2,127),referenceWet(2,127);
        for(int block=0;block<12;++block)
        {
            for(int i=0;i<127;++i){actualWet.setSample(0,i,amplitude);actualWet.setSample(1,i,-amplitude);
                referenceWet.setSample(0,i,amplitude);referenceWet.setSample(1,i,-amplitude);}
            subject->process(actualWet);wetReference->process(referenceWet);
        }
        actualLatency=subject->getLatencySamples();
        wrappedPremise=wrappedPremise&&(subject.get()->*member(OS{}))&&(wetReference.get()->*member(OS{}))
                         &&actualLatency>0&&wetReference->getLatencySamples()==actualLatency;
        subjectSelectsX4 &= selectsX4(*subject);
        referenceSelectsX4 &= selectsX4(*wetReference);
        wp.mix=1.0f;subject->setParameters(wp);auto endpointClock=subject.get()->*member(Mix{});
        int caseLegacy=0;
        for(int block=0;block<12;++block)
        {
            const bool wasSmoothing=endpointClock.isSmoothing();bool endpoint[127];
            for(int i=0;i<127;++i){endpoint[i]=juce::exactlyEqual(endpointClock.getNextValue(),1.0f);
                actualWet.setSample(0,i,amplitude);actualWet.setSample(1,i,-amplitude);
                referenceWet.setSample(0,i,amplitude);referenceWet.setSample(1,i,-amplitude);}
            subject->process(actualWet);wetReference->process(referenceWet);
            if(wasSmoothing)for(int i=0;i<127;++i)if(endpoint[i])
            {
                ++wrappedTerminalSamples;
                for(int ch=0;ch<2;++ch){const float inputDry=ch==0?amplitude:-amplitude,wet=referenceWet.getSample(ch,i);
                    ++wrappedEndpointSamples;wrappedEndpointBad+=!bits(actualWet.getSample(ch,i),wet);
                    caseLegacy+=!bits(inputDry+1.0f*(wet-inputDry),wet);}
            }
        }
        wrappedLegacyDifferent+=caseLegacy;
        std::printf("  x4 amplitude=%g legacy-differences=%d\n",double(amplitude),caseLegacy);
    }
    check(wrappedPremise,"N2-06 premise: subject and independent Wet twin wrap at the same positive latency");
    check(subjectSelectsX4 && referenceSelectsX4,
          "N2-06 premise: subject and independent Wet twin both select a 4x oversampler");
    check(wrappedTerminalSamples>0&&wrappedEndpointSamples>0&&wrappedLegacyDifferent>0&&wrappedEndpointBad==0,
          "N2-06: wrapped terminal Mix selects the independently observed wet output");
    std::printf("  x4 terminal samples=%d mismatches=%d legacy-differences=%d latency=%d\n",
                wrappedEndpointSamples,wrappedEndpointBad,wrappedLegacyDifferent,actualLatency);
    std::printf("  endpoint/interior/ramp/clock mismatches %d/%d/%d/%d; discriminating legacy samples %d\n",
                endpointBad,interiorBad,rampBad,clockBad,legacyDifferent);
}

static void selectDryAndRecoverWet()
{
    std::puts ("N2-05: exact Mix-zero Dry and independently repaired Wet history");
    juce::ScopedNoDenormals noDenormals;
    using A = anamorph::Algorithm;
    using Factor = anamorph::OversampleFactor;
    constexpr int block = 64;
    anamorph::EngineParameters p;
    p.algorithm = A::Haas;
    p.algoAmount = 0.f;
    p.mix = 0.f;
    p.width = 2.f;
    p.oversample = Factor::Off;
    auto extreme = std::make_unique<Engine>();
    extreme->primeParameters (p);
    extreme->prepare (48000., block);
    juce::AudioBuffer<float> audio (2, block);
    for (const float sign : { -1.f, 1.f })
    {
        for (int i = 0; i < block; ++i)
        {
            audio.setSample (0, i, sign * 2.0e38f);
            audio.setSample (1, i, sign * 2.0e38f);
        }
        extreme->process (audio);
        bool exact = true;
        for (int i = 0; i < block; ++i)
            exact &= bits (audio.getSample (0, i), sign * 2.0e38f)
                  && bits (audio.getSample (1, i), sign * 2.0e38f);
        check (exact, "N2-05: invalid arithmetic on the Wet path preserves independently valid Dry");
    }

    p.width = 1.f;
    p.driveDb = 6.f;
    for (const auto factor : { Factor::x2, Factor::x4, Factor::x8 })
        for (const size_t faultLane : { 0u, 1u })
        {
            p.oversample = factor;
            auto recovering = std::make_unique<Engine>();
            auto good = std::make_unique<Engine>();
            juce::AudioBuffer<float> twin (2, block);
            for (auto* e : { recovering.get(), good.get() })
            {
                e->primeParameters (p);
                e->prepare (48000., block);
            }
            const auto fill = [] (juce::AudioBuffer<float>& buffer) {
                for (int i = 0; i < block; ++i)
                {
                    buffer.setSample (0, i, .125f);
                    buffer.setSample (1, i, -.25f);
                }
            };
            for (int i = 0; i < 12; ++i)
            {
                fill (audio);
                fill (twin);
                recovering->process (audio);
                good->process (twin);
            }
            check (recovering.get()->*member (OS {}), "N2-05: the authoritative engine path engages oversampling");
            auto* faultyOs = (recovering.get()->*member (CurrentOversampler {}))();
            auto* goodOs = (good.get()->*member (CurrentOversampler {}))();
            fill (audio);
            fill (twin);
            // Inject in a prepared Wet filter only, with an independent twin
            // seeing identical clocks and valid opposite-lane samples.
            // Place the nonfinite input at the final sample so the held
            // downsampling and integer-delay history crosses the boundary.
            audio.setSample (int (faultLane), block - 1, std::numeric_limits<float>::infinity());
            auto blockA = juce::dsp::AudioBlock<float> (audio);
            auto blockB = juce::dsp::AudioBlock<float> (twin);
            auto bad = faultyOs->processSamplesUp (blockA);
            goodOs->processSamplesUp (blockB);
            check (! std::isfinite (bad[faultLane].getChannelPointer (0)[bad[0].getNumSamples() - 1]),
                   "N2-05: controlled corruption reached the prepared oversampler history");
            faultyOs->processSamplesDown (blockA);
            goodOs->processSamplesDown (blockB);
            fill (audio);
            fill (twin);
            recovering->process (audio);
            good->process (twin);
            for (int lane : { 0, 1 })
                check (std::memcmp (audio.getReadPointer (lane), twin.getReadPointer (lane), block * sizeof (float)) == 0,
                       "N2-05: both delayed Dry lanes are exact at the Mix-zero endpoint");

            fill (audio);
            fill (twin);
            auto recovered = faultyOs->processSamplesUp (blockA);
            auto healthy = goodOs->processSamplesUp (blockB);
            const size_t opposite = 1 - faultLane;
            const auto n = recovered[0].getNumSamples();
            const auto* repaired = recovered[faultLane].getChannelPointer (0);
            const auto* peer = recovered[opposite].getChannelPointer (0);
            check (std::all_of (repaired, repaired + n, [] (float x) { return std::isfinite (x); }),
                   "N2-05: Mix zero repairs the affected Wet recursion before re-entry");
            check (std::memcmp (peer, healthy[opposite].getChannelPointer (0), n * sizeof (float)) == 0,
                   "N2-05: the unaffected upsampler history retains its exact continuation");
            // Equalize the working inputs for a distinct downsampler-history comparison.
            std::copy_n (healthy[opposite].getChannelPointer (0), n, recovered[opposite].getChannelPointer (0));
            faultyOs->processSamplesDown (blockA);
            goodOs->processSamplesDown (blockB);
            const auto* recoveredOutput = audio.getReadPointer (int (faultLane));
            check (std::all_of (recoveredOutput, recoveredOutput + block, [] (float x) { return std::isfinite (x); }),
                   "N2-05: affected downsampler output is finite after selective repair");
            check (std::memcmp (audio.getReadPointer (int (opposite)), twin.getReadPointer (int (opposite)),
                                block * sizeof (float)) == 0,
                   "N2-05: the unaffected downsampler history retains its exact continuation");
        }

    // A Wet-only fault must not hide the only silent input interval from Match.
    p.autoGainMatch = true;
    p.oversample = Factor::x4;
    auto match = std::make_unique<Engine>();
    match->primeParameters (p);
    match->prepare (48000., block);
    for (int b = 0; b < 12; ++b)
    {
        for (int i = 0; i < block; ++i)
        {
            audio.setSample (0, i, .125f);
            audio.setSample (1, i, -.25f);
        }
        match->process (audio);
    }
    check (! (match.get()->*member (InputSilent {})), "N2-05: Match previously observed audible input");
    auto* poisoned = (match.get()->*member (CurrentOversampler {}))();
    audio.clear();
    audio.setSample (0, block - 1, std::numeric_limits<float>::infinity());
    auto wet = juce::dsp::AudioBlock<float> (audio);
    auto working = poisoned->processSamplesUp (wet);
    check (! std::isfinite (working[0].getChannelPointer (0)[working[0].getNumSamples() - 1]),
           "N2-05: injected Wet fault reaches the filter before the silent interval");
    poisoned->processSamplesDown (wet);
    audio.clear();
    match->process (audio);
    check (match.get()->*member (InputSilent {}), "N2-05: finite conditioned silence survives a rejected Wet measurement");

    p.autoGainMatch = false;
    p.mix = 1.f;
    auto engage = std::make_unique<Engine>();
    engage->primeParameters (p);
    engage->prepare (48000., block);
    int position = 0;
    const auto audible = [&] {
        for (int i = 0; i < block; ++i, ++position)
        {
            const auto x = static_cast<float> (position);
            audio.setSample (0, i, .125f * std::sin (.057f * x));
            audio.setSample (1, i, .25f * std::sin (.091f * x));
        }
    };
    for (int b = 0; b < 1024; ++b)
    {
        audible();
        engage->process (audio);
    }
    const float knownGain = engage->getMatchGainDb();
    check (std::isfinite (knownGain) && std::abs (knownGain) > .25f,
           "N2-05: the gain-only switch has a finite non-unity published result to land on");
    p.autoGainMatch = true;
    engage->setParameters (p);
    for (int b = 0; b < 12 && ! engage->getAdoptedParameters().autoGainMatch; ++b)
    {
        auto* os = (engage.get()->*member (CurrentOversampler {}))();
        audio.clear();
        audio.setSample (0, block - 1, std::numeric_limits<float>::infinity());
        auto lanes = juce::dsp::AudioBlock<float> (audio);
        os->processSamplesUp (lanes);
        os->processSamplesDown (lanes);
        audible();
        engage->process (audio);
    }
    check (engage->getAdoptedParameters().autoGainMatch && bits (engage->getMatchGainDb(), knownGain),
           "N2-05: gain-only Match adopts without publishing a new measurement on the rejected interval");
    check (bits ((engage.get()->*member (AppliedMatch {})).getCurrentValue(), juce::Decibels::decibelsToGain (knownGain)),
           "N2-05: gain-only Match lands on the retained reading when the bottom measurement is rejected");

    // Direct-engine malformed width is separate from registered host defaults.
    p.autoGainMatch = false;
    p.oversample = Factor::Off;
    p.driveDb = 0.f;
    p.mix = 1.f;
    p.mbEnable = true;
    for (int bands : { 1, 3 })
    {
        p.mbBands = bands;
        auto subject = std::make_unique<Engine>();
        subject->primeParameters (p);
        subject->prepare (48000., block);
        const auto tick = [&] {
            for (int i = 0; i < block; ++i)
            {
                audio.setSample (0, i, .125f * std::sin (.0625f * static_cast<float> (i)));
                audio.setSample (1, i, .25f * std::cos (.0625f * static_cast<float> (i)));
            }
            subject->process (audio);
        };
        const auto restoredWet = [&] {
            for (int lane : { 0, 1 })
            {
                const auto* samples = audio.getReadPointer (lane);
                if (! std::all_of (samples, samples + block, [] (float sample) { return std::isfinite (sample); })
                    || audio.getMagnitude (lane, 0, block) <= .02f)
                    return false;
            }
            return true;
        };
        p.mbWidthLow = std::numeric_limits<float>::quiet_NaN();
        subject->setParameters (p);
        tick();
        check (! restoredWet(), "N2-05 premise: the malformed width suppresses the fully Wet output");
        p.mbWidthLow = 1.f;
        subject->setParameters (p);
        for (int b = 0; b < 12; ++b) tick();
        check (restoredWet(), "N2-05: both finite Wet lanes resume after restoring the width target");
        audio.clear();
        check (! restoredWet(), "N2-05 control: finite silent Wet would fail the recovery oracle");
    }
}

static void retainedChorusAndMatch()
{
    std::puts ("N2-05: retained Chorus history and already-enabled Match landing");
    using Algorithm = anamorph::Algorithm;
    using Factor = anamorph::OversampleFactor;
    constexpr int block = 64;
    constexpr float retainedDb = -6.f;
    const float retainedGain = juce::Decibels::decibelsToGain (retainedDb);
    juce::AudioBuffer<float> audio (2, block), peerAudio (2, block), parkedAudio (2, block);
    const auto fill = [] (juce::AudioBuffer<float>& b) {
        for (int i = 0; i < block; ++i)
        {
            b.setSample (0, i, .125f * std::cos (.0625f * static_cast<float> (i)));
            b.setSample (1, i, -.25f * std::cos (.09375f * static_cast<float> (i)));
        }
    };

    for (auto voice : { Algorithm::Chorus, Algorithm::Dimensional })
        for (auto factor : { Factor::Off, Factor::x4 })
            for (int lane : { 0, 1 })
            {
                anamorph::EngineParameters p;
                p.algorithm = voice;
                p.algoAmount = 0.f;
                p.chorusDepth = 0.f;
                p.dimMode = 2;
                p.oversample = factor;
                // Keep the wrapper engaged even while modulation is parked.
                p.driveDb = factor == Factor::Off ? 0.f : 3.f;
                p.mix = 0.f;
                auto subject = std::make_unique<Engine>();
                auto peer = std::make_unique<Engine>();
                auto parked = std::make_unique<Engine>();
                for (auto* e : { subject.get(), peer.get(), parked.get() })
                {
                    e->primeParameters (p);
                    e->prepare (48000., block);
                }
                const auto render = [&] {
                    fill (audio);
                    fill (peerAudio);
                    fill (parkedAudio);
                    subject->process (audio);
                    peer->process (peerAudio);
                    parked->process (parkedAudio);
                };
                for (int i = 0; i < 4; ++i) render();

                auto& chorus = subject.get()->*member (Modulation {});
                auto& peerChorus = peer.get()->*member (Modulation {});
                const auto activeDelay = lane == 0 ? member (LeftDelay {}) : member (RightDelay {});
                const auto otherDelay = lane == 0 ? member (RightDelay {}) : member (LeftDelay {});
                const auto write = lane == 0 ? member (LeftCursor {}) : member (RightCursor {});
                const auto mask = chorus.*member (DelayMask {});
                const int scale = factor == Factor::Off ? 1 : 4;
                const bool conventional = voice == Algorithm::Chorus;
                const int offset = conventional ? static_cast<int> (chorus.*member (ChorusBase {})) - (block + 8) * scale
                                                : (576 - block - 8) * scale;
                const auto slot = static_cast<size_t> (((chorus.*write) - offset) & mask);
                (chorus.*activeDelay)[slot] = std::numeric_limits<float>::infinity();
                render();
                check ((subject.get()->*member (OS {})) == (factor != Factor::Off),
                       "N2-05 premise: the intended base or oversampled path is active");
                check (! std::isfinite ((chorus.*activeDelay)[slot]),
                       "N2-05: unconsumed delay storage is not scanned on an ordinary block");
                if (! conventional)
                {
                    p.algoAmount = .7f;
                    subject->setParameters (p);
                    peer->setParameters (p);
                }
                auto& match = subject.get()->*member (Matcher {});
                bool repaired = false, rejected = false, exactDry = true;
                for (int blockIndex = 0; blockIndex < 5; ++blockIndex)
                {
                    match.setDisplayedGainDb (retainedDb, true);
                    render();
                    for (int channel : { 0, 1 })
                        exactDry &= std::memcmp (audio.getReadPointer (channel), peerAudio.getReadPointer (channel),
                                                 block * sizeof (float)) == 0;
                    if (std::isfinite ((chorus.*activeDelay)[slot]))
                    {
                        repaired = true;
                        rejected = bits (match.getMatchGainDb(), retainedDb);
                        break;
                    }
                }
                std::printf ("  voice=%d factor=%d lane=%d repaired=%d measurement-held=%d\n",
                             static_cast<int> (voice), scale, lane, int (repaired), int (rejected));
                check (repaired && bits ((chorus.*activeDelay)[slot], 0.f),
                       "N2-05: the consumed bad delay slot receives its finite replacement");
                check (exactDry && rejected, "N2-05: the hidden Wet fault rejects Measure while Mix zero selects exact Dry");
                check (std::memcmp ((chorus.*otherDelay).data(), (peerChorus.*otherDelay).data(),
                                    (chorus.*otherDelay).size() * sizeof (float)) == 0,
                       "N2-05: the healthy modulation delay retains its complete history");
                p.algoAmount = .7f;
                p.mix = .8f;
                subject->setParameters (p);
                peer->setParameters (p);
                bool finite = true;
                for (int i = 0; i < 24; ++i)
                {
                    render();
                    for (int channel : { 0, 1 })
                    {
                        const auto* samples = audio.getReadPointer (channel);
                        finite &= std::all_of (samples, samples + block, [] (float x) { return std::isfinite (x); });
                    }
                }
                check (finite, "N2-05: Amount and Mix can re-engage after retained-state recovery");

                p.mix = 1.f;
                subject->setParameters (p);
                peer->setParameters (p);
                p.algoAmount = 0.f;
                parked->setParameters (p);
                float error = 0.f, modulation = 0.f;
                for (int b = 0; b < 40; ++b)
                {
                    render();
                    if (b >= 32)
                        for (int i = 0; i < block; ++i)
                        {
                            const auto actual = audio.getSample (lane, i);
                            const auto healthy = peerAudio.getSample (lane, i);
                            finite &= std::isfinite (actual);
                            error = std::max (error, std::abs (actual - healthy));
                            modulation = std::max (modulation, std::abs (healthy - parkedAudio.getSample (lane, i)));
                        }
                }
                for (auto* e : { subject.get(), peer.get(), parked.get() })
                    finite &= bits ((e->*member (Mix {})).getCurrentValue(), 1.f);
                check (modulation > .005f, "N2-05 premise: fully Wet modulation differs from the parked control");
                check (finite && error < modulation * .125f,
                       "N2-05: recovered fully Wet output follows the healthy modulated lane");
            }

    for (bool trustworthy : { true, false })
    {
        anamorph::EngineParameters p;
        p.algorithm = Algorithm::Chorus;
        p.chorusDepth = 0.f;
        p.algoAmount = 0.f;
        p.mix = 0.f;
        p.autoGainMatch = true;
        auto engine = std::make_unique<Engine>();
        engine->primeParameters (p);
        engine->prepare (48000., block);
        auto& match = engine.get()->*member (Matcher {});
        auto& gain = engine.get()->*member (AppliedMatch {});
        auto& chorus = engine.get()->*member (Modulation {});
        for (int repeat = 0; repeat < 2; ++repeat)
        {
            audio.clear();
            engine->process (audio);
            gain.setCurrentAndTargetValue (1.f);
            match.setDisplayedGainDb (retainedDb, trustworthy);
            check ((engine.get()->*member (InputSilent {})) && match.isResultMeasured() == trustworthy,
                   "N2-05 premise: already-enabled Match observed silence and the retained-result provenance is known");
            const int slot = ((chorus.*member (LeftCursor {})) - static_cast<int> (chorus.*member (ChorusBase {})))
                & (chorus.*member (DelayMask {}));
            (chorus.*member (LeftDelay {}))[static_cast<size_t> (slot)] = std::numeric_limits<float>::infinity();
            fill (audio);
            engine->process (audio);
            const float expectedGain = trustworthy ? retainedGain : 1.f;
            check (bits (match.getMatchGainDb(), retainedDb) && ! (engine.get()->*member (InputSilent {})),
                   "N2-05: the first audible input is observed even when Wet invalidates measurement");
            check (bits (gain.getCurrentValue(), expectedGain) && bits (audio.getSample (0, 0), .125f * expectedGain),
                   "N2-05: Match lands only on a verified retained result at the audible edge");
            fill (audio);
            engine->process (audio);
            check (! (engine.get()->*member (InputSilent {}))
                    && (trustworthy || (gain.isSmoothing() && ! bits (gain.getCurrentValue(), gain.getTargetValue()))),
                   "N2-05: continuous audio smooths toward a new result after abandoning a landing");
            if (repeat == 0)
                engine->prepare (48000., block);
        }
    }
}

static void amountRecovery()
{
    constexpr int block = 64;
    constexpr float wet = .7f;
    juce::AudioBuffer<float> input (2, block);
    for (int i = 0; i < block; ++i)
    {
        const auto x = static_cast<float> (i);
        input.setSample (0, i, .125f * std::cos (.031f * x));
        input.setSample (1, i, .25f * std::sin (.071f * x));
    }
    for (auto voice : { anamorph::Algorithm::Chorus, anamorph::Algorithm::Dimensional })
    for (float mix : { 0.f, 1.f })
    {
        anamorph::EngineParameters p;
        p.algorithm = voice;
        p.algoAmount = wet;
        p.mix = mix;
        auto engine = std::make_unique<Engine>();
        auto reference = std::make_unique<Engine>();
        for (auto* e : { engine.get(), reference.get() })
        {
            e->primeParameters (p);
            e->prepare (48000., block);
        }
        juce::AudioBuffer<float> observed (2, block), expected (2, block);
        const auto render = [&] {
            observed.makeCopyOf (input);
            expected.makeCopyOf (input);
            engine->process (observed);
            reference->process (expected);
        };
        for (int i = 0; i < 16; ++i) render();
        const auto measureEnergies = [] (const Engine& e) {
            const auto& match = e.*member (Matcher {});
            return std::array { match.*member (DryEnergy {}), match.*member (WetEnergy {}) };
        };
        const auto sameEnergies = [] (const auto& a, const auto& b) {
            return juce::exactlyEqual (a[0], b[0]) && juce::exactlyEqual (a[1], b[1]);
        };
        const auto before = measureEnergies (*engine);
        const auto healthyBefore = measureEnergies (*reference);
        check (sameEnergies (before, healthyBefore) && before[0] > 1.e-6 && before[1] > 1.e-6,
               "N2-05 Amount premise: both Measure accumulators start with the same audible history");
        p.algoAmount = std::numeric_limits<float>::quiet_NaN();
        engine->setParameters (p);
        render();
        check (std::isnan (engine->getAdoptedParameters().algoAmount),
               "N2-05 premise: the direct engine admitted a malformed Amount target");
        const auto after = measureEnergies (*engine);
        const auto healthyAfter = measureEnergies (*reference);
        std::printf ("  malformed Amount voice=%d Mix=%.0f Dry/Wet before=%.9g/%.9g fault=%.9g/%.9g healthy=%.9g/%.9g\n",
                     int (voice), double (mix), before[0], before[1], after[0], after[1], healthyAfter[0], healthyAfter[1]);
        check (healthyAfter[0] > healthyBefore[0] && healthyAfter[1] > healthyBefore[1],
               "N2-05 Amount premise: the same audible block advances both healthy Measure accumulators");
        check (sameEnergies (after, before),
               "N2-05: malformed Amount does not change either Measure accumulator on the fault block");
        if (juce::exactlyEqual (mix, 0.f))
        {
            // Compare against the actual supplied bits without reevaluating the waveform.
            const auto equalsInput = [&] (const auto& rendered) {
                for (int lane : { 0, 1 })
                    if (std::memcmp (rendered.getReadPointer (lane), input.getReadPointer (lane),
                                     block * sizeof (float)) != 0)
                        return false;
                return true;
            };
            check (engine->getLatencySamples() == 0 && reference->getLatencySamples() == 0 && equalsInput (expected),
                   "N2-05 Amount premise: zero-latency healthy Mix-zero lanes equal the supplied input");
            check (equalsInput (observed), "N2-05: malformed Amount rejects Measure while both Mix-zero lanes remain exact");
        }
        p.algoAmount = wet;
        p.mix = 1.f;
        engine->setParameters (p);
        reference->setParameters (p);
        bool matches = true;
        for (int i = 0; i < 16; ++i)
        {
            render();
            for (int lane : { 0, 1 })
                matches &= observed.getMagnitude (lane, 0, block) > .02f
                    && std::memcmp (observed.getReadPointer (lane), expected.getReadPointer (lane),
                                    block * sizeof (float)) == 0;
        }
        check (matches && bits ((engine.get()->*member (Mix {})).getCurrentValue(), 1.f),
               "N2-05: a valid Amount restores both Wet lanes with their retained history");
        const auto recovered = measureEnergies (*engine);
        check (recovered[0] > after[0] && recovered[1] > after[1],
               "N2-05: valid Amount resumes both Measure accumulators");
    }
}


struct AlignedScratch { using type = Dry::type; friend type member (AlignedScratch); };
struct AlignedHistory { using type = Dry::type; friend type member (AlignedHistory); };
struct Conditioned { using type = Dry::type; friend type member (Conditioned); };
struct MatchReference { using type = Dry::type; friend type member (MatchReference); };
struct Raw { using type = Dry::type; friend type member (Raw); };
struct RawWrite { using type = Write::type; friend type member (RawWrite); };
struct PreFaultMeasureWeight
{
    using type = double anamorph::LoudnessMatch::*;
    friend type member (PreFaultMeasureWeight);
};
template struct Access<AlignedScratch, &Engine::dryAlignScratch>;
template struct Access<AlignedHistory, &Engine::dryAlignDelayBuffer>;
template struct Access<Conditioned, &Engine::dryScratch>;
template struct Access<MatchReference, &Engine::loudnessRefScratch>;
template struct Access<Raw, &Engine::bypassDelayBuffer>;
template struct Access<RawWrite, &Engine::bypassDelayWrite>;
template struct Access<PreFaultMeasureWeight, &anamorph::LoudnessMatch::stalePreWeight>;

static void joinedDryRecovery()
{
    std::puts ("N2-05/H4: 4 kHz Dry-bank repair and Measure resumption at Mix zero");
    constexpr int block = 128;
    constexpr int faultBegin = block;
    constexpr int faultEnd = faultBegin + 16;
    constexpr int recoverySamples = 576; // H4's 12 ms at 48 kHz.
    constexpr double rate = 48000.0;
    constexpr float magnitude = 2.0e38f;
    constexpr float staleMeasurement = -6.f;
    anamorph::EngineParameters params;
    params.algorithm = anamorph::Algorithm::Haas;
    params.algoAmount = 0.f;
    params.driveDb = 3.f;
    params.oversample = anamorph::OversampleFactor::Off;
    params.mbEnable = true;
    params.mbBands = 2;
    params.mbFreqLow = 4000.f;
    params.mix = 0.f;

    auto subject = std::make_unique<Engine>();
    auto peer = std::make_unique<Engine>();
    for (auto* engine : { subject.get(), peer.get() })
    {
        engine->primeParameters (params);
        engine->prepare (rate, block);
    }
    juce::ScopedNoDenormals noDenormals;
    int processed = 0, exactDry = 0, invalidAligned = 0, invalidReference = 0;
    int peerMismatches = 0, rawMismatches = 0, conditionedMismatches = 0;
    int delayedMismatches = 0, recoveredSamples = 0, measureSourceMismatches = 0;
    bool peerAudioExact = true, mixStayedZero = true;
    auto& matcher = subject.get()->*member (Matcher {});
    bool measureWeightArmed = false;
    for (int frames : { block, 8, 8, block, block, block, block, block,
                        block, block, block, block, block })
    {
        if (processed == faultEnd)
        {
            matcher.setDisplayedGainDb (staleMeasurement, false);
            measureWeightArmed = juce::exactlyEqual (matcher.*member (PreFaultMeasureWeight {}), 1.0);
        }
        juce::AudioBuffer<float> audio (2, frames), reference (2, frames);
        for (int i = 0; i < frames; ++i)
        {
            const int sample = processed + i;
            const float tone = sample < faultEnd ? 0.f
                : static_cast<float> (.012 * std::sin (sample * (2. * std::numbers::pi / 48.)));
            const float left = sample >= faultBegin && sample < faultEnd
                ? (sample < faultBegin + 8 ? magnitude : -magnitude) : tone;
            audio.setSample (0, i, left);
            audio.setSample (1, i, tone / 2.f);
            reference.setSample (0, i, tone);
            reference.setSample (1, i, tone / 2.f);
        }
        const auto input = audio;
        subject->process (audio);
        peer->process (reference);
        const auto& aligned = subject.get()->*member (AlignedScratch {});
        const auto& peerAligned = peer.get()->*member (AlignedScratch {});
        const auto& dryReference = subject.get()->*member (MatchReference {});
        const auto& conditioned = subject.get()->*member (Conditioned {});
        const auto& raw = subject.get()->*member (Raw {});
        const auto& cleanHistory = subject.get()->*member (Dry {});
        const auto& alignedHistory = subject.get()->*member (AlignedHistory {});
        const auto rawWrite = subject.get()->*member (RawWrite {});
        const auto dryWrite = subject.get()->*member (Write {});
        const auto& mix = subject.get()->*member (Mix {});
        mixStayedZero &= bits (mix.getCurrentValue(), 0.f) && ! mix.isSmoothing();
        for (int i = 0; i < frames; ++i)
        {
            exactDry += bits (audio.getSample (0, i), input.getSample (0, i));
            peerAudioExact &= bits (audio.getSample (1, i), reference.getSample (1, i));
            peerMismatches += ! bits (aligned.getSample (1, i), peerAligned.getSample (1, i));
            const auto rawSize = raw.getNumSamples();
            const auto drySize = cleanHistory.getNumSamples();
            const auto rawSlot = (rawWrite + rawSize - frames + i) % rawSize;
            const auto drySlot = (dryWrite + drySize - frames + i) % drySize;
            for (int lane : { 0, 1 })
            {
                const auto clean = input.getSample (lane, i);
                rawMismatches += ! bits (raw.getSample (lane, rawSlot), clean);
                conditionedMismatches += ! bits (conditioned.getSample (lane, i), clean);
                delayedMismatches += ! bits (cleanHistory.getSample (lane, drySlot), clean);
                delayedMismatches += ! bits (alignedHistory.getSample (lane, drySlot), aligned.getSample (lane, i));
            }
            if (processed >= faultEnd)
            {
                const auto alignedLeft = aligned.getSample (0, i);
                invalidAligned += ! std::isfinite (alignedLeft);
                invalidReference += ! std::isfinite (dryReference.getSample (0, i));
                for (int lane : { 0, 1 })
                    measureSourceMismatches += ! bits (dryReference.getSample (lane, i), aligned.getSample (lane, i));
                if (processed + i >= faultEnd + recoverySamples)
                    recoveredSamples += std::isfinite (alignedLeft)
                        && ! bits (alignedLeft, conditioned.getSample (0, i));
            }
        }
        processed += frames;
    }
    const auto measured = subject->getMatchGainDb();
    const bool measureResumed = std::isfinite (measured) && ! bits (measured, staleMeasurement);
    // At this point post-fault energy need not dominate the loudness
    // integrator. Its pre-fault weight ages only through valid Measure calls.
    const auto measureWeight = matcher.*member (PreFaultMeasureWeight {});
    const auto expectedWeight = std::exp (-(processed - faultEnd) / (rate * 0.4));
    params.mix = .5f;
    subject->setParameters (params);
    int lostBlocks = 0;
    bool finiteReentry = true;
    juce::AudioBuffer<float> audio (2, block);
    for (int b = 0; b < 12; ++b)
    {
        for (int i = 0; i < block; ++i)
        {
            audio.setSample (0, i, .012f * std::sin (static_cast<float> (b * block + i) * .13f));
            audio.setSample (1, i, .007f * std::sin (static_cast<float> (b * block + i) * .17f));
        }
        subject->process (audio);
        lostBlocks += audio.getMagnitude (0, 0, block) < .001f;
        for (int lane : { 0, 1 })
            for (int i = 0; i < block; ++i)
                finiteReentry &= std::isfinite (audio.getSample (lane, i));
    }
    const auto& mix = subject.get()->*member (Mix {});
    std::printf ("  exact_dry=%d/%d aligned_invalid=%d measure_invalid=%d measured_db=%.7g measure_weight=%.9g "
                 "peer=%d raw=%d conditioned=%d delayed=%d recovered=%d lost_blocks=%d\n",
                 exactDry, processed, invalidAligned, invalidReference, static_cast<double> (measured),
                 measureWeight, peerMismatches, rawMismatches, conditionedMismatches, delayedMismatches,
                 recoveredSamples, lostBlocks);
    check (processed == 1424 && exactDry == processed && mixStayedZero,
           "N2-05/H4: all 1,424 selected Left Dry samples are bit-exact at Mix zero");
    check (peerMismatches == 0 && peerAudioExact,
           "N2-05/H4: Right crossover history and selected audio match the unfaulted peer");
    check (rawMismatches == 0 && conditionedMismatches == 0 && delayedMismatches == 0,
           "N2-05/H4: raw, conditioned and matching valid aligned delay slots are preserved");
    check (invalidAligned == 0 && recoveredSamples > 0,
           "N2-05/H4: the affected lane resumes finite phase-aligned reconstruction after repair");
    check (invalidReference == 0 && measureResumed,
           "N2-05/H4: displayed Measure changes on a finite reference while Mix remains zero");
    check (measureSourceMismatches == 0,
           "N2-05/H4: recovered OS-Off Measure reads reconstructed Dry exactly on both lanes");
    check (measureWeightArmed && std::abs (measureWeight - expectedWeight) < 1.0e-9,
           "N2-05/H4: the Measure integrator advances through every valid post-fault sample at Mix zero");
    check (lostBlocks == 0 && finiteReentry && ! mix.isSmoothing() && bits (mix.getCurrentValue(), .5f),
           "N2-05/H4: partial Mix resumes with finite audio and no lost blocks");
}

struct MonoMakerOwner { using type = anamorph::MonoMaker Engine::*; friend type member (MonoMakerOwner); };
struct MonoMakerSplit { using type = anamorph::LR4Xover anamorph::MonoMaker::*; friend type member (MonoMakerSplit); };
struct MonoMakerIntegrators { using type = float (anamorph::LR4Xover::*)[2]; friend type member (MonoMakerIntegrators); };
struct OutputGain { using type = Mix::type; friend type member (OutputGain); };
struct OutputBalance { using type = Mix::type; friend type member (OutputBalance); };
struct MatchHold { using type = bool Engine::*; friend type member (MatchHold); };
struct CrossoverOwner { using type = anamorph::MultibandWidth Engine::*; friend type member (CrossoverOwner); };
template struct Access<MonoMakerOwner, &Engine::monoMaker>;
template struct Access<MonoMakerSplit, &anamorph::MonoMaker::xover>;
template struct Access<MonoMakerIntegrators, &anamorph::LR4Xover::s1>;
template struct Access<OutputGain, &Engine::outGainSmooth>;
template struct Access<OutputBalance, &Engine::outBalanceSmooth>;
template struct Access<MatchHold, &Engine::matchPresentationHeld>;
template struct Access<CrossoverOwner, &Engine::multiband>;

#if defined (ANAMORPH_LR4_DIAGNOSTIC)
struct MonitorOwner { using type = anamorph::SoloMonitor Engine::*; friend type member (MonitorOwner); };
template struct Access<MonitorOwner, &Engine::soloMonitor>;

static void diagnosticLr4MatchOwnership()
{
    using Tap = anamorph::WetRecoveryTestAccess;
    using Fault = anamorph::LR4Xover::Fault;
    constexpr int frames = 128;
    constexpr float primingInput = .475f * std::numeric_limits<float>::max();
    anamorph::EngineParameters p;
    p.algorithm = anamorph::Algorithm::Haas;
    p.algoAmount = 0.f;
    p.mix = 0.f;
    p.mbEnable = true;
    p.mbBands = 2;
    p.mbFreqLow = 17851.238f;
    p.mbFreqMid = 20000.f;
    p.mbFreqHigh = 21600.f;
    auto engine = std::make_unique<Engine>();
    engine->primeParameters (p);
    engine->prepare (48000., frames);
    auto& mb = engine.get()->*member (CrossoverOwner {});
    auto& matcher = engine.get()->*member (Matcher {});
    auto& split = Tap::leaf (mb, false, 0, true);
    auto status = Fault::valid;
    float low {}, high {};
    split.processSample<false, true> (0, primingInput, low, high, &status);
    auto reference = split;
    check (status == Fault::valid, "N2-05 premise: diagnostic wider-retry fixture starts with finite Wet history");
    reference.processSample<false, true> (0, .15f, low, high, &status);
    check (status == Fault::widerRecovered && std::isfinite (low) && std::isfinite (high),
           "N2-05 premise: this Multiband Wet state and input need a representable wider retry");

    const double beforeRetry = matcher.*member (WetEnergy {});
    juce::AudioBuffer<float> single (2, 1);
    single.setSample (0, 0, .15f);
    single.setSample (1, 0, .15f);
    engine->process (single);
    check ((matcher.*member (WetEnergy {})) > beforeRetry
               && bits (single.getSample (0, 0), .15f) && bits (single.getSample (1, 0), .15f),
           "N2-05: diagnostic wider recovery updates Measure and preserves exact selected clean Dry");
    check (Tap::state (split, 0) == Tap::state (reference, 0),
           "N2-05: the actual Wet owner follows the independently exercised wider retry");

    // Arm only the aligned Dry ladder. Wet and the clean Mix-zero selection
    // remain independently valid, so Dry's bounded repair cannot block Measure.
    engine->prepare (48000., frames);
    Tap::loseFirstSection (Tap::dryLeaf (mb), 1);
    const double beforeDryFault = matcher.*member (WetEnergy {});
    single.setSample (0, 0, .18f);
    single.setSample (1, 0, .18f);
    engine->process (single);
    check ((matcher.*member (WetEnergy {})) > beforeDryFault
               && bits (single.getSample (0, 0), .18f) && bits (single.getSample (1, 0), .18f),
           "N2-05: a Dry-only diagnostic loss leaves valid Wet and Measure available");

    // The solo split consumes an injected fault after the Measure tap.
    p.mbSolo = 1;
    auto peer = std::make_unique<Engine>();
    for (auto* owner : { engine.get(), peer.get() })
    {
        owner->primeParameters (p);
        owner->prepare (48000., frames);
    }
    juce::AudioBuffer<float> audio (2, frames), twin (2, frames);
    const auto render = [&] {
        for (int i = 0; i < frames; ++i)
        {
            audio.setSample (0, i, .12f);
            audio.setSample (1, i, -.07f);
        }
        twin.makeCopyOf (audio, true);
        engine->process (audio);
        peer->process (twin);
    };
    for (int i = 0; i < 8; ++i) render();
    auto& monitor = engine.get()->*member (MonitorOwner {});
    Tap::loseFirstSection (Tap::monitorLeaf (monitor), 0);
    auto independent = monitor;
    float left = .12f, right = -.07f;
    check (independent.process (&left, &right, 1, 1) && std::isfinite (left) && std::isfinite (right),
           "N2-05 premise: the downstream solo consumes and contains an actual diagnostic LR4 fault");
    auto& peerMatcher = peer.get()->*member (Matcher {});
    for (auto* m : { &matcher, &peerMatcher }) m->setDisplayedGainDb (-3.f, true);
    render();
    check (matcher.isResultMeasured() && ! matcher.isRecoveryConfirmationPending()
               && juce::exactlyEqual (matcher.*member (WetEnergy {}), peerMatcher.*member (WetEnergy {}))
               && bits (matcher.getMatchGainDb(), peerMatcher.getMatchGainDb()),
           "N2-05: contained solo loss preserves the valid Measure result and advance before the monitor");
}
#endif

static void hiddenWetCrossoverState()
{
    std::puts ("N2-05: a finite final Wet sample can conceal crossover state loss");
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    diagnosticLr4MatchOwnership();
#endif
    using Tap = anamorph::WetRecoveryTestAccess;
    constexpr int frames = 128;
    constexpr float extreme = 3.2e38f;
    juce::ScopedNoDenormals noDenormals;
    const auto finite = [] (float value) { return std::isfinite (value); };
    const auto exact = [] (const auto& first, const auto& second) {
        return std::memcmp (first.data(), second.data(), sizeof (float) * first.size()) == 0;
    };
    for (int lane : { 0, 1 })
        for (bool hidden : { true, false })
        {
            anamorph::EngineParameters p;
            p.algorithm = anamorph::Algorithm::Haas;
            p.algoAmount = 0.f;
            p.mix = 0.f;
            p.mbEnable = true;
            p.mbBands = 2;
            p.mbFreqLow = 20000.f;
            auto subject = std::make_unique<Engine>();
            auto peer = std::make_unique<Engine>();
            for (auto* engine : { subject.get(), peer.get() })
            {
                engine->primeParameters (p);
                engine->prepare (48000., frames);
            }
            auto& mb = subject.get()->*member (CrossoverOwner {});
            auto& matcher = subject.get()->*member (Matcher {});
            auto arithmetic = Tap::leaf (mb, false, 0, true);
            auto peerWet = arithmetic;
            float low = 0.f, high = 0.f;
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
            using Fault = anamorph::LR4Xover::Fault;
            auto observed = Fault::valid;
            arithmetic.processSample<false, true> (lane, extreme, low, high, &observed);
            const float first = low + high;
            const auto lost = Tap::state (arithmetic, lane);
            check (mb.getLiveCutoff (0) < p.mbFreqLow && observed == Fault::stateLost && std::isfinite (first)
                       && bits (lost[1], 0.f) && std::isfinite (lost[2]) && std::isfinite (lost[3])
                       && (! bits (lost[2], 0.f) || ! bits (lost[3], 0.f)),
                   "N2-05 Wet premise: diagnostic split reports lost consumed state while returning a finite sample");
#else
            arithmetic.processSample (lane, extreme, low, high);
            const float first = low + high;
            const auto lost = Tap::state (arithmetic, lane);
            arithmetic.processSample (lane, 0.f, low, high);
            check (mb.getLiveCutoff (0) < p.mbFreqLow && std::isfinite (first)
                       && ! std::isfinite (lost[1]) && ! std::isfinite (low + high),
                   "N2-05 Wet premise: clamped production split first returns a finite sample and stores invalid state");
#endif

            juce::AudioBuffer<float> audio (2, frames), healthy (2, frames);
            audio.clear();
            for (int i = 0; i < frames; ++i) audio.setSample (1 - lane, i, .025f);
            healthy.makeCopyOf (audio, true);
            const int lossSample = hidden ? frames - 1 : frames - 2;
            audio.setSample (lane, lossSample, extreme);
            // At the extreme sample, the ordinary upstream M/S transform
            // rounds away the tiny peer input. Its Wet ladder must still
            // advance from that valid zero, while the Dry twin sees .025.
            for (int i = 0; i < frames; ++i)
                peerWet.processSample (1 - lane, i == lossSample ? 0.f : .025f, low, high);
            const auto input = audio;
            const double previousWetEnergy = matcher.*member (WetEnergy {});
            subject->process (audio);
            peer->process (healthy);
            const auto& leaf = Tap::leaf (mb, false, 0, true);
            const auto repaired = Tap::state (leaf, lane);
            const auto peerState = Tap::state (peerWet, 1 - lane);
            const auto& subjectAligned = subject.get()->*member (AlignedScratch {});
            const auto& peerAligned = peer.get()->*member (AlignedScratch {});
            check (std::all_of (repaired.begin(), repaired.end(), finite),
                   "N2-05 Wet: the consumed lane is repaired before the next block");
            check (juce::exactlyEqual (matcher.*member (WetEnergy {}), previousWetEnergy),
                   "N2-05 Wet: a visible or hidden crossover fault rejects the entire Measure interval");
            for (int ch : { 0, 1 })
                check (std::memcmp (audio.getReadPointer (ch), input.getReadPointer (ch), frames * sizeof (float)) == 0,
                       "N2-05 Wet: exact selected clean Dry survives crossover loss on either lane");
            check (exact (Tap::state (leaf, 1 - lane), peerState)
                       && std::memcmp (subjectAligned.getReadPointer (1 - lane),
                                       peerAligned.getReadPointer (1 - lane), frames * sizeof (float)) == 0,
                   "N2-05 Wet: the healthy Wet ladder and aligned Dry peer are preserved exactly");
            if (hidden && std::isfinite (lost[2]) && std::isfinite (lost[3]))
                check (bits (repaired[2], lost[2]) && bits (repaired[3], lost[3]),
                       "N2-05 Wet: valid next state of the companion section survives the audit");

            p.mix = 1.f;
            subject->setParameters (p);
            for (int b = 0; b < 36; ++b)
            {
                for (int i = 0; i < frames; ++i)
                {
                    const auto x = static_cast<float> (b * frames + i);
                    audio.setSample (0, i, .11f * std::sin (.14f * x));
                    audio.setSample (1, i, .13f * std::cos (.13f * x));
                }
                subject->process (audio);
            }
            check ((matcher.*member (WetEnergy {})) > previousWetEnergy
                       && bits ((subject.get()->*member (Mix {})).getCurrentValue(), 1.f),
                   "N2-05 Wet: valid Measure resumes and the same engine reaches full Wet");
            for (int ch : { 0, 1 })
                check (audio.getMagnitude (ch, 0, frames) > .01f
                           && std::all_of (audio.getReadPointer (ch), audio.getReadPointer (ch) + frames, finite),
                       "N2-05 Wet: both fully Wet lanes are finite and audible after repair");
            std::printf ("  lane=%d hidden=%d cutoff=%.9g first=%.9g next_s2=%.9g\n",
                         lane, int (hidden), double (mb.getLiveCutoff (0)), double (first), double (lost[1]));
        }

    for (bool incoming : { false, true })
        for (bool split : { false, true })
            for (int lane : { 0, 1 })
            {
                // Exercise the block owner with a controlled last consumption
                // in each bank and in each leaf implementation separately.
                constexpr float unused = std::numeric_limits<float>::infinity();
                anamorph::MultibandWidth mb;
                mb.prepare (48000., frames);
                mb.setBandCount (3);
                mb.setCrossovers (900.f, 20000.f, 22000.f);
                mb.reset();
                if (incoming)
                {
                    mb.setCrossovers (3000.f, 20000.f, 22000.f);
                    juce::AudioBuffer<float> audio (2, frames);
                    audio.clear();
                    mb.processBlock (audio.getWritePointer (0), audio.getWritePointer (1), frames);
                }
                check (Tap::isFading (mb) == incoming, "N2-05 Wet premise: chosen bank remains eligible for consumption");
                auto& leaf = Tap::leaf (mb, incoming, 1, split);
                auto& upstream = Tap::leaf (mb, incoming, 0, true);
                auto& companion = Tap::leaf (mb, ! incoming, 1, split);
                const auto advance = [split] (auto& filter, int ch, float input) {
                    if (! split)
                        return filter.processSampleAllpass (ch, input);
                    float low = 0.f, high = 0.f;
                    filter.processSample (ch, input, low, high);
                    return low + high;
                };
                advance (leaf, 1 - lane, .021f);
                float low = 0.f, high = 0.f;
                upstream.processSample (lane, .033f, low, high);
                advance (companion, lane, -.073f);
                if (! split)
                    Tap::setSecondSection (leaf, lane, unused);
                const auto healthy = Tap::state (leaf, 1 - lane);
                const auto healthyUpstream = Tap::state (upstream, lane);
                const auto otherBank = Tap::state (companion, lane);
                const auto primed = [] (const auto& state, int sections) {
                    return std::all_of (state.begin(), state.begin() + sections,
                                       [] (float value) { return std::isfinite (value) && ! juce::exactlyEqual (value, 0.f); });
                };
                check (primed (healthy, split ? 4 : 2) && primed (healthyUpstream, 4) && primed (otherBank, split ? 4 : 2)
                           && ! exact (healthy, healthyUpstream) && ! exact (healthy, otherBank)
                           && ! exact (healthyUpstream, otherBank),
                       "N2-05 Wet premise: protected trajectories hold distinct finite nonzero consumed state");
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
                auto observed = anamorph::LR4Xover::Fault::valid;
                float last {};
                if (split)
                {
                    leaf.processSample<false, true> (lane, extreme, low, high, &observed);
                    last = low + high;
                }
                else
                    last = leaf.processSampleAllpass (lane, extreme, &observed);
                check (std::isfinite (last) && observed == anamorph::LR4Xover::Fault::stateLost,
                       "N2-05 Wet premise: diagnostic split or allpass contains lost state behind a finite sample");
                Tap::loseFirstSection (leaf, lane); // Exercise the retained-state audit independently.
#else
                const float last = advance (leaf, lane, extreme);
                const auto invalid = Tap::state (leaf, lane);
                check (std::isfinite (last) && ! std::isfinite (invalid[1]),
                       "N2-05 Wet premise: last split or allpass output is finite with invalid consumed state");
#endif
                check (mb.repairInvalidWetState (false), "N2-05 Wet: the eligible bank reports a consumed-state fault");
                const auto recovered = Tap::state (leaf, lane);
                check (std::all_of (recovered.begin(), recovered.begin() + (split ? 4 : 2), finite)
                           && (split || bits (recovered[3], unused))
                           && ! mb.repairInvalidWetState (false),
                       "N2-05 Wet: audit is repeatable and ignores the unused allpass section");
                check (exact (healthy, Tap::state (leaf, 1 - lane)), "N2-05 Wet: ladder audit preserves the healthy opposite lane");
                check (exact (healthyUpstream, Tap::state (upstream, lane)), "N2-05 Wet: ladder audit preserves the healthy upstream ladder");
                check (exact (otherBank, Tap::state (companion, lane)), "N2-05 Wet: ladder audit preserves the healthy companion bank");
            }
}

#if defined (ANAMORPH_LR4_DIAGNOSTIC)
static bool diagnosticMonoMakerContainsLoss (anamorph::MonoMaker maker)
{
    float left[] { .03f, .03f }, right[] { -.02f, -.02f };
    return maker.process (left, right, 2) && std::isfinite (left[0]) && std::isfinite (right[0])
        && std::isfinite (left[1]) && std::isfinite (right[1]);
}
#endif

static void gainOnlyMatchRejectsInvalidTap()
{
    std::puts ("N2-05: gain-only Match does not land on a structurally invalid Measure tap");
    constexpr int block = 64;
    constexpr float retainedDb = -6.f;
    anamorph::EngineParameters p;
    p.algorithm = anamorph::Algorithm::Haas;
    p.algoAmount = 0.f;
    p.mix = 0.f;
    p.monoMakerEnable = true;
    auto engine = std::make_unique<Engine>();
    engine->primeParameters (p);
    engine->prepare (48000., block);
    auto& matcher = engine.get()->*member (Matcher {});
    auto& gain = engine.get()->*member (AppliedMatch {});
    auto& maker = engine.get()->*member (MonoMakerOwner {});
    auto& state = ((maker.*member (MonoMakerSplit {})).*member (MonoMakerIntegrators {}))[0];
    juce::AudioBuffer<float> audio (2, block);
    const auto fill = [&] {
        for (int i = 0; i < block; ++i)
        {
            const auto x = static_cast<float> (i);
            audio.setSample (0, i, .22f * std::cos (.035f * x));
            audio.setSample (1, i, .12f * std::sin (.049f * x));
        }
    };
    juce::ScopedNoDenormals noDenormals;
    p.autoGainMatch = true;
    engine->setParameters (p);
    for (int b = 0; b < 12 && (engine.get()->*member (DuckPhase {})) > 0.f; ++b)
    {
        fill();
        engine->process (audio);
    }
    matcher.softReset();
    matcher.setDisplayedGainDb (retainedDb, true);
    const float retained = juce::Decibels::decibelsToGain (retainedDb);
    check (bits (engine.get()->*member (DuckPhase {}), 0.f) && ! engine->getAdoptedParameters().autoGainMatch
               && matcher.isResultMeasured() && ! matcher.isRecoveryConfirmationPending()
               && bits (gain.getCurrentValue(), 1.f) && ! bits (gain.getCurrentValue(), retained),
           "N2-05 landing premise: gain-only enable is at the bottom with a distinct retained result");
    const double beforeDry = matcher.*member (DryEnergy {}), beforeWet = matcher.*member (WetEnergy {});
    const auto finite = [] (const auto& buffer, int lane) {
        const auto* samples = buffer.getReadPointer (lane);
        return std::all_of (samples, samples + block, [] (float x) { return std::isfinite (x); });
    };
    state = std::numeric_limits<float>::infinity();
    auto tappedMaker = maker;
    fill();
    juce::AudioBuffer<float> tap (audio);
    const bool makerFault = tappedMaker.process (tap.getWritePointer (0), tap.getWritePointer (1), block);
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    check (makerFault && finite (tap, 0) && finite (tap, 1),
           "N2-05 landing premise: diagnostic Mono Maker reports loss while containing its tap");
#else
    check (! makerFault && ! finite (tap, 0) && ! finite (tap, 1),
           "N2-05 landing premise: production Mono Maker emits a nonfinite tap with no fault flag");
#endif
    auto ordinaryGain = gain;
    ordinaryGain.setTargetValue (retained);
    for (int i = 0; i < block; ++i) ordinaryGain.getNextValue();
    const float expectedHeld = ordinaryGain.getCurrentValue();
    engine->process (audio);
    check (engine->getAdoptedParameters().autoGainMatch && finite (audio, 0) && finite (audio, 1),
           "N2-05: the actual gain-only bottom consumes the fault without publishing nonfinite output");
    check (juce::exactlyEqual (matcher.*member (DryEnergy {}), beforeDry)
               && juce::exactlyEqual (matcher.*member (WetEnergy {}), beforeWet)
               && matcher.isRecoveryConfirmationPending() && ! matcher.isResultMeasured()
               && bits (matcher.getMatchGainDb(), 0.f),
           "N2-05: the invalid tap contributes no Measure evidence and revokes the former result");
    const float held = gain.getCurrentValue();
    check ((engine.get()->*member (MatchHold {})) && ! gain.isSmoothing() && bits (held, expectedHeld)
               && bits (gain.getTargetValue(), held) && ! bits (held, retained),
           "N2-05: gain-only engage cannot snap to the old result on an invalid Measure tap");
    fill();
    engine->process (audio);
    check (finite (audio, 0) && finite (audio, 1) && ! (engine.get()->*member (MatchHold {}))
               && (matcher.*member (DryEnergy {})) > beforeDry && (matcher.*member (WetEnergy {})) > beforeWet
               && gain.isSmoothing() && ! bits (gain.getCurrentValue(), gain.getTargetValue()),
           "N2-05: the next valid interval resumes Measure and ordinary gain smoothing without a landing");
    std::printf ("  Mono Maker reported=%d retained=%.9g held=%.9g expected=%.9g next=%.9g / %.9g\n",
                 int (makerFault), double (retained), double (held), double (expectedHeld),
                 double (gain.getCurrentValue()), double (gain.getTargetValue()));
}

static void outerBufferRetainsOnlyValidMeasure()
{
    std::puts ("N2-05: an oversized buffer commits only intact Measure authority");
    constexpr int block = 64;
    constexpr int slot = 0;
    constexpr std::uint32_t visit = 2;
    constexpr float extreme = 2.0e38f;
    anamorph::EngineParameters p;
    p.algorithm = anamorph::Algorithm::Haas;
    p.algoAmount = 0.f;
    p.width = 2.f;
    p.mix = 0.f;
    const auto stage = [&] {
        auto engine = std::make_unique<Engine>();
        engine->primeParameters (p);
        engine->prepare (48000., block);
        engine->publishMatchAuthority (visit, slot);
        engine->setParametersFrom ([&] { return p; });
        check (engine->getMatchPublication().visit == 0 && ! engine->isMatchResultMeasured(),
               "N2-05 outer premise: the unmeasured destination is staged without publication authority");
        return engine;
    };
    const auto energies = [] (const Engine& engine) {
        const auto& match = engine.*member (Matcher {});
        return std::array { match.*member (DryEnergy {}), match.*member (WetEnergy {}) };
    };
    const auto equalEnergy = [] (const auto& a, const auto& b) {
        return juce::exactlyEqual (a[0], b[0]) && juce::exactlyEqual (a[1], b[1]);
    };
    const auto fillOverflow = [] (juce::AudioBuffer<float>& audio, int start) {
        for (int i = start; i < audio.getNumSamples(); ++i)
        {
            audio.setSample (0, i, extreme);
            audio.setSample (1, i, -extreme);
        }
    };
    const auto exactOverflowDry = [] (const juce::AudioBuffer<float>& audio, int start) {
        bool exact = true;
        for (int i = start; i < audio.getNumSamples(); ++i)
            exact &= bits (audio.getSample (0, i), extreme) && bits (audio.getSample (1, i), -extreme);
        return exact;
    };
    auto prefix = stage();
    auto retained = stage();
    auto unqualified = stage();
    auto structural = stage();
    juce::AudioBuffer<float> silence (2, block), late (2, 2 * block), onlyFaults (2, 2 * block);
    silence.clear();
    late.clear();
    fillOverflow (late, block);
    fillOverflow (onlyFaults, 0);
    auto wetLeft = late.getSample (0, block), wetRight = late.getSample (1, block);
    anamorph::applyWidth (wetLeft, wetRight, retained->getAdoptedParameters().width);
    check (! std::isfinite (wetLeft) && ! std::isfinite (wetRight),
           "N2-05 outer premise: finite opposing input overflows both Wet samples in the actual Width kernel");

    juce::ScopedNoDenormals noDenormals;
    const auto initial = energies (*prefix);
    prefix->process (silence);
    const auto accepted = prefix->getMatchPublication();
    const auto acceptedEnergy = energies (*prefix);
    check (accepted.visit == visit && ! accepted.recoveryConfirmationPending && ! prefix->isMatchResultMeasured()
               && acceptedEnergy[0] < initial[0] && acceptedEnergy[1] < initial[1],
           "N2-05 outer premise: the actual silent prefix advances Measure and qualifies the unmeasured destination");

    const auto sameResult = [&] (const Engine& engine) {
        const auto publication = engine.getMatchPublication();
        return bits (publication.gainDb, accepted.gainDb)
            && publication.recoveryConfirmationPending == accepted.recoveryConfirmationPending;
    };
    struct Observation
    {
        int calls = 0;
        anamorph::LoudnessMatch::Publication publication {};
        std::array<double, 2> energy {};
    };
    const auto observe = [] (Engine& engine, Observation& observation) {
        engine.*member (BetweenSlicesContext {}) = &observation;
        engine.*member (BetweenSlicesObserver {}) = [] (const Engine& e, void* context) noexcept {
            auto& observed = *static_cast<Observation*> (context);
            ++observed.calls;
            observed.publication = e.getMatchPublication();
            const auto& match = e.*member (Matcher {});
            observed.energy = { match.*member (DryEnergy {}), match.*member (WetEnergy {}) };
        };
    };
    const auto prefixStillPrivate = [&] (const Observation& observed) {
        return observed.calls == 1 && observed.publication.visit == 0
            && bits (observed.publication.gainDb, accepted.gainDb)
            && observed.publication.recoveryConfirmationPending == accepted.recoveryConfirmationPending
            && equalEnergy (observed.energy, acceptedEnergy);
    };
    Observation containedBoundary;
    observe (*retained, containedBoundary);
    retained->process (late);
    check (prefixStillPrivate (containedBoundary),
           "N2-05 outer: accepted prefix remains unpublished before the contained suffix of the real buffer");
    check (exactOverflowDry (late, block) && equalEnergy (energies (*retained), acceptedEnergy)
               && sameResult (*retained) && retained->getMatchPublication().visit == visit,
           "N2-05 outer: a contained Wet suffix preserves exactly the valid prefix's Measure and owner");

    unqualified->process (onlyFaults);
    check (exactOverflowDry (onlyFaults, 0) && equalEnergy (energies (*unqualified), initial)
               && sameResult (*unqualified) && unqualified->getMatchPublication().visit == 0,
           "N2-05 outer: contained Wet faults cannot create Measure authority without a valid prefix");
    unqualified->process (silence);
    check (unqualified->getMatchPublication().visit == visit && sameResult (*unqualified)
               && equalEnergy (energies (*unqualified), acceptedEnergy),
           "N2-05 outer: the next valid unmeasured buffer qualifies the previously blocked destination");

    late.clear();
    late.setSample (0, late.getNumSamples() - 1, std::numeric_limits<float>::infinity());
    Observation structuralBoundary;
    observe (*structural, structuralBoundary);
    structural->process (late);
    check (prefixStillPrivate (structuralBoundary),
           "N2-05 outer: accepted prefix remains unpublished before the structural suffix of the real buffer");
    const auto invalidated = structural->getMatchPublication();
    check (bits (late.getSample (0, late.getNumSamples() - 1), 0.f) && invalidated.visit == 0
               && invalidated.recoveryConfirmationPending && bits (invalidated.gainDb, 0.f)
               && equalEnergy (energies (*structural), initial),
           "N2-05 outer: a later structural fault invalidates earlier evidence before any visit can commit");
    structural->process (silence);
    const auto resumed = structural->getMatchPublication();
    check (resumed.visit == visit && resumed.recoveryConfirmationPending && bits (resumed.gainDb, 0.f)
               && equalEnergy (energies (*structural), acceptedEnergy),
           "N2-05 outer: valid processing resumes while recovery confirmation remains required");
}

static void finalOutputRecoveryAndMatch()
{
    gainOnlyMatchRejectsInvalidTap();
    std::puts ("N2-05: structural final-output recovery clears Measure evidence");
    constexpr int frames = 128;
    anamorph::EngineParameters params;
    params.mix = 0.0f;
    params.monoMakerEnable = true;
    auto engine = std::make_unique<Engine>();
    engine->primeParameters (params);
    engine->prepare (48000.0, frames);
    auto& matcher = engine.get()->*member (Matcher {});
    matcher.restoreUnmeasured (-6.0f, { 0.25, -1.5 });
    auto& maker = engine.get()->*member (MonoMakerOwner {});
    auto& split = maker.*member (MonoMakerSplit {});
    auto& state = (split.*member (MonoMakerIntegrators {}))[0];
    state = std::numeric_limits<float>::infinity();
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    check (diagnosticMonoMakerContainsLoss (maker), "N2-05 premise: diagnostic Mono Maker reports a locally contained loss");
#endif

    juce::AudioBuffer<float> audio (2, frames);
    for (int i = 0; i < frames; ++i)
    {
        audio.setSample (0, i, 0.03f);
        audio.setSample (1, i, -0.02f);
    }
#if ! defined (ANAMORPH_LR4_DIAGNOSTIC)
    const auto input = audio;
#endif
    juce::ScopedNoDenormals noDenormals;
    engine->process (audio);
    const auto& reference = engine.get()->*member (MatchReference {});
    check (bits (reference.getSample (0, 0), 0.03f) && bits (reference.getSample (1, 0), -0.02f),
           "N2-05: injected Mono Maker fault leaves the measurement reference valid");
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    check (std::isfinite (state) && audio.getMagnitude (0, 0, frames) > 0.01f
               && audio.getMagnitude (1, 0, frames) > 0.01f,
           "N2-05: diagnostic Mono Maker contains loss without discarding valid later frames");
#else
    check (bits (state, 0.f) && bits (audio.getMagnitude (0, 0, frames), 0.f)
               && bits (audio.getMagnitude (1, 0, frames), 0.f),
           "N2-05: the final guard scrubs the injected output and resets Mono Maker");
#endif
    const auto evidence = matcher.getEvidence();
    check (bits (engine->getMatchGainDb(), 0.f) && ! matcher.isResultMeasured()
               && juce::exactlyEqual (evidence.share, 0.0) && juce::exactlyEqual (evidence.sum, 0.0),
           "N2-05: the structural reset clears the display and pre-fault Measure evidence");

#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    // The contained leaf has already rendered the remainder of the fault block.
    // Exercise its continued history with audible input instead of settled mono DC.
    auto continuation = maker;
    for (int i = 0; i < frames; ++i)
    {
        const auto sample = static_cast<float> (i);
        audio.setSample (0, i, .07f * std::sin (.23f * sample));
        audio.setSample (1, i, .04f * std::cos (.31f * sample));
    }
    juce::AudioBuffer<float> expected (audio);
    const bool repeatFault = continuation.process (expected.getWritePointer (0), expected.getWritePointer (1), frames);
#else
    audio.makeCopyOf (input);
#endif
    engine->process (audio);
    bool finite = true;
    for (int lane : { 0, 1 })
        for (int i = 0; i < frames; ++i)
            finite &= std::isfinite (audio.getSample (lane, i));
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
    const float leftPeak = audio.getMagnitude (0, 0, frames), rightPeak = audio.getMagnitude (1, 0, frames);
    const auto sameLane = [&] (int lane) {
        return std::memcmp (audio.getReadPointer (lane), expected.getReadPointer (lane), frames * sizeof (float)) == 0;
    };
    std::printf ("  continued Mono Maker: peaks %.9g / %.9g, repeat fault=%d, exact lanes=%d / %d\n",
                 double (leftPeak), double (rightPeak), int (repeatFault), int (sameLane (0)), int (sameLane (1)));
    check (finite && ! repeatFault && leftPeak > .01f && rightPeak > .01f && sameLane (0) && sameLane (1),
           "N2-05: ordinary input resumes after the contained Mono Maker fault with exact continued history");
#else
    check (finite && audio.getMagnitude (0, 0, frames) > 0.01f,
           "N2-05: ordinary input resumes after the structural reset");
#endif

    // A fault after the Measure tap still reaches the final guard.
    auto postMeasureFault = std::make_unique<Engine>();
    params.monoMakerEnable = false;
    postMeasureFault->primeParameters (params);
    postMeasureFault->prepare (48000.0, frames);
    auto& confirmed = postMeasureFault.get()->*member (Matcher {});
    confirmed.setDisplayedGainDb (-6.f, true);
    auto& aligned = postMeasureFault.get()->*member (AlignedHistory {});
    const int untouchedSlot = aligned.getNumSamples() - 1;
    aligned.setSample (0, untouchedSlot, 0.25f);
    (postMeasureFault.get()->*member (OutputGain {})).setCurrentAndTargetValue (std::numeric_limits<float>::infinity());
    audio.clear();
    postMeasureFault->process (audio);
    check (untouchedSlot >= frames && bits (aligned.getSample (0, untouchedSlot), 0.f),
           "N2-05: an output-only fault reaches the structural reset after valid Measure inputs");
    check (confirmed.isResultMeasured() && bits (confirmed.getMatchGainDb(), -6.f),
           "N2-05: the structural guard retains the confirmed result when the Measure inputs remain valid");
}

static void consecutiveMatchFaults()
{
    std::puts ("N2-05: invalidate the obsolete applied target after structural Measure recovery");
    constexpr int block = 64;
    constexpr float confirmedDb = -6.f;
    const float obsoleteTarget = juce::Decibels::decibelsToGain (confirmedDb);
    constexpr float beforeFault = .625f;
    constexpr float invalid = std::numeric_limits<float>::infinity();
    static_assert (std::bit_cast<std::uint32_t> (invalid) == 0x7f800000u);
    using Factor = anamorph::OversampleFactor;
    juce::ScopedNoDenormals noDenormals;

    for (auto factor : { Factor::Off, Factor::x4 })
        for (int lane : { 0, 1 })
        {
            auto engine = std::make_unique<Engine>();
            auto mixZero = std::make_unique<Engine>();
            anamorph::EngineParameters p;
            p.algorithm = anamorph::Algorithm::Chorus;
            p.algoAmount = 0.f;
            p.chorusDepth = 0.f;
            p.mix = 0.f;
            p.monoMakerEnable = true;
            p.autoGainMatch = true;
            p.oversample = factor;
            p.driveDb = factor == Factor::Off ? 0.f : 3.f;
            engine->primeParameters (p);
            engine->prepare (48000., block);
            mixZero->primeParameters (p);
            mixZero->prepare (48000., block);

            juce::AudioBuffer<float> audio (2, block), zeroAudio (2, block), expectedDry (2, block);
            juce::AudioBuffer<float> wetReference (2, block);
            std::unique_ptr<Engine> healthyWet;
            const int latency = engine->getLatencySamples();
            juce::AudioBuffer<float> inputDelay (2, juce::jmax (1, latency));
            inputDelay.clear();
            int inputWrite = 0;
            int frame = 0;
            const auto render = [&] (bool silent = false) {
                for (int i = 0; i < block; ++i, ++frame)
                {
                    audio.setSample (0, i, silent ? 0.f : .125f * std::cos (.0625f * static_cast<float> (frame)));
                    audio.setSample (1, i, silent ? 0.f : -.25f * std::cos (.09375f * static_cast<float> (frame)));
                    for (int ch : { 0, 1 })
                    {
                        const auto sample = audio.getSample (ch, i);
                        expectedDry.setSample (ch, i, latency == 0 ? sample : inputDelay.getSample (ch, inputWrite));
                        inputDelay.setSample (ch, inputWrite, sample);
                    }
                    if (++inputWrite >= inputDelay.getNumSamples()) inputWrite = 0;
                }
                zeroAudio.makeCopyOf (audio, true);
                if (healthyWet != nullptr)
                    wetReference.makeCopyOf (audio, true);
                engine->process (audio);
                mixZero->process (zeroAudio);
                if (healthyWet != nullptr)
                    healthyWet->process (wetReference);
            };
            const auto finiteAudio = [&] {
                for (int ch = 0; ch < 2; ++ch)
                    for (int i = 0; i < block; ++i)
                        if (! std::isfinite (audio.getSample (ch, i)))
                            return false;
                return true;
            };
            for (int b = 0; b < 8; ++b) render();
            auto& matcher = engine.get()->*member (Matcher {});
            auto& applied = engine.get()->*member (AppliedMatch {});
            auto& maker = engine.get()->*member (MonoMakerOwner {});
            auto& chorus = engine.get()->*member (Modulation {});
            matcher.setDisplayedGainDb (confirmedDb, true);
            applied.setCurrentAndTargetValue (beforeFault);
            applied.setTargetValue (obsoleteTarget);
            (mixZero.get()->*member (Matcher {})).setDisplayedGainDb (confirmedDb, true);
            auto& zeroGain = mixZero.get()->*member (AppliedMatch {});
            zeroGain.setCurrentAndTargetValue (beforeFault);
            zeroGain.setTargetValue (obsoleteTarget);
            auto expectedGain = applied;
            for (int i = 0; i < block; ++i)
                expectedGain.getNextValue();
            const float heldGain = expectedGain.getCurrentValue();
            check (matcher.isResultMeasured() && ! (engine.get()->*member (InputSilent {}))
                       && (engine.get()->*member (OS {})) == (factor != Factor::Off)
                       && ! bits (heldGain, obsoleteTarget) && ! bits (heldGain, beforeFault),
                   "N2-05 premise: verified non-unity gain and continuous audible processing");

            auto& makerState = ((maker.*member (MonoMakerSplit {})).*member (MonoMakerIntegrators {}))[lane];
            makerState = invalid;
            auto& zeroMaker = mixZero.get()->*member (MonoMakerOwner {});
            ((zeroMaker.*member (MonoMakerSplit {})).*member (MonoMakerIntegrators {}))[lane] = invalid;
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
            check (diagnosticMonoMakerContainsLoss (maker), "N2-05 premise: diagnostic Mono Maker contains the original fault");
#endif
            render();
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
            check (std::isfinite (makerState) && audio.getMagnitude (0, 0, block) > 0.01f
                       && audio.getMagnitude (1, 0, block) > 0.01f && ! matcher.isResultMeasured(),
                   "N2-05: contained Mono Maker loss reaches Match while later frames stay audible");
#else
            check (bits (makerState, 0.f) && bits (audio.getMagnitude (0, 0, block), 0.f)
                       && bits (audio.getMagnitude (1, 0, block), 0.f) && ! matcher.isResultMeasured(),
                   "N2-05: injected Mono Maker fault reaches the structural guard and invalidates Measure");
#endif
            check (bits (applied.getTargetValue(), heldGain) && bits (applied.getCurrentValue(), heldGain)
                       && ! applied.isSmoothing() && bits (matcher.getMatchGainDb(), 0.f),
                   "N2-05: structural recovery holds the presented gain and clears the obsolete target and result");

            const auto delay = lane == 0 ? member (LeftDelay {}) : member (RightDelay {});
            const auto cursor = lane == 0 ? member (LeftCursor {}) : member (RightCursor {});
            const auto mask = chorus.*member (DelayMask {});
            const auto base = static_cast<int> (chorus.*member (ChorusBase {}));
            auto& zeroChorus = mixZero.get()->*member (Modulation {});
            for (int repeat = 0; repeat < 3; ++repeat)
            {
                const auto slot = static_cast<size_t> (((chorus.*cursor) - base) & mask);
                (chorus.*delay)[slot] = invalid;
                const auto zeroSlot = static_cast<size_t> (((zeroChorus.*cursor) - base) & mask);
                (zeroChorus.*delay)[zeroSlot] = invalid;
                auto dryMaker = maker;
                const bool silent = repeat == 1;
                if (silent)
                {
                    p.haasDelayMs = 7.f; // A derived-state update while Chorus owns the Wet path.
                    engine->setParameters (p);
                    mixZero->setParameters (p);
                    check (bits (applied.getTargetValue(), heldGain),
                           "N2-05: an unrelated derived update does not consume the reset publication");
                }
                check ((engine.get()->*member (InputSilent {})) == (repeat == 2),
                       "N2-05 premise: only the third contained fault is a silence-to-audio edge");
                render (silent);
                const auto evidence = matcher.getEvidence();
                check (bits ((chorus.*delay)[slot], 0.f) && bits (matcher.getMatchGainDb(), 0.f)
                           && ! matcher.isResultMeasured() && juce::exactlyEqual (evidence.share, 0.)
                           && juce::exactlyEqual (evidence.sum, 0.),
                       "N2-05: the consumed Wet fault rejects Measure without restoring its evidence");

                // expectedDry was captured from input before either Engine processed.
                dryMaker.process (expectedDry.getWritePointer (0), expectedDry.getWritePointer (1), block);
                bool exact = true;
                for (int i = 0; i < block; ++i)
                {
                    for (int ch = 0; ch < 2; ++ch)
                        exact &= bits (audio.getSample (ch, i), expectedDry.getSample (ch, i) * heldGain);
                }
                check (bits (applied.getTargetValue(), heldGain)
                           && bits (applied.getCurrentValue(), heldGain) && ! applied.isSmoothing(),
                       "N2-05: rejected intervals cannot revive the target or promote the held gain to a landing");
                check (finiteAudio() && exact, "N2-05: Mix-zero audio follows the repaired gain trajectory");
            }

            render();
            check (finiteAudio() && applied.isSmoothing()
                       && ! bits (applied.getCurrentValue(), applied.getTargetValue())
                       && (matcher.*member (PreFaultMeasureWeight {})) < 1.0 && matcher.getEvidence().share > 0.0,
                   "N2-05: a valid measurement resumes the existing smoother without landing mid-audio");
            p.mix = .5f;
            engine->setParameters (p);
            bool noLostBlocks = true;
            for (int b = 0; b < 20; ++b)
            {
                render();
                noLostBlocks &= finiteAudio() && audio.getMagnitude (0, 0, block) > .01f
                                             && audio.getMagnitude (1, 0, block) > .01f;
            }
            check (noLostBlocks && bits ((engine.get()->*member (Mix {})).getCurrentValue(), .5f),
                   "N2-05: re-entering Mix after valid Measure loses no blocks");
            if (factor == Factor::x4)
            {
                // Match can legitimately react to Mix. Compare at unity so a
                // Match gain difference cannot masquerade as a Wet contribution.
                p.autoGainMatch = false;
                engine->setParameters (p);
                p.mix = 0.f;
                mixZero->setParameters (p);
                for (int b = 0; b < 32; ++b) render();
                float difference = 0.f;
                for (int ch : { 0, 1 })
                    for (int i = 0; i < block; ++i)
                        difference = std::max (difference, std::abs (audio.getSample (ch, i) - zeroAudio.getSample (ch, i)));
                check ((engine.get()->*member (OS {})) && (mixZero.get()->*member (OS {}))
                           && ! engine->getAdoptedParameters().autoGainMatch
                           && ! mixZero->getAdoptedParameters().autoGainMatch
                           && bits ((engine.get()->*member (Mix {})).getCurrentValue(), .5f)
                           && bits ((mixZero.get()->*member (Mix {})).getCurrentValue(), 0.f)
                           && finiteAudio() && difference > .001f,
                       "N2-05: x4 partial Mix re-entry differs from the event-matched Dry control");
            }
            // Render from the same recovered engine at the exact Wet endpoint.
            // Nonzero Drive distinguishes it from a selector stuck on Dry.
            p.autoGainMatch = false;
            p.driveDb = 6.f;
            p.mix = 1.f;
            engine->setParameters (p);
            healthyWet = std::make_unique<Engine>();
            healthyWet->primeParameters (p);
            healthyWet->prepare (48000., block);
            p.mix = 0.f;
            mixZero->setParameters (p);
            for (int b = 0; b < 96; ++b) render();
            for (int ch : { 0, 1 })
            {
                float fromDry = 0.f, fromWet = 0.f;
                for (int i = 0; i < block; ++i)
                {
                    fromDry = std::max (fromDry, std::abs (audio.getSample (ch, i) - zeroAudio.getSample (ch, i)));
                    fromWet = std::max (fromWet, std::abs (audio.getSample (ch, i) - wetReference.getSample (ch, i)));
                }
                check (bits ((engine.get()->*member (Mix {})).getCurrentValue(), 1.f)
                           && ! engine->getAdoptedParameters().autoGainMatch && finiteAudio()
                           && audio.getMagnitude (ch, 0, block) > .01f && fromDry > .001f && fromWet < .0001f,
                       "N2-05: recovered fully Wet output matches a healthy control on each lane");
            }
            std::printf ("  lane=%d factor=%u pre-fault target=%.9g held gain=%.9g final target=%.9g\n", lane,
                         factor == Factor::Off ? 1u : 4u, double (obsoleteTarget), double (heldGain),
                         double (applied.getTargetValue()));
        }
}

static void measureResumesGainWithoutLanding()
{
    constexpr int block = 64;
    constexpr double silencePower = 1.e-6;
    using Factor = anamorph::OversampleFactor;
    juce::ScopedNoDenormals noDenormals;
    for (auto factor : { Factor::Off, Factor::x4 })
        for (int lane : { 0, 1 })
            for (bool quietDry : { true, false })
            {
                anamorph::EngineParameters p;
                p.algorithm = anamorph::Algorithm::Haas;
                p.algoAmount = 0.f;
                p.mix = 1.f;
                p.monoMakerEnable = true;
                p.oversample = factor;
                auto subject = std::make_unique<Engine>();
                auto unity = std::make_unique<Engine>();
                for (auto* e : { subject.get(), unity.get() })
                {
                    p.autoGainMatch = e == subject.get();
                    e->primeParameters (p);
                    e->prepare (48000., block);
                }
                juce::AudioBuffer<float> audio (2, block), reference (2, block);
                int frame = 0;
                const auto render = [&] (float amplitude) {
                    for (int i = 0; i < block; ++i, ++frame)
                    {
                        const auto x = static_cast<float> (frame);
                        audio.setSample (0, i, amplitude * std::sin (.17f * x));
                        audio.setSample (1, i, .7f * amplitude * std::cos (.21f * x));
                    }
                    reference.makeCopyOf (audio, true);
                    subject->process (audio);
                    unity->process (reference);
                };
                render (0.f);
                auto& gain = subject.get()->*member (AppliedMatch {});
                auto& matcher = subject.get()->*member (Matcher {});
                check (bits (gain.getCurrentValue(), 1.f) && bits (matcher.getMatchGainDb(), 0.f),
                       "N2-05 premise: Match starts at settled unity");
                for (auto* e : { subject.get(), unity.get() })
                {
                    auto& maker = e->*member (MonoMakerOwner {});
                    ((maker.*member (MonoMakerSplit {})).*member (MonoMakerIntegrators {}))[lane]
                        = std::numeric_limits<float>::infinity();
                }
                render (0.f);
                check ((subject.get()->*member (MatchHold {})) && ! matcher.isResultMeasured(),
                       "N2-05 premise: a structural Mono Maker fault discards Measure authority");

                p.driveDb = 24.f;
                for (auto* e : { subject.get(), unity.get() })
                {
                    p.autoGainMatch = e == subject.get();
                    e->setParameters (p);
                }
                for (int b = 0; b < 80; ++b) render (0.f);
                const auto prediction = matcher.getMatchGainDb();
                check (prediction < -1.f && (matcher.*member (DryEnergy {})) < silencePower
                           && (matcher.*member (WetEnergy {})) < silencePower
                           && (subject.get()->*member (MatchHold {})) && bits (gain.getTargetValue(), 1.f),
                       "N2-05: predictor-only publication during valid silence keeps the recovery hold");

                bool observed = false;
                frame = 0;
                for (int b = 0; b < 24 && ! observed; ++b)
                {
                    const bool beforeSilent = subject.get()->*member (InputSilent {});
                    auto expected = gain;
                    render (quietDry ? .00055f : .075f);
                    const double dry = matcher.*member (DryEnergy {}), wet = matcher.*member (WetEnergy {});
                    observed = wet >= silencePower;
                    if (! observed)
                        continue;
                    const auto reading = matcher.getMatchGainDb();
                    const auto evidence = matcher.getEvidence();
                    const auto target = juce::Decibels::decibelsToGain (reading);
                    check (std::isfinite (reading) && ! bits (reading, prediction) && ! matcher.isResultMeasured()
                               && (quietDry ? dry < silencePower && juce::exactlyEqual (evidence.share, 0.)
                                            : dry >= silencePower && evidence.share > 0.)
                               && beforeSilent && (subject.get()->*member (InputSilent {})) == quietDry,
                           "N2-05 premise: fresh Measure is provisional on quiet Dry or the first audible edge");
                    expected.setTargetValue (target);
                    bool exact = true;
                    for (int i = 0; i < block; ++i)
                    {
                        const auto sampleGain = expected.getNextValue();
                        for (int ch : { 0, 1 })
                            exact &= bits (audio.getSample (ch, i), reference.getSample (ch, i) * sampleGain);
                    }
                    check (!(subject.get()->*member (MatchHold {})) && gain.isSmoothing()
                               && bits (gain.getTargetValue(), target) && bits (gain.getCurrentValue(), expected.getCurrentValue())
                               && exact && audio.getMagnitude (lane, 0, block) > .001f,
                           "N2-05: Measure releases into the original per-sample gain trajectory without snapping");
                    std::printf ("  lane=%d x%d quiet=%d Dry/Wet=%.9g/%.9g share=%.9g dB=%.8g gain=%.8g -> %.8g\n",
                                 lane, factor == Factor::Off ? 1 : 4, int (quietDry), dry, wet, evidence.share,
                                 double (reading), double (gain.getCurrentValue()), double (target));
                }
                check (observed, "N2-05: test audio actually reaches the Measure gate");
                if (! quietDry)
                    continue;

                // The next audible edge occurs after the presentation hold has
                // already ended. Compare to the same smoother one sample at a time.
                for (int edge = 0; edge < 2; ++edge)
                {
                    if (edge != 0)
                        for (int b = 0; b < 4; ++b) render (0.f);
                    const auto before = matcher.getEvidence();
                    const bool wasSilent = subject.get()->*member (InputSilent {});
                    auto expected = gain;
                    render (.075f);
                    const auto publication = matcher.getPublication();
                    const auto target = juce::Decibels::decibelsToGain (publication.gainDb);
                    expected.setTargetValue (target);
                    bool exact = true;
                    for (int i = 0; i < block; ++i)
                    {
                        const auto perSample = expected.getNextValue();
                        for (int ch : { 0, 1 })
                            exact &= bits (audio.getSample (ch, i), reference.getSample (ch, i) * perSample);
                    }
                    check (wasSilent && ! (subject.get()->*member (InputSilent {}))
                               && ! (subject.get()->*member (MatchHold {})) && ! matcher.isResultMeasured()
                               && publication.recoveryConfirmationPending && matcher.getEvidence().share > before.share,
                           "N2-05: a later audible edge still has only provisional recovery evidence");
                    check (gain.isSmoothing() && bits (gain.getTargetValue(), target)
                               && bits (gain.getCurrentValue(), expected.getCurrentValue()) && exact,
                           "N2-05: later provisional edges preserve the independent per-sample smoother");
                }
                for (int b = 0; b < 2400 && ! matcher.isResultMeasured(); ++b) render (.075f);
                check (matcher.isResultMeasured() && ! matcher.getPublication().recoveryConfirmationPending,
                       "N2-05: fresh confirmed Measure restores landing authority");
            }
}

static void abMatchRestoreOverridesRecoveryHold()
{
    using Factor = anamorph::OversampleFactor;
    constexpr int block = 64;
    constexpr float rememberedDb = -6.f;
    for (auto factor : { Factor::Off, Factor::x4 })
    {
        anamorph::EngineParameters p;
        p.algoAmount = 0.f;
        p.driveDb = 3.f;
        p.mix = 1.f;
        p.autoGainMatch = true;
        p.monoMakerEnable = true;
        p.oversample = factor;
        auto engine = std::make_unique<Engine>();
        engine->primeParameters (p);
        engine->prepare (48000., block);
        juce::AudioBuffer<float> silence (2, block);
        const auto render = [&] (int blocks) {
            for (int b = 0; b < blocks; ++b)
            {
                silence.clear();
                engine->process (silence);
            }
        };
        engine->injectMatchGainDb (rememberedDb);
        render (1);
        engine->requestAbSwitch (0, 1);
        engine->setParameters (p);
        render (80);
        auto& maker = engine.get()->*member (MonoMakerOwner {});
        ((maker.*member (MonoMakerSplit {})).*member (MonoMakerIntegrators {}))[0]
            = std::numeric_limits<float>::infinity();
        render (1);
        check ((engine.get()->*member (MatchHold {})) && ! engine->isMatchResultMeasured(),
               "N2-05 premise: a structural fault on slot B enters the recovery hold");

        engine->requestAbSwitch (1, 0);
        engine->setParameters (p);
        render (80);
        const auto& gain = engine.get()->*member (AppliedMatch {});
        const float rememberedGain = juce::Decibels::decibelsToGain (rememberedDb);
        check (!(engine.get()->*member (MatchHold {})) && engine->isMatchResultMeasured()
                   && bits (engine->getMatchGainDb(), rememberedDb)
                   && bits (gain.getCurrentValue(), rememberedGain) && bits (gain.getTargetValue(), rememberedGain),
               "N2-05: explicit A/B restore lands the remembered result through a recovery hold");
    }
}

static void recoverDirectEngineCutoff()
{
    constexpr int block = 128;
    juce::ScopedNoDenormals noDenormals;
    for (int scenario : { 0, 1, 2 })
    {
        const bool duringFade = scenario == 1;
        const bool waitForPeerGlide = scenario == 2;
        constexpr float invalid = std::numeric_limits<float>::quiet_NaN();
        static_assert ((std::bit_cast<std::uint32_t> (invalid) & 0x7fc00000u) == 0x7fc00000u);
        anamorph::EngineParameters p;
        p.algorithm = anamorph::Algorithm::Haas;
        p.algoAmount = 0.f;
        p.mix = 0.f;
        p.mbEnable = true;
        p.mbBands = duringFade || waitForPeerGlide ? 3 : 2;
        p.mbWidthLow = .25f;
        p.mbFreqLow = duringFade ? 200.f : invalid;
        p.mbFreqMid = 900.f;
        p.autoGainMatch = true;
        auto subject = std::make_unique<Engine>();
        subject->primeParameters (p);
        subject->prepare (48000., block);
        auto& mb = subject.get()->*member (CrossoverOwner {});
        auto& matcher = subject.get()->*member (Matcher {});
        juce::AudioBuffer<float> audio (2, block);
        if (duringFade)
        {
            // Admit a large jump on the healthy split with a malformed first
            // cutoff in the incoming bank. Its 12 ms fade is still in flight.
            p.mbFreqMid = 5000.f;
            p.mbFreqLow = invalid;
            subject->setParameters (p);
        }
        audio.clear();
        subject->process (audio);
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
        using Tap = anamorph::WetRecoveryTestAccess;
        check (Tap::isFading (mb) == duringFade && std::isfinite (mb.getLiveCutoff (0)),
               "N2-05 premise: the diagnostic setter retains a valid cutoff and may fade a valid peer request");
        // Public diagnostic requests reject malformed bank targets. Inject loss
        // in the selected bank so the actual restart/survivor path is consumed.
        Tap::loseWetBank (mb, duringFade);
        const double beforeFault = matcher.*member (WetEnergy {});
        for (int i = 0; i < block; ++i)
        {
            audio.setSample (0, i, .0625f);
            audio.setSample (1, i, -.04f);
        }
        subject->process (audio);
        check (std::isfinite (mb.getLiveCutoff (0)) && juce::exactlyEqual (matcher.*member (WetEnergy {}), beforeFault),
               "N2-05: diagnostic Wet bank loss rejects Measure despite a usable restart or survivor");
#else
        check (duringFade ? bits (mb.getLiveCutoff (0), 200.f) && bits (mb.getLiveCutoff (1), 900.f)
                          : std::isnan (mb.getLiveCutoff (0)),
               "N2-05 premise: direct preparation poisons a split or admits it in the incoming bank");
#endif
        p.mbFreqLow = waitForPeerGlide ? 1300.f : 200.f;
        if (waitForPeerGlide)
        {
            // The next split is still at 900 Hz. Keep Mix zero while the
            // ordinary small-step glide makes the repaired slot eligible.
            p.mbFreqMid = 1600.f;
            subject->setParameters (p);
            audio.clear();
            subject->process (audio);
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
            check (std::isfinite (mb.getLiveCutoff (0)) && mb.getLiveCutoff (0) < mb.getLiveCutoff (1),
                   "N2-05: the diagnostic bank remains finite and ordered through a peer cutoff transition");
#else
            check (std::isnan (mb.getLiveCutoff (0)) && mb.getLiveCutoff (1) < 1300.f,
                   "N2-05: a restore waits for live neighbors without installing a misordered split");
            for (int b = 0; b < 192 && ! std::isfinite (mb.getLiveCutoff (0)); ++b)
            {
                audio.clear();
                subject->process (audio);
            }
            check (bits (mb.getLiveCutoff (0), 1300.f) && mb.getLiveCutoff (1) > 1300.f,
                   "N2-05: ordinary peer glide admits the repaired split without a new target");
#endif
        }
        p.mix = .5f;
        subject->setParameters (p);
        bool finite = true, heard = true;
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
        // After restart the retained 180 Hz target moves to 200 Hz through
        // the ordinary slew, unlike the production NaN slot repaired in place.
        const int observationBlocks = scenario == 0 ? 64 : 16;
        int arrivalBlock = 0;
#else
        constexpr int observationBlocks = 16;
#endif
        for (int b = 0; b < observationBlocks; ++b)
        {
            for (int i = 0; i < block; ++i)
            {
                const auto x = static_cast<float> (b * block + i);
                audio.setSample (0, i, .13f * std::sin (.095f * x));
                audio.setSample (1, i, -.22f * std::cos (.073f * x));
            }
            subject->process (audio);
            for (int ch : { 0, 1 })
            {
                heard &= audio.getMagnitude (ch, 0, block) > .01f;
                finite &= std::all_of (audio.getReadPointer (ch), audio.getReadPointer (ch) + block,
                                       [] (float sample) { return std::isfinite (sample); });
            }
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
            if (arrivalBlock == 0 && bits (mb.getLiveCutoff (0), p.mbFreqLow)) arrivalBlock = b + 1;
#endif
        }
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
        std::printf ("  cutoff scenario=%d destination block=%d/%d live=%.9g/%.9g target=%.9g/%.9g Mix=%.9g\n",
                     scenario, arrivalBlock, observationBlocks, double (mb.getLiveCutoff (0)), double (mb.getLiveCutoff (1)),
                     double (p.mbFreqLow), double (p.mbFreqMid), double ((subject.get()->*member (Mix {})).getCurrentValue()));
#endif
        check (bits (mb.getLiveCutoff (0), p.mbFreqLow) && (! duringFade || bits (mb.getLiveCutoff (1), 5000.f))
                   && bits ((subject.get()->*member (Mix {})).getCurrentValue(), .5f),
               "N2-05: the repaired split becomes live without resetting a valid destination");
        check (finite && heard && std::isfinite (matcher.getMatchGainDb())
                   && (matcher.*member (WetEnergy {})) > 1.e-6,
               "N2-05: finite target restores Wet and Measure without a reset or lost block");

        p.mix = 1.f;
        p.autoGainMatch = false;
        subject->setParameters (p);
        auto healthy = std::make_unique<Engine>();
        healthy->primeParameters (p);
        healthy->prepare (48000., block);
        juce::AudioBuffer<float> reference (2, block), input (2, block);
        for (int b = 0; b < 96; ++b)
        {
            for (int i = 0; i < block; ++i)
            {
                const auto x = static_cast<float> (b * block + i);
                audio.setSample (0, i, .13f * std::sin (.095f * x));
                audio.setSample (1, i, -.22f * std::cos (.073f * x));
            }
            input.makeCopyOf (audio, true);
            reference.makeCopyOf (audio, true);
            subject->process (audio);
            healthy->process (reference);
        }
        for (int ch : { 0, 1 })
        {
            bool valid = true;
            float fromDry = 0.f, fromWet = 0.f;
            for (int i = 0; i < block; ++i)
            {
                const float output = audio.getSample (ch, i);
                valid &= std::isfinite (output);
                fromDry = std::max (fromDry, std::abs (output - input.getSample (ch, i)));
                fromWet = std::max (fromWet, std::abs (output - reference.getSample (ch, i)));
            }
            check (bits ((subject.get()->*member (Mix {})).getCurrentValue(), 1.f)
                       && ! subject->getAdoptedParameters().autoGainMatch && valid
                       && audio.getMagnitude (ch, 0, block) > .01f && fromDry > .001f && fromWet < .0001f,
                   "N2-05: restored cutoff yields independent non-silent fully Wet output on each lane");
        }
    }
}

static void outputBalanceRetainsMeasureAnalysis()
{
    std::puts ("N2-05: late output faults preserve valid analysis during the following silence");
    constexpr int block = 128;
    anamorph::EngineParameters p;
    p.algoAmount = 0.f;
    p.width = 0.f;
    p.mix = .5f;
    p.autoGainMatch = true;
    auto subject = std::make_unique<Engine>();
    auto peer = std::make_unique<Engine>();
    for (auto* e : { subject.get(), peer.get() })
    {
        e->primeParameters (p);
        e->prepare (48000., block);
    }
    juce::AudioBuffer<float> audio (2, block);
    const auto render = [&] (Engine& engine, int b, bool silence) {
        audio.clear();
        if (! silence)
            for (int i = 0; i < block; ++i)
            {
                const auto x = static_cast<float> (b * block + i);
                audio.setSample (0, i, .23f * std::sin (.073f * x));
                audio.setSample (1, i, .13f * std::cos (.051f * x));
            }
        engine.process (audio);
    };
    juce::ScopedNoDenormals noDenormals;
    for (int b = 0; b < 48; ++b)
        for (auto* e : { subject.get(), peer.get() }) render (*e, b, false);
    auto& a = subject.get()->*member (Matcher {});
    auto& b = peer.get()->*member (Matcher {});
    a.setDisplayedGainDb (a.getMatchGainDb(), true);
    b.setDisplayedGainDb (b.getMatchGainDb(), true);
    auto& output = subject.get()->*member (OutputBalance {});
    output.setCurrentAndTargetValue (std::numeric_limits<float>::infinity());
    auto& ring = subject.get()->*member (AlignedHistory {});
    const auto marker = ((subject.get()->*member (Write {})) + block) % ring.getNumSamples();
    ring.setSample (0, marker, .25f);
    render (*subject, 48, false);
    check (bits (audio.getMagnitude (0, 0, block), 0.f) && bits (ring.getSample (0, marker), 0.f),
           "N2-05 premise: the downstream Output Balance fault reaches the structural guard");
    render (*peer, 48, false);
    output.setCurrentAndTargetValue (0.f);
    const auto analysisMatches = [&] {
        return juce::exactlyEqual (a.*member (DryEnergy {}), b.*member (DryEnergy {}))
            && juce::exactlyEqual (a.*member (WetEnergy {}), b.*member (WetEnergy {}))
            && bits (a.getMatchGainDb(), b.getMatchGainDb()) && a.isResultMeasured() && b.isResultMeasured()
            && bits ((subject.get()->*member (AppliedMatch {})).getTargetValue(),
                     (peer.get()->*member (AppliedMatch {})).getTargetValue());
    };
    bool exact = analysisMatches() && (a.*member (DryEnergy {})) > 1.0e-6;
    for (int i = 0; i < 8; ++i)
    {
        for (auto* e : { subject.get(), peer.get() }) render (*e, i, true);
        exact &= analysisMatches();
    }
    check (exact, "N2-05: valid Match target, provenance and analysis match the healthy reference through silence");
}

}
