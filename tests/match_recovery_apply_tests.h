#pragma once

namespace match_recovery_apply_tests
{
using Engine = anamorph::AnamorphEngine;
using Matcher = anamorph::LoudnessMatch;
using Maker = anamorph::MonoMaker;
using Split = anamorph::LR4Xover;
struct Mono { using type = Maker Engine::*; friend type member (Mono); };
struct Filter { using type = Split Maker::*; friend type member (Filter); };
struct State { using type = float (Split::*)[2]; friend type member (State); };
struct Gain { using type = juce::SmoothedValue<float> Engine::*; friend type member (Gain); };
struct Hold { using type = bool Engine::*; friend type member (Hold); };
struct Measure { using type = Matcher Engine::*; friend type member (Measure); };
struct Evidence { using type = Matcher::Evidence Matcher::*; friend type member (Evidence); };
template<class Tag, typename Tag::type Ptr>
struct Access { friend typename Tag::type member (Tag) { return Ptr; } };
template struct Access<Mono, &Engine::monoMaker>;
template struct Access<Filter, &Maker::xover>;
template struct Access<State, &Split::s1>;
template struct Access<Gain, &Engine::matchGainSmooth>;
template struct Access<Hold, &Engine::matchPresentationHeld>;
template struct Access<Measure, &Engine::loudness>;
template struct Access<Evidence, &Matcher::evidence>;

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

struct ProcessorFixture
{
    static constexpr int frames = 64;
    static constexpr float requestedOutput = 3.f;
    std::unique_ptr<AnamorphAudioProcessor> owner = std::make_unique<AnamorphAudioProcessor>();
    AnamorphAudioProcessor& processor = *owner;
    juce::AudioProcessorValueTreeState& parameters = processor.getAPVTS();
    Engine& engine = processor.getEngine();
    Matcher& matcher = engine.*member (Measure {});
    juce::RangedAudioParameter* output = parameters.getParameter (pid::outputGain);
    juce::RangedAudioParameter* match = parameters.getParameter (pid::autoGainMatch);
    juce::AudioBuffer<float> audio { 2, frames };
    juce::MidiBuffer midi;
    HostObserver outputObserver, matchObserver;
    int frame = 0, drains = 0, admittedReads = 0, applyWrites = 0;

    ProcessorFixture()
    {
        set (pid::advancedMode, 1.f);
        set (pid::autoGainMatch, 1.f);
        set (pid::monoMakerOn, 1.f);
        set (pid::mix, 1.f);
        set (pid::outputGain, requestedOutput);
        processor.abCopyToOther(); // both destinations use the tested signal path
        prepare (48000.);
        output->addListener (&outputObserver);
        match->addListener (&matchObserver);
        const auto original = processor.stateCommandHooks.drainToFixedPoint;
        processor.stateCommandHooks.drainToFixedPoint = [this, original] { ++drains; return original(); };
        processor.seams.atApplyMeasurement = [this] (float&) { ++admittedReads; };
        processor.seams.beforeApplyStore = [this] (const juce::RangedAudioParameter&) { ++applyWrites; };
    }

    ~ProcessorFixture()
    {
        output->removeListener (&outputObserver);
        match->removeListener (&matchObserver);
    }

    void set (const char* id, float plain)
    {
        auto* parameter = parameters.getParameter (id);
        parameter->setValueNotifyingHost (parameter->convertTo0to1 (plain));
    }

    float raw (const char* id) const { return parameters.getRawParameterValue (id)->load(); }
    void prepare (double rate) { processor.prepareToPlay (rate, frames); }

    void render (float amplitude = 0.f)
    {
        for (int i = 0; i < frames; ++i, ++frame)
        {
            audio.setSample (0, i, amplitude * std::sin (.17f * static_cast<float> (frame)));
            audio.setSample (1, i, .7f * amplitude * std::cos (.21f * static_cast<float> (frame)));
        }
        processor.processBlock (audio, midi);
    }

    void silence (int blocks = 48)
    {
        for (int b = 0; b < blocks; ++b) render();
    }

    void visit (int slot)
    {
        processor.abSwitchTo (slot);
        silence();
    }

    void injectMeasurement (float db)
    {
        engine.injectMatchGainDb (db);
        render();
    }

    void fault (int lane)
    {
        auto& maker = engine.*member (Mono {});
        auto& filter = maker.*member (Filter {});
        const float invalid = std::numeric_limits<float>::infinity();
#if defined (ANAMORPH_LR4_DIAGNOSTIC)
        // The diagnostic leaf contains this actual state loss on the first
        // read. Independently prove the pre-Measure fault is reported while
        // the selected audio can stay finite. The engine still gets the same
        // injected Mono Maker state as the production fixture.
        auto control = maker;
        ((control.*member (Filter {})).*member (State {}))[lane] = invalid;
        float left[] { .01f, .02f }, right[] { -.02f, -.01f };
        check (control.process (left, right, 2) && std::isfinite (left[0]) && std::isfinite (right[0])
                   && std::isfinite (left[1]) && std::isfinite (right[1]),
               "N2-05 diagnostic Mono Maker independently reports contained pre-Measure state loss");
#endif
        (filter.*member (State {}))[lane] = invalid;
        render();
    }

    bool confirm()
    {
        for (int b = 0; b < 2400 && ! engine.isMatchResultMeasured(); ++b) render (.075f);
        const auto value = engine.getMatchPublication();
        return engine.isMatchResultMeasured() && ! value.recoveryConfirmationPending && value.gainDb < -1.f;
    }

    static unsigned bits (float value) { return static_cast<unsigned> (std::bit_cast<std::uint32_t> (value)); }

    struct Snapshot
    {
        unsigned outputBits, matchBits;
        Matcher::Publication publication;
        int outputValues, outputGestures, matchValues, matchGestures;
        std::size_t deferred;
        int drains, reads, writes;
        bool undo, redo;
        juce::String name, baseline;
        juce::MemoryBlock bytes;
    };

    Snapshot snapshot (bool settled = true)
    {
        Snapshot value { bits (raw (pid::outputGain)), bits (raw (pid::autoGainMatch)), engine.getMatchPublication(),
                         outputObserver.values, outputObserver.gestures, matchObserver.values, matchObserver.gestures,
                         processor.deferredCommandCount(), drains, admittedReads, applyWrites, processor.canUndo(), processor.canRedo(),
                         processor.getPresets().currentName(), processor.getPresets().baseline(), {} };
        if (settled) processor.getStateInformation (value.bytes);
        return value;
    }

    bool unchanged (const Snapshot& before, int lane, const char* label, bool settled = true)
    {
        const auto after = snapshot (settled);
        const bool sameBytes = before.bytes == after.bytes;
        const bool sameSelection = before.name == after.name && before.baseline == after.baseline;
        std::printf ("  Apply trace lane=%d action=%s gain=%08x/%08x match=%08x/%08x "
                     "publication=%08x:%d/%08x:%d values=%d/%d,%d/%d gestures=%d/%d,%d/%d "
                     "deferred=%zu/%zu undo=%d/%d redo=%d/%d saved=%s selection=%d drains=%d reads=%d writes=%d\n",
                     lane, label, before.outputBits, after.outputBits, before.matchBits, after.matchBits,
                     bits (before.publication.gainDb), int (before.publication.recoveryConfirmationPending),
                     bits (after.publication.gainDb), int (after.publication.recoveryConfirmationPending),
                     before.outputValues, after.outputValues, before.matchValues, after.matchValues,
                     before.outputGestures, after.outputGestures, before.matchGestures, after.matchGestures,
                     before.deferred, after.deferred, int (before.undo), int (after.undo), int (before.redo), int (after.redo),
                     settled ? (sameBytes ? "same" : "changed") : "not-observed", int (sameSelection), after.drains - before.drains, after.reads - before.reads,
                     after.writes - before.writes);
        return before.outputBits == after.outputBits && before.matchBits == after.matchBits
            && before.outputValues == after.outputValues && before.matchValues == after.matchValues
            && before.outputGestures == after.outputGestures && before.matchGestures == after.matchGestures
            && before.deferred == after.deferred && before.drains == after.drains && before.writes == after.writes
            && before.reads == after.reads && before.undo == after.undo && before.redo == after.redo
            && sameBytes && sameSelection;
    }

    bool refused (int lane, const char* label, bool settled = true)
    {
        const auto before = snapshot (settled);
        processor.applyAutoGain();
        return unchanged (before, lane, label, settled);
    }

    bool appliedOnce()
    {
        const auto before = snapshot();
        const auto expected = output->convertFrom0to1 (output->convertTo0to1 (std::clamp (before.publication.gainDb, -24.f, 24.f)));
        processor.applyAutoGain();
        return bits (raw (pid::outputGain)) == bits (expected)
            && juce::exactlyEqual (raw (pid::autoGainMatch), 0.f)
            && outputObserver.values == before.outputValues + 1 && matchObserver.values == before.matchValues + 1
            && outputObserver.gestures == before.outputGestures + 2 && matchObserver.gestures == before.matchGestures + 2
            && admittedReads == before.reads + 1 && applyWrites == before.writes + 2
            && drains == before.drains && processor.deferredCommandCount() == before.deferred;
    }
};

static void recoveryRefusal()
{
    for (int lane : { 0, 1 })
    {
        ProcessorFixture f;
        auto& processor = f.processor;
        auto& engine = f.engine;
        const float initial = f.raw (pid::outputGain);
        std::printf ("  Apply setup lane=%d requested=%.9g:%08x actual=%.9g:%08x oldLiteral=%d match=%08x\n",
                     lane, double (f.requestedOutput), f.bits (f.requestedOutput), double (initial), f.bits (initial),
                     int (juce::exactlyEqual (initial, f.requestedOutput)), f.bits (f.raw (pid::autoGainMatch)));
        check (std::isfinite (initial) && std::abs (initial - f.requestedOutput) < .005f
                   && juce::exactlyEqual (f.raw (pid::autoGainMatch), 1.f),
               "N2-05 Apply premise: requested 3 dB is within half the registered step and Match is enabled");
        f.injectMeasurement (-6.f);
        check (engine.isMatchResultMeasured() && juce::exactlyEqual (engine.getMatchGainDb(), -6.f),
               "N2-05 Apply premise: real processor has confirmed non-unity Match");
        f.fault (lane);
        f.render();
        const auto reset = engine.getMatchPublication();
        const auto held = (engine.*member (Gain {})).getCurrentValue();
        check (reset.recoveryConfirmationPending && juce::exactlyEqual (reset.gainDb, 0.f)
                   && (engine.*member (Hold {})) && held > .49f && held < .52f,
               "N2-05 Apply premise: structural reset publication and applied gain differ");
        check (f.refused (lane, "reset"), "N2-05 Apply refuses reset without notification, transaction or saved changes");

        f.set (pid::drive, 24.f);
        f.silence (80);
        const auto predictor = engine.getMatchPublication();
        check (predictor.recoveryConfirmationPending && predictor.gainDb < -1.f
                   && ! engine.isMatchResultMeasured() && (engine.*member (Hold {})),
               "N2-05 Apply premise: silence publishes a predictor while retaining the applied gain");
        check (f.refused (lane, "predictor"), "N2-05 Apply refuses a predictor-only recovery publication");

        HostObserver reentrant;
        auto* width = f.parameters.getParameter (pid::width);
        bool refusedInCallback = false;
        reentrant.onValue = [&] { refusedInCallback = f.refused (lane, "host-callback", false); };
        width->addListener (&reentrant);
        f.set (pid::width, .8f);
        width->removeListener (&reentrant);
        check (reentrant.values > 0 && refusedInCallback,
               "N2-05 Apply refuses during a real host parameter callback without enqueuing");

        for (int b = 0; b < 24 && (engine.*member (Hold {})); ++b) f.render (.00055f);
        check (! (engine.*member (Hold {})) && ! engine.isMatchResultMeasured()
                   && engine.getMatchPublication().recoveryConfirmationPending,
               "N2-05 Apply premise: quiet Measure releases the hold while authority stays provisional");
        check (f.refused (lane, "released-hold"), "N2-05 Apply refuses after the presentation hold releases");
        auto beforeFlush = f.snapshot();
        {
            const AnamorphAudioProcessor::ScopedUserTransaction transaction (processor);
            beforeFlush = f.snapshot (false);
            processor.applyAutoGain();
            check (f.unchanged (beforeFlush, lane, "open-transaction", false),
                   "N2-05 Apply refusal leaves no deferred work in an open transaction");
            check (f.confirm(), "N2-05 Apply premise: real audio can confirm Measure before transaction close");
        }
        processor.flushDeferredCommands();
        check (f.unchanged (beforeFlush, lane, "after-confirmation", false),
               "N2-05 Apply does not execute when fresh authority returns");

        auto& drain = processor.stateCommandHooks.drainToFixedPoint;
        const auto original = drain;
        f.prepare (48000.);
        check (f.refused (lane, "before-first-render", false),
               "N2-05 lifecycle invalidation refuses before the first render");
        f.render();
        check (! engine.getMatchPublication().recoveryConfirmationPending,
               "N2-05 a previously confirmed result stays unrestricted after same-rate prepare");

        int injected = 0;
        drain = [&] { ++injected; return original(); };
        check (f.confirm() && f.appliedOnce() && injected == 0,
               "N2-05 fresh Apply commits once without calling the ordinary command drain");
        drain = original;
    }
}

static void slotAuthority()
{
    for (int recovering : { 0, 1 })
    {
        const int other = 1 - recovering;
        {
            ProcessorFixture f;
            f.visit (other);
            f.injectMeasurement (-4.f);
            f.visit (recovering);
            f.injectMeasurement (-6.f);
            check (f.engine.isMatchResultMeasured() && (f.engine.*member (Gain {})).getCurrentValue() < .52f,
                   "N2-05 A/B premise: affected slot has an applied non-unity measurement");
            f.fault (recovering);
            f.silence();
            check (f.engine.getMatchPublication().recoveryConfirmationPending,
                   "N2-05 A/B premise: real structural invalidation while silent");
            for (int visit = 0; visit < 2; ++visit)
            {
                f.visit (other);
                const auto confirmed = f.engine.getMatchPublication();
                check (f.engine.isMatchResultMeasured() && ! confirmed.recoveryConfirmationPending
                           && juce::exactlyEqual (confirmed.gainDb, -4.f)
                           && juce::exactlyEqual ((f.engine.*member (Gain {})).getCurrentValue(),
                                                 juce::Decibels::decibelsToGain (confirmed.gainDb)),
                       "N2-05 A/B: confirmed destination keeps its measurement and lands at its own gain");
                f.visit (recovering);
                const auto restored = f.engine.getMatchPublication();
                check (! f.engine.isMatchResultMeasured() && restored.recoveryConfirmationPending
                           && juce::exactlyEqual (restored.gainDb, 0.f) && f.refused (recovering, "return-to-recovery"),
                       "N2-05 A/B: returning to the invalidated slot cannot apply its reset placeholder");
            }

            // No audio adoption occurs on the intermediate visit. Its saved result must survive.
            f.processor.abSwitchTo (other);
            f.processor.abSwitchTo (recovering);
            f.silence();
            check (f.engine.getMatchPublication().recoveryConfirmationPending,
                   "N2-05 A/B: superseded destination cannot replace the recovering slot's authority");
            f.processor.abSwitchTo (other);
            f.processor.reset();
            f.silence();
            check (! f.engine.getMatchPublication().recoveryConfirmationPending
                       && juce::exactlyEqual (f.engine.getMatchGainDb(), -4.f),
                   "N2-05 A/B: host tails reset adopts the confirmed destination without overwriting its record");
            f.visit (recovering);
            check (f.engine.getMatchPublication().recoveryConfirmationPending,
                   "N2-05 A/B: host tails reset does not forget the other slot's recovery");
            f.injectMeasurement (-7.f);
            check (f.engine.isMatchResultMeasured() && ! f.engine.getMatchPublication().recoveryConfirmationPending
                       && juce::exactlyEqual (f.engine.getMatchGainDb(), -7.f) && f.appliedOnce(),
                   "N2-05 A/B: an explicit confirmed injection stays eligible through valid prediction and Apply");
        }
        {
            ProcessorFixture f;
            f.visit (other);
            f.visit (recovering);
            f.injectMeasurement (-6.f);
            f.fault (recovering);
            f.visit (other);
            const auto ordinary = f.engine.getMatchPublication();
            check (! f.engine.isMatchResultMeasured() && ! ordinary.recoveryConfirmationPending
                       && juce::exactlyEqual (ordinary.gainDb, 0.f) && f.appliedOnce(),
                   "N2-05 A/B: ordinary unmeasured destination never inherits recovery and still allows Apply");
        }
    }
}

static void evidenceAndAdoption()
{
    for (int scenario : { 0, 1, 2, 3, 4 })
    {
        ProcessorFixture f;
        f.visit (1);
        f.injectMeasurement (-4.f);
        f.visit (0);
        f.injectMeasurement (-6.f);
        f.fault (0);
        const auto evidence = scenario == 0 ? Matcher::Evidence { .625, -4.375 } : Matcher::Evidence { .25, -1.75 };
        // Controlled evidence replaces slow-glide bookkeeping at the real recording boundary.
        f.matcher.*member (Evidence {}) = evidence;
        f.visit (1);
        if (scenario == 1) f.prepare (48000.);
        if (scenario == 2) f.prepare (32000.);
        if (scenario == 3 || scenario == 4)
        {
            f.set (pid::outputGain, 2.f);  // output-only edits preserve measurement inputs
            if (scenario == 4) f.set (pid::drive, 12.f);
            f.silence();
            f.processor.abCopyToOther();
        }
        f.visit (0);
        const auto after = f.engine.getMatchPublication();
        const auto retained = f.matcher.getEvidence();
        if (scenario == 0)
        {
            check (f.engine.isMatchResultMeasured() && ! after.recoveryConfirmationPending
                       && juce::exactlyEqual (after.gainDb, -7.f),
                   "N2-05 A/B: sufficient same-input and same-rate evidence can confirm after prediction");
        }
        else
        {
            const double expected = (scenario == 1 || scenario == 3) ? evidence.share : 0.;
            const double expectedSum = (scenario == 1 || scenario == 3) ? evidence.sum : 0.;
            check (! f.engine.isMatchResultMeasured() && after.recoveryConfirmationPending
                       && juce::exactlyEqual (retained.share, expected) && juce::exactlyEqual (retained.sum, expectedSum)
                       && f.refused (0, "restored-evidence"),
                   "N2-05 A/B: evidence follows measured inputs and rate while the slot retains recovery authority");
        }
    }

    ProcessorFixture f;
    f.visit (1);
    f.injectMeasurement (-4.f);
    f.visit (0);
    f.injectMeasurement (-6.f);
    f.fault (0);
    f.visit (1);
    juce::MemoryBlock project;
    f.processor.getStateInformation (project);
    f.processor.setStateInformation (project.getData(), static_cast<int> (project.getSize()));
    f.silence();
    f.visit (0);
    check (! f.engine.isMatchResultMeasured() && ! f.engine.getMatchPublication().recoveryConfirmationPending,
           "N2-05 A/B: project restore forgets the nonserialized slot recovery record");
}

static void postPredictionAuthority()
{
    Matcher matcher;
    matcher.prepare (48000.);
    matcher.resetAfterInvalidObservation();
    matcher.restoreResult (-4.f, true, {}, false);
    const auto restored = matcher.getPublication();
    check (matcher.isResultMeasured() && juce::exactlyEqual (restored.gainDb, -4.f)
               && restored.recoveryConfirmationPending,
           "N2-05 A/B publication: restored measured gain cannot authorize Apply before prediction");
    matcher.setDriveDb (24.f);
    matcher.setMix (1.f);
    const float silence[64] {};
    matcher.process (silence, silence, silence, silence, 64);
    const auto final = matcher.getPublication();
    check (! matcher.isResultMeasured() && final.gainDb < -10.f && final.recoveryConfirmationPending,
           "N2-05 A/B publication: final provisional gain and pending status are coherent");

    for (int lane : { 0, 1 })
    {
        ProcessorFixture f;
        f.visit (1);
        f.set (pid::drive, 24.f);
        f.silence (80);
        f.injectMeasurement (-4.f);
        check (f.engine.isMatchResultMeasured() && juce::exactlyEqual (f.engine.getMatchGainDb(), -4.f),
               "N2-05 A/B predictor premise: destination really recorded the eligible measured value");
        f.visit (0);
        f.injectMeasurement (-6.f);
        f.fault (lane);
        f.visit (1);
        const auto replaced = f.engine.getMatchPublication();
        check (! f.engine.isMatchResultMeasured() && replaced.gainDb < -10.f && replaced.recoveryConfirmationPending
                   && f.refused (lane, "after-restore-prediction"),
               "N2-05 A/B: predictor-replaced destination cannot authorize real Apply");
        auto& gain = f.engine.*member (Gain {});
        gain.setCurrentAndTargetValue (.8f);
        f.render (.075f);
        check (f.engine.getMatchPublication().recoveryConfirmationPending && gain.getCurrentValue() > .5f
                   && gain.getTargetValue() < .5f && ! juce::exactlyEqual (gain.getCurrentValue(), gain.getTargetValue()),
               "N2-05 A/B: a later genuine audible edge smooths the provisional target");
        check (f.confirm() && f.appliedOnce(), "N2-05 A/B: fresh audio confirms and only a fresh Apply writes");
    }
}

static void run()
{
    std::puts ("N2-05: Apply uses coherent recovery authority after state-command admission");
    recoveryRefusal();
    slotAuthority();
    evidenceAndAdoption();
    postPredictionAuthority();
}
}
