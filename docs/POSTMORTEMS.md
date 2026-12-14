# POSTMORTEMS.md

## KI-038 disposition - 2026-12-05 UTC

The reported separated attacks at intermediate Amount were measured on the
retired fixed-14-ms conventional Chorus. PR #256 integrated the owner-selected
LRV2-G50 design at `2e47cdc6`. ADR-0080 records the production decision and
the owner's native audio-quality acceptance. The replacement still mixes a
direct path with modulated delayed audio, so its response can contain delayed
energy. Final-binary manual validation remains a separate requirement.
[Historical measurements](../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md) and
[owner decision](architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md).

## KI-019 disposition - 2026-12-05 UTC

The reported Linux/X11 foreground latch has been corrected in the pinned JUCE
9.0.6 source. `XWindowSystem::handleFocusOutEvent` clears the foreground flag
when the focused peer loses X11 focus. In a controlled Anamorph native X11
peer at `e1607daff23bdd2bb9840cd1c63a4dd5655d9d15`, the X server reported the
pointer inside the open Preset popup and focus on the editor. After an
independent X11 client took focus, the foreground flag cleared and the popup
closed while the editor was still alive. The stale-latch control kept the
popup open until cleanup.
This covers the earlier latch mechanism and the recorded Xvfb route.
Native DAWs and desktop window-manager variants were outside that test.
[Original and strengthened execution evidence](../worklogs/x11-popup-focus/README.md),
[Historical issue](https://github.com/skyRolly/Anamorph/blob/e1607daff23bdd2bb9840cd1c63a4dd5655d9d15/docs/KNOWN_ISSUES.md#ki-019--linuxx11-an-open-pop-up-is-not-dismissed-when-you-switch-application)
and [pinned FocusOut source](https://github.com/juce-framework/JUCE/blob/654bdbc7a9db0dae90849b44abe91f339e9f0768/modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp#L4032-L4052).

Incident review library. Every incident is reconstructed from **repository evidence only**
(commits, the CHANGELOG, tests, current code) — no invented events. Dates are the **fix commit**
dates (Verified from git); affected versions before the first annotated **0.9.9** tag are from
the CHANGELOG / commit history (Partially Verified). Tag 0.9.9 peels to `c4f390f`.

Template per incident: Problem · Symptom · Root cause · Defect-formation mechanism (evidence
required) · Fix · Why this fix · Prevention.

---

## INC-001 — Band Solo "ghost" / engage tick
- **Date:** 2026-06-23 (fix commit `6d2023b`) · **Affected version:** ≤0.8.0, fixed 0.8.1 · **Severity:** Medium
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.1]; commit 6d2023b. **[Verified]:** test `testSoloNoGhostInSilence`; ADR-0004; src/dsp/SoloMonitor.cpp.

- **Problem:** Toggling Band Solo emitted a transient even when the DAW was stopped/paused/fed a zero buffer.
- **Symptom:** An audible tick on solo engage; a "ghost signal" when toggling solo during silence.
- **Root cause:** Band Solo was applied via an output **duck** (a hard switch), which could push a transient through even on silence.
- **Defect mechanism:** The duck-to-silence switch swapped solo state instantaneously; with no continuous crossfade, the band-pass insert/remove stepped the output.
- **Fix:** Made Band Solo a **post-everything warm monitor** with smoothed per-band gains that always run (no duck) — `SoloMonitor`.
- **Why this fix:** A warm, always-running crossfade morphs solo↔passthrough with zero-slope seams, so a toggle can't emit a transient even from silence; `mask==0` settles bit-exact.
- **Prevention:** Regression test `testSoloNoGhostInSilence`; the design is recorded in ADR-0004.

## INC-002 — Level Match ratchet / Mix=100% slam
- **Date:** 2026-06-23 (`6d2023b`) · **Affected version:** ≤0.8.0, fixed 0.8.1 · **Severity:** Medium
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.1]. **[Verified]:** tests `testLevelMatchNoRatchet`, `testLevelMatchMixCouplingNoSlam`; ADR-0007; src/dsp/LoudnessMatch.cpp.

- **Problem:** The loudness-match gain drifted/ratcheted toward the −24 dB floor, and raising Mix with Drive cranked slammed loud.
- **Symptom:** Cranking Drive up/down/up while paused ratcheted the gain down; Mix→100% produced a loudness slam; bias away from unity.
- **Root cause:** The match was an accumulating estimate that path-depended on parameter motion and ignored the Drive×Mix coupling.
- **Defect mechanism:** An incremental/accumulator predict had no absolute anchor, so repeated parameter sweeps compounded; Mix wasn't fed to the predictor.
- **Fix:** Reworked into **Measure (BS.1770, holds on silence) + absolute Predict** (a pure function of Drive and Mix, floor-only), with a silence→audio edge snap.
- **Why this fix:** An absolute, non-accumulating estimate can't ratchet or path-depend; feeding Mix pre-ducks the slam; the edge snap compensates the first audible block.
- **Prevention:** Tests `testLevelMatchNoRatchet`, `testLevelMatchMixCouplingNoSlam`, `testLevelMatchSilenceFreeze`, `testLevelMatchUnity`; ADR-0007.

## INC-003 — Multiband crossover automation explosion ("+600 dB")
- **Date:** 2026-06-27 (`f259a80`) · **Affected version:** ≤0.8.1, fixed 0.8.2 · **Severity:** Critical
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.2]. **[Verified]:** test `testCrossoverAutomationSafe`; ADR-0009; src/dsp/lr4_production/MultibandWidth.cpp:122-128 (Nyquist clamp).

- **Problem:** Automating a split toward Nyquist (4 bands crowded high) made the DSP blow up.
- **Symptom:** A "+600 dB" burst that stuck one channel and killed the other.
- **Root cause:** The ordered crossover separation could push a cutoff **above Nyquist**, where the Linkwitz-Riley coefficients go non-finite.
- **Defect mechanism:** The 1.1× ordering enforcement was applied without a Nyquist ceiling, so separation lifted the top cutoff past `0.45·sr` → LR coeffs → Inf.
- **Fix:** Clamp every crossover Nyquist-safe `[20, 0.45·sr]` **before** ordering, then re-clamp **top-down** so separation can never exceed the ceiling. Added an engine-wide NaN/Inf self-heal.
- **Why this fix:** Fixes the instability at the source (the coefficient domain), not by limiting amplitude — dynamics/headroom preserved (no clipper).
- **Prevention:** Test `testCrossoverAutomationSafe`; ADR-0009; the clamp is shared by Multiband/Solo/dry-align banks.

## INC-004 — Meter NaN-latch (bright bar vanished)
- **Date:** 2026-06-27 (`f259a80`) · **Affected version:** ≤0.8.1, fixed 0.8.2 · **Severity:** Medium
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.2]. **[Verified]:** test `testMeterRecoversFromNaN`; src/dsp/LevelMeters.h:135-136 (finite clamp), :204 (`sanitize`).

- **Problem:** A single non-finite sample permanently latched a meter envelope at NaN.
- **Symptom:** The bright (RMS) meter bar vanished and never returned.
- **Root cause:** The envelope follower propagated a NaN indefinitely (NaN compares poison the running value).
- **Defect mechanism:** No per-sample finite guard before the envelope; once `env = NaN`, every subsequent `max/lerp` stayed NaN.
- **Fix:** Per-sample finite clamp + `sanitize()` that flushes any non-finite envelope back to its floor.
- **Why this fix:** Guarantees the meter always recovers when finite audio returns, independent of the upstream cause.
- **Prevention:** Test `testMeterRecoversFromNaN`; documented in DSP_ALGORITHMS / ADR-0009.

## INC-005 — Bypass click + stale-audio burst
- **Date:** 2026-06-27 (`3686d12`) · **Affected version:** ≤0.8.2, fixed 0.8.3 · **Severity:** Medium
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.3]. **[Verified]:** tests `testBypassCrossfadeClickFree`, `testBypassToggleRobust`, `testLevelMatchRunsInBypass`; ADR-0004.

- **Problem:** Toggling Bypass clicked, stopped Level Match, and could replay a stale fragment.
- **Symptom:** A click on bypass toggle; Level Match froze while bypassed; a filter/oversampler burst as the duck lifted.
- **Root cause:** Bypass was a discrete ducked switch that gated the whole chain (including analysis) and left stale state.
- **Defect mechanism:** Muting the chain stopped the analysis path and left delay-line/oversampler contents that replayed on re-engage.
- **Fix:** Bypass became a **click-free output crossfade** to the delay-aligned RAW input; the chain + analysis always run; stateful nodes cleared at the duck bottom for the structural cases.
- **Why this fix:** Crossfading the output (not muting) keeps analysis live and is bit-exact at the endpoints; no stale state can re-enter.
- **Prevention:** Tests above; ADR-0004; confirmed no output clipper.

## INC-006 — Linux editor-automation segfault (OpenGL/X11 UAF)
- **Date:** 2026-06-28 (`c924ff8`) · **Affected version:** ≤0.8.4, fixed 0.8.5 · **Severity:** High (crash)
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.5]. **[Verified]:** commit c924ff8; ADR-0011; src/PluginEditor.cpp:307-321 (GL platform gate and attachment); scripts/run-pluginval.sh:155-228.

- **Problem:** Rapid editor open/close on Linux crashed (pluginval "Editor Automation" and real Linux DAWs).
- **Symptom:** A use-after-free segfault during editor teardown.
- **Root cause:** Attaching a `juce::OpenGLContext` on X11 adds an embedded child window whose `ConfigureNotify` makes the host's `XEmbedComponent` post an async lambda capturing a raw `this`, which can fire after the editor is destroyed.
- **Defect mechanism:** The UAF is in JUCE's **host-side** X11 embedding; the plugin's GL child window generated the `ConfigureNotify` traffic that triggered it.
- **Fix:** Skip the GL attach on Linux/BSD (`#if ! (JUCE_LINUX || JUCE_BSD)`) — render CPU-side (visually identical); release the VBlank callback before detaching in the destructor; add a signal-only pluginval retry.
- **Why this fix:** Removing the GL child window cuts the `ConfigureNotify` traffic at its source; the crash lives in pluginval's own JUCE and cannot be fixed from this repo, so the retry mitigates the residual flake.
- **Prevention:** ADR-0011; `run-pluginval.sh` signal-only retry; see KNOWN_ISSUES (residual external flake).

## INC-007 — Multiband Enable mute/dropout
- **Date:** 2026-06-28 (`10fbfa0`) · **Affected version:** ≤0.8.5, fixed 0.8.6 · **Severity:** Medium
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.6]. **[Verified]:** test `testMultibandEnableCrossfadeClickFree`; ADR-0004; src/dsp/AnamorphEngine.cpp:160-161, :513, :920-921 (`mbEnableBlend` crossfade).

- **Problem:** Toggling Multiband Enable briefly muted/dropped the output.
- **Symptom:** A momentary dropout on enable/disable.
- **Root cause:** Multiband Enable was in the discrete-change set, routing through the duck-to-silence switch machine.
- **Defect mechanism:** The duck muted the output to swap the structural state; for a simple on/off this was an unnecessary mute.
- **Fix:** Made it a ~12 ms **output crossfade** (`mbEnableBlend`) between the multiband result and the pre-multiband signal, keeping the crossover bank **warm** across the toggle (reset only while the blend is ~0).
- **Why this fix:** A warm-bank crossfade is bit-exact at the endpoints and never mutes; a band-**count** change still ducks (a true structural rewire).
- **Prevention:** Test `testMultibandEnableCrossfadeClickFree`; ADR-0004. (See KNOWN_ISSUES KI-001 for a residual concurrent-change edge case.)

## INC-008 — Alt/Option-click reset animation regression
- **Date:** 2026-06-28 (`10fbfa0`) · **Affected version:** ≤0.8.5, fixed 0.8.6 · **Severity:** Low (GUI)
- **Evidence [Partially Verified]:** CHANGELOG.md [0.8.6]; commit 10fbfa0. **[Verified]:** src/PluginEditor.cpp / src/gui/LookAndFeel.cpp `resetSweep` handling.

- **Problem:** Alt/Option-click knob reset snapped instead of animating (double-click still animated).
- **Symptom:** No eased travel on Alt/Option-click reset.
- **Root cause:** A reset is itself a mouse-down event, so the button stayed physically held; the position-easing snapped to target whenever a button was down.
- **Defect mechanism:** The "held button → snap" rule didn't distinguish a reset gesture from a drag; double-click only escaped by releasing within one vblank (a race).
- **Fix:** A short `resetSweep` flag (set only while animations are on) opts the eased travel out of the button-held snap, for both LookAndFeel draw paths and the easing step.
- **Why this fix:** Distinguishes a reset from a drag without changing drag behaviour; animations-off still snaps exactly as before.
- **Prevention:** Documented behaviour; (no DSP test — GUI animation, validated manually).

## INC-009 — Band Solo + Multiband Enable click
- **Date:** 2026-06-28 (`6a24b82`) · **Affected version:** 0.8.6, fixed 0.8.7 · **Severity:** Medium
- **Evidence [Verified]:** CHANGELOG.md [0.8.7]; commit 6a24b82; test `testSoloMultibandEnableClickFree`; src/dsp/AnamorphEngine.cpp:2601 (`soloMonitor.process`, every block); ADR-0004.

- **Problem:** With a Band Solo active, toggling Multiband Enable clicked on both edges (a regression introduced by INC-007's 0.8.6 change).
- **Symptom:** An audible click (amplitude + phase step) on both enable and disable edges, only when a band was soloed.
- **Root cause:** The SoloMonitor call was hard-gated `if (p.mbEnable) soloMonitor.process(...)`. When 0.8.6 made `mbEnable` a continuous (un-ducked) toggle, the gate started/stopped the monitor in one block while its `passGain`/`bandGain` crossfade was frozen at the soloed target — inserting/removing the whole band-pass in a single sample.
- **Defect mechanism (Verified):** `SoloMonitor` is click-free *only* because its crossfade advances every block; gating the call on the instantaneously-flipping `mbEnable` bypassed that crossfade. The `mbEnableBlend` output crossfade is at an earlier stage and is a no-op at default unit widths, so it could not mask the step.
- **Fix:** Run the monitor **every block**, masking the solo by `mbEnable`: `soloMonitor.process(L, R, p.mbEnable ? p.mbSolo : 0, n)`.
- **Why this fix:** Restores the monitor's documented every-block invariant; it morphs solo↔passthrough over its own ~12 ms ramp; at `mask 0` the settled monitor is a bit-exact passthrough, so steady-state and the `mbSolo` parameter are untouched.
- **Prevention:** Regression test `testSoloMultibandEnableClickFree` (worst single-sample step 0.31 on the old code → 0.015 on the fix); ADR-0004 records the "must run every block" invariant.

## INC-010 — Preset drop-down outlived the editor (dangling LookAndFeel + callback)
- **Date:** 2026-08-07 (PR #100) · **Affected version:** ≤0.9.1, fixed 0.9.2 · **Severity:** High (host crash)
- **Evidence [Verified (code) / Reported (crash)]:** CHANGELOG.md [0.9.2]; PR #100; src/PluginEditor.cpp `showPresetMenu`; JUCE 9.0.0 `juce_PopupMenu.cpp` MenuWindow ctor (`setLookAndFeel` then `pc->addChildComponent`).

- **Problem:** With the preset drop-down open, closing the plug-in window — or switching to another plug-in — left the menu on screen; hovering it lost the custom item styling, and clicking any item took down the plug-in and/or the host.
- **Symptom:** A menu floating with no window behind it, unstyled on hover, then a crash on click. Reported by the maintainer; never filed as a Known Issue.
- **Root cause:** with no parent component, `juce::PopupMenu::MenuWindow` is an independent, always-on-top **desktop** window owned by the process-global `ModalComponentManager`; the editor holds no reference to it and is never consulted when it dies. Its `showMenuAsync` callback captured a raw `this`.
- **Defect mechanism (Verified from the pinned JUCE 9.0.0 source):** three distinct facts, only one of which is the crash.
  1. **The leftover menu.** `MenuWindow::windowIsStillValid()` exists to dismiss exactly this case — it fires when `componentAttachedTo != options.getTargetComponent()`. But both are `WeakReference<Component>` to `presetName`, an editor member: on the editor's death they null in the *same instant*, the comparison is false, and no dismissal happens.
  2. **The lost styling — NOT a use-after-free.** The MenuWindow **copies** the menu's look-and-feel into its own `Component::lookAndFeel` slot (`juce_PopupMenu.cpp:381`), and that slot is a `WeakReference` (`juce_Component.h`), so it nulled rather than dangled; `Component::getLookAndFeel()` then falls back to the default `LookAndFeel_V4`. (The `PopupMenu` itself is a stack local in `showPresetMenu` and is long gone by then — it cannot be the reference that outlives the editor.) Cosmetic, and it only trips the `~LookAndFeel` debug assertion about live weak references.
  3. **The crash.** Clicking an item runs `triggerCurrentlyHighlightedItem` → `dismissMenu` → `exitModalState (resultID)` with a non-zero result, and the user lambda dereferences the freed editor and the freed processor reference it holds. `withDeletionCheck` was never used, so JUCE's `resultID = 0` escape hatch was inert.
- **Fix:** `Options().withParentComponent (this)` — JUCE then does `pc->addChildComponent (this)` instead of `addToDesktop`, so the MenuWindow is a **child**: clipped to the editor, stacked with it (it goes behind our window instead of floating over the next plug-in), and cancelled with result 0 by `ModalComponentManager`'s `ComponentMovementWatcher` when the editor is destroyed **or hidden**. `Component::getLookAndFeel()` walks up to the editor's own `lnf`, so `setLookAndFeel` is dropped entirely. The callback captures a `juce::Component::SafePointer` — **not redundant**: that cancel is asynchronous, and between `~Component` and the async dismissal the menu is parentless with its 20 Hz `MouseSourceState` timer still running, still able to emit a non-zero result. Two parented-menu side effects were neutralised in the same change: `withMaximumNumColumns (1)` (a parented menu is budgeted against the editor, and JUCE adds COLUMNS before it scrolls — past ~14 user presets the list would silently go two-column) and a no-op `drawResizableFrame` (JUCE paints a frame over the border ring only when a menu is parented). The "Load Preset…" `FileChooser` callback, one step further along the same path, got the same guard.
- **Why this fix:** it removes the lifetime, not the symptom. The alternatives were both worse: `PopupMenu::dismissAllActiveMenus()` in the destructor also closes **another instance's** menu, and a shared `static` LookAndFeel trades the dangle for static-destruction order at DLL unload. The sibling plug-in Anabasis reached the same conclusion independently.
- **Prevention:** this fix ships **without** an automated regression test, under the `TESTING_POLICY` rule-1 exception recorded in **ADR-0025** — the qualifying condition being that no automated surface reaches the defect, not that a test would be hard: [pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11) constructs the editor but never shows it, so there is no object on screen to destroy while a menu is modal, and pluginval (Level 4) drives a host we do not control and never opens a menu. **What replaced it:** the defect class is removed by construction — a parented menu has no independent lifetime to get wrong — with the residual asynchronous window closed by a `SafePointer`, and every other async/modal callback in the editor audited for the same shape (the file chooser was the only other one, and got the same guard). **Tracked at:** `docs/procedures/TESTING.md` §"Gaps in the automated coverage". **Could infrastructure close it:** partly — the structural half ("is the menu a child of the editor") becomes assertable once the harness instantiates an editor, which the sibling Anabasis already does on all three runners; the behavioural half needs a driven message loop and does not.

**Coverage follow-up — 2026-11-06:** INC-010’s disclosure above is historical; its harness-header reference is now immutable. Current component/callback and B2 lifetime coverage exists, while that evidence does not establish every original modal-owner/cursor interaction. See TESTING’s dated surface reconciliation. No blanket GUI-lifetime exception is carried forward.

## INC-011 — Dismissing a text-field context menu discarded the typed preset name
- **Date:** 2026-08-09 (PR #101) · **Affected version:** ≤0.9.2 (pre-existing, not introduced by the 0.9.2 work), fixed 0.9.3 · **Severity:** Medium (loss of typed user input)
- **Evidence [Verified]:** CHANGELOG.md [0.9.3]; PR #101; src/PluginEditor.h `Backdrop::mouseDown` / `PopupShield`; JUCE 9.0.0 `juce_Component.cpp:2507-2544`, `juce_TextEditor.cpp:1567-1593`, `juce_TextEditor.h:817`; `worklogs/GUI_INTERACTION_FIXES_0.9.3.md` §4.

- **Problem:** In the Save Preset dialog, right-clicking the name field opens the system text menu (Cut/Copy/Paste/Select All). Dismissing that menu with a click **outside the dialog panel** also closed the dialog.
- **Symptom:** One click, two effects: the context menu closed *and* the Save Preset dialog closed, discarding the name the user had just typed. Nothing was saved and there was no undo — the text simply had to be retyped.
- **Root cause:** JUCE **deliberately re-delivers** the mouse-down that dismissed a modal pop-up. `Component::internalMouseDown` sees the target is blocked, calls `internalModalInputAttempt()` — which dismisses the menu synchronously — and then, observing that the modal loop has exited, hands the *same* event to the component underneath (`juce_Component.cpp:2507-2544`; the comment there states the intent outright). Underneath was `savePresetBackdrop`, whose `onDismiss` is `showSavePreset (false)`.
- **Defect mechanism (Verified from the pinned JUCE 9.0.0 source):** nothing here was individually wrong; two locally-correct decisions composed badly across a framework boundary.
  1. `Backdrop::mouseDown` dismisses its panel on any click outside `panel` — correct in isolation, and the behaviour every modal panel in the editor wants.
  2. `saveNameEditor` is a plain `juce::TextEditor`, and `popupMenuEnabled` defaults to **true** (`juce_TextEditor.h:817`); nothing in `src/` disables it, so a right-click opens a modal `PopupMenu` (`juce_TextEditor.cpp:1567-1593`). The gate on that branch is `wasFocused || ! selectAllTextWhenFocused`, and the dialog focuses the field on open, so it is always taken.
  Neither party knows about the other: the backdrop cannot tell an aimed click from a re-delivered one, and JUCE's contract says the re-delivery is intended. **The plug-in's implicit assumption — "a mouse-down I receive is one the user aimed at me" — is the actual defect**, and it was invisible because it is never written down anywhere.
- **Why verification did not catch it:** three independent reasons, all structural rather than accidental.
  - **No automated surface reaches it.** [pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11) constructs the editor but never shows it; neither suite has a pointer or a display, and the defect needs a real modal pop-up plus a real click. pluginval (Level 4) drives a host we do not control and never opens a context menu.
  - **The earlier fix in the same cycle could not have surfaced it.** The Settings drop-down click-through was fixed first with a predicate reading `ComboBox::isPopupActive()`. That design is *incapable* of expressing this case — `TextEditor::menuActive` is private and a `TextEditor` is not a `ComboBox` — so however thoroughly that fix was exercised, it would never have reached the sibling defect. A fix scoped to the mechanism that happened to **expose** a defect, rather than to the defect's **cause**, cannot find its siblings. That is the transferable lesson from this incident.
  - **The manual report path found the drop-down case and stopped.** The Settings symptom was reported and fixed; nobody thought to try a right-click in a different dialog, because nothing connected the two.
- **Fix:** an editor-level **`PopupShield`** — a transparent, full-editor child that is always visible and normally inert, and starts **intercepting** while any pop-up is on screen. It is then the component the re-delivered click lands on, and it does nothing with it. Two feeders keep it in sync: `AnamorphLookAndFeel::preparePopupMenuWindow` catches every menu built through our look-and-feel (both `ComboBox` and `TextEditor` set the menu's look-and-feel to ours), and `showPresetMenu` counts its own menu, which cannot reach that hook because `MenuWindow` binds `getLookAndFeel()` *before* parenting and calls through that bound reference. Interception is toggled rather than visibility to avoid `setVisible`'s repaint side effects (a full-editor `repaint()` on every menu open, a `repaintParent()` and cached-image release on every close, `juce_Component.cpp:555-563`), **not** to protect hover — hover is safe either way. Every fake mouse move here is asynchronous (`sendFakeMouseMove` → `triggerAsyncUpdate`, `juce_MouseInputSourceImpl.h:449-451`), so it is dispatched after the menu is already modal, and `Component::internalMouseEnter`/`internalMouseExit` both early-return for any component blocked by a modal one (`juce_Component.cpp:2414-2420`, `:2452-2458`); independently of that, this editor derives every hover visual geometrically from `getMouseXYRelative()` rather than from enter/exit (`src/PluginEditor.cpp:1953-1957`, `src/PluginEditor.cpp:1645-1648`), the 0.6.1 stuck-hover fix.
- **Why this fix:** the contract is "the dismissing click must not act on anything underneath", and *underneath* is any control the cursor happens to be over — several of which act on the press itself (`ABControl::mouseDown` toggles A/B, `SpectrumImager::mouseDown` can add a band). A predicate per control is N places to get right and N places for a future control to be forgotten; one shield is one place and covers controls added later for free. It also removes the class rather than the instance, which is what the per-control approach failed to do. Its riskiest property is proved from the source rather than left to a GUI test: the shield cannot be raised in front of a menu, because `MenuWindow` sets `alwaysOnTop` (`juce_PopupMenu.cpp:380`) and `Component::toFront` inserts a non-always-on-top component behind every always-on-top sibling (`juce_Component.cpp:914-922`).
- **Prevention:** ships **without** an automated regression test under the `TESTING_POLICY` rule-1 exception recorded in **ADR-0025**, on the same qualifying condition as INC-010 — no automated surface reaches it, not that a test would be hard. **What replaced it:** the assumption is now explicit and enforced in one place instead of implied in many, with the z-order property proved from the pinned source. **Tracked at:** `docs/procedures/TESTING.md` §"Gaps in the automated coverage", alongside INC-010; the manual checks are listed at the end of `worklogs/GUI_INTERACTION_FIXES_0.9.3.md`. **Residual:** **KI-018** — the shield stops the click reaching a control but cannot un-count it, so JUCE's multi-click run still includes it and a very fast follow-up click can arrive as a double-click; every available lever is out of bounds (see the KI). **Could infrastructure close it:** yes, and it is the same harness INC-010 names — one that instantiates the editor and drives synthetic mouse events would make "a click while a pop-up is open reaches the shield and no control" directly assertable.

## INC-012 — macOS installer updated a moved copy instead of installing to `/Applications`
- **Date:** 2026-08-11 (PR #102) · **Affected version:** 0.9.0–0.9.2 (every build of the `.pkg` since it was introduced), fixed 0.9.3 · **Severity:** Medium (an install reports success while the item is missing)
- **Evidence [Verified (packaging configuration) / Reported (behaviour)]:** maintainer report; `packaging/macos/build-pkg.sh` (pre-fix: `pkgbuild --root/--identifier/--version/--install-location` with **no** `--component-plist`); `pkgbuild(1)` component-plist semantics (`BundleIsRelocatable`, `BundleIsVersionChecked`); CHANGELOG.md [0.9.3].

- **Problem:** Re-running `Anamorph-<version>-macOS.pkg` did not necessarily install anything where it said it would. It wrote over an earlier copy wherever that copy had ended up.
- **Symptom:** Install, then move `/Applications/Anamorph.app` somewhere else (or drag it to the Trash) and run the installer again. The installer reports **success**, `/Applications/Anamorph.app` is still absent, and the moved copy has been quietly updated instead. The same shape applies to `Anamorph.vst3` and `Anamorph.component` — a plug-in moved out of `/Library/Audio/Plug-Ins/...` is what gets refreshed, so the DAW still sees nothing at the standard path.
- **Root cause:** `pkgbuild` synthesises a component property list for every bundle it finds in the payload, and its default for `BundleIsRelocatable` is **true**. At install time Installer.app then looks the bundle identifier up in the receipt/Spotlight database and, if a copy exists **anywhere on the volume**, redirects the payload onto *that* path — `--install-location` is used only when the lookup finds nothing. The build script never passed `--component-plist`, so all three components shipped with the relocating default. The Trash is not an exception: a "deleted" app is still a file on the volume and still indexed, which is why deleting the app and reinstalling also appeared to do nothing.
- **Defect mechanism:** an unstated default doing something reasonable for a different product. Relocation exists so an app the user *chose* to keep in `~/Applications` is updated in place rather than duplicated; for a plug-in suite with fixed, host-scanned destinations it is exactly wrong — the destination is what the host scans, not wherever the user last dragged the bundle. Nothing in the script expressed which of the two it wanted, so it silently got the other one. `BundleIsVersionChecked` (also defaulting to true) is the same defect from the other end: reinstalling the same version over an intact copy is skipped rather than rewritten, so the pkg could not be used to repair a damaged install either.
- **Why verification did not catch it:** the build-time self-check verified the **package** (three component identifiers present, `customize="allow"`, all choices pre-selected) and never the **install**, which is the only place relocation is observable — it is a property of Installer.app's behaviour at install time, not of the archive's structure. CI has no install step (installing needs root and would mutate the runner), and every manual check was a *first* install onto a machine with no prior copy, the one case relocation cannot affect.
- **Fix:** `build_component()` now runs `pkgbuild --analyze` and patches what pkgbuild itself produced — `BundleIsRelocatable=false`, `BundleIsVersionChecked=false`, `BundleOverwriteAction=upgrade` on every entry (nested bundles included) — then passes it back with `--component-plist`. Each component therefore writes its payload to its declared `--install-location` unconditionally, from the payload alone, consulting no previous installation state. Patching the analysed plist rather than hand-writing one keeps `RootRelativeBundlePath` exact by construction. A per-component `postinstall` verifies its item exists at the destination and fails the install otherwise, so success can no longer be reported over a missing item.
- **Why this fix:** it removes the decision rather than second-guessing it. The alternatives all re-introduce state: a `preinstall` that deletes a found copy needs the same unreliable lookup, and `pkgutil --forget` in a script only clears the receipt — Spotlight would still find the moved bundle. Turning relocation off means there is no lookup to be wrong about. The three destinations are fixed by what hosts scan, so nothing of value is lost by making them non-negotiable.
- **Prevention:** build-time assertions that fail the macOS job, added in the same change: every component's `PackageInfo` must list **no** relocatable (`<relocate>`) and **no** version-checked (`<bundle-version>`) bundle and must declare its `postinstall`; and `pkgutil --expand-full` must show each component's payload carrying the whole bundle down to `Contents/MacOS/Anamorph` (payload completeness, previously never checked). **The review of this fix caught the fix reproducing the defect's own shape:** the version assertion was first keyed on `<version-check>`, an element pkgbuild never writes, so it passed unconditionally — a check that cannot fire is the same silent success as an install that cannot install. The name is now *proved* on every build against a throwaway component built with the defaults left on, which must match both patterns; if it does not, the build stops and prints that component's `PackageInfo` instead of relying on an assertion that has gone quietly dead. **What this does not cover:** the install itself, for the same reason it was never covered — the four-case matrix (fresh / over an existing copy / after moving it away / after deleting it, per format) is a **manual** check on a Mac, listed in `docs/procedures/TESTING.md`. **Could infrastructure close it:** partly — a macOS runner could `installer -pkg … -target /` into a scratch volume and assert the destinations, including after moving the payload away; that is a real CI step, not an impossibility, and is the obvious follow-up if this class recurs. **Documented at:** `docs/procedures/PACKAGING.md` §"macOS reinstall behaviour (idempotency)".

---

## INC-013 — A preset loaded while automation was moving a control could read "unmodified" against the wrong sound

**Filed as KI-029 and fixed in the same 0.9.7 change set** (D-2 round 10, ADR-0036 §18). Kept here
because the two-round history is the useful part. (That KI-029 was removed from `KNOWN_ISSUES.md` once
fixed; the number was reused in 0.9.9 for an unrelated issue, a non-finite parameter value. This entry
means the 0.9.7 one.)

- **Problem.** `PresetManager::load` / `loadFile` applied the preset's sound and then took the clean
  baseline from a second, live read of the parameters (`sigAtLoad = soundSig()`).
- **Symptom.** With host automation writing a sound parameter, a write landing between the apply and
  that read made the baseline describe the automated value: the preset read *unmodified* every time
  the automation returned to it, while reloading it would move the sound. Durable, and it travelled
  into A/B slots, undo snapshots and the session file.
- **Root cause.** The same two-read shape round 9 had removed from `saveUser`: the artifact (the
  file) is fixed, the live state is what moves, and a baseline read back from live state can be a
  baseline for something else.
- **Defect-formation mechanism.** The load path predates every D-2 round; §16 recorded its baseline
  as a self-correcting transient, a judgement made about a *restore* landing in the window (whose own
  adoption overwrites the baseline) and never revisited for an *automation* write, which nothing
  overwrites. Round 9's sibling audit found it and left it open deliberately: the symmetric fix
  (the save-side tree signature) made a just-loaded preset read *modified* at a measured 2 in 3000,
  and trading a rare false clean for a frequent false dirty was recorded as a product decision
  needing numbers.
- **Fix.** The number was found and the cost removed. A save's baseline describes live state the
  tree was captured *from*; a load's describes live state written *from* the tree and read back
  through the parameter's own store/report pair, which is one range mapping deeper and not
  idempotent in float for the four log-mapped frequency ranges. `soundSignatureAfterLoading` models
  that pass — the same arithmetic as the post-load live signature — and the load reconciles that
  prediction against one read-back per parameter at signature resolution (a bare prediction is
  bit-exact only if the compiler emits the arithmetic identically at both sites; the sanitizer build
  showed it does not). The baseline is what the parameters report, measured over 3000 round trips on
  both builds with no false dirty, and a foreign write during the load is detected by magnitude and
  left to read as dirty. The factory path uses the same formula over its override table.
- **Why this fix.** It makes the rule uniform across save and load: the clean baseline is derived
  from the artifact, and a mutation that lands during the operation leaves the preset dirty rather
  than being absorbed into its baseline.
- **Prevention.** State test 55 mutates a parameter at the seam between the apply and the baseline
  (both `load` and `loadFile`), walks every factory preset for exact cleanliness, and measures the
  load-side equality against the save-side one over 3000 random round trips so the reason the two
  flavours exist is a number. A read-back baseline fails 4 checks; the save-side formula fails 3.

## INC-014 — A NaN parameter reached an undefined conversion while saving

- **Date:** 2026-10-22 (fix commit `104d680`); 0.9.10 development. **Affected:** verified on tagged
  0.9.9 / pinned JUCE 9.0.4. **Severity:** High (undefined behavior during host session saving).
- **Evidence [Verified]:** State test 142; `--nonfinite-save-probe` under ASan/UBSan;
  `worklogs/STATE_HOST_HARDENING_0.9.10.md`; `src/SerializedXml.h` and the three session/one preset
  XML writer call sites. Audible policy context: ADR-0009 and KI-029.
- **Problem / symptom:** host/text writes can leave numeric NaN in APVTS or cached A/B trees.
  Saving reaches JUCE's `serialiseDouble`, which converts NaN to int before its eventual text path;
  UBSan aborts even though the unsanitized writer commonly emits `nan`.
- **Root cause / formation:** accepted non-finite parameter behavior flowed into a general numeric
  formatter with an unsafe integer fast-path predicate. The earlier review coupled serialization
  safety to the still-open audible policy; a narrower text-preserving repair is possible.
- **Fix / why:** spell numeric NaNs with JUCE's floating String constructor on a private XML copy.
  The XML text, finite encoding, live readback and restore rules stay unchanged. No default/last-value
  policy is selected at ingress or in DSP.
- **Prevention:** test both state-call threads, root/slots/preset writers, signed NaN and repeated
  finite/invalid cycles; compare finite XML bytes and check unchanged live values. The original
  sanitizer reproducer is the negative control. KI-029's audible behavior remains an owner decision.

## INC-015 — A nested release cleared a band move before its gestures finished opening

- **Date:** 2026-10-22 (PR #168, including its review correction); 0.9.10 development. **Affected:** verified on tagged
  0.9.9. **Severity:** Medium (unbalanced host gestures and an unintended Solo change).
- **Evidence [Verified]:** State test 143; `--nested-release-probe`; the current worklog;
  `SpectrumImager::mouseUp`. Existing action-lifetime decision: ADR-0050.
- **Problem / symptom:** a host listener reenters mouseUp from the first pin's beginChangeGesture
  during a band move (drag or in-press wheel). Both pin gestures can remain open and release can
  toggle Solo unexpectedly; the original test fails eight checks.
- **Root cause / formation:** mouseUp cleared the identifiers owned by an in-progress scoped
  gesture action. The initial guard then discarded the only delivered release. Its test supplied
  a second release and cancellation before checking closes, concealing that incomplete repair.
  JUCE's cached button is up after a real release, so the editor's cached-down/OS-up reconcile
  cannot recover it.
- **Fix / why:** retain the first release and replay it after the outer drag, routed-wheel or
  release event has finished consuming the identifiers. Normal mouseUp processing keeps release
  actions distinct from stale-state cancellation. Event-depth accounting prevents a nested event
  from draining early; safe component pointers guard the completion callbacks. This stays on the
  same message-thread call stack (PR #168 review correction, 2026-10-22).
- **Prevention:** sole-release/control cycles cover drag and wheel startup, exact gesture counts,
  Solo, subsequent Undo, close reentry, stale cancellation and a nested event during a store.
  The initial PR guard fails the sole-release reproducer; no broader input model changes.

## INC-016 — Slow dependency downloads exhausted validation job budgets

- **Date:** 2026-10-22, Build & Validate #1777, attempt 1.
- **Symptom:** `linux` and `sanitizers` reported cancellation during stack-parity tests and
  memcheck, although the owner had not cancelled them.
- **Cause:** the configured 40/60-minute job limits expired. Dependency setup consumed 35:21 and
  45:36; Azure's Ubuntu mirror fetched packages at about 33–41 kB/s. The independent macOS
  Rosetta assertion did not cancel these jobs; there is no matrix fail-fast or `needs` edge.
- **Correction:** the CI composite action selects Ubuntu's official HTTPS archive for the exact
  Azure entry in the hosted runner's mirror list before dependency installation. Priorities and
  other entries survive; containers with no list are unaffected.
- **Regression:** the helper's eight fixture checks execute before use in the same composite
  step. Restoring the old preference with a no-op rewrite fails three checks. No test gate or
  timeout was relaxed. The Rosetta assertion has its own investigation in the worklog.

Evidence [Verified]: `.github/workflows/build.yml` (`linux`/`sanitizers` timeout values),
`.github/actions/setup-linux-build/action.yml`, `scripts/configure-ci-apt-mirrors.sh`,
[run #1777](https://github.com/skyRolly/Anamorph/actions/runs/39846676802) (attempt 1 logs),
`worklogs/STATE_HOST_HARDENING_0.9.10.md` (CI follow-up).

## INC-017 — Preset-transition test inspected a deferred load before completion

- **Date:** 2026-10-23 investigation of Build & Validate #1783 (2026-10-22 UTC), attempt 1.
- **Symptom:** the macOS Rosetta x86_64 self-test step exited 1: State test 39 failed its preset
  index, name and parameter checks twice (6 failures in 5741 checks). Both DSP runs and the native
  arm64 state run passed; the other applicable jobs passed.
- **Cause:** a concurrent host save's durable capture holds `soundReplacement`, so the approved
  command gate queues `load(index)` rather than waiting. Test 39 ignored that result and inspected
  state before the queued load completed. This is a test timing defect, not a merge regression or
  runner outage: #1781's tip, #1782's tested merge and merge `34baa50` share tree
  `9982e713a85800a41707ba80659703cbd89cdd2a`; test 39 is also unchanged from 0.9.9. #1781/#1783 used
  macOS image `20261013.0424.1` and AppleClang `21.0.0.21000101`. #1782 ran the Linux merge check,
  not the full platform matrix.
- **Correction:** await the loader's final successful completion exactly once and drain deferred
  work through the existing retry door before inspecting state. All original identity, parameter,
  serialized-state and audio-finiteness assertions remain; production code and CI gates are unchanged.
- **Regression:** hold a real host save at the existing `insideDurableCapture` seam before the
  second preset on each lap. Assert deferral and no premature completion, release it, then require
  completion within the existing bounded poll. The original immediate assertions with this seam
  reproduced the failure locally (exit 1, 12 failures in 86 checks).

Evidence [Verified]: `tests/state_tests.cpp` (`testPresetTransitionsUnderConcurrentSaves`),
`src/PresetManager.cpp` (`load`), `src/PluginProcessor.cpp` (`copyStateWithRawValues`),
`src/StateCommandGate.h`, ADR-0036 §31,
[run #1783](https://github.com/skyRolly/Anamorph/actions/runs/39869995936),
[run #1781](https://github.com/skyRolly/Anamorph/actions/runs/39860147164),
[run #1782](https://github.com/skyRolly/Anamorph/actions/runs/39860152760).

## INC-018 — Release startup omitted nested Actions read permission

- **Observed / repaired:** 2026-10-30 (Asia/Shanghai), 0.10.0 draft preparation.
- **Symptom:** the annotated tag's Release run failed at startup with zero jobs; GitHub rejected
  optional macOS consumers requesting `actions: read` from a caller allowing `actions: none`.
- **Cause:** native static validation checks every nested permission request before `if` selection.
  Existing routing fixtures modeled job selection but did not enforce the caller permission ceiling.
- **Repair:** PR #185 grants contents/actions read only to the reusable Build caller. The production
  routing guard now rejects the original missing grant and a disabled child requesting write.
  Full Build/merge/security checks and native Release rehearsal pass. No product code or gate changes.
- **Delivery:** preserve the existing tag at `cd70a0b`; use its exact successful main-push CI run
  40915335616 (build 1940) and the original tagged validator/assembler. Local draft creation worked,
  but the upload host returned 401; scoped recovery run 40926100598 filled only the existing private
  draft, after checking tag/source CI/draft state. All 11 assets were downloaded and verified.

Evidence [Verified]: [startup failure](https://github.com/skyRolly/Anamorph/actions/runs/40915398330),
[PR #185](https://github.com/skyRolly/Anamorph/pull/185),
[native rehearsal](https://github.com/skyRolly/Anamorph/actions/runs/40917857916),
[asset recovery](https://github.com/skyRolly/Anamorph/actions/runs/40926100598),
`worklogs/RELEASE_READINESS_0.10.0.md`. The ADR-0059 annotated bare-tag convention and
rehearsal/no-creation guard remain unchanged; the recovery uploader only fills an existing draft.

## INC-019 — Non-finite processor targets caused sustained audio loss

**Fixed in the 0.10.0 P1 candidate, PR #187; Accepted ADR-0067, owner approved 2026-10-30.**
Every processor snapshot load now substitutes its immutable declared default when its raw
atomic is non-finite, before integer/enum/Boolean conversion. Existing setters, parsers and
numeric readback remain; finite endpoints already produced by ingress remain endpoints.
Text formatting guards the same unsafe conversions. A private restore copy resolves an
unusable `value` from authoritative usable `raw` before JUCE notifies it; final exact raw,
valid finite bytes and parser acceptance are unchanged. The numeric-NaN writer fix is retained.

The original audio diagnostic failed 24/288 checks on the old production code. State 146 now
requires audible finite output and exact default-twin output for actual non-finite raw values;
State 147 covers all 36 parameters, three ingress routes, both modes, reset/re-prepare,
unchanged readback and repeated session/preset/A-B restores. Direct-engine DSP 64/74 remain
unchanged. Output Gain targeting 0 dB and Density targeting 0.5 are explicitly approved audible
consequences. Final-source CI and targeted owner-attested human validation completed before
normal Release 5 created the replacement draft. Exact execution and approval scope:
`worklogs/RELEASE_READINESS_0.10.0.md`.

### Historical KI-029 record before the fix

The following measurements and proposal status describe the original candidate, not the fixed
PR #187 source. They are retained without rewriting historical observations.

#### KI-029 — a non-finite parameter value mutes or changes several controls while it is present

**0.10.0 replacement proposal (2026-10-30):** [ADR-0067](architecture/design-decisions/ADR-0067-finite-processor-parameter-snapshots.md)
is Proposed, not implemented or approved. The new opt-in real-processor audio diagnostic
reproduces 24 sustained-mute failures in 288 checks. The formatter repair below remains intact;
this issue stays open until approved semantics and full regression evidence establish closure.

A parameter can hold a value that is not a number: JUCE's value-box and host text parsers accept the
text "nan", and a host (or a damaged automation lane) can send one. The value reaches the audio engine
unchanged. While it is present, measured through the processor: **Width, Haas Delay, Chorus Rate /
Depth, Output Gain and the multiband widths and crossovers mute** (the engine's self-heal zeroes the
non-finite output), **Mix plays fully wet**, and the self-heal's reset **discards the Level-Match
gain**. Mono Maker Freq is the exception: its range turns NaN into 500 Hz. Nothing latches — each
recovers within one block (or one smoother ramp) of a valid value — and no non-finite sample ever
reaches the host. The two glides that did latch (Velvet density, and the Mono Maker cutoff through the
engine API) are fixed.

- **Why it is not fixed here:** the stateless fix (a non-finite value treated as the parameter's
  default where parameters enter the engine) was measured and removes every mute, but it decides what
  a NaN value *means* — an Output Gain NaN would play at 0 dB — which ADR_POLICY makes an owner
  decision. The text parsers accepting "nan" belong to the same decision.
- **Serialization sub-defect repaired in 0.9.10 development:** pinned JUCE 9.0.4 still converts
  numeric NaN to an integer in `serialiseDouble`. The real session-save reproducer aborts under
  UBSan on that conversion. `SerializedXml.h` now spells numeric NaN on a private writer copy,
  preserving the existing XML text and restore rules without editing the live APVTS or cached slots.
  State test 142 covers session and preset writers. This does not resolve the audible issue above.
- **Restore limitation:** a malformed `value="nan"` with usable `raw="0.71"` still notifies NaN
  during `replaceState` before finishing at the finite raw value. Choosing a new ingress policy is
  still an owner decision; the formatter repair does not conceal that window.
- **Evidence [Verified]:** `worklogs/NONFINITE_PARAMETERS_AND_F13.md` §B–§C and §S10 (historical);
  `worklogs/STATE_HOST_HARDENING_0.9.10.md` (current trace, sanitizer reproduction, owner alternatives);
  State tests 123, 128 and 142; ADR-0009, Implementation note 2026-09-24.

## INC-020 — An older restore tail overwrote newer preset metadata

**Fixed in the 0.10.0 P1 candidate, PR #187; Accepted ADR-0068, owner approved 2026-10-30.**
A synchronous latency callback could start/join a newer background restore and pump adoption.
The newer sound survived, but the resumed older tail replaced its preset name. The real
production callback diagnostic measured 30 checks / 4 metadata failures; callback saves passed.
An `adoptingRestore` early return was rejected because it instead broke fixed-point saves.

Both message-thread restore application paths now commit all Settings, A/B, Undo, preset
metadata and final publication before latency delivery. Delivery also requires no enclosing
state command or pending restore; the existing atomic request waits for the safe timer door.
No old restore writes follow the callback. State 148 retains the original assertions and adds
inline/background, repeated, pump/no-pump, callback-save, metadata and non-blocking lock-admission
coverage (initially 1778 checks / 0 failures locally). A callback that only publishes a background
restore and returns exposed 54 failures in 2011 checks against that first implementation:
the outer save could read older metadata. The drain now rechecks after notification and applies
the new restore in a fresh scope; all 2011 checks pass. State 43 retains immediate engine priming and checks
the newly deferred host report. No new lock, wait, thread or atomic ordering is introduced.

F9's metadata defect is corrected; RISK-009 remains open on the distinct JUCE listener-lock
residual and separately characterized outer-held lock edge. No supported-host deadlock has
been demonstrated. Final-source CI and targeted owner-attested human restore/PDC validation
completed before the normal Release 5 draft replacement. Evidence:
`worklogs/RELEASE_READINESS_0.10.0.md`.

## Adding an incident

Create the next `INC-NNN` only when backed by a commit/PR/test/README. Use the template above;
cite evidence with a confidence level; cross-link the relevant ADR. Do not fabricate dates —
use the fix-commit date or mark `[Unverified]`.

## INC-021 — A direct A/B switch discarded a completed edit's Undo step

**Integration follow-up:** NR-022 is integrated through #196 at `49958aed942a2e5eefb602e151d4d8c2ac461c41`.
The implementation-pending status below is its historical 2026-10-31 checkpoint;
the existing 0.10.0 draft remains unchanged.

**Status:** implemented and locally validated on the NR-022 review branch;
not yet merged or included in the existing 0.10.0 draft. Recorded 2026-10-31
(Asia/Shanghai). Evidence: commit `0e5e644`, roadmap NR-022, State test 149.

A parameter gesture could finish before the 24 Hz coalescer polled. A→B→A
preserved the edited sound in slot A but lost its Undo entry: the switch's
`syncCommitted()` cleared pending gesture bookkeeping without first committing
that completed edit. The old global-review candidate was reproduced against the
current processor: 10/126 assertions failed; the pre-polled controls passed.

The switch now invokes the already-adopted coalescer under its existing admission
lock before leaving the outgoing slot, after the same-slot no-op check. This
restores Accepted ADR-0008's per-slot history contract with no audio-path, schema,
parameter, threading-model or latency change. State 149 cycles both switch APIs,
checks separate B history/step counts and proves automation and empty gestures
remain outside user Undo. All 126 checks pass; full local Release suites pass
945 DSP / 10,953 state checks and Linux VST3 pluginval both modes ×3 passes.

The coverage lesson is that a correct deferred-transaction close is not proof of
a correct direct command. Native CI and review are independent of these local
results; original owner attestations are not retroactively assigned to new code.

## INC-022 — Editor command resumed after synchronous editor destruction

- **Date:** 2026-11-02 (fix `bdeeadb7f4430107223f374b748075e4dc37180e`).
  **Integrated:** owner-approved #208 at `a78b73334dbbbd70dc6ab6de9fd155643983d1f6`.
  **Affected source:** baseline `06527b1` and unchanged 0.10.0 draft `4c13688`.
  **Severity:** High; deterministic source-level use-after-free, native host incidence unmeasured.
- **Evidence [Verified]:** NR-024 / former KI-033, State154,
  [source/control provenance](../worklogs/engineering-review/editor-command-lifetime.json)
  and [final-head validation](https://github.com/skyRolly/Anamorph/pull/208#issuecomment-6578269855).
- **Problem/symptom:** Undo, Redo and A/B called processor actions that notify parameter
  listeners synchronously. A listener could destroy the editor before the action returned;
  the callbacks then wrote animation/display fields through freed `this`.
- **Root cause/formation:** the component-owned closure also dies with the editor. A weak
  pointer kept only inside that closure is insufficient once execution resumes; a reference
  to its captured handle still dangles. Original and captured-reference-mutant probes each
  produce ASan UAF for all three commands while the processor remains alive.
- **Fix/why:** copy a weak editor handle onto the callback's stack before calling out,
  check it before the processor action and again before subsequent UI accesses. Preserve
  the completed processor/history transition; cancelling it or changing event scheduling
  would alter unrelated behavior. No new threading, state, parameter, DSP or latency contract.
- **Prevention:** State154's115 focused checks drive actual component-owned callbacks,
  ordinary display refresh, synchronous close, stale copies and repeated reopen/history
  cycles. Corrected ASan probes exit0 with leak detection enabled. Full source-scoped CI
  and completed memcheck remain separate evidence; native/manual acceptance is owner-deferred.
  The old draft is not repaired by this integration. Continue bounded teardown probes at
  other notifying GUI entry points without assuming they share the defect.

## INC-023 — Restore callouts resumed after the editor closed

- **Date:** 2026-11-03. **Source baseline:** integrated main`29150f3`.
  **Correction:** commit`b537596`, integrated through owner-approved PR #209 at
  `0d395366237ac0b5ae10f74be644de3835a8f104`; KI-034 is closed for current main.
  **Severity:** High; deterministic source-level UAF, native incidence unmeasured.
- **Evidence [Verified]:** NR-025, State155 and the
  [callback record](../worklogs/engineering-review/gui-restore-lifetime.json).
  A real off-message-thread restore is adopted by the actual preset menu or timer;
  its synchronous latency listener deletes the editor. Original ASan faults in
  both post-adoption paths while restoration completes independently.
- **Root cause:** `showPresetMenu` reads processor state via freed `this` after
  adoption; the timer accesses Undo/processor fields after its poll adopts state.
  Existing NR-024 guards protect different entry points. The preset click's raw
  capture additionally lets a copied dead-editor callback enter the method again.
- **Correction/alternatives:** stack-local weak editor handles checked immediately
  after both callouts, plus a stack copy of the preset click's captured weak handle.
  Preserve processor-owned restoration/latency; cancelling it or rescheduling all
  notifications changes existing contracts and does not address ownership locally.
- **Prevention:**79 display-independent focused checks plus32 explicit popup-control
  checks, each case repeated twice. Original ASan fails both paths; independently
  removing either guard or restoring the raw stale callback restores a UAF.
  Unconditional-return mutants fail the live timer/popup continuation controls.
  Corrected targeted ASan exits0; complete cross-platform sanitizer CI remains
  separate. The distinct pinned-JUCE wheel failure is NR-026/KI-035, still unfixed.

**Parameter-trigger follow-up (NR-028 / PR #211, unmerged):** the same protected
callouts are also reached when adopting displaced sound notifies Width listeners.
The parallel production guard fix is superseded by integrated #209. State157 now
executes same-processor A→B→C→B through both real callbacks, retaining live and
destructive controls, metadata/Settings completion, saved A/B sounds and editor
reopen checks. Skipping final adoption and truncating the return leg both fail.
No separate production fix or integration is claimed by that test-only follow-up.

## INC-024 — Scale callback resumed after synchronous editor destruction

- **Date:** 2026-11-02 (implementation `15a8995a89bd4718bc650b276ad418aa8e2eeca7`).
  **Status:** source correction implemented in NR-027; the owner authorized PR #210
  integration subject to mandatory CI. The execution register records the actual merge.
  The unchanged 0.10.0 draft contains the original scaling methods.
- **Affected source:** baseline `29150f312ec4a43ec85f35e61028d8338057d927`;
  priority P1. The reproducible lifetime violation is verified; supported-host incidence is unknown.
- **Evidence [Verified]:** State156, 741 focused checks, and
  [source/control provenance](../worklogs/engineering-review/gui-scale-callback-lifetime.json).
- **Problem/root cause:** host DPI, timer-driven scale/mode changes, and the Advanced
  button reach the real `applyUiScale` method. `setSize` or `setTransform` synchronously
  notifies the parent; the controlled parent can destroy the editor before the call returns.
  The old method then reads `openGLContext`, or the timer continues accessing destroyed
  controls. Original actual-editor ASan controls report UAF in all four entry paths.
- **Correction:** a stack-owned `Component::SafePointer` is checked after each operation
  that can notify the parent. The timer holds its own stack guard and returns after either
  scale application if the editor was destroyed. Removing each guard restores a sanitizer
  failure; suppressing the scale/layout work fails live-editor controls. Processor state,
  parameters, latency, DSP, and event dispatch are unchanged.
- **Validation/limits:** corrected actual-editor controls pass four close and four live
  cases with ASan leak detection enabled; State156 also checks layout, transform
  composition, parameter/latency invariants and reopening. Only the Editor, JUCE OpenGL,
  and probe translation units were instrumented. This is not DAW or native visual acceptance;
  owner-deferred native requirements remain outstanding. KI-036 is corrected in this
  source change; the unchanged draft and actual integration status remain separate.


## INC-025 — SpectrumImager synchronous callback teardown (NR-029 / KI-037)

**Resolved on main:** owner-authorized PR #212 merged as `82c98e45984f5c7bc0f953340622f90523957780`; the unchanged 0.10.0 draft predates this correction. On source baseline
`29150f3`, a parameter listener can delete the editor during imager mouse helpers
or gesture dispatch. Resumed component/callback accesses use freed state; nested
gesture close can also precede the outer begin reaching the processor listener,
leaving later edits without valid Undo ownership. Original store/end/add/band-move
ASan failures and begin/next-edit assertions are retained in the evidence ledger.

The integrated correction copies required callback/processor state onto the stack, checks weak
component lifetime after synchronous callouts, and completes gesture cleanup after
begin dispatch returns. Preserve completed processor writes and correct Undo;
selected nested topology actions cancel before stores rather than commit partial
count/solo state. Current probes include resets, Return-key frequency commit,
solo/removal and wheel helpers with exact gesture/history oracles. TESTING states
the remaining phase/routing gaps. The historical provisional KI-035 is reconciled
to unused KI-037. At the #212 checkpoint, the separate NR-026/KI-035 pinned-JUCE
Slider scope was still unfixed; its subsequent B2 disposition is recorded in INC-026.

No DSP, parameter/schema, latency, threading protocol, dependency or release change
is included. Headless/sanitizer results are not native GUI acceptance; it remains
owner-deferred. See [control provenance](../worklogs/engineering-review/spectrum-imager-lifetime.json).


## INC-026 — Knob Wheel callback teardown and gesture ownership (NR-026 / KI-035)

**Current disposition — 2026-11-06 (Asia/Shanghai):** the owner reviewed and authorized #222; reviewed head `5888bb65` is integrated on main at `2b256e90`. The previously confirmed standalone Slider-scope and held-Knob continuation defects are resolved within the executed surviving-processor component contract. A fresh actual-main build passes 945 DSP / 2,443 focused checks, including 83 two-cycle cases (166 observations). Applied values, exact host-route Begin/End, real Undo/Redo and reopened state survive editor destruction. Begin-time teardown refuses an unapplied edit and closes once; no-edit events add no meaningful history. The two typed-commit-plus-notch rows retain two balanced pairs in one named Undo action.

The [new execution record](../worklogs/engineering-review/post-b2-integration.json) binds integrated source, compiler/link commands, verified disposable paths, binaries and raw outputs. Post-merge main CI is separately tracked by Build 42218768056, CodeQL 42218768047 and MSVC 42218768022; its actual outcomes must be read rather than inferred from the reviewed head. Original NR-026 and rejected B1 ledgers are unchanged. The State header's obsolete no-interaction description is corrected without changing executable statements or line coordinates. Native DAW behavior, global focus/usability and simultaneous processor destruction remain unmeasured; no release acceptance follows.

**Historical implementation checkpoint before #222 integration:**

**Status:** B2 correction on an unmerged implementation branch; main remains affected.
The owner approves ADR-0072 B2 architecture in the current assignment (recorded
2026-11-06 Asia/Shanghai). That decision does not merge or release the implementation.

JUCE 9.0.5 standalone Slider Wheel scope cleanup accesses destroyed storage when
parameter notification deletes the editor. Held Wheel resumes into destroyed Knob
banking state. Historical original-source ASan witnesses and rejected B1 results
remain intact: B1 also loses held End/Undo and reaches unsafe press/release scopes.

B2 source `f9d8cbd3` uses a stable binding/event record, exact-once gestures,
processor-owned endpoints/history, synchronous framework-boundary staging and early
editor detachment. Post-write weak-handle bank completions preserve actual feedback
and drag anchors. Real text parsing, drag mappings, wheel routing and coalescing
remain existing behavior. No JUCE pin, parameter/schema, latency or DSP change.

The [implementation record](../worklogs/NR026_OPTION_B_REVIEW.md) and separate B2
bundle retain local full/focused/partial-ASan observations, seven detected incorrect
source controls and original/corrected anchor results. A clean sanitizer exit alone
is insufficient: missing/duplicate End, lost/wrong history and lost continuation
all fail surviving host/processor assertions. Final-head CI, separate PR review and
merge permission remain necessary. Native host incidence and processor destruction
inside notification are unmeasured; no release risk is accepted.

## 2026-12-14 integration status reconciliation

The following observations describe earlier source identities. Their integrated
corrections do not establish named-host, musical or release acceptance.

- **KI-039:** at a 1.536 MHz working rate, the old Dimensional float clock's
  measured eight-period averages were 0.383802, 0.479311, 0.635066 and
  0.737673 Hz for Subtle, Classic, Wide and Lush; Classic's nominal rate was
  0.50 Hz. The block-partition dependence and measurements are retained in the
  [original clock investigation](../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md#independent-clock-recheck-2026-12-05-utc).
  PR #264 integrated the accepted double clock at
  `adeb79df5d4b01a3dbb36839804fe23fc2271d94` under ADR-0082. Actual host timing,
  transitions and musical evaluation remain separate.
- **N2-01 / V2-01:** the old H4 skipped recursive dry crossover state at full
  Wet and produced a measured low-frequency Mix re-entry transient. Test 25's
  aggregate RMS criterion was not a universal reconstruction guarantee. The
  [decision packet](../worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md) preserves the
  original oracle. PR #263 integrated the accepted H4 recovery at
  `48896891b82e3a32019b20d129943857991c391c`; host reconstruction, transitions
  and PDC remain separately unverified.
- **N2-05:** the [original numerical audit](../worklogs/dsp-numerical-audit-0102/original/REPORT.md)
  describes the former Mix-zero and recovery failure. PR #265 integrated the
  bounded recovery and destination authority at
  `20a50500e66a3d6bb1d60001dcaee5366cd4cdda` under ADR-0075. The historical
  reproduction is not execution on current main; actual host recovery remains
  a separate acceptance requirement.
- **N2-09:** the [original trace](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/shipping-trace-70bb-results/README.md)
  records a finite-operand interior Enable interpolation overflow on reviewed
  `70bbdc22`. PR #267 integrated the bounded correction at
  `c18680e32054a05cb47e87a4883b791595d744fa`. N2-08's deferred wider LR4
  arithmetic is a distinct open issue and remains subject to HD-15 and HD-37.
