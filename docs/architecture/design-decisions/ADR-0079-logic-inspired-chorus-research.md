# ADR-0079 — Logic-inspired Chorus nonshipping research scope

**Status:** Proposed — human Architecture Review and owner decision pending

**Date:** 2026-12-03

**Related:** [Proposed ADR-0077](ADR-0077-chorus-temporal-fusion-voicing.md),
[Accepted ADR-0078](ADR-0078-nonshipping-dsp-experiment-governance.md),
[Accepted ADR-0003](ADR-0003-oversampling-strategy.md),
[candidate review packet](../../../worklogs/logic-reference-v2/CANDIDATE_REVIEW.md),
[proposed policy text](../../../worklogs/logic-reference-v2/PROPOSED_POLICY_TEXT.md).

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

## Proposed decision — not accepted

Propose option 2, scoped exactly to `LRV2-G50` in the
[candidate review packet](../../../worklogs/logic-reference-v2/CANDIDATE_REVIEW.md):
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
pass before owner installation. Logic fidelity and Level 5 remain separate.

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

- **Verified, scoped:** [Rec_B/C/D model, fingerprints and negative controls](../../../worklogs/LOGIC_CHORUS_V1_V2_INVESTIGATION.md),
  including full waveform, cross-rate and continuous-signal comparisons.
- **Partially Verified:** causal-filter and guarded-read offline probes under
  their stated conditions; model agreement does not prove implementation
  identity or audio quality.
- **Unverified:** actual candidate code, native builds, host startup/OS/reset
  behavior, CPU/RT costs, audible automation, musical preference and all
  production compatibility/acceptance requirements.
