# THREAD_MODEL.md

Threads, their responsibilities, and the only legal data paths between them. Binding rules
are in `docs/policies/THREADING_POLICY.md` and `docs/policies/REALTIME_AUDIO_POLICY.md`.

## Threads

| Thread | Established | Responsibilities |
|---|---|---|
| **Audio** | host → `AnamorphAudioProcessor::processBlock` | DSP, parameter snapshot read, meter/scope/correlation *production*. Real-time: no allocation, lock, or IO. |
| **Message / GUI** | JUCE message loop; editor `juce::Timer` (24 Hz) + editor `meterVBlank` + per-visualizer `FrameClock` (display-rate vblank, capped ~120 Hz) | Painting, parameter writes (APVTS + InternalState), Undo coalesce, FFT, meter/scope *consumption*. |
| **OpenGL render** | `openGLContext.attachTo(*this)` — **macOS/Windows only** | JUCE component painting under its message-manager lock, then GPU compositing. `Vectorscope::paint` reads scope payload here too; as explicitly permitted by ADR-0070’s serialized GUI-reader rule. Absent on Linux/BSD. |
| **Worker / background** | none | No `std::thread`/`Thread`/`ThreadPool`. FFT runs on the GUI thread. |
| **Host state thread** (external) | host → `getStateInformation` / `setStateInformation` on a thread that is not the message thread: macOS AU `SaveState`/`RestoreState` (autosave), pluginval's AU background-thread state test, an out-of-spec VST3 host, JUCE's Linux VST3 wrapper before the host registers an `IRunLoop` | Announces its generation in the engine-config word (the oversampling atomic, ADR-0036 §25), THEN installs the sound (the APVTS, JUCE-locked, under the replacement lock), synchronously and in that order; exchanges the program metadata with the message thread through the two D-2 cells below. Owns nothing of the program state (ADR-0036). |
| **Host prepare thread** (external) | host → `prepareToPlay` off the message thread (JUCE Linux VST3 pre-`IRunLoop`, FL Studio's Patcher, an AU `Initialize` off main) | Engine prepare under the format contract that no `processBlock` runs concurrently; latency through the D-1 request (round 15). It runs `reset (ResetScope::everything)`, so beyond what the host-reset row below clears it ALSO clears the meters' latches (held peak, clip latches) and the published `matchGainDb` — except that a re-prepare at the SAME sample rate whose primed snapshot changes nothing the measurement reads keeps `matchGainDb` and re-arms only the Level-Match analysis (ADR-0007, Amendment of 2026-09-24, F13(2)). The two flags that decide it are written on this thread only: `primeMeasChanged` by the prime (`primeSnapshot`, reached from `prepareFrom`'s `primeParametersFrom` or the engine API's `primeParameters`, and written only for a snapshot the ADR-0057 handshake trusts) and `prepare`, and `keepMatchResult`, which is true only inside `prepare()`'s own `reset()` call (a host reset reads it false). No new cross-thread state. It leaves `prevPlaying` alone, and that is benign rather than an oversight: the hold has just been cleared outright, so a missed restart edge afterwards has nothing left to clear (State test 120, third leg). |
| **Host reset** (external) | host → `AudioProcessor::reset` — VST3 `setProcessing(false)` (`juce_audio_plugin_client_VST3.cpp:3474-3478`), AU `Reset()` (`juce_audio_plugin_client_AU_1.mm:255-263`); neither is followed by a `prepareToPlay` | `engine.reset()` under the same format contract as the prepare row above: no `processBlock` runs concurrently, so nothing is added to the audio path and no lock, wait or async hop is introduced. Touches engine DSP and display state only — no APVTS, no program metadata, and no latency write, so the reported latency stays parameter-driven (`PluginProcessor.cpp:41`, `:381`). The display clear PUBLISHES from this thread: relaxed stores into the same meter and correlation atomics the audio thread publishes every block (the *Level meters* and *Correlation* rows below), which the GUI reads relaxed from any thread. The no-concurrent-`processBlock` contract that makes the engine writes safe covers these too, and they add no ordering, lock, wait or async hop. Added R5/F2; before it the request reached nothing. **The scope rule, settled round 54 and corrected 2026-09-22 (ADR-0007):** a host reset clears AUDIO — delay lines, filter banks, rings, the in-flight duck and the Level-Match ANALYSIS (`loudness.softReset()`) — and the LIVE DISPLAY that describes audio that has ended: `levels.resetLive()` (the meter envelopes, bar tick, RMS number and their holds) and `correlation.reset()`, both published. It leaves the user's LATCHES and the Level-Match RESULT alone: the published `matchGainDb` (ADR-0007) and the meters' held peak and clip latches, which `LevelMeters.h` clears "on a number click or a playback restart" and on nothing else (`src/gui/LevelMeter.h:27`, `src/PluginProcessor.cpp:489`) — see the *Meter hold reset* row in the handoff table below. The whole meter, `levels.reset()`, is cleared under `ResetScope::everything` only. Round 54 had left the live display alone too, on the premise that it decays on silence; it decays only while `processBlock` runs, so a host that reset and then stopped calling it froze the meters, phase and balance at the last active frame. State tests 120 and 122 assert the halves; `scripts/check-state-coverage.py` holds the per-module decision in place. **And the lifecycle half, settled the same round:** the reset also clears `prevPlaying`, because it ENDS a processing session and that flag is a memory of one. The hold is cleared on the rising edge `playing && ! prevPlaying`, which needs a falling half — and the host class this override exists for sends none: VST3 `setProcessing(false)` calls `reset()` and then stops calling `process`, `setProcessing(true)` simply resumes, and neither re-prepares. Measured, a held −0.92 dB survived a stop-and-resume-in-place; it now clears at the RESTART, never at the stop. `prevPosValid` is left alone and is provably inert once `prevPlaying` is false. State test 121. |

Evidence [Verified]:
- Source: src/PluginProcessor.cpp:410-504 (`processBlock`), :392 `ScopedNoDenormals`
- Source: src/PluginEditor.cpp:816 (24 Hz timer), src/PluginEditor.cpp:819-826 (VBlank), :306-320 (OpenGL gate)
- Source: src/gui/Vectorscope.h:23 ("Nothing is ever drawn on the audio thread")

## OpenGL platform gate (0.8.5)

```cpp
openGLContext.setContinuousRepainting (false);
#if ! (JUCE_LINUX || JUCE_BSD)
    openGLContext.attachTo (*this);
#endif
```

On Linux/X11, attaching a GL context adds an embedded child X11 window whose
`ConfigureNotify` events make the host's `XEmbedComponent` post async lambdas capturing a raw
`this`; rapid editor open/close (pluginval "Editor Automation", real Linux DAWs) can fire
that lambda after the editor is destroyed → use-after-free in JUCE's X11 embedding. Linux/BSD
therefore render the editor (including the vectorscope) **CPU-side** via the normal `paint()`
path — visually identical. macOS/Windows keep GPU compositing.

Evidence [Verified]:
- Source: src/PluginEditor.cpp:307-321 (gate + rationale comment)
- Source: src/PluginEditor.cpp:2073-2074 (`triggerRepaint` guarded by `isAttached()`)
- Partially Verified (history): CHANGELOG.md [0.8.5]; commit c924ff8
- See `design-decisions/ADR-0011-linux-x11-cpu-render.md` for the decision record.

## Timers / animation cadence

| Mechanism | Rate | Work | Source |
|---|---|---|---|
| `VBlankAttachment meterVBlank` | per display frame (dt clamped ≤ 0.05 s) | meter-reveal + micro-anims easing | src/PluginEditor.cpp:819-825 |
| Editor `juce::Timer` | 24 Hz | view-state sync, preset display, `pollUndoCoalesce()`, undo/redo enable, match-gain readout | src/PluginEditor.cpp:816, 1561-1750 |
| `Vectorscope` `FrameClock` | display-rate, capped ~120 Hz | `repaint()` | Vectorscope.cpp; FrameClock.h |
| `LevelMeter` `FrameClock` | display-rate, capped ~120 Hz (shown only) | `repaint()` | LevelMeter.cpp; FrameClock.h |
| `StereoMeter` `FrameClock` | display-rate, capped ~120 Hz (shown only) | dt-corrected smooth + `repaint()` | CorrelationMeter.cpp; FrameClock.h |
| `SpectrumImager` `FrameClock` | display-rate, capped ~120 Hz | FFT, dt-corrected eased positions, `repaint()` | SpectrumImager.cpp; FrameClock.h |

The four visualizers were fixed 60 Hz `juce::Timer`s; since the adaptive-refresh
change they ride the display's vertical blank via `gui::FrameClock` (a
`juce::VBlankAttachment` wrapper), executing at every `ceil(rate/126)`-th vblank
so the rate tracks the panel but is capped near 120 Hz (60→60, 120→120, 144→72,
240→120), with a 60 Hz wall-clock fallback when the cadence can't be measured.
All still run on the **message thread**, and every temporal ease/decay was
re-expressed in `dt` form so its time constant is display-independent. The idle
gates (S1/S2/S3, H15) and the once-per-block audio-side ballistics are unchanged.

Editor destructor order (matters): release VBlank → `stopTimer()` → `openGLContext.detach()`
(the VBlank lambda captures `this`). Source: src/PluginEditor.cpp:836-838.

## Restore completion and latency reentry (0.10.0 / ADR-0068)

Message-thread restore application has a stack-balanced depth around both inline restore
(including its initial pending drain) and fixed-point adoption. Only after sound, all
Settings, A/B, Undo, preset metadata and the final snapshot commit may latency delivery
call the host. It also requires no enclosing state command and no pending restore. Requests
remain in the existing release-store/acquire-exchange flag until safe; recursive timer
pumps defer too. The new depth is message-thread-only, never read on host/audio threads.
Supported synchronous latency callbacks may perform finitely nested serialized state
operations and fixed-point saves; parameter-listener reentry and simultaneous host state
calls do not acquire a new support contract. State test 148 guards this boundary.

## Legal cross-thread data paths (lock-free)

### Audio → GUI (production → consumption)
| Data | Mechanism | Writer | Reader | Source |
|---|---|---|---|---|
| Scope samples | Fixed 16384-slot ring of native lock-free atomic stereo/tag words; release/acquire publication + generation validation (ADR-0070) | `AnamorphEngine::process` final scope push, one audio producer | `Vectorscope::tick` / `paint`, `SpectrumImager::pushFFT`; message thread or existing JUCE component paint under its message-manager lock | ScopeBuffer.h `pushImpl` / `copyAt`; gui/ScopeSnapshotCache.h |
| Level meters | `std::atomic<float/int>` (relaxed), published per block | audio `publish()`; and `reset()` (prepare) / `resetLive()` (host reset), each publishing once from that row's thread while no `processBlock` runs | GUI getters | LevelMeters.h:150-241 |
| Correlation / balance / energy | `std::atomic<float>` (relaxed) | audio `publish()`; and `reset()` on the prepare and host-reset threads, publishing the idle state (`energy` 0) while no `processBlock` runs | GUI getters | Correlation.h:62-107 |
| Level Match reading | One lock-free `std::atomic<std::uint64_t>` (relaxed) publishes gain bits and recovery authority together | audio `process()` (Measure, structural invalidation and an A/B restore at a forced bottom), plus serialized `prepare()` / `reset()` | GUI `getMatchGainDb()` and the processor's Apply action (`getPublication()` after state-command admission) | LoudnessMatch.h `publishedMatch` |
| Sound-param change generation | `std::atomic<uint32> soundParamGen` (relaxed) — a monotonic **generation / staleness hint, NOT payload sync**: it only tells the GUI "a sound-parameter value has changed since you last looked" so the 24 Hz signature caches rebuild; the parameter *values* themselves travel via the APVTS-atomics path in the GUI→Audio table. Relaxed is sufficient (nothing is published *through* it). | `parameterValueChanged` (whichever thread changes a value — audio/host under automation, or the message thread) + `reassertParameters` on host restore | GUI `pollUndoCoalesce()` / `PresetManager::isDirty()`; micro-anim re-arm gate (Wave 2 / H15) | PluginProcessor.h `soundParamGen`; .cpp `parameterValueChanged` / `reassertParameters` |
| View-param + InternalState change generations (Wave 2 / H15) | `std::atomic<uint32> viewParamGen` and `InternalState::gen` (both relaxed) — the **same generation-hint pattern as `soundParamGen`**: no payload, no ordering role. Together with `soundParamGen` they cover every path that can move an animated widget while the cursor is outside the editor, so the 60 Hz micro-anim poll re-arms on three counter loads instead of hashing every tracked widget value per frame. | `ViewGenWatcher::parameterValueChanged` (Bypass — the one view param; whichever thread automates it); `InternalState::valueTreePropertyChanged` (message thread, incl. session restore) | Editor `stepMicroAnims()` pre-gate | PluginProcessor.h `viewParamGen`/`ViewGenWatcher`; InternalState.h `gen` |
| Latency re-report request (D-1, KI-027) | `std::atomic<int> latencyUpdateRequest` — release store / acquire `exchange`, an ordering pair like the scope ring: the flag publishes the parameter, oversampling or (round 15, ER-STATE-19) prepare write that raised it. The engine's `latency2/4/8` are relaxed `std::atomic<int>` whose ordering rides on that flag. | `requestLatencyUpdate()` from any non-message thread — the APVTS listener under host automation (audio), `setStateInformation`'s tail and an off-message-thread `prepareToPlay` (host thread); synchronous on the message thread only after ADR-0068 safe-delivery admission | processor-owned 20 Hz `timerCallback()` → `deliverLatency()` → `setLatencySamples` on the message thread | PluginProcessor.h `latencyUpdateRequest`; PluginProcessor.cpp `requestLatencyUpdate` / `timerCallback`; AnamorphEngine.h `latency2` |

The scope's index release/acquire publishes preceding writes, while reusable
sample storage is protected by **atomic access plus generation validation**, not
ownership inferred from that index. For each position the producer release-stores
invalid tag → packed stereo → absolute-position-plus-one tag. After the block it
release-publishes the total once. The reader acquires one total and per position
acquires tag → stereo → tag. Any mismatch rejects the whole attempt. Every
accepted frame belongs to the exact requested committed position; no stable
storage reservation or reader-to-writer handoff is claimed. A stalled reader may
reject repeatedly, while the audio producer proceeds. Empty success is distinct
from rejection. Ring wrap works; epoch rollover/live resets are excluded by
[Accepted ADR-0070](design-decisions/ADR-0070-validated-atomic-scope-windows.md).

GUI consumers copy into preallocated `ScopeSnapshotCache` scratch. Only successful
copies can replace the last accepted paint/FFT window or advance silence/freshness
state. The imager retries normally after a failed full-window wakeup copy, even
when its preceding tail scan succeeded. No partial scratch is displayed or transformed.

`Vectorscope::tick` and `SpectrumImager::pushFFT` run on the message thread.
`Vectorscope::paint` also reads samples. Pinned JUCE 9.0.5's
`OpenGLContext::CachedImage::renderFrame` takes its message-manager lock before
`paintComponent` → `paintOwner` → `component.paintEntireComponent` on the render
thread. ADR-0070 explicitly preserves this serialized GUI path and amends scope
reader affinity accordingly; it is not an audio-producer lock. Linux/BSD retain
message-thread CPU rendering. Arbitrary background GUI readers remain unsupported.
Processor construction initializes the ring; prepare/reset preserve history;
audio must stop and editors detach before processor destruction. The
[NR-006 packet](../../worklogs/NR006_SCOPE_PUBLICATION_REVIEW.md) retains the old
plain-storage race, alternatives, proof and implementation validation limits.

### Host state thread ↔ Message (D-2 / ADR-0036, lock-free)
| Data | Mechanism | Writer | Reader | Source |
|---|---|---|---|---|
| A restore's decoded metadata tail (preset name/baseline/identity, the resolved Settings values, the A/B slot set and active index) | `ExchangeCell<RestoreDecode> pendingRestore` — one `std::atomic<T*>`, `exchange` acq_rel both sides; ownership transfers with the exchange, at most one object exists | off-message-thread `setStateInformation` (after applying the sound and the engine-config word on its own thread; the decode carries this restore's generation AND the parameter tree it installed, so the adoption commits sound and metadata together — ADR-0036 §10 — and re-installs it only when another state set has been installed since, so a pending-window sound EDIT survives, §12; the token is the one its own install was handed, so an overlapping replacement is never taken for the restore's own sound, §13; allocated after the last write and bracketed by a read before the first, so replacements order by completion and an interleaved pair is detected rather than mis-attributed, §14) | message thread `adoptPendingHostState()` — the processor's 20 Hz timer, `pollUndoCoalesce` (the editor's tick), and the top of every entry point that mutates program state | PluginProcessor.h `ExchangeCell` / `pendingRestore`; PluginProcessor.cpp `setStateInformation` / `adoptPendingHostState` |
| The program snapshot (name, baseline, selection, a copy of the Settings tree **and its per-field edit generations**, active index, both slots) | `ExchangeCell<ProgramSnapshot> programMailbox` (same cell); the snapshot's own `generation` (the last restore the message thread had adopted when it published) against the host side's own last restore generation selects between the mailbox and the host side's view of an unadopted restore — one comparison about the object in hand (round 2). That comparison decides the **session** fields only: the six Settings are per-field, arrival-ordered state (§9), so a save inside the pending window takes each of them from the restore's view or from the snapshot according to the snapshot's own `settingsEditGen`, through the predicate the adoption uses (round 12, §21) | message thread `publishProgram()` after every metadata mutation (`PresetManager::onMetaChanged`, `InternalState::onChanged`, the A/B paths, the adoption) | off-message-thread `getStateInformation` → `writeState()` from its own view plus the JUCE-locked `copyState()` | PluginProcessor.cpp `publishProgram` / `getStateInformation` / `writeState` |
| The engine-config word (`InternalState::engineConfig`: the oversampling index tagged with the generation of the arrival that published it) | one `compare_exchange` (acq_rel) that lands only if no higher generation stands — the latest restore wins, an older restore's completion yields (round 2) | off-message-thread `setStateInformation` (`publishEngineConfig`, this restore's generation); the message thread's tree listener (`publishFromTree`: a restore's write under the generation being adopted, a Settings edit under the latest arrival's generation — the edit is newer than every restore that has arrived, and `adoptResolved` keeps its field through their adoptions, ADR-0036 §9) | audio `oversampleIndex()` (relaxed load, low byte); `prepareToPlay` | InternalState.h `publishEngineConfig` / `publishOversample` |
| The UI-animation flag (`animFloat`) | plain message-thread mirror of the tree (relaxed atomic for its legacy pointer shape) | the message thread's tree listener only | the imager, on the message thread | InternalState.h `publishFromTree` |

**Ownership.** Everything in the "program metadata" set is written only on the message thread and read
directly only there; the editor's reads (`canUndo`, `abActiveSlot`, `currentName`, `isDirty`, the
Settings bindings) therefore never race a restore. The host side's two views (`hostProgramView`,
`hostRestoreView`) are plain `unique_ptr`s replaced by the one caller the host contract implies
(state calls are serialized). Lifetime: each cell frees on replacement or in the destructor; nothing is
freed while another thread can reach it, because a pointer is reachable from exactly one side.

### GUI → Audio
| Data | Mechanism | Writer | Reader | Source |
|---|---|---|---|---|
| Automatable params | APVTS atomics (`std::atomic<float>*`, read once/block). **ADR-0057 preconditions 2 and 5:** every load is the default `seq_cst` `load()` (acquire or stronger; `check-realtime.py` rejects a weak order in `toEngine`), and the snapshot is read by the engine's `setParametersFrom` / `primeParametersFrom` BETWEEN its two takes of the request word below, never reused across two engine calls | GUI attachments / host | audio `toEngine`, through `readEngineSnapshot()` | PluginParameters.cpp:326-389 |
| Host-hidden params (Oversampling, view) | `InternalState` `juce::ValueTree` + `int`/`float` atomics | GUI `juce::Value` binding | audio (oversample only) | InternalState.h:60-138 |
| Momentary solo audition | `std::atomic<int> soloPreviewMask` (relaxed, −1 = use param) | GUI `setSoloPreview` | audio processBlock | PluginProcessor.h:587-588, 1299; .cpp:458 (read inside the `setParametersFrom` reader, .cpp:455-461) |
| Meter hold reset | `std::atomic<int> resetReq` (exchange) | GUI `resetHold()` (readout click, `src/gui/LevelMeter.h:27`); audio `processBlock` on a play edge or seek (`src/PluginProcessor.cpp:489`) | audio `process()` | LevelMeters.h:85, 110 |
| Forced duck, A/B switch, A/B forget, and a bulk swap's sequence and completion (one request word) — **ordering-critical (ADR-0057, Accepted 2026-09-27)** | `std::atomic<int> duckRequest`: bit 0 a forced duck, bit 1 an A/B switch with the two slot indices in bits 4-7 and 8-11, bit 2 forget, bit 12 a completion, bits 13-16 the request's sequence (1-15; 0 is the engine API), bits 17-20 the completion's sequence. **Every modification is a read-modify-write**, never a plain store (precondition 3), so every later modification continues a completion's release sequence: `requestDuck()` a `fetch_or` (sequence 0) or a CAS that stores the sequence, `requestAbSwitch()` a CAS that keeps a pending switch's source, `forgetAbMatchMemory()` a CAS that keeps a pending duck, the sequence and the completion and drops a pending switch — all relaxed — and **`completeBulkApply()` a RELEASE CAS**, published after the swap's LAST parameter store. The consumer takes the whole word with an **ACQUIRE `exchange (0)`** twice per block, before and after reading the snapshot, adopts nothing while a swap's completion is awaited, and starts the forced duck only on a snapshot read between two takes after it — so the bottom adopts the complete destination (KI-032, fixed in 0.9.9; State tests 139 and 140, DSP Test 75) | message thread: `abSwitchToAdopted` (`requestAbSwitch`), undo / redo / a preset load (`requestDuck` with the sequence `beginBulkApply` gives), their completions (`endBulkApply` → `completeBulkApply`: `BulkApply::complete()` and PresetManager's `onSoundApplied`), `adoptRestoreTail` (`forgetAbMatchMemory`) | audio `setParametersFrom()` each block; the prepare path's `prepareFrom()` (`primeParametersFrom`, then a second fresh read); the engine API's one-take `setParameters()` / `primeParameters()` — all through `takeRequestWord()` | AnamorphEngine.h `duckRequest`, `completeBulkApply`; AnamorphEngine.cpp `completeBulkApply` / `takeRequestWord` / `startTakenRequests` |
| Engine-API Level-Match injection | `std::atomic<float> matchInject` (relaxed store / `exchange`) | an engine API caller (`injectMatchGainDb`); the processor no longer calls it | audio `process()` (a forced bottom, or the next block) | AnamorphEngine.h `matchInject` |
| UI-animation flag → imager | `const std::atomic<float>*` (relaxed) | InternalState | GUI imager timer | src/InternalState.h:72; src/gui/SpectrumImager.cpp:2493 |

**The A/B Level-Match memory is not shared state** (ADR-0007, Amendment of 2026-09-25, A/B provenance). Each
slot's record -- the value published when the slot was left, whether it was measured, the state and rate it
was measured for, and, when it was not measured, the measure's post-change evidence (two doubles; revision of
2026-09-26) -- lives in the engine (`AnamorphEngine::abMemory`). The record also carries the
recovery status captured with the published gain. The record is written and read only by
the request takes (`takeRequestWord()`, `takeRequests()`, `switchAbSlots()`) and `restoreAbSlot()`, on the audio
thread or the prepare path, which the host never runs concurrently with `processBlock`. Only the two slot indices,
the forget bit and -- since ADR-0057 -- the swap's sequence and completion cross, in the request word above; the
message thread reads no engine state for an A/B switch. The slot being left is recorded when the swap STARTS (its
completion taken, on a trusted snapshot), against the source, which nothing has changed since the request.
The destination can land its remembered audio gain at adoption. When a restored measurement could
lift a recovery restriction, the same packed publication keeps Apply blocked until prediction has
left a finite confirmed result. The record remains outside session serialization.

## Forbidden

- No painting, allocation, locking, or file IO on the audio thread.
- No unsynchronized cross-thread access to non-atomic shared state. Scope payload
  and tags are atomic (ADR-0070); GUI scratch/accepted windows are protected by
  the existing message-manager serialization, never an audio lock. Other paths
  retain the D-1 latency flag, D-2 exchange cells/generations, request-word release
  completion/acquire takes, relaxed published atomics and the message/host-only
  whole-sound replacement lock below.
- **One whole-sound replacement at a time** (`juce::CriticalSection AnamorphAudioProcessor::soundReplacement`,
  ADR-0036 §24). A replacement of the entire live sound is `apvts.replaceState` plus an UNLOCKED
  per-parameter write loop, so two at once left the sound holding values from both sessions; the
  five replacement sites (the restore install, the adoption's re-install with its guard, the
  undo / redo / A/B apply, a user preset load, and both halves of a factory preset apply) take this
  one lock. `PresetManager` takes the same object through a pointer the processor supplies.
  **Round 21: the TIMER doors do not WAIT for it** (`AnamorphAudioProcessor::timerCallback`,
  `pollUndoCoalesceFromTimer`). A timer runs from any loop that drains the message queue,
  including one a host pumps from inside its own gesture-end callback with a parameter's
  `listenerLock` held — and a host thread's `applySoundTree` holds this lock and then waits for
  that `listenerLock`. Those two doors therefore take it with `ScopedTryLock` and give the tick
  up instead of blocking; a skipped tick consumes nothing and the next one does the work. Every
  other caller blocks exactly as before. ADR-0036 §26.
  **Round 22: "consumes nothing" is now true of the DRAIN too** (ADR-0036 §27). The restore drain
  took the decode out of `pendingRestore` and only then tried the lock, so a failed try skipped the
  adoption's sound re-install on a restore nothing could adopt again — the cell has no put-back —
  and the session was left permanently mixed. One acquisition now spans the take and the
  re-install; a failed try returns having consumed nothing. The holder that makes this reachable is
  the DURABLE READER named two paragraphs down, not another restore: `copyStateWithRawValues`
  announces no generation, so unlike a restore it cannot be reasoned away.
  Ordering is one-directional — `soundReplacement` → the APVTS lock → `listenerLock` — and **the
  audio thread never takes it**, so the no-locking rule above is untouched. Since round 18 (§25)
  the one DURABLE reader of the live sound, `copyStateWithRawValues` (session saves on either
  thread; A/B slots, undo steps and the committed baseline), takes it too, so a host save waits for
  a message-thread replacement rather than capturing a preset-shaped one mid-loop.
- **Restore authority = announcement, announce-before-install** (ADR-0036 §25). A host thread's
  restore publishes its generation in the engine-config word BEFORE it installs its sound, so the
  adoption guard's "the word still carries my generation", read under the replacement lock, means
  no newer restore has installed or can before the lock is released; an obsolete restore cannot
  re-install over a newer one.
- No host thread reads or writes program metadata directly (ADR-0036): a restore off the message
  thread hands its decoded tail over; a save off the message thread reads a published snapshot.
- `ScopeBuffer` has exactly one audio writer and stateless validated GUI peeks.
  Scope readers/caches require message-thread or JUCE component-paint lock
  serialization. Audio safety follows the atomic payload/tag protocol, not that
  GUI lock. Failed copies preserve accepted data and counters; indefinite reader
  stalls may prevent new valid snapshots but cannot stall audio publication.

Evidence [Verified]: src/dsp/ScopeBuffer.h (`pushImpl`, `copyAt`); src/dsp/LevelMeters.h; src/dsp/Correlation.h.
