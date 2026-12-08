#pragma once

namespace match_recovery_apply_tests
{
using Engine = anamorph::AnamorphEngine;
using Maker = anamorph::MonoMaker;
using Split = anamorph::LR4Xover;
struct Mono { using type = Maker Engine::*; friend type member (Mono); };
struct Filter { using type = Split Maker::*; friend type member (Filter); };
struct State { using type = float (Split::*)[2]; friend type member (State); };
struct Gain { using type = juce::SmoothedValue<float> Engine::*; friend type member (Gain); };
struct Hold { using type = bool Engine::*; friend type member (Hold); };
template<class Tag, typename Tag::type Ptr>
struct Access { friend typename Tag::type member (Tag) { return Ptr; } };
template struct Access<Mono, &Engine::monoMaker>;
template struct Access<Filter, &Maker::xover>;
template struct Access<State, &Split::s1>;
template struct Access<Gain, &Engine::matchGainSmooth>;
template struct Access<Hold, &Engine::matchPresentationHeld>;

struct HostObserver : juce::AudioProcessorParameter::Listener
{
    int values = 0, gestures = 0;
    std::function<void()> onValue;
    void parameterValueChanged (int, float) override
    {
        ++values;
        if (onValue) onValue();
    }
    void parameterGestureChanged (int, bool) override { ++gestures; }
};

static void run()
{
    std::puts ("N2-05: Apply uses coherent recovery authority after state-command admission");
    constexpr int frames = 64;
    for (int lane : { 0, 1 })
    {
        auto processor = std::make_unique<AnamorphAudioProcessor>();
        auto& parameters = processor->getAPVTS();
        auto& engine = processor->getEngine();
        const auto set = [&] (const char* id, float plain) {
            auto* parameter = parameters.getParameter (id);
            parameter->setValueNotifyingHost (parameter->convertTo0to1 (plain));
        };
        set (pid::advancedMode, 1.f);
        set (pid::autoGainMatch, 1.f);
        set (pid::monoMakerOn, 1.f);
        set (pid::mix, 1.f);
        set (pid::outputGain, 3.f);
        processor->prepareToPlay (48000., frames);

        juce::MidiBuffer midi;
        juce::AudioBuffer<float> audio (2, frames);
        int frame = 0;
        const auto render = [&] (float amplitude) {
            for (int i = 0; i < frames; ++i, ++frame)
            {
                audio.setSample (0, i, amplitude * std::sin (.17f * static_cast<float> (frame)));
                audio.setSample (1, i, .7f * amplitude * std::cos (.21f * static_cast<float> (frame)));
            }
            processor->processBlock (audio, midi);
        };
        const auto fault = [&] {
            auto& filter = (engine.*member (Mono {})).*member (Filter {});
            (filter.*member (State {}))[lane] = std::numeric_limits<float>::infinity();
            render (0.f);
        };
        const auto confirm = [&] {
            for (int b = 0; b < 2400 && ! engine.isMatchResultMeasured(); ++b) render (.075f);
            const auto value = engine.getMatchPublication();
            return engine.isMatchResultMeasured() && ! value.recoveryConfirmationPending && value.gainDb < -1.f;
        };
        const auto raw = [&] (const char* id) { return parameters.getRawParameterValue (id)->load(); };
        auto* output = parameters.getParameter (pid::outputGain);
        auto* match = parameters.getParameter (pid::autoGainMatch);
        HostObserver observer;
        output->addListener (&observer);
        match->addListener (&observer);
        const auto unchanged = [&] {
            return juce::exactlyEqual (raw (pid::outputGain), 3.f)
                && juce::exactlyEqual (raw (pid::autoGainMatch), 1.f)
                && observer.values == 0 && observer.gestures == 0 && processor->deferredCommandCount() == 0;
        };
        const auto refusedWithoutChanges = [&] {
            const bool undoBefore = processor->canUndo(), redoBefore = processor->canRedo();
            const auto preset = processor->getPresets().currentName();
            const auto baseline = processor->getPresets().baseline();
            juce::MemoryBlock savedBefore, savedAfter;
            processor->getStateInformation (savedBefore);
            processor->applyAutoGain();
            processor->getStateInformation (savedAfter);
            return unchanged() && undoBefore == processor->canUndo() && redoBefore == processor->canRedo()
                && preset == processor->getPresets().currentName() && baseline == processor->getPresets().baseline()
                && savedBefore == savedAfter;
        };

        engine.injectMatchGainDb (-6.f);
        render (0.f);
        check (engine.isMatchResultMeasured() && juce::exactlyEqual (engine.getMatchGainDb(), -6.f),
               "N2-05 Apply premise: real processor has confirmed non-unity Match");
        fault();
        render (0.f);
        const auto reset = engine.getMatchPublication();
        const auto held = (engine.*member (Gain {})).getCurrentValue();
        check (reset.recoveryConfirmationPending && juce::exactlyEqual (reset.gainDb, 0.f)
                   && (engine.*member (Hold {})) && held > .49f && held < .52f,
               "N2-05 Apply premise: structural reset publication and applied gain differ");
        check (refusedWithoutChanges(), "N2-05 Apply refuses reset without notification, transaction or saved changes");

        set (pid::drive, 24.f);
        for (int b = 0; b < 80; ++b) render (0.f);
        const auto predictor = engine.getMatchPublication();
        check (predictor.recoveryConfirmationPending && predictor.gainDb < -1.f
                   && ! engine.isMatchResultMeasured() && (engine.*member (Hold {})),
               "N2-05 Apply premise: silence publishes a predictor while retaining the applied gain");
        check (refusedWithoutChanges(), "N2-05 Apply refuses a predictor-only recovery publication");

        HostObserver reentrant;
        auto* width = parameters.getParameter (pid::width);
        reentrant.onValue = [&] { processor->applyAutoGain(); };
        width->addListener (&reentrant);
        set (pid::width, .8f);
        width->removeListener (&reentrant);
        check (reentrant.values > 0 && unchanged(),
               "N2-05 Apply refuses during a real host parameter callback without enqueuing");

        for (int b = 0; b < 24 && (engine.*member (Hold {})); ++b) render (.00055f);
        check (! (engine.*member (Hold {})) && ! engine.isMatchResultMeasured()
                   && engine.getMatchPublication().recoveryConfirmationPending,
               "N2-05 Apply premise: quiet Measure releases the hold while authority stays provisional");
        check (refusedWithoutChanges(), "N2-05 Apply refuses after the presentation hold releases");
        {
            const AnamorphAudioProcessor::ScopedUserTransaction transaction (*processor);
            processor->applyAutoGain();
            check (unchanged(), "N2-05 Apply refusal leaves no deferred work in an open transaction");
            check (confirm(), "N2-05 Apply premise: real audio can confirm Measure before transaction close");
        }
        processor->flushDeferredCommands();
        check (unchanged(), "N2-05 Apply does not execute when fresh authority returns");

        auto& drain = processor->stateCommandHooks.drainToFixedPoint;
        const auto original = drain;
        int injected = 0;
        drain = [&] {
            const bool admitted = original();
            fault();
            ++injected;
            return admitted;
        };
        processor->applyAutoGain();
        drain = original;
        check (injected == 1 && engine.getMatchPublication().recoveryConfirmationPending && unchanged(),
               "N2-05 Apply rechecks authority after admission when a new structural fault intervenes");
        processor->prepareToPlay (48000., frames);
        render (0.f);
        check (engine.getMatchPublication().recoveryConfirmationPending && refusedWithoutChanges(),
               "N2-05 Apply prepare during recovery does not authorize a reset publication");

        check (confirm(), "N2-05 Apply premise: subsequent processing confirms a new result");
        const float expected = std::clamp (engine.getMatchGainDb(), -24.f, 24.f);
        processor->applyAutoGain();
        check (std::abs (raw (pid::outputGain) - expected) < .02f
                   && juce::exactlyEqual (raw (pid::autoGainMatch), 0.f)
                   && observer.values == 2 && observer.gestures == 4,
               "N2-05 Apply commits a fresh result once, only after explicit activation");
        match->removeListener (&observer);
        output->removeListener (&observer);
    }
}
}
