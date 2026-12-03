# Chorus Phase II — external reference reference, modulation and bass

**Status:** research and nonshipping audition only; no production change selected.
**Date:** 2026-12-02 UTC. **Owner recording parameter manifest:** confirmed in
conversation on the same date; external reference version, D-Mode and instance routing remain
unrecorded. [Reproduction package](chorus-phase-ii/README.md) · [Literature](chorus-phase-ii/LITERATURE.md) · [Figures](chorus-phase-ii/phase-ii-comparisons.png) · [Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

## Decision summary

The fixed-centre retunes improved the reported doubling but did not satisfy the
owner. The owner prefers 8 ms slightly, still hears separate arrivals in both
candidates, and reports low-frequency cancellation on some material. Their
separate DAW comparison found external reference Chorus better on those two criteria, not
universally better. Exact DAW sources, routing and settings for that subjective
comparison were not supplied. No Phase II design has been accepted.

**The new measurements challenge the idea that linear Amount blending alone
explains the difference.** external reference L10 equals the half dry, half wet L01/L06 sum
to 5.96e-8 maximum absolute error under this particular capture. The plugin's
sampled wet arrival pattern is well explained at 0.5–1 Hz by a complementary
triangle-like, intensity-dependent-delay model. The captures do not determine
its full modulation path, internal interpolation, or actual bass performance on
a continuous signal. Its sound cannot be inferred from the impulse data alone.

For Anamorph, actual hosted 8 ms results show substantial frequency-dependent
loss in both channels and in mono fold-down. A 100 Hz first-order high-pass on
the **host output-minus-input difference**, performed externally offline,
substantially reduces loss at 60 Hz in this test; it also changes bass level,
phase and width. It does not establish a production implementation or a
subjective improvement. A coordinated short dynamic delay reduces impulse
spread in the model, but changes the Depth-zero contract and can reverse the
read trajectory under an unbounded automation step. These are independent
problems: phase, temporal spread, bass, stereo width, pitch and sound quality
must not be collapsed into one metric.

**Provisional next audition shortlist, not a final selection:** (1) 45° and
180° sinusoidal phase controls, plus a triangle-at-180° control; (2) a
3 ms minimum, depth-dependent 0–6 ms excursion model; (3) the 8 ms reference
with first-order 100 Hz difference filtering as a bass control; and (4) the
combined dynamic/180°/100 Hz difference model. Values are research seeds.
Compare equivalent control values and separate level/width-matched versions;
no recommendation to ship a particular constant follows. The controls reveal
whether each proposed factor helps before a combination is judged.

## Baseline and governance [Verified, scoped]

- Common investigation baseline `99c92de3795babfdca0af67d80b9a22343de35bb`;
  its production Chorus is 14 ms. PR [#251](https://github.com/skyRolly/Anamorph/pull/251)
  9 ms HEAD `7a7780110d6277b1aee24b7105ce6a81ca4d215b`; PR
  [#252](https://github.com/skyRolly/Anamorph/pull/252) 8 ms HEAD
  `4f1b15cd683561e8a76e58191abe8a46c080441e`. Both remain open Draft against
  main with auto-merge disabled; neither existing candidate branch nor PR was
  modified in Phase II.
- The only DSP source difference between those heads is 9 versus 8 in the
  conventional `baseMs` expression. Dimensional uses `dimBaseMs`; its four
  independent constants are 10, 12, 14 and 16 ms. Source:
  `src/dsp/ChorusEngine.cpp` lines 33–43 and 56–61. At 8 ms and maximum Depth,
  its nominal 2–14 ms range is inside the delay allocation:
  `ceil(.030 * maxWorkingRate) + 8`, rounded to a power of two; fractional
  indices use the ring mask. This is headroom for the stated ranges, not a
  proof that arbitrary automation or new algorithms are safe.
- Prior full-head CI passed on both candidate PRs, including Linux, Windows,
  macOS, sanitizer, real-time and platform validation jobs. The PR review's
  9 ms hosted checks passed. On #252 its automation check reported a settled
  direct gain of 0.4999857 rather than 0.5. The new
  [three-build replay](chorus-phase-ii/gain-review.csv) finds exactly that
  value for **14, 9 and 8 ms** after the same 100%→50% Amount transition; it
  is not evidence of an 8 ms regression or audible defect. The original
  matched 175 Hz Level Match fixture makes the stale-measurement premise
  observable for all three centres; the 250→175 Hz fixture calibration did
  not relax its assertions. [Prior comparison](https://github.com/skyRolly/Anamorph/blob/4f1b15cd683561e8a76e58191abe8a46c080441e/worklogs/chorus-centre-candidates/COMPARISON.md)
- No shipping source, parameters, state, latency, oversampling, threading or
  existing PR changed. The earlier conflict remains: DSP Policy invariant 6
  claims `L+R = 2·Mid` always, but conventional Chorus mixes independently
  delayed channels in `ChorusEngine.cpp:210–218`. It is tracked, not silently
  reinterpreted or corrected here. The unrelated high-working-rate LFO clock,
  extreme pitch and automation and Amount/Mix semantics remain open.

## Owner listening [Partially Verified: direct owner report]

The original [blind key](chorus-phase-ii/original-blind-key.csv), SHA-256
`5ccbc57481b76049d2f6f82726691e010df6a9401f32f161f8a8162997221a44`, maps the
nine stated answers to **six unequivocal 8 ms preferences**, **one 8 ms or
same**, and **two 9 ms or same**. [Decoder and per-trial result](chorus-phase-ii/owner-blind-decoded.csv)
preserve ambiguity. This is one listener and nine specific synthetic paired
trials, not a statistical preference population or proof of fusion. It is
separate from the owner's unquantified DAW comparison. The owner has listened
to 8/9; **final Level 5 acceptance for a Phase II solution remains Pending**.

## external reference PCM and model [Verified for the supplied files]

The retained [Rec_B.zip](chorus-phase-ii/Rec_B.zip) SHA-256 is
`912837eacf0ea011a58bd8b2a985d2221c7e81cbbe8db9a46d32e906553f06b6`.
The archive has ten stereo 24-bit 44.1 kHz, 882,000-frame WAVs; individual
WAV and decoded PCM hashes are retained. The independent RIFF parser finds
21 input events at sample 1222, then 43053 and every 44100 samples. The first
input amplitude is 0.554648519 versus approximately 1.0 for steady events.
The first response is retained but excluded from steady estimates. The last
L07 complete-response window is truncated; both channels of that event are
conservatively excluded. Other complete final responses are retained.

L02, L03 and L04 decoded PCM are identical. Their steady decoded wet PCM at offsets 101, 102, 103 is
`[0.125, 0.750, 0.125]` for an input sample of 0.999999881; the
input-normalized weights differ from those values only at PCM quantization
scale. The symmetric kernel has
signed centroid 102 samples = **2.312925170 ms**. Its frozen equivalent
response has magnitude `0.75 + 0.25 cos(2πf/44100)`: 0 dB at DC, about
−2.09 dB at 10 kHz and −6.02 dB at Nyquist, plus 102-sample linear phase.
It does **not** uniquely identify an interpolation algorithm; filtering,
adjacent taps or smoothing are also possible. L10 is the half dry/wet sum to
half a 24-bit PCM step across all samples and channels.

| File | Confirmed Rate / Intensity / Mix | Earlier / later sampled centroid, ms | Triangle-model RMS residual, samples |
|---|---|---:|---:|
| L05 | 0.5 Hz / 25% / 100% | 2.56154 / 7.76271 | 0.00065 |
| L06 | 0.5 Hz / 50% / 100% | 2.80737 / 13.27499 | 0.00135 |
| L07 | 0.5 Hz / 100% / 100% | 3.29084 / 24.49084 | 0.01982 |
| L08 | 1 Hz / 50% / 100% | 3.29085 / 12.89081 | 0.00796 |
| L09 | 5 Hz / 50% / 100% | 6.68750 / 9.59010 | 5.43344 |
| L10 | 0.5 Hz / 50% / 50% | 2.80737 / 13.27499 | 0.00140 |

The left/right arrival roles alternate for the 0.5 Hz sweep. The measurement
uses signed pulse centroids, excludes the dry impulse from L10, and solves the
implicit arrival equation `output − delay(output) = input`, not an input-time
approximation. The candidate 44.1 kHz model has minimum 102 samples and
excursion 500 × normalized Intensity samples around centre
`102 + 500 × Intensity`; left and right use complementary triangle phases.
At 50% it predicts 2.313–13.651 ms; at 100%, 2.313–24.989 ms. The 75%
row and unobserved extrema are model predictions, not captures. Rate-zero
L03 stays at the static response and is a distinct case. Sparse one-second
spacing samples only two phases at 0.5 Hz and roughly one at 1 and 5 Hz;
repetitions do not fill in the missing cycle. Other continuous trajectories
can interpolate the observed points.

| Intensity | Predicted centre | Predicted excursion | Predicted full range |
|---|---:|---:|---:|
| 0% | 2.313 ms | 0 ms | 2.313 ms |
| 25% | 5.147 ms | 2.834 ms | 2.313–7.982 ms |
| 50% | 7.982 ms | 5.669 ms | 2.313–13.651 ms |
| 75% | 10.816 ms | 8.503 ms | 2.313–19.320 ms |
| 100% | 13.651 ms | 11.338 ms | 2.313–24.989 ms |

These are model ranges for nonzero Rate. The 75% setting and all unsampled
extrema are predictions; L03 demonstrates that Rate zero needs separate
handling.

A shared-origin/scale fit over the sampled low-rate conditions gives 0.0080
samples RMS for this triangular model versus 8.423 samples for a comparable
complementary sine model; those are fits to sparse observations under a
specific common phase/scale assumption, not identification of a full LFO.
At 5 Hz the nominal model misses by 5.433 samples (~0.123 ms). Allowing an
independent origin and excursion scale makes an aliased fit numerically close,
but those extra parameters fit essentially two distinct channel arrivals; it
cannot resolve whether the cause is phase, scaling, Rate dependence, smoothing,
initialization or another trajectory. [Waveform fits](chorus-phase-ii/reference-waveform-models.csv)

For ideal triangular delay, `|dτ/dt| = 4 f D` and an isolated impulse's area
scales approximately as `1/(1−dτ/dt)`. At L06 the predicted low/high area
ratios are 0.98879/1.01147 and the measured ratios 0.98876/1.01189; at L09
predicted 0.89817/1.12788 versus measured 0.88802/1.13139. Interpolation,
quantization, fractional positions and behavior near turns can account for
some differences; no extra amplitude-modulation stage is established.
[All area controls](chorus-phase-ii/reference-area.csv)

Six/seven-sample wet kernels include small negative coefficients. Generic
linear, Catmull–Rom, cubic Lagrange and windowed-sinc fits were compared with
and without an additional generic three-point smoothing response. For these
sampled kernels, cubic Lagrange plus the generic smoother has a median relative
L2 error ~0.7% and maximum ~8.2%; this is **not** proof of Apple's method,
and no coefficients are proposed for production copying. The fits omit
several possible time-varying filtering/state explanations. [Raw kernels](chorus-phase-ii/reference-kernels.csv) · [Fit data](chorus-phase-ii/kernel-model-fits.csv)

The sampled L10 impulse windows also permit an impulse-spectrum **proxy**:
at the captured phases the mono response is approximately −3.17 dB at 60 Hz
and −13.25 dB at 125 Hz. [Raw phase windows](chorus-phase-ii/reference-sampled-impulse-spectrum.csv)
These values show that this sampled configuration is not frequency-flat; they
are not continuous-sine measurements, do not cover the full LFO cycle, and
are not a matched-effect comparison with Anamorph.

Unknown: full waveform, exact stereo relationship across all settings,
Intensity nonlinearity outside sampled settings, rate/excursion coupling,
initialization, D-Mode, interpolation and 44.1→48/96 kHz scaling. The 102 and
500 sample numbers must not be copied as sample counts at every sample rate.
No Apple binary or code was extracted or decompiled.

## Actual Anamorph bass measurements [Verified for the specified host]

Three retained VST3s were run with Pedalboard 0.9.22, 48 kHz, 128 frames,
LR stereo, mono-duplicated sine, Drive 0, Width neutral, global Mix 100%,
Multiband off and OS Off. Rate is 0.5 Hz. Each 5-second input has its first
second discarded; the final 4 seconds cover two complete nominal LFO cycles.
The [raw table](chorus-phase-ii/host-bass.csv) includes 17 frequencies
20–300 Hz, Amount 25/50/75% and Depth 0/50/100%, with channel RMS, mean
stereo power, Mid/Side, mono fold-down, extrema from a Hilbert envelope,
fundamental and sideband energy, and correlation. The window and edge treatment
are described in the script; envelope minima near nulls can be numerically
sensitive and are not a perceptual score.

| 50% Amount, 50% Depth | 14 ms mono RMS | 9 ms mono RMS | 8 ms mono RMS |
|---|---:|---:|---:|
| 30 Hz | −10.83 dB | −3.79 dB | −2.99 dB |
| 35 Hz | −14.22 dB | −5.29 dB | −4.14 dB |
| 60 Hz | −2.40 dB | −9.31 dB | −9.58 dB |
| 100 Hz | −5.33 dB | −4.17 dB | −4.50 dB |

At 60 Hz, the 8 ms build also measures −7.05/−7.04 dB in the individual
left/right channels and −7.04 dB mean stereo power; the loss is not confined
to mono fold-down. The 14 ms control measures −1.78 dB mean stereo power at
that frequency. These figures describe this specific two-cycle sample, not a
universal bass curve. At equal direct/wet gain, frozen `f_null=1/(2τ)` predicts first
nulls near 35.7, 55.6 and 62.5 Hz at 14/9/8 ms centre. Modulation, channels,
interpolation and mono summation move and soften the actual measurements.
A shorter delay moves cancellation bands and may improve some material while
worsening other notes; it does not remove the mechanism.

At the same setting, the unchanged 8 ms plugin followed offline by
`dry + HP100(plugin_out − dry)` yields mono RMS at 60 Hz of **−0.98 dB**,
versus **−9.58 dB** unfiltered and **−6.38 dB** for a wet-only HP100 control.
At 30 Hz the difference-filter output is **+0.81 dB**, versus −2.99 dB
unfiltered. A second-order HP100 gives **+1.55 dB at 60 Hz**: preserving
low-frequency foundation is not a flat transition-band guarantee. At 100%
Amount the same external proxy measures −0.11 dB mono at 60 Hz versus −1.87 dB
for full-wet 8 ms in this particular cycle. See [all filter measurements](chorus-phase-ii/host-filter-bass.csv)
and [frozen gain/phase/group-delay curves](chorus-phase-ii/frozen-filter-response.csv).

The proposed internal algebra `dry + amount × HP(wet − dry)` has an exact
zero-Amount mathematical endpoint if the wet/filter state stays finite. The
external proxy places the existing smoothed Amount **inside** the difference
being filtered; its filter tail is not proof of internal zero-Amount/history,
reset or automation behavior. Those must be designed and tested in a future
gated implementation. The external proxy is not a new actual-plugin build.

## Actual plugin phase-only controls [Verified for this Linux host]

Two nonshipping Linux VST3 scratch builds change only the conventional
right-channel delay expression relative to the 8 ms source: sine LFO phase
45° or 180°, retaining the same centre, Depth, Rate, gain, oscillator and
quadrature inputs used by Dimensional. The 180° scratch source retains the
baseline's now-stale inline 90° comment; its executed expression and retained
[patch](chorus-phase-ii/phase180-source.patch) are the authoritative scope.
The 45° variant updates that scratch comment. Neither changes the production
checkout or either PR.

| 48 kHz / OS Off / Amount 50% / Depth 50% / Rate 0.5 Hz | 90° 8 ms | 45° | 180° |
|---|---:|---:|---:|
| Median impulse energy spread, 16 phases | 4.149 ms | 3.885 ms | 4.222 ms |
| Mono 60 Hz RMS vs input, two cycles | −9.579 dB | −7.760 dB | −12.362 dB |
| Maximum sampled wet L/R delay separation | 4.950 ms | 2.679 ms | 7.000 ms |

At 60 Hz the mean stereo power is approximately −7.04/−7.05/−7.05 dB for
90°/45°/180°: the phase changes redistribute the same loss rather than restore
channel power. Side/Mid at that frequency changes from −1.01 to −7.48 and
+3.80 dB respectively, illustrating why the better 45° mono result cannot be
claimed as a free bass or width improvement.

A wet ramp recovers the intended phase trajectories: maximum 45° formula error
0.000026 ms; maximum deviation from the complementary 180° delay-sum of 16 ms
0.000021 ms. The right-channel negative control differs from 90° by up to
4.950 ms. Twenty-four same-toolchain Haas, Velvet and four Dimensional-style
controls (LR/MS, Amount 25/75%) matched the 90° control bit for bit. Amount
zero, Mix zero and transparent-default captures also matched between builds;
Mix zero was bit-exact to the tested input, and the host reported zero samples
latency at OS Off in all three builds. These are bounded hosted checks, not a
full validation of transitions, oversampling, real-time safety or other OSes.
[Raw phase data and build identities](chorus-phase-ii/phase-plugin-results.json)

A 20-run randomized local host timing proxy for a 4-second stereo clip gave
median process CPU times of 8.88/9.02/8.92 ms for 90°/45°/180°; the 45°
90th percentile was 12.92 ms. This includes Pedalboard/host work, uses a
shared Linux machine and is too noisy and narrow to establish a performance
regression or deadline bound. The process peak RSS was 116,116 KiB with all
three plugins and Python loaded, not a per-plugin memory measurement. The
source changes add arithmetic only and no new state or buffer, but real-time
sanitizers and representative platform measurements remain unrun.
[Raw timing](chorus-phase-ii/phase-plugin-cost.csv)

The baseline 8 ms control binary came from source commit `17ca090e`; its
`src/**` and CMake inputs match final candidate `4f1b15cd`. The two new plugin
builds use that final source snapshot, pinned JUCE 9.0.6 and the same Linux
Clang 22.1.8 Release toolchain. Their module hashes and exact source snapshots
are recorded. The audio package includes actual hosted outputs, labeled and
blind; no macOS AU/VST3 prototype was built. These experimental builds are not
production-validated and retain the same plugin identity as Anamorph.

## Isolated candidate experiments [Partially Verified: offline models]

All rows below use identical synthetic input, Amount 50%, Depth 50%, Rate
0.5 Hz, 48 kHz and the model's own 8 ms quadrature reference. The reference
model matches actual hosted 8 ms mono RMS to within 0.00482 dB across the 17
low-frequency sine cases in that configuration; it does not model the entire
plugin, finite oscillator precision, smoothing, oversampling or every material.
Spread is the median of 16 impulse phase windows. Side/Mid is K-weighted on
the synthetic keys/pluck input, not an audible-width or fusion guarantee.

| Isolated model | Spread ms | 60 Hz mono dB | Keys Side/Mid dB | Excursion / RMS pitch |
|---|---:|---:|---:|---:|
| 8 ms sine 90° control | 4.27 | −9.58 | −5.13 | 3.50 ms / 13.46 cents |
| 8 ms sine 45° | 3.95 | −7.76 | −3.09 | 3.50 / 13.46 |
| 8 ms sine 135° | 4.49 | −11.53 | −5.69 | 3.50 / 13.46 |
| 8 ms sine 180° | 4.26 | −12.36 | −5.01 | 3.50 / 13.46 |
| 8 ms triangle 90°, equal range | 4.22 | −11.41 | −5.64 | 3.50 / 12.12 |
| 8 ms triangle 180°, equal range | 4.15 | −14.73 | −5.34 | 3.50 / 12.12 |
| min 3 ms, max excursion 6 ms, sine 90° | 3.00 | −6.83 | −6.69 | 3.00 / 11.54 |
| 8 ms sine 90° + difference HP100 | 4.26 | −0.98 | −7.67 | 3.50 / 13.46 |
| min 3 / excursion 6 / 180° + difference HP100 | 3.00 | +0.07 | −6.73 | 3.00 / 11.54 |

The phase-only sweep keeps centre, excursion, gain and waveform identical:
45/90/135/180° yield maximum wet L/R delay separation 2.68/4.95/6.47/7.00 ms.
At the example 60 Hz, complementary phase **worsens** mono loss; it is not
inherently a bass fix. For equal range a triangle has constant nominal slope
between corners and a discontinuous derivative at them; its equal-range RMS
pitch differs from sine. The additional RMS- and max-slope-matched controls,
and a smoothed triangle, are in the data. The max-slope-matched triangle is
clamped to a 2 ms minimum delay when its requested excursion would exceed
that bound; its extreme-Depth row is therefore no longer slope matched.
A 997 Hz model tone at these multi-millisecond excursions has strong
modulation sidebands; the retained equal-range, RMS-matched and slope-matched
spectra show different carrier/sideband distributions at 0.5 and 5 Hz.
Near a carrier null, the sideband-to-carrier ratio becomes very large even when
absolute energy is bounded, so it is not an artifact or sound-quality score.
Audible corner artifacts require listening and additional signal tests, not an
assumption based on the waveform name. [Sideband controls](chorus-phase-ii/waveform-sidebands.csv)

The dynamic sweep includes minimum 2, 3 and 4 ms and 1, 2, 3, 4, 6, 8 and
11.338 ms maximum excursions, with representative combinations rather than a
full Cartesian product. The short-fixed family includes 6/3, 5/2.5, 4/2,
3/1.5 and 2.313/1 ms centre/max-excursion pairs. At 50% Depth a min3/max2
dynamic model and a fixed4/max2 model both happen to have centre 4 ms and
excursion 1 ms; their Depth trajectories differ elsewhere. These models use a
true zero excursion at Depth 0, unlike the current ±1 ms residual. The
Reference-inspired min 2.313/max 11.338/180° triangle has 50% Depth 2.313–13.651
ms; it is a mathematical probe, not a external reference clone.

For modulation rate constraints, a smooth `D/(1+(2πfD/.035)^4)^(1/4)`
experiment caps the nominal sinusoidal LFO slope near 0.035. At 5 Hz, maximum
Depth, the 8 ms fixed model reduces excursion from 6 to 1.114 ms and changes
the theoretical peak pitch range from about −362/+299 to −62/+60 cents.
At 0.5 Hz it changes 6 to 5.88 ms. This is a research bound, not a chosen
constant; it affects expressiveness and cannot by itself limit automation
slope when Rate or centre changes.

An explicit one-pole 10 ms Depth-step model at 0.5 Hz, starting at the LFO
maximum, gives a peak delay slope ~0.50 for the existing fixed-centre 1→6 ms
excursion and ~1.20 for the naïve min3 dynamic 0→6 ms excursion. In the latter
model the source-time read reverses for 88 samples. These are intentionally
severe **offline mathematical controls**, not a measured production regression.
A future dynamic mapping needs coordinated centre/excursion slew with a total
read-slope bound, continuity at endpoints and a full automation test; merely
smoothing each target for 10 ms is not sufficient. [Automation data](chorus-phase-ii/prototype-automation.csv)

The audio renders contain original-level and K-weighted-level-matched material.
An independent width-matching experiment adjusts Amount per source to match
the baseline K-weighted Side/Mid and then matches total level. The 100 Hz
filter needs Amount ~0.70 for the keys/pluck model versus baseline 0.50; on
the 55 Hz bass stimulus the matched ratio is unreachable even at Amount 1.0
(residual −11.75 dB). The combined model likewise cannot reach it (−13.65 dB).
This is an objective indicator of lost low-frequency Side energy, not proof of
worse overall width or better fusion. [Width matching](chorus-phase-ii/width-match.csv)

## Candidate ranking and compatibility assessment

| Family | Objective evidence / reason to audition | Material risk and governance |
|---|---|---|
| Phase 45° / 180° and triangle control | Same fixed 8 ms/Depth/gain provides clean modulation-topology controls. 45° has a smaller modeled wet-channel separation, 180° a larger one; 180° worsens the example 60 Hz mono attenuation. Triangle changes pitch slope even at equal range. | Audible preset/session change; triangle corners may create pitch transitions. Listening, pitch-sideband/automation testing and compatibility assessment required. Phase change is a mathematical voicing change; any wider graph or parameter change must be separately gated. |
| Coordinated min3 / max6 dynamic | Smaller modeled impulse spread and nonzero movement at representative Depth. Independent short-fixed sweep demonstrates the strength/width confound. | True zero Depth changes semantics; centre automation can reverse read without a total-slope limit; filter-free bass is still not preserved. Audible compatibility and human Architecture Review where graph/semantic/contract changes apply; Proposed ADR and release checklist remain open. |
| Difference HP100 | Strongest measured bass control: real 8 ms VST3 plus external filter improves 60 Hz mono from −9.58 to −0.98 dB in the specified case. | Transition-band boost, phase/group delay and reduced LF width. Additional state/history/smoothing and node placement enter the DSP graph: human Architecture Review / Hard Stop before production work; finite-state, real-time, Dimensional isolation and zero endpoint must be proven. |
| Combined dynamic + phase180 + HP100 | Simultaneously improves two objective proxies in one modeled setting; useful as a *follow-up* after individual-factor listening. | More moving parts; several differences confound attribution. Shorter spread and higher mono level are not subjective acceptance. Width loss and all dynamic/filter governance risks remain. |
| Short fixed centre / reduced excursion | Earlier attacks, but low excursion examples materially reduce RMS pitch. | Moving not removing nulls, potentially flanger-like tone and weak movement. Keep as comparison, do not preselect a constant. |
| Interpolation / wet shaping | Kernel comparisons show high-frequency differences worth characterizing after the timing/bass issues. | Cannot remove the physical delayed arrival by itself. Allpass needs state/stability and changing taps; shared interpolation could alter Dimensional. No method identified from external reference PCM. |
| Rate-dependent excursion | Mathematical cap can limit large pitch deviations. | Audible Rate/Depth remapping; does not cover automated centre slope or the separate existing clock-precision issue. Scope and semantic review required. |

Interpolation is a separate sound-quality axis. The current two-point linear
read is cheap and has fractional-position-dependent high-frequency droop.
Four-point cubic or Lagrange reads add taps and can reduce some interpolation
error, but their negative lobes and time variation change peaks and spectrum.
A first-order allpass is magnitude-flat only for a frozen coefficient and has
recursive state, phase, pole-conditioning and integer-tap handoff concerns;
a time-varying allpass is not guaranteed flat. A windowed-sinc FIR can improve
band-limited accuracy at considerably more taps and bounded memory/CPU cost.
The prior [interpolation sweep](chorus-temporal-fusion/interpolation.csv) and
[technical review](chorus-temporal-fusion/LITERATURE.md) compare these general
families. None removes a real wet arrival by itself. Changing the shared
`readFrac` would also affect Dimensional, so any later experiment must isolate
conventional Chorus and independently test that voice.

No Python prototype is real-time code or an approved DSP architecture. Any
future conventional-only implementation must isolate shared Dimensional delay
state, interpolation, smoothing, prepare/reset and oscillator paths, and
compare Haas and Velvet too. No new parameter, versioned sound, legacy mode or
migration is authorized. Existing sessions, factory/user presets, automation
and A/B states may sound different despite matching serialized numbers. The
Compatibility Policy requires its full migration/exception conditions,
Release Compatibility Checklist and human Architecture Review for production;
this study does not satisfy or amend them.

## Proposed verification before any acceptance

1. Establish candidate-specific production or isolated-host reference with
   exact source/binary hashes; test phase, delay and pitch trajectories over
   multiple sample rates, OS factors, blocks and complete LFO cycles. Verify
   fractional read bounds including rate/depth automation. Negative controls
   must fail when a bound or phase is deliberately changed.
2. Repeat the 17-frequency LF sweep and sidebands for Amount 25/50/75/100%,
   Depth 0/50/100%, stereo and mono inputs, and headphone/loudspeaker/mono
   audition. A *provisional, non-acceptance* detector for the demonstrated
   case is mono RMS ≥ −2 dB at 60 Hz, A=.5/D=.5/Rate=.5/OS Off; the 8 ms
   control (−9.58 dB) fails and the external HP100 proxy (−0.98 dB) passes.
   This is scoped to that signal; the owner must set final tolerances and
   allowable transition-band boost after multi-material evaluation.
3. Measure impulse arrivals, energy windows 2/4/6/8/12 ms and transient burst
   envelopes separately from comb spectra and pitch sidebands. Compare equal
   settings, level-matched and achievable width/effect-matched cases. Establish
   acceptable thresholds from the eventual candidate and listening; no single
   Side/Mid, correlation or spread number proves fusion.
4. Re-run Amount-zero identity **and history after re-engagement**, global
   Mix-zero dry reconstruction, transparent defaults, host latency, oversampling
   ownership, NaN/Inf/denormal handling, prepare/reset/snap, repeated algorithm
   and OS transitions, Depth/Rate/Amount automation and realtime allocations.
   Explicitly include Dimensional four modes, Haas and Velvet controls. Perform
   same-toolchain unchanged-algorithm comparisons; unchanged IDs alone do not
   prove audible session compatibility.
5. Run repository-mandated DSP and state suites, lints, sanitizers, TSan,
   RealtimeSanitizer and platform AU/VST3 pluginval gates on any actual future
   implementation, without weakening tolerances. The existing candidate CI
   results are historical and do not validate these prototypes.
6. Owner Level 5: paired randomized, level-matched real percussion, plucked,
   piano, voice, pad, bass and stereo material; headphones and speakers; mono
   and stereo; score fusion, distinct attacks, low-end stability, movement,
   width, flanging, tonal balance and preference. This Phase II package uses
   synthetic sounds only and supplies no human acceptance.

Additional external reference recordings, if convenient: nonuniform impulse positions or
~20 Hz impulses with at least 25 ms response space, complete phases, explicit
D-Mode/routing/version, 48/96 kHz, more Rate/Intensity values and continuous
bass tones. They are useful but not prerequisites for Anamorph research.

## Execution and validation record

- `python3 worklogs/chorus-phase-ii/analyze_reference.py`, `reference_theory.py`,
  `reference_sampled_spectrum.py`, `fit_reference_waveforms.py`, `interpolation_fit.py`
  and `decode_blind.py` produced the retained PCM, model and owner-response
  records. `host_bass.py`, `host_filter.py`, `measure_phase_plugins.py` and
  `measure_phase_cost.py` used the fingerprinted Linux VST3s; `prototypes.py`,
  `automation.py`, `waveform_sidebands.py` and `width_match.py` are offline.
  Exact commands and dependencies are in the [replay package](chorus-phase-ii/README.md).
- `OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/verify.py` passed:
  PCM/static and seeded-mix controls, key decoding, analytical delay bounds,
  model/host LF reference, plugin archive/source hashes, all ZIP CRCs, audio
  level matching within 0.02 dB, and blind-key byte comparisons. Both Phase I
  and Phase II `sha256sum -c SHA256SUMS.txt` checks passed.
- `python3 scripts/check-docs.py --self-test` passed 700 cases and the docs
  scan reported 221 files clean. The existing checker emits Python
  invalid-escape SyntaxWarnings. `check-citations.py --self-test` passed and
  its check against `99c92de3` retained 601 anchors. `git diff --check` and
  the research Python/shell syntax checks passed. No `src/**`, `tests/**`,
  CMake or workflow diff exists in this investigation worktree.
- The two actual phase-only builds were compiled and hosted on Linux only.
  Their limited controls above pass, but full DSP/state suites, sanitizers,
  pluginval, native macOS/Windows and Level 5 were not run for them. Old
  8/9 ms candidate CI cannot be substituted for those gates.

## Limitations and owner decisions

These PCM captures directly demonstrate a limited static response, gain law
and sparse arrivals. They do not explain why the owner's real external reference test sounds
better, identify proprietary implementation, or establish external reference bass behavior
under continuous inputs. No human listening of the new files is asserted; no
production CPU/memory acceptance or complete cross-platform regression
has been performed. Two nonshipping phase-only Linux VST3 prototypes were
built and checked as described above; the dynamic and filter candidates remain
offline. Python offline runtimes
are not real-time cost estimates. Prior 14/9/8 host timings and equal buffer
allocation are recorded in the [prior comparison](https://github.com/skyRolly/Anamorph/blob/4f1b15cd683561e8a76e58191abe8a46c080441e/worklogs/chorus-centre-candidates/COMPARISON.md).

Owner decisions remain: which of the isolated and combined controls merits the
next listening round; acceptable LF preservation versus low-frequency width and
flanging; whether Depth-zero semantics can change; how automation is bounded;
whether to authorize a gated prototype/architecture; and how saved sessions
retain their sound under the binding compatibility policy. ADR-0077 stays
Proposed, #251/#252 stay open, and no production selection, acceptance, merge
or release is implied.

## Owner phase-only blind listening — Phase III continuation

The owner subsequently supplied twelve responses to the actual-plugin
phase-only blind package. Independent decoding against the unchanged
`phase-plugin-blind-key.csv` (SHA-256
`6b3bb139552eca96f35b8f05a8b6081b7ec9c5388846e4ff66ce6addf5ebbd2e`)
produces the following. “Or equal” is retained as ambiguous, not counted as a
win. [Decoder and raw classifications](chorus-phase-iii/owner-phase-blind-decoded.csv)

| Trial | Source | Owner answer | Decoded preference |
|---|---|---|---|
| 01 | percussion | B | 90° |
| 02 | percussion | B | 180° |
| 03 | keys/pluck | A | 45° |
| 04 | keys/pluck | both or B | 90° or equivalent |
| 05 | voice-like | A | 45° |
| 06 | voice-like | A | 180° |
| 07 | stereo pad | B | 90° |
| 08 | stereo pad | A | 90° |
| 09 | stereo ensemble | both or A | 90° or equivalent |
| 10 | stereo ensemble | B | 90° |
| 11 | bass transients | A | 90° |
| 12 | bass transients | A | 180° |

For 45° versus 90°: two clear 45° preferences, three clear 90° preferences,
and one 90°-or-equivalent response. For 180° versus 90°: three clear 180°
preferences, two clear 90° preferences, and one 90°-or-equivalent response.
No direct 45° versus 180° comparison was performed. Neither phase alternative
is selected; 8 ms/90° remains the working reference. This is owner listening
evidence, not final Level 5 acceptance. Statements above that listening of the
Phase II files was unperformed describe the earlier investigation checkpoint.
[Phase III continuation](CHORUS_PHASE_III_INVESTIGATION.md)
