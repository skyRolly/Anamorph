# ADR-0003 — Oversampling wraps nonlinear stages only; minimum-phase IIR; exact PDC

**Status:** Accepted — **latency clause amended by [ADR-0034](ADR-0034-latency-follows-the-oversampling-factor.md)** (2026-09-03)

## Context
Only nonlinear/modulation stages (Drive's tanh, Chorus, Dimensional) generate aliasing that
oversampling mitigates. Oversampling adds latency and CPU.

## Problem
Oversampling the whole chain would add needless latency/CPU and force PDC even when nothing
nonlinear is active. The anti-aliasing filter choice also affects transient/phase behaviour.

## Options
- **A. Oversample the entire chain.** Simple; wasteful; always-on latency.
- **B. Oversample only Drive + Chorus/Dimensional; linear stages stay at base rate.** Chosen.
- **Filter: linear-phase FIR vs minimum-phase IIR.** IIR chosen.

## Decision
The OS wrap engages only when `oversample != Off && (driveDb > 0.01 || isModAlgorithm(algorithm))`.
Linear stages (Haas, Velvet, Width, MS, Mono Maker, crossovers) run outside it. Oversamplers are
JUCE **minimum-phase polyphase IIR** half-band filters (orders 1/2/3 for 2×/4×/8×), constructed
with the integer-latency flag so **PDC is exact**. ~~When nothing nonlinear is active, reported
latency is **0**.~~ **AMENDED by [ADR-0034](ADR-0034-latency-follows-the-oversampling-factor.md):**
the reported latency is a function of the selected FACTOR alone — when nothing nonlinear is active
the wrap is still skipped, but `osCompDelayBuffer` supplies its group delay so the number does not
move. Reporting 0 there made an ordinary Drive or Algorithm move a host-graph restart. Everything
else in this Decision stands: the engagement predicate, which stages are wrapped, and the filter
choice are unchanged. OS engagement is *latched* (changes only at reset / silent duck bottom) so
latency never changes mid-block; an OS-path change is routed through the duck.

## Consequences
- ~~No latency/CPU when the chain is linear.~~ **No CPU** when the chain is linear — the wrap is
  still skipped, which is the whole saving. The latency half is reversed by ADR-0034: a selected
  factor reports its latency whether or not the wrap runs.
- IIR trade-off: mild phase response, but **no linear-phase pre-ringing / waveform misalignment**
  (the prioritised property).
- Chorus buffers are sized for the max (8×) rate so an OS-factor change never reallocates.

## Related code
- `src/dsp/AnamorphEngine.cpp:29-40` (engagement), `:57-71` (IIR + integer latency)
- `:293-329` (latched OS + latency), `:494-509` (OS-path change routed through duck)
- `src/dsp/ChorusEngine.cpp:17-22` (buffers sized for max rate)

Evidence [Verified]:
- Source: src/dsp/AnamorphEngine.cpp:29-40, 81-94, 1013-1058
- Test: tests/dsp_tests.cpp :: testBypassNullAndLatency
- History [Partially Verified]: docs/architecture/LATENCY_MODEL.md

## N2-07 implementation note — Drive blend endpoint

The old `input + blend * (saturated - input)` can erase a finite saturation
result at exact blend 1. The Drive stage selects finite saturation directly
at that endpoint; invalid operands and all other coefficients retain the
old arithmetic so existing recovery and transitions continue to operate.
The settled, smoothing and oversampled held-envelope paths use the same rule.
No stage moves, and the oversampling engagement, filters, clock and latency
decisions above are unchanged. The actual-engine regression also distinguishes
the three call sites and preserves their separate clock obligations.

## Bounded nonshipping research clarification — ADR-0078

The owner's reviewed SIDE8-200 and SIDE4-200 nonshipping experiments under
Accepted ADR-0078 may evaluate one shared 200 Hz first-order Side high-pass
operation inside conventional Chorus at the Chorus working rate, solely in
those named research artifacts and within the reviewed bounds. This is a
research-only deviation from the linear-stage
placement rule; it does not amend the production oversampling topology, latency
ownership, engagement, filter choice, or any other ADR-0003 production rule.
An eventual production implementation requires its own Architecture Review
and any required ADR decision. The scope, test and restoration restrictions of
ADR-0078 apply.

## LRV2-G50 bounded research amendment — 2026-12-04

For the single LRV2-G50 nonshipping candidate, the owner's human review
recorded in Accepted ADR-0079 permits the described three-point wet operation
inside conventional Chorus at its existing working rate. This is a bounded
research-only deviation, not a general interpretation or amendment of
production linear-stage placement. Existing oversampling ownership,
engagement, filters, dry reconstruction, reported latency and transition
contracts remain binding. Production adoption requires its own decision and
Architecture Review.

## Conventional Chorus production placement amendment — ADR-0080

The selected conventional Chorus may perform its centered three-point wet
reconstruction inside the existing Chorus oversampling region at the working
rate. Existing oversampling ownership, engagement, filters, other linear-stage
placement, graph order, latency, dry-path reconstruction and transition
ownership remain unchanged. This is not a general exemption for linear stages
within oversampling. The bounded research record above remains historical.
