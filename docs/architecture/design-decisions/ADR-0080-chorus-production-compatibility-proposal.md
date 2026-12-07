# ADR-0080 — Production adoption and Chorus compatibility

**Status:** Accepted — integrated through PR #256. Final binary manual validation and release checklist remain open.

**Date:** 2026-12-04 (Asia/Shanghai)

**Related:** [ADR-0077](ADR-0077-chorus-temporal-fusion-voicing.md),
[Accepted research ADR-0079](ADR-0079-reference-inspired-chorus-research.md),
[ADR-0003](ADR-0003-oversampling-strategy.md),
[Compatibility Policy](../../policies/COMPATIBILITY_POLICY.md),
[release checklist](../../procedures/RELEASE_COMPATIBILITY_CHECKLIST.md),
[owner selection and evidence](../../../worklogs/CHORUS_SELECTION_AND_SPLIT.md).

[ADR-0082](ADR-0082-dimensional-lfo-clock.md) records the later Dimensional timing exception.

## Owner Architecture Review — 2026-12-04

The owner explicitly reviewed and approved this production architecture at
`df4bcb869ae0e920fdd64f1628eb794e7634b74a`, including the exact one-time
compatibility, Chorus wet-reconstruction placement and Mid/mono amendments in
the reviewed policy patch with SHA-256
`802802d7fc0ddccc1dff399b37fb3476a8e87d14fc697844d1044185dbfdeefe`.
This is the owner's human Architecture Review, not an automated or inferred
review. The approved direct replacement has no legacy algorithm, revision
property, additional serialized field or old-sound migration.

The owner also approved the separately reviewed production packaging proposal
and a behavior-preserving parked-path optimization, subject to the specified
equivalence and engineering validation. The owner-attested audio PASS and
waiver of further blind listening remain valid for proven unchanged DSP
behavior. Architecture approval does not pass the release checklist, native
performance, GUI, PDC, automation or platform gates. Agent-executed merging,
auto-merge, release publication and tagging are prohibited; final merge belongs
to the owner.

The separately approved Amount-zero optimization and its output/state controls,
mutation witnesses and compiled timing are recorded in the
[parked-path worklog](../../../worklogs/chorus-production-parked/README.md).
Those results do not satisfy the named-host performance or other manual gates.

## Context

The owner selected LRV2-G50 after extensive actual-plugin testing in the native macOS DAW,
attested its musical audio quality as PASS and reported complete
polarity-inverted cancellation with the external reference Chorus in multiple tested
configurations. Further blind A/B listening is waived. Individual settings,
residual levels, reference-host/macOS versions, plugin formats, OS factors, automation
cases and tested artifact hashes were not supplied. This does not establish
universal bit identity or reveal Apple's implementation. The audio component
of Level 5 is owner-attested for the unchanged experiment; GUI/OpenGL and other
unattested platform requirements remain separate.

Main `cd665d1cfe2af41a6eb4d544122147be4c9f19c8` uses conventional 14 ms
quadrature Chorus with `1 + 5*Depth` ms excursion. The validated experimental
candidate `4a9a9fa9f8351fadc564aee501319d0347567f18` uses LRV2-G50. It
changes saved-session sound and Depth semantics while leaving public IDs and
serialized fields unchanged. Main's Mid-preservation policy wording already
conflicts with conventional Chorus behavior; the experiment's independent
channel blend also changes Mid/mono energy. ADR-0079 authorizes only research;
it does not authorize production use or migration.

## Historical owner direction before the production review

The owner selected LRV2-G50 and explicitly rejected the dual-revision proposal
retained below. Anamorph is in internal testing: annotated version tags exist,
but the inspected GitHub Releases for those tags are unpublished drafts. The
owner knowingly accepts that existing internal-tester sessions, presets, A/B
slots and automation will render conventional Chorus differently. All stored
values remain readable and use the new Chorus; no old-sound migration, legacy
DSP mode, public selector, revision property or serialization field will be
introduced. Plugin identity, public parameter IDs/ranges/defaults, preset and
state schema, automation addressability, unaffected algorithms and host PDC
remain unchanged. This is a decision about this specific transition, not an
assertion that the product has no release tags.

The previously proposed dual-revision material below is preserved only as
historical context and is rejected; do not implement it. This owner decision
records the selected direction and sound acceptance. It does not by itself
assert that a qualified human has completed the production Architecture Review
against this revised ADR, the affected policies, the final source and tests.
At that checkpoint the ADR remained Proposed pending the subsequent owner
Architecture Review recorded above.

### Reviewed bounded compatibility amendment

Add the following one-time subsection to Compatibility Policy, expressly
amending the production exception for this transition only:

> **One-time pre-public-release conventional Chorus replacement (ADR-0080).**
> For the single owner-selected replacement of the prior conventional Chorus
> by LRV2-G50, condition 2's requirement to preserve the old Chorus sound is
> waived. Existing valid sessions, presets, A/B sound states and automation
> continue to load their stored values and render with the new Chorus. The
> Chorus-specific Depth interpretation and resulting automation audio may
> therefore differ. This decision is available only for this named transition;
> it is not the plugin-identity carve-out, a general pre-release migration
> waiver, or permission for other sound or semantic changes. All existing
> plugin identities, public parameter IDs, ranges and defaults, serialized
> fields, preset schema, state readability, session restoration, automation
> addressability and host-reported latency remain protected. The decision
> requires this ADR's acceptance, the applicable Release Compatibility
> Checklist and the qualified human Architecture Review; unrelated production
> compatibility rules and release gates remain binding.

The fact that these tags have unpublished Draft Releases is evidence for this
explicit owner decision, not an automatic exception under the former policy.
No new release, tag or published artifact is implied.

### Reviewed bounded production DSP amendments

The following narrow wording amends ADR-0003 and the relevant DSP Policy
oversampling invariant for conventional Chorus only:

> The selected conventional Chorus may perform its centered three-point wet
> reconstruction inside the existing Chorus oversampling region at the
> working rate. Existing oversampling ownership, engagement, filters, other
> linear-stage placement, graph order, latency, dry-path reconstruction and
> transition ownership remain unchanged. This is not a general exemption for
> linear stages within oversampling.

The following narrows the existing Mid-preservation rule only for conventional
Chorus:

> Independently modulated Chorus channel delays and the linear Amount blend
> may change Mid, mono-fold-down and frequency-dependent energy. Amount-zero
> identity is still required at the module boundary. The existing input Mid
> and Side preservation rules for other algorithms remain unchanged. This
> decision records, rather than silently reinterprets, the prior discrepancy
> between the documented policy and conventional Chorus behavior.

A reviewer should also assess the already implemented independent-channel
complementary triangular control, cubic interpolation, separate +/-0.5
read-state guard, bounded `k <= 8` local FIR prediction, and one authoritative
advancing timeline. The guard bounds source-time motion within continuous
segments but does not guarantee inaudible automation. The previously measured
192 kHz/8x zero-Amount hosted cost was about 14.87% of audio duration versus
4.94% for REF8 in that setup; it is not a universal CPU budget. Native-host
PDC timing and boundary prediction remain separately scoped validation
questions.

The final-head parked-instance deadline margin remains unmeasured. Before
production adoption, a qualified reviewer should assess actual callback timing
and dropouts on a named target machine at 192 kHz/8x and representative instance
counts, with a normal-rate control. A suggested starting matrix is 1, 2, 4 and
8 instances at 64/128-sample blocks, after Amount-zero settling, with identical
input and host conditions for the selected and prior algorithms. Record the
binary hashes, host, CPU, power mode, buffer size, timing distribution, maximum
observed load and dropouts; distinguish host overhead and scheduler effects from
plugin cost. The matrix is a review proposal, not an approved universal deadline
threshold, and a shared-runner wall-time ratio cannot prove native DAW safety.

### Same-toolchain refactor witness

The standalone `tests/chorus_refactor_witness.cpp` compared the original
selected module at `37db01bdde63794af003ee5215f3393c24cf59bd` with the
neutral-named source and its unreachable conventional branch removed. GCC
14.2, `-O2 -ffp-contract=off`, produced byte-identical output in 112 scenarios:
four host rates (44.1/48/96/192 kHz), four OS factors (1/2/4/8), conventional
Chorus, four Dimensional modes, an Amount-zero path and switching, with five
block sizes, parameter changes, reset and snap. Both output files had SHA-256
`4720906997e6705bef4554784b37d463dce22df13f9d82e08524c962077ba56d`.
This checks the module on these inputs; it is not a host, latency, performance
or platform certification.
The engine implementation outside `ChorusEngine` remains byte-identical to the
archived selected candidate; its existing test sources are unchanged except
for test-access identifier spelling and the added standalone witness.

With `/path/to/original` checked out at that candidate head, the witness is
reproducible from the combined checkout:

```sh
c++ -std=c++17 -O2 -ffp-contract=off -I/path/to/original/src/dsp \
  tests/chorus_refactor_witness.cpp /path/to/original/src/dsp/ChorusEngine.cpp -o /tmp/chorus-original
c++ -std=c++17 -O2 -ffp-contract=off -Isrc/dsp \
  tests/chorus_refactor_witness.cpp src/dsp/ChorusEngine.cpp -o /tmp/chorus-renamed
/tmp/chorus-original /tmp/chorus-original.raw
/tmp/chorus-renamed /tmp/chorus-renamed.raw
cmp /tmp/chorus-original.raw /tmp/chorus-renamed.raw
sha256sum /tmp/chorus-original.raw /tmp/chorus-renamed.raw
```

A fresh Linux Release build using GCC 14.2 and JUCE
`654bdbc7a9db0dae90849b44abe91f339e9f0768` passed the full DSP suite
(5,786 checks) and isolated state suite (16,559 checks). The tested
`AnamorphTests` and `AnamorphStateTests` executable SHA-256 values were
`2d3438f0aba22bcb17a0e931623b95f61302788638a9243c23c90b26794ed785`
and `6077072294ae03ed720e35adeb432f2b763ed7b7cdb18db432cc6d60c0b327d2`.
These tests exercised the prepared source, not a final merged commit; native,
sanitizer, packaging and release checks are separate.

In a temporary isolated copy of the renamed source, the existing sensitivity
witness rejected all six seeded faults: missing read guard, wrong wet-filter
order, duplicate live-state advancement, missing OS base scaling, reset that
retains control state, and a forecast committed to the live timeline. The
realtime source lint scanned 54 files with no violations. These controls do
not replace runtime real-time sanitizers, host PDC tests or qualified review.

The retained leaf comparison scripts were rerun in a disposable directory
against REF8 `4f1b15cd683561e8a76e58191abe8a46c080441e` with the same GCC
14.2 flags. All 64 Dimensional comparisons (four modes, four rates and four
OS factors) and eight Haas/Velvet comparisons (two algorithms, four rates)
were bit-identical. The generated result JSON SHA-256 values were
`5e48f8a4ea0d34950c8d9dc60707df522b65a262528a27e27a8d543b8b6a7edc`
and `263ca461aadfac4d103b9125f4db73eaa0e4b8a051568afd93bca976e93a3ecb`.
These are leaf comparisons, not new whole-host transition or PDC evidence.

The prior automated review of archived candidate `4a9a9fa9…` reported four
inconclusive scenarios. The research-artifact quarantine scenario lacked a
failed-gate CI run; its production staging assumptions will be superseded by
the reviewed packaging restoration. The zero-Depth kernel, reset/recall and
automation/OS scenarios reported favorable isolated diagnostics but did not
complete their pre-install-gated end-to-end conditions. The local full suites
and seeded controls above add evidence; they do not retroactively turn those
inconclusive scenarios into passes or establish native-host PDC behavior.

### Production packaging preparation

A separate local-only preparation restores the ordinary build workflow from
main `cd665d1cfe2af41a6eb4d544122147be4c9f19c8`, removes the two temporary
research staging scripts and preserves neutralized comments. Its executable
workflow lines match that main baseline, and `release.yml` is byte-identical
to main. Static checks found the three platform payload producers and both
installer producers expected by the release workflow; the workflow-routing
and macOS receipt-gate self-tests passed. This is preparation, not a final
artifact or a substitute for testing extracted payloads and installer behavior
on the eventual production head. At that checkpoint it had not yet been
applied; the later owner approval is recorded above.

### Required verification and remaining decision

On the final core head, verify old state/preset loading and same IDs/values,
A/B and undo/redo, reset, automation, Amount-zero module identity, Mix-zero,
latency/OS transitions, guard behavior and finite recovery. Compare unaffected
Haas, Velvet Noise and all four Dimensional modes against a same-toolchain
control. Run the full DSP/state, platform, AU/VST3 pluginval, ASan/UBSan,
Valgrind, RealtimeSanitizer, TSan, packaging/signing/receipt and documentation
gates. Preserve normal production artifact producer-consumer names and release
checks only after the corresponding production policy is effective; no release
or version bump follows.

The normal macOS production build requires the fresh default-full installed
receipt gate and its liveness checks. Selected-component and two-product
co-installation jobs are separately dispatched, selection-aware evidence;
the standard build and release workflows do not require those optional jobs,
and they were not run here. Do not claim either result from the default-full
gate. Host PDC timing requires evidence within the release checklist's scope,
not an inference from an older latency-reporting diagnostic. The checklist
also treats host matrix, automation playback and session reload as manual
items; the present sound attestation does not by itself complete those or
unattested GUI/platform items.

The owner's audio-quality PASS and waiver of further blind A/B apply to the
unchanged selected DSP. GUI and any other unattested manual requirements remain
separate. The owner has completed the production Architecture Review recorded
above; final validation and the compatibility checklist remain open. Only the
owner may perform the eventual merge.

## Original problem statement — historical; superseded by owner direction above

Adopt the selected sound for genuinely new instances while preserving the
render and automation of old saved sessions, presets and A/B slots. Maintain
all existing public IDs, plugin identity, graph/latency contracts, realtime
rules and unaffected algorithms. A new serialized revision and the dual
implementation are gated architecture changes: neither is implemented by this
ADR or by the present lossless split.

## Original alternatives — historical

1. Replace the 14 ms algorithm everywhere with LRV2-G50. Reject for production:
   old sessions and automation can sound different despite identical state bytes.
2. **Proposed:** retain both algorithms and carry an internal sound-state
   revision. Unversioned valid old sound states resolve to legacy; a genuinely
   fresh instance starts with LRV2-G50. Persist the selected revision wherever
   that sound is saved or copied. No public parameter or plugin identity changes.
3. Keep only 14 ms in production. Compatible, but does not adopt the selected
   sound for new instances.
4. Provide a public selector, use host/version heuristics, or change identity.
   Not proposed: these expand user/host contracts or cannot reliably recover
   the original sound without a separately approved design.

## Rejected dual-revision proposal — historical only

Authorize option 2 only after a qualified human reviews this concrete scope,
the narrow policy/ADR wording below, serialization and transition semantics,
and the compatibility test plan. The owner has approved the sound, not this
migration design. Do not introduce a revision field, migration, dual DSP path,
new public control, or production packaging change before that review.

### Candidate state representation and behavior

- Candidate representation: one versioned, non-host-parameter property on
  the `ANAMORPH` **sound tree**, with values `1` = original 14 ms algorithm and
  `2` = LRV2-G50. The spelling and encoding are proposed, not yet a registry
  entry. A valid restored sound tree with no property means revision 1; a newly
  constructed instance before any restore starts revision 2. An absent state
  chunk is not evidence of an old session: host-specific cases need tests.
- Persist the revision with the live session sound, each A/B slot and undo/redo
  sound snapshot, copied slot, and `.anamorph` user preset. Existing user
  preset files without it resolve to revision 1; newly saved presets explicitly
  carry their revision. A/B slot defaults and missing/malformed payloads must
  follow the existing reset/validity rules rather than inherit a prior slot.
  Unknown future revisions must not silently select a wrong sound; exact
  refusal/no-op behavior for malformed and unknown values needs review and tests.
- `StateSet` currently carries an APVTS `ValueTree`; A/B slot payloads and user
  preset files carry APVTS-shaped trees. This makes the sound-tree property a
  plausible compact carrier, but not an automatic solution: `PresetManager`
  applies factory overrides and some sound trees parameter by parameter, and
  signatures, dirty state, undo, atomic capture/restore and off-message-thread
  publication currently have their own contracts. The implementation must
  explicitly propagate and compare the revision through all those paths and
  prove no torn parameter/revision snapshot reaches the audio thread.
- Proposed factory behavior for review: existing Chorus factory identities,
  including Vocal Air and Tape Chorus, retain their legacy sound when selected;
  other factory actions preserve the instance's current revision unless an
  explicit versioned factory definition says otherwise. The precise default
  factory/slot initialization and repeat-load behavior must be approved and
  regression-tested, not inferred from the factory preset name.
- The legacy branch must reproduce the actual shipped 14 ms trajectory,
  interpolation, smoothing, reset and zero-Amount history from the immutable
  main baseline, including its known LFO precision characteristics. The new
  branch must reproduce the approved LRV2-G50 experiment. A host's unchanged
  Rate/Depth/Amount automation is interpreted according to the sound's revision.
  No public registry range, default, choice order or identity changes.
- Older experimental LRV2-G50 sessions were saved without a revision field
  and are indistinguishable in bytes from unversioned legacy sessions. Choosing
  legacy for absent fields protects shipped sessions but cannot also identify
  those experimental sessions. No recovery mechanism is approved here. New
  readers must accept the old form; an older plugin reading a new tagged sound
  cannot be assumed to reproduce LRV2-G50.

## Original production DSP and policy review discussion — historical

The selected revision uses independent channel delays, complementary triangle
modulation, a double phase, a one-pole reference state and separate ±0.5
working-sample read-state guard, cubic Lagrange interpolation, the centered
three-point wet operation and linear Amount blend. OS Off is the measured reference-processor
response. At oversampling factor `k`, the reviewed research implementation
scales host-derived base/range, uses `1-pow(0.999,1/k)`, predicts at most `k`
working samples using local copies and spaces wet taps by `k`. It must retain
one authoritative advancing timeline through OS transitions. This is not a
claim of exact reference-processor behavior when oversampling is enabled.

For review, the narrow **proposed** production wording is:

> For the versioned LRV2-G50 conventional Chorus revision only, the reviewed
> centered three-point wet reconstruction may operate within the existing
> Chorus oversampling region at its working rate. Oversampling engagement,
> filters, other linear-stage placement, graph order, latency, dry-path
> reconstruction and OS transition ownership remain unchanged.

> For versioned conventional Chorus, independently modulated channel delays
> and their linear Amount blend may change Mid, mono-fold-down and
> frequency-dependent energy. Amount-zero identity remains required. This
> narrow statement does not relax the applicable Mid-preservation rules for
> other algorithms or settle unrelated historical discrepancies.

If accepted, record the first as an explicit narrow amendment to ADR-0003 and
DSP Policy's oversampling invariant, and the second as an explicit narrow
DSP Policy Mid/mono amendment with the historical Chorus discrepancy resolved
by human review. Do not treat ADR-0078/0079's research-only exceptions as
production authorization. ADR-0077 stays Proposed until the accepted production
decision explicitly resolves or supersedes it; ADR-0079 remains an accepted
historical research decision. Compatibility Policy's production rules and all
four exception conditions remain binding.

The guard proves positive source-time progression in continuous fixed-rate
segments, not musical transparency. Abrupt automation can produce substantial
pitch motion; future implementation must retain tests for guard activity,
catch-up, finite recovery, boundary prediction, resets and OS switches. Warm
zero-Amount history increases CPU; the prior hosted 192 kHz/8x zero-Amount
measurement was approximately 14.87% of audio duration versus 4.94% for
REF8, not a native DAW budget. Audio-thread allocation, locks and I/O remain
prohibited. Measured reference-processor sample-rate evidence covers 44.1, 48 and 96 kHz;
other supported rates are extrapolations requiring safety validation.

## Original dual-revision validation plan — historical; do not implement

1. Before implementation, accept or revise this ADR and approve the sound-tree
   representation, factory behavior, invalid/unknown revision handling,
   transition/state ownership, and the two narrow production policy changes.
2. After that review, implement the smallest dual-revision path and sound-state
   propagation in the existing core PR. Preserve the immutable old source and
   captured old-session/preset fixtures. Prove old-vs-new renders at the same
   toolchain and state for representative sample rates, OS factors, block sizes,
   Amount/Depth/Rate, automation, resets and transitions. Include failing
   controls: treating missing revision as new, losing a slot's revision,
   omitting it from a preset, and applying mixed-generation snapshots.
3. Test old root and legacy read paths, user presets, Vocal Air/Tape Chorus,
   fresh instances, new and old session round trips, A/B copy/switch, undo/redo,
   repeated restore, malformed/unknown values, host automation, parameter IDs,
   preset identity/dirty state, and threaded restore/save. Include experimental
   unversioned-state ambiguity in the written result.
4. Re-run full DSP/state, pluginval, native platform, ASan/UBSan, Valgrind,
   RTSan, TSan, allocation, latency/PDC, graph, transition and unaffected-voice
   gates on the exact new head. Exercise all supported factors and representative
   blocks/rates, including 192 kHz/8x and Amount-zero idle. Production
   integration requires the full Release Compatibility Checklist and human
   Architecture Review, not the historical research CI alone.
5. Owner audio acceptance carries forward only where the selected DSP behavior
   remains materially unchanged. A later audible change receives a targeted
   acceptance decision; no new general blind test is required merely for the
   split. GUI/OpenGL and any unattested platform requirements remain separate.
6. The current workflow's marked loose-file staging, experimental artifact
   names and installer-upload quarantine are research containment. After
   production approval, prepare a reviewed restoration of the normal
   production artifact paths/names and installer-upload conditions while
   keeping every existing receipt, signing, installer, pluginval and validation
   gate. Do not enable production publication or create a release now.

## Original related-code discussion — historical

The DSP paths are `src/dsp/ChorusEngine.{h,cpp}` and
`src/dsp/AnamorphEngine.cpp`; state capture and restore involve
`src/PluginProcessor.{h,cpp}` and `src/PresetManager.cpp`. The
[serialization registry](../SERIALIZATION_REGISTRY.md) and
[parameter registry](../PARAMETER_REGISTRY.md) describe the current contracts.
The proposed revision is not present in the production registry.

## Original consequences and evidence confidence — historical

- **Verified:** the shipped baseline, candidate source/CI identity, parameter
  registry and serialization shapes are inspectable in source and tests.
  The related code and ledgers above are the relevant sources.
- **Partially Verified:** hosted and model comparisons, same-toolchain
  unaffected-voice checks, guard witnesses and preliminary cost measurements
  cover their recorded stimuli, not every host or automation condition.
- **Owner-attested:** selected LRV2-G50 audio quality in the native macOS DAW and the
  reported multiple-configuration null observations; details not supplied are
  not inferred. This is a human audio decision, not a measured residual table.
- **Unverified:** the proposed serialization/property mechanics, legacy
  same-sound migration, factory policy, real-host PDC timing at every transition,
  GUI/manual platform requirements and the production release checklist.
  At that historical checkpoint this ADR was Proposed; the later acceptance above
  does not authorize an agent merge, tag, release or publication.

## Main integration — 2026-12-05 (Asia/Shanghai)

[PR #256](https://github.com/skyRolly/Anamorph/pull/256) merged at
`2e47cdc6c2a7c1aca4f0475d7152251f68fd2f64` from reviewed head
`df5cfe4ccd29359ee2a94163e876a6150de020be`. Six inline threads were resolved.
Build & Validate passed on the [reviewed head](https://github.com/skyRolly/Anamorph/actions/runs/47419098545)
and [merged main](https://github.com/skyRolly/Anamorph/actions/runs/47428722128).
[CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/47428722278) and
[MSVC analysis](https://github.com/skyRolly/Anamorph/actions/runs/47428722255) also passed on that main commit.
The optional component-selection and two-product co-installation jobs were skipped in the merged-main run.

The owner audio attestation retains its original scope. The named-host final binary performance check,
real-host PDC, session and preset recall, automation playback, GUI/OpenGL and applicable platform
checks still require recorded manual evidence. The release compatibility checklist remains open.
