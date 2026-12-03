# ADR-0077 Phase III — request for human architecture review

**Status:** review requested; no plugin implementation or compatibility exception
approved. This packet is a concrete proposal for nonshipping work, not an
Accepted ADR, release checklist pass, policy change or owner listening approval.
[Phase III investigation](../CHORUS_PHASE_III_INVESTIGATION.md) ·
[Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

## Why this stops before a plugin change

[ARCHITECTURE_REVIEW_GATE.md](../../docs/policies/ARCHITECTURE_REVIEW_GATE.md#rule)
lists a **DSP Graph change** as “adding/removing/reordering a DSP node” and
says “Detecting any gated change is an **AI Agent Hard Stop**”.
[AI_AGENT_POLICY.md](../../docs/policies/AI_AGENT_POLICY.md#hard-stop-conditions-stop-and-request-human-review)
requires the agent to “immediately stop and request Human Review”. The proposed
high-pass difference filter is a new signal-processing node and changes the
Chorus-internal signal flow. The graph reference groups Chorus as one top-level
entry and does not explicitly classify internal filter nodes. Treating this
addition as gated is our conservative application pending human determination,
not a quotation that the reference explicitly enumerates this internal node.
The policy text gives no explicit nonshipping exception. Consequently LF90,
COMB90 and COMB180 have not been installed into an Anamorph plugin, even in a
scratch branch.

The proposed dynamic map changes Depth=0 from residual ±1 ms modulation to
zero excursion and changes recorded automation playback. The
[Compatibility Policy](../../docs/policies/COMPATIBILITY_POLICY.md#the-contract)
explicitly prohibits host-visible parameter-semantic and automation-behavior
changes unless its four exception conditions are satisfied. Those conditions
include an ADR, a plan that preserves old sessions, a passing Release
Compatibility Checklist and human Architecture Review. No migration, policy
amendment or compatibility exception has been authorized. The text does not
specify an experimental-build carve-out. DYN90 is therefore retained as an
offline mathematical control, not a modified plugin.

The owner authorized nonshipping research **subject to these gates** and
explicitly directed the agent not to bypass a hard stop. The existing 8/9 ms
and phase-only auditions do not constitute architecture approval for the new
filter, new Depth meaning or automation control. No developer approval is
implied by this packet.

## Proposed experimental comparison for review

All variants would start from 8 ms candidate HEAD
`4f1b15cd683561e8a76e58191abe8a46c080441e` and retain the same plugin identity,
parameter IDs, format, base-rate graph ordering, delay capacity, interpolation,
Rate control and existing oscillator. No 45°/180° phase-only change is
adopted as a default. COMB180 differs from COMB90 only by the conventional
right-channel phase and updates its local code comment; historical Phase II
source snapshots stay untouched.

| Variant | Conventional delay | LFO | Additional difference filter |
|---|---|---|---|
| Control | 8 ms, ±(1+5 Depth) ms | sine 90° | none |
| DYN90 | 3 ms minimum, excursion 6×Depth ms | sine 90° | none |
| LF90 | 8 ms, ±(1+5 Depth) ms | sine 90° | first-order HP, cutoff under review |
| COMB90 | dynamic as DYN90 | sine 90° | same HP and gain law as LF90 |
| COMB180 | dynamic as DYN90 | sine 180° | identical to COMB90 |

The proposed graph inside the conventional branch is conceptually:

```text
conditioned channel input ────────────────────────────────────────────┐
       └─ delay with bounded trajectory ── minus same-channel input ─ HP ─ × smoothed Amount ─ + ─ output
```

This diagram is an *option*, not the current implementation. The two channel
filter states are separate, so preserving existing stereo bass is a design goal;
it is not a guarantee of identical phase or flat magnitude in the transition
band. No additional public cutoff or mode is proposed.

## Delay-slew control option and unresolved trade-offs

At working rate `fs`, an isolated control clips each channel's change in delay
in **samples per sample** to ±`s`:

```text
desiredL = 3 ms + (6 ms × Depth) × (1 + sin phase)
desiredR = 3 ms + (6 ms × Depth) × (1 + cos phase)  [COMB90]
delay[n] = delay[n−1] + clamp(desired[n] − delay[n−1], −1000s/fs, +1000s/fs) ms
source-time step = 1 − (delay[n] − delay[n−1]) × fs/1000
```

In exact arithmetic, finite initialized states give `source-time step ≥ 1−s`
and the clamped path stays within the convex hull of valid targets. This is a
mathematical model only, not a proof of the plugin, reset or all host paths.
Independent per-channel clamping can disturb the intended stereo phase and
cannot by itself bound derivative jumps at clamp entry/exit.

The provisional `s=.04` control passed 960 model scenarios without a reversed
read and kept a ≥0.96 source-time step. However, at Rate 5 Hz / Depth 100%,
it failed to follow the 3–15 ms intended trajectory: the observed minimum was
about 7.32 ms and maximum tracking error 8.27 ms. A looser `s=.2` followed the
steady 5 Hz target but permitted approximately −386/+316 cents during the
simulated automation matrix. Neither number is proposed as a production limit.
A viable design must specify the rate/depth trade-off, positive margin,
transition smoothness, simultaneous automation, sample-rate changes and a
finite-state response; then demonstrate them on an actual implementation.

For Amount zero the existing fast path still writes input history and advances
phase/depth while skipping wet reads. A continuously warm difference filter
needs the wet read and filter state to advance even at zero; a cold/reset filter
can differ on re-entry. The retained host-plus-offline experiment measured
nonzero warm/cold and pre/post-Amount differences, so selecting either path
requires an explicit transition and CPU decision. Zero output gain alone does
not establish a warm filter or unchanged re-engagement.

## Filter location and oversampling decision

First-order 80, 100 and 120 Hz filters are useful comparison seeds, not selected
constants. In the sampled model, first-order 100 Hz reduces the 60 Hz loss at
one setting but can still produce deep loss or a boost at other Amount/Depth/
frequency combinations. With the actual unmodified 8 ms full-wet VST3 followed
by the external filter, 100% Amount / 0% Depth / 100 Hz produces about −8.52 dB
stereo power versus approximately 0 dB unfiltered; 150 Hz rises about 2.29 dB.
This is a hybrid measurement, not an internally modified plugin. A second-order
filter changes group delay and can boost the transition band; it is not
automatically superior. K-weighted Side/Mid
matching fails for some bass cases within Amount 0–100%.

The user asks that oversampling ownership remain intact. Accepted
[ADR-0003](../../docs/architecture/design-decisions/ADR-0003-oversampling-strategy.md)
says the oversampling wrap encloses Drive and Chorus/Dimensional while linear
stages stay outside. A new linear HP inside Chorus would execute at the
working rate; whether it is an integral part of the modulator or a conflicting
linear stage is **not resolved here**. Putting it outside the wrap instead
changes placement and needs dry/wet phase, latency and transition analysis.
Both paths require human review before any actual-plugin implementation.

## Required review decisions

1. Can the **specific nonshipping** DYN90/LF90/COMB90/COMB180 experiments be
   implemented and auditioned without violating the current compatibility
   policy, and if so what controlled host/session boundary makes that true?
   If not, identify the policy-compliant prerequisites. This question is not
   a request to amend policy or to authorize a migration.
2. Review the proposed filter node's graph placement and its relationship to
   Accepted ADR-0003, dry alignment and the existing Mid-policy discrepancy.
3. Review the zero-Depth semantic change and total delay-slew strategy, including
   what happens at Amount-zero idle, re-engagement, reset, snap, Rate automation
   and oversampling changes. Select no production values until measured and heard.
4. Specify what work the human reviewer authorizes next. Any production route
   remains separately blocked on audible compatibility, session/preset and A/B
   behavior, the full Release Compatibility Checklist, complete platform
   validation and owner Level 5 acceptance.

## Minimum follow-up after a compliant experimental path is approved

Implement isolated Chorus-only candidates with separate filter state and no
Dimensional mutation. Preserve 8 ms 90° control, compile all candidates with
identical toolchain/JUCE settings, and run actual hosted low-frequency stereo,
mono, impulse, automation, CPU/allocations, latency and reset checks. Include
same-toolchain Haas, Velvet and four Dimensional mode controls. Retain
unchanged Amount-zero and Mix-zero tests, finite/denormal tests, state/preset
fixtures and all applicable sanitizer and pluginval gates. Prepare real
macOS AU/VST3 experimental builds through existing CI if permitted. Report
unmet checks; no result here pre-approves them.
