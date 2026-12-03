# ADR-0080 — Proposed production adoption and Chorus compatibility

**Status:** Proposed — owner selected LRV2-G50; production architecture and migration await human review

**Date:** 2026-12-04 (Asia/Shanghai)

**Related:** [ADR-0077](ADR-0077-chorus-temporal-fusion-voicing.md),
[Accepted research ADR-0079](ADR-0079-logic-inspired-chorus-research.md),
[ADR-0003](ADR-0003-oversampling-strategy.md),
[Compatibility Policy](../../policies/COMPATIBILITY_POLICY.md),
[release checklist](../../procedures/RELEASE_COMPATIBILITY_CHECKLIST.md),
[owner selection and evidence](../../../worklogs/CHORUS_SELECTION_AND_SPLIT.md).

## Context

The owner selected LRV2-G50 after extensive actual-plugin Logic Pro testing,
attested its musical audio quality as PASS and reported complete
polarity-inverted cancellation with Logic's native Chorus in multiple tested
configurations. Further blind A/B listening is waived. Individual settings,
residual levels, Logic/macOS versions, plugin formats, OS factors, automation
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

## Problem

Adopt the selected sound for genuinely new instances while preserving the
render and automation of old saved sessions, presets and A/B slots. Maintain
all existing public IDs, plugin identity, graph/latency contracts, realtime
rules and unaffected algorithms. A new serialized revision and the dual
implementation are gated architecture changes: neither is implemented by this
ADR or by the present lossless split.

## Options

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

## Proposed decision for human review — not yet accepted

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

## Production DSP and policy review required

The selected revision uses independent channel delays, complementary triangle
modulation, a double phase, a one-pole reference state and separate ±0.5
working-sample read-state guard, cubic Lagrange interpolation, the centered
three-point wet operation and linear Amount blend. OS Off is the measured Logic
reference. At oversampling factor `k`, the reviewed research implementation
scales host-derived base/range, uses `1-pow(0.999,1/k)`, predicts at most `k`
working samples using local copies and spaces wet taps by `k`. It must retain
one authoritative advancing timeline through OS transitions. This is not a
claim of exact Logic behavior when oversampling is enabled.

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
prohibited. Measured Logic sample-rate evidence covers 44.1, 48 and 96 kHz;
other supported rates are extrapolations requiring safety validation.

## Validation and integration plan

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

## Related code

The DSP paths are `src/dsp/ChorusEngine.{h,cpp}` and
`src/dsp/AnamorphEngine.cpp`; state capture and restore involve
`src/PluginProcessor.{h,cpp}` and `src/PresetManager.cpp`. The
[serialization registry](../SERIALIZATION_REGISTRY.md) and
[parameter registry](../PARAMETER_REGISTRY.md) describe the current contracts.
The proposed revision is not present in the production registry.

## Consequences and evidence confidence

- **Verified:** the shipped baseline, candidate source/CI identity, parameter
  registry and serialization shapes are inspectable in source and tests.
  The related code and ledgers above are the relevant sources.
- **Partially Verified:** hosted and model comparisons, same-toolchain
  unaffected-voice checks, guard witnesses and preliminary cost measurements
  cover their recorded stimuli, not every host or automation condition.
- **Owner-attested:** selected LRV2-G50 native Logic audio quality and the
  reported multiple-configuration null observations; details not supplied are
  not inferred. This is a human audio decision, not a measured residual table.
- **Unverified:** the proposed serialization/property mechanics, legacy
  same-sound migration, factory policy, real-host PDC timing at every transition,
  GUI/manual platform requirements and the production release checklist.
  This ADR is Proposed and does not authorize merge, tag, release or publication.
