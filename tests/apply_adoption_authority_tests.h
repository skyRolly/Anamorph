#pragma once

namespace match_recovery_apply_tests
{
struct DuckRequest
{
    using type = std::atomic<std::uint64_t> Engine::*;
    friend type member (DuckRequest);
};
template struct Access<DuckRequest, &Engine::duckRequest>;
struct StashedSwitch { using type = bool Engine::*; friend type member (StashedSwitch); };
struct ArmedSwitch { using type = int Engine::*; friend type member (ArmedSwitch); };
template struct Access<StashedSwitch, &Engine::stashAb>;
template struct Access<ArmedSwitch, &Engine::abRestoreSlot>;
}

namespace apply_adoption_authority_tests
{
using match_recovery_apply_tests::ProcessorFixture;
using match_recovery_apply_tests::DuckRequest;
using match_recovery_apply_tests::StashedSwitch;
using match_recovery_apply_tests::ArmedSwitch;

static void stoppedSwitch()
{
    for (int recovering : { 0, 1 })
        for (bool visitRecovering : { false, true })
            for (bool consumed : { false, true })
            {
                ProcessorFixture f;
                const int confirmed = 1 - recovering;
                f.visit (recovering);
                f.set (pid::outputGain, 2.f);
                f.injectMeasurement (-6.f);
                f.fault (recovering);
                check (f.engine.getMatchPublication().recoveryConfirmationPending,
                       "Apply adoption: recovery slot was independently invalidated");
                f.visit (confirmed);
                f.injectMeasurement (-4.f);
                if (! visitRecovering)
                    f.visit (recovering);

                const auto outgoing = f.engine.getMatchPublication();
                check (f.processor.abActiveSlot() == (visitRecovering ? confirmed : recovering)
                           && outgoing.recoveryConfirmationPending != visitRecovering
                           && (! visitRecovering || (outgoing.visit != 0
                                                    && outgoing.visit == f.processor.currentApplyVisitForTesting()
                                                    && juce::exactlyEqual (outgoing.gainDb, -4.f))),
                       "Apply adoption: outgoing authority is actually settled and has the opposite restriction");

                f.processor.abSwitchTo (visitRecovering ? recovering : confirmed);
                const auto requested = f.processor.currentApplyVisitForTesting();
                const auto& request = f.engine.*member (DuckRequest {});
                check (requested != 0 && requested != outgoing.visit && request.load() != 0,
                       "Apply adoption: the real switch names a distinct visit and a pending request");

                if (consumed)
                {
                    // This consumes the request but cannot finish a 12 ms fade in 64 frames.
                    f.render();
                    check (request.load() == 0 && f.engine.getMatchPublication().visit != requested,
                           "Apply adoption: the request was taken but the destination has not been adopted");
                }
                else
                    check (request.load() != 0, "Apply adoption: before-take control still has the pending request");

                const auto refused = f.snapshot (false);
                const auto requestBefore = request.load();
                f.processor.applyAutoGain();
                check (f.unchanged (refused, recovering, consumed ? "while-fade-out" : "before-first-take", false)
                           && request.load() == requestBefore,
                       "Apply adoption: stopped or fading refusal never drains, stores, notifies or queues");
                juce::AudioBuffer<float> empty (2, 0);
                f.processor.processBlock (empty, f.midi);
                check (f.engine.getMatchPublication().visit != requested,
                       "Apply adoption: an empty outer callback cannot authorize a visit");
                f.silence();
                const auto destination = f.engine.getMatchPublication();
                check (f.unchanged (refused, recovering, "no-delayed-apply", false),
                       "Apply adoption: actual adoption does not replay the refused click");
                check (destination.recoveryConfirmationPending == visitRecovering
                           && (visitRecovering || (destination.visit == requested
                                                   && juce::exactlyEqual (destination.gainDb, -4.f))),
                       "Apply adoption: the selected slot, not the outgoing result, determines the landing");
                if (visitRecovering)
                {
                    check (f.refused (recovering, "destination-restricted", false),
                           "Apply adoption: the actual restricted destination remains ineligible");
                    f.injectMeasurement (-7.f);
                }
                check (f.engine.getMatchPublication().visit == requested && f.appliedOnce(),
                       "Apply adoption: a new explicit click works after the eligible destination pass");
            }
}

static juce::MemoryBlock restoreProject();

static void visitLifetime()
{
    ProcessorFixture f;
    f.silence();
    const auto initial = f.processor.currentApplyVisitForTesting();
    check (initial != 0 && initial == f.engine.getMatchPublication().visit
               && ! f.engine.isMatchResultMeasured(),
           "Apply visit: a valid ordinary unmeasured destination is eligible");

    // The existing bulk completion tag wraps in this sequence. It must not alias
    // the still-audible initial visit, even though the selected slot is again A.
    for (int i = 0; i < 18; ++i)
        f.processor.abSwitchTo (1 - i % 2);
    const auto wrapped = f.processor.currentApplyVisitForTesting();
    check (wrapped > initial && f.refused (0, "completion-tag-wrap", false),
           "Apply visit: coalesced requests cannot reuse the audible visit");
    f.silence();
    check (f.engine.getMatchPublication().visit == wrapped && ! f.engine.isMatchResultMeasured()
               && ! f.engine.getMatchPublication().recoveryConfirmationPending,
           "Apply visit: an actual valid silent pass authorizes an ordinary unmeasured destination");

    constexpr std::uint32_t last = 0x7fffffffu;
    f.processor.setApplyVisitCounterForTesting (last - 1);
    f.visit (1);
    check (f.processor.currentApplyVisitForTesting() == last && f.engine.getMatchPublication().visit == last,
           "Apply visit: the last representable visit is usable");
    f.visit (0);
    check (f.processor.currentApplyVisitForTesting() == 0 && f.refused (0, "visit-exhausted", false),
           "Apply visit: exhaustion refuses without queuing on an otherwise valid pass");
    f.visit (1);
    f.prepare (48000.);
    f.silence();
    check (f.processor.currentApplyVisitForTesting() == 0 && f.refused (1, "exhaustion-sticks", false),
           "Apply visit: prepare and a later switch cannot recycle exhausted proof identity");

    const auto project = restoreProject();
    const auto restore = [&] { f.processor.setStateInformation (project.getData(), static_cast<int> (project.getSize())); };
    for (bool hostThread : { false, true })
    {
        if (hostThread)
        {
            std::thread host (restore);
            host.join();
            f.processor.pollUndoCoalesce();
        }
        else
            restore();
        f.silence();
        check (f.processor.abActiveSlot() == 0 && f.processor.currentApplyVisitForTesting() == 0
                   && f.refused (0, "restored-visit-exhaustion", false),
               "Apply visit: a valid host project restore cannot recycle an exhausted Apply visit");
        f.injectMeasurement (-8.f);
        f.visit (1);
        f.visit (0);
        check (f.engine.isMatchResultMeasured() && juce::exactlyEqual (f.engine.getMatchGainDb(), -8.f)
                   && f.refused (0, "remembered-visit-exhaustion", false),
               "Apply visit: saturated host restore still owns its slot and recalls a real confirmed measurement");
    }

    ProcessorFixture other;
    other.silence();
    check (other.processor.currentApplyVisitForTesting() != 0 && other.appliedOnce(),
           "Apply visit: ordinary unmeasured liveness and exhaustion are instance-local");
}

static juce::MemoryBlock restoreProject()
{
    ProcessorFixture author;
    author.set (pid::outputGain, 8.f);
    author.set (pid::width, .6f);
    author.silence();
    return author.snapshot().bytes;
}

static void writeOwnedParameter (ProcessorFixture& f, const char* id, float plain)
{
    auto* parameter = f.parameters.getParameter (id);
    const float target = parameter->convertTo0to1 (plain);
    anamorph::param::beginChangeGesture (parameter);
    anamorph::param::setValueNotifyingHost (parameter, target);
    f.processor.noteOwnedParamEndpoint (parameter, target);
    anamorph::param::endChangeGesture (parameter);
    f.processor.pollUndoCoalesce();
}

static void retainedSwitchThroughPlainUndo()
{
    for (int boundary = 0; boundary < 3; ++boundary)
    {
        ProcessorFixture f;
        f.visit (1);
        writeOwnedParameter (f, pid::outputGain, 6.f); // independent of Match inputs
        check (f.processor.canUndo(), "Apply B=0: destination B has its own Output Gain Undo step");
        f.injectMeasurement (-7.f);
        f.visit (0);
        f.injectMeasurement (-3.f);

        bool sawStash = false;
        if (boundary == 1)
            f.processor.seams.betweenStateSetApplyAndMeta = [&]
            {
                f.render(); // switch request taken before the real bulk completion
                sawStash = f.engine.*member (StashedSwitch {});
            };
        f.processor.abSwitchTo (1);
        f.processor.seams.betweenStateSetApplyAndMeta = nullptr;
        const auto switchVisit = f.processor.currentApplyVisitForTesting();
        if (boundary == 0)
            check (((f.engine.*member (DuckRequest {})).load() & 2u) != 0,
                   "Apply B=0: the older B switch still occupies the mailbox");
        else if (boundary == 1)
            check (sawStash, "Apply B=0: taking the switch inside bulk writes really stashes it");
        else
        {
            f.render();
            check ((f.engine.*member (ArmedSwitch {})) == 1,
                   "Apply B=0: the older B restore is armed before the bottom");
        }

        check (f.refused (1, "old-B-not-installed", false), "Apply B=0: old B cannot apply before its adoption");
        f.processor.undo();
        const auto actualVisit = f.processor.currentApplyVisitForTesting();
        constexpr auto sameVisitBit = std::uint64_t { 1 } << 52;
        constexpr auto selectedSlotShift = 53;
        const auto pending = (f.engine.*member (DuckRequest {})).load();
        check (actualVisit != switchVisit && f.processor.abActiveSlot() == 1 && (pending & sameVisitBit) == 0
                   && ((pending >> selectedSlotShift) & 3u) == 2u
                   && f.refused (1, "plain-undo-not-installed", false),
               "Apply B=0: newer plain Undo names B without claiming the older switch visit");
        f.silence();
        const auto installed = f.engine.getMatchPublication();
        check (installed.visit == actualVisit && f.engine.isMatchResultMeasured()
                   && ! installed.recoveryConfirmationPending && juce::exactlyEqual (installed.gainDb, -7.f),
               "Apply B=0: actual plain B restores its confirmed applicable record through valid silence");
        check (f.appliedOnce(), "Apply B=0: newer same-slot destination has positive liveness without fresh audible evidence");
    }
}

static void forgetSourceCapture()
{
    ProcessorFixture author;
    author.set (pid::algorithm, 0.f);
    author.processor.abCopyToOther();
    const auto replacement = author.snapshot().bytes;
    for (bool separateTake : { false, true })
    {
        ProcessorFixture f;
        f.set (pid::algorithm, 1.f);
        f.silence();
        f.injectMeasurement (-6.f);
        check (f.engine.isMatchResultMeasured(), "Apply Forget: old A had a confirmed non-unity result");
        f.processor.setStateInformation (replacement.getData(), static_cast<int> (replacement.getSize()));
        const auto newA = f.processor.currentApplyVisitForTesting();
        const auto& request = f.engine.*member (DuckRequest {});
        check ((request.load() & 4u) != 0 && f.processor.abActiveSlot() == 0,
               "Apply Forget: replacement names new A and posts real Forget");
        if (separateTake)
        {
            f.render();
            check (request.load() == 0 && f.engine.getMatchPublication().visit != newA
                       && juce::exactlyEqual (f.engine.getMatchGainDb(), -6.f),
                   "Apply Forget: Forget was taken while the old matcher still played through the transition");
        }
        f.processor.abSwitchTo (1);
        check (((request.load() & 4u) != 0) != separateTake && f.refused (1, "after-forget-switch", false),
               "Apply Forget: combined and separate request orderings are distinct and neither permits old Apply");
        f.silence();
        check (f.engine.getMatchPublication().visit == f.processor.currentApplyVisitForTesting()
                   && ! f.engine.getMatchPublication().recoveryConfirmationPending,
               "Apply Forget: the new B slot reaches ordinary eligibility");
        f.visit (0);
        check (! f.engine.isMatchResultMeasured() && ! f.engine.getMatchPublication().recoveryConfirmationPending
                   && juce::exactlyEqual (f.engine.getMatchGainDb(), 0.f) && f.appliedOnce(),
               "Apply Forget: new A recalls its own default rather than the previous project's result");
    }

    // This witness keeps the exact same rate, measurement inputs and
    // displayed 0 dB across projects. Only the old restriction's provenance
    // differs from fresh A's default, so numeric matching cannot authorize capture.
    ProcessorFixture old;
    old.silence();
    old.injectMeasurement (-6.f);
    old.fault (0);
    const auto restricted = old.engine.getMatchPublication();
    old.processor.abSwitchTo (1);
    old.render(); // start the trusted older fade, keeping its source physically installed
    ProcessorFixture sameSound;
    const auto sameSoundProject = sameSound.snapshot().bytes;
    old.processor.setStateInformation (sameSoundProject.getData(), static_cast<int> (sameSoundProject.getSize()));
    const auto newVisit = old.processor.currentApplyVisitForTesting();
    old.render(); // take Forget separately, before the host replacement has played
    const auto stillOld = old.engine.getMatchPublication();
    check (old.processor.abActiveSlot() == 0 && restricted.recoveryConfirmationPending
               && stillOld.recoveryConfirmationPending && stillOld.visit != newVisit
               && juce::exactlyEqual (restricted.gainDb, 0.f) && juce::exactlyEqual (stillOld.gainDb, 0.f),
           "Apply Forget: equal numeric values on the actual retained old source leave unequal restriction provenance");
    old.visit (1);
    old.visit (0);
    const auto recalled = old.engine.getMatchPublication();
    check (juce::exactlyEqual (recalled.gainDb, stillOld.gainDb) && ! recalled.recoveryConfirmationPending
               && old.appliedOnce(),
           "Apply Forget: identical gain, rate and inputs cannot put an obsolete restriction in the new record");
}

enum class Edge { begin, value, end };

struct HostApplyObserver final : juce::AudioProcessorListener
{
    struct Counts { int begin = 0, end = 0; };
    Counts output, match, width;
    int outputIndex = -1, matchIndex = -1, widthIndex = -1;
    std::function<void (int, Edge)> hook;
    void audioProcessorParameterChanged (juce::AudioProcessor*, int index, float) override
    {
        if (hook) hook (index, Edge::value);
    }
    void audioProcessorParameterChangeGestureBegin (juce::AudioProcessor*, int index) override
    {
        if (index == outputIndex) ++output.begin;
        if (index == matchIndex) ++match.begin;
        if (index == widthIndex) ++width.begin;
        if (hook) hook (index, Edge::begin);
    }
    void audioProcessorParameterChangeGestureEnd (juce::AudioProcessor*, int index) override
    {
        if (index == outputIndex) ++output.end;
        if (index == matchIndex) ++match.end;
        if (index == widthIndex) ++width.end;
        if (hook) hook (index, Edge::end);
    }
    void audioProcessorChanged (juce::AudioProcessor*, const ChangeDetails&) override {}
};

struct EarlierApplyListener final : juce::AudioProcessorParameter::Listener
{
    std::function<void (Edge)> hook;
    void parameterValueChanged (int, float) override { if (hook) hook (Edge::value); }
    void parameterGestureChanged (int, bool begin) override { if (hook) hook (begin ? Edge::begin : Edge::end); }
};

static void hostReplacement (bool legacy)
{
    const auto blob = [&]
    {
        if (! legacy) return restoreProject();
        ProcessorFixture author;
        author.set (pid::width, .6f);
        auto apvts = author.parameters.copyState();
        for (const auto* id : { pid::outputGain, pid::autoGainMatch })
        {
            const auto child = apvts.getChildWithProperty ("id", id);
            jassert (child.isValid());
            apvts.removeChild (child, nullptr);
        }
        return BlobCodec::wrap (*apvts.createXml());
    }();
    ProcessorFixture baseline;
    baseline.processor.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
    const auto programOutput = ProcessorFixture::bits (baseline.raw (pid::outputGain));
    const auto programMatch = ProcessorFixture::bits (baseline.raw (pid::autoGainMatch));
    const auto programWidth = ProcessorFixture::bits (baseline.raw (pid::width));

    for (int leg = 0; leg < 7; ++leg)
    {
        const auto edge = static_cast<Edge> (leg % 3);
        const bool synthetic = leg == 6;
        const bool targetOutput = leg < 3 || synthetic;
        const bool held = targetOutput && edge != Edge::end;
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        auto* width = f.parameters.getParameter (pid::width);
        auto* target = targetOutput ? f.output : f.match;
        HostApplyObserver host;
        host.outputIndex = f.output->getParameterIndex();
        host.matchIndex = f.match->getParameterIndex();
        host.widthIndex = width->getParameterIndex();
        const auto stamp = juce::Time (250000);
        std::unique_ptr<juce::AudioProcessorEditor> editor;
        if (held)
            editor.reset (f.processor.createEditor());
        auto* knob = editor ? knob_lifetime_tests::widthSlider (*editor) : nullptr;
        check (! held || knob != nullptr, "Apply host: actual first-party Width knob is available");
        if (held && knob == nullptr)
        {
            if (editor) f.processor.editorBeingDeleted (editor.get());
            continue;
        }
        auto wheelWidth = [&] (int offset, bool down, bool up)
        {
            const auto pos = knob->getLocalBounds().getCentre().toFloat();
            const auto now = stamp + juce::RelativeTime (static_cast<double> (offset));
            const juce::MouseEvent event (juce::Desktop::getInstance().getMainMouseSource(), pos,
                up ? juce::ModifierKeys() : juce::ModifierKeys::leftButtonModifier,
                1.f, 0.f, 0.f, 0.f, 0.f, knob, knob, now, pos, stamp, 1, false);
            if (down) knob->mouseDown (event);
            if (up) knob->mouseUp (event);
            else
            {
                juce::MouseWheelDetails wheel {};
                wheel.deltaY = .2f;
                knob->mouseWheelMove (event, wheel);
            }
        };

        const auto startingVisit = f.processor.currentApplyVisitForTesting();
        bool replaced = false;
        int depthAfterReplacementMove = 0;
        auto replace = [&]
        {
            replaced = true;
            f.processor.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
            if (held)
            {
                wheelWidth (0, true, false);
                depthAfterReplacementMove = f.processor.applyOpenGestureCountForTesting();
            }
        };
        EarlierApplyListener earlier;
        if (synthetic)
        {
            // This artificial normal listener is called before the processor by
            // JUCE's reverse iteration. It is a stress control, not a host route.
            earlier.hook = [&] (Edge at) { if (! replaced && at == Edge::begin) replace(); };
            target->addListener (&earlier);
        }
        else
            host.hook = [&] (int index, Edge at)
            {
                if (! replaced && index == target->getParameterIndex() && at == edge)
                    replace();
            };

        f.processor.addListener (&host);
        const int writes = f.applyWrites;
        const auto commands = f.processor.deferredCommandCount();
        f.processor.applyAutoGain();
        f.processor.removeListener (&host);
        if (synthetic) target->removeListener (&earlier);

        const std::array prefixes { 0, 1, 1, 1, 2, 2, 0 };
        std::printf ("  Apply host leg=%d legacy=%d synthetic=%d writes=%d native output=%d/%d match=%d/%d open=%d\n",
                     leg, int (legacy), int (synthetic), f.applyWrites - writes, host.output.begin, host.output.end,
                     host.match.begin, host.match.end, f.processor.applyOpenGestureCountForTesting());
        check (replaced && startingVisit != f.processor.currentApplyVisitForTesting()
                   && f.applyWrites - writes == prefixes[static_cast<std::size_t> (leg)],
               "Apply host: original processor stores stop at the accepted prefix");
        check (host.output.begin == 1 && host.output.end == 1
                   && host.match.begin == (targetOutput ? 0 : 1) && host.match.end == host.match.begin,
               "Apply host: original native gestures remain balanced after installed replacement");
        check (ProcessorFixture::bits (f.raw (pid::outputGain)) == programOutput
                   && ProcessorFixture::bits (f.raw (pid::autoGainMatch)) == programMatch
                   && f.processor.deferredCommandCount() == commands,
               "Apply host: genuine replacement values win without a stale rollback or retry");
        if (! held) continue;

        const auto firstWidth = ProcessorFixture::bits (f.raw (pid::width));
        check (firstWidth != programWidth && host.width.begin == 1 && host.width.end == 0
                   && depthAfterReplacementMove == 1 && f.processor.applyOpenGestureCountForTesting() == 1
                   && ! f.processor.applyGestureCommitPendingForTesting(),
               "Apply origin: stale End leaves the deeper, held Width ownership open");
        wheelWidth (1, false, false);
        wheelWidth (2, false, true);
        const auto finalWidth = ProcessorFixture::bits (f.raw (pid::width));
        f.processor.pollUndoCoalesce();
        check (finalWidth != firstWidth && f.processor.applyOpenGestureCountForTesting() == 0 && f.processor.canUndo(),
               "Apply origin: real Width End closes and commits the full nested edit");

        const auto programDrive = ProcessorFixture::bits (f.raw (pid::drive));
        writeOwnedParameter (f, pid::drive, 5.f);
        const auto editedDrive = ProcessorFixture::bits (f.raw (pid::drive));
        f.processor.undo();
        check (ProcessorFixture::bits (f.raw (pid::drive)) == programDrive
                   && ProcessorFixture::bits (f.raw (pid::width)) == finalWidth,
               "Apply origin: Undo of later independent edit keeps final Width");
        f.processor.undo();
        check (ProcessorFixture::bits (f.raw (pid::width)) == programWidth && ! f.processor.canUndo(),
               "Apply origin: next Undo restores only replacement-program Width with no phantom Apply step");
        f.processor.redo();
        check (ProcessorFixture::bits (f.raw (pid::width)) == finalWidth
                   && ProcessorFixture::bits (f.raw (pid::drive)) == programDrive,
               "Apply origin: first Redo restores the complete held Width gesture");
        f.processor.redo();
        check (ProcessorFixture::bits (f.raw (pid::drive)) == editedDrive
                   && ProcessorFixture::bits (f.raw (pid::outputGain)) == programOutput
                   && ProcessorFixture::bits (f.raw (pid::autoGainMatch)) == programMatch,
               "Apply origin: second Redo restores the later edit without touching replacement Output or Match");
        f.processor.editorBeingDeleted (editor.get());
    }
}

static juce::ToggleButton* findMonoMakerToggle (juce::Component& root)
{
    if (auto* button = dynamic_cast<juce::ToggleButton*> (&root);
        button != nullptr && button->getButtonText() == "Mono Maker")
        return button;
    for (auto* child : root.getChildren())
        if (auto* found = findMonoMakerToggle (*child))
            return found;
    return nullptr;
}

static void nestedOrigin()
{
    const auto blob = restoreProject();
    {
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        EarlierApplyListener earlier;
        HostApplyObserver host;
        host.outputIndex = f.output->getParameterIndex();
        host.matchIndex = f.match->getParameterIndex();
        bool replaced = false, nested = false, afterOriginalBegin = false;
        int restoredOutputValues = 0, restoredMatchValues = 0, valuesBeforeNested = 0;
        unsigned restoredOutputBits = 0;
        const auto recordApplyStore = f.processor.seams.beforeApplyStore;
        f.processor.seams.beforeApplyStore = [&] (const juce::RangedAudioParameter& parameter)
        {
            recordApplyStore (parameter);
            if (&parameter != f.output || replaced) return;
            // Install after the original native Begin has returned. The
            // synthetic earlier End callback below still sees the active
            // stale origin. It need not install a host state under the
            // parameter listener lock to test nested dispatch depth.
            afterOriginalBegin = host.output.begin == 1 && host.output.end == 0;
            f.processor.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
            replaced = true;
            restoredOutputValues = f.outputObserver.values;
            restoredMatchValues = f.matchObserver.values;
            restoredOutputBits = ProcessorFixture::bits (f.raw (pid::outputGain));
        };
        earlier.hook = [&] (Edge edge)
        {
            if (edge == Edge::end && replaced && ! nested)
            {
                // Synthetic earlier-listener stress: JUCE has retired the
                // original native End before iterating normal listeners. A
                // new wrapped edit of the same parameter can now begin and
                // end deeper than the still-live original Apply origin.
                nested = true;
                valuesBeforeNested = f.outputObserver.values;
                const float value = f.output->convertTo0to1 (12.f);
                anamorph::param::beginChangeGesture (f.output);
                anamorph::param::setValueNotifyingHost (f.output, value);
                f.processor.noteOwnedParamEndpoint (f.output, value);
                anamorph::param::endChangeGesture (f.output);
            }
        };
        f.output->addListener (&earlier);
        f.processor.addListener (&host);
        f.processor.applyAutoGain();
        f.processor.removeListener (&host);
        f.output->removeListener (&earlier);
        const auto final = ProcessorFixture::bits (f.raw (pid::outputGain));
        check (afterOriginalBegin && replaced && nested && host.output.begin == 2 && host.output.end == 2
                   && host.match.begin == 0 && host.match.end == 0 && f.processor.applyOpenGestureCountForTesting() == 0,
               "Apply origin: same-parameter deeper synthetic End stays ordinary while the original stale End is balanced");
        check (f.applyWrites == 1 && valuesBeforeNested == restoredOutputValues && f.outputObserver.values == restoredOutputValues + 1
                   && f.matchObserver.values == restoredMatchValues && final != restoredOutputBits,
               "Apply origin: only the nested value is sent after replacement, with no stale Apply store or suffix");
        f.processor.pollUndoCoalesce();
        const bool undoable = f.processor.canUndo();
        f.processor.undo();
        check (undoable && ProcessorFixture::bits (f.raw (pid::outputGain)) == restoredOutputBits && ! f.processor.canUndo(),
               "Apply origin: deeper same-parameter edit owns the only replacement Undo");
        f.processor.redo();
        check (ProcessorFixture::bits (f.raw (pid::outputGain)) == final,
               "Apply origin: deeper same-parameter Redo lands its own endpoint");
    }
    {
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        std::unique_ptr<juce::AudioProcessorEditor> editor (f.processor.createEditor());
        auto* toggle = editor ? findMonoMakerToggle (*editor) : nullptr;
        check (toggle != nullptr, "Apply origin: the actual Mono Maker attachment is available");
        if (toggle == nullptr)
        {
            if (editor) f.processor.editorBeingDeleted (editor.get());
            return;
        }
        HostApplyObserver host;
        host.outputIndex = f.output->getParameterIndex();
        host.matchIndex = f.match->getParameterIndex();
        bool replaced = false, nested = false;
        host.hook = [&] (int index, Edge edge)
        {
            if (index != host.outputIndex) return;
            if (edge == Edge::begin && ! replaced)
            {
                replaced = true;
                f.processor.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
            }
            if (edge == Edge::end && replaced && ! nested)
            {
                nested = true;
                toggle->setToggleState (false, juce::sendNotificationSync);
            }
        };
        f.processor.addListener (&host);
        f.processor.applyAutoGain();
        f.processor.removeListener (&host);
        const float value = f.raw (pid::monoMakerOn);
        f.processor.pollUndoCoalesce();
        check (replaced && nested && f.applyWrites == 0 && host.output.begin == 1 && host.output.end == 1
                   && host.match.begin == 0 && juce::exactlyEqual (value, 0.f) && f.processor.canUndo(),
               "Apply origin: a genuine deeper complete Button action inside host-final old End keeps its Undo ownership");
        f.processor.undo();
        check (juce::exactlyEqual (f.raw (pid::monoMakerOn), 1.f) && ! f.processor.canUndo(),
               "Apply origin: Button Undo restores only the replacement program setting");
        f.processor.redo();
        check (juce::exactlyEqual (f.raw (pid::monoMakerOn), 0.f),
               "Apply origin: Button Redo restores the genuine deeper edit");
        f.processor.editorBeingDeleted (editor.get());
    }
}

static void detachDuringApply()
{
    for (const auto edge : { Edge::begin, Edge::value, Edge::end })
    {
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        std::unique_ptr<juce::AudioProcessorEditor> editor (f.processor.createEditor());
        HostApplyObserver host;
        host.outputIndex = f.output->getParameterIndex();
        host.matchIndex = f.match->getParameterIndex();
        bool detached = false;
        host.hook = [&] (int index, Edge at)
        {
            if (index == host.outputIndex && at == edge && editor)
            {
                // No attachment callback owns a frame here. Only the
                // processor's Apply scope and native gesture are in flight.
                f.processor.editorBeingDeleted (editor.get());
                editor.reset();
                detached = true;
            }
        };
        f.processor.addListener (&host);
        const bool applied = f.appliedOnce();
        f.processor.removeListener (&host);
        if (editor) f.processor.editorBeingDeleted (editor.get());
        check (applied && detached && host.output.begin == 1 && host.output.end == 1
                   && host.match.begin == 1 && host.match.end == 1,
               "Apply origin: editor detach in a supported callback leaves the processor-owned Apply and native End balanced");
    }
}

class ParkedRestore
{
public:
    ~ParkedRestore() { releaseAndJoin(); }

    void parkOnHost()
    {
        std::unique_lock lock (mutex);
        entered = true;
        changed.notify_all();
        changed.wait (lock, [this] { return released; });
    }

    bool waitForEntry()
    {
        std::unique_lock lock (mutex);
        return changed.wait_for (lock, std::chrono::seconds (4), [this] { return entered; });
    }

    void releaseAndJoin()
    {
        {
            const std::scoped_lock lock (mutex);
            released = true;
        }
        changed.notify_all();
        if (worker.joinable()) worker.join();
    }

    std::thread worker;

private:
    std::mutex mutex;
    std::condition_variable changed;
    bool entered = false, released = false;
};

static void sameProgramAndHostAdmission()
{
    {
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        const auto before = f.engine.getMatchPublication();
        int interleaved = 0;
        f.processor.seams.atApplyHostAdmission = [&]
        {
            ++interleaved;
            f.prepare (48000.);
        };
        check (f.appliedOnce() && interleaved == 1 && f.engine.getMatchPublication().visit != before.visit,
               "Apply admission: same-program lifecycle invalidation after the decisive tuple cannot change it");
    }

    const auto blob = restoreProject();
    ProcessorFixture f;
    f.injectMeasurement (-4.f);
    auto& p = f.processor;
    ParkedRestore host;
    p.seams.atApplyHostRestoreEntry = [&] { host.parkOnHost(); };
    bool parked = false;
    const auto before = f.snapshot (false);
    p.seams.atApplyHostAdmission = [&]
    {
        host.worker = std::thread ([&] { p.setStateInformation (blob.getData(), static_cast<int> (blob.getSize())); });
        parked = host.waitForEntry();
    };
    p.applyAutoGain();
    p.seams.atApplyHostAdmission = nullptr;
    check (parked, "Apply admission: the off-thread restore reached its entry before the deadline");
    if (parked)
    {
        // The entry timeout cannot let the host install sound during these
        // observer reads. The host waits for this scope's explicit release.
        const auto after = f.snapshot (false);
        check ((p.applyHostMarkerForTesting() & 1u) != 0 && after.reads == before.reads + 1
                   && after.outputBits == before.outputBits && after.matchBits == before.matchBits && after.writes == before.writes
                   && after.outputValues == before.outputValues && after.matchValues == before.matchValues
                   && after.outputGestures == before.outputGestures && after.matchGestures == before.matchGestures
                   && after.undo == before.undo && after.redo == before.redo
                   && after.drains == before.drains && after.deferred == before.deferred
                   && f.refused (0, "host-announced", false),
               "Apply admission: the first click refuses after the marker change without writing or notifying");
    }
    host.releaseAndJoin();
    p.seams.atApplyHostRestoreEntry = nullptr;
    check ((p.applyHostMarkerForTesting() & 2u) != 0 && f.refused (0, "host-tail-unresolved", false),
           "Apply admission: unresolved restore tail cannot be drained by a refused click");
    p.flushDeferredCommands();
    p.pollUndoCoalesce();
    f.silence();
    check (p.currentApplyVisitForTesting() == f.engine.getMatchPublication().visit
               && (p.applyHostMarkerForTesting() & 7u) == 0 && f.appliedOnce(),
           "Apply admission: ordinary no-slot host install authorizes a fresh explicit click after a valid pass");

    constexpr auto lastSerial = ~std::uint64_t { 0 } >> 3;
    p.setApplyHostSerialForTesting (lastSerial - 1);
    for (bool expectPoison : { false, true })
    {
        std::thread serial ([&] { p.setStateInformation (blob.getData(), static_cast<int> (blob.getSize())); });
        serial.join();
        p.pollUndoCoalesce();
        f.silence();
        const auto marker = p.applyHostMarkerForTesting();
        check ((marker >> 3) == lastSerial && ((marker & 4u) != 0) == expectPoison,
               "Apply admission: the host serial saturates without reuse and poisons only the next arrival");
        if (expectPoison)
            check (f.refused (0, "host-serial-exhaustion", false), "Apply admission: host serial poison refuses without side effects");
        else
            check (f.appliedOnce(), "Apply admission: a still-representable host restore has a valid last serial");
    }

    // Concurrent host state installs remain unsupported. Both calls below
    // provide malformed input, and the contender must return before decode
    // while the original owner is parked at the test-controlled entry.
    ProcessorFixture isolated;
    isolated.injectMeasurement (-4.f);
    auto& ip = isolated.processor;
    const std::array<char, 4> malformed { 'n', 'o', 'p', 'e' };
    const auto hostRestore = [&] { ip.setStateInformation (malformed.data(), static_cast<int> (malformed.size())); };
    const auto markerBeforeMalformed = ip.applyHostMarkerForTesting();
    std::thread unopposed (hostRestore);
    unopposed.join();
    check (ip.applyHostMarkerForTesting() == markerBeforeMalformed
               && ip.currentApplyVisitForTesting() == isolated.engine.getMatchPublication().visit,
           "Apply admission: a serialized malformed restore neither poisons nor replaces the program");
    std::atomic<int> entryCalls { 0 };
    ParkedRestore owner;
    ip.seams.atApplyHostRestoreEntry = [&]
    {
        if (entryCalls.fetch_add (1, std::memory_order_relaxed) == 0)
            owner.parkOnHost();
    };
    owner.worker = std::thread (hostRestore);
    const bool ownerReached = owner.waitForEntry();
    check (ownerReached, "Apply admission: the original overlap owner reached its entry before the deadline");
    if (ownerReached)
    {
        std::thread contender (hostRestore);
        contender.join();
        check (entryCalls.load (std::memory_order_relaxed) == 1 && (ip.applyHostMarkerForTesting() & 5u) == 5u,
               "Apply admission: unsupported entry overlap refuses before decode and leaves the first entry owning active");
    }
    owner.releaseAndJoin();
    ip.seams.atApplyHostRestoreEntry = nullptr;
    isolated.prepare (48000.);
    isolated.silence();
    check ((ip.applyHostMarkerForTesting() & 7u) == 4u
               && isolated.refused (0, "unsupported-overlap", false),
           "Apply admission: only the original entry retires active and overlap poison remains across prepare");

}

static void secondTakeCannotAuthorizeEarlierRead()
{
    const auto blob = restoreProject();
    for (bool oldFade : { false, true })
    {
        ProcessorFixture f;
        f.injectMeasurement (-4.f);
        if (oldFade)
        {
            f.processor.abSwitchTo (1);
            f.render();
            check ((f.engine.*member (ArmedSwitch {})) == 1,
                   "Apply two takes: a trusted earlier request staged a real fade destination");
        }
        const auto before = f.processor.currentApplyVisitForTesting();
        // Use the processor's two-take engine entry with a controlled message
        // replacement between takes. This is a sequential schedule, not a
        // claim of an observed host naturally interleaving those operations.
        f.engine.setParametersFrom ([&]
        {
            const auto beforeSecondTake = f.processor.readEngineSnapshot();
            f.processor.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
            return beforeSecondTake;
        });
        const auto requested = f.processor.currentApplyVisitForTesting();
        juce::AudioBuffer<float> oldSound (2, 2048);
        oldSound.clear();
        f.engine.process (oldSound); // long enough to complete the earlier trusted fade
        check (before != requested && (f.engine.*member (DuckRequest {})).load() == 0
                   && f.engine.getMatchPublication().visit != requested && f.refused (0, "second-take-old-snapshot", false),
               "Apply two takes: a consumed ready host descriptor cannot tag an earlier read or trusted fade");
        f.silence();
        check (f.engine.getMatchPublication().visit == requested && f.appliedOnce(),
               "Apply two takes: the later actual read and valid outer pass make the host destination usable");
    }
}

static void ordinaryPresetAbort (const juce::File& preset, unsigned expectedWidth)
{
    using Result = anamorph::PresetManager::OpResult;
    struct MetadataAborted {};
    ProcessorFixture completed;
    const auto completedLoad = completed.processor.getPresets().loadFile (preset);
    // Use the real preset round trip as the oracle for the parameter's raw bits.
    const auto expectedGain = ProcessorFixture::bits (completed.raw (pid::outputGain));
    ProcessorFixture f;
    auto& p = f.processor;
    auto& manager = p.getPresets();
    f.set (pid::width, .5f);
    const auto originalWidth = ProcessorFixture::bits (f.raw (pid::width));
    const auto originalGain = ProcessorFixture::bits (f.raw (pid::outputGain));
    check (completedLoad == Result::completed && std::isfinite (completed.raw (pid::outputGain))
               && ProcessorFixture::bits (completed.raw (pid::width)) == expectedWidth
               && originalWidth != expectedWidth && originalGain != expectedGain,
           "Apply ordinary preset abort: the completed reference loads a different Width and Output Gain");
    manager.setMeta ("Before ordinary preset", "before ordinary preset", {});
    f.injectMeasurement (-4.f);
    const auto outgoing = p.currentApplyVisitForTesting();
    const auto originalName = manager.currentName();
    const auto originalBaseline = manager.baseline();
    check (outgoing != 0 && f.engine.getMatchPublication().visit == outgoing,
           "Apply ordinary preset abort: the initial ready installation has an eligible outgoing result");

    std::uint32_t abandoned = 0;
    bool reachedMetadata = false, refusedWhileOpen = false, threw = false;
    manager.beforeStateCapture = [&]
    {
        abandoned = p.currentApplyVisitForTesting();
        reachedMetadata = ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth
            && ProcessorFixture::bits (f.raw (pid::outputGain)) == expectedGain
            && manager.currentName() == originalName && manager.baseline() == originalBaseline
            && ((f.engine.*member (DuckRequest {})).load() & (1u << 12)) != 0;
        f.silence();
        refusedWhileOpen = f.refused (0, "ordinary-preset-abort-before-metadata", false);
        throw MetadataAborted {};
    };
    try { (void) manager.loadFile (preset); }
    catch (const MetadataAborted&) { threw = true; }
    manager.beforeStateCapture = nullptr;
    check (abandoned > outgoing && reachedMetadata && refusedWhileOpen && threw,
           "Apply ordinary preset abort: actual sound and DSP completion precede the failing metadata step");

    f.silence();
    const bool refusedAfterAbort = f.refused (0, "ordinary-preset-aborted-after-audio", false);
    f.render();
    const bool refusedAgain = f.refused (0, "ordinary-preset-aborted-second-click", false);
    check (p.currentApplyVisitForTesting() == 0 && f.applyWrites == 0 && refusedAfterAbort && refusedAgain
               && manager.currentName() == originalName && manager.baseline() == originalBaseline
               && ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth
               && ProcessorFixture::bits (f.raw (pid::outputGain)) == expectedGain,
           "Apply ordinary preset abort: completed audio stays installed but neither refused click modifies it or replays");

    const auto loaded = manager.loadFile (preset);
    const auto fresh = p.currentApplyVisitForTesting();
    check (loaded == Result::completed && fresh > abandoned && f.refused (0, "ordinary-preset-retry-before-audio", false),
           "Apply ordinary preset abort: the next successful load takes a fresh visit and still awaits audio");
    f.silence();
    check (f.applyWrites == 0 && f.engine.getMatchPublication().visit == fresh && f.appliedOnce(),
           "Apply ordinary preset abort: only a fresh explicit Apply after the next valid load writes");
}

static void nestedPresetCompletion (const juce::File& outerPreset, unsigned outerWidth)
{
    using Result = anamorph::PresetManager::OpResult;
    struct CompletionAborted {};

    ProcessorFixture author;
    author.set (pid::width, 1.75f);
    const auto innerWidth = ProcessorFixture::bits (author.raw (pid::width));
    const auto innerPreset = state_test_filesystem::temporaryFile (anamorph::PresetManager::fileSuffix());
    const auto xml = author.parameters.copyState().createXml();
    const bool written = xml != nullptr && innerPreset.replaceWithText (xml->toString());
    check (written && innerWidth != outerWidth, "Apply nested preset: the two real loads install different sound");
    if (! written) return;

    for (const bool innerSettles : { false, true })
    {
        ProcessorFixture f;
        auto& p = f.processor;
        auto& manager = p.getPresets();
        const auto slot = p.abActiveSlot();
        f.injectMeasurement (-4.f);
        const auto outgoingVisit = p.currentApplyVisitForTesting();
        const auto& mailbox = f.engine.*member (DuckRequest {});
        constexpr std::uint64_t completionBit = 1u << 12;
        constexpr std::uint64_t requestSequence = 0xfu << 13;
        std::uint32_t outerVisit = 0, innerVisit = 0;
        bool outerCompletedSound = false, innerCompletedSound = false;
        bool refusedDuringInner = false, innerReturned = false, aborted = false;

        try
        {
            (void) manager.loadFile (outerPreset, [&] (bool outerOk)
            {
                outerVisit = p.currentApplyVisitForTesting();
                const auto outerRequest = mailbox.load();
                outerCompletedSound = outerOk && (outerRequest & completionBit) != 0
                    && ProcessorFixture::bits (f.raw (pid::width)) == outerWidth
                    && manager.currentName() == outerPreset.getFileNameWithoutExtension();
                innerReturned = manager.loadFile (innerPreset, [&] (bool innerOk)
                {
                    innerVisit = p.currentApplyVisitForTesting();
                    const auto innerRequest = mailbox.load();
                    innerCompletedSound = innerOk && (innerRequest & completionBit) != 0
                        && (outerRequest & requestSequence) != (innerRequest & requestSequence)
                        && ProcessorFixture::bits (f.raw (pid::width)) == innerWidth
                        && manager.currentName() == innerPreset.getFileNameWithoutExtension();
                    f.silence();
                    refusedDuringInner = f.refused (0, "nested-preset-in-completion", false);
                    if (! innerSettles) throw CompletionAborted {};
                }) == Result::completed;
                throw CompletionAborted {};
            });
        }
        catch (const CompletionAborted&) { aborted = true; }

        check (outgoingVisit != 0 && outerVisit > outgoingVisit && innerVisit > outerVisit
                   && outerCompletedSound && innerCompletedSound && aborted && innerReturned == innerSettles,
               "Apply nested preset: the real completion callbacks own distinct visits and completed sound");
        check (refusedDuringInner && p.abActiveSlot() == slot,
               "Apply nested preset: the open outer command refuses Apply with the selected slot intact");
        f.silence();

        if (innerSettles)
        {
            check (p.currentApplyVisitForTesting() == innerVisit && f.engine.getMatchPublication().visit == innerVisit
                       && ProcessorFixture::bits (f.raw (pid::width)) == innerWidth && f.appliedOnce(),
                   "Apply nested preset: older abort preserves a successfully settled newer load");
        }
        else
        {
            const bool refused = f.refused (0, "nested-preset-aborted-after-audio", false);
            check (p.currentApplyVisitForTesting() == 0 && refused && f.applyWrites == 0
                       && ProcessorFixture::bits (f.raw (pid::width)) == innerWidth,
                   "Apply nested preset: the failed newer visit is retired without undoing its sound or replaying Apply");
            const auto loaded = manager.loadFile (outerPreset);
            const auto fresh = p.currentApplyVisitForTesting();
            check (loaded == Result::completed && fresh > innerVisit && f.refused (0, "nested-preset-fresh-before-audio", false),
                   "Apply nested preset: later load awaits its own fresh visit and audio pass");
            f.silence();
            check (f.applyWrites == 0 && f.engine.getMatchPublication().visit == fresh && f.appliedOnce(),
                   "Apply nested preset: only an explicit click after fresh qualification can write");
        }
    }
}

static void presetReentry()
{
    enum class Case { settled, laterSoundWrite, differentSlot, nestedCompletion, lostSoundToken,
                      incompleteMetadata, newerAnnouncement, poisoned, exhausted };
    using Result = anamorph::PresetManager::OpResult;
    ProcessorFixture author;
    author.set (pid::width, 1.25f);
    author.set (pid::outputGain, 8.f);
    const auto expectedWidth = ProcessorFixture::bits (author.raw (pid::width));
    const auto preset = state_test_filesystem::temporaryFile (anamorph::PresetManager::fileSuffix());
    const auto xml = author.parameters.copyState().createXml();
    const bool wrotePreset = xml != nullptr && preset.replaceWithText (xml->toString());
    check (wrotePreset, "Apply preset reentry: the fixture's isolated sound file was written");
    if (! wrotePreset) return;
    ordinaryPresetAbort (preset, expectedWidth);
    nestedPresetCompletion (preset, expectedWidth);

    constexpr std::uint64_t visitMask = 0x7fffffffu;
    constexpr std::uint64_t completionBit = 1u << 12, readyBit = 1u << 3;
    constexpr int requestSequenceShift = 13, completionSequenceShift = 17, visitShift = 21, slotShift = 53;

    for (const auto scenario : { Case::settled, Case::laterSoundWrite, Case::differentSlot, Case::nestedCompletion,
                                 Case::lostSoundToken, Case::incompleteMetadata, Case::newerAnnouncement,
                                 Case::poisoned, Case::exhausted })
    {
        ProcessorFixture donor;
        if (scenario == Case::differentSlot) donor.visit (1);
        check (donor.processor.getPresets().loadFile (preset) == Result::completed,
               "Apply preset reentry: the host donor loaded the same preset through its real loader");
        if (scenario == Case::exhausted)
        {
            // Both saved slots keep the Width used by the real restore callback.
            // The later A/B switches must exercise Match memory without
            // re-notifying that same parameter under JUCE's APVTS lock.
            donor.processor.abCopyToOther();
        }
        if (scenario == Case::laterSoundWrite || scenario == Case::exhausted)
            donor.set (pid::outputGain, 11.f);
        const auto hostName = scenario == Case::laterSoundWrite ? preset.getFileNameWithoutExtension()
                                                                   : juce::String { "Inline host restore" };
        if (scenario != Case::laterSoundWrite)
            donor.processor.getPresets().setMeta (hostName, "host baseline", {});
        const auto hostProject = donor.snapshot().bytes;

        ProcessorFixture f;
        f.set (pid::width, .5f);
        f.injectMeasurement (-4.f);
        auto& p = f.processor;
        auto& manager = p.getPresets();
        const auto& mailbox = f.engine.*member (DuckRequest {});
        const auto initialVisit = p.currentApplyVisitForTesting();
        check (initialVisit != 0 && f.engine.getMatchPublication().visit == initialVisit,
               "Apply preset reentry: the outgoing visit is independently eligible");
        if (scenario == Case::exhausted) p.setApplyVisitCounterForTesting (static_cast<std::uint32_t> (visitMask) - 1);
        if (scenario == Case::poisoned)
        {
            // Poisoning depends on the valid host announcement and serial,
            // so this setup can restore the sound already present.
            const auto beforePoison = f.snapshot().bytes;
            const auto initialWidth = ProcessorFixture::bits (f.raw (pid::width));
            p.setApplyHostSerialForTesting (~std::uint64_t { 0 } >> 3);
            std::thread overflow ([&] { p.setStateInformation (beforePoison.getData(), static_cast<int> (beforePoison.getSize())); });
            overflow.join();
            p.pollUndoCoalesce();
            check ((p.applyHostMarkerForTesting() & 4u) != 0
                       && ProcessorFixture::bits (f.raw (pid::width)) == initialWidth,
                   "Apply preset reentry: the earlier valid restore poisoned host admission and kept the current Width");
        }

        std::uint32_t interruptedVisit = 0;
        std::uint64_t requestSequence = 0, soundCompletion = 0;
        int completions = 0, metadataCallbacks = 0, completionCallbacks = 0;
        bool restored = false, inPresetCallback = false, metadataRefused = false, completionRefused = false;
        bool newerAnnounced = false, completeSound = false, nestedRestore = false;
        anamorph::EngineParameters nestedSound;
        std::thread newerHost;
        juce::MemoryBlock newestProject;
        if (scenario == Case::newerAnnouncement)
        {
            // Keep the Width notified by the first writer. The later host
            // still supplies its own output and metadata and a new marker.
            donor.set (pid::outputGain, -8.f);
            donor.processor.getPresets().setMeta ("Later host restore", "later baseline", {});
            newestProject = donor.snapshot().bytes;
        }
        const auto originalSoundApplied = manager.onSoundApplied;
        manager.onSoundApplied = [&] (bool soundComplete)
        {
            ++completions;
            completeSound = soundComplete;
            originalSoundApplied (soundComplete);
            soundCompletion = mailbox.load (std::memory_order_acquire);
        };
        manager.beforeStateCapture = [&]
        {
            ++metadataCallbacks;
            // Consume the original DSP completion before metadata settles. A
            // fresh authority descriptor cannot conceal a second completion.
            f.silence();
            metadataRefused = manager.currentName() == hostName && p.currentApplyVisitForTesting() == 0
                && mailbox.load() == 0 && f.refused (0, "before-preset-metadata", false);
            if (scenario == Case::incompleteMetadata)
                throw std::runtime_error ("Apply fixture stopped before preset metadata");
            if (scenario == Case::newerAnnouncement)
            {
                const auto oldMarker = p.applyHostMarkerForTesting();
                newerHost = std::thread ([&]
                {
                    p.setStateInformation (newestProject.getData(), static_cast<int> (newestProject.getSize()));
                });
                // The original load holds soundReplacement, so the new host
                // can announce but cannot install during this callback.
                const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds (4);
                while (std::chrono::steady_clock::now() < deadline)
                {
                    const auto marker = p.applyHostMarkerForTesting();
                    if ((marker & 3u) == 3u && (marker >> 3) != (oldMarker >> 3))
                    {
                        newerAnnounced = true;
                        break;
                    }
                    std::this_thread::sleep_for (std::chrono::milliseconds (1));
                }
            }
        };

        HostApplyObserver host;
        auto* width = f.parameters.getParameter (pid::width);
        host.hook = [&] (int index, Edge edge)
        {
            if (inPresetCallback || index != width->getParameterIndex() || edge != Edge::value) return;
            inPresetCallback = true;
            interruptedVisit = p.currentApplyVisitForTesting();
            requestSequence = (mailbox.load() >> requestSequenceShift) & 0xfu;
            const bool presetWriteReached = ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth;
            if (scenario == Case::lostSoundToken)
                p.seams.insideSoundReplacement = [&]
                {
                    if (nestedRestore) return;
                    nestedRestore = true;
                    p.setStateInformation (hostProject.getData(), static_cast<int> (hostProject.getSize()));
                };
            p.setStateInformation (hostProject.getData(), static_cast<int> (hostProject.getSize()));
            p.seams.insideSoundReplacement = nullptr;
            nestedSound = p.readEngineSnapshot();
            restored = presetWriteReached && manager.currentName() == hostName && p.currentApplyVisitForTesting() == 0;
            check (f.refused (0, "inside-preset-callback", false),
                   "Apply preset reentry: a host restore inside the real preset callback leaves the held bulk ineligible");
            if (scenario == Case::nestedCompletion)
            {
                // Exercise the inner hooks while the real preset still owns
                // its bulk. A separate user preset command would defer here.
                const auto joinedVisit = manager.onAboutToLoad();
                originalSoundApplied (true);
                manager.onLoadFinished (joinedVisit, true);
                const auto afterInner = mailbox.load();
                check (joinedVisit == 0 && (afterInner & completionBit) == 0
                           && ((afterInner >> requestSequenceShift) & 0xfu) == requestSequence
                           && p.currentApplyVisitForTesting() == 0,
                       "Apply preset reentry: the inner boundary issues neither a new sequence nor a DSP completion nor a visit");
            }
        };

        p.addListener (&host);
        auto result = Result::failed;
        bool metadataInterrupted = false;
        try
        {
            result = manager.loadFile (preset, [&] (bool ok)
            {
                ++completionCallbacks;
                completionRefused = ok && manager.currentName() == preset.getFileNameWithoutExtension()
                    && f.refused (0, "preset-completion-callback", false);
            });
        }
        catch (const std::runtime_error&) { metadataInterrupted = true; }
        if (newerHost.joinable()) newerHost.join();
        p.removeListener (&host);
        manager.beforeStateCapture = nullptr;
        manager.onSoundApplied = originalSoundApplied;

        check (inPresetCallback && restored && interruptedVisit > initialVisit && requestSequence != 0,
               "Apply preset reentry: actual preset notification installed a host restore and canceled the open visit");
        check (completions == 1 && completeSound && (soundCompletion & completionBit) != 0
                   && ((soundCompletion >> completionSequenceShift) & 0xfu) == requestSequence,
               "Apply preset reentry: exactly one DSP completion belongs to the original preset request");
        check (metadataCallbacks == 1 && metadataRefused,
               "Apply preset reentry: the audio completion alone does not establish settled metadata authority");
        const bool stoppedAtMetadata = scenario == Case::incompleteMetadata;
        check (metadataInterrupted == stoppedAtMetadata
                   && (stoppedAtMetadata ? completionCallbacks == 0 : result == Result::completed && completionCallbacks == 1 && completionRefused),
               "Apply preset reentry: no automatic Apply runs in either the complete or abandoned metadata callback");

        const auto finishedVisit = p.currentApplyVisitForTesting();
        if (scenario == Case::settled)
        {
            const auto expectedDescriptor = readyBit | (std::uint64_t { 1 } << slotShift)
                | (std::uint64_t { finishedVisit } << visitShift);
            check (bulkswap::same (nestedSound, p.readEngineSnapshot()) && p.abActiveSlot() == 0
                       && finishedVisit == interruptedVisit + 1 && mailbox.load() == expectedDescriptor,
                   "Apply preset reentry: matching settled sound and slot produce one fresh authority-only visit");
            check (f.refused (0, "settled-preset-before-audio", false),
                   "Apply preset reentry: a settled preset still waits for a valid callback of its own");
            f.silence();
            check (f.engine.getMatchPublication().visit == finishedVisit && p.currentApplyVisitForTesting() == finishedVisit
                       && f.applyWrites == 0 && f.appliedOnce(),
                   "Apply preset reentry: refused work never replays and only the next explicit Apply writes");
        }
        else
        {
            if (scenario == Case::laterSoundWrite)
                check (! bulkswap::same (nestedSound, p.readEngineSnapshot())
                           && ! juce::exactlyEqual (nestedSound.outputGainDb, f.raw (pid::outputGain)),
                       "Apply preset reentry: an actual resumed preset store changed the nested sound vector");
            if (scenario == Case::differentSlot)
                check (bulkswap::same (nestedSound, p.readEngineSnapshot()) && p.abActiveSlot() == 1,
                       "Apply preset reentry: equal sound cannot establish authority for a different selected slot");
            if (scenario == Case::newerAnnouncement)
                check (newerAnnounced && (p.applyHostMarkerForTesting() & 2u) != 0,
                       "Apply preset reentry: the newer valid host tail is still unresolved after the preset returns");
            if (scenario == Case::lostSoundToken)
                check (nestedRestore && bulkswap::same (nestedSound, p.readEngineSnapshot()) && p.abActiveSlot() == 0,
                       "Apply preset reentry: restoring identical sound and slot inside the first restore invalidates its sound token");
            check (finishedVisit == 0 && ((mailbox.load() >> visitShift) & visitMask) == 0,
                   "Apply preset reentry: unproven, interrupted or exhausted authority never receives a usable visit");
            f.silence();
            check (f.applyWrites == 0 && f.refused (0, "unproven-preset", false),
                   "Apply preset reentry: rendering without a proven destination neither authorizes nor replays Apply");
            if (scenario == Case::exhausted)
            {
                match_recovery_apply_tests::HostObserver widthNotifications;
                width->addListener (&widthNotifications);
                f.visit (1);
                const bool firstB = p.abActiveSlot() == 1 && ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth;
                f.injectMeasurement (-8.f);
                f.visit (0);
                check (p.abActiveSlot() == 0 && ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth
                           && ! juce::exactlyEqual (f.engine.getMatchGainDb(), -8.f),
                       "Apply preset reentry: the peer slot has its own Match result at the same Width");
                f.visit (1);
                width->removeListener (&widthNotifications);
                check (firstB && p.abActiveSlot() == 1 && ProcessorFixture::bits (f.raw (pid::width)) == expectedWidth
                           && widthNotifications.values == 0,
                       "Apply preset reentry: real B/A/B switching preserves the callback Width without a new notification");
                check (f.engine.isMatchResultMeasured() && juce::exactlyEqual (f.engine.getMatchGainDb(), -8.f)
                           && p.currentApplyVisitForTesting() == 0 && f.refused (1, "preset-exhausted-slot", false),
                       "Apply preset reentry: exhausted visits retain ordinary slot Match recall while Apply remains unavailable");
            }
            if (scenario == Case::laterSoundWrite)
            {
                bool callbackAborted = false, refusedBeforeAbort = false;
                std::uint32_t abandonedVisit = 0;
                manager.beforeStateCapture = [&]
                {
                    abandonedVisit = p.currentApplyVisitForTesting();
                    f.silence();
                    refusedBeforeAbort = f.engine.getMatchPublication().visit != abandonedVisit
                        && f.refused (0, "independent-preset-before-abort", false);
                    throw std::runtime_error ("Apply fixture abandoned an independent preset");
                };
                try { (void) manager.loadFile (preset); }
                catch (const std::runtime_error&) { callbackAborted = true; }
                manager.beforeStateCapture = nullptr;
                f.silence();
                check (abandonedVisit != 0 && callbackAborted && refusedBeforeAbort
                           && f.engine.getMatchPublication().visit != abandonedVisit && f.applyWrites == 0
                           && f.refused (0, "independent-preset-aborted", false),
                       "Apply preset reentry: an independent sound completion cannot publish authority if its metadata aborts");
                check (manager.loadFile (preset) == Result::completed && p.currentApplyVisitForTesting() != 0
                           && f.refused (0, "independent-preset-before-audio", false),
                       "Apply preset reentry: a later independent complete load receives its own pending visit");
                f.silence();
                check (p.currentApplyVisitForTesting() == f.engine.getMatchPublication().visit && f.appliedOnce(),
                       "Apply preset reentry: a later independent valid load restores fresh Apply liveness");
            }
        }
    }
    check (preset.deleteFile(), "Apply preset reentry: the isolated sound file is removed after the fixture");
}

static void abAndUndoReentry()
{
    for (bool undo : { false, true })
        for (bool afterSound : { false, true })
        {
            ProcessorFixture f, donor;
            if (undo)
            {
                writeOwnedParameter (f, pid::width, .5f);
                check (f.processor.canUndo(), "Apply Undo reentry: the ordinary outgoing Width edit is independently undoable");
            }
            else
            {
                f.visit (1);
                f.set (pid::width, 1.25f);
                f.visit (0);
                donor.visit (1);
                donor.set (pid::width, 1.25f);
                const auto intended = donor.processor.readEngineSnapshot();
                // Session saves carry the live sound and the stored B slot
                // separately. Leaving and revisiting B writes its actual
                // target before the interrupted reassertions can read it.
                donor.visit (0);
                donor.visit (1);
                check (bulkswap::same (intended, donor.processor.readEngineSnapshot()),
                       "Apply A/B reentry: the donor's stored B recalls the exact live target");
            }
            f.silence();
            f.injectMeasurement (-4.f);
            const auto blob = donor.snapshot().bytes;
            auto& p = f.processor;
            const int slot = undo ? 0 : 1;
            std::uint32_t canceledVisit = 0;
            bool fired = false, received = false;
            anamorph::EngineParameters nestedSound;
            auto restore = [&]
            {
                if (fired) return; // a nested inline restore uses the same write seam
                fired = true;
                canceledVisit = p.currentApplyVisitForTesting();
                p.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
                received = p.currentApplyVisitForTesting() == 0 && p.abActiveSlot() == slot;
                nestedSound = p.readEngineSnapshot();
                check (f.refused (slot, "ab-undo-held", false),
                       "Apply A/B and Undo reentry: inline replacement leaves the held command ineligible");
            };
            if (afterSound) p.seams.betweenStateSetApplyAndMeta = restore;
            else p.seams.insideSoundReplacement = restore;
            if (undo) p.undo(); else p.abSwitchTo (1);
            p.seams.betweenStateSetApplyAndMeta = nullptr;
            p.seams.insideSoundReplacement = nullptr;

            const auto request = (f.engine.*member (DuckRequest {})).load();
            check (canceledVisit != 0 && received && bulkswap::same (nestedSound, p.readEngineSnapshot())
                       && p.abActiveSlot() == slot && (request & (1u << 12)) != 0,
                   "Apply A/B and Undo reentry: a same-sound and same-slot restore preserves the original DSP completion");
            const auto finishedVisit = p.currentApplyVisitForTesting();
            f.silence();
            if (! undo && ! afterSound)
                check (finishedVisit == canceledVisit + 1 && f.engine.getMatchPublication().visit == finishedVisit
                           && f.applyWrites == 0 && f.appliedOnce(),
                       "Apply A/B reentry: intact destination slot and a subsequent sound completion permit a fresh explicit Apply");
            else
                check (finishedVisit == 0 && f.applyWrites == 0 && f.refused (slot, "ab-undo-unproven", false),
                       "Apply A/B and Undo reentry: late metadata or transferred Undo history cannot prove authority");
        }
}

static void interruptedUndoHistory()
{
    for (bool redo : { false, true })
    {
        ProcessorFixture f, donor;
        auto& p = f.processor;
        const auto original = ProcessorFixture::bits (f.raw (pid::width));
        writeOwnedParameter (f, pid::width, .5f);
        const auto edited = ProcessorFixture::bits (f.raw (pid::width));
        if (redo)
        {
            p.undo();
            donor.set (pid::width, .5f);
        }
        const auto expected = redo ? edited : original;
        donor.processor.getPresets().setMeta ("Restored history", "restored history", {});
        const auto blob = donor.snapshot().bytes;
        f.silence();
        check (original != edited && p.canUndo() == ! redo && p.canRedo() == redo
                   && ProcessorFixture::bits (f.raw (pid::width)) == (redo ? original : edited),
               "Apply interrupted history: the old project's endpoint is independently replayable before restore");

        bool installed = false, fired = false;
        p.seams.insideSoundReplacement = [&]
        {
            if (fired) return;
            fired = true;
            p.setStateInformation (blob.getData(), static_cast<int> (blob.getSize()));
            installed = p.abActiveSlot() == 0 && p.getPresets().currentName() == "Restored history"
                && ProcessorFixture::bits (f.raw (pid::width)) == expected && ! p.canUndo() && ! p.canRedo();
        };
        if (redo) p.redo(); else p.undo();
        p.seams.insideSoundReplacement = nullptr;
        const auto request = (f.engine.*member (DuckRequest {})).load();
        f.silence();
        check (fired && installed && (request & (1u << 12)) != 0
                   && ProcessorFixture::bits (f.raw (pid::width)) == expected,
               "Apply interrupted history: actual same-slot restore clears history inside a completed sound command");

        auto before = f.snapshot (false);
        const auto visit = p.currentApplyVisitForTesting();
        if (redo) p.undo(); else p.redo();
        // An explicit Undo or Redo polls settled edits before checking its
        // stack. The single empty poll is not a replay of the old entry.
        ++before.drains;
        const bool unchanged = f.unchanged (before, 0, "prior-project-history-replay", false);
        f.silence();
        check (! before.undo && ! before.redo && unchanged && visit == 0 && p.currentApplyVisitForTesting() == 0
                   && ProcessorFixture::bits (f.raw (pid::width)) == expected && f.refused (0, "after-prior-project-history", false),
               "Apply interrupted history: the reverse command cannot replay the prior project or reopen Apply");

        writeOwnedParameter (f, pid::width, .875f);
        const auto newEdit = ProcessorFixture::bits (f.raw (pid::width));
        check (newEdit != expected && p.canUndo() && ! p.canRedo(),
               "Apply interrupted history: an ordinary post-restore edit creates one new Undo entry");
        p.undo();
        f.silence();
        check (ProcessorFixture::bits (f.raw (pid::width)) == expected && ! p.canUndo() && p.canRedo(),
               "Apply interrupted history: ordinary Undo returns to the restored endpoint");
        p.redo();
        f.silence();
        const auto restoredVisit = p.currentApplyVisitForTesting();
        check (ProcessorFixture::bits (f.raw (pid::width)) == newEdit && p.canUndo() && ! p.canRedo()
                   && restoredVisit != 0 && f.engine.getMatchPublication().visit == restoredVisit && f.appliedOnce(),
               "Apply interrupted history: ordinary Redo replays only the new edit and earns fresh Apply authority");
    }
}

static void lateOuterBufferLoss()
{
    for (int lane : { 0, 1 })
    {
        ProcessorFixture prefix, clean, late;
        for (auto* f : { &prefix, &clean, &late })
        {
            f->set (pid::mix, 0.f);
            f->silence();
            f->prepare (48000.);
            check (f->engine.getMatchPublication().visit == 0,
                   "Apply outer buffer: prepare requires a new final destination disposition");
        }

        auto fill = [] (juce::AudioBuffer<float>& audio)
        {
            for (int i = 0; i < audio.getNumSamples(); ++i)
            {
                audio.setSample (0, i, .03125f);
                audio.setSample (1, i, -.0625f);
            }
        };
        juce::AudioBuffer<float> prefixAudio (2, ProcessorFixture::frames);
        juce::AudioBuffer<float> cleanAudio (2, 2 * ProcessorFixture::frames);
        juce::AudioBuffer<float> lateAudio (2, 2 * ProcessorFixture::frames);
        fill (prefixAudio); fill (cleanAudio); fill (lateAudio);
        lateAudio.setSample (lane, lateAudio.getNumSamples() - 1, std::numeric_limits<float>::infinity());
        prefix.processor.processBlock (prefixAudio, prefix.midi);
        clean.processor.processBlock (cleanAudio, clean.midi);
        late.processor.processBlock (lateAudio, late.midi);

        bool prefixExact = true, lateFinite = true;
        for (int ch : { 0, 1 })
        {
            for (int i = 0; i < ProcessorFixture::frames; ++i)
                prefixExact &= ProcessorFixture::bits (prefixAudio.getSample (ch, i))
                    == ProcessorFixture::bits (lateAudio.getSample (ch, i));
            for (int i = 0; i < lateAudio.getNumSamples(); ++i)
                lateFinite &= std::isfinite (lateAudio.getSample (ch, i));
        }
        check (prefixExact && prefix.engine.getMatchPublication().visit == prefix.processor.currentApplyVisitForTesting()
                   && clean.engine.getMatchPublication().visit == clean.processor.currentApplyVisitForTesting(),
               "Apply outer buffer: an identical valid first slice alone, or followed by valid samples, would authorize");
        check (lateFinite && late.engine.getMatchPublication().recoveryConfirmationPending
                   && late.engine.getMatchPublication().visit == 0 && late.refused (lane, "late-outer-fault", false),
               "Apply outer buffer: invalidating a later slice revokes the earlier candidate before final publication");
        late.injectMeasurement (-6.f);
        check (late.appliedOnce(), "Apply outer buffer: a new valid confirmed pass restores explicit Apply liveness");
    }
}

static void run()
{
    std::puts ("Apply authority: joined adoption, callback origin and host admission");
    stoppedSwitch();
    visitLifetime();
    retainedSwitchThroughPlainUndo();
    forgetSourceCapture();
    hostReplacement (false);
    hostReplacement (true);
    nestedOrigin();
    detachDuringApply();
    sameProgramAndHostAdmission();
    secondTakeCannotAuthorizeEarlierRead();
    presetReentry();
    abAndUndoReentry();
    interruptedUndoHistory();
    lateOuterBufferLoss();
}
}
