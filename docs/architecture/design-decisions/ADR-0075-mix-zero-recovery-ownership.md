# ADR-0075 — Mix-zero output selection and recovery ownership

**Status:** Accepted architecture scope under owner decision HD-06 (2026-12-06 UTC). PR #265 integrated the recovery and Apply implementation at `20a50500e66a3d6bb1d60001dcaee5366cd4cdda`; named-host and release acceptance remain separate.

## Context

The reviewed-main, proposed alternatives and [candidate feasibility result](#candidate-feasibility-result) below are historical checkpoints; the feasibility result's need for a selective recovery design predates integration.
HD-06 and the subsequent PR #265 recovery and Apply integration carry the current status stated above.

ADR-0005 requires the clean, bit-exact Mix=0 null; ADR-0009 requires finite
output and self-healing without an output limiter. On reviewed main
`230da0e2b0b81422f7e3964eea2833c48266a963`, the engine advances Wet and Dry,
combines them, measures the result, then the existing final-output guard
sanitizes non-finite output and resets its stateful nodes. It also clears
aligned-dry and oversampling-compensation delay; raw bypass reads are separately
validated. N2-04 now preserves finite conditioned-ring samples and sanitizes
invalid ones within that existing guard. It was integrated by PR #243 at
`efa355daacf4713bf3c0f90614c697c6e0a082a9`. The independent finite Mix and
Drive endpoint corrections were integrated by PRs #244 and #245. These
integrations do not decide N2-05 or make the historical experiments below
results on the current main source.

The owner seeks normal valid-input behavior, preservation of independently
valid Wet, Dry, opposite-channel state and histories, prevention of known-invalid
state or sample consumption, bounded affected-path recovery when information is
irrecoverable, and bounded allocation-free real-time execution. These objectives
are not an approved exceptional-output algorithm or a replacement for the
Accepted ADRs.

## Problem

At exact Mix=0, the historical expression can propagate an invalid Wet value
through `0 * (wet - dry)`, losing independently valid Dry (N2-05). Selecting Dry
alone can hide the invalid Wet output from the final guard, leaving invalid Wet
state for later Mix re-entry. A finite final sample does not prove every internal
state finite. Conversely a non-finite `wet - dry` can result from finite operand
subtraction overflow, so it does not by itself identify the failing stage.

Existing whole-node and history reset behavior and Level-Match ownership must
be assessed separately from exact output selection. ADR-0009 records an older
question about full `loudness.reset()` discarding Match gain; the processor
parameter-NaN semantics in its historical discussion were separately clarified
by Accepted ADR-0067. This proposal does not reopen that resolved parameter rule
or decide how much measurement state may be preserved.

## Options

1. **Retain or defer:** keep the existing final-output-only guard and document
   the Mix=0 limitation. No new detector or reset semantics; valid Dry may be
   lost in the demonstrated fault block.
2. **Select Dry plus an explicit indication:** select independently finite Dry
   at the endpoint, carry a demonstrated invalid-arithmetic indication to a
   defined recovery owner, and retain the existing final reset initially. The
   diagnostic detects a non-finite difference, including finite subtraction
   overflow; it neither attributes an earlier stage nor detects hidden invalid
   state that still yields finite arithmetic. Its broad reset can discard other
   valid state and its full cost/coverage is unmeasured.
3. **Earlier Wet boundary detection:** inspect a specified Wet result before it
   can be masked, then trigger a defined local or existing recovery path. This
   changes detection scope and work; a finite Wet output still does not prove
   all recursive state valid. The chosen boundary, invalid inputs, measurement
   ordering and possible same-block histories need independent verification.
4. **State-aware or path/channel-local recovery:** track or validate precisely
   the state and samples that can later be consumed and reset only established
   invalid state. It could retain more valid work, but correctness, ownership,
   fault attribution, state cost and bounded execution are not established.
5. **Skip Wet at Mix=0:** rejected as a direct inference from the endpoint
   witness: it changes Wet state continuity and potentially Measure behavior.
   A different proposal would require its own architecture review.

## Historical proposed decision

**Pending.** No option is approved for production. Recommend a bounded
comparison of option 2 and a precisely specified earlier-boundary alternative
against the current integrated baseline, with option 1 retained as an explicit
risk decision. The review must specify detection ownership, the sample and
history validity boundary, recovery trigger and timing, reset scope, Match
behavior and the affected-channel trajectory. A signal-flow/detection-boundary
change needs the Architecture Review Gate; acceptance of this Proposed record
must not be inferred from its publication.

## Consequences and required verification

An eventual candidate must preserve ordinary valid-input output and clocks,
parameter and latency contracts, and independently valid paths to the extent
established by its policy. It must prevent known-invalid sample publication or
later consumption; reset cannot recreate a lost recursive trajectory. It must
state how zero and nonzero latency, actual wrapping, repeated recovery, Mix
re-entry/reversal, Enable, Match, reset and re-prepare are handled. Test actual
engine output, state and histories against independent references; include the
naive Dry-only mutation, delayed detection, lost valid current/delayed Dry,
invalid Wet surviving re-entry, and collateral reset controls. Instrumented
fault injection must be distinguished from natural reachability. Measure normal
and exceptional work and exceptional allocations before asserting real-time
suitability. H4's dry-state policy and N2-09's Enable arithmetic remain distinct.

## Related code

`src/dsp/AnamorphEngine.cpp`: Multiband Enable, aligned and conditioned delay,
Mix, Level-Match and final-output self-heal. See ADR-0005, ADR-0007, ADR-0009
and [Accepted ADR-0074](ADR-0074-h4-dry-state-reentry.md). PR #263 integrated the warm-Dry design at `48896891b82e3a32019b20d129943857991c391c`.
This record retains those independent decisions.

## Evidence and confidence

The [source-bound injected-state comparison](https://github.com/skyRolly/Anamorph/tree/5940c4859274ce89f1444c2b001eba4413171d92/worklogs/staged-integration-maintenance-0102/numerical-main230/n205-boundary-results)
found naive Dry selection preserved 128/128 selected fault-block samples but
left injected invalid Wet state, then lost 128/128 samples at re-entry. This
establishes that selected boundary, not natural reachability of the injection.
The [reset-indication diagnostic](https://github.com/skyRolly/Anamorph/tree/5940c4859274ce89f1444c2b001eba4413171d92/worklogs/staged-integration-maintenance-0102/numerical-main230/n205-flagged-results)
preserved that selected boundary; the [finite-input witness](https://github.com/skyRolly/Anamorph/tree/5940c4859274ce89f1444c2b001eba4413171d92/worklogs/staged-integration-maintenance-0102/numerical-main230/n205-flagged-natural-results)
returned 128/128 exact Dry versus 0/128 on main, but did not independently
observe the flag or attribute the upstream failure. An [actual x4 interaction](https://github.com/skyRolly/Anamorph/tree/441fe002/worklogs/staged-integration-maintenance-0102/numerical-main230/n205-x4-results)
retained 116/128 next-block samples with the indication alone and 128/128 when
the independent N2-04 correction was included. Its injection is deliberate,
its enclosing session exit was not observed, and its selected numerical outputs
were separately inspected. These scoped results do not establish a complete
recovery contract, final-main behavior, native performance or owner acceptance.

## Combined-engine boundary follow-up (2026-11-17)

A [source-bound selected-boundary comparison](https://github.com/skyRolly/Anamorph/tree/e48de7dc5e67b4ed10583693a978accdbbd721dc/worklogs/staged-integration-maintenance-0102/review-20261117/n205-combined-boundary/results)
used main `230da0e2` verified build objects and the combined b182 production
engine, with N2-04, N2-06 and N2-07 present. At both zero and actual x4/six-
sample latency, deliberately injected invalid Wet state caused the combined
engine to lose the 128-sample stereo fault block; naive Dry selection preserved
it but left Wet invalid and lost 128 samples at re-entry. A reset-indication
diagnostic preserved 128/128 selected fault and next-block Dry samples, healed
the monitored Wet state and produced no selected re-entry zeros. Assertions
against the selected recovery contract failed for the first two variants and
passed for the diagnostic. All recorded executable exits and output hashes
were independently rechecked; the enclosing session exit was unobserved.

The indication detects a non-finite difference, not its source, and can miss
hidden state whose current output is finite. This injection does not establish
natural reachability, complete Match behavior, all valid state/history
preservation, repeated recovery, reset/re-prepare, allocation or cost. The
result advances the comparison; it does not select option 2 or establish an
accepted recovery contract. Actual post-integration main still needs its own
source identity and validation.

## Owner decision HD-06 - 2026-12-06 UTC

Exact Mix zero selects independently valid latency-aligned Dry. Keep
processing Wet and observe it at the existing Wet/Mix boundary before output
selection can hide a fault. Arithmetic overflow of the difference from
two finite operands is distinct from invalid Wet samples or demonstrated
invalid Wet state. Use state-aware checks where the current output cannot
establish the validity of state that will be used later.

Preserve independently valid histories and recover only the demonstrated
invalid state where technically possible. Preserve the existing latency-aligned
Level Match reference. The Multiband path measures reconstructed `A(dry)` when
it is available. The clean Dry sample selected at Mix zero is an output
endpoint. Preserve the existing clean-reference shortcut conditions under
ADR-0074. Reject invalid observations and retain valid gain and measurement
state. Find a demonstrated recovery owner before shipping the
endpoint change. This decision introduces no latency, parameter, thread
ownership or serialization change.

### Candidate feasibility result

Fresh current-source checks separate finite subtraction overflow from
invalid Wet samples. A diagnostic selector restores the exact Dry samples.
The [pinned oversampler ownership probe](../../../worklogs/dsp-numerical-audit-0102/README.md#mix-zero-recovery-ownership-after-hd-06---2026-12-06-utc)
shows why current public JUCE reset cannot meet the selective recovery
requirement for arbitrary invalid wrapped state. It destroys valid
opposite-lane history in the selected probe. A selective recovery design
that also preserves Level Match remains necessary before a product
candidate can be proposed. The owner's HD-06 decision remains effective.

## HD-13 selective oversampling ownership - 2026-12-06 UTC

The owner authorizes separate mono JUCE histories for the two Wet lanes.
Use the same pinned filters, factors, quality and integer-latency setup.
Feed their upsampled buffers into one existing nonlinear stereo invocation.
Reported latency, stereo coupling, process order, and shared control clocks
must match the production stereo wrapper on ordinary input. Allocate both
owners during prepare and keep the existing factor and path transition rules.

At the Wet/Mix boundary track invalid Wet independently of exact Mix-zero
selection. Recover demonstrated invalid lanes without touching valid peers.
Skip invalid measurement intervals while preserving valid Level Match
state. Finite-operand interpolation overflow remains separate under HD-16.
Measure alignment and history independently before shipping the correction.
Qualified final-head review and native host PDC verification remain open.

### Channel-isolated candidate at the previous review

Source checkpoint `485b80ceaae00a126d54b5d835f11ec1530e75e8`.

Each selected factor owns two mono instances of the pinned JUCE IIR
oversampler with the original maximum quality and integer-latency options.
Both lanes enter one existing stereo nonlinear call and share its control
clock. An invalid upsampled or downsampled lane resets only its own filter
instance. Finite samples and history in the peer filter are retained.
Invalid oversampling work-rate samples are contained before the next
processing stage. On an observed Wet fault the candidate inspects the active
delay and recursive state and clears invalid values. A valid output block
alone does not establish the state-aware requirement above. Verification of
newly invalid retained Wet state before its next consumption remains open.
An injected invalid parked Chorus delay slot left a non-finite wet history
value while the Mix-zero endpoint stayed finite. That probe demonstrates the
uncovered state boundary. It does not establish ordinary-input reachability.

Mix zero selects valid latency-aligned clean Dry exactly, independently of
Wet validation. Finite opposing Mix operands use wider arithmetic only if
their ordinary difference overflows. The separate clean-to-aligned Dry
arithmetic and recursive aligned Dry recovery remain under ADR-0074.
Exact Mix zero can keep invalid aligned Dry from reaching the final-output
guard. The standalone candidate rejects that reference. A known-good joined
H4 recovery owner is required before production integration. A finite burst
at 48 kHz in the standalone candidate left 1,280 invalid aligned Left samples
while its selected Left output remained finite throughout that tail.

A rejected measurement interval does not update the matcher. A locally
contained Wet-only fault with a valid Dry reference preserves the published
result and evidence. The existing gain-only landing can use that finite
retained reading. Conditioned input still records finite silence and the next
valid audible interval can snap the applied gain. Under the ADR-0009 final-output
self-heal, invalid input at the Measure tap or an invalid published result
clears the matcher. A downstream fault can leave a valid measurement and its
confirmed result intact. The reset runs only if the fault reaches the final guard.

When that reset discards the result while Match is enabled, the smoother
holds its finite applied gain and discards the former destination. This
hold belongs to audible presentation. It supplies no measurement evidence
or authority for an audible-edge landing. A rejected interval or an
unrelated parameter update keeps the hold. A valid interval with new
measurement evidence resumes ordinary smoothing. Explicit Match transitions,
A/B restoration and prepare continue to own their gain updates.

The [independent lane test](../../../worklogs/dsp-numerical-audit-0102/n205_lane_parity.cpp)
compares the former stereo and new mono filter
outputs at 2x, 4x and 8x, including resets and variable sizes. It compares
peer downsamplers only after presenting identical working-rate samples.
The earlier `n205_oversampler_ownership.cpp` replay instead demonstrates the
shared-reset deficit in the original stereo owner at a fixed block size.
The full DSP suite includes Test 65, the invalid-Dry re-prepare controls
and the new exact-endpoint and selective-history checks. Actual named-host
PDC, performance and native acceptance are separate.

## Owner decisions HD-21 through HD-23 - 2026-12-06 UTC

[ADR-0074](ADR-0074-h4-dry-state-reentry.md) owns recursive aligned-Dry
recovery, including the first lost sample and the repaired-block re-entry
reference. The endpoint candidate uses the integrated owner. The 4 kHz joined test
checks the exact selected Dry, the repaired reference and Measure resumption
while Mix remains zero. It also checks the healthy peer and the raw,
conditioned and aligned delay histories through Mix re-entry.

Validate retained Chorus state where the algorithm stores or consumes it.
Record an invalid interval even if a parked Amount or the Mix endpoint
keeps the selected output finite. Substitute only the proven invalid
samples. Preserve the peer history and modulation trajectories.

Record conditioned-input silence separately from measurement validity.
On the first audible block with Match already enabled, a contained Wet
fault can reject the interval while a trustworthy finite retained result
still lands the applied gain. If that result is unavailable, the landing
is abandoned at the boundary and normal gain smoothing resumes on valid
measurement. Gain-only engage keeps its separate existing rule.

### Retained-state candidate evidence

The Chorus delay writers contain invalid values before storage. The
interpolators check only the taps they read and replace invalid slots
before using them in the interpolation. Conventional Chorus also
checks its retained reconstruction history and contains an unrepresentable
cubic result before it enters that history. A contained fault reaches
Measure through the same nonlinear invocation at base and working rates.
The parked output still selects its original input. Dimensional checks
its taps on consumption because its parked path performs no tap reads.

The retained-state tests inject a bad slot separately in each lane and
check both voices at base rate and with an engaged 4x wrapper. They verify
that the slot stays invalid through the initial block, which skips a
global scan. The slot later becomes finite, the peer delay remains
byte-identical, and Measure rejects the affected observation while Mix
zero selects exact Dry. The full Wet width regression
rejects finite silent Wet. The already-enabled Match edge is tested with
and without a confirmed retained result, independently of gain-only
engage. These are controlled faults and do not establish ordinary host
input reachability or native host acceptance.

A malformed direct Amount target now holds the last finite wet coefficient
in either voice. A previously invalid smoother coefficient restarts from
zero. The fault is reported independently of the selected output. Both
direct-engine controls resume Wet after setting a finite target and retain
the independently checked delay trajectory.

The parked verifier retains the full historical malformed-input leaf
trace. The live candidate comparison uses conditioned audio ingress and
the registered Amount default, including the six mutations and the work
control. The separate retained-state tests cover exceptional recovery.

## Rejected measurement and prediction (HD-36)

HD-36 retains the accepted HD-23 gain-ownership contract. Rejecting a
measurement interval also skips the existing predictor call, which
updates the displayed result and measured provenance. The gain target
is held during that interval. A confirmed retained result can complete
the genuine audible-edge landing, and normal smoothing resumes when a
valid interval arrives. The source observation has no demonstrated
audible defect. See the [prediction review](https://github.com/skyRolly/Anamorph/pull/265#pullrequestreview-6212973205).

## Measure progress and applied gain recovery (HD-44 refinement)

The Match recovery closure assignment authorizes the existing
recovery-only hold to resume smoothing on fresh Measure progress.
A rejected observation never calls Measure. An accepted silent interval
can update the coupled predictor while the hold stays active. The matcher
reports when its non-silent measurement step ran. A finite publication from
that step can release the hold before the result gains confirmed Dry
evidence. Measure retains its existing silence and evidence thresholds.
A/B restores, gain-only engagement and trustworthy retained-result
landing keep their existing authority. The engine checks the hold as it
stood before Measure release at the silence-to-audio edge.
See the [recovery review](https://github.com/skyRolly/Anamorph/pull/265#pullrequestreview-6231280598)
and [ADR-0009](ADR-0009-nan-selfheal-nyquist-clamp.md).

## Follow-up recovery authority and Wet state validation

The Native Confirmation, Match Recovery and LR4 Cost Closure assignment
authorizes the bounded Match recovery and Wet audit changes below. The
existing HD-23, HD-36, HD-42 and HD-44 decisions still govern the gain and
predictor. The evidence is scoped to the offline engine and processor
fixtures. Named-host acceptance remains pending.

- A structural Measure reset revokes the publication's recovery authority
  in the same lock-free word as the displayed gain. Valid Measure progress
  can release the presentation hold. Confirmation admits later audible-edge
  landings and explicit Apply. An eligible A/B restore retains its existing
  provenance rules. Valid downstream observations keep the matcher and its
  authority.
- At the recovery-authority review checkpoint, Apply refused during recovery
  before entering the deferred-command gate, then rechecked the publication
  before making a host gesture. The adopted-destination gate below now uses
  one coherent decisive sample and try-only admission.
- The Multiband Wet owner checks consumed split and dedicated allpass
  state at the block boundary. Only the active bank and a still-admitted
  incoming bank can be consumed next. The owner repairs the affected
  section and lane, preserves independently valid state, and reports a
  fault before Measure admission even when the last Wet sample was finite.
  H4 continues to own recursive aligned-Dry recovery.

The [review with the processor, landing and Wet findings](https://github.com/skyRolly/Anamorph/pull/265#pullrequestreview-6232227622)
records the prior failure mechanisms.

## A/B record and restore publication

The A/B Recovery Authority and Bounded Native/LR4 Closure assignment
applies the existing recovery restriction to the nonserialized destination
record under ADR-0007. Slot recording takes the gain and restriction from
one publication at the existing audio-owned boundary. Input and rate
checks govern reuse of the recorded measurement and evidence. The slot's
restriction survives loss of that evidence. Ordinary unmeasured destinations
retain ordinary Apply eligibility.

A restored measurement can lift an existing restriction only after the
predictor and Measure have completed a valid interval. A provisional floor
cannot authorize Apply or a later audible-edge snap. The existing A/B
destination landing still uses the remembered gain. Apply refusal queues
no work. The processor requires a fresh explicit invocation after
confirmation. The source path and failing ordering are recorded in the
[review for PR #265](https://github.com/skyRolly/Anamorph/pull/265#discussion_r4840965582).

### Adopted destination authority

The owner-authorized D265-PROTOCOL revision binds Apply to actual audio
installation of the desired visit and to one coherent gain, restriction and
visit publication. The audio owner commits a new visit at the outer-buffer
boundary after the destination's applicable remembered-result treatment and
valid predictor or Measure disposition. A restricted provisional result
still refuses. Ordinary unmeasured destinations and applicable confirmed
results retained through valid silence can become eligible without an
extra A/B visit. A rejected slice cannot establish a staged visit. It can
preserve an earlier valid pass for the same staged visit when the retained
result survives. Actual visit changes and structural Match invalidation
clear the pass. A later valid pass can qualify the installed visit again.

Processor-tagged source capture requires known installed-state and live
recovery-restriction owners that both match the requested source in the
current slot set, in addition to the existing recording conditions. Forget
can invalidate both owners before a later, separately taken switch. Such a
switch preserves the slot's current record or forgotten default. This can
change the later recalled gain in that exceptional path. Ordinary matching
source capture, direct engine use and take, adoption and fade timing retain
their existing behavior. Restriction ownership follows the destination slot
even if rate or input mismatch invalidates its measured evidence.

The try-only processor gate checks the settled host marker and the selected
visit. A refusal leaves pending work, parameters, native gestures and Undo
untouched. An admitted call uses the selected gain for the same program.
Inline replacement stops the interrupted Apply suffix and retains the
completed prefix and native End. Its scoped origin preserves a genuine
nested or held gesture's Undo ownership.

A valid restore revokes the audio-side install fence before sound writes.
The winning tail publishes a descriptor for its matching install version.
The two-take snapshot also verifies the fence around the raw parameter read.
The installed fence must still match at outer-buffer publication. A stale
host tail therefore cannot attach its visit to a newer sound, even when both
restores select the same slot and Match input continuity would otherwise hold.
Apply still performs its separate message-owner host-marker check.

The [frozen protocol clarification](https://github.com/skyRolly/Anamorph/pull/265#issuecomment-7535962477)
identifies the exact qualified proof and its selected exception.
