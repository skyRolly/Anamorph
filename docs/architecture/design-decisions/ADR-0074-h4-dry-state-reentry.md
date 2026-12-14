# ADR-0074 — H4 dry-state continuity and guarded warm-bank tradeoff

**Status:** Accepted architecture scope under owner decision HD-04 (2026-12-06 UTC). PR #263 integrated the H4 implementation at `48896891b82e3a32019b20d129943857991c391c`; named-host and release acceptance remain separate.

## Context

Main `113b9189f0ff4d3b6348c553c559c22ee8ade782`, product 0.10.1, pins JUCE 9.0.5
at `d60b7a78030661574a615b586d9325ba7a7fa7dd`. ADR-0005 requires the existing
phase-matched allpass reconstruction at partial Mix; ADR-0004 owns transition
timing and ADR-0009 recovery. Historical H4 commit `36e69f9b` skips recursive
dry-bank work during qualifying full-wet periods, while maintaining delay rings.

## Problem

The delay rings and synchronized coefficients do not maintain recursive filter
state. N2-01 reproduces a .1361084 peak / -2.5659 dB first-window error at a
20 Hz Mix re-entry. V2-01 shows why Test 25's aggregate noise RMS assertion did
not establish worst-frequency or sample-level phase reconstruction.

Simple always-warm diagnostics remove the ordinary transient, but a later
candidate-only extreme-input experiment retains invalid unused dry state through
1.28 s of valid wet audio, then loses a 512-frame block when Mix consumes it.
Successful ordinary diagnostics alone must not be promoted into production.

## Options

- **A2, guarded existing warm bank:** continuously maintain the existing dry
  filters and aligned history during H4, preserve its exact-wet shortcut and
  clean-dry Measure reference, and recover only failed unused dry-channel state.
- **A/C, unguarded warm state:** useful correctness/cost references, insufficient
  recovery for the demonstrated extreme finite sequence. C discards unused
  zero-latency output but adds interface/branch complexity for <.6% instruction saving.
- **Finite replay:** fixed short retained input/coefficients fail at low cutoffs
  and high rates; general state equivalence and bounded real-time replay are not established.
- **Restricted gate:** safe at one band; affected multiband configurations reduce
  to warm processing. Masking/delaying Mix changes the existing transition contract.
- **Retain a documented limitation or defer:** keep N2-01 open and H4 unchanged;
  historical H4 approval does not accept this newly measured error.

## Historical proposed decision

**Pending the maintainer.** Recommend continuing targeted recovery investigation
before choosing a production candidate. Guarded warm-state variants remain under
consideration, subject to recovery, unrelated-state, latency, cost and final-source validation.
The maintainer must explicitly accept the additional per-block dry work before
implementation. Guarded A2 measures +15.3/+27.4/+36.9% whole-engine instructions for 2/3/4 bands
at 48 kHz/128; the guard itself adds .13–.27% over the warm-bank reference in
selected OS-off rows. Clock measurements remain variable.
Shared-machine clock data are not universal native CPU/instance-count promises.

This proposal preserves DSP topology/order, latency, parameter/persistence and
threading. A changed filter representation, Mix timing, latency or state/thread
model would require its applicable Architecture Review Gate. This assignment
also explicitly reserves the H4 performance tradeoff to the owner even where
the existing graph can be retained. No decision is marked Accepted by an agent.

## Consequences

An approved correction must maintain aligned-delay history as well as filter
state, preserve H4's clean measurement reference, and avoid clearing valid wet,
other-channel or raw histories during unused-dry recovery. The independent
low-frequency regression must accompany the production correction; it currently
fails main and remains optional nonshipping evidence. Existing Test 25 assertions
stay intact with corrected claim text. N2-04–07 are not silently included.

## Related code

`AnamorphEngine::process`, `fullWetIdle`, `MultibandWidth::processBlock`,
`LR4Xover`, `testDryAlignGateRecomb`; optional experiments and diagnostic patches
under `worklogs/h4-dry-state-0102/`.

## Evidence and confidence

The following November checkpoints retain their then-current Proposed status
and historical source identities. The later HD-04 decision and PR #263
integration above supersede those checkpoint status statements.

[Decision packet](../../../worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md): reproduced
ordinary transient, actual gate/state observations, independent production
references, candidate-only recovery sequence, cost ledgers and controls.
[Original preserved audit](../../../worklogs/dsp-numerical-audit-0102/README.md).
N2-01/V2-01 are Confirmed P2. Candidate evidence is explicitly distinct from
approval, main integration, native DAW behavior and listening.

## Independent recovery follow-up (2026-11-14)

At the earlier 2026-11-14 checkpoint, the [isolated LR4 witness](../../../worklogs/h4-review-followup-0102/README.md) produced finite filter output while an internal state overflows, followed by non-finite output on the next sample. It refutes output finiteness as a general proof of state finiteness. An A2 engine witness confirms hidden invalid dry state at a gated block boundary with finite monitored dry and wet output. Its subsequent zero block also occurs with no Mix dip and after a dry-only reset, so its cause is not isolated to re-entry. The full bank/fade/latency/recovery matrix remains untested. The earlier recommendation for A2 is therefore conditional on resolving this gap; the evidence-supported next step is targeted recovery investigation and cost measurement before selecting a production implementation. Accepting A2 now would mean explicitly accepting an unproven recovery boundary as well as the measured processing overhead. Other admissible decisions remain a supported modified candidate, continued investigation, retaining H4 with its known limitation, or deferral. **Status remains Proposed.**

## Production extreme-input trace (2026-11-14)

The separate subsequent zero block has now been traced on the historical
combined production source: large finite wet-bank state is followed by
non-finite Multiband output, after which the existing final-output guard zeros
it and resets state. A diagnostic reset of both wet banks prevents this
particular block; a dry-only reset and keeping Mix fully wet do not. A reset of
inactive Haas is not a discriminating control in this Velvet setup.
This stage trace does not attribute the block to A2; the subsequent narrower
arithmetic result is recorded below. The state-scan candidate still
has not established a complete recovery contract or measured cost. See the
decision packet and follow-up worklog for exact controls and limitations.
The recommendation remains continued targeted investigation, and this ADR
remains **Proposed**.

The later copied-state control isolates finite-input overflow in the wet LR4
numerator and demonstrates representable first-sample results when only that
step is widened. It is tracked independently as N2-08 (P3 review assessment),
without prescribing a production numerical change. It does not establish A2
recovery completeness or alter this Proposed decision.


## Verified recovery ownership control (2026-11-14)

A fresh, source-bound repetition of the documented A2 channel-local recovery
exercise preserves the valid opposite-channel dry integrators in 4/4 repeated
blocks; a reset-both mutation preserves 0/4 under the same stated execution
premises. [The review record](https://github.com/skyRolly/Anamorph/blob/6e4783d4ec8e6457448d86d754295b5ee6cb4660/worklogs/review-closure-0102/CONTINUITY.md) retains the diagnostic patches,
inputs, build and executable identities, raw outputs and the unobserved outer
status of the negative run. This supports that specific ownership control; it
does not cure A2's hidden-state detection gap or establish the recovery matrix
and cost of a modified detector. Continue targeted investigation. **Status
remains Proposed.**

## 2026-11-15 consumption-aware candidate checkpoint

The [nonshipping candidate checkpoint](../../../worklogs/h4-decision-checkpoint-0102/README.md) narrows recursive-state checks to consumed states and processed banks, with a fresh receipt and 40 focused passing checks. It has not established correct finite aligned history across an exceptional first consuming block or the complete recovery contract; its cost had not yet been measured at that checkpoint. A [separate later follow-up](https://github.com/skyRolly/Anamorph/tree/a26d0a4a50f25a80a8bb57b2a92cf8fe16e4adb8/worklogs/h4-decision-checkpoint-0102/followup) records the expanded recovery controls and matched instruction costs without selecting a production candidate. The separate N2-08 wet overflow is not an H4 or A2 causation claim. Continue the specified boundary experiment before selecting a candidate, or retain/defer the documented limitation. **Status remains Proposed; no production implementation is authorized.**

## First-consumption and exceptional-policy checkpoint — 2026-11-15

A separately committed [history trace](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/history-step-70bb-results/README.md) on reviewed integration `70bbdc22` observed that local recovery keeps checked unrelated state finite yet cannot reproduce the clean affected-channel history after injected invalid recursive state. A reset cannot recover a lost state trajectory, and finite replacement samples do not alone establish phase-matched history. [Policy alternatives and costs](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/H4_RECOVERY_POLICY_2026-11-15.md) remain unapproved; further actual-main execution and an explicit affected-channel policy are needed.

The [unpatched-production trace](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/shipping-trace-70bb-results/README.md) separately establishes N2-09, an extreme-finite interior Enable overflow that enters aligned history before the existing output self-heal. It predates N2-03's endpoint fix and is distinct from N2-08. A later dry-source interpolation failure was observed under a diagnostic fallback, while an [unpatched bounded search](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/shipping-secondary-search-70bb-results/README.md) did not reproduce it. This neither proves unreachability nor approves a change to historical interior arithmetic. **ADR-0074 remains Proposed; production H4 is unchanged.**

## Owner decision HD-04 — 2026-12-06 UTC

Keep the existing recursive Dry bank and aligned delay writes active while
Multiband runs. Retain the full-wet output shortcut and its clean-Dry
measurement reference. The owner accepted the measured full-engine
instruction increases of approximately 15.3%, 27.4%, and 36.9% for two,
three, and four bands. Measure the candidate again. A materially larger cost
or a supported-host deadline regression blocks progression.

Check the generated aligned samples and the remaining live recursive Dry
state before the next block can use them. Recover the affected Dry lane and
retain independently valid Wet, opposite-lane, raw and conditioned history.
Where its reconstruction fails, use the corresponding finite clean Dry at
the same delay index. Reintroduce valid reconstructed Dry on a sample-counted
ramp bounded by the existing 12 ms Multiband transition duration after the
last fault. The 20 ms Mix ramp runs unchanged. Previously written valid
aligned samples retain their delay positions. The first failed sample may
necessarily change source. Renaming that sample or resetting its filter
cannot recover the lost allpass trajectory. With no valid replacement, the
existing finite-output policy still applies.

This decision preserves graph, parameters, serialized state, reported latency
and thread ownership. Compatible ordinary finite paths keep their existing
arithmetic. Evidence of the fault, tests and performance tradeoff remain
separate from independent final-head review and native validation.

At 48 kHz with 128-sample blocks and OS Off, a matched GCC 14.2.0 Release
Callgrind run counted 18,833,834 to 21,712,044 instructions for two bands,
23,458,592 to 29,893,666 for three, and 27,230,413 to 37,253,839 for four,
over the same 256 blocks. These are increases of 15.3%, 27.4%, and 36.8%.
The historical leaf and full-engine profiling results retain their
separate scope. Native host deadline and PDC validation remain open.

## Unified Dry owner under HD-14 through HD-19 - 2026-12-06 UTC

HD-14 assigns lost recursive Dry reconstruction to MultibandWidth. LR4
communicates local arithmetic recovery, invalid input or coefficients, and
irrecoverable state explicitly. The Dry owner separately checks reconstructed
output and repairs affected lanes. The Mix consumer owns an isolated invalid
delay slot. Its corresponding finite clean sample may replace that slot
without treating the replacement as proof of a valid recursive trajectory.

HD-16 permits the wider convex expression only when a difference overflows
with finite operands. Use it for both Dry-source and Dry/Wet consumers,
including their exact exceptional endpoints. Preserve representable ordinary
rounding and keep invalid operands visible. HD-17 authorizes rebuilding
invalid cutoff coefficients from the next valid target without disturbing
healthy banks or changing normal cutoff slew. The existing 12 ms Dry recovery
and 20 ms Mix durations remain binding.

HD-15 prioritizes H4's verified normal-use correction. For the matched
48 kHz, 128-frame, settled-full-Mix workload the combined H4/LR4 instruction
ceilings for two through four bands are 23,185,324, 33,693,474 and 43,314,639.
Hold dependent LR4 integration if the combined implementation exceeds them.
The native deadline gate is separate. HD-19 keeps Enable and LR4 review
independent while any shared Dry ownership dependency remains explicit.

## Owner decision HD-21 - 2026-12-06 UTC

MultibandWidth remains the sole owner of recursive aligned-Dry recovery. The
first lost sample and any untrustworthy remainder of that lane's fault block
use the matching finite clean Dry before entering aligned history. Independently
valid samples before the loss retain their original history. When recursive
state is lost, the 12 ms return starts from the valid repaired trajectory at
the established block boundary. A surviving, continuously valid cutoff bank
remains distinct from a reconstructed trajectory after a reset. A new loss
restarts the affected recovery. An isolated invalid delay slot is still
repaired independently and provides no evidence about the recursive bank.

The standalone H4 recovery oracle in `tests/h4_warm_dry_tests.h` remains the
reference for any later LR4 handoff. HD-25 defers that integration. The exact
full-Wet shortcut, its clean-Dry Measure reference, healthy histories, latency
and the 20 ms Mix ramp retain their existing contract.

HD-30 verifies the separate finite-output state failure. The original
[isolated LR4 witness](../../../worklogs/h4-review-followup-0102/lr4_hidden_state.cpp)
reached an invalid `s2` with a finite first reconstruction. The production
regression places the same finite stimulus in the final frame of a block on
each lane at zero and nonzero latency. It checks the last aligned ring sample
before comparing the next blocks against the independent repaired-state
reference. Direct boundary injections also cover all four split integrators
and the two consumed allpass integrators in both active and incoming banks.
The retired-bank test continues to distinguish a surviving trajectory from
the 12 ms return after a reset.
