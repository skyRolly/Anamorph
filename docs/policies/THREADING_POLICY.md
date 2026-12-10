# THREADING_POLICY.md

**Priority: 2.** System Policy — derived from the implemented threading model
(`docs/architecture/THREAD_MODEL.md`).

Accepted ADR-0067 keeps snapshot loads `seq_cst` and binds immutable declared defaults:
non-finite raw numbers become finite before DSP conversions, without writing parameters.
Accepted ADR-0068 completes restore application before host latency callbacks. Its
message-thread-only depth adds no thread, mutex or cross-thread publication mechanism.

## Threads

Audio · Message/GUI · OpenGL render (macOS/Windows only) · (no worker threads).

## Allowed communication paths (only these)

| Direction | Mechanism | Rule |
|---|---|---|
| GUI → Audio (automatable params) | APVTS `std::atomic<float>*` | Read once per block into `EngineParameters`, with the default `seq_cst` loads, BETWEEN the engine's two acquire takes of the request word (`setParametersFrom` / `primeParametersFrom`), and never reused across two engine calls — ADR-0057 preconditions 2 and 5 (below). |
| GUI → Audio (host-hidden) | `InternalState` ValueTree + the engine-config word | Only Oversampling crosses to audio. The processor parameter snapshot reads the low byte of `engineConfig` using acquire `oversampleIndexForSnapshot()`. A snapshot that sees restored configuration also observes the earlier install-fence revocation. Other index reads use the relaxed `oversampleIndex()`. Its writers — the message thread from the tree, a host-thread restore (D-2) — publish through one compare-exchange tagged with the generation of the arrival, and a publication lands only if no higher generation stands: the latest restore wins, an older restore's completion never overwrites it (ADR-0036 §8). A Settings edit is an arrival too: it publishes under the generation of the latest restore that had arrived, lands over it, and its field survives that restore's adoption (ADR-0036 §9). The same generation decides whether an adoption re-installs its own restore's SOUND (ADR-0036 §10), which a separate relaxed counter (`soundSetGen`, wholesale sound replacements only) narrows to the case that needs it, so a user's sound edit made while a restore is pending survives its adoption (§12). That counter is read as the value the allocating `fetch_add` RETURNS, never read back afterwards, so a replacement overlapping a restore's decode cannot be recorded as the restore's own (§13). |
| Audio / host state thread → GUI (automatable param VALUES) | the same APVTS `std::atomic<float>` the row above uses, written from the other end | **The direction this table used to describe only in one direction.** Host automation reaches `setValueNotifyingHost` on the **audio** thread through the format wrapper (the KI-027 note below records the same fact for the latency path), and `setStateInformation` reaches the APVTS on the **host state** thread, so a value the GUI reads can change under it between any two reads. No new mechanism and no new hazard class — the atomics were always written from both ends; what the table lacked was a row saying so. The GUI's rule is ADR-0047: any place that plans from a value and proves ownership against it takes **one** reading and derives both, so there is no pair of reads for a foreign write to fall between. Measured before that rule: 92 laundered splits in 1200 drags against a moving lane (`AnamorphStateTests --split-snapshot-probe`). |
| GUI → Audio (momentary solo) | `std::atomic<int> soloPreviewMask` | −1 = use the param; relaxed. |
| GUI → Audio (meter reset) | `std::atomic<int> resetReq` | `exchange` consumed on the audio thread. |
| GUI to Audio (forced duck, A/B switch, A/B Forget, bulk completion and destination authority) | `std::atomic<std::uint64_t> duckRequest` | One request word carries the legacy DSP requests and completion plus a processor visit and selected-slot descriptor. Writers use only read-modify-writes. Bulk completion uses a release CAS after the last parameter store. Lifecycle cancellation and ready descriptors also use release ordering. `setParametersFrom` and `prepareFrom` bracket the fresh snapshot with two acquire exchanges. The engine owns the audio-side slot records and custody. |
| GUI → Audio (engine-API match injection) | `std::atomic<float> matchInject` | Relaxed store / `exchange`; an engine API the processor no longer calls. |
| Audio → GUI (scope) | `ScopeBuffer` fixed atomic stereo/tag ring, release/acquire publication and per-frame validation (Accepted ADR-0070) | One audio producer. GUI reads run on the message thread or the existing JUCE OpenGL component-paint path while holding its message-manager lock; those GUI accesses are serialized. A copy accepts exactly the selected committed positions or rejects once on reuse. Rejected scratch never reaches painting, FFT or silence/freshness counters. |
| Audio to GUI (meters and correlation) | Published `std::atomic<float>` (relaxed) | Audio writes in `publish()` and GUI reads via getters. Serialized prepare and host-reset paths also publish their respective resets. |
| Audio to GUI (Level Match) | One lock-free `std::atomic<std::uint64_t>` | Release publication of gain bits, recovery restriction and committed visit. Apply reads one coherent value with acquire ordering, then acquires the restore fence. A closed fence or a sampled visit below its floor masks the visit and preserves the other fields. Audio commits newly staged authority only after its final buffer and restore fence checks. |
| Audio → GUI (sound-param change generation) | `std::atomic<uint32> soundParamGen` (relaxed) | A monotonic staleness hint, **not** payload sync: bumped on any sound-param value change (the per-parameter listener, on whichever thread changes the value) and on host restore; the GUI compares it to skip rebuilding its 24 Hz signature caches. Carries no payload — the values themselves cross via the APVTS atomics above — so relaxed is sufficient (no ordering/publication role). |
| Audio/host → Message (latency re-report request, D-1) | `std::atomic<int> latencyUpdateRequest` — **release** store, **acquire** `exchange` — plus the engine's `latency2/4/8` (relaxed `std::atomic<int>`) | An ordering-critical pair (the second of the four protocols listed under *Atomic usage rules*): the flag PUBLISHES the parameter, oversampling or (round 15) prepare write that raised it, and a processor-owned 20 Hz timer delivers `setLatencySamples` on the message thread. Raised by `requestLatencyUpdate()` from any non-message thread — the APVTS listener under host automation, `setStateInformation`'s tail, an off-message-thread `prepareToPlay` — and served synchronously on the message thread only after ADR-0068 safe-delivery admission: no restore application, enclosing state command or pending restore. Otherwise the existing flag remains pending; a recursively pumped timer must defer too. |
| Audio → GUI (view-param / InternalState generations, Wave 2 / H15) | `std::atomic<uint32> viewParamGen`; `InternalState::gen` (relaxed) | The identical staleness-hint pattern, extended so the editor's 60 Hz micro-anim poll re-arms on counter loads instead of hashing every animated widget per frame: `viewParamGen` is bumped by a dedicated no-gesture listener on the view params (Bypass), `InternalState::gen` by its property-change callback (Settings values, incl. session restore). No payload, no ordering role. |
| Host state thread → Message (a restore's metadata tail, D-2 / ADR-0036) | `ExchangeCell<RestoreDecode> pendingRestore` — one `std::atomic<T*>`, `exchange` with **acq_rel** on both sides | An off-message-thread `setStateInformation` first ANNOUNCES its generation in the engine-config word (a CAS, tagged with this restore's generation — from that instant the restore is authoritative and every older one obsolete, ADR-0036 §25), then installs the sound (the APVTS, JUCE-locked, under the whole-sound replacement lock), on the caller's thread, then publishes the DECODED metadata tail as one immutable object carrying that generation; the message thread adopts it (`adoptPendingHostState`) from the processor's 20 Hz timer and at the top of every entry point that mutates program state, draining to a FIXED POINT so a restore that arrives during an adoption is adopted in the same pass and the caller never goes on to edit a session already superseded (ADR-0036 §15). Ownership transfers with the exchange — whichever side's exchange returns the pointer frees it — so at most one object exists and nothing is freed while reachable elsewhere. The decode carries the parameter tree it installed, so the adoption commits the restore's SOUND and metadata together and a message-thread action taken in the handoff window cannot be left half-applied under the new session's identity (ADR-0036 §10). On the message thread the tail is adopted inline, after the pending one is drained; nothing is deferred. |
| Message → Host state thread (the program snapshot, D-2 / ADR-0036) | `ExchangeCell<ProgramSnapshot> programMailbox` (same cell); the snapshot carries the generation of the last restore the message thread had adopted when it published | The message thread republishes an immutable snapshot of the program state it owns after every mutation (`PresetManager::onMetaChanged`, `InternalState::onChanged`, the A/B paths); an off-message-thread `getStateInformation` takes the latest into its own view and serializes from it plus the JUCE-locked `copyState()`. While the newest snapshot it holds carries a generation older than its own last restore, it serializes from the view it built from that restore, so a save after a restore on the same host thread describes the sound it applied — and because the generation is part of the snapshot, the decision is about the object in hand, never about a generation read at another moment (round 2, review finding 1). |

## Forbidden cross-thread access

- No painting, allocation, locking, or IO on the audio thread.
- No unsynchronized non-atomic shared-state access across threads. Use the listed
  atomic/publication protocols; GUI-owned view caches shared between message callbacks
  and JUCE component painting require the existing message-manager serialization.
  No GUI lock may be acquired on the audio path.
- No second producer on `ScopeBuffer`. GUI consumers are serialized: message-thread
  callbacks, or the existing JUCE component paint under its message-manager lock on
  macOS/Windows. Accepted ADR-0070 explicitly amends the former message-thread-only
  scope rule for this path; it does not authorize arbitrary background readers or
  unsynchronized access to GUI scratch/cache state. Assert that serialization at
  consumer entry. Ring reads are stateless const peeks; each consumer keeps its own
  scratch and last accepted window. No reader ownership/state reaches the producer.
- PDC/latency must be recomputed on the **message thread** via the `const`, race-free
  `predictLatency` — never by mutating audio-thread state from the message thread.
  **KI-027 (filed 2026-08-31, RESOLVED 2026-09-01 under decision D-1, approved by the maintainer):**
  under VST3 host automation of Drive/Algorithm the APVTS listener delivers `parameterChanged` on
  the **audio** thread, and it used to call `setLatencySamples` from there. It now calls
  `requestLatencyUpdate()`, which delivers synchronously only when the caller IS the message
  thread and otherwise stores one atomic request that a processor-owned 20 Hz timer serves on the
  message thread — so the rule above holds by construction rather than by assumption
  (`docs/architecture/LATENCY_MODEL.md`; State tests 22 and 27).
  **Round 15 (2026-09-02, ER-STATE-19) routed `prepareToPlay` through the same request:** a host
  that activates the plug-in off the message thread (JUCE's Linux VST3 wrapper before — or
  without — a host `IRunLoop`; FL Studio's Patcher; an AU `Initialize` off main, which is how
  pluginval, the macOS release gate, calls it) used to deliver
  from that thread concurrently with the timer; now the message thread is the only writer, and the
  engine's `latency2/4/8` are relaxed atomics whose ordering rides on the flag. State test 30;
  `AnamorphStateTests --reprepare-race-probe` under ThreadSanitizer.

## Host state calls: a covered path (D-2 / ADR-0036)

Host-driven `getStateInformation`/`setStateInformation` may arrive on **any** thread: on VST3 the
pinned SDK annotates both calls `[UI-thread]` (JUCE debug-asserts it for `setState`), on the **macOS
AU** no spec forbids off-main-thread `SaveState`/`RestoreState` (host autosave is the real-world
case, and pluginval's AU background-thread state test produces exactly that window), and JUCE's
Linux VST3 wrapper services the plug-in's messages from its own thread until the host registers an
`IRunLoop`. Since D-2 the rule is: **every piece of program metadata this plug-in owns — the preset
name, identity and dirty baseline, the A/B slot set, the undo history, the committed baseline and
gesture bookkeeping, and `InternalState`'s Settings tree — is message-thread state; only the message
thread writes it, only the message thread reads it directly, and a host thread reaches it through
the two exchange cells in the table above.** The audio thread's inputs are unchanged: the APVTS
parameter atomics, `InternalState`'s oversampling atomic and `soloPreviewMask`, published exactly as
before. RISK-007 is closed; `AnamorphStateTests --state-thread-probe`, `--state-prepare-race-probe`
and `--d2-stress-probe` under ThreadSanitizer, in the `tsan` CI lane, keep it closed.

`prepareToPlay` is unchanged by D-2: the tables cover the paths it creates, not the thread it
arrives on. Its engine body relies on the format contract that no `processBlock` runs concurrently,
which every wrapper guarantees; its latency report does not depend on the thread at all (round 15,
ER-STATE-19). It reads the oversampling atomic, which an off-message-thread restore stores
synchronously before it returns — the ordinary setState-then-activate order therefore primes the
engine from the restored Setting from the first sample, as it did before D-2.

The adoption never runs inside a JUCE listener callback. `AudioProcessorParameter::Listener`
callbacks (`parameterValueChanged`, `parameterGestureChanged`) are delivered under the parameter's
`listenerLock`, and adopting a restore takes the APVTS lock (`syncCommitted` → `copyState`) — the
reverse of the order a host-thread `replaceState` takes the two (the APVTS lock, then `listenerLock`
through `setValueNotifyingHost`). That cycle is a real deadlock between a host-thread restore and a
gesture start on the message thread; `--d2-stress-probe` reported it as a lock-order inversion when
the first cut drained in the gesture callback, and the rule is now: **nothing that takes the APVTS
lock runs from a parameter listener callback.** A restore landing mid-gesture is adopted by the next
poll, which zeroes the gesture count exactly as an inline restore always has.

**Restore authority is the announcement, and it precedes the install (D-2 round 18, ADR-0036 §25).**
A host thread's restore announces its generation in the engine-config word BEFORE it installs its
sound, and installing takes the replacement lock below. So the adoption guard, evaluated under that
lock, reads "the word still carries my generation" as "no newer restore has installed, nor can
before I release" — and an obsolete restore can never re-install its sound over a newer one. Until
round 18 the order was install-then-announce, and the guard re-installed a superseded session inside
the window; the round-17 lock had made that timing deterministic. Stated exactly: no obsolete
restore's replacement can COMPLETE after a newer restore's install has begun — both lock orders are
safe, because a newer install queues behind an older re-install already in flight and is then the
last writer. The announcement is its own operation (`InternalState::announceRestore`): it lands
whether or not the restore carries a usable Settings tree, its return is asserted, and the host
counter steps over zero at wrap. The ownership is unchanged: `hostRestoreGen` is the host state
thread's alone, the word is written through one CAS by either side and read with acquire by the
guard, `soundSetGen` is bumped and read under the lock. The gap between the announcement and the
parameters landing is bounded by one replacement including its per-parameter host notifications
(`replaceState` notifies the host through `setNewState`), not by microseconds.

**Durable readers take the replacement lock too (round 18).** `copyStateWithRawValues` — behind
every session save on either thread and behind every A/B slot, undo step and committed baseline —
takes `soundReplacement` around the copy and its `raw` stamping, because a preset-shaped
replacement (a per-parameter loop with no `replaceState`) could otherwise be captured mid-loop into
a project file (measured: 3 preset parameters, 30 of the outgoing session). The session-shaped
replacements were already reader-atomic up to round-trip noise — `replaceState` moves every
parameter under the APVTS lock that `copyState` shares. A host save therefore waits for a
message-thread replacement to finish: the relationship JUCE's own `replaceState` (APVTS lock held
while it notifies the host) and `copyState` already have, not a new hazard class. The audio thread
never takes it. `writeState` captures the live sound ONCE per save and copies it into the root and
any lazily-seeded slot, so one blob can no longer describe two sounds through separate captures.
`PresetManager::saveUser`'s `copyState` and the transient readers (`soundSignature`, `isDirty`) stay
unsynchronised — the first can meet only a session-shaped install, the others are recomputed every
poll. **The listener rule widens with it**: "nothing that takes `soundReplacement` may run from a
parameter listener callback" now binds every caller of `currentStateSet` — the A/B paths, undo/redo,
the undo poll, `syncCommitted` — because `ParameterAttachment::parameterValueChanged` runs on the
message thread under the parameter's `listenerLock`, and a widget callback reaching
`currentStateSet` from there would take the locks in the reverse of a host install's order. None is
reached from a listener today; none may be in future.

**ROUND 21 (2026-09-15) — THAT LAST SENTENCE WAS FALSE, and the way it was false is the part worth
keeping.** "None is reached from a listener today" was checked against this plug-in's own listener
callbacks, which are lock-free, and it is true of them. It is NOT true of the dynamic extent a
listener callback creates. `AudioProcessorParameter` holds the parameter's `listenerLock` across
the whole listener walk INCLUDING `finalListener`, which is the host wrapper's seat; a host that
pumps its message loop from there runs the plug-in's TIMERS inside that extent — and the editor's
24 Hz timer polls, and the poll reached `currentStateSet`. So `soundReplacement` was being taken
from inside a parameter listener callback after all, by a path no grep for "listener" finds, and it
could WAIT there for a host thread's `applySoundTree` that was itself waiting for that same
`listenerLock`. Review finding `src/PluginProcessor.cpp:R1204`; measured at ~4.4 s in State test 94
legs F and G against the pre-fix code.

**The rule is therefore restated with the clause that was missing, and the code now enforces it:**
nothing that takes `soundReplacement` may run from a parameter listener callback **or from any
timer, message-loop callback or other work a host can pump from inside one — unless it takes the
lock without waiting.** The two timer entry points (`AnamorphAudioProcessor::timerCallback` and
`pollUndoCoalesceFromTimer`) use `ScopedTryLock` and give the tick up rather than block; the
user-action doors, which a host cannot reach from inside a dispatch, keep their blocking
acquisition. ADR-0036 §26 carries the decision and the three acquisitions it covers. The general
lesson for future edits: a rule of the form "nothing reaches X from a listener" has to be checked
against what a HOST may run inside the callback, not only against what this code calls there.

**ROUND 26 (2026-09-15) — AND THE CLAUSE ABOUT USER-ACTION DOORS WAS FALSE IN ITS TURN.** Round 21
wrote *"the user-action doors, which a host cannot reach from inside a dispatch, keep their blocking
acquisition."* A host reaches them exactly as it reaches the timers: it pumps its message loop from
the listener callback and the pump delivers a queued UI event. Round 25 then put the blocking poll
at the user transaction's outermost `1 -> 0` boundary — a boundary the pump can reach, because the
event it delivers is the click that opens **and closes** the transaction. Review finding
`src/PluginProcessor.cpp:R651`; measured at 412.4 ms in State test 100 leg B against the pre-fix
code, with a non-announcing holder of `soundReplacement` parked and the message thread sitting in
`endChangeGesture` holding a parameter's `listenerLock`.

**The rule, restated once more and now without the exemption:** nothing that takes
`soundReplacement` may WAIT for it from a parameter listener callback or from anything a host can
pump from inside one — and *which door it is* does not enter into it. `flushDeferredCommands`
(ADR-0036 §29) takes the lock with a `ScopedTryLock` and refuses without consuming anything; both
polls retry it. **The remaining blocking acquisitions are a known open item, not a cleared one:**
`undo()`, `redo()`, the A/B paths and the preset loads still block when reached directly by a pumped
click with no transaction running, and RISK-009 records that as OPEN. The general lesson, now twice
learned: a rule of the form *"nothing reaches X from a listener"* must be checked against what a
HOST may run inside the callback — and an exemption of the form *"…except this class of caller"*
must be checked the same way, because the pump does not know the classes.

**ROUND 27 (2026-09-15) — AND THE RULE FINALLY HAS A PREDICATE.** Round 21's "checked against what
a host may run inside the callback" was, for six rounds, a review instruction: nothing in the tree
could ASK whether execution was inside a listener's dynamic extent, so every application of the rule
was an argument about reachability rather than a test. Round 21 also established why the obvious
implementation fails — a depth kept around this plug-in's own listener body *"reads zero at exactly
the moment it would need to read one"*, because JUCE calls the `finalListener` LAST and the
`finalListener` is what relays to the host, which is where the pump is.

`src/ParameterDispatch.h` (ADR-0036 §30) puts the bracket on the CALL instead. The three
`AudioProcessorParameter` entry points are non-virtual, so a caller is the only place that can
bracket them; `anamorph::param`'s four wrappers raise a `thread_local` depth across each, and
`scripts/check-dispatch.py` fails the build on a raw member call anywhere in `src/`. The one write
the lint cannot see — JUCE's own attachment — is bracketed by `AttachmentWitness`'s existing
straddle and regression-tested by State test 101 leg J.

**The rule as it now stands, and what enforces each half:**

| clause | enforced by |
|---|---|
| nothing that can WAIT for `soundReplacement` may run from the deferred-command flush while this thread is inside a parameter dispatch | `anamorph::param::insideDispatch()` in `flushDeferredCommands`; State test 101 legs A–J, mutation M120 (411.9 ms against 0.1 ms) |
| every parameter dispatch this plug-in starts raises the depth | `scripts/check-dispatch.py`, with a self-test in both directions |
| a JUCE attachment's own write raises it too | `AttachmentWitness`'s before/after straddle; State test 101 leg J |
| a refusal consumes nothing and is retried | unchanged from §26/§29 — both polls call the flush |

**ROUND 28 (2026-09-16) — AND THE PREDICATE IS NOT THE ANSWER, BECAUSE THERE IS NO PREDICATE TO
HAVE.** Round 27's paragraph above ended with the direct-command door open and the reason given as a
product decision. The owner made that decision, and establishing what the decision could *be* came
first: the plug-in **cannot observe a host-started dispatch at all**. A host's parameter write enters
through the same non-virtual `setValueNotifyingHost`; the `Listener` signatures carry only an index
and a value; the flag JUCE itself uses is a file-static `thread_local` inside the wrapper translation
unit; no plug-in callback brackets the host's, because `finalListener` is called LAST and returns;
and `juce::MessageManager` publishes no dispatch depth. `insideDispatch()` is therefore correct and
permanently incomplete, and no amount of care makes it complete.

So the rule gains a clause that does not depend on knowing: **a state-replacing command never WAITS
for `soundReplacement` — it takes it with a try at its own boundary and holds it for the whole body,
or it is queued.** `src/StateCommandGate.h` (ADR-0036 §31) is the one door, and
`deferWhileUserTransactionActive` is deleted rather than kept beside it. The ten commands that go
through it are `undo`, `redo`, `abSwitchTo`, `abToggle`, `abCopyToOther` and `PresetManager`'s
`load` / `loadAdopted` / `loadFile` / `step` / `saveUser`; `applyAutoGain` and `pollUndoCoalesce`
joined them in round 28 because their own drains were blocking acquisitions by the same route.
The Apply action now uses a try-only admission. It uses the nonblocking replacement
lock and one coherent Match sample, then validates a settled host marker with one
strong CAS. A refusal leaves pending commands and restores unconsumed. An admitted
Apply keeps the sampled gain for the same program. Genuine inline replacement stops
the old suffix and preserves native End balance. The scoped processor, parameter,
phase, visit and dispatch depth identify the old callback for Undo bookkeeping so
supported deeper edits keep their own ownership. A successful outer bulk
command can submit a fresh visit after an intact inline restore only when
sound, slot and metadata custody remain proven at its final callback
boundary. This message-owner validation is separate from the single DSP
completion. The preset load guard carries its own issued visit through the
callback and can retire that visit on an unsettled exit. See ADR-0057.

| clause (round 28) | enforced by |
|---|---|
| no state-replacing command waits for `soundReplacement`, whoever started the dispatch | `StateCommandGate`'s `tryEnter` at the command boundary, held across the body; State test 103 legs A–K |
| the drain a command needs is taken with the NON-BLOCKING arm and OUTSIDE that lock | `StateCommandHooks::drainToFixedPoint`; the command is refused if the cell is not empty, so §15's fixed point still holds |
| a refused command is queued on round 25's FIFO, never dropped and never reordered | State test 103 legs I and J; `deferredCommandCount()` |
| the queue's retry door is unconditional, editor or no editor | `AnamorphAudioProcessor::timerCallback` now calls `flushDeferredCommands()` — round 27's claim that it already did was not true of the source |
| a nested command does not re-drain under the held lock | `StateCommandHooks::nesting`; the round-21 inversion State test 27 measures is the reason |

**Still OPEN, and now for a reason outside this project.** What is left of RISK-009 contains no
Anamorph lock on the waiting side: `juce::AudioProcessorValueTreeState` is itself a 10 Hz `Timer`
whose `timerCallback` blocks on `valueTreeChanging` on the message thread, from a callback a host's
pump delivers like any other message. Against a host thread inside `replaceState` that is the same
cycle, and nothing in `src/` is on either edge of the wait. RISK-009 records it.

**GIVING THE TICK UP IS NOT FREE, AND ROUND 22 PAID THE DIFFERENCE (ADR-0036 §27).** "Take the lock
without waiting" answers the deadlock and says nothing about what the caller has already CONSUMED by
the time it tries. The restore drain had taken the decode out of `pendingRestore` before its try, so
a failed acquisition skipped the sound re-install on a restore that no longer existed anywhere —
`ExchangeCell` has no put-back — and published that restore's metadata over another session's sound,
permanently. §26's own safety argument for skipping ("exactly one site is ever held by another
thread… an off-thread save takes no lock at all") was false against the holder that matters: an
off-message-thread `getStateInformation` reaches `copyStateWithRawValues`, which takes this very lock
and announces no generation. **So the rule gains a second clause: a non-blocking acquisition must
cover everything the operation has to do atomically, and an operation that cannot complete must
consume nothing.** The drain's acquisition now spans the take AND the re-install, and a failed try
returns with the restore still whole in the cell.

**One whole-sound replacement at a time (D-2 round 17, ADR-0036 §24).** A replacement of the entire
live sound — a restore's install, an undo, a redo, an A/B apply, a preset load — is
`apvts.replaceState` (locked by JUCE) followed by a LOOP of per-parameter writes that is not. Two of
them running at once therefore left the parameter set holding values from both sessions until the
next adoption repaired it. `juce::CriticalSection AnamorphAudioProcessor::soundReplacement` now
excludes them; `PresetManager` takes the same object through a pointer the processor supplies, so the
preset loops and the session paths share ONE lock rather than two. Its ordering is fixed and
one-directional: **`soundReplacement` → the APVTS lock → `listenerLock` → the host's own callback**
(`performEdit` under VST3, `AUEventListenerNotify` under AU), taken in that order at every site.
Nothing takes it in the other direction — both parameter-listener callbacks
(`parameterValueChanged`, `parameterGestureChanged`) are lock-free by construction, which is the same
property the paragraph above relies on — so it adds no cycle to the one recorded there, and the rule
that paragraph states gains a second clause: **nothing that takes `soundReplacement` may run from a
parameter listener callback either.**

Two consequences of that edge are stated rather than left implicit. **The audio thread never takes
`soundReplacement`** — `processBlock` reads parameter atomics — so no realtime path can block on a
message-thread write loop. But the edge runs on through `listenerLock`, which the AUDIO thread does
take when a host automates a parameter on it, so a HOST STATE thread waiting on `soundReplacement`
can be waiting behind the audio thread; that is a wait on a non-realtime thread, which is what the
D-2 design already accepts for a host save's `copyState`. And the exclusion is between THREADS: the
lock is recursive because the adoption nests its re-install inside its own guard, so a re-entrant
replacement on one thread passes through it (ADR-0036 §24 records that residual).

One contract is load-bearing and is stated rather than assumed: **the host serializes its own state
calls** (never two at once). Rounds 4–6 verified it against every wrapper this repository builds at the
then-pinned JUCE 9.0.1, from primary evidence (ADR-0036 §11); every one of those wrapper files is
byte-identical at the 9.0.2 pin, so the evidence carries across unchanged (ADR-0054). At the 9.0.3 pin the
Standalone wrapper is still byte-identical; the VST3 wrapper loses one line (an ARA factory destructor
compiled out under `JucePlugin_Enable_ARA` 0) and the AU wrapper rewrites `SetBusCount`'s loop, which
Anamorph cannot reach — it overrides neither `canAddBus` nor `canRemoveBus`, so the property is not writable.
Neither change touches a state or threading entry point (ADR-0060). At 9.0.4 those built-format
wrappers remain byte-identical to 9.0.3 (ADR-0061). The framework rewrites MessageManagerLock
internals and makes message-thread identity checks atomic; Anamorph adds no lock, thread or
publication path, and APVTS still satisfies ADR-0057 precondition 2. **Round 8 re-verified the disposition mechanically against the current tree** — no Anamorph caller of
either state function, no `std::thread` / `juce::Thread` / `callAsync` / thread pool anywhere in
`src/` (the only schedulers are the editor's 24 Hz and the processor's 20 Hz message-thread timers),
the host-side members touched at exactly four sites inside the two off-thread branches, and the
tripwire constructed at exactly those branches — and found nothing that changes it.
**Rounds 6–7 enumerated the complete set of
callers, on both sides:** across the three formats, the only JUCE code that reaches
`get/setStateInformation` is the host-facing entry points themselves (VST3 `getState`/`setState`,
AU `SaveState`/`RestoreState`, the standalone's `savePluginState`/`reloadPluginState`) — **no JUCE
timer, async callback or background thread calls either one** — and **Anamorph never calls them at
all**: both names appear in `src/` only as their own definitions, so no timer, editor action, preset
path or engine callback can re-enter them. Every activation therefore comes from a host entry point,
and the question reduces entirely to whether the host issues two overlapping calls. **VST3: the SDK header itself pins both
halves to the host's UI thread** — `IComponent::setState` and `IComponent::getState` each carry
*"\note [UI-thread & (Initialized | Connected | Setup Done | Activated | Processing)]"*
(`format_types/VST3_SDK/pluginterfaces/vst/ivstcomponent.h`), and two calls pinned to one thread
cannot overlap, so there the ordering is contractual rather than conventional; JUCE additionally
asserts the thread for `setState`. **AU:** no clause pins them and the wrapper adds nothing —
`SaveState`/`RestoreState` pass straight through on the caller's thread, taking neither
`getCallbackLock()` nor a `MessageManagerLock` — so serialization is the host's practice. **Standalone:**
both on the message thread. **No wrapper serializes save against restore for the
plug-in — none can, the guarantee is the host's — so Anamorph relies on exactly what JUCE relies on
and nothing stronger. The support boundary, stated rather than implied: concurrent host state calls
are OUTSIDE supported operation** (on VST3 they are a spec violation outright), and the disposition
is ADR-0036 §11's D — not a defect to synchronise against, but a contract to state and detect. The two off-message-thread branches count themselves in
(`offThreadStateCalls`) and a debug build asserts if a second one overlaps: a tripwire that never
blocks and never changes a result, so a host that breaks the contract is found where it breaks it
rather than through a silent race. The host-side views of the two cells are read and replaced by the
single caller that contract implies — the same contract JUCE's `AudioProcessor` state API already
relies on.

## Atomic usage rules

- Published meter and correlation values use `memory_order_relaxed`.
- Level Match publishes one `std::atomic<std::uint64_t>` with a release store and
  reads it with an acquire load, as specified in the table above.
- `soundParamGen`: `memory_order_relaxed` — a generation / staleness counter only. It gates a
  message-thread cache rebuild and transfers no payload, so it is deliberately **not** an
  ordering/publication primitive (unlike the scope index below).
- Scope ring (Accepted ADR-0070, the first ordering-critical protocol): fixed
  16384 slots, each with a native lock-free atomic 64-bit stereo payload and tag.
  The single producer stores tag zero **release**, payload **release**, then
  absolute-position-plus-one tag **release** for each retained frame, and publishes
  the total **release once per block**. A reader acquires that total once, then
  acquires expected tag → payload → expected tag for each selected position.
  A mismatch rejects the entire attempt, without retry. All reusable payload
  accesses are atomic: index visibility alone still transfers no storage ownership.
  If a payload acquire observes a later overwrite, it orders the invalidation
  before the second tag read, which cannot return the older valid tag. Initial
  tag/count acquires exclude an earlier payload. See ADR-0070 for the full proof.
  A valid window contains exactly `[end-copied,end)`; `readLatestSince` derives
  both tail length and returned end from the same acquired publication. Valid
  empty and rejection are distinct. Rejected partial scratch is never consumed;
  GUI caches and activity/FFT counters commit only successful copies. The imager's
  wakeup tail is not a full-window success: a failed second read commits nothing.
  Stale valid windows are allowed; perpetual producer lapping can starve a reader.
  There is no reader reservation, audio wait/retry/allocation/RMW, or live reset
  of count/tags. Ring wrap is supported; 64-bit epoch rollover is outside the
  processor lifetime contract (>1.5 million years at 384 kHz). Compile guards
  reject non-IEC559 float32 or non-lock-free atomic64 targets without a fallback.
- `latencyUpdateRequest`: `release` on the store, `acquire` on the `exchange` — the second
  ordering-critical pair (D-1). The engine's `latency2/4/8` are `relaxed`: their ordering rides on
  that flag, and they carry no ordering of their own.
- The two D-2 cells (`pendingRestore`, `programMailbox`): `exchange` with `acq_rel` on both sides —
  the third ordering-critical pair. The exchange PUBLISHES the immutable object's contents to the
  side that takes it and TRANSFERS ownership in the same operation. The generations ride INSIDE
  the objects (a decode's, a snapshot's), so no separate atomic pair is read at a different moment
  than the object it is about. The one relaxed load is the empty-check fast path, which only decides
  whether to attempt the exchange.
- The request word (`AnamorphEngine::duckRequest`, ADR-0057, Accepted 2026-09-27): `completeBulkApply` a
  **release** CAS on the message thread, `takeRequestWord` an **acquire** `exchange (0)` on the audio
  thread / prepare path — the fourth ordering-critical pair. The completion PUBLISHES every parameter
  store of its bulk swap (an A/B switch, undo, redo, a preset load) to the take that reads it, and the
  engine starts the swap's forced duck only on a snapshot read between two such takes after it, so the
  forced bottom adopts the complete destination or nothing. Ordinary `requestDuck` and
  `requestAbSwitch` writes use relaxed RMWs. Forget and ready authority descriptors use release
  RMWs. The second take detects requests published during the snapshot read. A descriptor caught
  by this take cannot establish authority from that snapshot. The proof (ADR-0057, Claims 1-4) holds
  only under five preconditions, which are binding here:
  1. every parameter store of a bulk swap is sequenced before its completion, on the thread that
     publishes it (the swaps are synchronous message-thread commands: `BulkApply::complete()` after
     `abApplySlot` / `applyUndoEntry`, `onSoundApplied` after a preset's last write);
  2. every audio-thread read of a swap-carried value is an acquire or stronger — `toEngine`'s
     default `seq_cst` `load()`s; `check-realtime.py` rejects a relaxed or consume order there,
     because a relaxed read breaks Claim 2 on ARMv8 while every x86-64 test still passes — and every
     message-thread store of one is a release or stronger: JUCE's `ParameterAdapter` assigns its
     `std::atomic<float>` with the default `seq_cst`, and the processor's silent re-assert stores
     `seq_cst` too. No lint reaches JUCE's source, so a JUCE bump re-verifies it (`DEPENDENCY_POLICY.md`
     rule 2; made explicit by the pre-merge audit, 2026-09-27);
  3. every modification of the word is a read-modify-write, so every later modification is in a
     completion's release sequence;
  4. exactly one completion follows each request, after its last store, on every exit path an
     exception included (`BulkApply`'s destructor; PresetManager's `SoundAppliedGuard`);
  5. the snapshot is read between the two takes and never reused across two engine calls — the
     processor's entries (`setParametersFrom`, `prepareFrom`) take a callable reader and run the read
     themselves, so the order is structural; the engine API's `setParameters (np)` /
     `primeParameters (np)` make one take and trust `np` only when no swap was awaited before it, and
     their caller must have read `np` after the engine's previous call returned.
- The restore Match fence (`AnamorphEngine::matchInstallFence`) uses lock-free
  `acq_rel` changes on the restore and message-owner paths. Valid sound install
  starts by revoking the previous version. The winning tail opens only its exact
  version after releasing the corresponding mailbox descriptor. The processor
  snapshot path samples the fence with acquire loads before and after raw reads.
  Audio checks it again before publication. It carries Apply authority only.
  The existing mailbox protocol continues to determine DSP adoption.
- The engine-config word (`InternalState::engineConfig`): `compare_exchange` with `acq_rel` on
  the writers (a host-thread restore and the message thread's tree writes). The processor's
  snapshot reader acquires the word so it observes the earlier install-fence revocation before
  accepting restored Oversampling. Other index reads remain relaxed. The generation tag and CAS
  preserve latest-arrival precedence.
- The OpenGL context is attached only on macOS/Windows; all Linux/BSD rendering is on the
  message thread (`docs/architecture/design-decisions/ADR-0011`).

Evidence [Verified]:
- Source: src/dsp/ScopeBuffer.h (`pushImpl`, `copyAt`); src/dsp/LevelMeters.h:157-269; src/dsp/Correlation.h:62-202;
  src/PluginProcessor.cpp:204-227, 460; src/InternalState.h:175, 555-578
- D-2: src/PluginProcessor.h (the ownership boundary comment, `ExchangeCell`, the cells and
  generations); src/PluginProcessor.cpp (`adoptPendingHostState`, `setStateInformation`,
  `getStateInformation`); ADR-0036; State tests 37–41; the `tsan` job in
  `.github/workflows/build.yml`
- The request word (ADR-0057): src/dsp/AnamorphEngine.h (`duckRequest`'s layout, `completeBulkApply`,
  `setParametersFrom` / `primeParametersFrom` / `prepareFrom`, the handshake state);
  src/dsp/AnamorphEngine.cpp (`completeBulkApply`, `takeRequestWord`, `startTakenRequests`);
  src/PluginProcessor.h (`BulkApply`); src/PresetManager.cpp (`SoundAppliedGuard`);
  src/PluginParameters.cpp (`toEngine`, precondition 2); DSP Test 75, State tests 139 and 140

## Enforcement

A change to the thread model, a new shared-state path, or a new atomic ordering triggers the
**Architecture Review Gate** and an **AI Agent Hard Stop**. Changing this policy requires an ADR.

JUCE 9.0.5 source re-verification (Accepted ADR-0071, 2026-11-04): the VST3 changes
are Windows DPI/view scaling; built-format state/processing entry contracts are unchanged.
AU/Standalone wrapper files, APVTS storage and MessageManagerLock implementation are
byte-identical to 9.0.4. New shared GUI/native-window behavior still needs native acceptance.
