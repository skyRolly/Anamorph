# KNOWN_ISSUES.md

KI-034 is resolved through #209 at `0d395366`; see INC-023.
KI-033 is resolved on main through #208 at `a78b733`; see INC-022 in
[POSTMORTEMS.md](POSTMORTEMS.md). The unchanged draft retains the old callbacks.

KI-035 / NR-026 is resolved on main through #222 at `2b256e90` within the verified surviving-processor component contract. See INC-026 and the [post-integration record](../worklogs/engineering-review/post-b2-integration.json). Native DAW behavior and simultaneous processor destruction remain separate unmeasured limits, not a universal teardown-safety claim.

KI-039, N2-01/V2-01, N2-05 and N2-09 were addressed on main; their original
measurements, integration identities and remaining native acceptance limits are
retained in [POSTMORTEMS.md](POSTMORTEMS.md#2026-12-14-integration-status-reconciliation).

N2-04 (P3) was integrated through PR #243. The existing self-heal preserves
finite conditioned dry history and sanitizes invalid ring slots.
[Controls and limits](../worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md).

N2-06 (P3) is addressed in this source by PR #244. At exact Mix=1 with
finite operands, the engine selects Wet directly and retains the historical
interior and invalid-operand arithmetic.

N2-07 (P3) is addressed in this source by PR #245. The Drive stage
preserves finite saturation at blend=1 in its settled, smoothing and
held-envelope paths. Interior coefficients and invalid operands retain
the historical expression. See ADR-0003 and the focused Drive regression.

N2-08 (P3 review assessment): after an extreme but finite input at a high
crossover frequency, a finite wet LR4 state can overflow an intermediate
subtraction on the next finite sample. In the measured two-channel full-wet
case this produces non-finite Multiband output and the existing self-heal zeros
the affected block. A diagnostic widening of that one copied-state step yields
finite, representable results for its first sample. This is a separate wet-path
numerical defect, not the H4 dry-state transient; no production correction is
included. [Reproduction and limits](../worklogs/h4-review-followup-0102/README.md).

**Only currently-existing, confirmed problems/limitations.** Resolved or historical issues belong
in `POSTMORTEMS.md`, not here. Each entry is evidence-backed (constraint C7). When an item is
fixed, remove it here and (if notable) add a `POSTMORTEMS.md` entry.

**Historical sync: 0.10.0 P1 draft replacement, 2026-10-30.** KI-029 is fixed in PR #187 under
Accepted ADR-0067 and moved to INC-019 in `POSTMORTEMS.md`; original failure measurements
are retained there. State tests 146/147 guard the production finite-default boundary and
restore window; numeric-NaN writer coverage remains State 142/INC-014. The original
candidate's manual approval is historical. Final-source CI and targeted owner-attested
human checks of the changed P1 behavior are complete; normal Release 5 produced the
verified unpublished replacement. Evidence: `worklogs/RELEASE_READINESS_0.10.0.md`.
The following dated sync records the earlier issue inventory.

Version-synced to **0.9.9** (PR #156, 2026-09-27). **0.9.9 added four issues**, all found in that PR's
review: **KI-029**, a non-finite parameter value (open), and **KI-030**, **KI-031** and **KI-032**, each
fixed in the same change set and kept as a RESOLVED row with its record. **KI-029 is a reused number:**
the 0.9.7 change set filed a different KI-029 — a preset loaded while automation was moving a control
read *unmodified* against the wrong sound — and fixed and removed it in the same change set
(`POSTMORTEMS.md` INC-013, ADR-0036 §18); every reference to KI-029 dated before 2026-09-24 means that
one. The 0.9.7 and 0.9.8 syncs were not recorded in this header, and the history supplies them: 0.9.7
filed and removed that first KI-029 and amended KI-027 (ADR-0034); 0.9.8 closed **KI-010** (2026-09-13).
Net for 0.9.9: **four issues added (one open, three resolved in place), none removed.**

Prior sync: **0.9.6** (the standing engineering review, rounds 1 and 2). **Round 2 added
one issue** — **KI-028**, a lost mouse release leaving the value box's host gesture open, found by
reviewing round 1's own fix — and **corrected KI-027 on four points** after re-verifying it against
the pinned JUCE: the expensive branch needs oversampling to have been selected by hand (it is not a
host parameter and defaults to Off), its rate is bounded at one dispatch per parameter per block,
the priority inversion is mitigated by `PTHREAD_PRIO_INHERIT` on Linux/macOS but not on Windows,
and **two of the candidate fixes recorded for D-1 are refuted** (the editor's 24 Hz poll does not
exist with the editor closed; an `AsyncUpdater` reproduces the same `postMessage`). Round 2 also
fixed a defect that was never filed here because it was found and fixed in the same round: a
non-finite value in a session or preset (`value="nan"`) was adopted as parameter state and silenced
the plug-in permanently. Round 1 **added one issue**: **KI-027**, the audio-thread latency re-report under host automation of Drive/Algorithm —
a confirmed defect whose fix (deferring the notification off the audio thread) was a
threading-model change gated on Architecture Review, so round 1 filed it here rather than silently
fixing it — **that gate has since cleared: decision D-1 was approved by the maintainer and
implemented in round 4**, as KI-027's RESOLVED banner below records; the same finding exposed drift between `docs/architecture/LATENCY_MODEL.md` ("the message
thread updates PDC") and the actual JUCE listener dispatch, which the entry records. The round
**removed none**, and its six fixed defects (the post-prepare glide, the oversized-block
overrun, the correlation-meter NaN latch, the absent-PARAM restore leak, the wrong-typed A/B
slot corruption, the gesture-less value-box drag) were never filed here — found and fixed in the
same round, per the same rule the A7-9 note below applies. KI-010 gained a dated correction (a
third gesture-less path existed and is fixed); KI-026's status line now carries the twin-dump
scope qualifier. Net for 0.9.6: **one issue added, none removed.**

Prior sync: **0.9.5** (the A7 performance programme). That round **added one issue**:
**KI-026**, the x86-64 ISA floor. It is the first entry here recording a limitation that was
*chosen* rather than discovered — ADR-0031 compiles the Linux binaries and the macOS `x86_64` slice
`-march=haswell` for a measured −17.2 % of the engine's instruction count with the output
bit-identical, and the price is that pre-2013 Intel / pre-2015 AMD hardware raises `SIGILL` inside
the host. The three A7-9 gate repairs in the same version removed no entry and added none: the
defect they fixed (three Amount-0 fast paths that were unreachable after a ramp-down) was never
filed here, having been found by measurement in the same programme that fixed it. Net for 0.9.5:
**one issue added, none removed.**

Prior sync: **0.9.4** (the JUCE 9.0.0 → 9.0.1 dependency upgrade, ADR-0026, plus the
C++ standard 17 → 23 migration, ADR-0027 — **no issue added or removed**: the only `src/` change
is one added `#include`, engine output bit-identical across both the two JUCE versions and
C++17 vs C++23, and
the two known issues whose mechanism lives in JUCE (KI-013, KI-019) were re-verified byte-identical
there, so neither is fixed upstream nor regressed). The same version also moves the macOS CI job
off the **deprecated** `macos-14` image to `macos-latest`, and the four
`-Wimplicit-int-float-conversion` diagnostics AppleClang 21 then raised on pre-existing code are
**fixed** (an explicit `(float)` cast at each site; the three translation units compile to
byte-identical machine code, so nothing observable changed) — likewise **no issue added or
removed**, and no new limitation to record here. Both are described in
`docs/procedures/CI_CD.md`. The same version's **CI/validation round** then removed one issue:
**KI-014** "The macOS AU is shipped but never validated automatically" — the macOS job now runs
the full pluginval release gate against the AU as well as the VST3 (same strictness, both modes
×3, against the packaged bundle), so the coverage gap the entry recorded no longer exists. No
issue was added by that round: the residual — the gate is **pluginval**, not `auval` — is
recorded as scope in `docs/procedures/CI_CD.md` §"Known coverage limits" and as the narrowed
RH-F3, not as a limitation of the product. The same version's **engineering-roadmap round** then
added one: **KI-023**, the Linux glibc floor. It records a limitation that has been true since the
CI image moved to Ubuntu 24.04 and was simply never measured — the round that measured it also
gated it, so it can no longer rise unnoticed. The same version's **hover-occlusion round**
(2026-08-19) added **two more**, both found by the measurement that verified the fix rather than by
reading: **KI-024**, the Settings / About / Save Preset overlays occlude exactly as a drop-down does
and were not covered by that fix, and **KI-025**, the micro-animation idle gate could seal on a
control that was still lit. **Both were fixed in the same version (2026-08-19) and are removed from
this file per the fixed-item rule above** — the overlay case by a general per-widget occlusion test
that derives what counts as an overlay instead of listing the three, and the idle gate by giving its
"nothing can move" condition the second half it was missing. Net for 0.9.4 so far: **two issues
added and the same two removed**, plus KI-023.
**Drift corrected in the same round (`DOCUMENTATION_LIFECYCLE_POLICY` C6):** the summary table
below stopped at KI-022, so **KI-023 had a full entry but no table row** since it was filed on
2026-08-18. The row is added here alongside the two new ones; no other content changed.
Prior sync: **0.9.3** (six GUI interaction fixes plus an equal-width Widen row — the Multiband add-split preview line, the
unified pop-up dismissal shield, pop-up lifetime across a hidden, destroyed or backgrounded window,
two menu-rendering fixes and the Tooltips on/off transition —
**five issues added**: KI-018, the dismissing click still counts toward JUCE's double-click run;
KI-019, the app-switch pop-up dismissal is inert on Linux/X11; KI-020, the dismissal guarantee
is per-instance where pop-up modality is process-global; and, from the 0.9.3 **installer** work,
KI-021, a Linux per-user install leaves an existing system-wide one in place, and KI-022, the macOS
package no longer follows a bundle the user moved out of its standard location).
Prior sync: **0.9.2**
(preset drop-down lifetime/crash fix, factory-preset identity, the
`Window Size` → `UI Scale` label and the installer component titles — **one issue added**: KI-017,
macOS suppresses key auto-repeat for letters and digits in any focused text field, which is an OS
text-input behaviour rather than a plug-in defect; **no issue removed** — the crash fixed this
cycle was never filed here, it was reported directly by the maintainer). Prior sync:
**0.9.1** (manufacturer-code change, ADR-0023 — **one issue added**: KI-016,
sessions saved before 0.9.1 report the plug-in as missing because the AU manufacturer field and
the VST3 class UID changed; no issue removed, no status moved, and the DSP is bit-identical to
0.9.0). Prior sync: **0.9.0** (release-prep, 2026-07-24, PR #87 + the installer/packaging rework
PR #89 — no plugin code changed since
0.8.12 (the JUCE 9 bump is proven bit-identical), so no issue's status moved except one issue
**removed**: KI-005 "No graphical installer" — 0.9.0 ships a Linux install script (inside
the zip), a Windows Inno Setup installer and a macOS .pkg, all installing system-wide with
component selection on Windows/macOS (unsigned until RH-PR-3/5; `docs/procedures/PACKAGING.md`
§Installers). Previously verified against repository HEAD `64e87c4` (post-0.8.12
content re-audit), synced to the **0.8.12 release** (changelog-dated 2026-07-22, PR #79
performance Wave 6 + PR #80 GUI interaction fixes — one issue **added**: KI-013, the
release-outside stuck-press reconcile is inert on macOS
(JUCE's realtime query returns cached button state there); no issue removed. The **0.8.11 release**
of 2026-07-20 (PRs #60/#61 — the ADR-0015 crossover-follower fixes; PRs #62/#76 — performance
Waves 3–5; PR #63 — RH-PR-2 build hardening) added and
removed none). Prior sync: the **0.8.10 release** (finalized 2026-07-14, PR #59 — undo/redo forced-duck dry-fill + rapid-swap
robustness, multiband flat recombination, adaptive `FrameClock` GUI refresh, plus the pre-merge
correctness round: split-drag pitch-shift fix, Band Solo alt-click exclusive solo, Option-reset
undo fix — the last of which surfaced **KI-010** (typed value-box entry still bypasses undo, same
mechanism, reported not fixed) — and the second correctness round: the split-drag transition
rework — final design after five measured rounds: a slew-limited cutoff smoother under a
frequency-proportional R(f) = 4·max(1, f/300) oct/s cap (ADR-0015 final + slow-drag fix: normal
drags track 1:1, a small controlled FM above the cap — the 1.25 oct/s "inaudibility" follower +
release consolidation was rejected for interaction latency, and the interim flat 4 oct/s cap
for the slow-drag regression) plus a discrete-jump bank crossfade, recorded as the **KI-012**
limitation
(artifact-free fast IIR tracking is physically impossible) — the
forced-duck dry-fill output-gain latch (Test 30), and **KI-011** (Apple-Silicon-native tooltip
white corners — fix applied, hardware re-test pending); **KI-009 carried
forward** — the REAPER Save Preset focus report, host-specific, pending manual investigation, not
fixed). Prior: the 0.8.9 release (finalized 2026-07-12, PR #58 — Wave-2 performance work; no
new/removed issues), including the KI-008 addition from the PR #57 investigation (previously synced
for the functional/UX PR #56;
JUCE 8.0.14; before that 0.8.8 for PR #54).

| ID | Issue | Severity | Status |
|---|---|---|---|
| KI-001 | Concurrent Multiband-Enable + other discrete change cold-starts the crossover bank | Low | Confirmed, masked (inaudible) |
| KI-002 | macOS artifacts lack notarization. If blocked, stop and keep system protections enabled. | Medium | Confirmed (distribution) |
| KI-003 | pluginval Linux editor tests crash (external host-side JUCE) | Low | Confirmed, mitigated/external |
| KI-004 | No automated DAW/host-compatibility testing | Medium | Confirmed (coverage gap) |
| KI-006 | Linux: tooltip rounded corners render an opaque black background instead of transparent | Low | Fix applied (LookAndFeel); Linux visual re-test pending |
| KI-007 | Windows: pluginval "Editor Automation" abnormally terminates (was hidden by a run-pluginval.ps1 false green) | Medium | False green closed; GL-drop cleared the crash (CI-confirmed); advancedMode-automation fix in place — no recurrence observed (green release gates recorded in HANDOVER Build Status, 0.8.9–0.8.12) |
| KI-008 | Advanced-toggle one-frame tear in async-resize hosts (JUCE VST3 wrapper window-grant gap) | Low | Confirmed, external (JUCE wrapper + host); not fixable plugin-side without a JUCE change |
| KI-009 | REAPER: Save Preset text editor loses keyboard focus (Space hits transport; a click does not re-focus until the dialog is reopened) | Low | Reported, host-specific (REAPER); pending manual investigation |
| KI-010 | ~~Typing a value into a knob/slider text box creates no Undo step (gesture-less edit path)~~ | Low | **CLOSED 2026-09-13 -- and the typed half was never true of the shipped code.** The Multiband-wheel half was closed 2026-09-12 by ADR-0053. The typed half was re-tested rather than re-read in round 14: the value box IS `juce::Slider`'s own `valueBox` (this plug-in supplies it from `LookAndFeel::createSliderTextBox`), JUCE wires `valueBox->onTextChange` to `Slider::Pimpl::textChanged`, and that wraps its `setValue` in a `ScopedDragNotification`. Measured: one gesture open, one close, and one Undo returns the typed value. State test 88 leg N is the guard |
| KI-011 | macOS Apple-Silicon-native: tooltip corners rendered an opaque white frame (TooltipWindow opacity contract) | Low | Fix applied (editor marks the TooltipWindow non-opaque on macOS); Apple Silicon visual re-test pending |
| KI-012 | Fast Multiband split drags carry a small controlled FM (~14 cents at a 150 Hz crossing, ~7 cents above 300 Hz, under the R(f) = 4·max(1, f/300) oct/s cap; normal drags track 1:1; a violent flick catches up in ~0.5 s of continuous motion; fast artifact-free tracking needs linear-phase splits = latency change) | Low | Documented limitation (ADR-0015 final + slow-drag fix); revisit only via Architecture Review |
| KI-013 | ~~macOS: release outside the window can still leave a control stuck pressed~~ | — | **RESOLVED 2026-09-01 (round 4), as a direct consequence of KI-028's macOS fix.** The mechanism recorded here was exact and is confirmed in the pinned JUCE 9.0.1: macOS `getNativeRealtimeModifiers` (`juce_NSViewComponentPeer_mac.mm:302-307`) refreshes only the KEYBOARD flags and returns `ModifierKeys::currentModifiers`, whose mouse-button bits are cached from events this process received. What was missing was not a workaround but the right API — `+[NSEvent pressedMouseButtons]`, which JUCE itself uses at `:1867` for tracking areas. Both editor predicates (the abandoned-gesture sweep gate and the press glow) now read it through `anamorph::gui::anyPhysicalMouseButtonDown()`, so the glow and the gesture cannot disagree. State test 23 |
| KI-015 | Anamorph declares **no licence of its own** — the repository root has no `LICENSE` file and the installers present no EULA, so the terms the binaries are offered under are undeclared | High | Confirmed; owner/legal decision (RH-R11 / RH-F1), not an engineering task |
| KI-016 | **Sessions saved with a pre-0.9.1 build report Anamorph as missing** — 0.9.1 changed the manufacturer code `Anmf` → `RTec`, which is the AU component's manufacturer field and feeds the VST3 class UID, so the host cannot match the old identity | Medium | Confirmed, **deliberate** and one-time (ADR-0023); recovery is to re-insert the plug-in |
| KI-017 | macOS: holding a letter or digit in a plug-in text field does not auto-repeat (symbols do) — macOS press-and-hold owns the alphanumeric keys once a JUCE text field has focus | Low | Confirmed external (macOS text input); JUCE path verified, OS attribution pending one `defaults` check; user-side workaround documented |
| KI-018 | The click that dismisses a pop-up is not delivered to any control (by design), but it still counts toward JUCE's multi-click run, so a fast follow-up click can arrive as a **double**-click | Low | Confirmed; traced to `MouseInputSourceImpl::registerMouseDown`, which is component-agnostic. No in-bounds fix exists — see the entry |
| KI-020 | With **two or more Anamorph editors open at once**, the "a dismissing click activates nothing" guarantee holds only within the instance that owns the open pop-up: modality is process-global, so the re-delivered click can reach a *different* instance's control | Low | Confirmed (code path); pre-dates 0.9.3 and is not introduced by the shield. No in-bounds fix — see the entry |
| KI-021 | **Linux**: a per-user install (the 0.9.3 default) does not remove an existing **system-wide** one, so both are on the DAW's scan path and its scan order decides which version loads — an update can look as if it did not apply | Low | Confirmed, **deliberate**: removing the system copy needs the elevation the per-user mode exists to avoid. The installer now **warns** when it finds one; removal is one `sudo ./uninstall.sh` |
| KI-022 | **macOS**: components are non-relocatable since 0.9.3 (INC-012), so a bundle the user deliberately moved — to `~/Applications`, or a plug-in kept under `~/Library/Audio/Plug-Ins/…` — is left where it is and a fresh copy is installed at the standard location, leaving two copies with the same bundle identifier | Low | Confirmed, **deliberate trade** for INC-012: following a moved copy is exactly the behaviour that let an install silently write nowhere useful. Documented in the installer's `INSTALL.txt`; removal is manual |
| KI-023 | **Linux**: the shipped binaries record the CI image's glibc/libstdc++ floor (measured GLIBC_2.38 / GLIBCXX_3.4.31), so they do not load at all on older distributions — Ubuntu 22.04 LTS included | Medium | Confirmed, **measured**; the floor was never chosen and is now asserted on every push so it cannot rise unnoticed. Lowering it is a release-topology decision, not taken |
| KI-028 | ~~A value-box drag whose mouse RELEASE is never delivered leaves the host change gesture OPEN~~ | — | **RESOLVED 2026-09-01 (round 4).** Linux/Windows were fixed in round 3 by the `anamorph::gui::DragGestureOwner` sweep; the macOS residual was never the sweep but its TRIGGER, which asked JUCE for the button state and got a cached copy (KI-013). `anamorph::gui::anyPhysicalMouseButtonDown()` now calls `+[NSEvent pressedMouseButtons]` on macOS and forwards to JUCE elsewhere. State tests 21 and 23; the macOS-discriminating assertion is `#if JUCE_MAC` and is verified by the macOS CI job, which runs this suite |
| KI-027 | ~~Host **automation** of Drive or Algorithm delivers the APVTS parameter callback on the **audio thread**, and when the reported latency actually changes (oversampling engaged and the drive engage-threshold crossed, or the algorithm class switched — a condition ADR-0034 has since made unreachable) the `setLatencySamples` notification chain takes multiple locks and, in the JUCE Linux wrapper, appends to a heap array and `write()`s the message-queue fd — inside `processBlock`. A concurrent GUI edit of the same parameter adds a priority-inversion window (the message thread holds the parameter's listener lock through the host's synchronous `restartComponent`)~~ | — | **RESOLVED 2026-09-01 (round 4, decision D-1 — APPROVED by the maintainer and implemented).** The chain was confirmed as filed (ER-RT-01, two independent verifications) and the fix is the one the gate was asked to approve: `requestLatencyUpdate()` keeps delivery synchronous on the message thread and, from any other thread, does one atomic store that a **processor-owned** 20 Hz timer serves on the message thread — no editor polling, no `AsyncUpdater`. Round 11 closed a double-clear window in that path (ER-STATE-14) and round 12 added a deterministic barrier test for requests landing mid-delivery. State tests 22 and 27; `docs/architecture/LATENCY_MODEL.md`. Round 15 routed `prepareToPlay` through the same request (ER-STATE-19; State test 30). This row had gone stale — it still read "fix gated … awaiting maintainer sign-off" for three rounds after the approval landed; corrected in round 12 |
| KI-026 | **Pre-2013 Intel / pre-2015 AMD CPUs**: every shipped x86-64 binary is compiled for AVX2 — Linux and the macOS `x86_64` slice at `-march=haswell` (ADR-0031, 0.9.5), Windows at `/arch:AVX2` (ADR-0032) — so on an older CPU the plug-in raises an illegal-instruction fault **inside the host** (`SIGILL`; `STATUS_ILLEGAL_INSTRUCTION` on Windows). The DAW reports a crash, not an incompatible plug-in | Medium | Confirmed, **deliberate** (ADR-0031/0032; output bit-identical **for the twin dump's 32-scenario engaged steady-state matrix**, verified per push on Windows by the blocking A/B gate — the instrument's coverage boundary is recorded in `docs/procedures/TESTING.md` §Gaps). Only Apple Silicon is unaffected. No in-product diagnosis is possible; the requirement is documented in the user guides |
| KI-030 | ~~After an **A/B switch between slots that differ only in continuous controls** (Drive, Mix, Width, Amount…), Level Match drifts away from the slot's correct remembered gain — 0.22–5.8 dB depending on the change — and takes 1.8–4.5 s to come back~~ | — | **RESOLVED 2026-09-24** (ADR-0007, Amendment of 2026-09-24, F13(2)). An A/B switch whose slots differ in anything the Level-Match measurement reads now re-arms the analysis where the slot's gain is restored, and a re-prepare at an unchanged sample rate keeps the match instead of rebuilding it, once Level Match has caught up with the latest change to the sound (Test 67, State test 131; Test 69, State test 133). An A/B slot's remembered gain counts as caught up only if it was a confirmed measurement when the slot was left (ADR-0007, Amendment of 2026-09-25, A/B provenance; Test 70, State test 134), and it stays caught up through the fade-in of a switch made during another switch's fade-out (ADR-0007, Note of 2026-09-26; Test 72, State test 136), and when Velvet Density holds a NaN the Velvet ignores (ADR-0007, Note of 2026-09-26, the non-finite Velvet Density; Test 74, State test 138). The engage cases recorded with it are decided behaviour, not defects: see the entry |
| KI-031 | ~~**Turning Level Match on** without an A/B switch — **Undo of Level Match Apply**, re-engaging it by hand after Apply, or engaging it while Output Gain is below the matched gain — briefly plays louder than both the level before and the matched level after (+2.3 / +4.5 / +5.7 dB at Drive 4 / 8 / 10)~~ | — | **RESOLVED 2026-09-24** (owner ruling O4g; ADR-0007, Amendment 2026-09-24). A switch that turns Level Match on and changes nothing its measurement reads now starts at the matched level (Test 66, State test 130). Outside an A/B switch, an engage that also changes the sound still glides from unity: a measurement-staleness case, kept by the F13(2) decision (KI-030) |
| KI-032 | ~~An **A/B switch, undo, redo or preset load made while the host processes much faster than real time** — an offline render, a host that renders ahead, one that splits its callback into small blocks — or while the message thread stalls for ~10 ms or more (at 256-sample buffers), can adopt a **partly written sound**: some of the destination's settings with the rest of the previous sound's, or the previous sound whole. It plays that into the switch's fade-in, then glides (or ducks a second time) to the destination, and a same-rate re-prepare before the destination's level is re-measured throws its matched level away~~ | — | **RESOLVED 2026-09-27** (ADR-0057, **Accepted** on the repository owner's approval and implemented; 0.9.9). A bulk swap's completion is now published after its last parameter store and acquired by the audio thread, which keeps the previous sound playing until then and lands the swap whole (Test 75, State tests 139 and 140; worklog §V) |

---

## KI-001 — Concurrent Multiband-Enable + discrete change cold-starts the bank during the duck
When `mbEnable` flips **simultaneously with another discrete change** (e.g. algorithm), the change
is deferred to the silent duck bottom, where `mbStructuralChange` (which still includes
`mbEnable`) resets the multiband bank and SoloMonitor — so the crossover bank cold-starts during
the fade-in instead of staying warm, partially defeating the 0.8.6 warm-bank design for that
specific case. The reset is **masked by the duck (inaudible)**, so there is no user-visible defect;
a stand-alone `mbEnable` toggle (the common case) is unaffected and stays warm.
- **Evidence [Verified]:** src/dsp/AnamorphEngine.cpp:1695 (`mbStructuralChange` includes
  `pendingP.mbEnable != p.mbEnable`), :743 (reset on it). Raised in Devin review of PR #50
  (unresolved thread). See FUTURE_RISKS / ADR-0004 (warm-bank intent).
- **Possible resolution:** remove `mbEnable` from `mbStructuralChange` so a concurrent toggle fades
  out via `mbEnableBlend` while staying warm. This is a DSP state-transition change → requires an
  ADR + Architecture Review (`docs/policies/ARCHITECTURE_REVIEW_GATE.md`); not done here.

## KI-002 — macOS artifacts not notarized
CI ad-hoc signs the macOS bundles. The package installer is unsigned.
Neither route includes Apple notarization. A download may be quarantined,
and Gatekeeper or administrator policy can block the installer, a plug-in
or the app. Prompt wording and behavior vary by environment.

- **If blocked:** stop, record the warning and consult the administrator
  or supplier. Keep security protections enabled. Verify the source and
  checksum separately. A matching hash cannot override system policy.
- **Status:** open. RH-PR-3 covers signing and notarization. Recheck both
  installation routes on clean systems before revising this status.
- **Evidence [Verified]:** .github/workflows/build.yml:2679-2681,
  packaging/macos/INSTALL.txt:4-11, :31, :55-56.
  See [packaging](procedures/PACKAGING.md#macos-signing--quarantine).

## KI-003 — pluginval Linux editor tests crash (external)
The editor open/close tests can crash under pluginval on Linux due to a use-after-free in
**pluginval's own JUCE** X11 `XEmbedComponent` (`ConfigureNotify`→`callAsync` capturing a raw
pointer). It is **not a defect in this plugin** (the plugin already drops its OpenGL child window on
Linux, INC-006/ADR-0011) and is mitigated by a crash-only retry, but it cannot be fixed from this
repository.
- **Evidence [Verified]:** scripts/run-pluginval.sh:140-228 (`run_one_pass`, crash-only retry; what counts as a crash is `classify_pass_exit`, not the exit code alone); ADR-0011. See FUTURE_RISKS RISK-004.

## KI-004 — No automated DAW/host-compatibility testing
There is no in-repo test matrix across real DAWs; pluginval is the only conformance proxy. Host
behaviour (Ableton/the native macOS AU host/Cubase/Reaper/Pro Tools/...) is therefore **Unverified**.
- **Evidence [Verified]:** docs/architecture/COMPATIBILITY_MATRIX.md (hosts Unverified); docs/procedures/TESTING.md ("What cannot be verified headlessly").
  Enforced as a manual line item in `docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md`.

*(KI-005 "No graphical installer" — RESOLVED in 0.9.0: Linux install script shipped in
the zip, Windows Inno Setup installer (component selection + dual-path destination page),
macOS .pkg (component selection); see `docs/procedures/PACKAGING.md` §Installers. The
installers are not yet signed/notarized — that remains KI-002 / RH-PR-3/5.
ID retired, never reused.)*

## KI-006 — Linux tooltip corners render black instead of transparent
On **Linux**, the rounded-capsule tooltip showed an **opaque black** fill in the corners (outside the
rounded shape) rather than the transparent background, so the rounding read as a black box. This is a
**UI / platform rendering** issue only — it does **not** touch DSP, parameters, serialization, or
session state, and is fully isolated from the pluginval state-restoration work.
- **Platform matrix:** Linux — Confirmed (0.8.7 testing). Windows — Unverified. macOS — Not observed.
- **Mechanism:** on platforms **without per-pixel window alpha** (Linux/X11 with no compositor),
  `juce::TooltipWindow` cannot be semi-transparent, so the area **outside** the rounded capsule
  renders the window's opaque (black) fill. This is the same class of artefact already documented for
  the popup menu, which is kept square for exactly this reason (src/gui/LookAndFeel.cpp:781-784).
- **Fix [code Verified; Linux visual re-test pending]:** `AnamorphLookAndFeel::drawTooltip`
  (src/gui/LookAndFeel.cpp) now pre-fills the full tooltip bounds with the capsule colour when
  `juce::Desktop::canUseSemiTransparentWindows()` is `false`, so the corners match the capsule rather
  than rendering black. Where transparent windows ARE available (macOS / Windows / compositing Linux)
  the corners stay genuinely transparent — **no macOS/Windows visual change**. The headless gate
  cannot judge GUI appearance (TESTING_POLICY Level 5), so a **Linux visual re-test by the maintainer**
  is needed to fully close this; until then it stays listed here rather than moved to POSTMORTEMS.
- **2027-01-01 UTC, bounded X11 check.** The [Linux stage](https://github.com/skyRolly/Anamorph/actions/runs/53109506499/artifacts/18390176521)
  at `55551810` showed the Width tooltip on an isolated Xvfb display
  without a compositor. All four outer corner pixels were RGB (29, 34, 43),
  matching `colours::bgRaised`. The maintainer's desktop check stays open.
- **Evidence:** src/gui/LookAndFeel.cpp `drawTooltip` (the alpha-gated corner fill); 0.8.7 Linux
  feedback. Cosmetic, low-impact: tooltips are **off by default** (src/InternalState.h:68-75).

## KI-007 — Windows CI: pluginval script did not wait for pluginval (garbled output + false pass/fail)
The Windows pluginval step produced **interleaved/garbled console output** and reported both false
GREENS (originally) and, once a crash-retry loop was added, false REDS — while the plugin actually
validated fine.
- **Root cause — CONFIRMED (a script bug, not a plugin defect):** `pluginval.exe` is a **GUI-subsystem**
  app, so PowerShell's call operator (`& $pv`) does **not wait** for it — it returns immediately with a
  `$null $LASTEXITCODE`. The original `exit $LASTEXITCODE` therefore did `exit 0` (false green). After
  the crash-retry loop was added, that `$null` was misread as a *crash*, so the loop retried, and **each
  retry launched another pluginval that kept validating in the background** → three concurrent validators
  writing to one console (the "garbled" interleaving) and a false failure. The CI log shows it directly:
  three `Started validating: …` lines appear *after* the script already "gave up". **Fix:** launch
  pluginval via `System.Diagnostics.Process` with `UseShellExecute=$false` (inherits the console so
  output still streams) and `WaitForExit()`, then read the **real** `.ExitCode`. Exactly one pluginval
  runs at a time — no interleaving — and the exit code is now trustworthy (`scripts/run-pluginval.ps1`).
- **`--skip-gui-tests` on Windows (retained, conservative):** the GPU-less/headless `windows-latest`
  runner almost certainly cannot render the JUCE OpenGL editor — it exposes only the GDI-generic
  **OpenGL 1.1** renderer, which lacks the GL2 shaders JUCE needs (a well-documented JUCE-on-headless-CI
  limit). Because the wait bug above masked **every** real editor result on Windows, this was never
  actually observed, so skipping the editor GUI tests there is a **precaution**, not a proven necessity.
  All non-GUI tests (audio/state/parameters/buses/automation) still run and still **block**; the editor
  is fully validated on **Linux (xvfb) + macOS**. Distinct from the mode-level "never skip" rule
  (CI_CD.md): the two validation *modes* always run; this skips one *test category* on one runner.
- **OpenGL is unchanged for users:** the attach guard is restored to `#if ! (JUCE_LINUX || JUCE_BSD)`,
  so **Windows and macOS keep GPU/GL rendering** (real machines have a GPU); only Linux/X11 stays CPU
  (the host-side XEmbed UAF above, ADR-0011). No plugin *editor* code changed.
- **Related hardening — `advancedMode` is non-automatable:** host-automating that UI-layout toggle
  drives editor resizes (`applyUiScale`), whose `ConfigureNotify` storm hits the **same** host-side
  XEmbed UAF on Linux/X11 even with GL off — reproduced here (GL-off Linux + `advancedMode` automatable
  crashed under `--randomise`; core dump = `XEmbedComponent`). `isAutomatable()` is now false, removing
  that trigger and stabilising the Linux gate; a layout toggle has no place in an automation lane
  anyway. See `PARAMETER_REGISTRY.md` and KI-003.
- **Coverage note:** the editor is not exercised by pluginval on Windows CI (a coverage gap like
  KI-004), but its code is platform-agnostic and validated on two platforms; a GPU-equipped Windows
  runner would let the GUI tests run there too.
- **Evidence [Verified]:** run 28702902413 Windows job log (`c496c8b`) shows the confirmed root cause —
  after the script "gives up" (`pluginval: still crashing ... after 3 attempts`), **three** `Started
  validating: …` lines appear and their output interleaves (the garbling), i.e. `& $pv` never waited
  and the retries spawned concurrent validators; the detached runs actually print `SUCCESS`. The
  original false green (run 28678842525: empty exit code yet a green step) is the same non-waiting bug
  (`exit $null` → 0). Fix: `scripts/run-pluginval.ps1` (`System.Diagnostics.Process` + `WaitForExit`).
  Related: KI-003 (Linux GL editor host-side crash), scripts/run-pluginval.sh (crash-retry).

## KI-008 — Advanced-toggle one-frame tear in async-resize hosts (JUCE VST3 wrapper window-grant gap)
Toggling Advanced mode can show **one to a few frames** of the new layout **clipped to the old
window size** (entering Advanced: the Multiband/Input/Output tiers cut off; leaving: the Simple
layout with a black band below it) before the plugin window snaps to its new size — the visible
"controls jump/shake for a frame". This is **not** an editor defect: the editor's own mode switch
is a single atomic relayout (0.8.9 verified: zero component-bounds churn across 30/30 sampled
frames after the toggle; visibility/layout consistent at every host-observable instant).
- **Mechanism — CONFIRMED (PR #57 investigation):** JUCE's VST3 `ContentWrapperComponent` never
  resizes itself when the editor resizes; it calls `plugFrame->resizeView()` and waits for the
  host's `onSize()` to resize the OS child window (juce_audio_plugin_client_VST3.cpp: the
  `childBoundsChanged` → `resizeHostWindow` path). A host that grants the resize **asynchronously**
  (on a later message-loop pass — FL/Live/Bitwig-class behaviour) leaves a gap in which the editor
  content is the NEW mode while the OS window is still the OLD size; anything painted in that gap
  is the torn frame. JUCE itself acknowledges this host class: the wrapper hard-codes an allowlist
  (Wavelab/Ableton Live/Bitwig, + Reaper on macOS) that self-resizes immediately to close the gap.
- **Evidence [Verified]:** PR #57 harness (instrumented JUCE hosting glue emulating a deferred
  grant against the real Anamorph.vst3): with a synchronous grant the wrapper/editor size mismatch
  window is ~0.5 ms inside one message pass and never paints (zero mismatch paints); with a
  50–120 ms deferred grant the wrapper **paints the torn window** ("wrapper=940x900
  editorWants=940x720") and screen capture shows the clipped Advanced layout in the Simple-size
  window until the grant lands. Linux Standalone (X11/CPU): does **not** reproduce (window and
  content change together). Externally corroborated by JUCE forum reports of the same artifact
  class (VST3 resize glitches in FL Studio/Bitwig/Live; "UI shifted with swaths left uncovered"
  on FL/macOS).
- **Scope:** host-dependent (async-granting DAWs); severity Low (cosmetic, one-to-few frames,
  only on the mode toggle / window-size change). The OpenGL attachment on Windows/macOS may add a
  same-length stale-stretch during the same gap (not representatively testable headless).
- **Possible resolution (not done here):** upstream JUCE issue and/or extending the wrapper's
  self-resize allowlist to the affected host(s) via a patched JUCE — a dependency change requiring
  an ADR + Architecture Review (`DEPENDENCY_POLICY.md`); needs the affected host/OS identified
  first, and manual DAW validation. Any editor-side workaround (resizing the wrapper parent from
  plugin code) would gamble on per-host behaviour JUCE itself allowlists, and is deliberately not
  attempted.

## KI-009 — REAPER: Save Preset text editor keyboard focus is lost after the field loses focus
In **REAPER** the Save Preset name field does not hold keyboard focus reliably:
- With the field focused, pressing **Space types nothing into the field and instead triggers the
  DAW transport** (Play/Pause).
- After the field **loses focus once** (e.g. clicking elsewhere in the plugin window, or the host
  reclaiming focus), **clicking the text again does not reactivate editing** and does not restore
  the text-selection highlight — the caret does not return.
- Editing only becomes possible again after **closing and reopening** the Save Preset dialog (which
  re-runs the deferred focus-grab retry, see below).
- **Other tested DAWs behave correctly** — the field takes focus on open, Space types a space, and
  a later click re-focuses the field normally.

This is a **host-specific interaction**, not a general editor defect: the same code path works in
the other hosts exercised so far. It is filed for **manual investigation** on REAPER specifically;
no fix is attempted here (a fix would need the reproducing host in front of a developer to confirm
the JUCE focus/peer path REAPER takes).

- **Affected host(s) [Reported]:** REAPER (version / OS not yet pinned in the report). Not observed
  in the other DAWs tested. REAPER's overall compatibility is already **Unverified** in the matrix
  (`docs/architecture/COMPATIBILITY_MATRIX.md`; KI-004 — no automated host testing), so this is a
  concrete, reproducible instance of that coverage gap rather than a regression from a known-good
  state.
- **Observed behaviour / reproduction (REAPER):** (1) load Anamorph (VST3) in REAPER; (2) open the
  preset menu → **Save Preset**; (3) with the name field showing, press **Space** → the transport
  toggles instead of a space being typed; (4) click outside the field, then click back on the text
  → the field does **not** regain the caret/selection and typing does not go to it; (5) close and
  reopen the Save Preset dialog → editing works again (until focus is next lost).
- **Current evidence [Partially Verified]:** The plugin has a bounded focus retry for the open path and after a failed Save owned by
  the still-open dialog. `focusSaveNameField()` grabs keyboard focus and, if the grab does
  not stick (native focus restoration can be asynchronous, and JUCE aborts an internal
  focus move while `! peer->isFocused()`), it retries on later message-loop
  passes up to four times (src/PluginEditor.cpp:2557-2565; declared src/PluginEditor.h:587). This shipped in
  the 0.8.9 CHANGELOG "Fixed" entry ("The Save Preset name field reliably receives typing — Space
  included") and was **validated headless end-to-end**, i.e. against the JUCE wrapper, not against
  REAPER. The retry starts on dialog open (src/PluginEditor.cpp:2513) and when an
  owned failed Save leaves the dialog open (src/PluginEditor.cpp:459-467). An
  ordinary later focus loss does not start the retry. The Save name field has
  no `focusLost` handler, `mouseDown` grab or
  `setMouseClickGrabsKeyboardFocus` override.
  A click on the field then relies on JUCE's default click-to-focus, which is subject to the same
  `peer->isFocused()` abort if REAPER holds OS focus on the plugin's parent window — consistent with
  "clicking the text does not reactivate editing until the dialog is reopened". This is a strong
  hypothesis, **not yet confirmed on REAPER hardware**; the exact focus/peer sequence REAPER follows
  is the open question the manual investigation must answer.
- **Scope:** host-dependent (REAPER); severity **Low** (Save Preset only; the workaround on reopen
  restores editing; no audio, parameter, automation, preset-data or serialization impact). No other
  workflow is affected. The general "type in a text field" path works in the other tested hosts.
- **Status:** **Reported, host-specific, pending manual investigation.** Not fixed in this change by
  decision — a correct fix needs REAPER in front of a developer to (a) confirm which JUCE focus/peer
  branch aborts and (b) verify any re-focus handler (e.g. a `focusLost`/`mouseDown` re-grab mirroring
  the open-path retry) actually sticks in REAPER without regressing the hosts that already work. Track
  under the KI-004 host-matrix gap; revisit when a REAPER audition slot is available.

## KI-010 — Typed value-box entry creates no Undo step (gesture-less edit path)

**STATUS, 2026-09-13: RESOLVED — and this entry was reported closed a day before it was.** Round 14
of the PR #144 review re-tested the typed path rather than re-reading it and measured the opposite
of what everything below says: the value box IS `juce::Slider`'s own, JUCE wires `onTextChange` to
`Slider::Pimpl::textChanged`, and that wraps its `setValue` in a `ScopedDragNotification` — so a
typed commit is one gesture open, one gesture close, and one Undo returns the previous value. State
test 88 leg N is the guard (`CountGestures` 1 / 1, and the Undo). Round 14 corrected the user manual
and its own report said this entry was closed; **it never edited this file**, so the text below stood
for a day describing behaviour the suite was already asserting against. Recorded that way rather
than quietly rewritten, because the claim is what went wrong, not the finding. Nothing below is
retracted: it described the 0.8.10 code accurately and its measurements were true of the code at the
time.

Found while fixing the 0.8.10 Option/Alt-click reset undo bug (CHANGELOG [0.8.10]). Typing a
value into a knob/slider's text box commits via `juce::Slider::setValue`, which reaches the
parameter through the `SliderAttachment` **without** a host change gesture — the same mechanism
that made resets un-undoable. The processor's undo coalescer deliberately folds gesture-less
changes into the committed baseline (that is how host automation is excluded from undo,
ADR-0008), so a typed edit produces **no Undo entry and does not invalidate Redo**. The reset
path is fixed (wrapped in `beginChangeGesture`/`endChangeGesture`, `Knob::doReset`); the typed
path is **left unchanged in 0.8.10 by scope decision** — it was not part of the reported issue,
and a correct fix has UX questions of its own (a gesture per keystroke vs per commit; interaction
with the focus-driven `knobSweepTime` easing).

- **Repro:** adjust any knob by typing into its value box and pressing Enter → press Undo: the
  previous action is reverted instead of the typed edit; Redo (if it was available) survives.
- **Also affected (same class) -- RESOLVED 2026-09-12 (ADR-0053):** the Multiband display's
  **mouse-wheel** nudges of a split frequency or band width (`SpectrumImager::mouseWheelMove`
  → gesture-less `setParam`). That path now opens and closes a change gesture per notch, and the
  notches group into ONE undo step; State test 86 legs D and E assert both halves -- that a
  multiband wheel edit is undoable at all, and that a whole scroll is a single step. The
  **typed-entry path is the only member of this entry still open**, and everything below about it
  stands. Nothing else in this entry is retracted: it described the imager path accurately, and the
  measurements it records were true of the code at the time. (**Superseded 2026-09-13**: the
  typed-entry path is resolved too — see the status line at the head of this entry — so no member of
  this entry is open.) A wheel
  scroll on a regular knob IS undoable (JUCE's `Slider::mouseWheelMove` wraps the change in a drag
  notification, which the attachment turns into a gesture); every click/drag/reset edit inside the
  imager is undoable too (verified: they run through `beginGesture`/`endGesture` or ride a
  concurrent gesture's coalesced snapshot). Only the imager's wheel path and the text-box path
  are gesture-less. **Correction (2026-08-31, ER-GUI-01):** that completeness claim missed a
  third path of the same class — the value box's **vertical drag** (`ValueBox::mouseDrag` →
  `setValue(sendNotificationSync)` with no drag notification, the advertised "#28 drag the
  value" interaction). Unlike the typed path, a drag is a natural single gesture with none of
  the deferred UX questions below, so it was **fixed the same day**: the box now holds a
  `juce::Slider::ScopedDragNotification` across the press, exactly as a knob drag does. The
  sentence above is complete again for what remains open.
  **Corroborated 2026-09-08** (topology-transaction review round) with the two imager paths
  measured side by side on the same parameter: a wheel tick moved `mbWidthLow` 1.000 -> 1.180
  and left `canUndo()` **false**; a width drag moved it 1.000 -> 1.750 and left `canUndo()`
  **true**. The entry above was already correct — this only replaces "verified" with a number,
  and confirms the gap is pre-existing (the merge base carries the same gesture-less
  `setParam`), so it is not a regression of the 0.9.8 SpectrumImager work.
  **Not contradicted by State test 80** (wheel-gesture round, same day), which asserts that a wheel
  tick *during a held drag* leaves `canUndo()` **true**: that entry belongs to the **drag** the tick
  finished -- `cancelActiveDrag` closes its gesture, `openGestures` reaches zero, and the coalescer
  commits the drag so far. The wheel's own `setParam` still opens no gesture and still contributes
  no undo step of its own. The two measurements agree; only one of them has a drag in flight.
- **Scope:** editor-only; automation/preset/serialization unaffected (the value itself lands
  correctly and marks the preset dirty). Severity **Low**.
- **Evidence [Verified, code path]:** src/PluginEditor.h (`Knob::doReset` gesture wrap + comment);
  src/PluginProcessor.cpp `pollUndoCoalesce` (the non-gesture fold branch); JUCE
  `SliderParameterAttachment::sliderValueChanged` → `setValueAsPartOfGesture` (no begin/end for
  programmatic value changes).
- **Fix direction (when scheduled):** wrap the text-commit path in a gesture the same way the
  reset now is — e.g. detect a text-box-driven `onValueChange` (focus held, mouse up — the same
  predicate the reset-sweep easing already uses) and issue a complete gesture around it.

## KI-011 — macOS Apple-Silicon-native: tooltip corners rendered an opaque white frame

Reported on **macOS running the ARM-native build** (Intel and the same machine under Rosetta
render correctly): the area outside the tooltip's rounded capsule showed an **opaque white
rectangle** instead of transparent rounded corners.

- **Mechanism [Verified, code path]:** `juce::TooltipWindow` declares itself **opaque**
  (`setOpaque (true)` in its constructor — JUCE 8.0.14 juce_TooltipWindow.cpp:42; unchanged in
  JUCE 9.0.0, now at windows/juce_TooltipWindow.cpp:43) while
  `AnamorphLookAndFeel::drawTooltip` deliberately leaves the pixels outside the rounded capsule
  unpainted on platforms with per-pixel window alpha. That is an opacity-contract violation: the
  corner pixels are **undefined**, and what appears there depends on the compositing pipeline.
  Intel/Rosetta happened to show the stale (transparent) backing; Apple-Silicon-native AppKit
  initialises the opaque layer-backed `NSWindow` with its background colour (white — JUCE pins
  tooltips to the light Aqua appearance) before the component paints → the white frame. This is
  the same undefined-pixels class as KI-006's black corners on uncomposited Linux/X11.
- **Fix [code Verified; Apple Silicon visual re-test pending]:** the editor marks its
  `TooltipWindow` **non-opaque on macOS** (src/PluginEditor.cpp, constructor). The JUCE peer then
  creates a transparent `NSWindow` (`setOpaque:NO` + `clearColor` background) and **clears the
  backing to alpha 0 on every paint** (`NSViewComponentPeer::drawRectWithContext` →
  `CGContextClearRect` for non-opaque components), so the corners are genuinely transparent by
  contract on every pipeline — Intel, Rosetta, and ARM native. macOS-gated (`JUCE_MAC`): Windows
  and Linux keep their existing (working) behaviour; uncomposited Linux keeps the KI-006 corner
  pre-fill, which covers the same class there.
- **Scope:** cosmetic, tooltips only (off by default); no audio/parameter/state impact. Severity
  **Low**. A side effect on macOS is that the native drop shadow now follows the capsule's alpha
  outline instead of the rectangular window bounds — the correct shape.
- **Status:** **Fix applied; pending an Apple-Silicon-native visual re-test by the maintainer**
  (the headless gate cannot judge GUI appearance — TESTING_POLICY Level 5). Remove this entry and
  move it to POSTMORTEMS once confirmed on hardware.

## KI-012 — Fast Multiband split drags carry a small controlled FM (design limitation)

A **deliberate, measured limitation** shipped with the 0.8.10 split-movement fix, documented so
it is not mistaken for a defect. A swept zero-latency IIR crossover is inherently a phase
modulator: its allpass phase at any fixed frequency rotates by up to 2π per crossover crossing,
which is a genuine frequency shift of `0.312·R` Hz at sweep rate `R` oct/s. No transition scheme
removes this — five implementations were measured against a pure-sine protocol (uncapped ~8 oct/s
glide: +31 cents at a 150 Hz crossing; chained 12 ms bank crossfades: −25…−28 dBc modulation
sidebands; τ=15 ms one-pole tracking: ~50 cent FM at a fast crossing; a 1.25 oct/s
"inaudibility" cap + 0.25 s release consolidation: measurably clean but rejected in interactive
testing for **interaction latency**; a flat ~4 oct/s cap: fixed the flick case but pinned every
normal drag whole octaves behind on the ~90 px/octave display — the 0.8.10 slow-drag
regression). The shipped design (ADR-0015 final + slow-drag fix) is a slew-limited smoother
under a **frequency-proportional cap `R(f) = 4·max(1, f/300 Hz)` oct/s**, keeping the restated
product trade: *a small amount of controlled FM is preferable to obvious interaction latency.*

- **Consequence:** drags within the cap track 1:1 (± a 20 ms ease — the crossover feels
  attached to the mouse; the cap is 13.3 oct/s at 1 kHz, 160 at 12 kHz, so normal gestures
  never outrun it above ~300 Hz). Movement faster than the cap carries a bounded shift of
  **0.42 % of the crossing (~7 cents) above 300 Hz and ≤ 1.25 Hz below** — worst measured
  100 ms chunk **~14 cents at a 150 Hz crossing** (spurs at the −41 dBc analysis floor,
  < 0.1 dB envelope ripple) — and even a violent full-panel flick catches up in ~0.5 s of
  *continuous* motion after release (no timers, no delayed jump). Discrete jumps (> 1.5 oct
  target steps: automation snaps, preset-style changes) land within ~12 ms via the state-copied
  bank crossfade as before.
- **The only artifact-free fast alternative is linear-phase crossovers** (a moving linear-phase
  split at unit width is a pure delay — zero phase modulation by construction), which adds
  reported latency: a **Hard Stop** item (`ARCHITECTURE_REVIEW_GATE.md`) requiring an ADR, PDC/
  dry-alignment rework, and a project-owner decision. Not attempted here by policy.
- **Evidence [Verified]:** src/dsp/MultibandWidth.h (design rationale + measurements);
  tests/dsp_tests.cpp `testMultibandSplitDragNoPitchShift` (Test 29, grades the whole movement);
  ADR-0015 "0.8.10 final decision"; CHANGELOG [0.8.10] + [0.8.11] (the slow-drag fix entry moved
  there in the maintainer-instructed consolidation). Severity **Low** (small bounded
  artifact, accepted product trade).

## KI-013 — macOS: release outside the window can still leave a control stuck "pressed"

> **RESOLVED 2026-09-01 (engineering-review round 4).** Everything below describes the state up to
> that round and is kept as the diagnosis; it is no longer current. The fix is the one the last
> bullet asks for: `anamorph::gui::anyPhysicalMouseButtonDown()` calls
> `+[NSEvent pressedMouseButtons]` on macOS and forwards to JUCE elsewhere, and both editor
> predicates — the abandoned-gesture sweep gate and the press glow — read it, so the two cannot
> disagree. See the registry row above and State test 23 (`#if JUCE_MAC`, run by the macOS CI job).

- **Problem (up to round 4):** 0.8.12 reconciles stuck pressed/drag state against the real OS
  mouse-button state when a mouse-up lands outside the plugin window (CHANGELOG `[0.8.12]`). On
  macOS the mechanism was **inert**: JUCE 8.0.14's `ModifierKeys::getCurrentModifiersRealtime()`
  refreshes only *keyboard* modifiers there and returns the *cached* mouse-button flags (it never
  queries `[NSEvent pressedMouseButtons]`), so the "cached-down && realtime-up" gate could never
  fire. macOS behaviour was therefore unchanged from pre-0.8.12: a lost outside release could leave
  a control visually pressed until the cursor re-entered and the next real event resynchronized.
- **Mitigating factor:** AppKit delivers the mouse-up to the window that captured the mouse-down,
  so lost releases are rare on macOS in the first place; recovery on cursor re-entry is intact.
- **Evidence [Verified]:** JUCE 8.0.14 (FetchContent) `juce_NSViewComponentPeer_mac.mm` (realtime query
  returns cached mouse flags; **re-verified unchanged in JUCE 9.0.0** during the ADR-0022 bump and
  again in **9.0.1** during ADR-0026, where the file is byte-identical — still
  keyboard-modifiers-only); `worklogs/MOUSE_RELEASE_STATE_FIX_0.8.12.md` §2 (platform caveat);
  CHANGELOG `[0.8.12]` ("Effective on Windows and Linux"). Recorded here as fixable only via a
  JUCE-side change or a platform-specific `pressedMouseButtons` query — **the latter is what round 4
  did**, in `src/gui/PhysicalMouseButtons_mac.mm`. Severity was **Low**, external (JUCE platform
  implementation).

*(KI-014 "The macOS AU is shipped but never validated automatically" — RESOLVED in 0.9.4: the
macOS CI job now runs the full pluginval release gate against the AU as well as the VST3, at the
same strictness, in both modes, three consecutive passes each, and against the **packaged**
bundle — the stripped, ad-hoc-signed tree the artifact ships from. The registry problem the entry
described is handled the way it predicted: the `.component` is installed into
`~/Library/Audio/Plug-Ins/Components/` and `AudioComponentRegistrar` restarted before validation,
because macOS resolves Audio Units through the AudioComponent registry and a `.component` outside
one can report zero plugin types however correct it is. The gate uses **pluginval**, not `auval`;
that residual is scope, not a coverage gap, and is recorded in `docs/procedures/CI_CD.md`
§"Known coverage limits" and as the narrowed RH-F3. See `docs/procedures/TESTING.md`
§"Gaps in the automated coverage". ID retired, never reused.)*

## KI-015 — Anamorph declares no licence of its own
The repository root has **no `LICENSE` file**, and neither installer presents an end-user licence
agreement, so the terms under which Anamorph's own source and binaries are offered are
undeclared. The owner confirmed the applicable commercial JUCE 9 free-tier,
Steinberg and brand conditions for the planned no-charge binary distribution
on 2026-12-31 UTC. Those confirmations do not grant product rights or put
`EULA.md` into force. KI-015 remains open.
- **Scope:** Adopt source terms and approve the binary terms and delivery
  model before public distribution. The release workflow stages `NOTICE` and
  `THIRD_PARTY_LICENSES.md` as companion assets, including the IJG credit.
  Loose CI downloads do not carry those assets.
- **Evidence [Verified]:** no `LICENSE`/`COPYING` at the repository root; `THIRD_PARTY_LICENSES.md`
  §"Open licensing decisions"; JUCE `LICENSE.md` in the pinned tree (dual licence);
  `docs/architecture/RELEASE_HARDENING_PLAN.md` RH-R11 / RH-F1.
- **Related:** The VST3 SDK code is MIT. Check the final mark presentation
  separately against the applicable usage guidance (RH-F2).
- **Index:** all open owner/legal decisions, including this one, are listed in
  `docs/COMMERCIAL_STATUS.md` §4.

## KI-016 — Sessions saved before 0.9.1 report Anamorph as missing
0.9.1 changed the **manufacturer code** from `Anmf` to `RTec` (**ADR-0023**) — the vendor
identifier every RollyTech plug-in shares. That code is the **AU component's manufacturer field**,
and it feeds the **VST3 class UID** (JUCE derives the UID from the manufacturer code, the plug-in
code and the plug-in name), so a host that recorded the pre-0.9.1 identity in a session cannot
match the 0.9.1 build and reports Anamorph as **missing** rather than loading it.

This is a *deliberate, one-time* change, taken before the first release tag because a manufacturer
code only becomes more expensive to change. It is **not** a defect and will not recur: the code is
frozen from 0.9.1 onward (`docs/policies/COMPATIBILITY_POLICY.md` — the ADR-0023 exception is the
only one granted).

- **What a tester sees:** the plug-in slot in an old session shows as missing/unavailable; on
  macOS, the native macOS AU host and GarageBand no longer list the old AU until the new one is scanned.
- **Workaround:** re-insert Anamorph on the track and re-load the preset (or re-dial the
  settings). If the plug-in does not appear at all, force a plug-in rescan and clear any
  failed-scan/blocklist entry.
- **What is NOT affected:** saved parameter state, preset files (`.anamorph`), the parameter IDs,
  the serialization schema, the install locations, and the audio — the 0.9.1 DSP is bit-identical
  to 0.9.0. Only the *identity the host files the plug-in under* changed. Automation lanes are
  lost only because they belong to the instance the host can no longer find, not because
  automation itself changed.
- **macOS AU validation** is now `auval -v aufx Anmr RTec`.
- **Why no automated gate caught it:** nothing in the repository's validation observes plug-in
  identity — the DSP and state suites do not compile it into an assertion, and pluginval validates
  whatever UID the built VST3 carries. That is precisely why the change is recorded here and in
  ADR-0023 rather than left to surface itself.
- **Evidence [Verified (code) / Verified — manual (new identity) / Unverified (old-session
  effect)]:** CMakeLists.txt:436 (`PLUGIN_MANUFACTURER_CODE RTec`); ADR-0023 (`Accepted`
  2026-07-30); CHANGELOG `[0.9.1]`. The **new** identity registering correctly was confirmed by the
  maintainer's Level-5 check on 2026-07-30 (host registration + `auval -v aufx Anmr RTec`) — a
  human sign-off, not headlessly reproducible. The **old-session** effect described above is
  derived from the mechanism (the host matches on the identity, so it cannot resolve a pre-0.9.1
  reference) and was **not** separately observed; it is stated as a consequence, not as a
  measurement.
- **Closure:** this entry stays for as long as pre-0.9.1 builds are in testers' hands; it is
  removed once no tester is carrying one, and is then recorded in `POSTMORTEMS.md` only if it
  actually cost someone work.

## KI-017 — macOS: holding a letter or digit in a text field does not auto-repeat
Reported for the **Save Preset** name field: holding a letter or a digit types the character once
and then stops, while punctuation/symbol keys repeat normally. It is **not specific to that
field** — the same applies to every text entry in the plug-in (the knob/slider value boxes), and
it is a **macOS text-input behaviour, not an Anamorph or JUCE defect**.

Mechanism, traced end to end in the pinned JUCE source. A focused `juce::TextEditor` is a
`juce::TextInputTarget`, so `ComponentPeer::findCurrentTextInputTarget()` returns it
(`juce_ComponentPeer.cpp:291-301`). Both `keyDown:` and `performKeyEquivalent:` then funnel into
`NSViewComponentPeer::sendEventToInputContextOrComponent`, whose **first** act is
`[inputContext handleEvent: ev]` (`juce_NSViewComponentPeer_mac.mm:1655-1662`); JUCE's own
`redirectKeyDown` / `TextEditor::keyPressed` runs only if the input context declines the event
(`:1667-1668`). Printable characters therefore arrive through AppKit's `insertText:` (`:2442-2481`),
which is exactly where macOS implements **press-and-hold** — JUCE supports it deliberately (its
comments at `:2455-2458` and `:2626` describe the accent popup). "Special" keys take the other
branch — `doCommandBySelector:` (`:2483-2513`) → `redirectKeyDown` → `TextEditor::keyPressed` — and
can be delivered again on an OS repeat. In the effective Darwin build, the
confirmation overlay classifies repeated Return and keypad Enter and the
Save name field consumes them before `TextEditor::keyPressed`
(cmake/patches/juce-9.0.7-darwin-ordered-confirmation.patch:97-108,
src/PluginEditor.cpp:2440-2443). Printable-character repeat remains owned by macOS.

Two AppKit behaviours sit exactly on that path and both produce "letters and digits dead, other
keys fine":
1. **A non-Roman input source** (Pinyin, Zhuyin, ABC-Extended) consumes `a`–`z` as composition
   keys and `0`–`9` as candidate selectors while passing punctuation straight through. This
   matches the reported set — letters **and** digits — exactly.
2. **`ApplePressAndHoldEnabled`** (default on) hands the accent-capable keys to the press-and-hold
   panel instead of the key-repeat generator. On its own it does not account for digits.

- **Affected platform:** macOS only. Windows (`juce_HWNDComponentPeer_windows.cpp`) and Linux
  (`juce_XWindowSystem_linux.cpp`) deliver every repeat as an ordinary key event and are
  structurally unaffected.
- **Which of the two it is, and the user-side workaround** — in this order, seconds each:
  1. Switch the macOS input source to plain **ABC / U.S.** (not Pinyin, Zhuyin or ABC-Extended),
     reopen Save Preset, hold a letter and a digit. Repeat returns ⇒ cause 1, external.
  2. `defaults write -g ApplePressAndHoldEnabled -bool false`, then log out and back in (or
     relaunch the host). Repeat returns ⇒ cause 2, external. This is a **system** preference,
     deliberately left to the user.
  3. Pin the failing set precisely. "letters + digits fail, punctuation repeats" and "every
     printable character fails, Backspace/arrows repeat" point at different mechanisms; the second
     is exactly the `insertText:` vs `doCommandBySelector:` split above.
- **Confirming it is the OS, not the plug-in** (either check settles it): type into one of the
  plug-in's knob value boxes — the same no-repeat applies, because it is the same JUCE text-input
  path; or rename a track in the DAW itself — its own fields behave identically while the setting
  is on. The sibling plug-in **Anabasis** lands on the identical path (its save field is a plain
  `juce::TextEditor` with the same setup), so it must show the same behaviour on the same machine;
  if it does **not**, this attribution is wrong — see Closure.
- **Why no fix is attempted here.** Three routes were examined and all three are worse than the
  symptom. (1) Having the plug-in write `ApplePressAndHoldEnabled` itself: `NSUserDefaults` is
  **process-wide**, so a plug-in doing that silently changes the host's own text fields and every
  other plug-in in that process — state Anamorph does not own. (2) Bypassing the input context for
  printable keys: that is where dead keys, accents and CJK/IME composition live, so it would trade
  a repeat annoyance for broken non-Latin input — and it is a JUCE source patch, i.e. a Build
  System change under `ARCHITECTURE_REVIEW_GATE.md` + `DEPENDENCY_POLICY.md` (the pin is an
  immutable SHA, ADR-0022). (3) Synthesising the repeat from a `Timer` inside a `TextEditor`
  subclass: it would double-type for every user who has press-and-hold disabled, and it cannot
  read the user's System Settings repeat delay/rate.
- **Relationship to KI-009:** different mechanism, same control. KI-009 is a *focus* problem
  (REAPER-specific, the field stops receiving keys at all); this is a *repeat* problem that occurs
  with focus working correctly, in every host, on macOS.
- **Evidence [Verified (code path) / Unverified (the macOS-side attribution)]:**
  src/PluginEditor.cpp:400-410 (the field), src/PluginEditor.cpp:2487-2515 (show), src/PluginEditor.cpp:2557-2565 (focus);
  `juce_NSViewComponentPeer_mac.mm:1655-1668, 2442-2481`; `juce_ComponentPeer.cpp:291-301`. The
  JUCE trace is verified line by line against the pinned commit; the attribution to the macOS
  text-input layer is inferred from the symptom signature (letters **and** digits suppressed,
  symbols unaffected) and has **not** been observed on hardware. Steps 1–2 above are what move it
  to Verified and decide which of the two causes it is. Source inspection shows
  that `focusSaveNameField` has at most four delayed 50 ms retries. The dialog
  opening and an owned failed Save can start them (src/PluginEditor.cpp:2513,
  src/PluginEditor.cpp:459-467). `setSelectAllWhenFocused` fires once per focus gain, not per
  keystroke; the 24 Hz timer and the VBlank attachment only repaint; the UI-scale
  `AffineTransform` is not consulted by key routing; and both `getCurrentModifiersRealtime()`
  call sites are gated behind a held mouse button.
- **Closure:** if the DAW's own text fields repeat while the plug-in's do not — or if Anabasis
  repeats on the same machine — this attribution is wrong and the entry is re-opened as a
  host-side first-responder investigation (the same class as KI-009): `performKeyEquivalent:`
  reaches the JUCE view through the view hierarchy even when it is not first responder, whereas
  plain `keyDown:` requires first-responder status, so a host that reclaims first responder after
  the first key-down would drop exactly the printable-character repeats while special keys keep
  arriving.

## KI-018 — a fast click right after dismissing a pop-up can register as a double-click
Since 0.9.3 the click that dismisses a pop-up is consumed by the editor's `PopupShield` and reaches
no control — that part works. What it cannot do is un-count that click. If the user clicks again
**within the double-click timeout and close to the same spot**, the control that finally receives it
sees `getNumberOfMultipleClicks() == 2` and JUCE calls its `mouseDoubleClick`. On a knob that means a
reset-to-default or the numeric entry box, from what the user experienced as a first click.

**Mechanism, from the pinned JUCE 9.0.4.** The multi-click run lives on the *input source*, not on a
component. `MouseInputSourceImpl::registerMouseDown` records only position, time, buttons, touch flag
and peer id (`juce_MouseInputSourceImpl.h:581-599`), and `canBePartOfMultipleClickWith` (`:565`)
compares exactly those — the **target component is not part of the comparison**. Registration happens
in the event dispatch (`:238`) before any component is consulted, so a click the shield swallows is
already in the run by the time we could react to it.

**Why it is not fixed.** There is no in-bounds lever:

- `MouseInputSource` exposes **no** reset/clear API for the run — only getters
  (`juce_MouseInputSource.h:175`), and `mouseDowns[]` is private to the impl.
- `MouseEvent::setDoubleClickTimeout` (`juce_MouseEvent.h:374`) is **static and process-global**.
  Writing it from a plug-in would change double-click behaviour for the host and every other plug-in
  in that process — the same objection that ruled out writing `ApplePressAndHoldEnabled` in
  **KI-017**, and out of bounds for the same reason.
- Keeping the shield up for the whole double-click timeout would swallow the legitimate second
  click, contradicting the interaction contract the shield exists to enforce.
- Guarding inside each control's `mouseDoubleClick` re-creates the per-control approach the shield
  replaced: every knob, label, the imager and the A/B control would need it, and a control added
  later would silently miss it.
- Patching JUCE is a Build System change under `ARCHITECTURE_REVIEW_GATE.md` + `DEPENDENCY_POLICY.md`
  (the pin is an immutable SHA, ADR-0022), for a Low-severity cosmetic race.

- **What a tester sees:** with a drop-down or right-click menu open, click outside it to dismiss and
  then click a knob again quickly — the knob may jump to its default or open its value box instead of
  registering as a plain click.
- **Workaround:** pause briefly (past the system double-click time) or move the pointer more than a
  few pixels before the next click; either breaks the run.
- **What is NOT affected:** the dismissal guarantee itself. The first click still reaches no control,
  no parameter moves from it, and nothing is written to state. Severity **Low**.
- **What would close it:** a JUCE API to reset the multi-click run on an input source, or a
  per-source (rather than process-global) double-click timeout. Both are upstream changes.

## KI-020 — the pop-up dismissal guarantee is per-instance, not per-process
Since 0.9.3 the click that dismisses a pop-up reaches no control — **in the editor that owns the
pop-up**. With two or more Anamorph editors visible at once it does not hold across them.

**Mechanism.** JUCE modality is process-global. A menu open in instance A can block input to B.
Depending on host event routing, a click in B can take the same `internalMouseDown` path
(`juce_Component.cpp:2552-2595`): dismissing A's menu can allow the same mouse-down through
to B's control. B's `PopupShield` is not raised, because it is raised only from hooks owned by B's own
look-and-feels and by B's own `presetMenusOpen` — B has no way to know A opened a menu. So B's knob,
A/B control or Multiband split can act on a click the user meant only as a dismissal.

**Not introduced by the shield.** This is the pre-0.9.3 behaviour, unchanged: before the shield the
click reached a control in *every* instance, including the owning one. 0.9.3 removed the same-instance
half of the problem and left the cross-instance half exactly as it was.

**Why it is not fixed.** Closing it means one editor observing another's modal state. The available
routes are all out of bounds or worse than the defect: a process-wide registry shared between editor
instances is exactly the shared-static ownership INC-010 rejected (static-destruction order at DLL
unload); raising every instance's shield from any instance's menu would make an unrelated editor
unclickable whenever a neighbour opens a drop-down; and `PopupMenu::dismissAllActiveMenus()` is the
process-global call INC-010 ruled out for the same reason.

**2027-01-01 UTC, Linux control.** A private X11 host loaded two editors
from the same [VST3 stage](https://github.com/skyRolly/Anamorph/actions/runs/53109506499/artifacts/18390176521).
Dismissing a preset menu with a Bypass click or Width drag in the other
editor produced no parameter edits here. With the menu closed, the controls
did send edits. Keep this issue open for other host and focus paths.

- **What a tester may see:** two Anamorph instances side by side; open a drop-down in one and click a
  control in the other — the drop-down closes *and* that control responds.
- **Workaround:** dismiss the menu with a click inside its own editor first.
- **What is NOT affected:** everything within one editor. The single-instance case — which is what the
  0.9.3 CHANGELOG entry describes — is unchanged and complete. Severity **Low**: it needs two editors
  open simultaneously and a click aimed at the second one while the first has a menu up.
- **What would close it:** a JUCE signal identifying which component tree a modal dismissal belonged
  to, which would let a non-owning editor recognise the re-delivered click without shared state.

## KI-021 — a Linux per-user install does not displace an existing system-wide one
0.9.3 made the per-user location (`~/.vst3` + `~/.local/bin`) the installer's **default**, where
every earlier build installed system-wide. A user who ran `sudo ./install.sh` under 0.9.2 and then
takes the new default ends up with **both**:

| | VST3 | Standalone |
|---|---|---|
| new, per-user | `~/.vst3/Anamorph.vst3` | `~/.local/bin/Anamorph` |
| older, system-wide | `/usr/lib/vst3/Anamorph.vst3` | `/usr/local/bin/Anamorph` |

Both VST3 paths are default scan paths in REAPER, Bitwig and Ardour, so the host lists Anamorph
twice, and **which one it loads depends on its scan order** — the update can appear not to have
applied at all.

- **Why it is not fixed in code:** removing `/usr/lib/vst3/Anamorph.vst3` requires root, and the
  whole point of the per-user mode is that it never asks for it. Silently escalating from the
  no-root path would be worse than the duplication.
- **What the installer does instead:** after a per-user install it **detects** the system-wide copy
  (a plain `test -e`, no elevation) and prints what is still installed there plus the one command
  that removes it, `sudo ./uninstall.sh`.
- **What a tester sees:** two Anamorph entries after a rescan, or an "old" version loading after an
  apparently successful update.
- **Workaround:** `sudo ./uninstall.sh` (removes only the system-wide copy), then rescan.
- **Evidence [Verified]:** `packaging/linux/install.sh` (per-user summary block);
  `docs/procedures/PACKAGING.md` §Installers; `packaging/linux/INSTALL.txt` and
  `docs/user/INSTALLATION.md` troubleshooting entries.

## KI-022 — macOS: a user-moved copy is left behind, so two copies can coexist
Since 0.9.3 every macOS component is built **non-relocatable** (`BundleIsRelocatable=false`), which
is the fix for **INC-012** — relocation is what let the installer write over a copy the user had
moved (the Trash included) and report success while the standard location stayed empty.

The trade is the case relocation was designed for: a user who *deliberately* keeps `Anamorph.app`
in `~/Applications`, or a plug-in under `~/Library/Audio/Plug-Ins/…`, now gets a second copy at the
standard location on the next install. Both carry the same bundle identifier, and a host scanning
user *and* system plug-in folders lists Anamorph twice.

- **Why it is not fixed in code:** following a moved copy is precisely the behaviour INC-012 removed.
  A destination that depends on where a previous install ended up cannot be made reliable; a fixed
  destination can. The duplication is visible and removable, the INC-012 failure was neither.
- **What a tester sees:** after an upgrade, a copy at the standard location *and* the one they had
  moved; possibly two entries in a host that scans both folders.
- **Workaround:** delete whichever copy is unwanted. Only shows up on an **upgrade** of a
  hand-moved install, which no automated gate exercises.
- **Evidence [Verified]:** `packaging/macos/build-pkg.sh` (`build_component`);
  `docs/procedures/PACKAGING.md` §"macOS reinstall behaviour (idempotency)" §Not chased;
  `packaging/macos/INSTALL.txt`; INC-012 in `docs/POSTMORTEMS.md`.

## KI-023 — the Linux build does not load on distributions older than its glibc floor

The shipped Linux VST3 and Standalone are linked on the CI runner image, and a Linux binary records
the oldest glibc/libstdc++ version that provides each imported symbol. The **maximum** of those is
the oldest distribution the artifact can load on at all: below it the dynamic loader refuses with
`version 'GLIBC_x.y' not found`, before any of this project's code runs — the plug-in does not
appear in the host, rather than appearing and misbehaving.

Measured 2026-08-18 on the artifact this repository ships: **GLIBC_2.38** and **GLIBCXX_3.4.31**,
i.e. Ubuntu 23.10+ / Debian 13+ and GCC 13+. **Ubuntu 22.04 LTS ships glibc 2.35, so the plug-in
does not load there.**

- **Why it is not fixed here:** the floor was never chosen. It is whatever `ubuntu-latest` happened
  to be when the binaries were linked, and it rose retroactively when that image moved to 24.04.
  Lowering it means building against an older toolchain or a sysroot — a release-topology decision
  (which image, which container, whether the release build stops sharing the CI image), not a CI
  tweak. That decision has not been taken.
- **What is fixed:** it is no longer invisible. `scripts/check-linux-abi.py` asserts the floor on
  every push, on the **stripped** bytes and as the `linux` job's last step, so the run that raises it
  is the run that fails instead of a user's DAW — while still producing the suites' results and the
  artifacts, because the trigger is a runner-image move rather than anything in this tree. Raising it is now deliberate: change the declared constant in
  the same change and name the systems it drops.
- **Evidence [Verified]:** scripts/check-linux-abi.py (the declared floor and the gate);
  `docs/architecture/COMPATIBILITY_MATRIX.md` §"Linux runtime ABI floor".

## KI-026 — the x86-64 builds do not run on pre-Haswell Intel / pre-Excavator AMD CPUs

Every shipped x86-64 binary is compiled for AVX2: from 0.9.5 the **Linux** binaries and the
**`x86_64` slice of the macOS universal build** at `-march=haswell` (ADR-0031), and the **Windows**
build at `/arch:AVX2` (ADR-0032). Either way the compiler may emit AVX2, FMA, BMI1/BMI2, F16C,
LZCNT and MOVBE anywhere in the image. On an Intel CPU older than **Haswell (2013)** or an AMD CPU older than
**Excavator (2015)**, the first such instruction raises `SIGILL` — an illegal-instruction fault
**inside the host process**. The DAW reports a crash, or simply disappears; it does not report an
incompatible plug-in.

This is the mirror image of KI-023 in one respect and its opposite in another: like the ABI floor it
is a hard requirement below which nothing this project wrote gets to run, and unlike the ABI floor it
was **chosen**, with a measured benefit (−17.2 % of the engine's instruction count) and no change to
a single output bit.

- **Why the plug-in cannot say so itself:** the fault can be raised by code the dynamic loader runs
  before any Anamorph entry point does — static initialisers are compiled under the same flags. A
  `__builtin_cpu_supports` check would have to live in a separately compiled baseline translation
  unit gating the entire plug-in, which is a different build design, not a message.
- **Who is affected in practice:** on **macOS**, only a Mac old enough to be running macOS
  10.13–10.15 (the deployment target is 10.13, and High Sierra reaches Macs back to 2009); every Mac
  that can run a newer macOS already exceeds the floor. On **Linux**, the declared glibc/libstdc++
  floor (KI-023) already implies a distribution far newer than 2013, so the binding constraint is the
  hardware rather than the distribution. On **Windows**, any x64 machine with a pre-2013 Intel /
  pre-2015 AMD CPU — Windows 10/11 install on such hardware, so the floor binds on hardware there
  too, surfacing as `STATUS_ILLEGAL_INSTRUCTION` (0xC000001D) at plug-in load. **Only Apple Silicon
  carries no such requirement.**
- **Recovery for someone affected:** none in-product. The requirement is stated in
  `docs/user/INSTALLATION.md` and `docs/user/USER_MANUAL.md` §2 ("What you need") so it is visible
  before install.
- **Evidence [Verified]:** CMakeLists.txt (the `AnamorphHardening` x86-64 baseline block, both
  branches); `docs/policies/COMPATIBILITY_POLICY.md` §"Runtime compatibility: the x86-64 ISA floor";
  `docs/architecture/design-decisions/ADR-0031-x86-64-isa-baseline.md`;
  `docs/architecture/design-decisions/ADR-0032-msvc-avx2-baseline.md` (the Windows half, with the
  per-push blocking A/B gate).



## KI-027 — latency re-report runs on the audio thread under host automation

> **RESOLVED 2026-09-01 (engineering-review round 4, decision D-1).** The maintainer **approved** the threading-model
> change this entry filed for Architecture Review, and it is **implemented**: `requestLatencyUpdate()`
> (`src/PluginProcessor.cpp`) delivers synchronously on the message thread and, anywhere else, stores one
> atomic request that a processor-owned 20 Hz timer serves on the message thread, editor open or not. The two
> candidate fixes refuted in round 2 (editor polling, `AsyncUpdater`) stayed refuted. Everything below is the
> round-1/2 diagnosis, kept as the record; the "awaiting sign-off" language in it is historical. The
> architecture docs it says were "left for the gated fix to reconcile" were reconciled by round 4
> (`LATENCY_MODEL.md` §delivery thread) and this banner (`THREADING_POLICY.md` rule, round 12).
> Round 15 (2026-09-02, ER-STATE-19) routed `prepareToPlay` through the same request, closing the one
> caller that still delivered from the host's thread (State test 30; `--reprepare-race-probe`).
>
> **The trigger described below no longer exists (0.9.7, ADR-0034).** The reported latency is now a
> function of the Oversampling SELECTION alone, so the "when it fires" condition — a Drive or
> Algorithm automation lane crossing the engagement threshold — cannot change the value. The audio
> thread still reaches `parameterChanged` and still requests an update, but `setLatencySamples` finds
> the number unchanged and returns without notifying, which is the "when it costs nothing" bullet
> below for every automation lane rather than for most of them. **The D-1 mechanism is kept in full**
> and is not now redundant: a host that restores session state from its own thread (RISK-007) writes
> the Oversampling Setting, which IS value-changing, and that is the requester State tests 22 and 27
> were re-instrumented onto in the same change.

**Filed 2026-08-31 (engineering-review round 1, finding ER-RT-01; confirmed by two independent
adversarial verifications against the then-pinned JUCE 9.0.1 tree; `juce_MouseInputSource.cpp` and
`juce_Desktop.cpp` are byte-identical at the 9.0.2 pin — ADR-0054 — and at the 9.0.3/9.0.4 pins — ADR-0060 / ADR-0061).**

The processor registers itself as the APVTS listener for `pid::drive` and `pid::algorithm`
(`src/PluginProcessor.cpp:59-60`), and `parameterChanged` → `updateLatency()` →
`setLatencySamples()` runs **synchronously on whatever thread changes the parameter**. Under VST3
host automation that thread is the audio thread (`JuceVST3Component::process` →
`processParameterChanges` → `setValueAndNotifyIfChanged`), and JUCE dispatches parameter listeners
inline on the calling thread under two CriticalSections (the parameter's `listenerLock` and the
APVTS `LockedListeners` mutex).

- **When it costs nothing:** `setLatencySamples` fires `updateHostDisplay` only when the reported
  value actually CHANGES — so the common case (automation that does not cross the oversampling
  engage threshold, or oversampling off) takes the two listener locks and returns.
- **What it needs first (round-2 correction, narrowing this entry):** oversampling is **not a host
  parameter at all** — it lives in `InternalState` (`int_oversample`, default `1` = "Off (1x)") and
  no automation lane can move it. At factory defaults `predictLatency` is identically 0, so the
  expensive branch is **unreachable** until the user has deliberately selected 2x/4x/8x in
  Settings. This is a precondition the original filing did not state.
- **When it fires:** with oversampling so selected, a Drive automation lane crossing the engage
  threshold (Drive defaults to 0 dB, so any upward lane crosses it on its first ramp), or an
  Algorithm lane switching between the linear and Chorus/Dimensional classes, triggers the
  wrapper's `audioProcessorChanged` → `ComponentRestarter`: on the audio thread that is
  `triggerAsyncUpdate` → (Linux) `InternalMessageQueue::postMessage` = a `ScopedLock`, a
  `ReferenceCountedArray::add` (heap), and a `write()` syscall whenever the message pipe is not
  already signalled — inside `process()`. (JUCE 9.0.3 replaced the per-message byte count with a
  `socketSignalled` flag, so a burst of posts before the message thread drains the pipe now costs
  one `write()` rather than one each; the lock and the heap `add` are unchanged — ADR-0060.) The
  AsyncUpdater CAS collapses repeats *within one message-loop period*, so the typical rate is once per engage/disengage crossing and the worst-case BOUND is once per block for a lane chattering across the threshold. VST3 delivers at most one listener dispatch per parameter per block, so nothing is faster than that.
- **The worse variant:** a message-thread edit of the same parameter holds the parameter's
  `listenerLock` while synchronously calling the host's `restartComponent(kLatencyChanged)`
  (unbounded host work); concurrent audio-thread automation of that parameter then blocks on the
  same lock — a real dropout mechanism, needing the GUI + automation coincidence. **Milder than
  filed on two of three platforms** (round-2 correction): `juce::CriticalSection` enables
  `PTHREAD_PRIO_INHERIT` on Linux and macOS, which mitigates — though does not bound — the
  inversion; Windows uses a plain `CRITICAL_SECTION` with no priority inheritance. The blocked
  window is bounded by the host's own `restartComponent` work.
- **Why it is filed rather than fixed:** the value chain is correct (the LATCHED latency and its
  silent-bottom safe points are untouched — see `docs/architecture/LATENCY_MODEL.md`); the defect
  is *delivery thread* only. Any fix changes the threading model of latency notification — an
  **Architecture Review Gate** item (`AI_AGENT_POLICY.md` hard stop) requiring maintainer sign-off.
  **Round 2 refuted two of the candidates originally listed here.** Deferring to the editor's
  24 Hz poll is not viable: that timer is the only message-thread tick in `src/`
  (`src/PluginEditor.cpp` `startTimerHz (24)`) and does not exist with the editor closed, so a
  closed-editor render would never tell the host about a latency change at all — a worse,
  user-visible defect. An `AsyncUpdater` is not a fix either: its trigger reproduces the very
  `postMessage` (lock + possible reallocation + a `write()` unless the pipe is already signalled) that is the cost, removing only the
  inversion. The surviving design, and what D-1 now asks the maintainer to approve, is: keep the
  synchronous call when `juce::MessageManager::existsAndIsCurrentThread()`, and otherwise set one
  relaxed atomic flag consumed by a processor-owned ~20 Hz `juce::Timer`. See
  `worklogs/engineering-review/ENGINEERING_REVIEW_PROGRAMME.md`, decision D-1.
- **Documented-model drift (reported per C6, corrected only in the code comment):**
  `docs/architecture/LATENCY_MODEL.md:43-45` states "the message thread updates PDC", while
  `docs/architecture/THREAD_MODEL.md:74` itself concedes value callbacks arrive on the audio
  thread under automation; the comment above `parameterChanged` repeated the message-thread
  assumption and now states the fact instead. The two architecture docs are left for the gated
  fix to reconcile, whichever way the maintainer decides.
- **Enforcement-scope note (ER-RT-02, fixed the same day):** no tier could have caught this class
  in `setParameters`' own body either — `check-realtime.py` now seeds `setParameters`/`toEngine`
  (with self-test liveness), closing the static half; RTSan still enforces only from the
  `process` annotation down.
- **Evidence [Verified]:** src/PluginProcessor.cpp:59-60, :117-134; pinned JUCE
  `juce_audio_plugin_client_VST3.cpp:3562/:3590/:3536`, `juce_AudioProcessorParameter.cpp:110-121`,
  `juce_AudioProcessorValueTreeState.cpp:148-203`, `juce_AudioProcessor.cpp:415-436`,
  `juce_VST3Common.h:1642-1653`, `juce_Messaging_linux.cpp:79-92`.

## KI-028 — a lost mouse release during a value-box drag leaves the host gesture open

> **NARROWED TO macOS, 2026-09-01 (engineering-review round 3).** The Linux and Windows halves are
> FIXED. `anamorph::gui::DragGestureOwner` (`src/gui/LookAndFeel.h`) gives the editor a named handle
> to the value box, and `AnamorphAudioProcessorEditor::abortAbandonedDragGestures()` closes the
> gesture in the same reconcile pass that already cleared the visual flag. State test 21 measures it
> with a positive control first, so "no leak" cannot be confused with a blind check.
>
> Round 3 also established which abandonment paths actually EXIST, rather than assuming. Of six
> candidates, five are closed by JUCE itself — it synthesises the missing release on the next event
> that reaches the peer, and a component's own destruction fires the RAII close. The survivor is a
> release the OS delivers to no JUCE peer at all. Measured and REFUTED: destroying the editor
> mid-press does NOT leak, despite `sliderAtts` being declared after the knobs and so destructing
> first; the RAII close still lands (guarded as leg 5 of the same test).
>
> **The macOS residual was why this entry stayed open** at the end of round 3. The reconcile's
> predicate needs the REAL button state, and JUCE's realtime modifier query returns cached state on
> macOS — the same mechanism as KI-013 — so the sweep never ran there. That half needed a different
> signal, not a different sweep, and was not a matter of choosing the other candidate design: both
> designs considered in round 2 shared this predicate.
>
> **CLOSED 2026-09-01 (round 4).** That different signal is
> `anamorph::gui::anyPhysicalMouseButtonDown()` (`+[NSEvent pressedMouseButtons]` on macOS,
> forwarding to JUCE elsewhere), which both editor predicates now read. The entry is RESOLVED — see
> the registry row — and everything below this banner is the round-2/3 diagnosis, kept as the
> record rather than rewritten.

**Filed 2026-08-31 (engineering-review round 2, finding ER-GUI-04).** A residual of the round-1
fix for KI-010's third gesture-less path, found by reviewing that fix rather than by a report.

Since 0.9.6 the knob value box holds a `juce::Slider::ScopedDragNotification` for the duration of
the press (`src/gui/LookAndFeel.cpp`, `ValueBox::mouseDown`/`mouseUp`), which is what gives a
value-box drag its Undo step and its host touch/latch bracket. The gesture is closed by `mouseUp`.

**When `mouseUp` never arrives** — the press is released outside the plug-in window, or the macOS
cached-modifier case of KI-013 — the gesture stays open. The editor already reconciles the *visual*
half of exactly this situation (`src/PluginEditor.cpp`, the release-outside block clears the
`dragging` property on every animated widget), but it cannot close the gesture: `ValueBox` is
declared in an unnamed namespace inside `LookAndFeel.cpp`, so nothing outside that file can name
it, and the notification is an RAII member.

- **Consequence while it is open:** `pollUndoCoalesce` returns early on its "a user gesture is in
  progress → never commit mid-gesture" guard, so **no edit becomes an undo step** until the next
  value-box press (whose `mouseDown` assignment destroys the stale notification and closes it). A
  host recording touch/latch automation likewise sees the lane still held.
- **Why it is not a regression in the ordinary sense:** before 0.9.6 that drag opened no gesture at
  all and produced no undo step ever. This is a narrower failure of a strictly better behaviour.
- **Why it is filed rather than fixed here:** the two candidate designs are a decision, not a
  detail. (1) Give `ValueBox` its own timer that closes the gesture when
  `ModifierKeys::getCurrentModifiersRealtime()` says the button is really up — self-contained, and
  inert on macOS for the same KI-013 reason the editor's reconcile is. (2) Have the box publish a
  type-erased "release" hook the editor's existing reconcile can call — fixes macOS too, but adds a
  cross-file lifetime contract. Round 3 picks one.
- **Evidence [Verified]:** src/gui/LookAndFeel.cpp (`ValueBox::mouseDown` creating the
  notification, `mouseUp` releasing it); src/PluginEditor.cpp (the release-outside reconcile,
  which clears `dragging` and cannot see the notification); src/PluginProcessor.cpp
  (`parameterGestureChanged` counting `openGestures`, `pollUndoCoalesce`'s mid-gesture guard);
  pinned JUCE `juce_Slider.cpp` (`ScopedDragNotification` sends drag start/end from its
  constructor/destructor).

## KI-030 — Level Match drifts after an A/B switch between slots that differ only in continuous controls

> **RESOLVED 2026-09-24 (ADR-0007, Amendment of 2026-09-24, F13(2); worklog §K–§L).**
> - **The A/B drift — fixed.** Where the destination slot's gain is restored, the engine now re-arms
>   the loudness analysis whenever the two slots differ in anything it reads, so the correct restored
>   value is no longer dragged back toward the previous slot: +1.59 / −1.84 dB → +0.10 / +0.04 dB
>   against a fresh instance at the destination, settling in ~0.12 s instead of ~2.5 s on a Drive
>   2 ↔ 8 switch (Test 67, State test 131). Slots that differ only in Output Gain, Level Match itself
>   or nothing at all keep their settled analysis, as before.
> - **A re-prepare at an unchanged sample rate — fixed.** The match is kept (bit-identical) and only
>   the analysis restarts: +2.46 dB for ~2.2 s → +0.04 dB at Drive 8. With Level Match on, the kept value
>   is also the applied gain from the first block — audio resumed below the silence→audio detector used
>   to glide 0.12 s from 0 dB to it (−70 dBFS: 6.03 dB off at the first sample; Devin review, corrected
>   2026-09-25; Test 68, State test 132). A re-prepare after a restore
>   that changed what the measurement reads still measures afresh, and so does one made before the match
>   has caught up with a change to what it reads, however that change arrived: a live edit or drag,
>   an undo, redo, preset or A/B switch. Keeping it there played the previous sound's match — 2.25 dB
>   loud for Width 1 → 2, 3.02 dB for Drive 8 → 2, at a re-prepare 5 ms after the edit (Devin review,
>   corrected 2026-09-25; ADR-0007, Amendment of 2026-09-25; Test 69, State test 133). The match is
>   kept again once it has caught up, 2–4 s after a large change. The same holds for an **A/B slot's
>   remembered gain**: the engine now records, with each slot's gain, whether it was the measure's
>   confirmed answer for that slot's sound, and restores it as caught up only then, at the same sample
>   rate, for the same sound. A slot left 0.3 s after a Drive 8 → 12 edit, switched back to and
>   re-prepared, used to keep its unconverged gain 1.53 dB off; it now measures afresh (Devin review,
>   corrected 2026-09-25; ADR-0007, Amendment of 2026-09-25, A/B provenance; Test 70, State test 134). A
>   slot left before that confirmation, but after Level Match had heard about a second of its new sound
>   — in one visit, or in several short ones that add up — now comes back at the level the measure had
>   found for it, and a re-prepare keeps it: left 1.1 s after the same edit, it came back 0.81 dB off
>   and was measured afresh by a re-prepare; it now comes back within 0.03 dB and is kept, and switching
>   back and forth every 0.3 s confirms it by the fourth return instead of never (corrected 2026-09-26; ADR-0007, A/B
>   provenance, revision of 2026-09-26; Test 73, State test 137). Still recorded, not changed, and since
>   2026-09-27 filed as its own issue, **KI-032**: an A/B switch made while the host processes far faster than
>   real time, or while the message thread stalls, can adopt a partly written slot. That is more than a level
>   not caught up: the switch plays a sound neither slot holds, and the slot's measured level is thrown away
>   (ADR-0007, A/B provenance, "A slot adopted partly written", reclassified 2026-09-27) — **fixed the same
>   day** (ADR-0057, Accepted; KI-032 RESOLVED): the switch lands whole, and a measured slot lands measured. A
>   caught-up gain restored by an A/B switch made during the fade-out of another switch — a band-count
>   change, say — is now kept by a re-prepare in the ~28 ms fade-in that follows, too. It was flushed
>   there, playing 1.6 dB off for the ~2 s the match took to come back; a transport stop or a switch
>   away there left it to be thrown away by a later re-prepare (Devin review, corrected 2026-09-26; ADR-0007, Note of
>   2026-09-26, the duckMeasDirty lifecycle; Test 72, State test 136). Nor is the caught-up gain thrown away
>   any longer when **Velvet Density holds a NaN** — from a host's automation, or "nan" typed into its value box —
>   which the Velvet ignores, playing the density it had: the match counted it as a change to the sound, so
>   every same-rate re-prepare measured afresh, and so did the one after a return to an identical Velvet slot
>   (−8.31 → 0 dB, where the same processor given the density itself kept −8.33; Devin review, corrected
>   2026-09-26; ADR-0007, Note of 2026-09-26, the non-finite Velvet Density; Test 74, State test 138). A
>   **new sample rate** still measures afresh, by decision: it plays +2.7 to +3.3 dB off at Drive 8–10 for ~3 s, where carrying the value across
>   measured within 0.13 dB on Haas programmes — recorded as a candidate, not adopted (ADR-0007,
>   F13(2) Q5; worklog §L3–§L4).
> - **The engage cases — decided, not defects.** A Level Match engage that also changes the sound still
>   starts from unity (from the slot's gain at an A/B switch), and a gain-only engage made shortly
>   after a sound change lands on a value that is still converging; forced swaps without an A/B
>   switch (preset load, undo, redo) keep behaving like the same live edit. All three are the
>   measure's own accepted lag, kept by the F13(2) decision (questions 2–4). The gain-only engage
>   lands on that value whether or not the measure has caught up with the change: it is the value
>   Level Match left on throughout would be publishing, and heading for, at that moment. Starting
>   from unity instead measured worse in 54 of 75 engine cases, split about evenly on a wider
>   processor set, and brought back KI-031's swell on Undo of Apply after an edit (Devin review,
>   re-examined 2026-09-25; ADR-0007, Note of 2026-09-25, stale engage; Test 71, State test 135).
>   One consequence is recorded with it: after an edit that makes the sound louder while Level
>   Match is boosting — a narrowed image widened at Drive 0 — the engage steps up to the old boost
>   (+4.25 dB above the level before on uncorrelated noise), louder than both the level before and
>   the level after, the surge Level Match on throughout plays too, because the prediction reads
>   only Drive and Mix.
> Everything below is the pre-resolution record.

An A/B switch restores the destination slot's remembered Level-Match gain, and that value is right
(within 0.03 dB of a fresh instance at the destination). But the loudness analysis is re-armed only
when the switch changes the signal path — a discrete field such as the algorithm — so when the slots
differ only in Drive, Mix, Width or Amount, the integrators still describe the previous slot's audio
and pull the gain away from the restored value within ~100 ms. Measured through the processor: 0.22 to
5.8 dB off, depending on the change and the programme, back within 0.1 dB after 1.8–4.5 s. Switches
that change a discrete field, preset loads, undo and redo are not affected in this way.

- **Why it is not fixed here:** re-arming the analysis when a slot's gain is restored keeps the gain
  within 0.042 dB, but it changes ADR-0007's "re-armed in exactly one place" rule and reverses the A/B
  row of its dimMode table — an ADR amendment and an owner decision. Re-measured for F13(2) (worklog
  §K): this is the one transition where the matcher's two halves disagree — the restored gain is the
  slot's, the analysis the previous slot's — and a narrower re-arm, only when the slots differ in
  something the measurement reads, removes it (+1.59 → +0.10 dB, settle 2.4 s → 0.12 s) without
  touching identical slots or any other route. It still changes ADR-0007's re-arm rule: owner
  question 1 of §K6.
- **Evidence [Verified]:** `worklogs/NONFINITE_PARAMETERS_AND_F13.md` §E, §K; ADR-0007, note 2026-09-24.
- **The same staleness, at a Level Match engage (2026-09-24):** since KI-031's resolution a switch that
  turns Level Match on starts at the published value only when nothing the measurement reads changes.
  An engage that also changes the sound still starts from unity — or, at an A/B switch, from the
  slot's injected gain — (measured −7.72 to +7.43 dB against a fresh instance at its worst), and a gain-only engage within ~2 s of a sound change lands on a value
  still converging (4.5–5.7 dB mean error over the first 500 ms at 16 ms after the change). Both wait
  on the same F13(2) decision (worklog §J4, §K).
- **A re-prepare at an unchanged sample rate (2026-09-24):** with Level Match on, every
  `prepareToPlay` flushes the published gain (decided: ADR-0007's review-gate scope, "a re-prepare
  still resets all of it"), so the output plays 2.3–3.1 dB louder than matched (three programmes) for
  ~2 s while the measure re-converges — although the flushed value was still right (keeping it:
  +0.04 dB). Whether to keep it
  at an unchanged rate is owner question 5 of worklog §K6.

## KI-031 — turning Level Match on can briefly play louder than before and after

> **RESOLVED 2026-09-24 (owner ruling O4g; ADR-0007, Amendment 2026-09-24).** A switch that turns
> Level Match on and changes nothing Level Match's measurement reads — Undo of Apply, re-engaging by
> hand after Apply, an engage from a low Output Gain, a preset or undo that only turns Level Match on —
> now starts at the matched level: +2.3 / +4.5 / +5.7 dB → 0.00 dB at Drive 4 / 8 / 10, and the dip at
> a positive match is gone (Test 66, State test 130; worklog §J). What remains is not this issue's
> mechanism but the measurement's: an engage that also changes the sound still starts from unity
> (outside an A/B switch), because the published value describes the previous sound, and a gain-only
> engage made shortly after a sound change lands on a value that is still converging. Both are F13(2), recorded under KI-030 and since kept by decision (ADR-0007, Amendment of 2026-09-24, F13(2)).
> That landing was re-examined against Level Match's currency on 2026-09-25 and kept (ADR-0007, Note of
> 2026-09-25, stale engage). Where the converging value is a boost above the level heard before —
> an edit that made the sound louder while Level Match was boosting — the engage steps above both
> levels, this issue's signature from the measurement's side; it is recorded under KI-030.
> Everything below is the pre-ruling record.

While Level Match is off, the gain it would apply rests at unity (0 dB). When a switch turns it on,
the output hands over from Output Gain to that gain at the silent bottom of the switch's fade, and
the gain then glides to the matched value, within 0.1 dB after about 0.6 s. The fade-in therefore
starts at the processed signal's unmatched level. When the level before and the matched level are
both below that — **Undo of Apply** (Apply set Output Gain to the matched gain), re-engaging Level
Match by hand after Apply, or engaging it with Output Gain below the matched gain — the output swells
above both. Measured through the processor (48 kHz / 256, pink noise at −18 dBFS, Haas):
+2.3 / +4.5 / +5.7 dB at Drive 4 / 8 / 10 for Undo of Apply, peaking ~130 ms after the action;
+4.4 dB for the hand re-engage; +4.5 dB for an engage from Output Gain −12 dB; +0.7 dB for a user
preset that turns Level Match on from −3 dB. With a matched gain above 0 dB it is a small dip instead
(−0.35 dB at +0.7 dB). The size scales with the matched gain. An A/B switch, turning Level Match
off, Apply itself and Redo are not affected, and a host reset during the switch lands the gain.

- **Why it is not fixed here:** every fix changes how the Level-Match engage sounds, which ADR-0007's
  note of 2026-09-24 reserves for the owner. Six behaviours were measured; all leave the measurement,
  A/B and both suites unchanged, and they differ in which engages they fix and what else they touch.
- **Evidence [Verified]:** `worklogs/NONFINITE_PARAMETERS_AND_F13.md` §I (decision record §I6);
  ADR-0007, note 2026-09-24.

## KI-032 — a bulk swap under burst processing can adopt a partly written sound

> **RESOLVED 2026-09-27 (ADR-0057, Accepted — approved by the repository owner and implemented; 0.9.9).**
> An A/B switch, Undo, Redo and a preset load now publish a completion after their last parameter store,
> and the audio thread, which takes the request word with acquire before and after reading the
> parameters, adopts nothing until it has taken that completion. The previous sound keeps playing at full
> level while the new one is written; the swap then starts, ducked, on a snapshot holding the complete new
> sound, so the bottom, a host reset and a re-prepare all adopt the complete destination or nothing, and a
> measured Level Match record lands measured. Real-time playback without a stall is unchanged; in an
> offline render the switch lands later by the time the writing took. **The workaround below is no longer
> needed.** Evidence: DSP Test 75 (7,791 engine-level interleavings), State test 139 (rewritten as the
> regression), State test 140 (1,358 interleavings through the processor on x86-64 Linux, every path), the deterministic
> enumeration of worklog §U4 (0 of 1,245 on the final code; the pre-fix head 689), the permanent probes
> `--bulk-swap-probe` and `--bulk-swap-stress` (ADR-0057, *Evidence*; worklog §V). Everything below is the
> diagnosis, kept as the record; its "not fixed" and "Proposed" language is historical.

**Confirmed 2026-09-27** (the Devin review of `9e38310`, "A/B switches can adopt incomplete slot state";
worklog §T). **Not fixed:** every fix is a threading-model change, gated on Architecture Review
(`ARCHITECTURE_REVIEW_GATE.md`; KI-027 is the precedent). The owner's decision and the recommended fix
are ADR-0057, **Proposed**.

An A/B switch, Undo, Redo and a preset load each ask the audio thread for a short masking duck and
then write the new sound one parameter at a time. The duck swaps everything at its silent bottom, about
6 ms of audio after the request is taken, using whatever the parameters read in that block. Nothing
tells the audio thread whether the writes are finished. In real time they are: the writes take about a
tenth of a millisecond here and the duck takes six. When the host processes those 6 ms of audio faster
than the writes take, the bottom adopts a partly written sound:
- **Burst processing:** an offline render, a host that renders ahead of playback, or one that calls the
  plug-in with many small blocks back to back.
- **A stalled message thread:** a slow host parameter notification, or the GUI thread preempted for
  longer than the audio takes to reach the bottom (~10 ms at 256-sample buffers).

**Measured** (x86-64 Linux, 48 kHz / 256, through the processor):
- **When it happens.** A switch between slots differing in 2–8 settings was always complete at 1–4×
  real time.
  - At 16× it was complete in all but one of 240 trials: the message thread was ~1 ms late with that
    switch's writes (worklog §U1).
  - At 64× it rarely adopted the previous slot whole: 5 of 240 trials in §T, and 8 of 240 in §U, one of
    them a mixture.
  - From ~100× on it adopted a mixture (for example B's Drive with A's Width, the Devin case) or the
    previous slot whole.
  - At real time, a single message-thread stall of ~12 ms after the first write gave a mixture in about
    a third of switches (40 of 120 in §U).
- **What is heard.** The fade-in plays the adopted mixture. The remaining settings then glide in, or a
  discrete one ducks a second time.
  - The output differs from a complete switch from the bottom on, by −0.8 to −6.2 dB relative to the
    signal over the fade-in: −19.4 to +3.1 dB across §U1's six combinations.
  - In the case State test 139 measures it is identical again about 50 ms later.
  - It is never a click: every path is ducked.
- **Level Match.** The destination slot's measured level is restored as not measured, because it was
  judged against the mixture. A same-rate re-prepare in the fade-in then throws it away (−8.08 dB → 0,
  where a complete switch keeps −8.79 dB), and it re-measures over ~2 s.
- **Other paths.** A host reset or a re-prepare that lands inside the writes adopts the partly written
  sound too, and so does a factory preset load.

**Workaround:** none needed during real-time playback. During an offline render, avoid switching A/B,
undoing or loading a preset mid-render. If you do, the render settles to the new sound shortly after
(about 50 ms in the measured case). With Level Match on, a same-rate re-prepare before it has
re-measured makes it measure the new slot's level again, over ~2 s.

- **Why it is not fixed here:** making the swap wait for the writes needs the audio thread to learn,
  with an acquire, that they are finished. The request word it reads is relaxed and carries no
  completion, and a new atomic ordering is a threading-model change (`THREADING_POLICY.md`,
  *Enforcement*).
- **The fix, specified (ADR-0057, Proposed; completed 2026-09-27, worklog §U).** The request word gains a
  sequence number and a completion published with release. The audio thread takes it with acquire before
  and after reading the parameters. It keeps the previous sound playing, at full level, while the writes
  run, and starts the swap only on a snapshot read after the completion. So nothing waits at the silent
  bottom and no time-out is needed.
- **The prototype.** On a scratch prototype it adopted no partly written sound:
  - in 1,245 enumerated interleavings;
  - in 9,240 threaded trials, from real time to free-running and through 12 ms stalls;
  - in the 1,680 + 120 trials of the probe that measured this issue, where every bottom took the complete
    new sound and kept its measured level. It left both existing suites unchanged outside State test 139, and each of five
  deliberately broken variants let the defect through again.
- **What remains:** a human Architecture Review, as ADR-0057's gate record states. *(Given 2026-09-27 by
  the repository owner; implemented the same day — see the banner above.)*
- **Evidence [Verified]:** State test 139 (the adoption field by field, the Level-Match loss, the
  settling, a host reset and a re-prepare, the algorithm written first, a threaded race); worklog §T
  (the threaded probes, TSan clean, the stall, the preset load, the prototype); worklog §U (the
  reproduction on the branch head, the protocol, its proof and its prototype evidence); ADR-0057; ADR-0007
  (A/B provenance, "A slot adopted partly written", reclassified); ADR-0036 §25 (note of 2026-09-27).

## Actual combined-main reconciliation (2026-10-26)

At actual main `14bde706e2d121c9970cf00c757cb12d3178b9a5`, Build 40221042187/macOS job
121252472086 failed the existing x86_64 Rosetta DSP Test 61 assertion:
"R7 scope: ...and they are exactly the newest frames, oldest first".
The suite ended at 940 checks, one failure, exit 1. Counts were exact but the
frame-order/value check failed at written=17199, got=16384, index=15933.
The printed expected and actual pairs both display `(0x1.05bp+14,-0x1.05bp+14)`;
that diagnostic alone does not establish why the assertion failed.

This is a confirmed main validation failure with unconfirmed cause, not a
diagnosed product/threading defect, timing issue or waived test. The Rosetta
StateTests command after the failed DSP invocation did not run in that step.
Native Intel/arm64 and AU/pluginval results do not substitute for the failed
Rosetta check. Keep it separate from run 40036154695's AU teardown observation.
No retry or product/test behavior change was made by this documentation audit.

## Apple Silicon AU validation and symbol coverage (2026-12-26 UTC)

On PR #322 at `b8092641`, the [macOS job](https://github.com/skyRolly/Anamorph/actions/runs/52010356754/job/160811032723)
passed the AppKit replay, then failed AU pluginval at strictness 10,
randomise pass 3/3 (seed `0x3a09c67`). After `SUCCESS`, an uncaught
`std::__1::bad_function_call` led to Abort trap 6 and exit 9. The gate
failed on the first crash. The log lacks a first-throw stack, so the
similarity to the earlier [Intel AU abort](../worklogs/CI_1957_NATIVE_INTEL_AU_TEARDOWN.md)
does not establish the same throw site or ownership.

The [staged images](https://github.com/skyRolly/Anamorph/actions/runs/52010356754/artifacts/17940771315)
and [developer symbols](https://github.com/skyRolly/Anamorph/actions/runs/52010356754/artifacts/17940841075)
matched by UUID on both slices of VST3, AU and Standalone. Each dSYM
had 48 x86_64 compile units. That count does not establish complete
source coverage for the corresponding format. All three arm64 slices lacked
`__debug_info` and `__debug_line`. The AU arm64 UUID was
`B59EDDB8-EB68-330F-84D0-A08C79576AB8`. The aggregate check passed
despite the missing arm64 source information. This limits diagnosis and
does not explain the abort. The Intel AppKit check 23 issue is separate.

## Rosetta Test 61 recurrence (2026-12-13 UTC)

Main `98232689b7dd689b61ff3c56a1842a3d79ed9d25`, Build 49167681691/macOS
job 151250943811, again failed the serial x86_64 Rosetta DSP Test 61: 7,621
checks and one failure. At `written=17199`, `got=16384`, `index=10949`, the
printed expected and actual pairs both displayed
`(0x1.6fap+13,-0x1.6fap+13)`. The translated State suite did not run after
the failed DSP command. The cause remains unresolved; no check is waived.

The retained failing executable and the earlier passing 9.0.7 executable have
different full-file hashes and UUIDs but identical x86_64 code sections.
The failing code reloads the right sample for the diagnostic print, so the
printed pair does not establish the right operand or flags at the comparison.
The earlier 14bde706 failure predates the ADR-0070 atomic ring and remains a
separate observation. The owner-authorized Phase II completed four bounded
original/observer DSP runs without reproduction; it is not a product fix.
The issue stays **OPEN**, with active investigation deferred and recurrence or
supported-host observation triggers in [RISK-021](FUTURE_RISKS.md#risk-021---recurrent-rosetta-test-61-failure-cause-unresolved).
Product impact is unconfirmed; all existing gates remain blocking. See the
[investigation and evidence](../worklogs/2026-10-25-normal-validation.md#rosetta-test-61-recurrence-on-main-2026-12-13-utc)
and [Phase II report](https://github.com/skyRolly/Anamorph/blob/dc67f1a242577882f2c2144ffd13177d73361b17/TEST61_PHASE2_REPORT.md).


## Native Intel AppKit replay callback completion (2026-12-14 UTC)

The native Intel replays on main `4c585246` and PR #277 head `09c96912` failed
check 23 after their DSP and State suites passed. That check waits for a queued
text-insertion callback to publish completion; the original logs do not show
which callback stage was reached. Three focused instrumented replays did not
reproduce the failure. Their timings do not establish a cause or repair, and
product impact is unconfirmed. The owner deferred further active investigation
and accepted the unresolved residual risk for continued 0.11.0 preparation
subject to all mandatory gates. Both failures, diagnostic identities and
reopening criteria remain OPEN in [RISK-022](FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure).
PR #289 later failed the same completion assertion at `b44cc32f` in
the normal native Intel replay. The original retained binary and log were
verified. The integrated `fdfad503` Intel replay passed with its own binary.
The failed process supplied no callback-stage observation. The recurrence
reopens evidence collection while supported-host impact remains unknown.
[Failed job](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/job/155836639798) [Phase IV evidence](https://github.com/skyRolly/Anamorph/blob/619201b0bd72a8959b53e2422d4f3bd07e4cc262/RISK022_RECURRENCE.md)

The [PR #305 recurrence](https://github.com/skyRolly/Anamorph/actions/runs/51546003693/job/159306205460)
recorded a successful post and no callback entry through the failed check.
One CF call spanned the three-second wait budget. The handled source and
reason for the delay are unknown. The [later PR #302 failure](https://github.com/skyRolly/Anamorph/actions/runs/51820697850/job/160206719182)
also recorded no callback entry through check 23, before Return routing.
Neither trace establishes that the native text receiver rejected input.
The [PR #309 failure](https://github.com/skyRolly/Anamorph/actions/runs/51914047568/job/160505714076)
records more than three seconds between the first run-loop entry and
`beforeTimers` observations. The failed wait ended before any recorded
callback entry or Return routing. The source of the delay remains
unknown. RISK-022 stays open.

In the [PR #318 failure](https://github.com/skyRolly/Anamorph/actions/runs/51938341700/job/160582930615),
the first run-loop call and the final dequeue consumed most of the wait
in different iterations. The trace again recorded a successful post but
no callback entry through check 23. This precedes Return routing. The
[integrated replay](https://github.com/skyRolly/Anamorph/actions/runs/51995773741/job/160764166693)
passed with a different binary. The cause and any host impact remain unknown.

In the [PR #324 failure](https://github.com/skyRolly/Anamorph/actions/runs/52010643472/job/160811943964),
the first and last Core Foundation calls accounted for most of the wait.
The final call crossed the nominal three-second point. Posting succeeded
but the trace recorded no callback entry before check 23 failed. The
record does not identify the source of the delay or establish a shared
cause with #318.

In the [PR #337 failure](https://github.com/skyRolly/Anamorph/actions/runs/52117053360/job/161152998547),
the replay again accepted the post but recorded no callback entry before
check 23 failed. Unlike #324, the last AppKit dequeue crossed the nominal
three-second point and returned no event. The trace has no thread CPU
measurement for that interval. The cause remains open.

This is separate from the open Rosetta Test 61 issue above.

## Nonshipping Rosetta debugger cleanup limit (2026-10-26)

The census-error control-flow defect in the draft diagnostic tool has a bounded
TERM/KILL correction and inert/Linux process regressions. That correction does
not explain native job 121449104663's orphan debugserver PID 4809: run
40285821331 recorded no ps failure and did not capture its PGID/ancestry. LLDB
still timed out while the direct fixture completed. Complete cleanup of an
escaped debugger service, a permission denial and the original DSP failure's
cause remain unestablished. No product repair or new native session is claimed.
Evidence: `scripts/diagnose-rosetta-scope.py::cleanup_process`,
`tests/rosetta_cleanup_process_tests.py`, and
https://github.com/skyRolly/Anamorph/actions/runs/40285821331.

Later SDK-bound tiny controls at 04d2dd43/run 40338130238 completed direct x86
and native ARM LLDB, while translated LLDB timed out at 30 seconds. The known
client group was reaped; runner orphan debugserver 1372 had no captured
ancestry/image. A separate retained-input handshake trace adds supported
process/packet logs and later identity samples without a target rebuild or
broader signal boundary. Its exact result belongs to its own consumer/run,
not a relabeling of either historical timeout or original DSP operands.
Evidence: `scripts/diagnose-rosetta-handshake.py` and
https://github.com/skyRolly/Anamorph/actions/runs/40338130238.

The traced comparison at 919c7bd3/run 40349275028 narrows the current measured
stall: initial remote capability exchange completed, then vAttach for observed
hello PID 1368 had no logged reply before timeout. Live ancestry identifies
OAH debugserver 1369 in a separate group; it survived client cleanup and the
runner terminated it. The observation does not retroactively identify old orphan
4809 or 1372, establish a permission denial or explain the original DSP assertion.
A small late-snapshot deadline defect in this new sampler is corrected with an
inert regression; no new native session validates that correction here.
Evidence: https://github.com/skyRolly/Anamorph/actions/runs/40349275028 .

2026-10-27 observer review found a separate conditional completion-accounting
gap: a successful ps could return late and an empty census lacked an expiry
check. Production observer/runner regressions now reject that result, record
actual finish/expiry and enter bounded cleanup on inspection errors. Optional
hashes are omitted without remaining budget. This is cooperative requested-work
enforcement; it cannot guarantee host scheduling/filesystem completion time.
No native experiment validates this source correction, identifies the missing
attach reply's cause or certifies outside-group backend cleanup. The dispatch-only
utility is limited to disposable hosts with runner/host service cleanup; honest
nonzero diagnostics and unknown original DSP causality are separate review facts.
Evidence: `scripts/diagnose-rosetta-handshake.py::Driver.observe` and its inert
`--self-test` completion/expiry mutation controls.

A subsequent 2026-10-27 review confirmed that 99d9eb32 treated optional image-hash
OSError as a census failure, ending an otherwise-valid in-budget control early.
The narrow observer-only correction records a row warning and retains identity,
later rows and valid execution. Budget checks remain outside the file-error handler;
expiry and mandatory hashes still fail. Inert regressions reject removal of this
handler and retain service-survivor refusal. This closes that first-party regression
without a new native session or any claim about the original attach/DSP cause.
Evidence: `scripts/diagnose-rosetta-handshake.py::Driver.observe` and its production
observer/runner/controller optional-hash self-tests.
