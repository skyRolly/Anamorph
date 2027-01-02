# LEVEL5_AUDITION.md

## 0.11.1 owner attestation - recorded 2026-12-30 UTC

The owner confirmed completion and PASS for applicable Level-5 audio and visual acceptance
before tagging `7d6b7093`. This [release-scope record](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft)
supplies no individual host, device, execution date, measurement or loaded
binary hash. Earlier test records retain their own scope.

## 0.11.0 owner attestation - 2026-12-14 UTC

The repository owner explicitly confirms that all applicable Level-5
audio/visual acceptance for the 0.11.0 release scope has **PASSED**. The same
owner instruction confirms compatibility and applicable human Architecture
Review, including PRs #265, #261 and #268. This is a human owner attestation,
not agent-performed listening or a CI result. Exact execution dates, hosts,
operating systems, devices, formats, measurements, individual observations
and human-tested artifact hashes were not supplied and are **NOT RECORDED**.
The final versioned candidate and release workflow retain their separate
automated gates; public publication is not authorized by this attestation.

## LRV2-G50 native audio — owner attestation, 2026-12-04

The owner reports extensive actual-plugin testing in the native macOS DAW, selects
LRV2-G50 and attests **PASS** for its audio quality in the native macOS DAW. The owner
also reports complete polarity-inverted cancellation against the external reference Chorus in
multiple configurations and waives further blind A/B listening for this
selected sound. Individual tested settings, residual levels, reference-host/macOS
versions, plugin format, OS factors, automation cases and tested artifact
hashes were not supplied; none is inferred. This is an owner attestation,
not agent-performed listening or a claim of universal bit identity.

Audio acceptance carries forward when the selected DSP behavior remains
unchanged. The owner separately approved production Architecture Review in
ADR-0080; GUI, platform and compatibility validation remain separate. A later material audible change
requires its own targeted acceptance decision. [Selection record](../../worklogs/CHORUS_SELECTION_AND_SPLIT.md)

## 0.10.1 owner continuation — 2026-11-07 (Asia/Shanghai)

The owner states that **Level-5 testing passed**, **all other applicable manual
validations were completed**, and **completed roadmap work received applicable human
acceptance**. These are owner attestations for the selected completed development
scope, not agent-performed tests. Exact manual test dates, DAW/host versions,
format/device/session, individual observations and human-tested artifact hashes are
**NOT RECORDED**. The owner separately approved ADR-0070 item 5's measured performance
cost on the supplied Intel Mac; see the [native evidence](../../worklogs/NATIVE_VALIDATION_PACKAGE.md).
The historical archive's unfilled manual worksheet is unchanged and does not assert
per-case results. No repeated general Level-5 or previously completed manual test is requested.

## 0.10.1 owner acceptance — received 2026-11-06 UTC

The owner states: **“Level-5 testing has been completed and passed”** and **“All work items
already marked completed in the roadmap have completed the applicable human review and
acceptance.”** This is direct owner-reported human acceptance, not agent-performed testing or a
CI-derived decision. It applies to the current completed development work selected for 0.10.1,
including the integrated ScopeBuffer engineering, JUCE 9.0.5, Undo, callback and B2 corrections,
within their recorded scopes. RELEASE_POLICY precondition 7 is **PASS — owner-attested**.

Actual test dates, exact tested source and artifact hashes, DAW/version, OS/CPU, format, devices,
sessions, individual observations and measurements: **NOT RECORDED**. The baseline identity
`55bdbdea090152f635d442916f4f0547e4626600` identifies the selected integrated source, not a
claimed human-tested artifact. At the time of this earlier attestation ADR-0070 representative native performance
measurements and owner cost acceptance were outstanding; the later decision is recorded above. No new production behavior is introduced by the version-preparation change.
Historical records below retain their original scope. See the [current release register](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md).

## Owner continuation decisions — 2026-10-31 (Asia/Shanghai)

The owner instructs continuation from merged PR #194 and states:

> All relevant ADRs have been manually approved.
>
> Real-machine testing has been manually completed and approved by the owner.

This explicit confirmation closes **NR-001** (ADR-0069 final acceptance and ADR-0065
supersession) and **NR-002** (targeted current Linux real-machine acceptance) without
requesting redundant testing. It is an **owner attestation**, not testing performed
by the agent. Actual test date, DAW/version, OS/CPU, format/device, individual scenario
outcomes and selected test-artifact hash were not supplied and are **NOT RECORDED**.
The instruction applies to the current roadmap/candidate; it does not assert a
particular asset hash was the owner's tested file.

The owner separately directs **NR-003 Deferred**: the detailed host compatibility/test
matrix belongs to a later phase. No unexecuted case is marked passed and no named DAW
is upgraded to Verified. Earlier broad original/P1 attestations remain historical.

Fresh inspection finds `main` at `6ae102ca72d83eb07c0a84d76465b26c457cdc16` (merged #194),
with product/test/packaging/build/workflow inputs unchanged from `4c13688`. Draft
429760301 remains unpublished at tag/source `4c13688`, normal Release 7 / run 41173229942,
with 11 assets. Existing automated evidence in the roadmap remains source-applicable;
this approval does not waive future checks or authorize merging or release operations.


The **Level-5 audition** is `RELEASE_POLICY.md` precondition 7 and `TESTING_POLICY.md`'s Level 5:
the human sign-off that a build sounds and behaves right in a real DAW. It is the one gate CI
structurally cannot supply — a green build plus a pluginval pass means *"ready to audition,"* not
*"shipped"* — so this document says what to audition rather than leaving the scope to memory.

> **This protocol cannot be executed by CI or by an automated agent.** It requires a human, a DAW,
> audio output and ears. An audition record that was not produced by a person listening is not a
> Level-5 record, whatever it contains.

## 0.10.0 P1 replacement — targeted validation complete

**COMPLETE — owner attestation recorded 2026-10-30 (Asia/Shanghai).** In direct response
to the request to validate the verified PR #187 candidate, the owner states:
“Human validation has been completed”. This clears the targeted manual gate for runtime
source `9f9a76ea9ea848f406362553ed29b51770ac375a`, CI Build 1952 / run 40988058477.

The requested scope was invalid host/text parameter recovery (including Output Gain returning
to 0 dB and Density to 0.5), subsequent finite automation, session/preset/A-B/Settings recall,
and latency/PDC after restore/re-prepare. Individual per-item results, actual audition date,
DAW/version, OS/CPU, format, device/session and selected artifact hash were not supplied and
remain **NOT RECORDED**. No measurements or environments are inferred from the completion
statement. Candidate identity follows the immediately preceding request and verified downloads.

All 13 running jobs in Build 1952 passed; PR checks, CodeQL, MSVC analysis and dependency
review also passed. Five candidate platform/installer archives were downloaded and checked
against their API digests, versions and source provenance. Architecture Review of ADR-0067/0068
was already approved separately. The original 2026-10-29 approval and unrelated manual checks
remain preserved below. Evidence: `worklogs/RELEASE_READINESS_0.10.0.md` and
`worklogs/release-0.10.0-p1/validation.json`.

The replacement is now built from `b085c87`, whose runtime matches this validated candidate.
Final-main Build 1956 and normal tag-triggered Release 5 passed every mandatory gate;
all 11 new draft assets were downloaded and verified. This completion record adds no manual
observations. Execution remains **draft only**; no public publication occurred or is authorized.
Final identities/hashes: `worklogs/release-0.10.0-p1/draft-replacement.json`.

## Historical build — 0.9.9 / JUCE 9.0.4 (planned 2026-10-22)

**PASS — COMPLETE**, final owner attestation recorded **2026-10-21 UTC** for
**0.9.9 / JUCE 9.0.4**, complete scope **A–G**. The reopened gate is closed. Actual audition
date, exact artifact, DAW, OS, device, session and individual observations: **NOT RECORDED**.
See §Recorded auditions and the standing engineering worklog's final owner release attestation.

## Current latency controls

Use the [latency model](../architecture/LATENCY_MODEL.md) for current
builds. Keep the older audition records in their original version scopes.

- Hold Oversampling fixed and move Drive across zero or change Algorithm.
  Check for audible glitches and track alignment. The reported delay
  should stay fixed. Do not require a new latency notification.
- For a positive change, compare Off with 2x at the same rate and buffer
  size. In a test session use a dry reference and a second aligned
  track, with Drive at zero and a non-modulating algorithm. Record
  both the reported samples and the compensated output. A switch between
  different factors can give the same delay.
- On Linux VST3 also compare a saved factor change recalled through the
  host with the editor open, after closing the last editor and after
  reopening it. Record whether the host recreated the instance. A
  synchronous activation report alone cannot test queued delivery.
  Keep a change that fails to reach the host separate from a host
  that receives the new number but does not realign playback. See
  RISK-008 in [Future risks](../FUTURE_RISKS.md).

## When a previous audition stops counting

An audition is **per-build**, not per-feature. It is invalidated by anything that changes the
machine code or the audible behaviour of the thing being shipped. The rule was applied twice
before 0.9.9, and it governed **0.9.9** in turn. Between the 0.9.6 PASS and 0.9.9 no release audition
was recorded (ADR-0054's 2026-09-17 dependency audition predates 0.9.9's changes), and 0.9.7, 0.9.8
and 0.9.9 each change audible behaviour. So the 0.9.9 audition needed its own scope, derived from the
`[0.9.7]`, `[0.9.8]` and `[0.9.9]` CHANGELOG entries (§Scope for 0.9.9). The owner has performed it
(§Recorded auditions, 0.9.9).

**The 0.9.9 audition of 2026-09-28 did not carry over to the JUCE 9.0.3 build** — the
rule applied a third time, on 2026-09-29. The owner folded the JUCE 9.0.2 → 9.0.3 bump into 0.9.9 that
day (ADR-0060), and on 2026-09-28 the pin was 9.0.2, so the build auditioned then was a 9.0.2 build. The
bump changes the machine code of the framework under the editor and the Standalone app — the OpenGL
framebuffer on macOS and Windows, the Windows, X11 and macOS window peers, and the Standalone's audio-device
layer — and no automated gate can audition those. The twin dump proves the **engine** output bit-identical
between the two builds, which is why the re-audition adds one group (§Scope for 0.9.9, G) rather than a new
scope; it is not a reason to skip A–F on the new build. The 2026-09-28 record is not withdrawn; it simply
does not cover this build. `DEPENDENCY_POLICY.md` rule 2 asks for the same audition independently: a JUCE
bump is not accepted until one is recorded. The same rule now applies to 9.0.4 (ADR-0061);
the owner has now confirmed its complete A–G audition PASS on 2026-10-21 UTC (current record below).

**The 0.9.6 audition of 2026-09-01 does not carry over to 0.9.7** — the release this rule
blocked when it was applied the second time (2026-09-03). **ADR-0034** changed what the plug-in reports to the host and added a delay
element to the chain, and it changed one audible behaviour beyond latency: a forced A/B, preset or
undo swap that crosses the Drive engagement threshold with a factor selected is now
latency-neutral, so it dry-fills instead of dipping to silence. Neither is a thing an automated
gate can audition. The 0.9.6 verdict below is not withdrawn; it simply does not cover this build.

**The 0.9.4 audition of 2026-08-15 was invalid for 0.9.6** on both counts, which is the worked
example the rule was first written from:

- **ADR-0031 / ADR-0032** changed the x86-64 machine code everywhere (`-march=haswell`,
  `-ffp-contract=off`, and the MSVC AVX2 adoption). CI's twin-dump gate proves the two builds are
  bit-identical to each other; it cannot tell you the result sounds right on real hardware.
- **0.9.6 changed audible behaviour in exactly the windows that were previously defective** — the
  activation duck, the first-block level of a restored session, and the A/B / preset switch.

## Scope for 0.9.9

**COMPLETE for final JUCE 9.0.4 (owner attestation, 2026-10-21 UTC): PASS over groups A–G.** The 9.0.3 reopening of 2026-09-29 is superseded. The completion reported 2026-09-28 (§Recorded auditions, 0.9.9) was of the 9.0.2 build.
This scope was
written first, and the environment that wrote it has no DAW, no audio device and no listener. It is
derived from the `[0.9.7]`, `[0.9.8]` and `[0.9.9]` CHANGELOG entries, because the last recorded
audition before it was 0.9.6's. The older 9.0.2 record did not supply group coverage; the current 9.0.4
attestation explicitly closes A–G. Individual observations remain NOT RECORDED.

The instruction the scope was written with: audition the final 0.9.9 build in at least one DAW. That
build is the CI artifact of the commit to be tagged `0.9.9`. Record the result per §Recording the
result, naming which of A–G were exercised.

### A. Oversampling, Drive and latency (0.9.7, ADR-0034/0035)
- With Oversampling at 2×, 4× or 8×, sweep Drive through zero and change algorithm while playing.
  Expect no interruption, no click and no dip. Repeat the Drive sweep once with the plug-in bypassed.
- Switch Oversampling from a factor to Off while playing. Drive and the modulation algorithms stay in the sound.
- The host's delay compensation stays aligned while Drive moves. The reported latency now depends on the
  Oversampling setting alone.

### B. Scrolling, dragging and Undo (0.9.8)
- Scroll while dragging a knob, a value box, and a Multiband band or split. Each notch adds to the drag,
  the drag carries on, and the whole gesture is one Undo step.
- With a button held, a notch moves only the held control. With an Alt-reset or a readout
  double-click held, it moves nothing.
- Add a band, remove a band, and reset the splits; undo each. Each is one step, and the splits come back.

### C. Host automation and Undo (0.9.8, 0.9.9)
- Edit a control while the DAW writes automation to it. Your edit undoes, and Undo/Redo never restores
  a value the automation wrote.
- Press a control without moving it while its lane plays back. The lane is not handed to Undo.
- Automate Dimensional Style while another algorithm is selected. The sound does not duck.

### D. A/B, presets and Level Match (0.9.7–0.9.9)
- With Level Match on, A/B between slots that differ in Drive, Mix or Width.
  - Each slot keeps its own match level.
  - Turning Level Match on does not jump louder.
  - Apply Gain never silences the plug-in.
- Load factory and user presets and step with ‹ ›. The name and the modified-star follow. A damaged
  preset file is refused with a message, and ‹ › still work.
- Reopen a project saved in 0.9.8 that uses the fourth algorithm. It shows **Dimensional** and
  **Dimensional Style** with the same voicing.
  - Headless evidence already establishes that the plug-in renders that session bit-identically
    (`RELEASE_COMPATIBILITY_CHECKLIST.md` §0.9.9, item 8).
  - The audition's part is hearing it in a host.

### E. Transport, metering and tail (0.9.9)
- Stop the transport and start it again.
  - The delay lines clear on stop.
  - The peak numbers stay on stop and clear on play.
  - The meters do not freeze.
  - The Level Match readout does not creep while stopped.
- Turn the Multiband on and off at a partial Mix. No click.
- Bounce with the tail included. The full decay of Haas, Chorus and Dimensional is kept.

### F. Host matrix and automation playback
Checklist items 5 and 7 are separate attestations for 0.9.9 (`RELEASE_COMPATIBILITY_CHECKLIST.md`).
They may be performed in the same sitting, but they are recorded there, each on its own. This audition
record does not tick them.

### G. The JUCE 9.0.3–9.0.4 framework paths (ADR-0060 / ADR-0061)
Added 2026-09-29; extended 2026-10-21 for 9.0.4. These paths need real displays, hosts and devices:
- **Editor under OpenGL, macOS and Windows.** Open, resize and close the editor; switch the host's
  window between displays of different scaling. The editor draws completely, with no black or offset
  band and no stale region. Include a mixed-DPI move on Windows.
- **Window placement and focus, Windows.** Open the editor, click into the host and back, open a pop-up
  menu and the preset field, and close the editor. The Standalone window opens where it was and takes
  keyboard focus.
- **Input and closing, Linux (X11/Xwayland).** Drag controls and resize under both display paths
  available on the test system; motion must continue after pressing, including outside the original
  window. Record which path was exercised.
- **Closing, Linux (X11).** Close the editor from the host while a pop-up menu is open, and close the
  Standalone window while its settings dialog is open.
- **Standalone audio device, Linux (ALSA) and Windows.** Open the Standalone's audio settings, choose a
  device and a sample rate, and play through it. It opens at the rate chosen, on the channels chosen.

## Scope for 0.9.6

**This scope is the 0.9.6 record and is kept as written.** The audition it describes was performed
and passed (see §Recorded auditions). A 0.9.7 audition needs its own scope, derived the same way
from the `[0.9.7]` CHANGELOG entries; the ADR-0034 latency and Drive-crossing changes named above
are what it has to cover, and group C below is the closest existing analogue.

Derived from the `[0.9.6]` CHANGELOG entries and grouped by what the listener actually has to do.
Each item names the failure it is looking for, so a pass is a statement about something specific.

### A. Activation and restore (the largest audible change set)

1. **Insert the plug-in on a playing track.** Entries 10/12. The first ~35 ms must not dip,
   duck or fade in. Pre-0.9.6 this measured 0.4 % of settled level.
2. **Reopen a saved project** whose settings are NOT defaults (Output Gain well below 0 dB, Mix
   below 100 %). Entries 11/12. It must play at the saved level from the first note — no ramp up
   or down over the first ~20 ms, and no momentarily-wet Mix-0 session.
3. **Change sample rate / buffer size while loaded.** Entry 16. Audio must resume clean, and an
   A/B slot's remembered Level Match must still be applied afterwards.

### B. A/B, presets and undo

4. **Switch A/B and load presets while the transport is STOPPED, then start playback.** Entry 7.
   The first ~32 ms must be at full width — no momentary collapse of the stereo image.
5. **Switch A/B and load presets DURING playback.** The switch should be masked and click-free;
   this is long-standing behaviour and the check is that it has not regressed.
6. **Drag a knob's number readout, then Undo.** Entries 4/18. One drag must be one undo step, and
   the DAW must record it as a normal touch/latch automation gesture.
7. **Drag a number readout and release the mouse OUTSIDE the plug-in window** (over the host, over
   the desktop). Entries 2/4. Undo must keep working afterwards, and the knob must not stay
   visually pressed. **Repeat this one on macOS specifically** — it was the last platform fixed and
   the fix uses an AppKit-only query.

### C. Latency and automation

8. **Automate Drive or Widen Algorithm across its engage threshold during playback, with
   Oversampling ON.** Entry 1. Listen for dropouts, clicks or crackle at the moment the automation
   crosses; the host's delay compensation may re-settle up to ~50 ms later by design, and that
   deferral is the fix, not a defect. What must NOT happen is a glitch in the audio.
9. **Confirm track alignment** against a dry reference after that automation pass: the plug-in must
   end up correctly compensated, not merely glitch-free.

### D. Damaged-state recovery (does a *healthy* file still behave?)

10. **Load ordinary sessions and presets saved by this build and by 0.9.4/0.9.5.** Entries 3/5/6/8/9/
    15/17 all changed what happens to MALFORMED data; the audition's job here is the converse — to
    confirm that well-formed files load exactly as before, with no control landing anywhere
    unexpected. Nothing in this group should be audible at all.

### E. Metering and the wider host matrix

11. **Watch the correlation meter through a bypass toggle and a silent passage.** Entry 14. It must
    not freeze for the rest of the session.
12. **A host with an unusual buffer size** (or one that varies it). Entry 13. No crash, no
    artefacts.

## Recording the result

The result belongs in `ENGINEERING_REVIEW_PROGRAMME.md` (the round's worklog entry) and in the
release checklist. Record, at minimum:

| Field | Why it matters |
|---|---|
| Build identity | The exact artifact / commit auditioned — a build, not a version string |
| DAW + version | Host behaviour is what several of these items exercise |
| OS + CPU architecture | ADR-0031/0032 changed x86-64 code; Apple Silicon and Intel are different slices |
| Plugin format | VST3 / AU / Standalone behave differently on restore and automation |
| Session used | So the audition is repeatable |
| Per-item outcome | Which of A-E were exercised, and what was heard |
| Verdict | Pass / fail, and any defect filed |

An audition that exercised only part of the scope is recorded as **partial**, naming what was
covered. Partial is a legitimate and useful record; a partial audition described as complete is not.

## Recorded auditions

Newest first. A row here is a human's account of listening to a build; nothing else may create one.

### 0.10.0 / JUCE 9.0.4 — **PASS, owner-approved**

Recorded **2026-10-29, Asia/Shanghai**, from the owner's release instruction:
“Human Level-5 listening tests and other required manual validations have already been completed
and approved; record these approvals without requesting redundant testing.” The instruction
explicitly limits release execution to **DRAFT**.

This records approval for 0.10.0's required listening, host/automation/session/preset and native
installation/appearance validation. Actual test dates, exact artifact hashes, DAWs/versions,
OS/CPU, formats, devices, individual scenarios and measurements were not supplied and are
**NOT RECORDED**. No per-scenario result is invented and no automated result supplies this human
approval. Earlier dated observations remain historical. The independent automated gates and
remaining development issues are tracked in `worklogs/RELEASE_READINESS_0.10.0.md`.

### 0.9.9 / JUCE 9.0.4 — **PASS, COMPLETE (A–G)**

Source: the repository owner's explicit instruction “Anamorph — Record Final Owner Approvals
and Tag 0.9.9”, attested and recorded **2026-10-21 UTC**. The owner confirms the final build
passed all required human listening and functional acceptance. This is the human sign-off;
Codex records it without repeating the audition or substituting automated evidence.

| Field | Record |
|---|---|
| Verdict / scope | **PASS — COMPLETE (A–G)** |
| Build | **Final 0.9.9 / JUCE 9.0.4**, as stated by the owner |
| Planned release date | **2026-10-22** |
| Approver | **Repository owner** |
| Human audition performer | **NOT RECORDED** |
| Attested / recorded | **2026-10-21 UTC** |
| Actual audition date | **NOT RECORDED** |
| Exact artifact / commit | **NOT RECORDED** |
| DAW/version, OS/CPU, plugin format | **NOT RECORDED** |
| Audio device, session | **NOT RECORDED** |
| Individual observations / measurements | **NOT RECORDED** |

Groups A, B, C, D, E, F and G are each **PASS by the owner's complete-scope attestation**;
no particular per-item measurement or environment is inferred. Architecture Review is APPROVED
and compatibility is 8/8 PASS; see ADR-0061, `RELEASE_COMPATIBILITY_CHECKLIST.md` and the
standing engineering worklog's final owner release attestation. Earlier records remain historical.

### 0.9.9 — **COMPLETED, signed off by the owner** (JUCE 9.0.2 build — does not cover the 9.0.3/9.0.4 builds)

> **2026-09-29:** on 2026-09-28 the pin was JUCE 9.0.2 (ADR-0054; still so on `main` @ `756a5c2`), so this audition
> was of a 9.0.2 build. 0.9.9 now ships on JUCE 9.0.3 (ADR-0060), and this record does not cover that build
> (§When a previous audition stops counting). It is left exactly as reported.

**Recorded 2026-09-28** from the repository owner's report that the 0.9.9 Level-5 audition has been
completed. The owner performed it. The report is the owner's attestation, and it is the Level-5
evidence: precondition 7 asks for a person's sign-off, not for an artifact a machine can check.

The owner reported the audition complete and directed the release to proceed to its tag. No defect
was reported. The report did not use the word "pass" or give per-item results, so the verdict row
records what was said rather than a stronger word.

| Field | Value |
|---|---|
| Verdict | **Completed — signed off by the owner, no defect reported** |
| Build | The 0.9.9 build (as stated by the owner) |
| Performed by | The repository owner |
| Reported | 2026-09-28 |
| Audition date | **NOT RECORDED** |
| DAW + version | **NOT RECORDED** |
| OS + CPU architecture | **NOT RECORDED** |
| Plugin format (VST3 / AU / Standalone) | **NOT RECORDED** |
| Session used | **NOT RECORDED** |
| Per-item outcome (§Scope for 0.9.9, groups A–F) | **NOT RECORDED** |
| Exact artifact / commit identity | **NOT RECORDED** |

**Three kinds of evidence, kept apart.**
- **Owner-attested:** the audition was completed, by the owner, on the 0.9.9 build. That is all this
  record asserts.
- **Automated:** the headless evidence is recorded where it was produced, not here. It includes the
  0.9.8→0.9.9 cross-version render in `RELEASE_COMPATIBILITY_CHECKLIST.md` item 8 and the CI gates on
  the release head. None of it is a substitute for this sign-off.
- **Not supplied, and not inferred:** every row marked NOT RECORDED. The A–F scope says what *should*
  be exercised; nothing here claims which parts *were*.

As with 0.9.6, the correspondence between the build auditioned and the build tagged rests on the
owner's statement, which is what precondition 7 is by definition.

Evidence [Verified]: docs/policies/RELEASE_POLICY.md (precondition 7); docs/policies/TESTING_POLICY.md
(Level 5); docs/procedures/RELEASE_PROCESS.md §7; §Scope for 0.9.9 above.

### 0.9.6 — **PASS**

**Recorded 2026-09-01** from the maintainer's report that the audition was completed and passed
against the final 0.9.6 build. The maintainer is the human who performed it, and that attestation
is the Level-5 evidence — precondition 7 asks for a person's judgement, not for a machine-checkable
artifact.

| Field | Value |
|---|---|
| Verdict | **PASS** |
| Build | The final 0.9.6 build (as stated by the maintainer) |
| Performed by | The maintainer |
| Audition date | **NOT RECORDED** |
| DAW + version | **NOT RECORDED** |
| OS + CPU architecture | **NOT RECORDED** |
| Plugin format (VST3 / AU / Standalone) | **NOT RECORDED** |
| Session used | **NOT RECORDED** |
| Per-item outcome (groups A–E) | **NOT RECORDED** |
| Exact artifact / commit identity | **NOT RECORDED** |

**The NOT RECORDED rows are deliberate and must not be filled in by anyone who was not there.**
They are marked rather than omitted so a later reader can see the record's granularity: this is a
verdict-level record, not an item-level one. Nobody transcribing it — human or agent — should
infer a DAW, an OS, a format or a per-item result from the protocol above; the protocol says what
*should* be exercised, not what *was*.

**Consequence for correspondence-to-build.** Because no artifact or commit identity was supplied,
the correspondence between what was auditioned and the final 0.9.6 build rests on the maintainer's
statement rather than on anything checkable in this repository. That is sufficient for precondition
7, which is a human sign-off by definition. It is recorded here so the basis of the claim is
visible.

**For the next release:** capturing the table above at audition time costs a minute and makes the
record self-supporting. The blank rows here are the argument for doing that.

Evidence [Verified]: docs/policies/RELEASE_POLICY.md (precondition 7);
docs/policies/TESTING_POLICY.md (Level 5); docs/procedures/RELEASE_PROCESS.md §7; CHANGELOG.md
`[0.9.6]`.


## JUCE 9.0.5 owner attestation — recorded 2026-11-04 (Asia/Shanghai)

**PASS — owner-attested** for Level-5 listening and native/manual acceptance in PR #213.
This is new 9.0.5 evidence and does not inherit ADR-0061's 9.0.4 sign-off. No repeat audition is
requested. Actual test execution date/time, tested source commit and payload SHA-256, machine/OS/CPU/architecture, DAW/version, plugin formats, device, sample rates/buffer sizes, programme/session identifiers and per-scenario observations were not supplied. The date above is the attestation recording date, not the execution date.
The full scope/binding record is `worklogs/JUCE905_UPGRADE_REVIEW.md`. PR #213 was subsequently merged under separate owner authorization; no release is authorized.
