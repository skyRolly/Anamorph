> **Owner decision, 2026-12-04:** The owner approved the single LRV2-G50
> research implementation, precise state/OS/guard behavior and scoped policy
> amendments in Accepted ADR-0079. The prior proposal text below is preserved
> as the historical review packet. Its alternatives and provisional language do
> not widen the approved scope. Pre-install gates and Level 5 remain pending.

# Proposed nonshipping Reference-inspired Chorus candidate — human review packet

**Status: Proposed; no plugin implementation authorized or built.** This packet
is a concrete research scope, not an accepted ADR, production compatibility
exception, final voicing, merge/release decision or Level 5 acceptance. The
reviewer must have DSP/audio context. The owner may supply that review, but
the calculations below are not independent human review.

## Requested bounded decision

Approve or revise a **single** conventional-Chorus research candidate, called
`LRV2-G50` below, using the source, mapping, guarded control and pre-install
checks specified here. The requested research-only ADR-0078 amendment must
explicitly extend its four-candidate scope to this topology and, if approved,
the requested public branch, Draft PR and **marked loose-file** Actions
artifacts in the existing `skyRolly/Anamorph` repository. Approve the narrowly
scoped research-only ADR-0003/DSP Policy deviation for the internal wet FIR
at the existing Chorus working rate. These are proposed review actions, not
enacted policy changes. Existing production rules and the four compatibility
exception conditions stay binding. No installer, release, tag, auto-merge,
production merge, migration, identity change or Level 5 acceptance is included.

The [exact proposed research-only amendment text](PROPOSED_POLICY_TEXT.md)
is reviewable but is not enacted. The lowest-friction review is one decision covering the exact candidate,
the provisional oversampling control described below, boundary semantics,
artifact/public-hosting scope and mandatory gates. If the reviewer declines
an OS strategy or the `0.5` research guard, that part remains blocked; a
candidate must not be installed with required OS or safety checks missing.
No Side-only injection, bass-specific filter, crossfeed, extra LFO voice or
additional unreviewed variant is included.

## Scope and measured reference

- Source baseline: immutable 8 ms experimental Chorus
  `4f1b15cd683561e8a76e58191abe8a46c080441e` as a reference; production
  14 ms and PRs #251–#253 remain untouched. The experimental candidate must
  branch independently. #254/#255 remain closed and their branches retained.
- Reference topology: independent channel delays, complementary triangle
  targets, one-pole LFO-control state, cubic Lagrange delay reads, symmetric
  three-point wet filter and linear dry/wet blend. The model reproduces the
  supplied recordings within the documented residuals; it does not identify
  Apple's proprietary source or guarantee every unmeasured condition.
- The reference data and code are described in the
  [system-identification worklog](../CHORUS_REFERENCE_V1_V2_INVESTIGATION.md).
  The capture-origin rule is **not** an internal 2048-frame block or an
  input-triggered reset. New-runtime phase starts at zero on a true reset;
  host scheduling/initialization differences remain an audition variable.

## OS-Off candidate definition

At host rate `Fs`, set `I = chorusDepth` (0–1), `f = chorusRate` (existing
0.05–5 Hz), and `A =` the existing smoothed Chorus Amount. Existing IDs,
ranges, defaults, public state, plugin identity and global Mix remain intact.
`I = 0` yields zero excursion after the internal state settles, rather than
today's residual ±1 ms: this is an intentional research-only Depth semantic
change. A Depth transition to zero decays through the described state/guard;
the external reference transition has not been measured. A true zero Rate is outside the
existing public range and is an offline reference case only. At settled Amount, Chorus
uses `(1 − A)*input + A*wet`; global Mix and its dry reconstruction remain
separate. The owner's sample-rate formula is tested at 44.1/48/96 kHz; its
behavior at 192 kHz is a candidate extrapolation, not an external reference measurement.

For `B = floor(100 * Fs / 44100) + 2` and
`R = 1000 * Fs / 44100 * I`, use double-precision normalized phase `p`,
`T = 1 − abs(2*fract(p) − 1)`, targets `L = R*T` and `Rch = R*(1−T)`.
At sample `n`, use delay `B + q[n−1]`, then calculate the reference state
`s[n] = .999*s[n−1] + .001*target[n]`. A separate read state applies the
illustrative, reviewable guard

```text
q[n] = q[n−1] + clamp(s[n] − q[n−1], −0.5, +0.5)
```

in delay samples per processed sample. Reset sets phase, both `s` and `q`,
and filter history to zero. Each channel owns its own delay and states. The
`0.5` guard is a **research seed**, not an owner-approved production limit or
proof of musical automation quality. It guarantees source-time increments
in `[0.5, 1.5]` while the base is fixed, equivalent to a large instantaneous
pitch range of −1200 to +702 cents. Listening and automation tests are still
mandatory. The raw V2 state can stall or reverse source time on initialization:
at 96 kHz / 50% its first complementary-delay step is ~1.088 samples. Directly
clipping the one-pole state damaged 44.1 kHz M07/M10 fidelity. In contrast,
the separate-read-state prototype preserved the selected C/D impulse and six
continuous outputs for the measured settings exactly while bounding modeled source steps; that
observation does not cover every signal, automation phase or host boundary.
In an abrupt-automation offline stress test the guarded and unguarded outputs
differed by up to ~0.20 on a 0.1-amplitude tone; the diagnostic also hard-steps
Amount, unlike the existing smoother. The seed is therefore a concrete safety
trade-off to audition and review, not a demonstrated transparent automation fix.
See [guarded-control-results.json](guarded-control-results.json).

Keep the existing Amount-zero fixpoint output identity. While Amount is parked,
advance input delay history, phase, reference state, guarded read state and
any required wet history so re-engagement is warm. `snapToTargets()` still
lands the stored wet/parameter targets without silently replacing the LFO's
zero-reset state by a guessed steady state. Specify and test the resulting
experimental recall/snap semantics; no claim of old-session audible identity.
Do not change shared Dimensional state or its zero-Amount trajectory.

## Causal centered wet filter

Let `w[n]` be cubic-Lagrange reading of already written audio at `n − d[n]`.
The desired offline equivalent is
`v[n] = .125*w[n−1] + .75*w[n] + .125*w[n+1]`. At sample `n`, `q[n]`
is known after updating target/state at `n`, so the next delay is
`d[n+1] = B + q[n]`. Evaluate `w[n+1]` using that known delay and cached
history; keep the actual `w[n−1]` in bounded preallocated state.

For cubic nodes `j ∈ {−1,0,1,2}`, the latest possible input tap is
`floor(n+1−d[n+1])+2`, which is at most `n` when `d[n+1] >= 3`.
Measured/candidate bases are far larger. The [offline causal probe](causal_probe.py)
matches the centered filter sample-for-sample for fixed base and continuous
state, including Rate/Depth steps; a trailing FIR mutation fails. It is **not**
a proof across an unforeseen reset, sample-rate or OS change at `n+1`: output
already emitted at `n` cannot use an unknown future reset. Flush/reseed or
transition crossfading must be designed and explicitly tested; no hidden sample
of host latency or PDC change may be introduced.

## Oversampling review option

OS Off is the primary reference comparison. The following bounded research
option preserves the existing oversampled Chorus region but is **not** claimed
exactly equivalent to external reference when OS is enabled:

1. For factor `k ∈ {1,2,4,8}`, keep host-rate rounding `Bhost` above and
   use `Bwork = k * Bhost`, `Rwork = k * Rhost` at `Fswork = k * Fs`.
2. Advance phase at `f/Fswork`, use
   `alpha_work = 1 − (1 − .001)^(1/k)`, and update a working-sample state.
   For a constant target, `k` steps reproduce one host-rate `.001` pole; a
   continuously moving target or parameter transition is **not** proven
   equivalent. Keep the same `±0.5` working-samples-per-working-sample read
   guard. Compute coefficients outside the sample loop.
3. The host-rate-equivalent three-point time separation is `k` working
   samples: `.125*w[m−k] + .75*w[m] + .125*w[m+k]`. Computing the future
   term may require up to `k` target/state predictions using the most recent
   Rate/Depth snapshot. Future automation is unknowable at a host boundary,
   so such prediction has a defined transient mismatch; measure and review it.
   Predicting a future reset is impossible. The reference has not established
   how external reference itself behaves under Anamorph's oversampling.
4. Allocate all delay/wet-history/prediction storage in `prepare()`. With
   maximum Depth, `Bhost + Rhost < .025 * Fs + 2` for the specified host
   range; the existing buffer targets ~30 ms plus headroom before rounding.
   Check the exact prepared ring size, cubic neighbors, `±k` history and
   transition states on every supported combination; this inequality alone
   is not a memory-safety proof. Bound the `k <= 8` prediction cost and measure
   it, including Amount-zero idle.

An alternative is host-rate control with an explicitly defined hold or
interpolation at working rate. Both options require capture-based comparison,
parameter-boundary analysis and the named linear-stage Architecture Review.
The accepted oversampling engagement, filters, host PDC, dry reconstruction
and transitions are not silently changed.

## State, safety, validation and containment

Use per-voice state so the new Chorus branch cannot modify the shared
Dimensional oscillator, smoothing or interpolation. Keep buffers and immutable
coefficient data preallocated. No audio-thread allocations, locks, blocking,
I/O or unbounded work. Define finite-state recovery, denormal handling,
prepare/reset/snap, simultaneous automation, Algorithm/OS transitions and
Amount-zero warm history before installation. The existing Mid-preservation
policy discrepancy remains open and requires explicit human review; this
candidate's conventional feedforward output does not silently resolve it.

Required independent gates for the actual candidate include:

1. Per-sample OS-Off model-versus-plugin tests on M/S/V, controlled origin,
   full waveform and stereo-matrix captures, plus held-out material and
   known-error mutations. Use baseline-derived research targets, not an
   invented acceptance threshold. Validate external reference residuals separately from
   plugin-vs-model errors.
2. Source-time and interpolation/ring bounds, simultaneous Amount/Rate/Depth
   automation, finite-state recovery, denormals, reset, snap, voice switching,
   Amount-zero history/re-engagement, global Mix-zero/default identity,
   sample-rate and all OS transitions. Check ±k prediction boundaries.
3. Same-toolchain, same-state bitwise controls for Haas, Velvet and all four
   Dimensional modes. DSP/state suites, allocation checks, RTSan, ASan/UBSan,
   TSan, applicable Valgrind and pluginval gates, plus native macOS AU/VST3
   validation. Do not infer these results from earlier PRs.
4. Exact source/commit, compiler/JUCE, host, format and SHA-256 provenance.
   Produce only distinctly named, clearly nonshipping loose-file archives;
   no production-named installer. Preserve plugin identity, use one candidate
   per scan path and disposable sessions, and verify restoration of the
   original plugin. A failed or missing pre-install gate blocks installation.

The candidate targets owner DAW comparison with ordinary external reference Chorus. No
numerical residual, proxy, review or experimental audition authorizes production
integration or establishes final musical acceptance.
