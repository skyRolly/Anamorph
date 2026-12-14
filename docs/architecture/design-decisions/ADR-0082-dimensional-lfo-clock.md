# ADR-0082 - Dimensional clock precision

**Status:** Accepted architecture scope under owner decision HD-05 (2026-12-06 UTC). PR #264 integrated the implementation at `adeb79df5d4b01a3dbb36839804fe23fc2271d94`; named-host musical and release acceptance remain separate.

## Context and problem

Before PR #264, Dimensional carried a binary32 phase between blocks. Its double oscillator
reseeded at each block boundary, so rounding changed the period and reseeding changed the rendered samples across block partitions.
The integrated `ChorusEngine` now carries a double phase ([header](../../../src/dsp/ChorusEngine.h)) and uses the same increment for phase and rotation ([implementation](../../../src/dsp/ChorusEngine.cpp)).
Conventional Chorus retains its own independent LRV2-G50 control phase.

## Options

Retaining the binary32 clock preserves previous renders and their measured
timing error. A double carried phase can keep the existing oscillator, tap,
voicing and transition topology. A replacement oscillator or new parameter
mapping would go beyond the approved correction.

## Decision

Use a double carried phase and derive both its increment and oscillator
rotation from the same nominal rate and working sample rate. Continue advancing
the shared history for later Dimensional use during conventional Chorus.
Retain both voices' Amount arithmetic and all four Dimensional targets.
Prepare, Reset, warm parking, algorithm handoff, oversampling ownership and
reported latency keep their existing contracts.

This exception to ADR-0080's unaffected-algorithm scope applies to
Dimensional timing. The owner accepts render changes from correction of that
clock. Presets, saved values, automation addresses, plugin identity and
conventional Chorus audio remain in scope for preservation.

## Consequences

Use independent period and phase oracles, partition comparisons and negative
float-clock controls. Retain the full parked-path comparison and its
mutations with identified historical and clock-adjusted references. Measure
the candidate and its reference using the same toolchain. Native and
release validation remain separate.

Related code: `src/dsp/ChorusEngine.h`, `src/dsp/ChorusEngine.cpp` and
[ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md).

## Evidence + confidence

**Verified in the measured engine and module cases.** The checked-in
`dimensional_clock_tests::test` compares elapsed phase across 192
rate, factor and mode cells. Its eight-period checks at 192 kHz with 8x
oversampling cross wraps in all four modes. The other 188 cells stop
before their first wrap. The separate [first-wrap diagnostic and raw
results](../../../worklogs/engineering-review/dimensional-first-wrap/README.md)
verify all 192 first wraps using the same candidate clock source. The two parked comparisons
separately preserve the historical oracle and compare the candidate against
the independently clock-adjusted unoptimized reference. The changed
Dimensional rendering is bounded by this decision. Conventional Chorus's
independent clock and compared behavior are unchanged. These checks establish
timing and measured output scope. Updated-head CI, native musical evaluation
and release validation remain separate.

The [integrated clock study](../../../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md)
records the original nominal and measured clocks and the distinct partition
result. Native audibility was outside that study's scope.
