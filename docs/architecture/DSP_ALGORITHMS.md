# DSP_ALGORITHMS.md

The shared Multiband Enable kernel widens its arithmetic only when the
interior float difference overflows with finite operands. The Dry
reconstruction and downstream Mix issues have their own recovery owner
in ADR-0074. See ADR-0009 HD-08.

Dimensional uses a double carried phase and seeds its quadrature
oscillator from that phase at each block boundary. The same double
increment drives phase and oscillator rotation at the working rate.
Amount-zero parking advances the same clock. The timing correction
keeps the four mode constants and the independent conventional Chorus
control state. See ADR-0082.

The deferred LR4 diagnostic executes the JUCE-equivalent float recurrence
for split and dedicated allpass processing. If tentative results are
non-finite despite finite input and prior state, a double retry checks the
representability of the output and every consumed next-state value. An
invalid or unrepresentable lane recovers locally. The diagnostic Dry owner
retains a finite current output if only its recursive continuation is lost.
It replaces unusable reconstruction or an overflowing fade blend with
same-index clean Dry before aligned history. Production continues to use
the approved float LR4 implementation. See ADR-0009 HD-07 and HD-37.

Mathematical/implementation reference for each DSP module. Interfaces are in
`API_REFERENCE.md`; chain order in `SIGNAL_FLOW.md`; invariants enforced in
`docs/policies/DSP_POLICY.md`. All entries Verified against the cited source.

## MidSide — `src/dsp/MidSide.h`

Power-preserving MS matrix, `k = 1/√2 ≈ 0.70710678` in both directions.
- `encode`: `M = (L+R)·k`, `S = (L−R)·k` (`:23`).
- `decode`: `L = (M+S)·k`, `R = (M−S)·k` (`:29`).
- `applyWidth(L,R,width)`: `mid=(L+R)/2`, `side=(L−R)/2·width`, `L=mid+side`, `R=mid−side` (`:42`).

Invariant: encode→decode is gain/phase exact; mono compatibility by construction
(`L+R = 2·Mid`, independent of side gain). width 1 = identity, 0 = mono, >1 = wide.

## Drive — `src/dsp/AnamorphEngine.cpp`

The peak-preserving tanh shaper blends from the input over the first 2 dB of
Drive. At exact blend 1, finite input and saturation select the saturation
bits directly; all other blend values and invalid operands retain the previous
float expression. This avoids endpoint cancellation while preserving the
existing non-finite self-heal. Gain and blend clocks, Drive placement and
oversampling scope are unchanged. See the N2-07 implementation note in
ADR-0003 and the actual-engine Drive endpoint regression.

## HaasProcessor — `src/dsp/HaasProcessor.{h,cpp}`

Precedence (Haas) widening: a single fractional delay line per channel (power-of-two circular
buffer, linear-interpolated read, `.cpp:45-54`). The delayed side is dry/wet blended:
`right[n] += amount·(delayed − right[n])` (`.cpp:62`). Both delay length and wet amount are
one-pole smoothed (`smooth=0.0005`, `aSmooth=0.001`). Linear → stays **outside** oversampling.
Invariant: `amount 0 = identity`. Buffer sized for ~40 ms (covers the 35 ms max). `reset()` also
reseeds a **non-finite** wet glide to 0 (parked identity) and leaves a finite one alone: a NaN
`amount` target makes the glide NaN for good, and the engine's NaN self-heal needs it gone
(ADR-0009, Implementation note 2026-09-22; State test 123).

## VelvetNoise — `src/dsp/VelvetNoise.{h,cpp}`

Mono→stereo / widening by synthesising a decorrelated **Side** from the **Mid** via a sparse
velvet-noise FIR (≤64 taps). Tap positions/signs are generated **once** in `prepare` with
`std::mt19937` over a grid (`cell = decorrSamps/maxTaps`, skip tap 0, random ±1 sign,
`.cpp:24-34`). `density` sets a continuous active-tap count with per-tap fade-in, normalised by
`1/√(Σweight²)`. Per sample: `decorr = Σ w·sign·midHist[...]` (the fixed ±1 sign is pre-folded
into the stored weight — ALG-4, Wave 2, bit-identical), then `Side' = Side + decorr`
(`.cpp:243-251`). With the density glide settled and no stop fade in flight, the gather runs
tap-outer over a linear image of the history (H5, Wave 2): one contiguous unit-stride run per
tap into a per-sample accumulator that keeps the original ascending-tap summation order —
bit-identical output, streaming instead of 64 random-index reads per sample (`.cpp:104-185`).
The density-glide, stop-fade and parked paths keep the original per-sample loop verbatim. A presence follower + fixed-time gate fades the tail; a play→stop edge applies
a ~4 ms zero-slope smoothstep tail-kill then flushes history. Mid is untouched → `L+R = 2·Mid`.
Invariant: `amount 0 = identity`. `reset()` reseeds a non-finite wet glide to 0, as `HaasProcessor`
does and for the same reason (ADR-0009, Implementation note 2026-09-22). A non-finite **density**
target is ignored (`setDensity` keeps the last finite one): the density glide cannot leave NaN,
`reset()` does not reseed it, and the output stays finite, so the self-heal never fires — it froze
the density until a re-prepare (ADR-0009, Implementation note 2026-09-24; Test 64, State test 128).
The density it holds (`getTargetDensity`) is the one the Level-Match comparisons read for a non-finite
Density (ADR-0007, Note of 2026-09-26, the non-finite Velvet Density; Test 74, State test 138). It is the
target, not the glide's current value: the glide stalls 2e-5 short of a target in [0.5, 1) and does not run
under another algorithm (Test 74 (5), State test 138 (H)).

## ChorusEngine — `src/dsp/ChorusEngine.{h,cpp}`

**Conventional Chorus, owner-approved LRV2-G50 candidate:** independent channel delay
lines use complementary triangle targets, double phase and a one-pole reference
state. A separate read state limits delay movement to ±0.5 working samples per
working sample. OS-Off base and range are `floor(100*Fs/44100)+2` and
`1000*Fs/44100*Depth` samples respectively; cubic Lagrange reads feed a
centered `[0.125, 0.75, 0.125]` wet operation. The current wet blend is the
linear `in*(1−wet) + tap*wet`. The bounded future term reads already available
history using a local control forecast. At the existing Amount-zero fixpoint,
the current wet samples, delay lines and live control continue to advance for
warm re-engagement; unused future reads, forecast ticks and FIR sums are skipped.
The owner approved the sound and bounded production architecture; final
validation and owner-only merge remain open.
[Research ADR-0079](design-decisions/ADR-0079-reference-inspired-chorus-research.md) · [Production ADR-0080](design-decisions/ADR-0080-chorus-production-compatibility-proposal.md)

**Dimensional:** the original sine/cosine quadrature recurrence and linear
fractional-delay reads remain in this path. Two anti-phase taps per channel
(`d1 = base+depth·sin`, `d2 = base−depth·sin`) are averaged at 0.5 each;
four voicings are selected via `setDimMode`. The double-precision carriage
and the recurrence use the same increment. The recurrence re-seeds at each
block. Existing Dimensional settings may render differently within the
clock correction approved by [ADR-0082](design-decisions/ADR-0082-dimensional-lfo-clock.md).
Conventional Chorus retains its independent control state.

`currentWet` and the retained Dimensional depth trajectory are one-pole smoothed (~10 ms).
The new Chorus reference/read states follow the separate rules above. Buffers sized for the **max** OS rate
so an OS-factor change never reallocates. Modulation stage → runs **inside** oversampling.
Invariant: `amount 0 = identity` for both voices.

## MonoMaker — `src/dsp/MonoMaker.{h,cpp}`

Phase-coherent low-frequency mono via a 4th-order Linkwitz-Riley crossover
(`LR4Xover` — the local flat-state clone with bit-identical arithmetic to the
`juce::dsp::LinkwitzRileyFilter` it replaced, Wave 2 / H6; LP/HP split, LP+HP = allpass).
Sums the low bands to mono (`monoLow = (lowL+lowR)/2`), recombines `L = highL + monoLow`
(`src/dsp/lr4_production/MonoMaker.cpp:51-53`).
Cutoff glided per sample (`glideCoeff = exp2(8/sr)`, ~8 oct/s) to avoid pitch wobble.
Nyquist-safe clamp `[20, max(1000, 0.45·sr)]` — for finite values: the clamp passes NaN, the
glide ignores a NaN target, and `snapToTargets()` (every `prepare()`) keeps the current cutoff,
re-clamped for the new rate, instead of copying it (ADR-0009, Implementation note 2026-09-24;
Test 64). On prepare, both profiles apply the same bounds to a stored finite target before
snapping. A later rate increase keeps the clamped target until a new request arrives
(ADR-0009, Mono Maker retained cutoff on re-prepare). Applied **post-Mix, in place** (0.8.0).

## Dry/Wet Mix endpoint

At exact Mix=1, when both selected dry and Wet operands are finite, the Mix
stage selects Wet directly. This avoids cancellation from subtracting and
re-adding the dry signal. For other amounts, `blendDryWetSample` uses the
historical float expression when the difference is representable. If finite
opposing operands overflow the float difference, it selects the exact endpoint
at weights zero and one and computes the interior blend in double precision.
In the N2-05 candidate, Wet output and the Multiband states that can still be
consumed are checked before Mix. A contained Wet fault rejects the Measure
interval, including when the Wet sample is finite and subsequent ladder
state is invalid. At Mix zero, valid clean Dry is selected exactly.
Non-finite samples that reach final output still trigger structural recovery.
The phase-matched Dry history, Level Match reference, Mix clock and H4
full-Wet gate keep their existing ownership.
When H4 selects exact Wet, the recursive aligned-Dry bank and its delay
history continue. The measurement still uses the clean Dry ring. An
invalid reconstruction uses clean Dry at its matching delay position.
The affected Dry lane rejoins its repaired bank over the existing
12 ms transition duration. See ADR-0074.

## MultibandWidth — `src/dsp/MultibandWidth.{h,cpp}`

1–4 phase-coherent bands from a cascade of LR lowpass crossovers (`x1,x2,x3`): peel one low
band per crossover, the remainder feeds the next, final remainder = top band. Each band widened
via `applyWidth` (MS side-gain), summed with **inter-band allpass phase compensation** →
allpass-flat reconstruction. A naive serial split-and-sum is flat only for a single crossover
(LR4 LP+HP = allpass `A`); with more crossovers the lower bands lack the allpass phase of the
crossovers above them and partially cancel around the crossover region — a magnitude dip that
deepens as splits approach each other (measured −17.75 dB at three close splits). The fix runs
the running low-sum through each higher split's allpass (`ax[i]` = LR4 lo+hi) before adding the
next band, so the sum telescopes to `A1·A2·A3` (flat); only `bands−2` extra allpasses are needed
(0 for 1–2 bands, 1 for 3, 2 for 4) and they add **zero integer latency**. A **parallel dry bank**
(`dx[]` + `dax[]`) reconstructs the dry at unit width with the identical compensation, sharing the
wet's exact per-bank cutoffs → phase-matched `A(dry)` for the dry/wet Mix. 1-band fast path skips
crossovers. **Cutoff changes (0.8.10 final — each round measured against the
pure-sine protocol: instantaneous frequency of the fundamental, spurs, envelope, at drag speeds
1–24 oct/s).** A swept IIR crossover is inherently a phase modulator: its allpass phase at any
fixed frequency rotates up to 2π per crossover crossing, i.e. a frequency shift of `0.312·R` Hz
at sweep rate `R` oct/s — no smoothing shape removes that. The rejected designs redistributed
the artifact: the pre-0.8.10 **~8 oct/s rate cap** detuned ~2.5 Hz (+31 cents at a 150 Hz
crossing); **chained ~12 ms bank crossfades** were AM/PM at the fade cadence (spurs −25…−28
dBc around a pure tone); a **one-pole tracker (τ≈15 ms)** FM'd at the full drag rate (~50 cents
measured at the crossing of a fast drag); a **~1.25 oct/s "inaudibility" cap + 0.25 s release
consolidation** converged in bounded time but lagged every fast drag audibly and jumped after
release — rejected as a UX regression (interaction latency); a **flat ~4 oct/s cap** fixed the
flick case but pinned every normal drag (the display is ~90 px/octave, so ordinary 400–2000 px/s
gestures are 4–22 oct/s) whole octaves behind the mouse — the 0.8.10 slow-drag regression.
Final (ADR-0015, slow-drag fix): *continuous movement* is a **slew-limited smoother** — per
sample each cutoff moves by its ~20 ms one-pole demand toward the target, clamped to a
**frequency-proportional cap `R(f) = 4·max(1, f/300 Hz)` oct/s**. The shift at sweep rate R is a
constant `0.312·R` Hz wherever the crossing sits, so the flat cap's entire budget protected low
crossings and only added lag at high ones; the scaled cap holds the shift at **0.42 % of the
crossing (~7 cents) above 300 Hz** and ≤ 1.25 Hz below (**~14 cents measured at a 150 Hz
crossing** — unchanged; spurs at the −41 dBc analysis floor; the one-pole leg de-staircases the
60 Hz UI cadence and tapers arrivals — a bare rate-clamp landing measured −24 dBc of splatter).
Drags track 1:1 up to the cap (13.3 oct/s at 1 kHz, 160 at 12 kHz); a normal 600 px/s drag
converges 0.01 s after release and even a full-panel flick lands in ~0.5 s of continuous motion;
no timers, no deferred catch-up. *Discrete jumps* (the TARGET stepping >
1.5 oct between consecutive blocks — automation steps/snaps, unreachable by dragging)
crossfade to the second, state-copied bank over ~12 ms: one bounded event (−18 dBc at a
4-octave step); a step arriving mid-fade re-fires to the latest target when the fade lands.
Regression: Test 29 (worst 100 ms chunk < 18 cents through drags, crawls and the tone crossing;
max spur < −31 dBc; released flicks land by plain gliding well under a second; a normal-speed
drag's band edge arrives with the gesture on both paths — the flat-cap follower fails; discrete
jumps land via the fade, click-free). Widths one-pole smoothed (~20 ms), shared by both banks.
- **Crossover safety**: Nyquist clamp `[20, 0.45·sr]` applied **before** ordering, then the
  1.1× separation ordering re-clamped **top-down** so separation can never push a cutoff past
  Nyquist (the 0.8.2 "+600 dB" fix). `.cpp:55-71`.
- Invariants: per-band `L+R = 2·Mid` (mono compatible); **solo-agnostic** (always sums every
  active band).

## Oversampling latency stand-in — `osCompDelayBuffer` (`src/dsp/AnamorphEngine.{h,cpp}`)

Not an algorithm: a 2-channel integer ring that occupies the oversampling wrap's place in the chain
whenever a factor is **selected** but the wrap is **skipped** (Drive at 0 with a linear algorithm —
`osActiveFor` false). It delays by exactly the factor's own `latency2/4/8`, so the chain carries the
number `getLatencySamples()` reports whether or not the wrap is running, and the reported PDC stops
moving with Drive and Algorithm (ADR-0034).

- **No arithmetic.** It copies floats, so its output is bit-identical to its input delayed, it
  cannot round differently on another architecture, and it needs no twin-dump scenario.
- **Placement is load-bearing**, not incidental: it sits inside the `else` arm of the wrap, after
  `processNonlinearRegion` and before the linear-algorithm dispatch. Five delay reads downstream
  (clean dry, `A(dry)`, the Level-Match reference, the true-bypass crossfade, the dry-filled duck)
  measure `-lat` from a point ABOVE the wrap, so an element supplying that `lat` anywhere else would
  double-count or under-count against them and comb the Mix.
- **Written on every block, read only when the base-rate path is audible** (ADR-0035). Keeping it
  warm is what makes the wrap ⇄ ring handover continuous: a ring cleared at the handover hands back
  `lat` samples of ZEROS, and those went straight into Haas's and Velvet's delay lines to re-emerge
  12–35 ms later, after the masking fade was over. Write-only costs two vector copies.
- **Flushed with the oversamplers** at the sites that are genuine restarts: `prepare()`, `reset()`,
  the `osPathChanged` branch at a silent duck bottom (now only an oversampling FACTOR change), the
  forced-duck wholesale reset, and the NaN/Inf self-heal — the last because it is a main-path delay
  line written earlier in the same block, so a non-finite sample would otherwise be handed back
  `lat` samples later. It is deliberately NOT flushed at a wrap engage/disengage, which is the
  change ADR-0035 made.
- **Cost**: below the bench's floor. 48 kHz / 128 on the `working` chain with Drive 0 —
  OS Off 153.27 vs 2× 152.31, 4× 159.52, 8× 155.91 ns/sample.

Regression coverage: Test 52 (`testOversamplingLatencyIsFactorOnly`).

## SoloMonitor — `src/dsp/SoloMonitor.{h,cpp}`

POST-EVERYTHING audition: mirrors the Multiband split (same LR crossovers, same slew-limited
R(f)-capped smoother + discrete-jump crossfade for cutoff changes, 0.8.10) and is **called every
block**. Output is a per-band
smoothed crossfade: `passGain` (→1
when nothing soloed) sums the true output; each `bandGain[b]` (`SmoothedValue`, ~12 ms) sums in
band *b* only while soloed. Never changes any effect stage.
Invariant: `mask == 0` → settled `passGain = 1` → **bit-exact** true output. Same Nyquist clamp +
1.1× ordering as MultibandWidth. Click-free by smoothed crossfade — **no output duck** (the
design property the 0.8.7 fix depends on: the call must run every block so the crossfade can
advance whenever any gain is unsettled).
**Settled fast path (0.8.9 / H1):** once nothing is soloed, every gain smoother is fully settled
(`passGain == 1`, all `bandGain == 0`) and no cutoff change is pending, the per-sample work
(6 LR4 `processSample` + 5 smoother ticks) is skipped — the output is provably the input — and
the filter bank goes **cold** (the engine's `mbRunning` warm/cold pattern). Re-entry resets the
filters and snaps the cutoffs to their targets while every band gain is still ~0, so the
charge-up is masked by the same ~12 ms crossfade that always covered an engage. Measured: ~half
of the transparent engine floor.

## LoudnessMatch — `src/dsp/LoudnessMatch.{h,cpp}`

Perceptual Auto-Gain (Kraftur-style Match/Apply). Publishes `matchGainDb = LUFS(dry) − LUFS(wet)`.
- **K-weighting (ITU-R BS.1770)**: stage-1 high-shelf (f0≈1681.97 Hz, ~+4 dB, Q≈0.707) +
  stage-2 RLB high-pass (f0≈38.135 Hz, Q≈0.5), TDF-II biquads (`src/dsp/LoudnessMatch.cpp:16-46`).
  Mean-square loudness integrated with a ~400 ms one-pole; LUFS `= −0.691 + 10·log10(meanSq)`.
- **MEASURE**: one-pole toward `clamp(dLufs − wLufs, ±24)` with adaptive tau (0.06 s if |Δ|>2 dB
  else 0.9 s); on silence it **holds** (no drift) (`src/dsp/LoudnessMatch.cpp:240-266`).
- **PREDICT**: absolute feed-forward `estBoost(drive, mix)` from the tanh-Drive makeup
  `20·log10(g/tanh g)` blended 0..2 dB and Mix-scaled (`src/dsp/LoudnessMatch.cpp:141-162`); floor-only
  pre-duck `displayed = min(displayed, predicted)` only when the estimate **rises**
  (`src/dsp/LoudnessMatch.cpp:198-238`).
- **Two halves, and who clears which** (ADR-0007): the *analysis* (the four K-weighting biquads and
  both integrators) and the *result* (`displayedGainDb`, `prevPredictedGainDb`, the published
  `matchGainDb`). `softReset()` clears the analysis and keeps the result; `reset()` clears both;
  `setDisplayedGainDb (db, measured)` overwrites the result, with the caller's word on whether the value
  is a measurement. The engine re-arms (`softReset`) at a switch bottom
  that changes the signal path, at an A/B restore whose slots differ in anything the measurement
  reads, on every host reset, and on a re-prepare at an unchanged sample rate whose measurement
  inputs did not change and whose result is current (below); it flushes (`reset`, via `prepare`) on
  any other re-prepare. A final-output fault resets the matcher only when
  the Measure inputs or publication are invalid. A downstream fault with a
  valid observation keeps the analysis and result. An A/B switch overwrites the result with the slot's
  remembered gain, which the engine keeps per slot with its provenance (below). The applied gain (`matchGainSmooth`) is the engine's: a kept re-prepare with Level
  Match on starts it on the kept result (quiet audio never fires the silence→audio snap; Test 68), a
  flush starts it at unity.
- **Recovery authority** (ADR-0075): when a structural fault invalidates
  Measure, the engine holds the current finite applied gain. The reset or
  silent predictor publication can update the readout. Only fresh,
  non-silent Measure progress releases the hold into ordinary smoothing.
  A provisional result remains ineligible for a silence-to-audio snap,
  even in later blocks. Apply Gain refuses a recovery-invalidated or
  provisional reading without enqueuing it. The reading and recovery
  authority share one lock-free publication.
- **Currency** (ADR-0007, Amendment of 2026-09-25): `inputsChanged()`, which the engine calls whenever
  it adopts a change to anything the measurement reads (a live edit, a change heard during a duck, a
  duck bottom, a host reset that lands a duck), marks the result as describing the
  previous sound. Each audible block then splits what the published value glides toward: the target
  of the audio heard since the change alone (exact, because the integrators are linear: their energy
  minus the pre-change energy, decayed at their own rate), and everything older. A block counts only
  while the input heard since the change is above the silence gate and at least half of the dry
  integrator: pre-change audio still in the pipeline, such as a wet tail after the input stopped, is no
  measurement. `isResultCurrent()`
  is true again once those post-change measurements make up at least half of the published value and
  it is within 0.1 dB of their glide-weighted mean (`src/dsp/LoudnessMatch.cpp:270-326`). A flush clears
  the question; `softReset()` keeps it. `prepare()` keeps a result only while it is current. None of
  this changes what is published.
- **Measured** (ADR-0007, Amendment of 2026-09-25, A/B provenance): `isResultMeasured()` is stricter and
  implies current — the same confirmation has vouched for the published value itself. A flush is current
  but not measured (0 dB, then the predict floor, are no measurement), and neither is a measured value the
  predict floor lowers; each becomes measured when the measure confirms it (the bookkeeping above runs
  until then). An A/B slot records, when it is left, the published value, whether it is MEASURED (not
  merely current: a flush's value is right only in the flush's own context), and the state and sample
  rate it was measured for; the record is taken and restored on the audio thread, so only two slot
  indices cross from the message thread. The restore at the switch's silent bottom adopts the value and
  makes it measured only if it was measured, at this rate, for the measurement inputs it is restored into
  (`measurementInputsDiffer`; each side with the Velvet Density it plays, a non-finite one being the one the
  Velvet holds — ADR-0007, Note of 2026-09-26, the non-finite Velvet Density); otherwise the result is not
  current and the measure confirms it from there. The engine-API `injectMatchGainDb` is caller-asserted measured. None of this changes what is
  published or applied.
- **The post-change evidence** (ADR-0007, A/B provenance, revision of 2026-09-26): while the result is not
  measured, the counted post-change measurements are also summed with the slow glide's weight
  (`LoudnessMatch::Evidence`; a share of 0.5 after 0.62 s of counted audio), reset with the post-change
  share. A slot left not measured records it; restored at the same rate for the same measurement inputs,
  evidence of share ≥ 0.5 publishes its mean, measured (`restoreUnmeasured`), and less is carried to the
  next visit with the value restored not current. This one path changes what a restore publishes: the
  mean in place of the recorded value.
- Invariants: predict only ever lowers gain; absolute (non-accumulating) → cannot ratchet;
  measure freezes on silence; both clamped ±24 dB; IIR → essentially zero latency.

## CorrelationMeter — `src/dsp/Correlation.h`

Two parallel one-pole smoothers (fast 120 ms / slow 600 ms) of `l·r`, `l·l`, `r·r`. Pearson
correlation `c = lr/√(ll·rr)` clamped ±1; also publishes L/R balance and fast energy. Silent/idle
reads 0 (decorrelated), not +1. Audio writes `publish()`, GUI reads via relaxed atomics. `reset()`
publishes too — that idle state, `energy` 0 — so the GUI's glide to centre starts at a reset
without waiting for a block that a stopped host never sends (ADR-0007, Correction 2026-09-22).

**Two separate non-finite contracts, and they must not be confused.** `publish()`'s `sanitize()`
flushes any accumulator that has gone non-finite back to 0 — the recovery for a genuinely
non-finite INPUT sample (ADR-0009 bullet 3, ER-DSP-04, Test 45). It says nothing about the
denominator, because the denominator is computed after it: `ll · rr` is a **float** multiply of two
mean-square values, so two finite accumulators above √FLT_MAX ≈ 1.844e19 produce +Inf, and
`lr / +Inf` is 0. The damage was silent — a **perfectly correlated** mono signal published 0.0,
"fully decorrelated", and its anti-phase twin −0.0 instead of −1 — and it needed no non-finite
input at all: finite samples above ≈ 4.295e9 are enough, which the engine passes through because
its NaN/Inf self-heal is explicitly not a level limiter and this tap sees the monitored output.
`correlation()` now detects that one overflow and recomputes only the denominator in double, where
the product of two finite floats is exact (48 significand bits into 53) and at most ~1.16e77. The
ordinary range is **bit-for-bit unchanged** — the float expression is untouched and the double path
is unreachable unless `ll · rr` is already +Inf (ER-DSP-10, Test 50).

**A third contract, and a different operation: the BALANCE's sum** (ER-DSP-11, Test 51). Fixing the
phase denominator did nothing for this one, because `publish()`'s L/R balance divides by
`ll + rr` — a float **add**, not a product. Two finite mean-square values leave float once their sum
passes `FLT_MAX`: from steady input above **1.30438174e19** for equal channels, and anywhere an
unequal pair sums past it, up to the **1.84467435e19** at which the per-sample square would itself
stop being finite. The numerator `rr − ll` never overflows — it lies in `[−ll, rr]` for non-negative
operands — so it stayed finite and carried the whole imbalance, `+Inf` sailed past the same 1e-12
small-signal guard, and `finite / +Inf` is a well-formed **0**: the meter published **perfectly
centred for a badly lopsided pair**. Measured at l = 1.8e19, r = 1.0e19 — `llSlow` 3.23707947e38,
`rrSlow` 9.98539635e37, numerator −2.23853994e38, sum +Inf (4.2356191e38 in double) — published
balance **−0.0** against a true **−0.5285**. The sum alone is redone in double on that overflow;
a pair whose sum stays under `FLT_MAX` is untouched and always read correctly, which is why the more
lopsided 1.8e19/0.2e19 (sum 3.277e38) was right before the fix and is unchanged by it.

The three contracts are independent, and so are their regression tests: **Test 45** owns the
poisoned accumulator, **Test 50** the phase denominator, **Test 51** the balance sum. The published
`energy` (`llFast + rrFast`) can also reach +Inf in this regime and is deliberately left alone —
traced to its only consumer, a `< 6e-9` silence predicate in `gui/CorrelationMeter.cpp`, which
`+Inf` answers correctly as "not silent". Evidence [Verified]: src/dsp/Correlation.h:141-191.

## LevelMeters — `src/dsp/LevelMeters.h`

Per channel: dim **peak** envelope (instant attack, ~300 ms release), bright **RMS** body
(~160/130 ms), rate-limited RMS number (fast rise, 1.2 s hold, 8 dB/s fall), peak-hold bar tick
(1 s hold then ~100 ms fall), clip latches at 0 dBFS. **NaN self-heal**: per-sample finite clamp
+ `sanitize()` flush so a non-finite burst can never latch an envelope at NaN (0.8.2 Issue 8).
The RMS envelopes are also sanitized before publication. A finite sample can
overflow its float square, and an infinite RMS target would persist in the held
numeric readout. The meter latches a positive RMS overflow before clearing
the numeric envelope. Test 19 checks finite publication, peak and RMS clip
feedback, reset and continued independent readings from the other channel.
Held peak never falls until clicked/replay. Two resets, both publishing at once: `reset()` (a
re-prepare) clears the whole meter; `resetLive()` (a host reset) clears only the live display —
the envelopes, the bar tick, the RMS number and their holds — and keeps the held peak and both
clip latches (ADR-0007, Correction 2026-09-22; State test 122).

## ScopeBuffer — `src/dsp/ScopeBuffer.h`

Lock-free SPSC stereo ring, fixed `capacity = 1<<14` (16384) frames, power-of-two mask wrap.
`push` (audio) writes then `write.store(release)`; `readLatest` (GUI) `write.load(acquire)` then
copies the most-recent N oldest-first. No reader index — a fast producer may overwrite mid-read
(acceptable tearing for a decimated scope view).


## True-bypass endpoint arithmetic (D-01)

The existing final `bypassBlend` stage selects the raw delay sample at coefficient
one and leaves the processed sample untouched at coefficient zero. Interior
coefficients retain every finite result of `processed + b * (raw - processed)`;
only a non-finite float result is recomputed in double (R-01 below). The existing
10 ms linear smoother is unchanged. Evaluating that expression at one lost raw bits when the processed
signal differed in magnitude; Test 76 uses non-neutral processing and bit comparisons
to discriminate the correction. Processing and analysis still run while bypassed;
no delay, stage, parameter or latency changes. The non-finite raw-readback correction
(T-01 / historical ER-DSP-04) and extreme finite scratch clear (D-02) are separate.

## Raw bypass readback validity (T-01)

Within the existing raw-capture stage, every delay read into `bypassDryScratch`
copies finite samples unchanged and substitutes zero for NaN/Inf. This protects
both the final bypass blend and forced-duck fill, including raw history recorded
with bypass off. Input conditioning, the processed-output self-heal and its reset
ordering are unchanged. Test 59's `testNonFiniteBypassBoundary` extension covers
routing-discarded poison separately from poison reaching processed DSP. D-02's
independent self-heal correction below preserves valid raw scratch and history.

## Raw bypass retention during wet self-heal (D-02)

A finite input near `1e38` at +24 dB Output Gain can overflow processed output.
The existing self-heal replaces non-finite processed samples with zero and resets
its stateful wet nodes, aligned dry ring and OS compensation ring. N2-04 now
preserves finite conditioned dry history while sanitizing invalid slots. D-02
retains the independent raw bypass ring and current scratch: T-01 validates every consuming
read before either scratch consumer, including reads of poison retained in history.
An inactive scratch has no consumer and is refilled before use. Clearing it muted
valid raw audio for a whole block; clearing only the ring also lost later delayed
samples. Prepare and explicit reset still clear raw history as before.

`testSelfHealRetainsRawBypass` (Test 59 extension) checks raw bits, both channels,
both ramp directions, forced-duck consumption and subsequent history. Its finite Haas
spike asserts self-heal only with Drive off; selected oversampling then uses the latency
stand-in, while Drive-on finite spikes remain finite after the shaper. The companion
`testD02WrappedModulationSelfHeal` verifies the actual modulation-only wrap by its
latency-aligned response and exercises the wet guard, current scratch and later history
at 2x/8x. R-01's finite-endpoint interpolation overflow remains an independent fix.
No graph, gain, latency, reset-order or smoothing change.


## Exceptional bypass interpolation overflow (R-01)

Opposite-sign finite endpoints can overflow `raw - processed` during the existing
strict-interior bypass blend. The processed guard and raw readback validation
precede this operation, so they cannot catch that newly created infinity.
The blend still executes the original float expression and retains its bits when
finite. Only a non-finite result recomputes the same affine expression in double,
then converts once to float. Float endpoints and a coefficient strictly within
zero/one fit this wider calculation; it adds no clipper, limiter or guard stage.
Endpoint selection and the number of smoother advances are untouched.

`testBypassFiniteEndpointOverflow` (Test 76 extension) compares unaffected results
by bits and exceptional results with an independent long-double convex reference.
It separates endpoints/interiors and both directions, checks normalized curve and
step error, and exercises selected latency plus actual engaged OS at normal levels.
Extreme cases use the linear latency stand-in to keep their wet endpoints finite;
D-02's raw-history retention correction remains independent of this arithmetic fix.
N2-02: Bypass/Multiband Enable targets remain live during ordinary ducks; complete forced bulk destinations remain deferred to the bottom (ADR-0004 correction, DSP 77 / State 159).

N2-03: the Multiband Enable kernel selects its wet and phase-aligned dry endpoints
exactly at 0/1, including a terminal sample inside a block. Its interior remains
`from + blend * (to - from)`; this does not change the separate Mix interpolation
or H4 gate. Evidence: Test 23 endpoint extension; ADR-0004/0005 implementation notes.

## Conditioned dry history during self-heal (N2-04)

On a detected non-finite processed output, the existing self-heal scans the
fixed-size conditioned dry delay ring and replaces only non-finite slots with
zero. Finite slots, including signed zero and the opposite channel, retain
their bits. The aligned dry and oversampling-compensation rings still clear,
the raw bypass policy remains D-02, and explicit reset/prepare remain unchanged.
The scan is bounded by the already allocated ring size and runs only on the
existing exceptional path; it introduces no graph, latency, parameter or
smoother change. Test 59's `--n204-conditioned-history` extension observes
actual wrapped and stand-in execution, poisoned history and unrelated valid
history. [Scope and controls](../../worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md).
