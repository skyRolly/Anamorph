# ADR-0079 — Reference-inspired Chorus nonshipping research scope

**Status:** Accepted — owner-reviewed, bounded LRV2-G50 nonshipping research only

**Date:** 2026-12-03

**Later decision:** [ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md)
records the owner's separate production Architecture Review. This ADR remains
the Accepted, bounded historical research authorization.

**Related:** [Proposed ADR-0077](ADR-0077-chorus-temporal-fusion-voicing.md),
[Accepted ADR-0078](ADR-0078-nonshipping-dsp-experiment-governance.md),
[Accepted ADR-0003](ADR-0003-oversampling-strategy.md),
[candidate review packet](../../../worklogs/chorus-reference-v2/CANDIDATE_REVIEW.md),
[proposed policy text](../../../worklogs/chorus-reference-v2/PROPOSED_POLICY_TEXT.md).

## Context and problem

The owner rejected the Side-only Chorus experiments after DAW listening and
requests an independently implemented behaviorally similar conventional
Chorus. The supplied black-box impulse, routing and continuous recordings
support the V1/V2 model within measured conditions; they do not reveal Apple's
proprietary implementation. Directly implementing the model could alter preset
sound and host-visible Depth semantics, insert wet-filter processing in the
oversampled Chorus region, and reverse source-time reads on some startup or
automation paths. The existing ADR-0078 acceptance covers four different
named research candidates, not this topology.

## Options

1. Continue offline investigation only. This preserves all boundaries but
   cannot establish host behavior, real-time performance or owner preference.
2. After specific human review and enactment of a bounded nonshipping ADR
   amendment, build one candidate using the V2 topology and a reviewed
   positive-source-time guard. Maintain the production rules separately.
3. Adopt a production Chorus or migration now. Rejected as unsupported: no
   compatibility exception, production Architecture Review or Level 5
   acceptance has been provided.

## Original proposed decision — historical review record

Propose option 2, scoped exactly to `LRV2-G50` in the
[candidate review packet](../../../worklogs/chorus-reference-v2/CANDIDATE_REVIEW.md):
conventional Chorus only; independent channel delay, complementary triangle,
fixed host-rate one-pole, empirically scaled delay, cubic Lagrange, centered
three-point wet response and linear Amount blend. A separately slewed read
state uses `±0.5` delay samples per processed sample as a **research seed**;
its bounded model preserves selected recorded signals yet changes abrupt
automation. The candidate packet specifies OS-Off, a provisional OS strategy,
state and reset obligations, latency constraints and negative controls.

A qualified human must review and explicitly approve or revise this exact
candidate and the research-only extensions to ADR-0078's scope, authorized
public research hosting and ADR-0003/DSP Policy filter placement **before**
implementation. The corresponding accepted decision and policy wording must
be effective in the isolated worktree before it is relied upon. This Proposed
ADR changes no binding policy and is not human review. A new change outside
the reviewed scope requires its own applicable review.

## Consequences

Depth-zero behavior, modulation and audible Amount response differ from the
existing Chorus, so old presets, sessions, automation and A/B recall may
sound different despite unchanged IDs and serialization. The candidate is
not backward-compatible production audio. Public research artifacts, if
approved, must be unmistakably nonshipping loose-file archives: no unmarked
installer, changed plugin identity, release, auto-merge or production merge.
Disposable sessions, sequential scans, backup and verified restoration remain
mandatory. Native AU/VST3, pluginval, DSP/state, sanitizers, real-time,
numerical, transition, unaffected-voice and latency gates must independently
pass before owner installation. Reference-processor fidelity and Level 5 remain separate.

The provisional oversampling substep and lookahead forecast do not prove
equivalence at automation, reset or rate transitions. The 0.5 guard assures
positive modeled source-time movement, not inaudible pitch motion; synthetic
stress tests show potentially material output differences. The existing
Mid-preservation policy discrepancy remains unresolved and requires explicit
human review rather than reinterpretation. No production compatibility,
placement, latency or release rule is changed by this proposal.

## Related code

- `src/dsp/ChorusEngine.{h,cpp}` — shared conventional and Dimensional state,
  interpolation, zero-Amount fast path and preparation.
- `src/dsp/AnamorphEngine.cpp` — working-rate oversampling region, dry/wet,
  latency and transitions.
- `src/PluginParameters.cpp` and `docs/architecture/PARAMETER_REGISTRY.md` —
  existing Rate/Depth/Amount identities, ranges, defaults and automation.

## Evidence and confidence

- **Verified, scoped:** [Rec_B/C/D model, fingerprints and negative controls](../../../worklogs/CHORUS_REFERENCE_V1_V2_INVESTIGATION.md),
  including full waveform, cross-rate and continuous-signal comparisons.
- **Partially Verified:** causal-filter and guarded-read offline probes under
  their stated conditions; model agreement does not prove implementation
  identity or audio quality.
- **Unverified:** actual candidate code, native builds, host startup/OS/reset
  behavior, CPU/RT costs, audible automation, musical preference and all
  production compatibility/acceptance requirements.

## Owner Architecture Review and bounded decision — 2026-12-04 (Asia/Shanghai)

The owner explicitly reviewed this ADR, the V1/V2 investigation, candidate
packet, policy text and safety evidence, and approved the single LRV2-G50
nonshipping experiment. The owner's substantive DSP/audio review specifies
the exact state ordering, guard, causal wet operation, oversampling substeps,
Mid exception and safeguards below. This records the owner's human review; it
does not assert a second independent human review. The original proposed
section above is retained as historical context. This decision is effective
in this research branch only, before the experimental implementation.

* Source reference: REF8 `4f1b15cd683561e8a76e58191abe8a46c080441e`; one
  independent experiment, conventional Chorus only. Independent channel delays,
  complementary triangle, double phase, one-pole `s`, separate guarded `q`,
  cubic Lagrange, centered three-point wet response and linear Amount blend.
* At host rate Fs, `B=floor(100*Fs/44100)+2`, `R=1000*Fs/44100*Depth`.
  Current delay uses previous `q`; update `s` once, then `q += clamp(s-q,
  -0.5, +0.5)`. The guard is an approved experimental seed, not a production
  pitch limit or proof of inaudible automation. No capture-origin scheduling
  rule is applied at runtime.
* For factor k, `Bwork=k*B`, `Rwork=k*R`, `alphaWork=1-pow(0.999,1/k)`,
  phase increment `Rate/(k*Fs)`, same 0.5 working-sample guard, and centered
  wet taps separated by k samples. Predict at most k<=8 samples using local
  copies and the most recent controls; never commit prediction to the live
  timeline. Unforeseen automation and reset mismatch remains explicit.
* **Specific Mid departure:** For the single nonshipping LRV2-G50
  conventional-Chorus experiment, the reviewed independent-channel modulated
  delay and linear Amount blend may produce changes to Mid, mono-fold-down
  and frequency-dependent energy. Strict input-Mid preservation is not an
  acceptance requirement for this explicitly bounded experiment. This exception
  does not change the production Mid-preservation policy, authorize other
  algorithms to depart from that policy, or resolve the pre-existing
  production Chorus discrepancy.
* Preserve parameter IDs/ranges/defaults, identity, serialization, dry/global
  Mix, host PDC and other algorithms. Depth zero settles to zero excursion;
  zero Amount keeps warm state and exact fixpoint output identity. Sample
  rates outside the measured set are research extrapolations. The internal wet
  operation's research-only ADR-0003/DSP Policy placement deviation is
  approved for this candidate alone, with no general production exception.
* The owner's exact authorization permits public source, one Draft PR against
  main and marked unsupported nonshipping **loose-file** CI artifacts only.
  No production-named installers may be provided. Native format, pluginval,
  sanitizers, real-time, finite-state, state/transition and other named
  pre-install checks must pass before installation; missing or failing checks
  block installation. Safety evidence does not establish musical acceptance.

Accepted research decision is not production integration, a migration, a
compatibility exception, a release, or Level 5 acceptance. Four production
compatibility conditions and a separate production Architecture Review remain
fully binding. Previous Side-only rejections and Proposed ADR-0077 persist.

## Subsequent owner selection and audio attestation — 2026-12-04

After extensive actual-plugin testing in the native macOS DAW, the owner selected LRV2-G50
and attested **PASS** for its audio quality in the native macOS DAW. The owner reports
complete polarity-inverted cancellation against the external reference Chorus in
multiple configurations; individual settings, residual levels, version,
format, OS factor, automation details and tested artifact hashes were not
supplied. No universal bit identity or proprietary implementation is inferred.
The owner waived further blind A/B testing for this sound. Separate GUI and
unattested platform requirements remain open.

This later audio decision does not convert the Accepted research scope above
into production Architecture Review, compatibility approval, migration,
merge, or release authorization. [ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md)
later records the separate owner-reviewed production decision; [the selection record](../../../worklogs/CHORUS_SELECTION_AND_SPLIT.md)
retains the historical candidates and evidence.

## Later owner production direction

The owner subsequently chose direct replacement of the previous conventional
Chorus and explicitly rejected a dual-revision migration. Existing stored
values remain readable but may render with the new Chorus sound. The owner
authorizes merge only after applicable gates pass, not release. [Proposed
ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md) records the
specific requested production exception and DSP amendments for qualified
human review; this Accepted ADR-0079 remains a research-only decision.
