#include "PluginProcessor.h"
#include "PluginEditor.h"
#include "AbSlotIndex.h"
#include "SerializedNumber.h"   // the shared malformed-value predicate (both restore paths)
#include "ParameterDispatch.h"  // ADR-0036 round 27 (R1390): every host-notifying write is bracketed
#include "XmlBoundary.h"        // ADR-0056: the parser-safety scan both host-state paths run
#include "SerializedXml.h"      // NaN-safe formatting on private XML copies; parameter policy unchanged
#include <bit>
#include <cmath>   // std::isfinite -- the non-finite guards on the restore paths

namespace
{
struct ApplyGestureOrigin
{
    const AnamorphAudioProcessor& processor;
    const juce::AudioProcessorParameter& parameter;
    std::uint32_t visit;
    int expectedDepth;
    bool begin;
};

thread_local const ApplyGestureOrigin* activeApplyGesture = nullptr;

void dispatchApplyGesture (AnamorphAudioProcessor& processor, juce::AudioProcessorParameter& parameter,
                           std::uint32_t visit, bool begin)
{
    const ApplyGestureOrigin origin { processor, parameter, visit, anamorph::param::dispatchDepth + 1, begin };
    const juce::ScopedValueSetter<const ApplyGestureOrigin*> scope (activeApplyGesture, &origin);
    if (begin) anamorph::param::beginChangeGesture (&parameter);
    else       anamorph::param::endChangeGesture (&parameter);
}
}

AnamorphAudioProcessor::AnamorphAudioProcessor()
    : AudioProcessor (BusesProperties()
        .withInput  ("Input",  juce::AudioChannelSet::stereo(), true)
        .withOutput ("Output", juce::AudioChannelSet::stereo(), true)),
      apvts (*this, nullptr, "ANAMORPH", createAnamorphLayout()) // custom undo, not APVTS's
{
    params.bind (apvts);
    // The APVTS root type ("ANAMORPH"), read ONCE here, single-threaded. Every later
    // reader -- the restore decode, which may run on a host thread -- uses this copy
    // rather than the live `apvts.state` handle, which replaceState reassigns under
    // JUCE's own lock and which nothing outside that lock may read (D-2, ADR-0036).
    apvtsStateType = apvts.state.getType();
    // Bypass is a custom RangedAudioParameter subclass (raw-value round-trip), so it is no longer
    // an AudioParameterBool -- take the base pointer directly for getBypassParameter().
    bypassParam = apvts.getParameter (pid::bypass);

    // Parameters that used to change the reported PDC latency. Since ADR-0034 the
    // reported number is a function of the Oversampling SELECTION alone, so neither
    // of these can move it any more; they are kept as the defensive re-derivation
    // path -- `deliverLatency()` recomputes from the live state and JUCE's
    // setLatencySamples notifies the host only when the value actually differs, so
    // a Drive or Algorithm move now costs one predicate and returns. Removing them
    // would be a further (real) simplification and is deliberately NOT part of the
    // latency change. Oversampling is not an APVTS parameter (it lives in
    // InternalState), so its PDC update is driven by a callback instead.
    apvts.addParameterListener (pid::drive,      this);
    apvts.addParameterListener (pid::algorithm,  this);
    // Same route as parameterChanged, for the same reason: this fires from
    // InternalState property changes, and one of those paths is
    // setStateInformation, which a macOS AU host may call off the main thread
    // (RISK-007). On the message thread it stays synchronous.
    internal.onOversampleChanged = [this] { requestLatencyUpdate(); };

    // Observe begin/end GESTURES on the SOUND params so a whole drag folds into ONE undo step and
    // host automation (which never opens a gesture) is excluded from undo. View params are skipped.
    for (auto* p : getParameters())
        if (auto* wid = dynamic_cast<juce::AudioProcessorParameterWithID*> (p))
        {
            if (! pid::isViewParam (wid->paramID))
                p->addListener (this);
            else
                p->addListener (&viewGenWatcher); // H15 re-arm only; no gesture/undo effect
        }

    // A preset load opens NO gesture, so the gesture-gated coalescer would fold it into the baseline
    // without an undo step (host-automation path). Bracket every load: flush any settled edit first,
    // then record exactly ONE undo step for the switch, so a preset change is undoable (ADR-0008).
    // ...and RAISE THE MASKING DUCK HERE, not at the call site (ER-GUI-06). This hook is the
    // load path's own "it is definitely happening" boundary: PresetManager fires it after every
    // check that can refuse -- the missing factory id, the unparsable file, and since ER-STATE-24
    // the foreign root -- and BEFORE the first parameter moves. Both properties matter. The
    // editor used to call requestDuck() before asking the manager to load, so a load the manager
    // then REFUSED still left a request pending, and the next audio block dry-filled ~32 ms to
    // mask a swap that never happened (measured: an engaged widener's side energy at 0.4549 of
    // the control's, State test 35) -- the same "duck whose swap already happened" fault
    // AnamorphEngine::primeParameters documents for the activation route. Moving the request in
    // here rather than adding a success flag to the callers fixes all three call sites at once
    // (the menu, Load Preset..., and the prev/next buttons via step()), cannot drift between the
    // two loaders, and keeps the ordering the duck depends on: still raised before any
    // setValueNotifyingHost, so the swap is still heard only at the silent bottom.
    // A preset load installs another session's sound one parameter at a time
    // (PresetManager::applySoundTree) rather than through replaceState, so its
    // whole-sound-replacement bump is made here rather than at a replacement site -- it
    // is a wholesale replacement like the A/B and undo paths, and a restore adopted
    // after it must re-install its own sound rather than wear the preset's (D-2 §12).
    // It belongs in onLoaded, not onAboutToLoad: the bump marks COMPLETION of the sound
    // writes, the same point every other replacement bumps at (§14), and the two hooks
    // are paired on every path that can succeed (see the failure discipline in
    // PresetManager::load).
    // NO DRAIN HERE since round 16 (§23): `load`/`loadFile` drain at their own top, before the
    // refusal checks and before `step` derives its row, so a drain at this point could only
    // adopt something AFTER a relative target had been chosen. The flush and the duck stay --
    // the duck deliberately after every check that can refuse (round 26).
    // A LOAD IS A BULK SWAP (ADR-0057): the request carries the swap's sequence, and the manager
    // fires `onSoundApplied` after the load's last parameter store -- exactly once for every
    // onAboutToLoad, on every exit path -- which publishes its completion.
    presets.onAboutToLoad = [this]
    {
        pollUndoCoalesceAdopted();
        const auto previousVisitCounter = applyVisitCounter;
        const int sequence = beginBulkApply (abActive);
        engine.requestDuck (sequence, desiredApplyVisit, abActive);
        // A load that joins unfinished sound writes did not issue their visit.
        return applyVisitCounter != previousVisitCounter ? desiredApplyVisit : 0u;
    };
    presets.onSoundApplied = [this] (bool complete) { endBulkApply (complete); };
    presets.onLoadFinished = [this] (std::uint32_t openingVisit, bool settled)
    {
        if (! settled && openingVisit != 0 && desiredApplyVisit == openingVisit)
            desiredApplyVisit = 0;
        finishBulkApply (settled);
    };
    // NO COMPLETION BUMP HERE. `soundSetGen` is published from inside the load's own write-loop
    // scope (`presets.noteReplaced`), with the §24 lock still held -- the same point the two
    // processor replacement sites publish theirs. ADR-0036 §24 states the invariant and the race
    // that fixes it; this hook is only the undo step.
    presets.onLoaded      = [this] { commitPresetSwitchUndoStep(); };
    // A save changes no parameter, so nothing else would ever refresh `committed` off the
    // pre-save preset -- and the next undo would restore that stale name/identity/baseline.
    // Flush FIRST, exactly like the other program-state jumps (onAboutToLoad above, and
    // undo()/redo()): syncCommitted() clears pendingGestureCommit, so a knob gesture that
    // closed but has not been polled yet would otherwise be folded into the new baseline
    // with NO undo step -- the edit silently stops being undoable. Flushing here is safe
    // even though it runs AFTER the save's own mutations, because a save touches no
    // parameter. The step keeps the pre-edit sound and identity. Both endpoints
    // for the file just saved now compare against its newly written sound.
    // ROUND 28: ...and it does that flush WITHOUT WAITING. `pollUndoCoalesce` is the blocking
    // door -- a blocking drain and then `currentStateSet`'s blocking capture -- and a save is
    // reachable from a pumped click exactly as Undo is (R802). `rebaselineAfterSave` is the same
    // three steps with the one acquisition made a try, and `committedNeedsResync` carries the
    // repair to the next tick on the tick where a replacement is in flight.
    presets.onSaved       = [this] { rebaselineAfterSave(); };
    presets.soundParamGeneration = [this] { return soundParamGen.load (std::memory_order_relaxed); }; // S10

    // D-2 (RISK-007, ADR-0036): the program-state publication. Every mutation of the
    // metadata this processor owns republishes the immutable snapshot an
    // off-message-thread save reads -- the preset manager and InternalState report
    // theirs through these hooks, the A/B paths publish directly -- and a save that
    // is about to rewrite the preset metadata adopts a pending host restore first, so
    // the two land in the order they happened.
    presets.onMetaChanged = [this] (const auto& change) { presetMetaChanged (change); };
    // ROUND 28: non-blocking, and it costs nothing. `saveUser`'s gate has already drained to a
    // fixed point on the way in -- refusing the whole save if it could not -- so by the time the
    // write reaches here the cell is empty and this is a relaxed load. It is a `try` rather than a
    // wait so that the ONE case the gate cannot pre-empt (a restore arriving in between) comes back
    // at the next door instead of waiting for `soundReplacement` from a possibly-nested extent.
    presets.onAboutToSave = [this] { adoptPendingHostState (/*mayBlock*/ false); };
    // ADR-0008 round 25 (Devin R1279-1283), ROUND 28 (R802-807). Every preset command passes the
    // SAME admission the processor's own commands do: transaction open, own dispatch, or a
    // replacement in flight -> queued on the one FIFO; otherwise admitted with the replacement lock
    // HELD across the body. `deferIfBusy` and `adoptPending` are gone: the gate is the drain and
    // the deferral both, so there is no second door and no order in which to get them wrong.
    stateCommandHooks.soundReplacement = &soundReplacement;
    stateCommandHooks.refuseNow        = [this]
                                         { return userTransactionDepth > 0 || anamorph::param::insideDispatch(); };
    stateCommandHooks.drainToFixedPoint = [this]
                                          {
                                              adoptPendingHostState (/*mayBlock*/ false);
                                              return pendingRestore.empty();
                                          };
    // ROUND 28b (Devin R834-835): into the flush's sink while one is open, and the depth decides
    // what this deferral MEANS. See `deferredSink` in the header and `flushDeferredCommands`.
    stateCommandHooks.enqueue          = [this] (std::function<void()> c)
                                         {
                                             if (deferredSink == nullptr)
                                             {
                                                 deferredCommands.push_back (std::move (c));
                                                 return;
                                             }
                                             if (stateCommandDepth == deferredSinkDepth
                                                     && userTransactionDepth == 0)
                                                 deferredSinkRefused = true;   // no progress: a refusal
                                             deferredSink->push_back (std::move (c));
                                         };
    stateCommandHooks.nesting          = &stateCommandDepth;
    presets.stateCommand  = &stateCommandHooks;
    presets.soundReplacementLock = &soundReplacement;   // a preset load is a whole-sound replacement too (§24)
    presets.insideReplacement     = [this] { if (seams.insideSoundReplacement) seams.insideSoundReplacement(); };
    presets.noteReplaced          = [this] { noteWholeSoundReplaced(); };   // published under the §24 lock
    internal.onChanged    = [this] { publishProgram(); };

    // ADR-0008 as amended (round 14): the per-batch ownership record is sized ONCE, here, so no
    // gesture callback ever allocates. `syncCommitted()` below seeds its two value snapshots.
    batchOpenValue .assign ((size_t) getParameters().size(), 0.0f);
    batchCloseValue.assign ((size_t) getParameters().size(), 0.0f);
    batchOwnedParam.assign ((size_t) getParameters().size(), (char) 0);
    batchEpisodeParam.assign ((size_t) getParameters().size(), (char) 0);

    syncCommitted(); // establish the undo baseline

    // Snapshot BOTH A/B slots to the open (Default) state up front. The slots are otherwise filled
    // LAZILY on the first A/B switch (abEnsureInit): editing A before ever visiting B would then make
    // B born as a copy of A's ALREADY-edited state -- the edit leaks into B, so B never shows the
    // open state. Eager init makes the two slots independent from open, deterministically (the lazy
    // path made "B == open state" depend on whether the host called getStateInformation early). The
    // switch/apply logic is unchanged; this only fixes WHEN the initial snapshot is taken.
    abEnsureInit();

    // The first published snapshot, so an off-message-thread save issued before any
    // message-thread mutation still has a program to describe (D-2).
    publishProgram();
    engine.publishMatchAuthority (issueApplyVisit(), abActive);

    // D-1: the consumer for deferred latency requests. Owned by the PROCESSOR so
    // it runs with no editor open -- the reason the editor-polling candidate was
    // refuted. Guarded because a harness may construct the processor with no
    // MessageManager; there, requestLatencyUpdate() delivers synchronously instead,
    // because with no timer a stored request would never be served.
    if (juce::MessageManager::getInstanceWithoutCreating() != nullptr)
        startTimerHz (20);
}

AnamorphAudioProcessor::~AnamorphAudioProcessor()
{
    stopTimer(); // D-1 and D-2: before any member the callback touches -- or adopts -- goes away
    apvts.removeParameterListener (pid::drive,      this);
    apvts.removeParameterListener (pid::algorithm,  this);
    // Symmetric with the constructor: every parameter that got a listener there loses
    // it here, on the SAME view/non-view split. viewGenWatcher (H15) is a member, so
    // the parameters -- owned by the AudioProcessor base subobject, destroyed AFTER
    // this derived object's members -- would otherwise outlive it holding a dangling
    // listener pointer. Removing here, in the destructor BODY (before any member/base
    // teardown), makes that impossible regardless of member declaration order.
    for (auto* p : getParameters())
        if (auto* wid = dynamic_cast<juce::AudioProcessorParameterWithID*> (p))
        {
            if (! pid::isViewParam (wid->paramID))
                p->removeListener (this);
            else
                p->removeListener (&viewGenWatcher);
        }
}

// ----------------------------------------------------------------------------
//  I/O: output is ALWAYS stereo; accept stereo->stereo (default) OR mono->stereo
//  (the headline "turn Mono into Stereo" layout the host instantiates on mono
//  tracks). Mono->mono is intentionally NOT supported.
// ----------------------------------------------------------------------------
bool AnamorphAudioProcessor::isBusesLayoutSupported (const BusesLayout& layouts) const
{
    const auto& out = layouts.getMainOutputChannelSet();
    const auto& in  = layouts.getMainInputChannelSet();

    if (out != juce::AudioChannelSet::stereo())
        return false;

    return in == juce::AudioChannelSet::stereo()
        || in == juce::AudioChannelSet::mono();
}

void AnamorphAudioProcessor::prepareToPlay (double sampleRate, int samplesPerBlock)
{
    // ORDER IS LOAD-BEARING. engine.prepare() settles the whole engine from the
    // engine's OWN snapshot, so that snapshot must be current before it runs --
    // priming first is what makes a session the host restored BEFORE activation
    // (the ordinary VST3/AU order: setState, then setActive/prepareToPlay) come
    // up correct from the first sample instead of ramping to it. The trailing
    // adoption is the ordinary steady-state entry and, with no bulk swap in
    // flight, finds nothing to do -- its bitwise no-change gate skips it -- but
    // it stays as the single path by which live parameters ever reach the engine.
    // The engine runs that order itself (`prepareFrom`), reading the parameters between its two
    // takes of the request word for EACH of the prime and the trailing adoption: the trailing one
    // never re-uses the prime's snapshot, which a bulk swap's completion taken by the prime may
    // postdate (ADR-0057, precondition 5). A swap completed by the prime's first take may start in the
    // prime (its duck dropped); any other starts, ducked, at the first adoption that reads it complete.
    engine.prepareFrom (sampleRate, samplesPerBlock, [this] { return readEngineSnapshot(); });

    // Through D-1's request path, NOT updateLatency() directly (round 15,
    // ER-STATE-19). On the message thread -- every in-spec VST3 activation, the
    // standalone, pluginval -- this is the same synchronous delivery as before.
    // But a host may prepare on some other thread: JUCE's own Linux VST3 wrapper
    // services the plug-in's messages (this timer included) from a background
    // thread until the host registers an IRunLoop, and never hands over if it
    // never does; FL Studio's Patcher is known to ignore setActive's [UI-thread]
    // annotation; nothing pins an AU Initialize to main. A direct call from
    // such a thread wrote AudioProcessor::latencySamples and walked the listener
    // chain concurrently with timerCallback() doing the same on the message
    // thread, and let that tick read latency2/4/8 while engine.prepare() above
    // was rewriting them -- two data races ThreadSanitizer reports on the
    // pre-round-15 code (--reprepare-race-probe), with a reachable ending in
    // which the timer's older number lands last and nothing is pending to
    // correct it. Requesting instead makes the message thread the ONLY writer,
    // and the release store below orders this prepare's latencies before the
    // tick that reports them. State test 30.
    requestLatencyUpdate();
}

void AnamorphAudioProcessor::deliverLatency()
{
    // Message thread only, by construction: every caller either IS the message
    // thread or reached here through requestLatencyUpdate()/timerCallback().
    //
    // Deliberately does NOT touch latencyUpdateRequest. The flag must be cleared
    // exactly once per delivery, and BEFORE the state this reads is read -- so a
    // request that lands while setLatencySamples is running (which is the slow
    // part: three CriticalSections, and on a real change a heap append and a pipe
    // write) stays set and is served by the next tick. A second clear after the
    // first would swallow exactly those requests.
    setLatencySamples (engine.predictLatency (readEngineSnapshot()));
}

void AnamorphAudioProcessor::updateLatency()
{
    // ADR-0068: no host callout from an unfinished restore or under an enclosing
    // state command's replacement lock. Preserve the request for the safe door.
    if (! latencyDeliveryIsSafe())
    {
        latencyUpdateRequest.store (1, std::memory_order_release);
        return;
    }
    // Clear FIRST, then deliver: this ordering is what makes a concurrent request
    // survive rather than be lost. A message-thread prepareToPlay reaches here
    // through requestLatencyUpdate(), and the clear is right for it too -- a full
    // re-prepare supersedes any pending request.
    // ACQUIRE for the same reason timerCallback uses it: consuming a request must
    // also make the parameter write that raised it visible.
    latencyUpdateRequest.exchange (0, std::memory_order_acquire);
    deliverLatency();
}

bool AnamorphAudioProcessor::latencyDeliveryIsSafe() const noexcept
{
    // Message thread only. requestLatencyUpdate tests thread identity BEFORE
    // reaching this predicate; host/audio threads still touch only the D-1 flag.
    return restoreApplicationDepth == 0 && stateCommandDepth == 0 && pendingRestore.empty();
}

void AnamorphAudioProcessor::flushPendingLatency()
{
    if (latencyDeliveryIsSafe()
        && latencyUpdateRequest.exchange (0, std::memory_order_acquire) != 0)
        deliverLatency(); // the exchange is the only clear; callbacks may raise another request
}

// D-1 (KI-027) -- approved 2026-09-01, implemented here.
//
// `predictLatency` is const and race-free, so COMPUTING the number was never the
// problem. DELIVERING it was: setLatencySamples' notification chain takes at
// least three CriticalSections and, when the reported value actually changes,
// appends to a heap container and write()s a pipe in the Linux wrapper. Under
// VST3 host automation of drive/algorithm the caller is the AUDIO thread, so that
// is a lock, an allocation and a syscall in a realtime context -- with a
// priority-inversion variant when the host's restartComponent is synchronous.
//
// Two candidate fixes were refuted in round 2 and must not come back: polling
// from the editor does not exist when the editor is closed, and an AsyncUpdater
// reproduces the same message-posting syscall from the audio thread.
//
// What survives is a request flag plus a timer the PROCESSOR owns, so it runs
// whether or not an editor exists. On the message thread nothing is deferred at
// all, which keeps every UI edit, preset load and undo instantaneous; off it, the
// audio thread does one relaxed atomic store and returns.
bool AnamorphAudioProcessor::onMessageThreadOrNoMessageManager() noexcept
{
    // The message thread -- and, when no MessageManager exists at all (a harness;
    // see the constructor's timer guard), whichever thread is running, since then
    // there is no timer to serve anything deferred and a stored request or restore
    // would never be delivered. Shared by D-1 (the latency request) and D-2 (the
    // program-state handoff) so the two cannot answer the question differently.
    return juce::MessageManager::existsAndIsCurrentThread()
        || juce::MessageManager::getInstanceWithoutCreating() == nullptr;
}

void AnamorphAudioProcessor::requestLatencyUpdate()
{
    // Synchronous on the message thread (and in a harness with no MessageManager).
    if (onMessageThreadOrNoMessageManager())
        updateLatency();
    else
        // RELEASE, not relaxed. The flag is not the payload -- the payload is the
        // parameter (and oversampling) write that happened before this call, which
        // deliverLatency() reads on the message thread. Under relaxed ordering there
        // is no happens-before edge between those two writes, so a consumer could
        // legitimately observe the flag WITHOUT observing the value that raised it,
        // deliver the OLD latency, and clear the request -- leaving the host
        // permanently stale with nothing pending to correct it. Measured: with
        // relaxed/relaxed, a 400-move stress loop left reported 0 against a state
        // predicting 4 in roughly half of runs, even with the double-clear closed.
        // On x86-64 and AArch64 a release store is the same instruction as a relaxed
        // one plus a compiler barrier, so the audio thread still pays nothing.
        latencyUpdateRequest.store (1, std::memory_order_release);
}

void AnamorphAudioProcessor::timerCallback()
{
    // D-2 first: a restore handed over from a host thread is adopted here, on the
    // message thread, whether or not an editor exists -- this timer is the one
    // consumer that runs with the editor closed. The adoption may itself deliver a
    // latency synchronously (a changed Oversampling fires onOversampleChanged on
    // this thread), which clears the flag below; the exchange then finds nothing,
    // so nothing is delivered twice.
    // ROUND 21, same cycle as `pollUndoCoalesceFromTimer`: this timer is a message-queue consumer
    // too, so it can run inside a host's pump while a parameter's `listenerLock` is held -- and the
    // adoption's own acquisition of `soundReplacement` would then close it. `false` makes that one
    // acquisition a try: the restore stays in the cell and this timer comes round again in 50 ms.
    adoptPendingHostState (/*mayBlock*/ false);

    // ROUND 28 (Devin R802-807), AND IT IS A RETRY DOOR THIS TIMER DID NOT HAVE. Since the state
    // commands carry their own admission, one can be queued because a replacement was in flight at
    // the instant the user pressed the button -- not only, as before, because a transaction was
    // open. The doors that replay the queue were the transaction close, the user's next action and
    // the EDITOR's 24 Hz tick, and that last one is the only unconditional one: `pollUndoCoalesce-
    // FromTimer` is called from `PluginEditor::timerCallback` and from nowhere else, so with no
    // editor open there was no unconditional door at all. (The round-27 comment on that function
    // says it is called from "the processor's 20 Hz tick and the editor's 24 Hz tick"; the first
    // half was not true, and this line is what makes the sentence true rather than deleting it.)
    //
    // The FLUSH alone, not the whole poll. The flush is already non-blocking and already refuses
    // inside a dispatch, so it adds no acquisition here; polling the coalescer headlessly would
    // commit gesture steps at 20 Hz that today are committed only when an editor is open, which is
    // a behaviour change this finding gives no reason to make.
    flushDeferredCommands();

    // exchange() IS the clear for this delivery, so call deliverLatency() rather
    // than updateLatency() -- the latter would clear a SECOND time, and anything
    // stored in the window between the exchange above and that second clear would
    // be silently dropped. The audio thread's store is a bare relaxed write with
    // no acknowledgement, so a dropped request is a permanently stale reported
    // latency: nothing re-raises it until the next unrelated parameter move or a
    // re-prepare. Requests landing during deliverLatency() below are served by the
    // next tick, which is the whole point of clearing before reading.
    flushPendingLatency();
}

void AnamorphAudioProcessor::parameterChanged (const juce::String&, float)
{
    // Drive / Algorithm used to move the reported PDC; since ADR-0034 they cannot,
    // so this is a re-derivation that finds the same number and delivers nothing.
    // It is the call that used to run setLatencySamples on whatever thread moved
    // the parameter -- see requestLatencyUpdate for why that mattered and what
    // replaced it. Kept: it is the single re-derivation point, and its cost is now
    // one predicate on a value that no longer changes.
    requestLatencyUpdate();
}

void AnamorphAudioProcessor::processBlock (juce::AudioBuffer<float>& buffer, juce::MidiBuffer&)
{
    juce::ScopedNoDenormals noDenormals;

    const int totalIn  = getTotalNumInputChannels();
    const int totalOut = getTotalNumOutputChannels();

    // Clear any output channels with no corresponding input.
    for (int ch = totalIn; ch < totalOut; ++ch)
        buffer.clear (ch, 0, buffer.getNumSamples());

    // mono -> stereo: duplicate the mono input into the second channel so the
    // widening engine always sees a stereo source to turn into stereo.
    if (getMainBusNumInputChannels() == 1 && buffer.getNumChannels() >= 2)
        buffer.copyFrom (1, 0, buffer, 0, 0, buffer.getNumSamples());

    if (buffer.getNumChannels() < 2)
        return; // safety: engine requires a stereo working buffer

    // Reset the meter peak-hold / clip latches when transport (re)starts (#15) OR when
    // the playback position is repositioned mid-flight -- a seek / timeline click / loop
    // wrap -- so the held numbers track the new location, matching a play restart (Issue 3).
    bool playing = false;
    bool seeked  = false;
    if (auto* ph = getPlayHead())
        if (auto pos = ph->getPosition())
        {
            playing = pos->getIsPlaying();

            // Position in samples: prefer the host's sample clock, else derive it from
            // the musical (ppq) position so seek detection works on either kind of host.
            std::optional<juce::int64> nowOpt;
            if (auto t = pos->getTimeInSamples())
                nowOpt = *t;
            else if (auto ppq = pos->getPpqPosition())
            {
                const double bpm = pos->getBpm().orFallback (120.0);
                if (std::isfinite (*ppq) && std::isfinite (bpm))
                {
                    const double samples = *ppq * 60.0 / juce::jmax (1.0, bpm) * getSampleRate();
                    // INT64_MAX rounds up to 2^63 as a double: the upper bound
                    // must be exclusive. Invalid clocks act like absent metadata.
                    if (std::isfinite (samples) && samples >= -0x1p63 && samples < 0x1p63)
                        nowOpt = static_cast<juce::int64> (samples);
                }
            }

            if (nowOpt)
            {
                const juce::int64 now = *nowOpt;
                if (prevPosValid)
                {
                    // Playing continuously, the transport advances by exactly one block;
                    // anything else (forward jump, rewind, loop wrap) is a reposition.
                    // Unsigned differences represent the full signed-clock
                    // distance without overflowing either expected or abs(delta).
                    const auto advance = static_cast<juce::uint64> (prevPlaying ? prevPosBlock : 0);
                    const auto tolerance = static_cast<juce::uint64> (buffer.getNumSamples());
                    if (now >= prevPosSamples)
                    {
                        const auto distance = static_cast<juce::uint64> (now)
                                            - static_cast<juce::uint64> (prevPosSamples);
                        seeked = distance >= advance ? distance - advance > tolerance
                                                     : advance - distance > tolerance;
                    }
                    else
                    {
                        const auto distance = static_cast<juce::uint64> (prevPosSamples)
                                            - static_cast<juce::uint64> (now);
                        seeked = distance > tolerance || advance > tolerance - distance;
                    }
                }
                prevPosSamples = now;
                prevPosBlock   = buffer.getNumSamples();
                prevPosValid   = true;
            }
            else prevPosValid = false;
        }

    if ((playing && ! prevPlaying) || (playing && seeked))
        engine.getLevels().resetHold();
    prevPlaying = playing;

    engine.setTransportPlaying (playing); // a pause edge kills Velvet's noise tail (#4)
    // The snapshot is read BETWEEN the engine's two acquire takes of the request word, so a bulk
    // swap's forced bottom adopts only a complete destination (ADR-0057).
    engine.setParametersFrom ([this]
    {
        auto e = readEngineSnapshot();
        if (const int sp = soloPreviewMask.load (std::memory_order_relaxed); sp >= 0)
            e.mbSolo = sp; // momentary hold audition overrides the latched solo (#8)
        return e;
    });
    engine.process (buffer);
}

// ----------------------------------------------------------------------------
void AnamorphAudioProcessor::applyAutoGain()
{
    if (! onMessageThreadOrNoMessageManager()) return;

    // Apply is a fresh action against one selected program. A closed admission never drains
    // restore work or enters the ordinary command FIFO, even when Match might settle later.
    const auto busy = [this]
    {
        return userTransactionDepth != 0 || bulkApplyScopeDepth != 0 || runningDeferredCommands
            || ! deferredCommands.empty() || anamorph::param::insideDispatch()
            || writingRestore || restoreApplicationDepth != 0 || ! pendingRestore.empty();
    };
    const auto visit = desiredApplyVisit;
    if (visit == 0 || stateCommandDepth != 0 || busy()
        || (applyHostMarker.load (std::memory_order_acquire) & applyHostFlags) != 0)
        return;

    auto* outputGain = dynamic_cast<juce::AudioParameterFloat*> (apvts.getParameter (pid::outputGain));
    auto* match = apvts.getParameter (pid::autoGainMatch);
    if (outputGain == nullptr || match == nullptr) return;

    const juce::ScopedTryLock replacement (soundReplacement);
    if (! replacement.isLocked() || desiredApplyVisit != visit || stateCommandDepth != 0 || busy())
        return;
    const juce::ScopedValueSetter<int> admittedScope (stateCommandDepth, 1);

    auto marker = applyHostMarker.load (std::memory_order_acquire);
    if ((marker & applyHostFlags) != 0) return;

    // One coherent read decides the gain and its authority. Later publications on this same
    // program apply to future clicks. The host-marker CAS orders program replacement only.
    const auto publication = engine.getMatchPublication();
    if (publication.visit != visit || publication.recoveryConfirmationPending) return;
    float matchDb = publication.gainDb;
    if (seams.atApplyMeasurement) seams.atApplyMeasurement (matchDb); // State test 129
    if (! std::isfinite (matchDb)) return;
    if (seams.atApplyHostAdmission) seams.atApplyHostAdmission();
    const auto settledMarker = marker;
    if (desiredApplyVisit != visit || busy()
        || ! applyHostMarker.compare_exchange_strong (marker, settledMarker, std::memory_order_acq_rel))
        return;

    // ADR-0008, ROUND 23. THESE TWO STORES SAY WHAT THEY PRODUCED (Devin R1117-1119).
    // Apply is a USER ACTION with its own change gesture, and until this round it was the last bare
    // bracket in the tree: it opened a gesture, wrote, and declared NOTHING, so the batch close fell
    // back to a live read of the parameter -- and `setValueNotifyingHost` dispatches to every
    // listener synchronously from inside itself, so a host answering this very write is sitting in
    // that live value when the close reads it. The host's value became the user's `after` and
    // therefore the destination of the user's Redo, which ADR-0008 forbids: a step may contain only
    // values the user's own action produced. Measured before the fix, State test 96 leg A:
    // "Undo -> 6.0000, Redo -> -11.5000" with the user's own value recoverable from neither end.
    //
    // The shape is `SpectrumImager::storeOwned`'s, unchanged since round 15 and applied to the three
    // imager stores in round 21 -- capture what was there, compute what the parameter will render,
    // write, then compare the read-back. What is there afterwards either is what this store
    // installed, or it is somebody else's; those are different facts and the batch must be told
    // which. `expect` is computed by the same two conversions the parameter itself performs, so with
    // nothing else writing it is bit-identical to the read-back.
    //
    // ONE ORDERING DECISION: `was` is read BEFORE the gesture opens, not after. `storeOwned` has no
    // gesture of its own -- it runs inside one already open -- so the question does not arise there.
    // Here it does, and the pre-open value is the right `before`: the open IS the start of this user
    // action, so anything a host writes while the open is dispatching arrives AFTER the action
    // began and is not part of what the user had. It costs nothing when the parameter is already
    // owned: `noteOwnedParamWrite` forwards to `noteFirstOwnership`, which keeps the `before` the
    // first owner brought (round 17) -- a drag on Output Gain followed by Apply in the same 24 Hz
    // window is still one step starting where the drag started.
    // ROUND 24 (Devin R1092, the same defect one class wider). Apply is ONE button press and the
    // two stores below bracket TWO gestures; the first one's close is a commit point a pumping host
    // can reach, which would put Output Gain in one undo step and Level Match in the next. Found by
    // this round's own sweep over every multi-store action, in code round 23 wrote.
    const ScopedUserTransaction wholeApply (*this);

    const auto storeApplied = [this, visit] (juce::RangedAudioParameter& parameter, float norm)
    {
        if (desiredApplyVisit != visit) return;
        const float expect = parameter.convertTo0to1 (parameter.convertFrom0to1 (norm));
        const float was = parameter.getValue();
        dispatchApplyGesture (*this, parameter, visit, true);
        if (desiredApplyVisit == visit && seams.beforeApplyStore)
            seams.beforeApplyStore (parameter);
        if (desiredApplyVisit == visit)
        {
            anamorph::param::setValueNotifyingHost (&parameter, norm);
            if (desiredApplyVisit == visit)
            {
                if (! juce::exactlyEqual (parameter.getValue(), expect)) noteOwnedParamRefused (&parameter);
                else                                                      noteOwnedParamWrite (&parameter, was, expect);
            }
        }
        // An inline replacement owns the live program even if it occurred during this gesture.
        // Balance the native gesture with its original visit and let the processor ignore stale ownership.
        dispatchApplyGesture (*this, parameter, visit, false);
    };

    storeApplied (*outputGain, outputGain->convertTo0to1 (juce::jlimit (-24.0f, 24.0f, matchDb)));
    storeApplied (*match, 0.0f);
}

// ----------------------------------------------------------------------------
//  Custom Undo/Redo (per A/B slot, sound params only) -- #10 / #11 / #12
// ----------------------------------------------------------------------------
bool AnamorphAudioProcessor::isViewParam (const juce::String& id) noexcept
{
    return pid::isViewParam (id); // single shared list (presets/A-B/undo agree)
}

juce::String AnamorphAudioProcessor::soundSignature() const
{
    juce::String sig;
    for (auto* p : getParameters())
        if (auto* wid = dynamic_cast<const juce::AudioProcessorParameterWithID*> (p))
            if (! isViewParam (wid->paramID))
                // As the plug-in RENDERS it, the same question the preset modified-marker
                // asks (D-2 round 9, ADR-0036 §17). These two signatures answer "has the
                // sound changed?" for different purposes and over different parameter sets,
                // but they must not answer it differently for the same movement: signing the
                // raw normalised value here while the marker signs the rendered one would
                // record an undo step for a sub-step move on a discrete parameter -- 0.66 to
                // 0.67 on a 4-choice, both index 2 -- that the marker simultaneously
                // declares to be no change, and that undoing would neither hear nor show.
                sig << juce::String (normalisedAsRendered (*p), 5) << ',';
    return sig;
}

// ADR-0008 as amended (round 14). One bounded pass of atomic value loads -- no allocation, no
// lock, no APVTS tree read -- so it is safe from inside the parameter-listener dispatch that calls
// `parameterGestureChanged` (which JUCE delivers holding that parameter's listener lock; taking the
// APVTS lock there would invert the order a host-thread save takes them in, D-2/ADR-0036).
// ROUND 17. A `before` ENDPOINT IS WRITTEN EXACTLY ONCE PER BATCH, HERE. The guard is the whole
// mechanism: a parameter already owned keeps the value it was first taken at, so no later gesture
// of the same batch, no later store and no host write in between can move that end of the step.
// `after` is seeded to the same value, so a declaration that never produces anything -- an empty
// press -- reads as `before == after` and the poll records nothing for it.
void AnamorphAudioProcessor::noteFirstOwnership (int i, float beforeNorm) noexcept
{
    if (i < 0 || i >= (int) batchOwnedParam.size()) return;
    if (batchOwnedParam[(size_t) i] != 0) return;              // already ours: `before` is settled
    batchOwnedParam[(size_t) i] = (char) 1;
    if (i < (int) batchOpenValue.size())  batchOpenValue [(size_t) i] = beforeNorm;
    if (i < (int) batchCloseValue.size()) batchCloseValue[(size_t) i] = beforeNorm;
}

// ADR-0008 as amended (round 14). Declare a parameter the pending batch's own. Called by the
// multiband display's two unbracketed stores (see the header), and implied for every parameter a
// change gesture opens on.
void AnamorphAudioProcessor::noteOwnedParamWrite (const juce::AudioProcessorParameter* p,
                                                  float wasNorm, float nowNorm) noexcept
{
    if (p == nullptr) return;
    const int i = p->getParameterIndex();
    if (i < 0 || i >= (int) batchOwnedParam.size()) return;
    // ROUND 17: the store brings its own `before` too, and it is used only if this store is what
    // first takes the parameter -- a coupled store made after automation has already moved that
    // parameter must not reach back past the automation, and the SECOND store of a drag must not
    // move the end the FIRST one established.
    noteFirstOwnership (i, wasNorm);
    // ...and the endpoint this store produced outranks the live read the close would otherwise
    // take, for the rest of this gesture episode. A store knows what it installed; the close can
    // only see what is there, which after a reentrant host write is not the same thing.
    if (i < (int) batchEpisodeParam.size()) batchEpisodeParam[(size_t) i] |= (char) 2;
    // ROUND 15: ...AND THE STORE BRINGS ITS OWN ENDING VALUE. `batchCloseValue` used to be retaken
    // in full at every zero-crossing gesture close, which covered every coupled store made INSIDE a
    // bracket -- but not the ones made after it. `SpectrumImager::resetCrossover` and `commitFreqEditor`
    // close the primary split's gesture and only then call `spreadSplits`, so the neighbours that
    // spread pushes are stored with nothing open: the snapshot that was meant to hold their ending
    // values was taken before they moved, they read as `before == after`, and the poll dropped them
    // from the very step that moved them. One Undo then restored the reset split and left its
    // neighbours displaced -- a layout no user action ever produced. Writing the slot HERE costs
    // one float and is exact, because the caller passes what its own store installed rather than a
    // second reading of a parameter three threads write. ROUND 17 REPLACED THE RETAKE: the close
    // now reads only this episode's own gesture-declared parameters, and the bit set two lines
    // above makes it skip the ones a store has already spoken for -- so what used to be "a later
    // close retakes the whole snapshot over it" is now "no later close touches it at all".
    if (i < (int) batchCloseValue.size()) batchCloseValue[(size_t) i] = nowNorm;
}

// ADR-0008, ROUND 18. The same declaration, for a control that has no `before` to bring -- its
// gesture already took one at the open. Everything the header says about refusing to create
// ownership is the `batchOwnedParam` test below, and it is the whole of the difference.
void AnamorphAudioProcessor::noteOwnedParamEndpoint (const juce::AudioProcessorParameter* p,
                                                     float nowNorm) noexcept
{
    if (p == nullptr) return;
    const int i = p->getParameterIndex();
    if (i < 0 || i >= (int) batchOwnedParam.size()) return;
    if (batchOwnedParam[(size_t) i] == 0) return;   // not the user's: there is no endpoint to state
    if (i < (int) batchEpisodeParam.size()) batchEpisodeParam[(size_t) i] |= (char) 2;
    if (i < (int) batchCloseValue.size())   batchCloseValue[(size_t) i]   = nowNorm;
}

// ADR-0008, ROUND 19. The refusal, recorded. No ownership test: this only ever SUPPRESSES a read,
// and a read that would not have happened costs nothing to suppress. No value either -- a store
// that did not stand has none.
void AnamorphAudioProcessor::noteOwnedParamRefused (const juce::AudioProcessorParameter* p) noexcept
{
    if (p == nullptr) return;
    const int i = p->getParameterIndex();
    if (i < 0 || i >= (int) batchEpisodeParam.size()) return;
    batchEpisodeParam[(size_t) i] |= (char) 4;
}

// ADR-0008, ROUND 24 (Devin R1092). See the declaration in the header for the whole argument.
// A plain increment on a message-thread int: no lock, no allocation, nothing that can fail. The
// clamp on the way down is not defensive tidiness -- it is what keeps a re-entrant program jump
// (a host pumping the loop and the user hitting Undo inside a transaction, which zeroes
// `openGestures`) from driving this negative and leaving the poll permanently blocked.
void AnamorphAudioProcessor::beginUserTransaction() noexcept
{
    ++userTransactionDepth;
}

void AnamorphAudioProcessor::endUserTransaction()
{
    if (userTransactionDepth > 0) --userTransactionDepth;

    // ADR-0008 ROUND 25 (Devin R1279-1283): THE OUTERMOST 1 -> 0 TRANSITION IS WHERE A COMMAND
    // THAT HAD TO WAIT FINALLY RUNS. Nested transactions do nothing here -- only the boundary at
    // which the state is once again one a completed user action produced.
    // THE GUARDS LIVE IN `flushDeferredCommands`, NOT HERE (round 26). They used to be duplicated
    // at this early return and at both retry doors, and a duplicated guard is one a mutation cannot
    // reach: M114 and M115 SURVIVED their first run for exactly that reason -- the caller's copy
    // answered before the callee's could be wrong. One copy, in the function whose rule it is.

    // THE ORDER IS THE WHOLE DECISION, so it is written out rather than implied.
    //
    // 1. THE TRANSACTION'S OWN STEP IS COMMITTED FIRST, WHOLE. `pendingGestureCommit` is standing
    //    and the batch describes the entire topology action, which is exactly what round 24 built;
    //    committing it here is that invariant being honoured, not replaced. Running the command
    //    first would leave the deferred `undo()` to flush it through its own `pollUndoCoalesce()`
    //    anyway -- that call exists so an edit finished just before the click is not jumped past --
    //    but `abToggle` and `abCopyToOther` have no such flush, so relying on each command's
    //    internals would make the ordering depend on which command happened to arrive. It is
    //    stated here once instead.
    //
    // 2. ...AND ONLY THEN THE COMMANDS, in the order the user gave them. A user who pressed Undo
    //    twice inside one pumped burst gets two Undos; a user who pressed Undo and then switched
    //    preset gets both, in that order. Coalescing to the last one would be dropping a command,
    //    which is the thing this must not do.
    //
    // 3. THE BLOCKING DOOR IS THE RIGHT ONE HERE. `pollUndoCoalesce` is the user-action door, and
    //    every transaction this runs under is a user action on the message thread -- a band added
    //    or removed from `mouseDown`, a crossover reset, a typed frequency, the Apply Gain button.
    //    RISK-009's rule is about the TIMER doors, which must not wait on a replacement; this is
    //    not one of them (ADR-0036 section 26). The try-lock door would be the WRONG one here for
    //    a reason of its own: `pollUndoCoalesceFromTimer` returns WITHOUT COMMITTING when a
    //    replacement is in flight, which at this one boundary would silently drop the step point 1
    //    exists to record.
    //
    //    AND THE DOOR IS NOT THE WHOLE QUESTION -- THE LOCK ALREADY HELD ABOVE US IS. JUCE holds
    //    the parameter's `listenerLock` across BOTH the plug-in's listeners and the `finalListener`
    //    (juce_AudioProcessorParameter.cpp:101-108 for a gesture end, :113-120 for a value), so a
    //    transaction entered from a host's pump -- knob write -> host pumps from the callback ->
    //    imager `mouseDown` -> `addBandAt` -> this close -- reaches the poll with that lock held and
    //    takes the APVTS lock under it. That is the R1204 edge round 21 fixed for the timer doors,
    //    and it is NOT a round-25 regression: before this round the same scenario ran `undo()`'s own
    //    blocking `pollUndoCoalesce` at a strictly deeper point under exactly the same held lock, so
    //    deferral can only reduce the exposure -- the command no longer polls under it at all, and
    //    this boundary poll happens only when a command was deferred, i.e. only when a poll was
    //    going to happen there anyway. Stated rather than left to the door classification, because
    //    the door classification does not cover it.
    //
    // 4. NOTHING HERE RUNS WHEN NOTHING WAS DEFERRED. The early return above is what keeps the
    //    no-command case byte-identical to round 24: an ordinary Add still leaves its commit for
    //    the poll that follows the press, so click-to-add-and-drag stays ONE step instead of being
    //    split by an eager commit at the end of `addBandAt`.
    //
    // 5. AND IT DRAINS, rather than flushing once. A command runs with the depth back at zero, so a
    //    transaction it starts -- its own stores dispatch to the host, the host pumps, the user's
    //    queued Add-band click arrives -- is an ORDINARY transaction that can itself have a command
    //    deferred into it; that inner 1 -> 0 close then finds `runningDeferredCommands` raised and
    //    returns without flushing. Flushing once would leave that command sitting in the queue
    //    until some LATER user transaction happened to close, which for a user who performs no
    //    further multi-store action is never. "Nothing is dropped" has to mean bounded, not merely
    //    not-erased, so the outer loop re-tests.
    //
    //    WHY IT TERMINATES, corrected in round 26 because the round-25 sentence here was loose. It
    //    said "every further iteration needs a fresh command, and a command is only ever queued by a
    //    real user action the host pumped in" -- the second half is false: State test 100 leg E
    //    queues one from inside a command, with no user action anywhere. The real argument is the
    //    DEPTH GUARD. A command runs with the depth at zero, so `deferWhileUserTransactionActive`
    //    returns false to it and it cannot re-queue itself; the only way to add to the list is to
    //    open a transaction first, and a command opens a bounded number of those. Mutation M114 is
    //    what makes this concrete: delete the depth guard and the flush becomes eligible at an INNER
    //    boundary, where the depth is still non-zero -- so the first deferred command re-defers
    //    ITSELF into the loop that is running it, and the suite does not terminate. The guard is
    //    what bounds this loop, not a fact about how commands arrive.
    flushDeferredCommands();
}

// ADR-0036 ROUND 26 (Devin R651), AND THE WHOLE OF THIS ROUND'S CHANGE IS THE WORD `Try`.
//
// THE CYCLE. Round 25 put `pollUndoCoalesce()` -- the BLOCKING door -- at the transaction's
// `1 -> 0` boundary. That boundary is reachable from inside a parameter listener's dynamic extent,
// because a host that pumps its message loop from a listener callback dispatches whatever UI
// events are queued, and one of them is the Add-band click that opens and closes a whole user
// transaction. JUCE holds that parameter's `listenerLock` across the entire dispatch
// (juce_AudioProcessorParameter.cpp:101-108 for a gesture end, :113-120 for a value), so:
//
//   message thread:  holds listenerLock(P)  ->  flush  ->  pollUndoCoalesce
//                    ->  currentStateSet  ->  copyStateWithRawValues  ->  WAITS for soundReplacement
//   host thread:     setStateInformation  ->  installRestoredSound  ->  applySoundTree
//                    ->  HOLDS soundReplacement  ->  apvts.replaceState
//                    ->  setValueNotifyingHost  ->  WAITS for listenerLock(P)
//
// A real two-thread cycle. It is NOT a new mechanism: `syncCommitted` names it in as many words --
// *"an adoption reached from a TIMER may not wait for that lock -- the timer can be running inside
// a host's pump with a parameter's `listenerLock` held, which is the RISK-009 cycle"* -- and round
// 21 closed the timer doors with a try. What round 25 did was open a NEW door onto the same cycle
// and give it the blocking arm, on the argument that "every transaction this runs under is a user
// action on the message thread". That argument is about WHO STARTED the action, and the cycle is
// about WHAT IS ON THE STACK. Corrected here.
//
// THE RULE, stated once and enforced by construction: NOTHING THAT CAN BLOCK ON `soundReplacement`
// RUNS FROM THIS DOOR. The try never waits, so the message thread can never be the waiting half of
// THAT cycle, whether or not it happens to be inside a listener's extent -- which is what makes it
// a proof rather than a reachability argument. A try that SUCCEEDS is itself the evidence that no
// holder exists at that instant; a try that FAILS means one may, and the answer is the same
// sentence ADR-0036 section 26 already gives its timer doors: consume nothing and come back.
//
// AND THE SCOPE OF THAT PROOF IS ONE MUTEX, WHICH IS NOT THE WHOLE CYCLE. `copyStateWithRawValues`
// takes `soundReplacement` (free, recursively, under the try below) and THEN BLOCKS on the APVTS
// `valueTreeChanging` lock inside `apvts.copyState()`. ThreadSanitizer reports that edge on this
// door against the FIXED tree, and the opposite order -- `replaceState` holding the APVTS lock and
// then taking a parameter's `listenerLock` -- is the one a host thread's restore takes. That pair
// is RISK-009's round-20 escalation verbatim: not a new cycle, not one this round created (round
// 21's timer doors try on `soundReplacement` alone and have the same residual), and not one an
// agent may close, because closing it is a threading-model change. Devin R651 names the
// `soundReplacement` edge and that edge is closed here.
//
// ROUND 28 CLOSED THE APVTS EDGE AT THIS DOOR TOO, and round 35 corrects the sentence that used to
// end this paragraph ("the APVTS edge is NOT [closed]"). It was written before ADR-0036 section 31
// existed and it is what a reader of `pollUndoCoalesceFromTimer` was left with. The rule section 31
// states is: EVERY THREAD THAT CAN HOLD `valueTreeChanging` WHILE WAITING FOR A `listenerLock` MUST
// TAKE `soundReplacement` FIRST -- both of this plug-in's `replaceState` sites are inside it
// (`applyStatePreservingView`, `applySoundTree`) and so is the host-thread `copyState` in
// `copyStateWithRawValues`. The body below runs under the try it holds, so a successful try is the
// evidence that no such thread exists at that instant, and the APVTS acquisition inside it cannot be
// half of the cycle. What RISK-009 still carries OPEN contains no Anamorph lock at all: JUCE's own
// APVTS 10 Hz timer blocking on `valueTreeChanging`, and a host nesting two parameters' listener
// locks. State test 113 measures all five steps of that argument rather than asserting it.
//
// WHAT "COME BACK" MEANS HERE, and why nothing is dropped. The refusal happens BEFORE the queue is
// moved and BEFORE `pollUndoCoalesceAdopted` runs, so `pendingGestureCommit` is left standing and
// the commands are left queued -- exactly the round-24 state. Both doors below call this, so the
// retry is the next poll: the user's next action, or the 20/24 Hz tick, whichever comes first.
// The ORDER round 25 established is untouched, because it is enforced inside one iteration: the
// transaction's own step is committed by `pollUndoCoalesceAdopted` and only then do the commands
// run, and a refusal skips BOTH rather than half.
//
// THE COMMANDS RUN WITH THE LOCK RELEASED, not under it. `undo()` reaches `applyStatePreservingView`
// and a preset load reaches `applySoundTree`, both of which take `soundReplacement` themselves and
// call out to the host from inside it; running them under a lock this function held would be the
// inversion pointing the other way -- the one State test 27 hangs on (measured, round 21).
//
// ROUND 27 (Devin R1390) CLOSED WHAT ROUND 26 WROTE DOWN HERE AND DID NOT FIX. The paragraph this
// replaces said it plainly: the commands' OWN acquisitions are still blocking, and
// `pollUndoCoalesceFromTimer` is one of the two doors that runs them -- so a tick reached from a
// host's pump could still block, which is exactly what section 26 forbids its timer doors. Devin
// named the same shape at `pollUndoCoalesceFromTimer`, and the report is right:
//
//   message thread:  holds listenerLock(P) -> host pumps -> the 20 Hz tick runs
//                    -> flushDeferredCommands -> the try below SUCCEEDS and is RELEASED
//                    -> a deferred undo/redo/A-B/preset runs
//                    -> applyStatePreservingView -> WAITS for soundReplacement
//   host thread:     HOLDS soundReplacement -> apvts.replaceState -> setValueNotifyingHost
//                    -> WAITS for listenerLock(P)
//
// The try proves nothing about the command, because the command acquires AFTER it is released.
//
// THE OWNER'S DECISION, ALREADY APPROVED AND IMPLEMENTED HERE: a timer-facing retry may inspect,
// may do non-blocking bookkeeping, may DECIDE that work is ready -- and may not EXECUTE a command
// that can block while still inside a parameter listener's dynamic extent. So the question the
// door asks is the invariant itself, and `anamorph::param::insideDispatch()` is what finally makes
// it askable: every parameter write this plug-in makes is bracketed (`src/ParameterDispatch.h`,
// and `scripts/check-dispatch.py` fails the build on an unbracketed one), so a non-zero depth means
// this thread's stack really may contain a `listenerLock`. Outside that extent the message thread
// holds NO listener lock, so a blocking acquisition here cannot be half of any cycle: the host
// thread's `replaceState` gets the `listenerLock` it wants, finishes, and releases
// `soundReplacement`.
//
// THE RETRY IS THE SAME ONE, and that is why nothing strands. A dispatch extent ENDS -- it is one
// parameter call -- so the depth is zero again by the time the pumped event returns, and the next
// door (the user's next action, or the next 20/24 Hz tick) finds it zero and runs the queue. There
// is no sleep, no added delay and no new scheduler: the two doors round 26 already installed are
// the retry, and this guard only decides which visit does the work.
//
// WHAT IS LEFT OF ROUND 26'S TRY, deliberately. It stays, ahead of the commands, for the
// preliminary poll -- `pollUndoCoalesceAdopted` reaches `currentStateSet` and a concurrent restore
// may own the lock at that instant. It is no longer load-bearing for the CYCLE (the guard above
// answers that), which is why the round-26 sentence claiming it was a proof "by construction" is
// not repeated.
void AnamorphAudioProcessor::flushDeferredCommands()
{
    // ONLY AT THE OUTERMOST BOUNDARY (round 24/25's rule, and now stated only here): an inner
    // close still sees a half-applied outer topology. ONLY ONCE AT A TIME: a command runs with the
    // depth back at zero, so a transaction it starts is an ordinary one whose own close -- and the
    // poll inside `undo()`/`redo()` -- would otherwise re-enter this loop while `queued` is being
    // walked, running commands out of the order the user gave them.
    if (userTransactionDepth != 0 || deferredCommands.empty() || runningDeferredCommands)
        return;

    // ...AND ONLY OUTSIDE A PARAMETER LISTENER'S DYNAMIC EXTENT (round 27, Devin R1390). Every
    // command below can block on `soundReplacement`; none of them may do so from inside a dispatch.
    // Nothing is consumed and nothing is decided -- the step still pends, the queue is untouched,
    // and the next door does the work once the extent this is nested in has returned.
    if (anamorph::param::insideDispatch())
        return;

    const juce::ScopedValueSetter<bool> running (runningDeferredCommands, true);

    using CommandList = std::vector<std::function<void()>>;

    while (! deferredCommands.empty())
    {
        // The drain first and OUTSIDE the try below, exactly as `pollUndoCoalesceFromTimer` does
        // it: the adoption calls out to the host from inside itself. Its own non-blocking arm is
        // round 25's, and it refuses while a transaction is open -- the depth is zero here.
        adoptPendingHostState (/*mayBlock*/ false);

        {
            const juce::ScopedTryLock notWhileReplacing (soundReplacement);
            if (! notWhileReplacing.isLocked())
                return;   // nothing consumed: the step still pends and the commands are still queued
            pollUndoCoalesceAdopted();
        }

        auto queued = std::move (deferredCommands);
        deferredCommands.clear();             // `queued` owns them now; a moved-from vector is
                                              // valid but unspecified, so this is stated. It also
                                              // makes the iterated container a LOCAL, so a nested
                                              // `push_back` cannot reallocate under the loop below.

        CommandList spawned;    // what the commands that RAN asked for, in the order they asked
        CommandList produced;   // what the ONE command in hand asked for, cleared before each
        size_t index    = 0;
        bool   refused  = false;
        int    admitted = 0;

        for (; index < queued.size(); ++index)
        {
            if (! queued[index]) continue;

            // ROUND 28b (Devin R834-835). WHETHER THE COMMAND MADE ANY PROGRESS IS WHAT MAKES THE
            // TWO KINDS OF DEFERRAL TELLABLE APART -- see `deferredSink` in the header for the two
            // witnesses and why each one is sound. Not the queue's SIZE: a command that RUNS may
            // legitimately queue work (State test 100 leg E, State test 101 leg H), so a queue that
            // comes back the same size says nothing about which of the two happened, which is
            // precisely the defect the finding names.
            produced.clear();
            {
                const juce::ScopedValueSetter<CommandList*> sink    (deferredSink, &produced);
                const juce::ScopedValueSetter<int>          atDepth (deferredSinkDepth, stateCommandDepth);
                const juce::ScopedValueSetter<bool>         mark    (deferredSinkRefused, false);

                queued[index]();

                refused = deferredSinkRefused;
            }

            if (refused)
                break;      // ...and the batch stops HERE: see the rebuild below

            ++admitted;
            for (auto& c : produced)
                spawned.push_back (std::move (c));
        }

        // NOTHING IS DROPPED, NOTHING IS DUPLICATED, NOTHING CHANGES PLACES. The refused command
        // goes back at the HEAD -- it is still the oldest thing the user asked for -- followed by
        // every command that was behind it, in its own order, and then by the work the commands
        // that did run asked for, which is where round 25's rule puts it (behind everything that
        // was already in front of it). The round-28 version walked the whole batch and compared
        // sizes afterwards, so a refused command at the front was overtaken by the ones behind it
        // and only re-run on a later pass -- the defect R834-835 reports, in this repository's own
        // code.
        CommandList rebuilt;
        rebuilt.reserve (produced.size() + (queued.size() - index) + spawned.size() + deferredCommands.size());
        if (refused)
        {
            for (auto& c : produced)                    // the retry its admission queued, first
                rebuilt.push_back (std::move (c));
            ++index;                                    // ...so its slot in the batch is consumed
        }
        for (size_t j = index; j < queued.size(); ++j)  // everything that was behind it
            rebuilt.push_back (std::move (queued[j]));
        for (auto& c : spawned)                         // then what the commands that ran asked for
            rebuilt.push_back (std::move (c));
        for (auto& c : deferredCommands)                // then anything queued with no sink open
            rebuilt.push_back (std::move (c));
        deferredCommands = std::move (rebuilt);

        // NO PROGRESS MEANS THE NEXT DOOR DOES IT, and "progress" is a command that actually ran
        // rather than a queue that got shorter. Walking the same batch again here would spin this
        // loop on the message thread against whatever holds the replacement lock, for as long as
        // that thread holds it -- and the doors that come back are the ones that always did: the
        // transaction close, the user's next action, and the 20/24 Hz ticks.
        if (refused || admitted == 0)
            return;
    }
}

// ADR-0008 ROUND 25 (Devin R1279-1283). See the declaration for the whole argument.
//
// RE-ENTRANCY OF THE FLUSH ITSELF is what `runningDeferredCommands` is for, and it is not
// theoretical: a deferred command runs with the depth already at zero, so anything IT does --
// opening a gesture, polling, even starting a transaction of its own -- takes the ordinary path,
// and a transaction started from inside a command would otherwise re-enter this flush while
// `queued` was still being walked. With the depth at zero this function also refuses to queue, so
// a command cannot defer itself into the list it is being run from.
anamorph::StateCommandGate AnamorphAudioProcessor::admitStateCommand (std::function<void()> retry,
                                                                      bool drainFirst,
                                                                      const std::function<void()>& afterDrain)
{
    return anamorph::StateCommandGate { stateCommandHooks, std::move (retry), drainFirst, afterDrain };
}

// ADR-0008, ROUND 20. The request, armed. Deliberately weaker than every `note*` above it: no
// ownership test, no episode bit, no step. It says only "the control whose notification is running
// is about to ask for this", and the only reader is the close, which prefers it to its live read.
AnamorphAudioProcessor::AttachmentRequest
AnamorphAudioProcessor::noteAttachmentRequest (const juce::AudioProcessorParameter* p,
                                               float norm) noexcept
{
    const AttachmentRequest prev = attachRequest;
    if (p != nullptr)
    {
        const int i = p->getParameterIndex();
        if (i >= 0) attachRequest = { i, norm };
    }
    return prev;
}

// ...and disarmed, by restoring whatever was armed before. Restoring rather than clearing is what
// makes a nested control notification safe: the inner one puts the outer one's request back.
//
// THE SAVE HAS TO BE PER NOTIFICATION DEPTH, not per control (round 34, Devin
// `src/PluginEditor.h:R256-262`). This call does exactly what it is told, so a caller that keeps one
// slot and is re-entered before its own restore overwrites the outer save with the inner one, and
// the outer restore then hands back a blank -- leaving an enclosing gesture's close to fall back to
// a live read. `AttachmentWitness` keeps a stack for that reason.
void AnamorphAudioProcessor::restoreAttachmentRequest (AttachmentRequest prev) noexcept
{
    attachRequest = prev;
}

// The ownership record starts empty and both edges read the live sound: called wherever the undo
// bookkeeping is dropped wholesale (a program state jump, an Undo, a Redo, a preset switch)
// -- AND at the open of a FRESH pending batch, which is the fifth caller and the only one
// that is a user gesture rather than a jump (see the `pendingGestureCommit` test there).
void AnamorphAudioProcessor::resetBatchOwnership()
{
    // ROUND 17: clearing ownership is the whole of a re-base. The two value arrays used to be
    // re-snapshotted here from every parameter; they are now written per slot at first ownership,
    // so a slot nobody owns holds a stale value that nothing can read -- the poll skips it on
    // `batchOwnedParam` before it looks at either end.
    for (auto& c : batchOwnedParam)   c = (char) 0;
    for (auto& c : batchEpisodeParam) c = (char) 0;
}

void AnamorphAudioProcessor::syncCommitted (bool mayBlock)
{
    // ROUND 21: THE ONE LINE HERE THAT TAKES A LOCK. `currentStateSet` copies the parameter tree
    // under `soundReplacement`, and an adoption reached from a TIMER may not wait for that lock --
    // the timer can be running inside a host's pump with a parameter's `listenerLock` held, which
    // is the RISK-009 cycle. Everything else below is message-thread scalars and a signature built
    // from one-at-a-time parameter reads, so it runs unconditionally: a restore's adoption still
    // clears the gesture bookkeeping and re-anchors the ADR-0053 edge even when the snapshot is
    // deferred. Deferring only the snapshot, and only for one tick, is what keeps that split safe.
    if (mayBlock)
    {
        committed = currentStateSet();
        committedNeedsResync = false;
    }
    else
    {
        const juce::ScopedTryLock notWhileReplacing (soundReplacement);
        if (notWhileReplacing.isLocked()) { committed = currentStateSet(); committedNeedsResync = false; }
        else                                committedNeedsResync = true;
    }
    committedSig = soundSignature();
    lastPolledSig = committedSig;
    openGestures = 0;             // A/B switch / preset / session load is not a user gesture
    pendingGestureCommit = false;
    pendingStepWheelKey = lastStepWheelKey = 0; // ADR-0053: ...and it is not this scroll either
    pendingStepNamed = false;
    // ADR-0053, round 11. A PROGRAM STATE JUMP IS AN EDGE TOO, and this line is the difference
    // between the foreign-write rule working and breaking the rule it serves. Every jump -- this
    // one, a preset load, Undo, Redo -- polls FIRST and applies its parameters AFTER, and applying
    // them notifies the host, so `soundParamGen` advances once per sound parameter with no poll
    // behind it. Left alone, the next gesture's open compares against a generation that is stale
    // by N, decides a batch nothing foreign touched is carrying somebody else's write, and the
    // notch after THAT starts a second undo step instead of extending -- a two-notch scroll taken
    // right after an Undo becoming two steps, which is exactly what ADR-0053 exists to prevent.
    // Re-synced AFTER the jump's own writes, for that reason. State test 86 leg T.
    gestureEdgeGen   = soundParamGen.load (std::memory_order_relaxed);
    foreignSinceEdge = false;
    resetBatchOwnership();        // ADR-0008 round 14: ...and the batch owns nothing across a jump
}

// A full snapshot: parameters PLUS the live preset name + clean baseline (#6). The params carry the
// additive `raw` attribute so A/B slots + undo round-trip discrete params exactly (no snap drift).
AnamorphAudioProcessor::StateSet AnamorphAudioProcessor::currentStateSet()
{
    return { copyStateWithRawValues(), presets.currentName(), presets.baseline(), presets.selection() };
}

// Restore a state set: parameters (keeping the shared view params) AND the
// preset metadata, so the name + dirty-star reappear exactly as stored (#6).
void AnamorphAudioProcessor::applyStateSet (const StateSet& s)
{
    // The two halves are independent (ADR-0037): every StateSet carries a non-empty baseline
    // decided from bytes -- currentStateSet copies the manager's, readSlot derives a legacy
    // slot's at decode -- so setMeta no longer reads the live parameters, and the order of these
    // two statements is no longer load-bearing. It used to be: an empty baseline was resolved by
    // a live read that was right only because the parameters had just been applied, and an
    // audio-thread automation write landing between the two was absorbed into the clean
    // baseline. The seam is where a test lands exactly that write and requires the slot to read
    // DIRTY afterwards. Empty in production.
    applyStatePreservingView (s.params);
    if (seams.betweenStateSetApplyAndMeta) seams.betweenStateSetApplyAndMeta();
    presets.setMeta (s.name, s.baseline, s.selection);
}

void AnamorphAudioProcessor::applyStatePreservingView (const juce::ValueTree& target)
{
    // Restore a snapshot but keep the CURRENT shared view/Settings params (#10/#13).
    //
    // ONE BOUND, NAMED ONCE, AND THAT IS THE WHOLE REASON IT IS A LOCAL (round 28, PREfast C6001
    // 272/273). The capture loop below and the write-back loop at the end used to spell the bound
    // `std::size (pid::viewParams)` separately. MSVC `/analyze` does not fold `std::size` on an
    // `inline constexpr` array, so it kept the bound as a symbol and never correlated the two
    // occurrences across the `replaceState` / `reassertParameters` calls between them: it explored
    // {first loop 0 trips} x {second loop >= 1 trip} and reported `saved` read uninitialised at the
    // write-back. That path does not exist -- `viewParams` has exactly one element
    // (src/PluginParameters.h:72), both loops are unconditional, and nothing between them can
    // divert control -- but the analyzer cannot see it while the bound is written twice. Written
    // once, a flow that assumes it is zero in the first loop must assume it is zero in the second
    // too, and the read disappears with it.
    //
    // NOT AN INITIALISER. `= {}` would be a dummy write: on every feasible path it stores a 0.0f
    // that the capture loop immediately overwrites, and on the infeasible path it is meant to cover
    // it would silently restore Bypass to "off" instead of failing loudly. The policy is that
    // initialization is never weakened and no dummy write is added to quiet a static analyzer.
    constexpr size_t viewCount = std::size (pid::viewParams);
    static_assert (viewCount > 0, "applyStatePreservingView's capture loop must run at least once");
    float saved[viewCount];

    // The same three steps as a host restore's sound half (applySoundTree), on the
    // editor's own thread: repair the serialized text on OUR copy, hand that copy to
    // JUCE in ONE locked replaceState, then re-assert the exact raw values. A slot
    // tree adopted verbatim from a restored session can carry a malformed value just
    // as a session can, and the repaired text has to reach the LIVE tree through
    // JUCE's lock here too -- an unlocked write into `apvts.state` would race an
    // off-message-thread save's locked copyState (D-2, ADR-0036).
    // OUTSIDE the §24 scope, deliberately. This seam exists so a test can hold a replacement open
    // at its LAST INSTANT BEFORE IT BEGINS and let a host restore run to completion there; the
    // replacement then finishes and is the last writer. That is a legal ordering under §24 -- two
    // replacements one after the other -- and it is what State tests 45 and 50 are about. Firing it
    // inside the scope would make the restore they wait for block on this thread, so the seam would
    // spin out its bound and the tests would pass on a timeout rather than on the ordering. The
    // interleave §24 forbids is reached through `insideSoundReplacement` instead, which fires
    // part-way through the write loop where the mixture is actually made.
    if (seams.beforeSoundReplacementWrites) seams.beforeSoundReplacementWrites();

    // §24: the same mutual exclusion as applySoundTree. This path is message-thread only, but the
    // replacement it can interleave with -- a host thread's decode installing a restored sound --
    // is not, and an A/B apply or an undo torn against that decode mixes two sessions exactly as
    // two restores do. The view-param restore below is inside the scope for the same reason.
    const juce::ScopedLock oneAtATime (soundReplacement);

    // INSIDE the scope, with the write-back at the end of this function. The view params are the
    // one part of this replacement that is READ from the live sound rather than taken from the
    // snapshot, so capturing them before the exclusion would let a host thread's decode-install
    // move Bypass between the read and the write and settle a sound that is the slot's everywhere
    // else and the restore's there -- the mixture this rule forbids, in the one place State test
    // 62's oracle cannot see it (it classifies the preset-carried set, and Bypass is excluded).
    for (size_t i = 0; i < viewCount; ++i)
        saved[i] = apvts.getParameter (pid::viewParams[i])->getValue();

    auto copy = target.createCopy();
    repairSerializedValues (copy);
    anamorph::param::replaceState (apvts, copy);
    // Synchronously force every parameter to its exact (raw) value from the snapshot, so undo /
    // redo / A-B apply propagate exactly like host state restore -- replaceState alone can leave a
    // param at a stale/snapped value (see reassertParameters). View params are re-overridden below.
    // FROM THE ORIGINAL, NOT FROM `copy` (ADR-0037): replaceState made `copy` the live tree and
    // then flushed each parameter's RENDERED value back into it, so asserting from `copy` re-derived
    // the target one store/report pass further from the bytes. The resolver embodies the repair.
    reassertParameters (target, /*notifyHost*/ true); // undo/redo/A-B is editor-initiated: notify host+editor

    for (size_t i = 0; i < viewCount; ++i)
        anamorph::param::setValueNotifyingHost (apvts.getParameter (pid::viewParams[i]), saved[i]);

    // A state set replaced the live sound, and it is finished replacing it: the counter
    // is bumped HERE, after the last write, so replacements are ordered by completion
    // (D-2 §14). Bumping at the top ordered them by start, which let a replacement that
    // began earlier and finished later leave its sound live under a higher token.
    noteWholeSoundReplaced();
}

// apvts.copyState() with each PARAM node additively stamped with its exact raw getValue(): pluginval
// sets RAW normalised values and expects them back within 0.1, but APVTS serialises the DENORMALISED
// (snapped) value, which for discrete params (Bool/Choice/Int) can be >0.1 from the raw value. The
// `raw` attribute carries the exact value so the round-trip is bit-faithful. Additive + backward-
// compatible: the APVTS `value` is unchanged, old sessions/plugins ignore `raw` (no removal/rename).
juce::ValueTree AnamorphAudioProcessor::copyStateWithRawValues()
{
    // A DURABLE READER TAKES THE REPLACEMENT LOCK (D-2 round 18, ADR-0036 §25). This is the
    // capture behind every session save (`writeState`, both threads) and every A/B slot,
    // undo step and committed baseline (`currentStateSet`). A preset-shaped replacement --
    // `PresetManager::applySoundTree`, `applyDefaults` + the factory overrides -- has no
    // `replaceState`: its per-parameter loop is the only write, so a host thread's save
    // landing mid-loop used to record k parameters of the preset and n-k of the outgoing
    // session, a sound that was never any session, into the project file (measured: 3 and
    // 30, State test 64). The session-shaped replacements were already reader-atomic up to
    // round-trip noise, because `replaceState` moves every parameter under the APVTS lock
    // that `copyState` shares; this makes the two shapes alike, and puts the `raw` stamping
    // sweep below inside the same scope as the copy it stamps. Lock order is unchanged --
    // this lock, then the APVTS lock inside copyState -- and the AUDIO THREAD NEVER TAKES
    // IT. A host save now waits for a message-thread replacement to finish, which is the
    // relationship JUCE's own `replaceState` (APVTS lock held while notifying the host) and
    // `copyState` already have. ONE OBLIGATION WIDENS WITH IT: nothing that takes this lock may
    // run from a parameter listener callback (THREADING_POLICY), and every caller of
    // `currentStateSet` -- the A/B paths, undo/redo, the undo poll, `syncCommitted` -- now takes
    // it; none is reached from a listener today, and none may be in future.
    const juce::ScopedLock oneAtATime (soundReplacement);
    if (seams.insideDurableCapture) seams.insideDurableCapture();   // a NON-ANNOUNCING holder, §27
    auto tree = apvts.copyState();
    for (auto param : tree)
        if (param.hasType ("PARAM"))
            if (auto* p = apvts.getParameter (param.getProperty ("id").toString()))
                param.setProperty ("raw", p->getValue(), nullptr);
    return tree;
}

// The SERIALIZED-TEXT half of a restore's repair, on a tree WE own (D-2, ADR-0036).
//
// A serialized value is text, and text can be anything: `nan` and `inf` (which
// JUCE's number parser accepts), `abc`, `""`, `0x10`, `1e39`, a usable number
// outside the parameter's range (`raw="-7"`). Every one of those must resolve to
// something the parameter can hold -- the default for unusable text or a
// non-finite value, the nearest range endpoint for a finite out-of-range one --
// and the REPAIRED value is what has to reach the file, or the damage survives
// every later save (ER-STATE-25, State test 36). Until D-2 that write went into
// the LIVE `apvts.state` after replaceState, directly and outside JUCE's own
// lock. That is a data race against any other thread's locked `copyState()` --
// an off-message-thread save, precisely the caller RISK-007 is about -- and
// JUCE exposes no way to take its lock. So the repair now happens BEFORE the
// tree is handed to JUCE, on the private copy the caller is about to hand over:
// the live tree is then only ever written by `replaceState`, under JUCE's lock,
// and the repaired text is in it from the first instant rather than patched in
// afterwards. One consequence is deliberate and better: JUCE pushes @value
// through setValueNotifyingHost during replaceState, so the host is now told the
// REPAIRED value, where it used to be told the clamped garbage first (a poisoned
// width read as 1.000000, the maximum; `abc` as 0.000000, the minimum -- measured
// on the pre-D-2 build) and then silently corrected.
//
// The classification is decided on the INPUT, before any clamp hides the
// evidence: text that is not a usable number at all, or a usable one outside the
// field's range. Snapping is NOT repair -- a stepped parameter moving "0.4" to its
// nearest step is the parameter doing its job on a legitimate value, and
// rewriting for that would be the "always rewrite" behaviour this deliberately
// avoids. BOTH attributes are rewritten when the node carries them: `value` is
// what an older build (which has no `raw` path) reads, and `raw` is what this
// build prefers and what A/B slots and undo snapshots copy. The rule is the same
// one reassertParameters applies to the VALUE below, so the two cannot disagree
// about what a malformed value means; it is deliberately separate from "the live
// value moved", because a file can be corrupt AND resolve to the value already
// loaded (ER-STATE-25), and the text is repaired either way.
//
// Both branches validate the INPUT before any clamp or conversion, for the
// reason anamorph::SerializedNumber.h records with the measured table: jlimit and
// convertTo0to1 both CLAMP, so an infinity reaching either one comes out as a
// finite range ENDPOINT and every later finiteness test passes.
void AnamorphAudioProcessor::repairSerializedValues (juce::ValueTree& tree) const
{
    if (! tree.isValid()) return;

    for (auto* p : getParameters())
        if (auto* rp = dynamic_cast<juce::RangedAudioParameter*> (p))
            if (auto node = tree.getChildWithProperty ("id", rp->paramID); node.isValid())
            {
                // `raw` if usable (0..1), else `value` if usable, else the default -- the ONE
                // resolver (ADR-0037, PluginParameters.h) that reassertParameters asserts from
                // and the restore's baseline predictor models, so the three cannot disagree.
                const auto resolved = anamorph::sessionNormalisedValue (*rp, node);
                // ADR-0067: a valid raw value can mask an unusable value from
                // the resolver's repair flag. JUCE reads value FIRST, before our
                // exact-raw reassertion, so resolve that private-copy window too.
                float serializedValue = 0.0f;
                if (resolved.repaired
                    || ! anamorph::usableSerializedNumber (node.getProperty ("value"), serializedValue))
                {
                    node.setProperty ("value", rp->convertFrom0to1 (resolved.normalised), nullptr);
                    if (node.hasProperty ("raw"))
                        node.setProperty ("raw", resolved.normalised, nullptr);
                }
            }
}

// Synchronously force every parameter to its restored value, from the just-restored tree.
//
// CORRECTED 2026-08-31 (ER-STATE-04) after checking the pinned JUCE 9.0.1 rather than
// re-asserting the original reasoning. What replaceState actually does, and what it leaves:
//  1. `apvts.replaceState()` DOES propagate: assigning `state` fires valueTreeRedirected ->
//     updateParameterConnectionsToChildTrees -> setDenormalisedValue -> setValueNotifyingHost,
//     so for every PARAM node PRESENT in the new tree the parameter, the DSP atomic, the
//     editor's attachments and the host all move. The older claim here -- that it "swaps only
//     the tree" -- was wrong. What it does NOT cover is the residual this function exists for:
//     it reads only @value.
//  1b. CORRECTED AGAIN 2026-08-31 (ER-STATE-07), by running it rather than reasoning about it:
//     ABSENT nodes are covered by replaceState too, which round 1 (ER-STATE-01) got wrong in the
//     opposite direction. updateParameterConnectionsToChildTrees clears every adapter's tree,
//     re-points the ones the new state carries, then APPENDS a fresh empty PARAM node for each
//     adapter left over -- and that appendChild fires the APVTS's own valueTreeChildAdded ->
//     setNewState -> setDenormalisedValue(getProperty("value", denormalisedDefault)). The node
//     has no @value, so the parameter is set to its DEFAULT, through setValueNotifyingHost:
//     host, editor and the drive/algorithm latency listeners all included. So the default branch
//     below is a redundant, idempotent backstop, not the thing that makes rule 2 hold; it is
//     kept because it costs one comparison per absent parameter and does not depend on that
//     JUCE internal staying as it is. Measured with --latency-restore-probe step 0b.
//  2. @value is the DENORMALISED (snapped) value; for discrete params the saved "raw" attribute
//     (see getStateInformation) carries the EXACT normalised getValue() pluginval set, so the
//     round-trip is bit-faithful and passes its 0.1 raw-value tolerance. replaceState cannot
//     use it, so restoring exactly is this function's job.
// Prefer "raw" (exact); fall back to the denormalised "value" for legacy sessions that lack it.
// Idempotent: parameters already at the target value are left untouched.
//
// THE TREE THIS READS IS THE ORIGINAL THE CALLER HOLDS, NOT THE COPY JUCE WAS HANDED (ADR-0037).
// Until this round every caller passed the repaired copy it had just given to replaceState --
// and replaceState makes that copy the LIVE tree, then flushes each parameter's RENDERED value
// back into it (flushParameterValuesToValueTree), so this function re-derived its target from
// a denormalised text one store/report pass away from the bytes; the repair's own write-back
// had the same shape one step earlier. For the four log-mapped frequency ranges that pass is
// not the identity in float, and the restored value ended one to three passes from what the
// session says in about 1.3 % of values -- inaudible, but enough to put a bytes-derived clean
// baseline on the wrong side of a five-decimal boundary. Reading the caller's original through
// `anamorph::sessionNormalisedValue` -- the one resolver the repair also writes from -- makes
// the value asserted exactly the resolved one, and this function still writes NO tree property.
//
// notifyHost: TRUE for editor-initiated restores (undo / redo / A-B via applyStatePreservingView) --
// setValueNotifyingHost updates value + DSP atomic + editor + host. FALSE for host state restore
// (setStateInformation): a parameter-change callback during the HOST's own state load can be treated
// by some DAWs as an automation write, so we must NOT notify the host. setValueNotifyingHost is
// setValue + sendValueChangedMessageToListeners, and the latter reaches the host via the parameter's
// owner-listener, so it can't be used. Instead update getValue() with setValue() and write the raw
// atomic the audio thread reads (getRawParameterValue) DIRECTLY.
// NOTE what that does and does not buy (also corrected 2026-08-31): replaceState has ALREADY
// notified the host for every PARAM node whose denormalised value moved, so this flag suppresses
// notification only for THIS pass's residual corrections -- it cannot make the whole restore
// silent, and it never could. By the same token the earlier "trade-off" recorded here was wrong:
// an open editor DOES track the restore, through the same attachments replaceState drives; only
// these residual corrections are invisible to it, and they resolve on the next editor sync.
// undo/redo/A-B keep the full notifyHost=true path.
void AnamorphAudioProcessor::reassertParameters (const juce::ValueTree& restoredApvtsTree, bool notifyHost)
{
    if (! restoredApvtsTree.isValid()) return;

    bool silentSoundChange = false;

    // Idempotent single-parameter apply, shared by both branches below.
    auto applyNorm = [&] (juce::RangedAudioParameter* rp, float norm)
    {
        // A serialized value is text, and `nan` is text JUCE's number parser
        // accepts, so a hand-edited or corrupted session can carry
        // <PARAM value="nan"/>. It must never become parameter state: a
        // non-finite continuous parameter latches its smoother target, every
        // output sample goes non-finite, and ADR-0009's sample-level self-heal
        // then zeroes the block and resets the engine on EVERY block --
        // permanent silence, which `getStateInformation` writes straight back
        // out so the next project load reproduces it. The parameter default is
        // the same answer an ABSENT node already gets just below. Since D-2 the
        // text repair upstream already resolved it; this is the value-side
        // backstop, and it is the one place that sees every parameter on every
        // restore path.
        if (! std::isfinite (norm))
            norm = rp->getDefaultValue();

        // EXACTLY EQUAL, OR IT IS WRITTEN (D-2 round 11, ADR-0036 section 19). Written as
        // a negated == so that a NaN on EITHER side still counts as "differs" and gets
        // repaired -- the plain `!=` reads the same but a plain `>` comparison does not:
        // it is false when either operand is NaN, which is exactly how a poisoned
        // parameter used to survive the pass meant to fix it.
        //
        // This gate carried a 1e-6 tolerance until round 11. It is the same shape as the
        // one deleted from the preset baseline in the same round and it sat on the same
        // coherence path: the value it declined to write is the value the SESSION stored,
        // while the baseline travelling with that session is adopted verbatim
        // (baselineOfRestore). Keeping the live value and the restored baseline is the
        // combination that makes an untouched preset show the modified star -- and, as
        // there, a tolerance cannot tell a float tail from a real difference of the same
        // size, so the only defensible answer is "restore what was stored".
        //
        // The tolerance was NOT load-bearing, which is the part that had to be measured
        // rather than assumed, because a restore must be a FIXED POINT: a host may apply
        // one chunk any number of times, and if each application nudged a value by a float
        // tail the sound would walk. Measured on the round-11 tree with this comparison
        // exact: 2000 random sounds x 20 re-applications of their own chunk move no
        // parameter at all (worst delta 0.0) and move no signature; 3000 project
        // save/reopen round trips leave the preset marker clean on both a fresh instance
        // and the same one. The tolerance had been declining 23 writes per 198000 -- all
        // of them float tails on the four gridless log-mapped frequency ranges, none of
        // them needed to reach the fixed point.
        const bool valueMoves = ! juce::exactlyEqual (norm, rp->getValue());

        if (valueMoves)
        {
            if (notifyHost)
                anamorph::param::setValueNotifyingHost (rp, norm);
            else
            {
                rp->setValue (norm); // getValue() only -- no host / listener notification
                if (auto* atom = apvts.getRawParameterValue (rp->paramID))
                    atom->store (rp->convertFrom0to1 (norm)); // DSP value (snapped denormalised)
            }
            if (! notifyHost && ! pid::isViewParam (rp->paramID))
                silentSoundChange = true;
        }
    };

    // Test seam: fires ONCE, part-way through the write loop -- the only place from which the
    // interleave §24 forbids can be constructed deterministically. A harness lands a competing
    // whole-sound replacement here and then requires the settled live sound to be one session's,
    // not a mixture. Empty in every shipping path.
    int written = 0;
    for (auto* p : getParameters())
        if (auto* rp = dynamic_cast<juce::RangedAudioParameter*> (p))
        {
            if (++written == 4 && seams.insideSoundReplacement) seams.insideSoundReplacement();
            // ONE RESOLVER (ADR-0037): `raw` if usable, else `value`, else the default -- the
            // same function repairSerializedValues wrote the repaired text from, so a value that
            // classified as usable there is asserted here exactly. An ABSENT node resolves to the
            // default, exactly as the preset path answers a missing child and as
            // SESSION_COMPATIBILITY_POLICY rule 2 / SERIALIZATION_REGISTRY record; replaceState
            // has already applied that default through its appended-node path (1b above), so for
            // an absent node this is the idempotent backstop it always was, measured as such
            // (--latency-restore-probe step 0b). View params are unaffected where rule 5 applies:
            // applyStatePreservingView re-overrides them after this call.
            applyNorm (rp, anamorph::sessionNormalisedValue (*rp, restoredApvtsTree.getChildWithProperty ("id", rp->paramID)).normalised);
        }

    // The notifyHost=false path (host session restore) applies values via
    // setValue(), which does NOT fire parameterValueChanged -- so the listener
    // never bumps soundParamGen. The notify path bumps it per changed sound
    // param via the listener; mirror that here with a single bump when a
    // listener-tracked (non-view) sound param actually changed silently, so the
    // S10 signature caches (pollUndoCoalesce and PresetManager::isDirty) rebuild
    // against the restored values instead of reusing a signature cached from the
    // pre-restore state (which left a false dirty-star until the next real edit).
    // Bumped only on an actual sound change, so no needless cache invalidation.
    if (silentSoundChange)
        soundParamGen.fetch_add (1, std::memory_order_relaxed);
}

// The sound half of a host restore, on the CALLER's thread (D-2, ADR-0036): this is
// the part that must be synchronous whoever calls -- the ordinary VST3/AU order is
// setState, then setActive/prepareToPlay, and prepareToPlay primes the engine from
// the parameters -- and it is the part JUCE owns and makes thread-aware (the APVTS
// locks its tree; ParameterAttachment hops to the message thread on its own).
// Repair on our copy, one locked replaceState, then the exact raw values.
juce::uint32 AnamorphAudioProcessor::applySoundTree (const juce::ValueTree& soundTree)
{
    // A state set replaces the live sound (D-2 §12). `begin` before the first write and
    // the token after the last bracket this replacement, so the value returned is a
    // token only when no other replacement ran inside ours -- see soundReplacementToken.
    // ONE AT A TIME (§24). Held across the WHOLE replacement -- the locked replaceState and the
    // unlocked per-parameter loop after it -- because it is the loop that made two replacements
    // able to interleave into a live sound holding values from both. This is the sound half of a
    // host thread's decode when it runs there, so this is the one site where the lock is ever
    // actually contended; every other replacement is message-thread work.
    const juce::ScopedLock oneAtATime (soundReplacement);
    const auto begin = soundSetGen.load (std::memory_order_relaxed);
    auto copy = soundTree.createCopy();
    repairSerializedValues (copy);
    anamorph::param::replaceState (apvts, copy);
    // From the ORIGINAL (ADR-0037): `copy` is the live tree now and carries what replaceState
    // flushed back, one rendering pass away from the bytes the baseline was predicted from.
    reassertParameters (soundTree, /*notifyHost*/ false); // host restore: no host-notify (see above)
    return soundReplacementToken (begin);
}

// Message thread. Count nested / overlapping gestures (e.g. the two-parameter Multiband band move
// opens gestures on both split params); request a single undo commit only after the LAST closes.
void AnamorphAudioProcessor::parameterGestureChanged (int parameterIndex, bool gestureIsStarting)
{
    // The wrapper may call the host synchronously. A stale original Apply end cannot
    // close a live nested edit after a restore. Deeper wrappers and attachment straddles
    // stay ordinary, and a callback on another thread has no matching origin.
    if (const auto* origin = activeApplyGesture;
        origin != nullptr && &origin->processor == this && origin->begin == gestureIsStarting
        && anamorph::param::dispatchDepth == origin->expectedDepth)
    {
        const auto& registered = getParameters();
        if (parameterIndex >= 0 && parameterIndex < registered.size()
            && registered[parameterIndex] == &origin->parameter && desiredApplyVisit != origin->visit)
            return;
    }
    // D-2: deliberately NO adoptPendingHostState() here. This is an
    // AudioProcessorParameter::Listener callback and JUCE delivers it holding the
    // parameter's listenerLock; adopting a restore inside it would take the APVTS
    // lock (syncCommitted() -> copyState()), the reverse of the order a host-thread
    // replaceState() takes the two (APVTS lock first, then listenerLock through
    // setValueNotifyingHost). `--d2-stress-probe` reported exactly that cycle as a
    // lock-order inversion when a drain sat here. A restore that lands mid-gesture
    // is adopted by the next poll instead, where its syncCommitted() zeroes the
    // gesture count exactly as an inline restore mid-gesture always has.
    if (gestureIsStarting)
    {
        // The batch's starting point for "did anything actually change in here" below.
        if (openGestures++ == 0)
        {
            gestureOpenGen = soundParamGen.load (std::memory_order_relaxed);
            // ADR-0053, round 11. AND WHETHER ANYTHING MOVED WHILE NOTHING WAS OPEN. A sound write
            // between the last gesture edge and this one opened no gesture of its own, so it is
            // host automation -- and it is about to be folded into the step THIS batch will ask
            // for, because the poll commits everything since its last run as one step. The window
            // is real in both directions: the poll can run up to a timer period after a close, and
            // a whole new batch can open before it ever runs. Only the batch-OPENING gesture tests
            // it; writes between two gestures of one batch are inside the first one and owned.
            //
            // ONE GAP, ACKNOWLEDGED RATHER THAN IMPLIED: a write landing between a gesture's own
            // open and its own close is inside it by this test and by the close's alike, so host
            // automation arriving there is attributed to that batch. Closing it needs a generation
            // latched at the INNERMOST open as well -- a per-gesture field for a window one gesture
            // wide -- and ADR-0053's store-result rule already declines to NAME a burst whose own
            // store was refused, which is the reachable half of it.
            if (gestureOpenGen != gestureEdgeGen) foreignSinceEdge = true;
            gestureEdgeGen = gestureOpenGen;

            // ADR-0008 as amended (round 14). A FRESH PENDING BATCH RE-BASES THE OWNERSHIP RECORD,
            // and a batch the poll has not consumed yet does NOT. Two presses can finish inside one
            // 24 Hz period and collapse into a single step -- they always have -- so re-basing at
            // the second one's open would drop the first one's edits from the step they share and
            // move the surviving ends onto values the first press produced. `pendingGestureCommit`
            // is exactly "a batch is already waiting for the poll".
            if (! pendingGestureCommit) resetBatchOwnership();
        }
        // ...AND A GESTURE IS THE DECLARATION. A parameter with a change gesture open on it is one
        // the USER is editing -- no host calls begin/endChangeGesture on a plug-in's parameters,
        // and every call site that reaches here is message-thread GUI code (JUCE's own parameter
        // attachments included, which is how every ordinary knob, slider, value box, button and
        // combo declares itself) -- so this is where an undo step learns what it owns, at no cost
        // and with no new cross-thread path.
        //
        // ROUND 17: ...AND WHERE ITS `before` COMES FROM. The live value HERE is the value the
        // parameter held when the user first took it: the open dispatches before the control has
        // written anything, so nothing of this gesture's own is in it yet. Taking it here rather
        // than from a snapshot at the batch's open is what stops automation that moved the
        // parameter earlier in the same batch from becoming the value Undo restores.
        if (parameterIndex >= 0 && parameterIndex < (int) batchOwnedParam.size())
        {
            const auto& ps = getParameters();
            const float live = (parameterIndex < ps.size() && ps[parameterIndex] != nullptr)
                             ? ps[parameterIndex]->getValue() : 0.0f;
            noteFirstOwnership (parameterIndex, live);
            if (parameterIndex < (int) batchEpisodeParam.size())
                batchEpisodeParam[(size_t) parameterIndex] |= (char) 1;
        }
    }
    else if (openGestures > 0 && --openGestures == 0)
    {
        // ADR-0053: the NAME travels with the commit request, not with the poll. The poll runs up to
        // a timer period later, and by then the wheel edit that asked for this commit has un-named
        // itself -- a later edit of some other kind may even be in flight. Latched here, the commit
        // is attributed to the gesture that actually asked for it.
        //
        // AND A BATCH IS ONLY A SCROLL'S IF EVERY GESTURE IN IT NAMED THE SAME CONTROL. The poll
        // runs on the editor's 24 Hz tick, so two gestures can finish inside ONE of its periods and
        // collapse into a single step -- which they always have. What is new is the NAME: with a
        // bare assignment the collapsed step would carry the LAST gesture's, so a knob drag released
        // and a notch taken within the same 42 ms would extend the scroll that notch belongs to and
        // fold the drag into it, leaving the drag with no undo point of its own. An already-pending
        // commit means this batch holds more than one gesture; a disagreeing name makes it nobody's
        // scroll. Found by this round's own adversarial pass.
        //
        // AND AN EMPTY GESTURE NAMES NOTHING. A press that opens and closes without moving a value
        // -- a click that starts no drag, the first half of a double-click -- is not one of the
        // "other editing methods" that must break a scroll's chain, because it edits nothing; the
        // poll already says so where it records the name ("a gesture that changed nothing has not
        // interrupted the scroll"). Batched with a real notch in one 24 Hz period, though, its
        // nameless close used to be a DISAGREEMENT, and the notch after it started a second undo
        // step. A gesture that changed no sound parameter now contributes no name and does not
        // count as one of the batch's -- `pendingStepNamed`, not `pendingGestureCommit`, is what
        // says the batch already holds one. State test 86 leg L measures it.
        if (soundParamGen.load (std::memory_order_relaxed) != gestureOpenGen)
        {
            pendingStepWheelKey = (pendingStepNamed && pendingStepWheelKey != wheelStepKey)
                                ? 0 : wheelStepKey;
            pendingStepNamed = true;
        }
        pendingGestureCommit = true;
        // ...AND WHERE THIS BATCH'S OWN WRITES END. Everything it was going to write has been
        // written by now -- JUCE's attachments write the value and close the gesture after it, and
        // every path in this plug-in that closes one by hand stores first -- so the generation
        // taken HERE is the line between the batch's edits and whatever lands before the poll.
        // A relaxed load of a counter this thread has just been bumping, not a second measurement.
        gestureEdgeGen = soundParamGen.load (std::memory_order_relaxed);
        // ADR-0008 as amended (round 14), CORRECTED IN ROUND 17: ...AND WHERE THIS EPISODE'S OWN
        // "AFTER" VALUES ARE READ -- this episode's, not the whole parameter list's. The sentence
        // above is still why this is the right instant for the parameters whose gestures are
        // closing here: everything they were going to write has been written. It was NEVER a
        // reason to re-read a parameter this episode never touched, and doing so is what let a
        // host write that landed between two gestures of one batch replace the first gesture's
        // endpoint -- Redo then restored the automation value as though the user had produced it
        // (State test 90 leg A), and an empty press turned a pure host move into an undoable user
        // edit (leg D).
        //
        // Bit 1 is the other half: a store that declared its own endpoint in this episode said what
        // it installed, and a live read here could only disagree with it by picking up somebody
        // else's write. The declaration wins.
        //
        // WHY THIS READ IS STILL HERE -- ROUND 22'S ANSWER WAS FALSE AND ROUND 23 REPLACES IT.
        //
        // `ep == 1` exactly -- a gesture opened, no store declared an endpoint, none was refused --
        // is the state RISK-012 names, and the obvious repair is to delete the read:
        // `noteFirstOwnership` already seeds `after` to `before`, so an episode that produced
        // nothing would read as `before == after` and record no step. Deleting it fails 42
        // assertions, which is true and was measured. What round 22 wrote NEXT is the false part:
        // that those 42 are "a gesture THE EDITOR DID NOT OPEN ... a host's own generic editor
        // brackets `setValueNotifyingHost` in a begin/end pair through the wrapper". No host can do
        // that. MEASURED across the pinned JUCE tree:
        //     grep -rnE '(\.|->)(begin|end)ChangeGesture' build/_deps/juce-src/modules/juce_audio_plugin_client/
        // returns ZERO. All 14 "ChangeGesture" hits in that directory are the OUTBOUND
        // `audioProcessorParameterChangeGestureBegin/End` overrides -- the plug-in telling the HOST.
        // VST3, AU, AUv3, AAX, LV2, VST2, Standalone and Unity all agree, and LV2 says so out loud:
        // `void gesture (LV2_URID, bool) const noexcept {}`, "The host probably shouldn't send us
        // 'touched' messages." The sentence also contradicted this file's own correct statement 79
        // lines above, which has said since round 17 that no host calls begin/endChangeGesture on a
        // plug-in's parameters.
        //
        // WHAT ACTUALLY REACHED THIS LINE, found by enumerating every gesture opener in the tree
        // rather than by reasoning about hosts: Anamorph's OWN bare brackets. `applyAutoGain` (the
        // editor's Apply Gain button) opened gestures on Output Gain and Level Match and declared
        // nothing; `Knob`'s Alt-click and double-click resets could open one whose write JUCE then
        // dropped, because their ADR-0052 guard asks the SLIDER and the slider can lag the
        // parameter. Both are fixed at the site in round 23 -- they declare (bit 2) or refuse
        // (bit 4), which is what every other store in this tree has done since round 19 -- and
        // State test 96 measured the defect before the fix: "Undo -> 6.0000, Redo -> -11.5000",
        // the host's re-entrant answer standing as the user's Redo destination.
        //
        // SO WHAT IS LEFT HERE. Every gesture Anamorph's UI opens now declares or refuses, and no
        // host can open one. The `ep == 1` arm below is therefore unreachable in any shipped
        // format, and its only remaining consumers are the harness legs that bracket a bare
        // `setValueNotifyingHost` to stand in for a user edit. It is kept rather than deleted
        // because removing it is a decision about what the HARNESS should encode, not a defect fix,
        // and doing it in the same round as the attribution fixes would confound the evidence for
        // both. `FUTURE_RISKS.md` RISK-012 carries the disposition and the measurement.
        {
            const auto& ps = getParameters();
            for (int i = 0; i < ps.size() && i < (int) batchEpisodeParam.size(); ++i)
            {
                const char ep = batchEpisodeParam[(size_t) i];
                // Bit 2 (round 19) is the third answer this test needs: a store on this parameter
                // was REFUSED in this episode, so the live value below is known NOT to be the
                // user's and the endpoint must stay where the last thing that stood left it.
                if ((ep & 1) == 0 || (ep & 2) != 0 || (ep & 4) != 0) continue;
                // ROUND 20: the one endpoint this close must still state for the user. A ComboBox or
                // Button attachment closes its gesture inside the control's own callback, so this
                // close runs BEFORE the editor's witness can state the endpoint -- and from here
                // the batch is pollable, so a host that pumps gets a nested poll that commits
                // whatever this line wrote. The control armed its request before handing over to
                // the attachment, so what it asked for is available now; a live read here could
                // only differ from it by having picked up a re-entrant host write.
                if (i < (int) batchCloseValue.size() && ps[i] != nullptr)
                    batchCloseValue[(size_t) i] = (i == attachRequest.index)
                                                ? attachRequest.norm
                                                : ps[i]->getValue();
            }
            for (auto& c : batchEpisodeParam) c = (char) 0;   // the episode is over
        }
    }
}

// ADR-0036 round 21: the non-blocking door the timers come through. See the header for the cycle
// this breaks and for why the drain and the poll body are gated separately. A try-lock rather than
// a re-entrancy flag, deliberately: the dangerous re-entry is the HOST's pump from inside
// `endChangeGesture`, which JUCE dispatches to `finalListener` AFTER this plug-in's own listener
// has returned -- so a depth counter kept around our callback body reads zero at exactly the moment
// it would need to read one. Not blocking at all needs to detect nothing.
//
// ROUND 27 (RISK-009, and MEASURED rather than argued), WITH ROUND 35'S CORRECTION AFTER IT. The
// try answers for `soundReplacement` directly; the APVTS lock `copyStateWithRawValues` takes INSIDE
// it via `apvts.copyState()` it answers for TRANSITIVELY, through the ordering rule ADR-0036 section
// 31 states -- see below. ThreadSanitizer reported the lock-order pair on the round-27 tree with the
// flush already guarded, and named this function on BOTH sides of it:
//
//   M0 => M1   `endChangeGesture` holds a parameter's `listenerLock`, the host pumps, this tick
//              runs -> `pollUndoCoalesceAdopted` -> `currentStateSet` -> `copyStateWithRawValues`
//              -> `copyState` takes the APVTS lock          (this function, the poll body below)
//   M1 => M0   a whole-sound replacement holds the APVTS lock in `replaceState` ->
//              `valueTreeRedirected` -> `setValueNotifyingHost` -> takes the `listenerLock`
//              (a deferred command here; a HOST THREAD's `applySoundTree` in production)
//
// The second order is what a host thread does during `setStateInformation`, so the pair is a real
// two-thread cycle, not a harness artefact -- it is RISK-009's round-20 escalation, reached through
// the door round 21 built. The predicate `flushDeferredCommands` now has answers it: this whole
// function is a TIMER-DRIVEN RETRY, called only from the processor's 20 Hz tick and the editor's
// 24 Hz tick, and the owner's round-27 ruling is that such a path stays non-blocking. Inside a
// dispatch it therefore does NOTHING AT ALL -- not the drain, not the poll, not the flush -- and
// the next tick, 50 ms later and outside the extent, does all three. (ROUND 28 CORRECTION: this
// function is called from the EDITOR's 24 Hz tick and from nowhere else. The processor's own 20 Hz
// tick reaches the flush directly -- see `timerCallback` -- which is what makes the queue's retry
// door unconditional with no editor open.) Nothing is consumed and
// nothing is decided, exactly as a failed try already behaved.
//
// ROUND 35 (Devin `src/PluginProcessor.cpp:R1601-1602`, "host callback deadlocks timer polling").
// THE GUARD BELOW IS NOT WHAT KEEPS THIS DOOR OUT OF THE CYCLE, and the report is right that it
// could not be: `insideDispatch()` answers for a dispatch THIS plug-in started, so a host-started
// parameter callback reaches this line with the depth at zero and the tick runs. What keeps it out
// is the try that follows, plus ADR-0036 section 31's ordering rule -- every thread that can hold
// the APVTS `valueTreeChanging` lock while waiting for a parameter's `listenerLock` must take
// `soundReplacement` FIRST -- so a successful try means no such thread exists and `copyState` below
// cannot be half of any cycle. State test 113 measures each step: the tick really is entered with
// the depth at zero (leg B), really does reach `pollUndoCoalesceAdopted` (leg B) and
// `apvts.copyState()` (leg B), does so with `soundReplacement` held every time (leg C), refuses in
// microseconds when the lock is already taken (leg D), and leaves a concurrent production restore
// PARKED at `soundReplacement` with the parameters untouched -- holding no APVTS lock (leg E).
void AnamorphAudioProcessor::pollUndoCoalesceFromTimer()
{
    if (anamorph::param::insideDispatch())
        return;

    // The drain first, exactly as `pollUndoCoalesce` does it -- but with its one acquisition made a
    // try. NOT under a lock of ours: the adoption calls out to the host from inside itself.
    adoptPendingHostState (/*mayBlock*/ false);

    // ...then the poll body, which reaches `currentStateSet`'s acquisition. Held across the whole
    // body on purpose: the body calls out to nothing, so every acquisition inside it becomes a free
    // recursive re-entry, and one try answers for all of them.
    {
        const juce::ScopedTryLock notWhileReplacing (soundReplacement);
        if (! notWhileReplacing.isLocked()) return;   // a replacement is in flight: the next tick does it
        pollUndoCoalesceAdopted();
    }

    // ROUND 26 (Devin R651): ...and this is one of the two doors a refused flush comes back
    // through, so a command the transaction boundary could not run is never stranded. It is a
    // no-op with an empty queue, which is every tick but the ones that follow a refusal.
    flushDeferredCommands();
}

void AnamorphAudioProcessor::pollUndoCoalesce()
{
    // THE DRAIN IS THE ADMISSION'S SINCE ROUND 28, and that is the R802 fix rather than a tidy-up.
    // This function used to open with a BLOCKING `adoptPendingHostState()` -- one of the two
    // acquisitions Devin cites -- and it is the user-action door, so a host's pumped click reaches
    // it with a parameter's `listenerLock` held. The gate drains with the NON-BLOCKING arm, outside
    // any lock of ours, refuses the whole poll if the cell is not empty afterwards, and then holds
    // the replacement lock across the body so `currentStateSet`'s own acquisition is a free
    // recursive re-entry. The D-2 rule this line has enforced since round 16 is unchanged: nothing
    // below reads program state a pending restore would replace.
    //
    // Reached from `undo()` / `redo()` / the save's re-baseline it is a NESTED admission -- their
    // gate has already drained and is already holding -- so it costs one integer test and, in
    // particular, does not drain a second time underneath that lock.
    const auto admit = admitStateCommand ([this] { pollUndoCoalesce(); });
    if (! admit.admitted()) return;

    pollUndoCoalesceAdopted();

    // ROUND 26 (Devin R651): the OTHER retry door -- the user's next action. Same guard, same
    // no-op with an empty queue. `flushDeferredCommands` re-polls for itself, which is how the
    // transaction's own step stays ordered before the commands even on this path.
    flushDeferredCommands();
}

// ADR-0036 round 28 (R802-807): Save can run inside parameter dispatch.
// Its command gate already tried the host-state drain BEFORE acquiring
// soundReplacement. Never use the blocking poll here. A second drain
// would invoke the host under that lock (State test 27).
//
// The try re-enters the gate's lock on this thread. Keep this operation
// non-blocking even if called without admission. Failure consumes nothing:
// the next poll retakes the snapshot via committedNeedsResync, as with
// syncCommitted (false). The file was already written.
void AnamorphAudioProcessor::rebaselineAfterSave()
{
    {
        const juce::ScopedTryLock notWhileReplacing (soundReplacement);
        if (! notWhileReplacing.isLocked())
        {
            committedNeedsResync = true;
            return;
        }

        // Collect any completed edit before syncCommitted clears the batch.
        pollUndoCoalesceAdopted();
        syncCommitted();

        // ADR-0008: label both returns to this saved position, even if
        // the timer already committed the edit. Never overwrite captured
        // values with live parameters that automation may have moved.
        // The other slot and the far ends of these steps keep their
        // identities. Same-file references were refreshed before publication.
        const auto label = [this] (StateSet& point)
        {
            point.name = committed.name;
            point.baseline = committed.baseline;
            point.selection = committed.selection;
        };
        auto& steps = abUndo[abActive];
        if (! steps.undo.empty()) label (steps.undo.back().after);
        if (! steps.redo.empty()) label (steps.redo.back().before);
    }

    flushDeferredCommands();
}

// The poll itself, with the drain already done. A preset load reaches this through
// `onAboutToLoad` AFTER the load path has drained and (for `step`) after the target row has
// been derived, so draining again here would move the selection under a chosen row (§23).
void AnamorphAudioProcessor::pollUndoCoalesceAdopted()
{
    // ROUND 21, AND IT IS THE FIRST LINE ON PURPOSE. A timer's adoption may have had to leave the
    // baseline snapshot untaken (see `syncCommitted`), and every push below builds its entry's
    // `before` from `committed`. Repairing it here, ahead of the early return and ahead of every
    // branch that pushes, is what bounds that deferral to "no entry ever sees it": the timer door
    // already holds the replacement lock across this body, so this is a free recursive re-entry.
    // ROUND 28 CORRECTION -- this sentence used to end "and a user-action door blocks on it exactly
    // as it always has", and that is no longer true of any door. Since the admission, `undo`,
    // `redo`, `pollUndoCoalesce` and the save's re-baseline all arrive here HOLDING the replacement
    // lock their gate tried for, so this acquisition is a free recursive re-entry on every path and
    // nothing waits. Replacing that wait with a refusal is the whole of Devin R802-807.
    if (committedNeedsResync)
    {
        committed = currentStateSet();
        committedNeedsResync = false;
    }


    // S10: the signature is a pure function of the listened sound parameters,
    // so an unchanged generation means it is character-identical to the one
    // built on the previous poll -- and with no gesture commit pending, every
    // branch below is then provably a no-op (sig == committedSig holds as an
    // invariant after each full run). Skip the ~36 String formats. Polling
    // cadence and all coalescing semantics are untouched; the generation is
    // sampled BEFORE building, so a concurrent change simply rebuilds next tick.
    //
    // Why skipping is behavior-preserving -- the post-run invariant
    // sig == committedSig:
    //  * The non-gesture branch sets committed = current, committedSig = sig.
    //  * The gesture-commit branch, when it changes anything, also sets
    //    committedSig = sig; when sig == committedSig it is already a no-op.
    //  * syncCommitted() (ctor / A-B / preset / session load) rebuilds
    //    committedSig from the live params, re-establishing it there too.
    // So whenever this early-return fires, gen is unchanged since the last full
    // run => sig is byte-identical to that run's sig => sig == committedSig, and
    // with pendingGestureCommit false the skipped body would do nothing. A
    // parameter change bumps gen before the next tick, so an edit is still
    // reflected on the very next poll -- the cadence and outcome are identical.
    const auto gen = soundParamGen.load (std::memory_order_relaxed);
    if (gen == polledGen && ! pendingGestureCommit)
        return;
    polledGen = gen;

    const auto sig = soundSignature();
    if (seams.insidePollBody) seams.insidePollBody();   // test seam: land a host write HERE

    // ...and the SECOND half of the same question, added in round 24 (Devin R1092). `openGestures`
    // asks "is a gesture open"; `userTransactionDepth` asks "is a multi-store user action still
    // running", and a topology change spends most of its life answering yes to the second and no to
    // the first -- `setSoloMask` closes at the front and `setBands` opens at the back, and in
    // between there is no gesture and up to seven more stores to come. Skipping is the same
    // skipping: `pendingGestureCommit` is left standing, so the action is committed WHOLE by the
    // first poll after the transaction ends rather than discarded or delayed.
    if (openGestures > 0 || userTransactionDepth > 0)
    {
        lastPolledSig = sig;
        return;
    }

    // ADR-0053, round 12. THE EDGE IS THE GENERATION OF THE SNAPSHOT, NOT OF THE POLL'S FIRST
    // LINE. `gen` above was read before ~36 String formats and a whole-tree copy; `committed` is
    // captured from the LIVE parameters at the end of them. A host write landing in between is
    // therefore INSIDE the baseline this poll commits while `gen` does not name it -- and the next
    // gesture, comparing against `gen`, reads a batch nothing foreign touched as carrying somebody
    // else's write, goes unnamed, and makes the notch after it a second undo step. Each branch
    // that refreshes `committed` re-reads the counter immediately before doing so, and the tail
    // publishes THAT. A branch that refreshes nothing keeps `gen`, which is what it has always
    // been. State test 86 leg U.
    //
    // The residual is one-directional and stays that way: a write landing between this read and
    // the copy's last parameter is in `committed` but not in the edge, so it is marked foreign --
    // an extra undo step, never automation merged into a user's. Reading AFTER the copy instead
    // would swap that for the opposite error, and the opposite error is the one ADR-0053 §3 and
    // leg O exist to prevent.
    juce::uint32 edgeGen = gen;

    if (pendingGestureCommit)      // exactly ONE undo step per finished gesture (knob or band move)
    {
        pendingGestureCommit = false;
        const int stepKey = pendingStepWheelKey;   // ADR-0053: what the finished gesture named
        // ...and the two facts the poll needs about the batch that asked for this commit, read
        // before they are cleared (ADR-0053, round 11). `edited` is whether any gesture in it moved
        // a sound parameter at all; `foreign` is whether anything moved one AFTER the last of them
        // closed -- which, since no other writer opens a gesture, is host automation landing in the
        // up-to-42 ms window before this poll.
        const bool edited  = pendingStepNamed;
        pendingStepWheelKey = 0;
        pendingStepNamed = false;
        if (sig != committedSig)
        {
            // WHY THE PUSH ASKS WHAT THE BATCH OWNS, and no longer the signature (ADR-0008 as
            // amended, round 14). Rounds 12 and 13 recorded that there was no third answer here:
            // gating the push on the signature made a gesture-less host write part of whatever step
            // was recorded beside it, and gating it on `edited` instead took away a double-click
            // reset's step (leg K) and the boundary legs I and J rely on -- because an entry was a
            // whole state, so a foreign write was either inside the user's step or had a step of
            // its own. The amendment IS the third answer: an entry now carries only the parameters
            // the user's own batch moved, so a write nobody declared is in no step at all and the
            // question the push has to ask is simply "did anything this batch owns actually move?".
            //   * the DOUBLE-CLICK reset brackets its own gesture since round 14
            //     (`Knob::mouseDoubleClick`), so its parameter is owned and moved: leg K stands on
            //     a declaration rather than on a side effect of the signature rule;
            //   * a burst whose own store was REFUSED owns a parameter that did not move, so it
            //     records nothing -- and the host's write beside it is not undoable, which is the
            //     rule this amendment exists to enforce. Legs I and J are re-based onto it.
            {
                // ADR-0053, round 13. THE FOREIGN TEST IS ANCHORED TO THE BASELINE, and the order of
                // these three lines is the whole of it. `foreign` asks whether anything moved a
                // sound parameter after this batch's last gesture closed -- and the answer has to
                // cover everything the baseline below is about to CONTAIN, or a write the snapshot
                // absorbs is neither foreign nor visible, and the scroll extends straight across it.
                // Round 12 computed it from the sample the poll opened with, which predates the
                // whole poll body: a host write landing while the signature was being built was
                // reported as nothing foreign at all, the name survived, and every later notch kept
                // extending a step the automation was now inside. State test 86 leg U2.
                //
                // So: capture, THEN read the counter, THEN decide. Reading after the capture is what
                // makes the remaining error one-directional -- every write that can be inside the
                // baseline is counted, and the only writes the test can over-report are ones that
                // landed after the capture and are therefore NOT in it, which costs an extra undo
                // step and never a merge across automation. Reading BEFORE the capture inverts
                // exactly that, which is the bug this replaces. The signature is not consulted: it
                // reads parameters one at a time and can miss a write the baseline still holds, so
                // it cannot answer this question -- the counter and the snapshot can, because they
                // are taken at the same instant and in that order.
                auto fresh = currentStateSet();
                const auto snapGen = soundParamGen.load (std::memory_order_relaxed);
                const bool foreign = foreignSinceEdge || (snapGen != gestureEdgeGen);

                // ADR-0053. A CONTINUING SCROLL EXTENDS ITS STEP INSTEAD OF PUSHING ANOTHER. The entry
                // already on the stack holds the state from before the FIRST notch of this scroll, so
                // not pushing -- and letting the lines below move the baseline on -- is precisely "keep
                // the original starting value, replace only the ending value". `undo.empty()` cannot
                // hold here with a matching name (every path that empties the stack clears the name
                // too), and is tested anyway so the invariant is enforced rather than assumed.
                // ...AND A STEP THAT CARRIES A FOREIGN WRITE EXTENDS NOTHING (ADR-0053, round 11).
                // Extending replaces the ENDING value of a step the user already finished, so a host
                // write that arrived in the commit window would be spliced into it: one Undo would then
                // take back both the scroll and the automation, and the automation would have been
                // attributed to a scroll it had nothing to do with. `foreign` says exactly that
                // happened, and a batch carrying one is nobody's scroll. State test 86 leg O.
                // ADR-0008 as amended, round 14. WHAT THIS STEP OWNS: every parameter the batch
                // DECLARED as its own whose RENDERED value moved between the batch's two edges. The
                // rendered grid is the signature's own (`normalisedAsRendered`), so a sub-step move
                // on a discrete parameter records nothing here for the same reason it records no
                // signature change -- undoing it would neither be heard nor shown (ADR-0036 §17).
                std::vector<ParamEdit> edits;
                {
                    const auto& ps = getParameters();
                    for (int i = 0; i < ps.size() && i < (int) batchOwnedParam.size(); ++i)
                    {
                        if (batchOwnedParam[(size_t) i] == 0) continue;
                        auto* rp = dynamic_cast<juce::RangedAudioParameter*> (ps[i]);
                        if (rp == nullptr || isViewParam (rp->paramID)) continue;   // #10/#13: never recorded
                        const float b = batchOpenValue[(size_t) i], a = batchCloseValue[(size_t) i];
                        if (juce::exactlyEqual (normalisedAsRendered (*rp, b), normalisedAsRendered (*rp, a)))
                            continue;
                        edits.push_back ({ i, b, a });
                    }
                }

                auto& stacks = abUndo[abActive];
                const bool extend = stepKey != 0 && stepKey == lastStepWheelKey && ! foreign
                                    && ! stacks.undo.empty() && ! stacks.undo.back().isWhole();
                if (! edits.empty())
                {
                    if (extend)
                    {
                        // "Keep the value the scroll started from and replace only where it ended"
                        // is now literal: the entry keeps each parameter's original `before` and
                        // takes the new `after`, and a parameter this batch touched for the first
                        // time joins it. (It used to be expressed as "do not push another entry",
                        // which only worked because an entry was the whole preceding state.)
                        auto& back = stacks.undo.back();
                        for (const auto& e : edits)
                        {
                            bool merged = false;
                            for (auto& q : back.owned)
                                if (q.index == e.index) { q.after = e.after; merged = true; break; }
                            if (! merged) back.owned.push_back (e);
                        }
                        back.after = { {}, fresh.name, fresh.baseline, fresh.selection };
                    }
                    else
                    {
                        UndoEntry entry;
                        entry.owned  = std::move (edits);
                        entry.before = { {}, committed.name, committed.baseline, committed.selection };
                        entry.after  = { {}, fresh.name,     fresh.baseline,     fresh.selection };
                        pushCapped (stacks.undo, std::move (entry));
                    }
                    stacks.redo.clear();
                    // Recorded only where a step was actually recorded: a gesture that changed nothing has
                    // not interrupted the scroll, so it must not end the chain either. A step carrying a
                    // foreign write is named by nobody, so the NEXT notch starts its own step rather than
                    // merging across the automation (ADR-0053 round 11, section 5.3's "no intervening
                    // non-wheel sound modification").
                    lastStepWheelKey = foreign ? 0 : stepKey;
                }
                else if (foreign)
                    // ...AND A FOREIGN WRITE ENDS THE CHAIN WHETHER OR NOT A STEP WAS RECORDED. Until
                    // round 14 that followed from the push always happening; now that a batch owning
                    // nothing records nothing, it has to be said (ADR-0053 §5.3).
                    lastStepWheelKey = 0;
                edgeGen   = snapGen;              // ...the same instant the baseline was taken at
                committed = std::move (fresh);
            }
            committedSig = sig;
        }
        // ...AND AN EDIT THAT PUT THE SOUND BACK WHERE IT FOUND IT STILL ENDS THE CHAIN (round 11).
        // The name is recorded only where a step is, which is right for a gesture that changed
        // NOTHING -- an empty click is transparent (leg L) -- and wrong for one that changed
        // something and returned it: a drag away and back is a real edit of another kind, and
        // section 5.3 ends the chain at one. `edited` separates the two exactly, because it is the
        // generation moving inside the batch rather than the signature moving across the poll.
        //
        // ONLY WHEN IT IS SOMEBODY ELSE'S, though. Two notches of the SAME scroll can land in one
        // poll period -- up then down -- and that batch also "edited and netted zero"; ending the
        // chain there would split one continuous scroll into two undo steps, which is the opposite
        // of what this ADR is for. A name that matches the chain's is the chain's own. State test
        // 86 leg N is the drag; leg P is the round-trip pair that must NOT break it.
        else if (edited && stepKey != lastStepWheelKey)
            lastStepWheelKey = 0;
    }
    else if (sig != committedSig)  // NON-gesture change (host automation / programmatic): fold into
    {                              // the baseline WITHOUT creating an undo step (automation is not undoable)
        committed = currentStateSet();
        edgeGen = soundParamGen.load (std::memory_order_relaxed);   // ...the snapshot's own edge
        committedSig = sig;
        lastStepWheelKey = 0;      // ADR-0053: a change that is not this scroll's ends the chain
    }

    lastPolledSig = sig;
    // ADR-0053, round 11. A POLL IS A GESTURE EDGE TOO: everything this poll has accounted for --
    // committed as a step, or folded into the baseline -- is behind the edge, so the next batch's
    // foreign test starts from here rather than from a close that may be several polls old.
    //
    // ROUND 12 CORRECTED WHERE "HERE" IS, and the sentence that used to stand in this place was
    // false: it said a write landing while the poll body runs is "swallowed by the edge rather
    // than marked foreign", which describes a FRESH load at this line -- the option the same
    // sentence said it had rejected. The line assigned the TOP-of-poll sample, so such a write was
    // marked foreign, and the scroll after it was split in two. The edge is now the generation
    // read immediately before the snapshot that absorbed the write, or the top-of-poll sample when
    // no snapshot was taken; see the block above `pendingGestureCommit` for why the remaining
    // window can only over-report.
    gestureEdgeGen   = edgeGen;
    foreignSinceEdge = false;
}

// Record ONE undo step for a preset load. Called by the PresetManager::onLoaded hook AFTER the new
// preset's params + name/baseline are in place; onAboutToLoad has already flushed any settled edit,
// so `committed` holds the exact pre-load state set (previous preset name + params). Push it and adopt
// the freshly-loaded state as the new committed baseline. Distinct from the non-gesture fold in
// pollUndoCoalesce: a preset switch IS a discrete, undoable user action (unlike host automation).
void AnamorphAudioProcessor::commitPresetSwitchUndoStep()
{
    const auto sig = soundSignature();
    if (sig != committedSig)
    {
        // A WHOLE-STATE STEP, deliberately (ADR-0008 as amended, round 14). A preset load replaces
        // the whole sound through a gesture-less burst, so there is no per-parameter attribution to
        // be had and none is invented: `before.params` valid is what marks an entry whole, and this
        // is one of the two sites that make them. `after` is recorded here rather than rebuilt at
        // Undo time, so redoing a preset switch restores the preset, not whatever the host has
        // automated since.
        UndoEntry entry;
        entry.before = committed;                      // the PREVIOUS state set (name + baseline, #6)
        abUndo[abActive].redo.clear();                 // a new user action invalidates the redo stack
        committed = currentStateSet();                 // now carries the NEW preset name + clean baseline
        entry.after = committed;
        pushCapped (abUndo[abActive].undo, std::move (entry));
        committedSig = sig;
    }
    else
    {
        // Same SOUND -- e.g. a user preset saved from the factory preset next to it, or the
        // user simply re-picking the row that is already ticked. There is nothing sonic to
        // undo, so no step is recorded, but the baseline must still adopt the new name /
        // identity / clean baseline: leaving the previous preset's metadata on it means the
        // next undo restores THAT name and tick onto this sound (#4).
        //
        // Redo is invalidated ONLY when the identity actually MOVED. A surviving redo entry
        // carries the PREVIOUS preset's identity, so redoing it after a switch would drag the
        // tick off the row the user just picked -- that is the case worth destroying redo for.
        // Re-adopting the identity that is already committed changes nothing the redo entry
        // could contradict, and clearing it there would silently discard an edit the user had
        // undone and was about to redo, for no benefit.
        if (presets.selection() != committed.selection)
            abUndo[abActive].redo.clear();
        committed = currentStateSet();
    }
    lastPolledSig = sig;
    openGestures = 0;             // a preset load is a program state jump, not a user gesture -- drop any
    pendingGestureCommit = false; // in-flight gesture bookkeeping so nothing re-commits afterwards
    pendingStepWheelKey = lastStepWheelKey = 0; // ADR-0053: a program state jump ends a scroll chain
    pendingStepNamed = false;
    gestureEdgeGen   = soundParamGen.load (std::memory_order_relaxed); // ...and it is an EDGE: see syncCommitted
    foreignSinceEdge = false;
    resetBatchOwnership();                      // ADR-0008 round 14: ...and so is what it owned
}

// ADR-0008 as amended (round 14). Install one end of an undo entry -- see the header for why a
// scoped entry is applied by handing `applyStateSet` the LIVE state with this entry's parameters
// overwritten rather than by writing them directly.
void AnamorphAudioProcessor::pushCapped (std::vector<UndoEntry>& stack, UndoEntry&& e)
{
    stack.push_back (std::move (e));
    if (stack.size() > kUndoDepth) stack.erase (stack.begin());   // oldest out, newest kept
}

void AnamorphAudioProcessor::applyUndoEntry (const UndoEntry& e, bool toAfter)
{
    const StateSet& end = toAfter ? e.after : e.before;
    if (e.isWhole()) { applyStateSet (end); return; }   // preset switch / A-B copy: exactly as before

    StateSet target = currentStateSet();                // the live sound...
    const auto& ps = getParameters();
    for (const auto& pe : e.owned)                      // ...with only this step's own parameters moved
    {
        if (pe.index < 0 || pe.index >= ps.size()) continue;
        auto* rp = dynamic_cast<juce::RangedAudioParameter*> (ps[pe.index]);
        if (rp == nullptr) continue;
        auto node = target.params.getChildWithProperty ("id", rp->paramID);
        if (! node.isValid()) continue;
        const float v = toAfter ? pe.after : pe.before;
        // BOTH attributes, and in this order of authority: `reassertParameters` resolves through
        // `anamorph::sessionNormalisedValue`, which prefers `raw`, while `replaceState` on the way
        // in reads `value`. Writing only `raw` would leave the two disagreeing for the length of
        // one replacement -- the publish-then-correct shape this round removed from the knob drag.
        node.setProperty ("raw",   v, nullptr);
        node.setProperty ("value", rp->convertFrom0to1 (v), nullptr);
    }
    target.name = end.name; target.baseline = end.baseline; target.selection = end.selection;
    applyStateSet (target);
}

// THE BULK-SWAP HANDSHAKE, message-thread side (ADR-0057). A swap begun while another is open joins
// it: the same sequence, and only the outermost end publishes the completion -- so the completion
// always follows every write of every swap in flight. The admission gate runs state commands one at a
// time, so nesting is not expected; joining keeps the rule true without depending on that.
std::uint32_t AnamorphAudioProcessor::issueApplyVisit() noexcept
{
    desiredApplyVisit = applyVisitCounter < maxApplyVisit ? ++applyVisitCounter : 0;
    return desiredApplyVisit;
}

int AnamorphAudioProcessor::beginBulkApply (int destinationSlot, bool canRequalify) noexcept
{
    if (bulkApplyScopeDepth++ == 0)
    {
        bulkDestinationSlot = destinationSlot;
        bulkInterrupted = bulkNested = false;
        bulkCanRequalify = canRequalify;
        bulkReservedVisit = 0;
        bulkUnsettledVersion = engine.unsettledRestoreMatchInstall();
        bulkInitialHostMarker = applyHostMarker.load (std::memory_order_acquire);
        if (writingRestore || restoreApplicationDepth != 0
            || (bulkInitialHostMarker & applyHostFlags) != 0 || ! pendingRestore.empty())
            bulkUnsettledVersion = 0;
    }
    else
    {
        bulkNested = true;
        interruptedBulkRestore.reset();
    }
    if (bulkDepth++ == 0)
    {
        bulkSeq = bulkSeq % anamorph::AnamorphEngine::kBulkSeqCount + 1;   // 1..15; 0 is the engine API's
        if (! bulkInterrupted) issueApplyVisit();
    }
    return bulkSeq;
}

void AnamorphAudioProcessor::endBulkApply (bool soundComplete) noexcept
{
    jassert (bulkDepth > 0);   // every end pairs a begin (BulkApply, PresetManager's guard)
    if (bulkDepth > 0 && --bulkDepth == 0)
    {
        // An independent complete command after a canceled restore uses its existing
        // request and sequence. Reserve custody before releasing the sound completion so
        // the first completing A/B read can remember its slot before the metadata returns.
        if (soundComplete && bulkUnsettledVersion != 0 && ! bulkInterrupted && ! bulkNested
            && abActive == bulkDestinationSlot && pendingRestore.empty()
            && applyHostMarker.load (std::memory_order_acquire) == bulkInitialHostMarker
            && engine.reserveIndependentBulkMatchAuthority (bulkUnsettledVersion, desiredApplyVisit))
            bulkReservedVisit = desiredApplyVisit != 0 ? desiredApplyVisit : maxApplyVisit + 1;
        engine.completeBulkApply (bulkSeq);
    }
}

void AnamorphAudioProcessor::rememberInterruptedBulkRestore (std::uint32_t version,
                                                            juce::uint32 soundToken,
                                                            std::uint64_t hostMarker)
{
    // Only an intact inline install inside one outer writer can prove the new slot set.
    // The caller has completed its metadata and Forget. The enclosing writer still owns
    // soundReplacement and may resume writing, so retain the audio inputs for comparison.
    if (version == 0 || soundToken == 0 || bulkApplyScopeDepth != 1 || bulkDepth != 1
        || ! bulkCanRequalify || bulkNested || abActive != bulkDestinationSlot || ! pendingRestore.empty()
        || restoreApplicationDepth != 1
        || soundSetGen.load (std::memory_order_relaxed) != soundToken
        || (hostMarker & applyHostFlags) != 0
        || applyHostMarker.load (std::memory_order_acquire) != hostMarker)
        return;

    InterruptedBulkRestore proof { version, soundToken, internal.generation(), hostMarker, {} };
    for (auto* parameter : getParameters())
    {
        const auto* ranged = dynamic_cast<const juce::RangedAudioParameter*> (parameter);
        const auto* raw = ranged != nullptr ? apvts.getRawParameterValue (ranged->paramID) : nullptr;
        if (raw == nullptr) return;
        const float value = raw->load();
        if (! std::isfinite (value)) return;
        proof.values.emplace_back (raw, value);
    }
    interruptedBulkRestore = std::move (proof);
}

void AnamorphAudioProcessor::finishBulkApply (bool settled) noexcept
{
    jassert (bulkApplyScopeDepth > 0);
    if (--bulkApplyScopeDepth != 0) return;

    if (const auto reservation = std::exchange (bulkReservedVisit, 0u); reservation != 0)
    {
        const auto reserved = reservation <= maxApplyVisit ? reservation : 0u;
        const bool ownsCommand = settled && ! bulkInterrupted && ! bulkNested && bulkDepth == 0
            && stateCommandDepth != 0 && ! writingRestore && restoreApplicationDepth == 0
            && desiredApplyVisit == reserved && abActive == bulkDestinationSlot && pendingRestore.empty()
            && applyHostMarker.load (std::memory_order_acquire) == bulkInitialHostMarker;
        const bool finished = engine.finishIndependentBulkMatchAuthority (bulkUnsettledVersion, reserved, ownsCommand);
        if ((! ownsCommand || ! finished) && desiredApplyVisit == reserved)
            desiredApplyVisit = 0;
    }

    auto proof = std::exchange (interruptedBulkRestore, std::nullopt);
    if (! settled || ! proof || bulkNested || bulkDepth != 0 || desiredApplyVisit != 0 || stateCommandDepth == 0
        || writingRestore || restoreApplicationDepth != 0 || ! pendingRestore.empty()
        || abActive != bulkDestinationSlot || internal.generation() != proof->settingsGeneration
        || applyHostMarker.load (std::memory_order_acquire) != proof->hostMarker
        || proof->soundToken == std::numeric_limits<juce::uint32>::max()
        || soundSetGen.load (std::memory_order_relaxed) != proof->soundToken + 1)
        return;

    for (const auto& [raw, value] : proof->values)
        if (std::bit_cast<std::uint32_t> (raw->load()) != std::bit_cast<std::uint32_t> (value)) return;

    // One enclosing sound completion followed the intact restore. The final program uses
    // that restore's selected slot and Forget, and the remaining writes left its sound intact.
    // Publish an authority descriptor only. The original forced duck keeps its sequence.
    const auto visit = issueApplyVisit();
    if (! engine.publishRestoreMatchAuthority (proof->version, visit, abActive))
        desiredApplyVisit = 0;
}

void AnamorphAudioProcessor::undo()
{
    // ADR-0008 round 25 (R1279-1283) and ADR-0036 round 28 (R802-807): not inside a user
    // transaction, not inside a dispatch of ours, not while a whole-sound replacement is in flight,
    // and not before every arrived restore has been adopted. Admitted, the replacement lock is HELD
    // for the whole body below -- the capture, the apply and the re-capture are one replacement --
    // so `pollUndoCoalesce`'s and `applyStatePreservingView`'s own acquisitions are free recursive
    // re-entries and this thread never WAITS for it. Refused, the very same `undo()` is queued.
    const auto admit = admitStateCommand ([this] { undo(); });
    if (! admit.admitted()) return;
    // Flush any settled-but-unpolled gesture into its own undo step first (the
    // editor timer polls at 24 Hz, so a commit can be pending for up to ~42 ms),
    // exactly like PresetManager::onAboutToLoad does before a preset switch.
    // Otherwise an edit finished just before the click would be silently folded
    // by the openGestures/pendingGestureCommit reset below and this undo would
    // jump PAST it.
    pollUndoCoalesce();
    auto& st = abUndo[abActive];
    if (st.undo.empty()) return;
    // An inline project restore clears its undo history. This command still holds
    // an entry popped from the prior project, so its tail cannot prove the new program.
    BulkApply swap (*this, abActive, /*canRequalify*/ false);
    engine.requestDuck (swap.sequence(), desiredApplyVisit, abActive); // mask the level jump (#1, 0.6.4)
    // ADR-0008 as amended (round 14). THE ENTRY MOVES BETWEEN THE STACKS rather than a new one
    // being manufactured from the live parameters here -- which is what used to make a host write
    // landing between the step and this Undo the value Redo restored. Undo installs the entry's
    // `before` end, Redo its `after` end, and because it is one object read in two directions the
    // two cannot disagree. `committed` is re-read from the live sound afterwards because a scoped
    // apply moves only part of it.
    const auto history = restoredUndoHistory;
    auto entry = std::move (st.undo.back()); st.undo.pop_back();
    applyUndoEntry (entry, /*toAfter*/ false);
    swap.complete();                             // after the last parameter store (ADR-0057)
    if (restoredUndoHistory == history) st.redo.push_back (std::move (entry));
    committed = currentStateSet();
    committedSig = soundSignature();
    lastPolledSig = committedSig;
    openGestures = 0;             // undo is a program state jump, not a user gesture -- drop any
    pendingGestureCommit = false; // in-flight gesture bookkeeping so nothing re-commits afterwards
    pendingStepWheelKey = lastStepWheelKey = 0; // ADR-0053: ...and the step it just popped is gone
    pendingStepNamed = false;
    gestureEdgeGen   = soundParamGen.load (std::memory_order_relaxed); // AFTER applyStateSet: see syncCommitted
    foreignSinceEdge = false;
    resetBatchOwnership();                      // ADR-0008 round 14: ...and so is what it owned
    swap.settle();
}

void AnamorphAudioProcessor::redo()
{
    // ADR-0008 round 25 (R1279-1283), ADR-0036 round 28 (R802-807): the same rule as undo(), for
    // the same reason and through the same door.
    const auto admit = admitStateCommand ([this] { redo(); });
    if (! admit.admitted()) return;
    pollUndoCoalesce(); // same settled-gesture flush as undo()
    auto& st = abUndo[abActive];
    if (st.redo.empty()) return;
    BulkApply swap (*this, abActive, /*canRequalify*/ false); // the popped entry has the same ownership constraint as Undo
    engine.requestDuck (swap.sequence(), desiredApplyVisit, abActive); // mask the level jump (#1, 0.6.4)
    const auto history = restoredUndoHistory;
    auto entry = std::move (st.redo.back()); st.redo.pop_back();   // the same entry, read forwards
    applyUndoEntry (entry, /*toAfter*/ true);
    swap.complete();                             // after the last parameter store (ADR-0057)
    if (restoredUndoHistory == history) st.undo.push_back (std::move (entry));
    committed = currentStateSet();
    committedSig = soundSignature();
    lastPolledSig = committedSig;
    openGestures = 0;             // redo is a program state jump, not a user gesture -- drop any
    pendingGestureCommit = false; // in-flight gesture bookkeeping so nothing re-commits afterwards
    pendingStepWheelKey = lastStepWheelKey = 0; // ADR-0053: the re-pushed step is not a scroll's
    pendingStepNamed = false;
    gestureEdgeGen   = soundParamGen.load (std::memory_order_relaxed); // AFTER applyStateSet: see syncCommitted
    foreignSinceEdge = false;
    resetBatchOwnership();                      // ADR-0008 round 14: ...and so is what it owned
    swap.settle();
}

// ----------------------------------------------------------------------------
//  A/B compare
// ----------------------------------------------------------------------------
void AnamorphAudioProcessor::abEnsureInit()
{
    // An INVALID slot means "no stored state for this slot" -- at construction, or after a
    // restore whose AB node carried no usable params payload for it (readSlot resets the whole
    // slot, so an unreadable payload arrives here rather than keeping the previous project's).
    // BOTH slots get the same answer, the current live state, which is what
    // SERIALIZATION_REGISTRY.md means by "lazily initialised from current".
    //
    // Slot B used to be seeded from a copy of slot A instead. At construction the two are
    // indistinguishable -- slot A has just been seeded from the same live state -- so this
    // changes nothing on the path that runs every time. They diverged only when slot A was
    // valid and slot B was not, i.e. an AB node whose `slotBParams` alone was missing or
    // unparsable: slot B came back as a DUPLICATE of slot A rather than as the state just
    // restored, and a later save wrote that duplicate out. currentStateSet() builds a fresh
    // tree per call, so the slots stay independent with no explicit copy.
    bool seeded = false;
    for (auto& slot : abSlot)
        if (! slot.isValid())
        {
            slot = currentStateSet();
            seeded = true;
        }
    // The published snapshot carries an unseeded slot as INVALID and the
    // off-message-thread save resolves it from the live parameters at save time,
    // exactly as this function does here -- so the two agree until this seeding
    // pins the slot to a particular moment, at which point the snapshot must say so.
    if (seeded)
        publishProgram();
}

void AnamorphAudioProcessor::abApplySlot (int slot)
{
    // Read the WHOLE target state set: params (keeping the shared view params) AND
    // its preset name + dirty baseline, so switching shows that slot's own name,
    // never the previous slot's (#6). View/Settings params never swap (#13/#15).
    applyStateSet (abSlot[slot]);
}

void AnamorphAudioProcessor::abSwitchTo (int slot)
{
    // ADR-0008 round 25 (R1279-1283): the explicit-target primitive behind `abToggle`, covered
    // for the same reason and separately, because `abToggle` does not route through it.
    // ROUND 28: ...and the drain that used to be the next line is the admission's, taken with the
    // non-blocking arm before the lock rather than by waiting for it (R802).
    const auto admit = admitStateCommand ([this, slot] { abSwitchTo (slot); });
    if (! admit.admitted()) return;
    abSwitchToAdopted (slot);
}

// The switch itself, with the drain already done. `abToggle` calls this directly because its
// target is derived from the state that drain established, and adopting again here would
// replace that state underneath a target already in hand (§23).
void AnamorphAudioProcessor::abSwitchToAdopted (int slot)
{
    slot = juce::jlimit (0, anamorph::kNumAbSlots - 1, slot); // defensive: never index out of bounds
    abEnsureInit();
    if (slot == abActive) return;
    // NR-022: commit a completed edit to the OUTGOING slot before syncCommitted()
    // clears its pending gesture. Admission already drained and holds the lock;
    // use the adopted poll so no second drain can move this switch's target.
    pollUndoCoalesceAdopted();
    // The duck that masks the level jump (#1, 0.6.4) AND the per-slot Level-Match memory (#23):
    // the engine records the slot being left and restores this one's at the duck's bottom, each
    // value with the currency of the result it was taken from (ADR-0007, Amendment of 2026-09-25,
    // A/B provenance). Before the parameters move, as requestDuck() always was.
    // The request carries the swap's sequence, and its completion follows the destination's last
    // parameter store: until then the engine adopts nothing, so the forced bottom adopts the slot
    // whole, never part of it (ADR-0057; Devin "A/B switches adopt incomplete slot states").
    BulkApply swap (*this, slot);
    engine.requestAbSwitch (abActive, slot, swap.sequence(), desiredApplyVisit);
    abSlot[abActive] = currentStateSet();              // store the whole state set in the old slot
    abActive = slot;
    abApplySlot (slot);                                // ...whose setMeta republishes the snapshot (D-2)
    swap.complete();                                   // after the last parameter store (ADR-0057)
    syncCommitted();                                   // the switch itself isn't undoable (#11)
    swap.settle();
}

void AnamorphAudioProcessor::abToggle()
{
    // ADR-0008 round 25 (R1279-1283): an A/B switch replaces the whole live sound, so it waits
    // for the transaction exactly as Undo does. Deferred BEFORE the drain, because the drain is
    // part of the operation (section 23) and must happen at the instant the switch does.
    // The seam fires from INSIDE the admission, between its drain and its try -- see
    // `StateCommandGate`'s `afterDrain`. That is where section 23's window now is: after the
    // fixed point the drain established, before the lock the decision is made under, and
    // therefore still a point at which a host thread can land a restore and have it stay pending.
    const auto admit = admitStateCommand ([this] { abToggle(); }, /*drainFirst*/ true,
                                          [this] { if (seams.atRelativeDecision) seams.atRelativeDecision(); });
    if (! admit.admitted()) return;
    // Drain FIRST, then decide: the target is the other slot of the session that is
    // authoritative once every arrived restore has been adopted (§15), never of the one a
    // caller happened to observe earlier.
    //
    // ROUND 16 CLOSED THE REST OF IT (§23). Round 10 moved the derivation off the editor and
    // in here, but `abSwitchTo` drains AGAIN on entry, so the window merely got smaller: a
    // restore landing between the two drains was adopted by the second one, AFTER the target
    // had been derived from the outgoing session. When that restore made the other slot
    // active -- which is exactly what a session saved on slot B does -- the derived target
    // equalled the new `abActive` and `abSwitchTo`'s own "already there" guard returned
    // without switching. The user pressed A/B and NOTHING HAPPENED. The decision window makes
    // the second drain a no-op, so the target and the state it is applied to are the same
    // session by construction.
    // ROUND 28: the drain AND the seam are the admission's, one statement above -- the property
    // section 23 needs is that NOTHING is derived before either, and nothing is.
    abSwitchToAdopted (abActive == 0 ? 1 : 0);                  // ...and NOT abSwitchTo: no second drain
}

void AnamorphAudioProcessor::abCopyToOther()
{
    // ADR-0008 round 25 (R1279-1283): a Copy reads the LIVE state into the other slot and pushes
    // a whole-state undo entry for it, so run mid-burst it would photograph a half-applied
    // topology and store that as a slot the user could later switch to.
    const auto admit = admitStateCommand ([this] { abCopyToOther(); });
    if (! admit.admitted()) return;   // round 28: the drain above is the admission's (R802)
    abEnsureInit();
    abSlot[abActive] = currentStateSet();
    const int other = abActive == 1 ? 0 : 1;
    // As with a preset load, a change replaces the whole destination
    // (ADR-0008). Keep both captures and the program publication even
    // when the other slot already represents exactly the copied state.
    UndoEntry entry;
    entry.before = abSlot[other];
    abSlot[other] = currentStateSet();
    entry.after = abSlot[other];
    if (! sameCopyState (entry.before, entry.after))
    {
        auto& history = abUndo[other];
        history.redo.clear();
        pushCapped (history.undo, std::move (entry));
    }
    publishProgram();                  // both slots moved and no preset metadata did (D-2)
}

// ----------------------------------------------------------------------------
juce::AudioProcessorEditor* AnamorphAudioProcessor::createEditor()
{
    adoptPendingHostState(); // the editor's constructor reads the program state this thread owns (D-2)
    return new AnamorphAudioProcessorEditor (*this);
}

namespace
{
    // ================= ADR-0056 (0.9.9): THE HOST-STATE PARSER BOUNDARY =================
    //
    // Two INDEPENDENTLY PARSED documents reach `juce::parseXML` from a host chunk, and round 50
    // measured the same three failures on both: SIGSEGV between 2 500 and 3 000 levels of nesting
    // on a 1 MB stack (a 21 KB input) and between 20 000 and 30 000 on 8 MB, because
    // `readNextElement` and `readChildElements` are mutually recursive with no bound; a two-level
    // recursive-entity `DOCTYPE` of ~230 bytes that also SIGSEGVs and a one-level one of ~150
    // bytes that had not returned after 60 s, because `XmlDocument::expandExternalEntity` indexes
    // with `ent.indexOf (i + 1, ";")` -- the DTD TOKEN index rather than the ampersand it just
    // found; and peak RSS tracking input size linearly with no cap, to 521 MB and 650 MB.
    //
    // THE TWO DOCUMENTS ARE BOUNDED SEPARATELY BECAUSE THEY NEST SEPARATELY. An A/B slot payload
    // is not a subtree of the session document: it is a STRING ATTRIBUTE of it, parsed on its own
    // by `adoptIfAnamorph` below. Measured: 3 000 levels inside one attribute value of a session
    // nested THREE deep and entirely well formed. A cap applied to the outer document alone would
    // have refused none of it, so each gets its own.
    //
    // WHAT IS NOT REFUSED. Only depth, `DOCTYPE` and size -- `DocumentRule::parserSafetyOnly`.
    // Two documents in one chunk, a trailing sentence, invalid UTF-8, a NUL disguise and a
    // truncated chunk are all shapes `.anamorph` files now refuse, and all of them still load
    // here exactly as they did: that is a serialization-acceptance question the owner's ruling
    // did not open, and narrowing it silently would be the same mistake in the other direction.
    //
    // WHAT A REFUSAL MEANS is the semantic each path ALREADY HAS, unchanged. For the session
    // chunk, `decodeRestore` returns false and nothing -- not one parameter, not the Settings,
    // not the A/B slots -- is touched (SERIALIZATION_REGISTRY.md, "A chunk of neither recognised
    // shape is not a restore at all"). For a slot payload, the slot stays invalid and
    // `abEnsureInit()` re-seeds it from `currentStateSet()`, which is precisely the recovery an
    // unparsable or foreign-typed payload already gets (ER-STATE-02). No new state, no new UI.

    // The session chunk, scanned BEFORE `AudioProcessor::getXmlFromBinary` reads it.
    bool hostChunkIsAdmissible (const void* data, int sizeInBytes)
    {
        // SIZE FIRST: it is the only question answerable without reading anything, and it is what
        // bounds the decode below. `getXmlFromBinary` copies up to the whole chunk into a
        // `juce::String` before the parser sees a byte, with no cap of its own. A session this
        // build writes is 10 438 bytes, so the cap is ~25x the largest one ever measured.
        if ((juce::int64) sizeInBytes > anamorph::xmlBoundary::maxDocumentBytes)
            return false;

        // Beneath the framing `getXmlFromBinary` requires there is no document to scan, and it
        // returns null on its own -- which `decodeRestore` already treats as "not a restore".
        // Answering `true` here keeps that path exactly as it was.
        static constexpr juce::uint32 magicXmlNumber = 0x21324356;   // juce_AudioProcessor.cpp:962
        if (sizeInBytes <= 8 || juce::ByteOrder::littleEndianInt (data) != magicXmlNumber)
            return true;

        const auto stated = (int) juce::ByteOrder::littleEndianInt (juce::addBytesToPointer (data, 4));
        if (stated <= 0)
            return true;

        // THE STRING THE PARSER WILL SEE -- not a reconstruction of it. This is
        // `juce_AudioProcessor.cpp:991-992`'s own expression on its own range, so the scan and the
        // parse cannot disagree about where the document ends. The pinned native UTF-8 String
        // copies the sized byte range, including any invisible tail. String/XML walks still
        // STOP AT THE FIRST NUL: only the prefix is visible to this scan and to the parser.
        // Scanning the original bytes instead would refuse documents the parser never sees.
        // Invalid UTF-8 is retained here, not validated. The cost is one extra bounded byte
        // copy per project open; the ORIGINAL chunk size was capped above.
        const auto text = juce::String::fromUTF8 (static_cast<const char*> (data) + 8,
                                                  juce::jmin (sizeInBytes - 8, stated));
        return anamorph::xmlBoundary::textIsAdmissible (
                   text, anamorph::xmlBoundary::maxDocumentDepth,
                   anamorph::xmlBoundary::DocumentRule::parserSafetyOnly);
    }

    // One A/B slot payload, scanned before its OWN `juce::parseXML`.
    bool slotPayloadIsAdmissible (const juce::String& payload)
    {
        // For valid UTF-8, containment holds: XML unescaping shrinks and DOCTYPE is refused.
        // Invalid UTF-8 makes this cap independently reachable: the pinned String can retain
        // one invalid native byte while getNumBytesAsUTF8 counts its U+FFFD as THREE bytes.
        // State test 144 carries 90,000 such bytes in an under-cap outer chunk; its payload
        // exceeds this cap and is refused HERE, while the outer session still applies.
        // Keep the existing byte-count rule on each independently parsed payload (ADR-0056).
        if ((juce::int64) payload.getNumBytesAsUTF8() > anamorph::xmlBoundary::maxDocumentBytes)
            return false;

        return anamorph::xmlBoundary::textIsAdmissible (
                   payload, anamorph::xmlBoundary::maxDocumentDepth,
                   anamorph::xmlBoundary::DocumentRule::parserSafetyOnly);
    }

    // One place that knows a Selection is three properties, shared by the root node and both
    // A/B slots. The encoding itself lives on PresetManager (`encodeSelection`).
    void writeSelection (juce::ValueTree& t, const anamorph::PresetManager::Selection& s,
                         const char* kindKey, const char* factoryKey, const char* fileKey)
    {
        const auto f = anamorph::PresetManager::encodeSelection (s);
        t.setProperty (kindKey,    f.kind,      nullptr);
        t.setProperty (factoryKey, f.factoryId, nullptr);
        t.setProperty (fileKey,    f.userFile,  nullptr);
    }

    anamorph::PresetManager::Selection readSelection (const juce::ValueTree& t,
                                                      const char* kindKey, const char* factoryKey,
                                                      const char* fileKey)
    {
        return anamorph::PresetManager::decodeSelection (t.getProperty (kindKey).toString(),
                                                         t.getProperty (factoryKey).toString(),
                                                         t.getProperty (fileKey).toString());
    }
}

// ----------------------------------------------------------------------------
//  Host state, both directions, with D-2's thread split (ADR-0036).
//
//  The shape is the same for save and restore: the SOUND (the APVTS) is JUCE's
//  and thread-aware, so it is read or written on whatever thread the host used;
//  the PROGRAM METADATA is this class's and message-thread-owned, so on the
//  message thread it is used directly and on any other thread it goes through an
//  immutable value -- a snapshot to read from, a decoded restore to hand over.
//  What the audio thread sees is unchanged either way: the parameter atomics,
//  InternalState's engine-config word (published synchronously on a restore, below)
//  and nothing in this section.
// ----------------------------------------------------------------------------

AnamorphAudioProcessor::ProgramSnapshot AnamorphAudioProcessor::ownedProgram() const
{
    // Message thread: every field is owned here and read here.
    ProgramSnapshot s;
    s.generation      = adoptedGeneration;
    s.settingsEditGen = internal.editGenerations();   // WITH the tree below, in one object (§21)
    s.presetName      = presets.currentName();
    s.presetBaseline  = presets.baseline();
    s.presetSelection = presets.selection();
    s.internalState   = internal.copyState();
    s.abActive        = abActive;
    for (int i = 0; i < anamorph::kNumAbSlots; ++i)
        s.abSlot[i] = abSlot[i];
    return s;
}

void AnamorphAudioProcessor::publishProgram()
{
    // Inside an adoption the individual hooks (setMeta, the Settings tree) would each
    // republish a half-adopted program; the adoption publishes once when it is whole.
    if (adoptingRestore) return;
    jassert (onMessageThreadOrNoMessageManager()); // the program state is message-thread-owned
    programMailbox.put (new ProgramSnapshot (ownedProgram()));
}

void AnamorphAudioProcessor::adoptPendingHostState (bool mayBlock)
{
    // Drains to a FIXED POINT (D-2 round 8, ADR-0036 §15). Every caller is a message-
    // thread entry point about to read or mutate program state, and the guarantee it
    // needs is not "one restore was adopted" but "nothing is pending any more": only
    // then is the state it goes on to edit the state of every restore that has arrived,
    // and only then does the precedence rule §10 states -- an action after a restore's
    // arrival lands on top of it -- actually hold for this caller. Adopting a single
    // restore left a newer one that arrived DURING the adoption still in the cell, and
    // the caller then edited a session that was already superseded; the later adoption
    // wholesale-overwrote the edit, even though the edit came after that restore's
    // arrival.
    //
    // This is a drain, not a wait: it stops as soon as the cell is empty and never
    // blocks. It cannot spin indefinitely in supported operation, because a host
    // serializes its own state calls (ADR-0036 §11), so a further restore can only
    // appear after a whole setStateInformation has returned.
    //
    // The fast path is still one relaxed load: nothing pending is the overwhelmingly
    // common case (every in-spec VST3 host restores on this very thread and never uses
    // the cell at all). A restore that lands after the last check is adopted at the next
    // entry point, or by the 20 Hz timer.
    // ADR-0008 / ADR-0036 ROUND 25 (Devin R1279-1283), AND IT IS THE NINTH ENTRY IN THAT FINDING'S
    // COMMAND MATRIX RATHER THAN A SEPARATE ONE. A drain is a whole-state replacement like any
    // other, and the TIMER doors reach it re-entrantly inside a user transaction: a topology
    // burst's store dispatches to the host, the host pumps, a 20 Hz tick runs, and this drain is
    // the FIRST line of `pollUndoCoalesceFromTimer` -- ahead of round 24's guard, which only stops
    // the poll BODY. The tail then runs `syncCommitted()` under the open transaction, clearing
    // `pendingGestureCommit` and calling `resetBatchOwnership()`, and the burst's remaining stores
    // re-declare into an empty batch: exactly the ownership wipe R1279-1283 names, through the
    // adoption instead of through `undo()`. Measured before this guard (State test 99 leg I): an
    // Add-band click interrupted this way left `bands 3, solo 0x4`, and one Undo of the step the
    // next poll recorded gave `bands 2 with solo 0x4`.
    //
    // NOT DEFERRED, REFUSED -- and the difference is the cell. A deferred user command must be
    // queued because dropping it loses something the user asked for. A restore cannot be lost by
    // refusing: nothing is consumed here, the cell keeps it whole, and the very next door adopts
    // it -- this timer again in 50 ms, or the user action that follows. That is the same answer,
    // and the same sentence, as the failed try-lock below.
    //
    // SCOPED TO THE NON-BLOCKING ARM ON PURPOSE. `mayBlock == false` is exactly the timer class
    // (`timerCallback` and `pollUndoCoalesceFromTimer`), which is the class already contracted to
    // come back later. The blocking arm belongs to message-thread entry points whose contract is a
    // drain to a FIXED POINT -- `getStateInformation` and `setStateInformation`'s inline arm above
    // all depend on "nothing is pending any more" for session coherence (§15), and an older restore
    // left unadopted there would stamp its metadata over a newer session later. Those doors are
    // reachable inside a transaction only if a host delivers a state call from inside a parameter
    // callback during a click; that shape is recorded as an examined residual in ADR-0008 rather
    // than closed by weakening a contract this finding produced no evidence against.
    // ADR-0068: a notification may publish another background restore without
    // pumping or saving. Finish that NEW application before this drain returns;
    // never resume writes from the older application after its callout.
    do
    {
        if (! mayBlock && userTransactionDepth > 0)
            return;

        const ScopedRestoreApplication application { *this };
        while (! pendingRestore.empty())
        {
            // THE TAKE AND THE SOUND RE-INSTALL ARE ONE STEP (round 22, ADR-0036 §27). Round 21 put
            // the re-install behind a try-lock for the timer doors and left the take in front of it,
            // which is a decision to consume a restore that may then not be able to publish coherently.
            // The cell has no put-back -- a host thread owns the writing end -- so a take followed by a
            // skipped re-install is PERMANENT: this restore's metadata lands over some other session's
            // sound and no later adoption ever repairs it, because there is nothing left to adopt. One
            // acquisition covers both, and a failed try consumes NOTHING and returns: the restore stays
            // whole in the cell for the next door (a later timer tick, or the next user action, which
            // blocks). Deferring a whole restore by one timer period is the cost; the alternative is a
            // saved session made of two, which §10 exists to forbid.
            //
            // WHAT IS AND IS NOT INSIDE. Inside: the take, the generation, the re-install. OUTSIDE:
            // `seams.afterRestoreTake` (its harnesses perform whole-sound replacements of their own and
            // would deadlock against a held lock) and the whole TAIL. ADR-0068 now defers latency
            // notifications until the complete drain commits and no enclosing command owns this
            // lock. Keeping the tail outside this acquisition also preserves State test 27's
            // independent parameter-notification/host-lock regression (round 21).
            const bool canOwnVisit = ! writingRestore && bulkApplyScopeDepth == 0;
            const juce::ScopedValueSetter<bool> restoreWrites (writingRestore, true);
            std::unique_ptr<const RestoreDecode> r;
            juce::uint32 soundToken = 0;
            std::uint32_t visit = 0;
            const auto takeAndReinstall = [this, &r, &soundToken, &visit, canOwnVisit]
            {
                r.reset (pendingRestore.take());
                if (r == nullptr) return;   // only this thread takes, but the answer is exact either way

                if (bulkApplyScopeDepth != 0)
                {
                    bulkInterrupted = true;
                    interruptedBulkRestore.reset();
                }

                if (canOwnVisit && internal.engineConfigGeneration() == r->generation)
                    visit = issueApplyVisit();
                else
                    desiredApplyVisit = 0;

                // The generation FIRST. It tags every tree write the tail makes, so the
                // oversampling this adoption republishes lands only if no newer host restore has
                // published since (InternalState::publishEngineConfig); and it stamps the
                // snapshot published below, which is how a host-side save learns that the
                // program it describes is this restore's or later.
                adoptedGeneration = r->generation;
                internal.noteAdoptedGeneration (adoptedGeneration);
                const juce::ScopedValueSetter<bool> adopting (adoptingRestore, true);
                soundToken = reinstallRestoredSound (*r);
                if (! canOwnVisit) soundToken = 0;
            };
            if (mayBlock)
            {
                const juce::ScopedLock oneAtATime (soundReplacement);
                takeAndReinstall();
            }
            else
            {
                const juce::ScopedTryLock oneAtATime (soundReplacement);
                if (! oneAtATime.isLocked()) return;   // nothing consumed; the restore is still whole
                takeAndReinstall();
            }

            if (r == nullptr) break;
            if (seams.afterRestoreTake) seams.afterRestoreTake();

            {
                const juce::ScopedValueSetter<bool> adopting (adoptingRestore, true);
                adoptRestoreTail (*r, mayBlock);
            }
            publishProgram();
            finishApplyHostRestore (*r, soundToken, visit);
        }
    }
    while (! pendingRestore.empty());
}

// THE SOUND HALF OF AN ADOPTION (D-2 round 4, ADR-0036 §10; hoisted out of the tail in
// round 22, §27). The CALLER holds `soundReplacement` across this AND the
// `pendingRestore.take()` that produced `d` -- see `adoptPendingHostState` for why the two
// cannot be separated.
//
// SESSION COHERENCE. A restore handed over from a host thread applied its sound there -- at
// its install, after announcing (§25) -- and its metadata lands on the message thread. In
// between, that thread may have run an A/B switch, a Copy, an undo or a preset load that
// replaced the live parameters -- the message thread cannot see a restore whose decode has
// applied its sound but whose handoff is not in the cell yet, so it acts on the sound of a
// session it has not adopted. Without this, the tail would then stamp THIS restore's metadata
// over THAT action's sound: one saved session made of two. Re-installing the decode's own
// sound makes the adoption commit sound and metadata together, which is what "adopting a
// restore" has to mean.
//
// Both guards matter, and the first is the one round 5 sharpened (ADR-0036 §12).
// What must trigger a re-install is another STATE SET having been installed since
// the decode -- an A/B apply, an undo/redo, a preset load -- because then the live
// sound is some other session's and this restore's metadata would sit over it.
// What must NOT trigger one is the user having EDITED the restored sound: the
// parameters are the restored session's, with a newer mutation in them, and
// re-installing would erase that edit. `soundSetGen` counts only the wholesale
// replacements, so it separates the two; keying this on `soundParamGen`, which
// every knob turn bumps, is what erased pending sound edits in round 4. When
// nothing has been replaced the re-install is skipped, so an ordinary restore also
// costs no redundant burst of setValueNotifyingHost, as before.
// And the engine-config word's generation identifies the LATEST restore that has
// ANNOUNCED: when a newer one has, this older restore's adoption must not resurrect
// its own sound (ADR-0036 §8's rule, applied to the sound). An inline restore
// (generation 0) applied its sound on this thread with nothing able to run in
// between, so it never needs this -- which is why `setStateInformation`'s inline arm
// calls the tail directly and never calls this at all.
//
// WHY THE TERM IS SOUND (§25, round 18). A host thread's restore announces BEFORE it
// installs, and installing takes this same lock. So, evaluated here with the lock held:
// "the word still carries my generation" means no newer restore has announced, hence
// none has installed any sound, hence none can before this thread releases the lock --
// the re-install below can never overwrite a newer session. "The word carries a newer
// generation" means a newer restore is authoritative; its own adoption settles the
// sound, and this one must not touch it. Until round 18 the install came first, so the
// first reading could be true while the newer sound was already live, and the guard
// re-installed a superseded session over it. Round 17's lock had made that deterministic.
// THE GUARD AND THE WRITE UNDER ONE LOCK (§24, round 17): `soundSetGen` is moved by
// every install, so checking it and then writing outside the lock decides on a state
// that can be gone before the first parameter moves. The lock is recursive, so
// `applySoundTree` re-entering it below is free.
//
// WHAT ROUND 21 GOT WRONG HERE, corrected in round 22 by reading the tree rather than
// reasoning about it. Round 21 gated this acquisition for the timer doors and justified
// SKIPPING the re-install on a failed try with: "exactly one site is ever held by another
// thread: `applySoundTree` from `installRestoredSound` ... an off-thread save answers from
// `programMailbox` and takes no lock at all". The second half is FALSE. An off-message-thread
// `getStateInformation` reaches `writeState`, and `writeState`'s live capture is
// `copyStateWithRawValues`, which has taken `soundReplacement` since round 18 (§25). That
// holder ANNOUNCES NOTHING, so the inference the skip rested on -- "the contender has already
// published a higher generation, therefore the guard below would be false after the wait too"
// -- does not hold against it: the guard can be TRUE, the re-install genuinely owed, and the
// try still fail. Skipping it then published metadata over another session's sound. The fix is
// not to re-read the guard but to stop CONSUMING the restore before the re-install is possible;
// this function no longer decides anything about blocking, and its caller owns the acquisition.
juce::uint32 AnamorphAudioProcessor::reinstallRestoredSound (const RestoreDecode& d)
{
    if (d.generation == 0 || internal.engineConfigGeneration() != d.generation || ! d.soundParams.isValid())
        return 0;

    if (soundSetGen.load (std::memory_order_relaxed) != d.soundSetGen) // 0 (no owner provable) never matches
        return applySoundTree (d.soundParams);
    return d.soundSetGen;
}

// The restore TAIL: everything a restore changes that is not the sound. Message
// thread only, by construction -- inline when setStateInformation ran here, else
// from adoptPendingHostState(). Its order is the order the pre-D-2 restore ran:
// the Settings tree, the A/B slot set, the undo history, the preset metadata, the
// committed baseline.
void AnamorphAudioProcessor::adoptRestoreTail (const RestoreDecode& d, bool mayBlock)
{
    // The host-hidden Settings. A changed Oversampling fires InternalState's callback
    // -> requestLatencyUpdate(), delivered after the restore scope commits (ADR-0068);
    // prepareToPlay re-asserts
    // it anyway. (The engine-config word was already published on the restoring
    // thread when that was not this one; the tree write republishes it with this
    // restore's generation, which is idempotent -- or yields, if a newer restore has
    // published since. The tree's value then trails that newer restore's by at most
    // one timer period, until its own tail lands.) A restore that came through the
    // cell carries its generation, and a Setting the user edited AFTER it arrived is
    // the newer arrival and stands (D-2 round 3); an inline restore is the newest
    // arrival by definition and writes every field.
    if (d.generation != 0) internal.adoptResolved (d.internalResolved, d.generation);
    else                   internal.applyResolved (d.internalResolved);

    // The slot set as a WHOLE -- both slots, the active index and the per-slot
    // Level-Match memory -- from the one decode, so no half of it can come from a
    // different project than the other half (the rule readSlot states per slot,
    // applied to the set). The Level-Match memory is the one member of the set that is
    // never serialized -- a runtime record, kept by the engine, of what the matcher had
    // published when each slot was last left -- so there is nothing to overlay it with and
    // every restore forgets it (ER-STATE-20, round 16; State test 31): keeping it let the
    // PREVIOUS project's figure survive into this session's first switch. Forgotten, each
    // slot restores 0 dB, not current -- the fresh-instance record (ADR-0007, Amendment of
    // 2026-09-25, A/B provenance).
    abActive = d.abActive;
    for (int i = 0; i < anamorph::kNumAbSlots; ++i)
        abSlot[i] = d.abSlot[i];
    engine.forgetAbMatchMemory();

    // Fresh session: clear undo history.
    ++restoredUndoHistory;
    abUndo[0] = {}; abUndo[1] = {};

    // Adopt the remembered preset name + baseline so the dirty-star is reproduced
    // (#6); fall back to a clean baseline at the restored state when absent.
    //
    // ABSENT and EMPTY are different answers, and only the decode can tell them apart -- the
    // same distinction `haveBaseline` already draws for the sibling field. `presetName` is
    // absent only in a session that predates it (< 0.6): there the label is the one a fresh
    // manager carries, and it has to be that CONSTANT rather than presets.currentName(), which
    // is whatever the PREVIOUS project left on this instance (hosts reuse one processor across
    // setStateInformation calls -- the same rule readSlot follows for the A/B slots above).
    // A present-but-EMPTY presetName is a real value meaning "this state has no preset"; since
    // 0.9.2 a session saved while sitting on a nameless A/B slot stores exactly that, so it is
    // adopted verbatim and must never be turned back into a name.
    const auto adoptedName = d.haveName ? d.restoredName : anamorph::PresetManager::defaultName();
    presets.setMeta (adoptedName, baselineOfRestore (d), d.restoredSelection);

    syncCommitted (mayBlock);
}

// THE CLEAN BASELINE A RESTORE ADOPTS (D-2 round 15, ADR-0036 §22). One function, so the
// prediction `viewOfRestore` publishes and the value `adoptRestoreTail` writes into the
// manager are the same answer by construction rather than by two sites agreeing.
//
// A session that recorded a baseline gets that baseline, verbatim. ABSENT and EMPTY are not
// the same thing -- only the decode can tell them apart, the same distinction `haveName`
// draws for the sibling field -- but they resolve alike here: neither means "modified" (an
// empty string is unequal to every possible sound, so it would pin the star on for ever) and
// neither may mean "whatever happens to be live when the message thread gets round to
// adopting". Both mean "this session recorded no baseline", and the answer is the sound THIS
// RESTORE INSTALLED, taken from the restore's own bytes at decode time.
//
// That last clause is the round-15 fix. It used to be a live read of the parameter atomics --
// `adoptRestoredState`'s `sigAtLoad = soundSig()`, and `setMeta`'s empty-baseline fallback --
// performed at ADOPTION time, which is an unbounded window later than the restore for a host
// thread's restore. Every sound edit made in that window was absorbed into the baseline, so
// the preset indicator reported the user's own edits as clean. It is the same defect round 9
// removed from the save baseline (§17) and round 10 from the preset-load baseline (§18,
// KI-029), in the third and last place the pattern occurs, and `soundSignatureAfterLoading`
// is the primitive round 10 built for exactly this.
juce::String AnamorphAudioProcessor::baselineOfRestore (const RestoreDecode& d)
{
    return (d.haveBaseline && d.restoredBaseline.isNotEmpty()) ? d.restoredBaseline
                                                               : d.restoredSoundSig;
}

// What the message thread WILL own once it adopts `d`, computed on the restoring
// thread so a save issued there before the adoption describes the sound it just
// applied. Each field follows the rule adoptRestoreTail applies: the name's
// absent-vs-empty distinction, and the baseline through the one resolver above. A
// slot with no usable payload stays INVALID and is resolved at save time, as
// abEnsureInit resolves it on the message thread.
std::unique_ptr<const AnamorphAudioProcessor::ProgramSnapshot>
AnamorphAudioProcessor::viewOfRestore (const RestoreDecode& d)
{
    auto v = std::make_unique<ProgramSnapshot>();
    v->presetName      = d.haveName ? d.restoredName : anamorph::PresetManager::defaultName();
    v->presetBaseline  = baselineOfRestore (d);
    v->presetSelection = d.restoredSelection;
    // The restore's own resolved Settings. Since round 12 this is NOT the whole answer for a
    // save taken before the adoption: a field the message thread edits after this restore
    // ARRIVES is the newer arrival and the adoption will keep it, so `getStateInformation`
    // overlays those fields from the published snapshot (ADR-0036 §21). `settingsEditGen` is
    // left at zero here and is never read from this view -- the generations that matter are
    // the message thread's, and they travel in the snapshot, not in this prediction.
    v->internalState   = d.internalResolved;   // built by the resolver, never edited again
    v->abActive        = d.abActive;
    for (int i = 0; i < anamorph::kNumAbSlots; ++i)
        v->abSlot[i] = d.abSlot[i];
    return v;
}

void AnamorphAudioProcessor::writeState (const ProgramSnapshot& s, const juce::ValueTree& settings, juce::MemoryBlock& destData)
{
    juce::ValueTree root ("AnamorphRoot");
    root.setProperty ("presetName", s.presetName, nullptr);       // remembered across sessions (F2)
    root.setProperty ("presetBaseline", s.presetBaseline, nullptr); // so the dirty-star survives reload (#6)
    // Which preset row the indicator points at, so reopening a project puts the tick back
    // where it was even when a user preset shares a factory preset's NAME (ADR-0024
    // amendment). Three additive strings, always written; all-empty means "no identity",
    // which is exactly what a pre-0.9.2 session restores as. METADATA ONLY: the sound comes
    // from the APVTS child below and is restored identically whether or not these resolve.
    // Nothing here is written into a user preset FILE -- that format is untouched.
    writeSelection (root, s.presetSelection, "presetSource", "presetFactoryId", "presetUserFile");
    // ONE capture of the live sound per save (D-2 round 18, ADR-0036 §25). The root's parameters
    // and any lazily-seeded A/B slot below used to be captured separately, each under its own
    // lock scope, so a replacement completing between the two left one blob describing two
    // sounds. Copied for each append, because appending re-parents a tree.
    const auto live = copyStateWithRawValues();        // APVTS state + exact "raw" values per PARAM
    root.appendChild (live.createCopy(), nullptr);
    // A fresh copy, because appending re-parents a tree and the snapshot's must stay
    // free for the next save.
    root.appendChild (settings.createCopy(), nullptr); // host-hidden Settings / view state

    // A slot the snapshot carries as INVALID is "lazily initialised from current"
    // (SERIALIZATION_REGISTRY.md, `AB` child): the live parameters plus the
    // snapshot's own preset metadata -- what abEnsureInit() seeds on the message
    // thread, resolved here at save time exactly as it resolves there, from the ONE
    // capture above.
    auto resolved = [&] (int i) -> StateSet
    {
        if (s.abSlot[i].isValid()) return s.abSlot[i];
        return { live.createCopy(), s.presetName, s.presetBaseline, s.presetSelection };
    };
    const StateSet slotA = resolved (0), slotB = resolved (1);

    juce::ValueTree ab ("AB");
    ab.setProperty ("active", s.abActive, nullptr);
    // Each slot carries its params AND its preset name + baseline (#6) + its indicator identity.
    ab.setProperty ("slotAParams", anamorph::toXmlStringWithSafeNumbers (slotA.params), nullptr);
    ab.setProperty ("slotAName",   slotA.name, nullptr);
    ab.setProperty ("slotABase",   slotA.baseline, nullptr);
    writeSelection (ab, slotA.selection, "slotASource", "slotAFactoryId", "slotAUserFile");
    ab.setProperty ("slotBParams", anamorph::toXmlStringWithSafeNumbers (slotB.params), nullptr);
    ab.setProperty ("slotBName",   slotB.name, nullptr);
    ab.setProperty ("slotBBase",   slotB.baseline, nullptr);
    writeSelection (ab, slotB.selection, "slotBSource", "slotBFactoryId", "slotBUserFile");
    root.appendChild (ab, nullptr);

    if (auto xml = anamorph::createXmlWithSafeNumbers (root))
        copyXmlToBinary (*xml, destData);
}

void AnamorphAudioProcessor::getStateInformation (juce::MemoryBlock& destData)
{
    if (onMessageThreadOrNoMessageManager())
    {
        // The owner's own state: a pending host restore lands first, the slots are
        // seeded as they always were, and the bytes are the ones this thread has
        // always written.
        adoptPendingHostState();
        abEnsureInit();
        const auto owned = ownedProgram();
        writeState (owned, owned.internalState, destData);
        return;
    }

    // See `offThreadStateCalls`: the host must not have another off-message-thread
    // state call in flight. Counted, asserted in debug, never blocking.
    const OffThreadStateCall serialized { *this };

    // Any other thread: the latest snapshot the message thread published, taken
    // into this side's own view -- unless a restore THIS side handed over is not
    // described by it yet, in which case the program to describe is that restore's,
    // from the view built when it was decoded, not the one the message thread still
    // owns. ONE comparison, between two values this side alone holds: the generation
    // the snapshot in hand carries (part of the immutable object, so it cannot be
    // about a different snapshot than the one taken) and this side's own last restore
    // generation. Reading generations separately from the take, as this once did,
    // let an adoption that completed between the two pair the OLD snapshot with a
    // "nothing pending" answer -- the restored sound with the previous program.
    if (auto* fresh = programMailbox.take())
        hostProgramView.reset (fresh);
    if (seams.afterHostSaveTake) seams.afterHostSaveTake();

    const bool covered = hostProgramView != nullptr
                      && (juce::int32) (hostProgramView->generation - hostRestoreGen) >= 0;
    const ProgramSnapshot* view = covered ? hostProgramView.get() : hostRestoreView.get();
    if (view == nullptr)
    {
        // Unreachable: the constructor publishes before any host call can arrive and
        // only this side ever takes. Refusing to write a block at all would hand the
        // host nothing to restore, so describe the fresh-instance program instead.
        jassertfalse;
        ProgramSnapshot fresh;
        fresh.presetName      = anamorph::PresetManager::defaultName();
        fresh.presetBaseline  = anamorph::PresetManager::soundSignatureFor (apvts);
        fresh.presetSelection = { anamorph::PresetManager::Selection::Kind::factory, "default", {} };
        fresh.internalState   = anamorph::InternalState::resolveRestore (juce::ValueTree ("ANAMORPH_INTERNAL"));
        writeState (fresh, fresh.internalState, destData);
        return;
    }

    // THE SETTINGS ARE DECIDED PER FIELD, NOT WITH THE SESSION (D-2 round 12, ADR-0036 §21).
    // `covered` above answers ONE whole-object question -- has the message thread adopted my
    // restore yet -- and rejecting the snapshot is right for every field that IS the session:
    // in this window the message thread still holds the OUTGOING project's preset name,
    // baseline, selection and A/B slots while the live parameters already hold the restored
    // sound, so writing them would rebuild exactly the mixed state §5 and State test 42 forbid.
    //
    // The Settings do not follow that rule. Since round 3 they are per-field, arrival-ordered
    // state (§9): a field edited at or after this restore ARRIVED is the newer arrival and the
    // adoption will KEEP it. `hostRestoreView` cannot know that -- it is built at decode time,
    // before the edit exists, and its Settings model `applyResolved` (write every field) while
    // the adoption that will actually run is `adoptResolved`. So a save here used to describe
    // the restore's session with Settings the plug-in was never going to hold, and a Setting
    // the user had already changed vanished from the project.
    //
    // The missing information crosses the way every other message-thread fact crosses: inside
    // the immutable snapshot, as the per-field generations published WITH the tree they
    // describe. Both are read from the one object in hand, so a publication landing between
    // two reads cannot pair a tree with someone else's generations -- the same rule round 2
    // established for the object-wide generation. The merge itself is `resolvedWithEdits`,
    // which applies `adoptResolved`'s own predicate to values instead of in place: the two
    // walk the same table in the same order and share `editIsNewerThan`, so they cannot
    // disagree about WHICH value wins. They are still two loops rather than one, so what
    // pins them together is a test, not the type system -- State test 59's two-restore legs
    // adopt after the save and require the tree to equal what the save described.
    //
    // A snapshot published BEFORE the restore arrived carries only generations below it, so
    // nothing is overlaid and the restore's own Settings stand -- which is the right answer
    // for a save that never observed the edit, and is what keeps §18's stated ordering
    // boundary intact rather than adding a second one.
    const juce::ValueTree settings = covered || hostProgramView == nullptr
                                       ? view->internalState
                                       : anamorph::InternalState::resolvedWithEdits (
                                             view->internalState, hostProgramView->internalState,
                                             hostProgramView->settingsEditGen, hostRestoreGen);
    writeState (*view, settings, destData);
}

// Read the blob and apply its SOUND; everything else it carries lands in `out`.
// Returns false when the input is not a restore at all, in which case nothing --
// not one parameter, not the Settings, not the A/B slots -- was touched.
bool AnamorphAudioProcessor::decodeRestore (const void* data, int sizeInBytes, RestoreDecode& d)
{
    // ADR-0056: bounded before the parser reads it. A refusal is the SAME event as an unparsable
    // chunk -- the `return false` below -- so nothing downstream learns a new outcome.
    if (! hostChunkIsAdmissible (data, sizeInBytes)) return false;

    auto xml = getXmlFromBinary (data, sizeInBytes);
    if (xml == nullptr) return false;

    auto root = juce::ValueTree::fromXml (*xml);
    if (root.hasType ("AnamorphRoot"))
    {
        auto params = root.getChildWithName (apvtsStateType);
        if (! params.isValid())
        {
            // An `AnamorphRoot` with no `ANAMORPH` child restores NO SOUND -- and
            // everything below this point is metadata that describes a sound. Adopting
            // it would relabel the sound the user currently has with the incoming
            // session's preset name, indicator tick and dirty baseline, and hand it the
            // incoming Settings, while not one parameter moved. That is the same
            // "metadata describing a session that was never loaded" the foreign-root
            // branch at the bottom of this function returns to avoid, and the registry
            // states the rule for both: input we do not recognise never becomes state
            // (SERIALIZATION_REGISTRY.md, "A chunk of neither recognised shape is not a
            // restore at all"). A root missing its only sound-bearing child is that
            // case wearing a recognised tag.
            //
            // Every session this plug-in has ever written carries the child --
            // getStateInformation appends it unconditionally -- so no valid session
            // reaches here and none changes behaviour. What reaches here is a
            // truncated, hand-edited or forward-version blob.
            return false;
        }

        // THE DECODE NO LONGER INSTALLS (D-2 round 18, ADR-0036 §25). It records the sound
        // tree; `installRestoredSound` installs it, and the caller decides WHEN -- on a host
        // thread, only after the restore has ANNOUNCED its generation, so that no restore's
        // sound is ever live before the adoption guard can see that it exists.
        d.soundParams  = params;
        // ...and THIS restore's clean baseline, for a session that carries none of its own
        // (§22). From the tree, not from the parameters: a live read here would describe
        // whatever the seam above -- or a real replacement landing in the same window -- had
        // just installed, and on the message thread it would also absorb an automation write.
        d.restoredSoundSig = anamorph::PresetManager::soundSignatureAfterRestoring (apvts, params);   // §22; the session-shaped predictor (ADR-0037)

        // The host-hidden Settings / view state (Oversampling, UI Scale, Persistence,
        // Tooltips, Animations, Show Meters), RESOLVED here and written by the message
        // thread. Pre-0.8.4 sessions have no ANAMORPH_INTERNAL child (these were APVTS
        // params back then) -- resolve from the saved APVTS state so the user's choices
        // survive upgrade.
        if (auto internalState = root.getChildWithName ("ANAMORPH_INTERNAL"); internalState.isValid())
            d.internalResolved = anamorph::InternalState::resolveRestore (internalState);
        else
            d.internalResolved = anamorph::InternalState::resolveLegacy (params);

        d.restoredName = root.getProperty ("presetName").toString();
        d.haveName     = root.hasProperty ("presetName");
        // Absent (pre-0.9.2), empty or unrecognised all decode to `unknown`, i.e. the name
        // fallback this build already used. Metadata only -- the parameters above are already
        // restored at this point and are not touched by anything below.
        d.restoredSelection = readSelection (root, "presetSource", "presetFactoryId", "presetUserFile");
        if (root.hasProperty ("presetBaseline"))
        {
            d.restoredBaseline = root.getProperty ("presetBaseline").toString();
            d.haveBaseline = true;
        }

        auto ab = root.getChildWithName ("AB");
        if (ab.isValid())
        {
            // Clamp on restore: a hand-edited / corrupted / forward-version blob can carry an
            // out-of-range "active"; abSlot[]/abUndo[] are size-2, so an unclamped index would be
            // an out-of-bounds access (anamorph::kNumAbSlots). Valid states (0/1) are unchanged.
            d.abActive = anamorph::clampAbSlotIndex ((int) ab.getProperty ("active", 0));
            auto readSlot = [this, &ab, expectedType = apvtsStateType]
                            (StateSet& dst,
                                   const char* pk, const char* nk, const char* bk,
                                   const char* sk, const char* fk, const char* uk,
                                   const char* legacyKey)
            {
                // Start from the DEFAULT slot and overlay only what this AB node actually
                // carries. abSlot[] are processor members that a host may restore into
                // repeatedly on ONE live instance, so every absent field has to mean its
                // default rather than "whatever the previous session left here" -- and that
                // has to hold for the slot as a WHOLE, not field by field. Resetting first is
                // what keeps the two halves of a slot from coming out of two different
                // projects: a blob whose AB node exists but carries no params payload for this
                // slot (hand-edited, truncated, or the payload present but unparsable) would
                // otherwise keep the previous restore's SOUND while its name, baseline and
                // identity were reset around it.
                //
                // The default for the params is not an empty tree but "lazily initialised from
                // current" (SERIALIZATION_REGISTRY.md, `AB` child), and an INVALID tree is
                // already how this processor spells that: StateSet::isValid() is
                // params.isValid(), and abEnsureInit() re-seeds an invalid slot from
                // currentStateSet() before anything can read it. So the slot comes back seeded
                // from the state that was just restored -- sound and metadata from one project.
                //
                dst = {};
                // (The slot's remembered Level-Match gain resets with it, in adoptRestoreTail,
                // for the whole set at once -- round 16, ER-STATE-20.)
                //
                // Accept a parsed payload only when it is an APVTS tree of the
                // live type ("ANAMORPH"). A parsable-but-foreign-typed payload
                // is corrupt state exactly like an unparsable one -- and worse
                // if admitted: applying that slot would replaceState() the
                // foreign type into the live APVTS (JUCE has no type check
                // either), after which every later save writes a foreign-typed
                // params child that a fresh instance's restore (which looks up
                // getChildWithName(apvtsStateType)) silently skips --
                // delayed, silent loss of all 36 parameters. Wrong type ->
                // the slot stays invalid and abEnsureInit re-seeds it, the
                // same recovery the unparsable case already gets.
                auto adoptIfAnamorph = [&] (const juce::String& slotPayload)
                {
                    // ADR-0056: this payload is its OWN document, so it gets its own boundary --
                    // the outer session's depth says nothing about what is inside this attribute.
                    // A refusal leaves the slot invalid, which is where an unparsable or
                    // foreign-typed payload already lands.
                    if (! slotPayloadIsAdmissible (slotPayload)) return;

                    if (auto x = juce::parseXML (slotPayload))
                        if (auto t = juce::ValueTree::fromXml (*x); t.hasType (expectedType))
                            dst.params = t;
                };
                if (ab.hasProperty (pk))
                    adoptIfAnamorph (ab.getProperty (pk).toString());
                else if (ab.hasProperty (legacyKey)) // pre-0.6.4 slots: params only
                    adoptIfAnamorph (ab.getProperty (legacyKey).toString());

                // The metadata reads sit OUTSIDE the params branch on purpose: that is
                // what makes the rule hold for the pre-0.6.4 shape too, which carries
                // params ALONE -- otherwise the previous session's preset name and dirty
                // baseline stay attached to freshly restored parameters. All of these
                // defaults are the ones SERIALIZATION_REGISTRY.md already records.
                //
                // A round-11 review asked whether a REJECTED payload leaves this metadata
                // attached to the reseeded sound. It does not, and the reason is worth
                // stating so the question is not reopened: StateSet::isValid() is
                // params.isValid(), so a rejected payload leaves the slot invalid, and
                // abEnsureInit() then assigns `slot = currentStateSet()` -- the WHOLE
                // struct, metadata included, not just the params. Every reader of
                // abSlot[] (abSwitchTo, abCopyToOther, getStateInformation) calls
                // abEnsureInit first, so the values written here are unreachable in that
                // case. Measured: gating these three reads on dst.params.isValid()
                // changes no test outcome. State test 27 pins the contract.
                dst.selection = readSelection (ab, sk, fk, uk);
                dst.name      = ab.getProperty (nk).toString();
                dst.baseline  = ab.getProperty (bk).toString();

                // A SLOT THAT RECORDED NO BASELINE GETS ONE HERE, FROM ITS OWN BYTES (ADR-0037).
                // Only a pre-0.6.4 slot -- params alone under the legacy key -- or a blob whose
                // `slotABase` was emptied by hand arrives without one, and until this round the
                // gap travelled into the model: `setMeta` resolved it by reading the LIVE
                // parameters when the slot was switched into -- the last live-read baseline in
                // the program state after rounds 9, 10 and 15 removed the other three (ADR-0036
                // §17, §18, §22). The answer is the one the ROOT already gets for the same
                // situation (`baselineOfRestore`): the signature of the sound these bytes
                // install, decided on the decoding thread, so what leaves this lambda is
                // indistinguishable from a slot a modern save wrote. An INVALID slot keeps its
                // empty baseline: abEnsureInit() re-seeds it whole from currentStateSet(),
                // metadata included, before anything can read it.
                if (dst.params.isValid() && dst.baseline.isEmpty())
                    dst.baseline = anamorph::PresetManager::soundSignatureAfterRestoring (apvts, dst.params);
            };
            readSlot (d.abSlot[0], "slotAParams", "slotAName", "slotABase",
                      "slotASource", "slotAFactoryId", "slotAUserFile", "slotA");
            readSlot (d.abSlot[1], "slotBParams", "slotBName", "slotBBase",
                      "slotBSource", "slotBFactoryId", "slotBUserFile", "slotB");
        }
        else
        {
            // No `AB` node: the whole block above is skipped, so nothing had reset
            // the slots or the active index. `AB` is optional (registry: every field
            // in it is "Required: No"), and a root without one is exactly the
            // "absent" case readSlot's rule is written for -- it just cannot reach
            // it from in there. Same answer, applied to the slot set as a whole: the
            // decode's own defaults are the documented ones (`active` -> 0, both slots
            // -> invalid, i.e. "lazily initialised from current" -- SERIALIZATION_
            // REGISTRY.md's `AB` table), and adoptRestoreTail resets the Level-Match
            // memory with them. On a REUSED instance (hosts restore into one live
            // processor repeatedly) the pre-round-12 code left `abSlot[]` and
            // `abActive` holding the PREVIOUS project's values here, so the next A/B
            // switch recalled the previous project's sound underneath the restored
            // one. Measured before the reset existed: after a 0.2 restore, switching
            // to B played the previous project's B (raw width 0.10 against a restored
            // 0.75), and with the previous project left active on B the first switch
            // read its A (0.90) and its `active` index survived too --
            // `--legacy-ab-probe`. A FRESH instance was not exempt: the constructor
            // seeds both slots eagerly, so without the reset they kept the open/Default
            // snapshot instead of the restored session (State test 26 leg 3).
            // Invalidating rather than seeding is what makes this correct at this
            // point in the restore: abEnsureInit() re-seeds from currentStateSet() at
            // first use, which is after the restore has finished.
        }
    }
    else if (xml->hasTagName (apvtsStateType)) // backward-compat (0.2)
    {
        auto legacy = juce::ValueTree::fromXml (*xml);
        d.soundParams  = legacy;                    // installed by the caller, after the announcement (§25)
        d.restoredSoundSig = anamorph::PresetManager::soundSignatureAfterRestoring (apvts, legacy);   // §22, ADR-0037

        // A 0.2 session is older than 0.8.4, so it can only carry the host-hidden Settings the
        // way pre-0.8.4 sessions do: as APVTS params, or not at all. Same resolver the AnamorphRoot
        // branch uses for that vintage -- and needed for the same reason readSlot resets the A/B
        // slots first: `internal` is a processor member a host restores into repeatedly on ONE
        // live instance, so without this the previous project's Oversampling, UI Scale,
        // Persistence, Meters, Tooltips and Animations stay in force underneath a 0.2 sound.
        // resolveLegacy resolves all six unconditionally, so absent ones reset to default
        // rather than being inherited.
        d.internalResolved = anamorph::InternalState::resolveLegacy (legacy);

        // ...and the A/B slots need the same treatment for the same reason, which
        // fixing `internal` does NOT also fix: they are a separate pair of processor
        // members, and a 0.2 session predates the A/B feature, so it can carry no
        // slot data to overwrite them with. Without this the previous project's A
        // and B sounds stayed loaded underneath a 0.2 restore and came back on the
        // next slot switch. The decode's defaults ARE that reset (see the no-`AB`
        // branch above).
    }
    else
    {
        // Neither shape: a foreign or forward-version chunk. NOTHING above ran -- not one
        // parameter, not the Settings, not the A/B slots -- so the sound in force is still the
        // one the user had, and nothing below may claim otherwise. Everything after this point
        // ADOPTS: it clears the undo history for the "new session" and writes the restored
        // preset name, identity and baseline into the manager. Running that with nothing
        // restored relabels the live sound (with no `presetName` to read it would resolve to
        // defaultName()), drops the identity to `unknown` so the drop-down ticks whatever
        // shares the label, and re-baselines the dirty-star -- metadata describing a session
        // that was never loaded.
        //
        // Returning is the same answer the guard at the top of this function already gives an
        // unparsable blob, which is the same situation one layer down: input we do not
        // recognise is not a restore.
        return false;
    }

    return true;
}

// THE SOUND HALF OF A RESTORE, as its own step (D-2 round 18, ADR-0036 §25). The token this
// install is handed is recorded from the call itself, never read back from the counter
// afterwards (§13): a wholesale replacement landing between the two would otherwise be
// recorded as this restore's own. The seam is where a test lands exactly that -- and, since
// this round, where it can hold a restore between its install and its handoff.
void AnamorphAudioProcessor::installRestoredSound (RestoreDecode& d)
{
    d.soundSetGen = applySoundTree (d.soundParams);
    if (seams.afterRestoreSoundApplied) seams.afterRestoreSoundApplied();
}

bool AnamorphAudioProcessor::enterApplyHostRestore() noexcept
{
    auto current = applyHostMarker.load (std::memory_order_acquire);
    bool overlapping = false;
    for (;;)
    {
        // Latch an observed overlap even if the original entry exits during this CAS.
        overlapping = overlapping || (current & applyHostActive) != 0;
        const auto next = current | (overlapping ? applyHostPoison : applyHostActive);
        if (applyHostMarker.compare_exchange_weak (current, next, std::memory_order_acq_rel))
            return ! overlapping;
    }
}

std::uint64_t AnamorphAudioProcessor::announceApplyHostRestore() noexcept
{
    auto current = applyHostMarker.load (std::memory_order_acquire);
    for (;;)
    {
        const auto serial = current >> applyHostSerialShift;
        const auto next = serial == maxApplyHostSerial
            ? current | applyHostPoison
            : ((serial + 1) << applyHostSerialShift) | (current & applyHostFlags) | applyHostUnresolved;
        if (applyHostMarker.compare_exchange_weak (current, next, std::memory_order_acq_rel))
            return serial == maxApplyHostSerial ? 0 : serial + 1;
    }
}

void AnamorphAudioProcessor::finishApplyHostRestore (const RestoreDecode& d, juce::uint32 soundToken,
                                                    std::uint32_t visit) noexcept
{
    auto current = applyHostMarker.load (std::memory_order_acquire);
    const auto ownsTail = [&d] (std::uint64_t marker)
    {
        return d.applyHostSerial != 0 && (marker >> applyHostSerialShift) == d.applyHostSerial
            && (marker & applyHostUnresolved) != 0;
    };
    if (internal.engineConfigGeneration() == d.generation && ownsTail (current))
    {
        if (desiredApplyVisit == visit && soundToken != 0
            && soundSetGen.load (std::memory_order_relaxed) == soundToken)
        {
            if (seams.beforeRestoreMatchPublication) seams.beforeRestoreMatchPublication();
            if (! engine.publishRestoreMatchAuthority (d.matchInstallVersion, visit, d.abActive)
                && desiredApplyVisit == visit)
                desiredApplyVisit = 0;
        }
        else if (desiredApplyVisit == visit)
            desiredApplyVisit = 0;

        // The descriptor is released before opening Apply. A new restore changes the
        // serial and defeats this clear, even if it has not installed its sound yet.
        do
        {
            if (applyHostMarker.compare_exchange_weak (current, current & ~applyHostUnresolved,
                                                       std::memory_order_acq_rel))
                return;
        }
        while (ownsTail (current));
    }
    if (desiredApplyVisit == visit)
        desiredApplyVisit = 0;
}

void AnamorphAudioProcessor::setStateInformation (const void* data, int sizeInBytes)
{
    if (onMessageThreadOrNoMessageManager())
    {
        // Includes the initial drain: its notification must not reenter before
        // this newer inline restore has installed and committed its own program.
        const ScopedRestoreApplication application { *this };
        // The owner's thread. The pending restore is adopted BEFORE this one is decoded
        // (D-2 round 4): the decode applies the new session's SOUND as it runs, and an
        // adoption that followed it would publish the older session's metadata while the
        // newer session's parameters were already live -- one snapshot describing two
        // sessions. Draining first, the older restore is adopted whole against its own
        // sound, and the new session's sound and metadata then land together. A blob
        // that turns out not to be a restore still changes nothing of its own; the drain
        // it triggered is an adoption this thread owed anyway and the 20 Hz timer would
        // have run a moment later.
        adoptPendingHostState();

        RestoreDecode d;
        if (! decodeRestore (data, sizeInBytes, d))
            return;

        // An open bulk scope still owns its original DSP completion. A first inline
        // interruption may prove a fresh visit later, at the outer command's boundary.
        const bool inBulk = bulkApplyScopeDepth != 0;
        const bool remember = inBulk && ! bulkInterrupted && ! writingRestore;
        if (inBulk)
        {
            bulkInterrupted = true;
            interruptedBulkRestore.reset();
        }
        const auto hostMarker = applyHostMarker.load (std::memory_order_acquire);
        const bool canOwnVisit = ! writingRestore && ! inBulk;
        const juce::ScopedValueSetter<bool> restoreWrites (writingRestore, true);
        const auto visit = canOwnVisit ? issueApplyVisit() : (desiredApplyVisit = 0);
        d.matchInstallVersion = engine.beginRestoreMatchInstall();
        installRestoredSound (d);   // generation 0: the newest arrival by definition, no announcement needed

        {
            const juce::ScopedValueSetter<bool> adopting (adoptingRestore, true);
            adoptRestoreTail (d);
        }
        publishProgram();
        if (canOwnVisit && desiredApplyVisit == visit && d.soundSetGen != 0
            && soundSetGen.load (std::memory_order_relaxed) == d.soundSetGen)
        {
            if (! engine.publishRestoreMatchAuthority (d.matchInstallVersion, visit, d.abActive)
                && desiredApplyVisit == visit)
                desiredApplyVisit = 0;
        }
        else if (desiredApplyVisit == visit)
            desiredApplyVisit = 0;
        if (remember)
            rememberInterruptedBulkRestore (d.matchInstallVersion, d.soundSetGen, hostMarker);
    }
    else
    {
        const ScopedApplyHostRestore authority { *this };
        if (! authority.entered) return; // unsupported overlap: poison before an undecoded entry can race

        // See `offThreadStateCalls`: the host must not have another off-message-thread
        // state call in flight. Counted, asserted in debug, never blocking.
        const OffThreadStateCall serialized { *this };
        if (seams.atApplyHostRestoreEntry) seams.atApplyHostRestoreEntry();

        RestoreDecode d;
        if (! decodeRestore (data, sizeInBytes, d))
            return;

        // Another thread (the macOS AU autosave shape, pluginval's AU background-
        // thread state test, an out-of-spec VST3 host). Three things happen HERE,
        // synchronously and IN THIS ORDER, because a prepareToPlay that follows on this
        // same thread -- the ordinary setState-then-activate order -- reads the first
        // two, and because the message thread's adoption guard reads the first:
        //
        //   1. ANNOUNCE. This restore's generation -- this side's own count, monotonic --
        //      is published in the engine-config word together with the restored
        //      oversampling (a CAS: it lands only if no newer restore has). From this
        //      instant the restore is AUTHORITATIVE (ADR-0036 §25): every older restore is
        //      obsolete, and the adoption guard, which asks "does the word still carry MY
        //      generation?", can see that a newer one exists.
        //   2. INSTALL the sound, under the replacement lock.
        //   3. HAND OVER the decoded tail to the message thread as one immutable value,
        //      keeping this side's own view of it for a save that arrives first.
        //
        // ANNOUNCE-BEFORE-INSTALL IS THE ROUND-18 FIX. Until then the order was install,
        // then announce, and the adoption of an OLDER restore still pending evaluated its
        // guard inside that window: the word carried the older generation (the newer had
        // not announced), the replacement counter had moved (the newer had installed), so
        // the older restore RE-INSTALLED its own sound over the newer one -- a superseded
        // session resurrected until the newer restore's own adoption, up to one 20 Hz
        // period later; and round 17's lock made the timing deterministic, waking the
        // older adoption exactly at the newer install's release. With the announcement
        // first, "the word still carries my generation", read under the lock, means no
        // newer restore has installed or can install before the lock is released.
        //
        // Consequence, stated: the oversampling word now flips a few microseconds BEFORE
        // the parameters land instead of after -- neither order was ever atomic with the
        // sound, both windows are the install's own duration, and only the old one could
        // also carry a wrong-direction re-install.
        // 0 means "inline" to every consumer of a generation (the guard, the per-field edit
        // predicate, the word's constructor publication), so the counter never hands it to a
        // host restore: at wrap it steps over 0. Unreachable in practice (2^32 restores on one
        // instance); one branch closes the cliff.
        d.applyHostSerial = announceApplyHostRestore();
        d.matchInstallVersion = engine.beginRestoreMatchInstall();
        if (++hostRestoreGen == 0) ++hostRestoreGen;
        const auto generation = hostRestoreGen;
        d.generation = generation;
        [[maybe_unused]] const bool announced = internal.announceRestore (d.internalResolved, generation);   // 1. announce
        jassert (announced);   // refused only if a HIGHER generation stands: two host state calls in flight (§11)
        installRestoredSound (d);                                         // 2. install
        hostRestoreView = viewOfRestore (d);                              // 3. hand over (below)

        auto* handoff = new RestoreDecode (d);
        handoff->generation = generation;
        if (seams.beforeRestorePut) seams.beforeRestorePut();
        pendingRestore.put (handoff);   // frees an older restore the message thread never took
    }

    // Re-derive the reported latency from the state that ACTUALLY ended up live.
    //
    // Unconditional on purpose: a restore is exactly the moment the reported
    // latency has to match the live state, and correctness here must not depend
    // on which of the paths above happened to notify. Before D-2 this also covered
    // a poisoned latency-bearing value that `apvts.replaceState` had adopted
    // clamped and `reassertParameters` then repaired without notifying anyone
    // (measured: restoring drive value="inf" left the host told 4 samples while the
    // repaired state predicts 0, on the SECOND restore -- the first was correct by
    // the var-type coincidence recorded for ER-STATE-07); the text repair now runs
    // before replaceState, so that path no longer exists, and this stays as the
    // restore's own re-report. Off the message thread it is a request the 20 Hz
    // timer serves (D-1), reading the engine-config word published above.
    requestLatencyUpdate();
}

// The message-thread counterpart of restoring metadata from a session.
// A save is not undoable. Only a successful write changes the reference
// shared by this file's history. Do this before publishing the program
// and before onSaved can flush an unpolled edit from committed.
void AnamorphAudioProcessor::presetMetaChanged (const anamorph::PresetManager::MetaChange& change)
{
    const auto& saved = presets.selection();
    if (change.kind == anamorph::PresetManager::MetaChange::saved
        && saved.kind == anamorph::PresetManager::Selection::Kind::userFile)
    {
        // Use the signature of the captured tree, never a live parameter or disk read.
        const auto baseline = presets.baseline();
        const auto refresh = [&] (StateSet& state)
        {
            if (state.selection.kind != saved.kind) return;
            const auto& path = state.selection.file.getFullPathName();
            if (path != saved.file.getFullPathName() && path != change.requested
                && (change.original.isEmpty() || path != change.original)) return;

            // Carry the actual row forward. A later replacement may arrive
            // via a third spelling, with no record of the first one on disk.
            if (path != saved.file.getFullPathName())
            {
                if (state.name == state.selection.file.getFileNameWithoutExtension())
                    state.name = presets.currentName();
                state.selection = saved;
            }
            state.baseline = baseline;
        };

        refresh (committed);
        for (auto& slot : abSlot) refresh (slot);
        for (auto& history : abUndo)
            for (auto* steps : { &history.undo, &history.redo })
                for (auto& step : *steps)
                {
                    // Gesture endpoints carry metadata even without a params tree.
                    refresh (step.before);
                    refresh (step.after);
                }
    }
    publishProgram();
}

// ----------------------------------------------------------------------------
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter()
{
    return new AnamorphAudioProcessor();
}

// Compare only what applying the two snapshots would restore. A tree can
// have legacy text, repaired fields or a different shared Bypass value.
// The rounded dirty signature also omits slot-local values such as ADV.
bool AnamorphAudioProcessor::sameCopyState (const StateSet& a, const StateSet& b) const
{
    if (a.name != b.name || a.baseline != b.baseline || a.selection != b.selection)
        return false;

    // JUCE File equality can ignore case. The stored user path is exact.
    if (a.selection.kind == anamorph::PresetManager::Selection::Kind::userFile
        && a.selection.file.getFullPathName() != b.selection.file.getFullPathName())
        return false;

    for (auto* parameter : getParameters())
    {
        const auto* rp = dynamic_cast<const juce::RangedAudioParameter*> (parameter);
        if (rp == nullptr || isViewParam (rp->paramID)) continue;
        const auto bits = [rp] (const StateSet& slot)
        {
            const auto node = slot.params.getChildWithProperty ("id", rp->paramID);
            return std::bit_cast<std::uint32_t> (anamorph::sessionNormalisedValue (*rp, node).normalised);
        };
        if (bits (a) != bits (b)) return false;
    }
    return true;
}
