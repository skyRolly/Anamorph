# external reference Chorus V1/V2 — dense and cross-rate system identification

**Status:** offline research and a Proposed human-review packet only. No new
plugin code, build, production change, compatibility exception, merge, release
or Level 5 acceptance follows. ADR-0077 remains Proposed; ADR-0078's Accepted
scope does not cover this topology. [Candidate review packet](chorus-reference-v2/CANDIDATE_REVIEW.md)
and [Proposed ADR-0079](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0079-logic-inspired-chorus-research.md).

## Decision summary

The owner's rejection of SIDE8-200 and SIDE4-200 remains in force; PRs #254 and
#255 are closed without merge, while #251–#253 remain open Draft and unchanged.
The isolated source baseline for this research is `8c0860bc95e351d430c4c21993898d124fdf7f4b`;
the primary dirty checkout and its prior user changes are preserved. No `src/`
file was changed. V0, its first-event/5 Hz failures and all earlier Phase I–IV
records remain historical evidence, not rewritten results.

**Verified in the supplied files:** the owner-proposed smoothed,
complementary triangle model reproduces dense 44.1 kHz impulses, the three
tested sample rates and the six continuous outputs at the residuals below.
The tested left-only and right-only routing probes have no observed opposite
channel output. Rec_D bass shows substantial cancellation in this particular
test; a bass-protection stage is neither needed nor proposed to mimic it.

**Important safety distinction:** the unguarded model's initially zero
control states can move the delay by more than one sample per sample, so a
literal runtime copy can pause or reverse source time. A separately slewed
read cursor bounds that motion while retaining the captured C/D outputs in
the tested cases. That is an offline prototype and experimental seed, not
proof of good automation sound, host behavior, all parameter combinations,
or production readiness.

## Inputs, provenance and metadata

| Original | SHA-256 | Source / limitation |
|---|---|---|
| Rec_B.zip | `912837eacf0ea011a58bd8b2a985d2221c7e81cbbe8db9a46d32e906553f06b6` | Retained V0 archive, 24-bit 44.1 kHz. |
| Rec_C.zip | `84032f18b2368bae3bdc8685ad817c3d0d7abb95221046ff4a7a551bdb3c8ed0` | Uploaded by owner; 16 stereo float WAVs. |
| Rec_D.zip | `490e8ffa38ba9a25ebb82afad90d894b965d2655ded5bbb235edcea6608c37d7` | Owner-supplied HTTPS download; 18 stereo float WAVs. |
| Measurement inputs ZIP | `69610a12a18d7b8d6c2102a4d59cdc6b9b2a055ac1c7223536755dc27653b931` | Original deterministic input package. |
| V0 research ZIP | `47bdf5590ba0382f5d1a166126cd6458c0f55cd871108cf7ffe1b1b3d66f3af6` | Preserved V0 model, evidence and failure results. |

The uploaded Rec_D exceeded the environment's 32 MiB transfer limit; the
owner then provided `https://www.rolly.tech/Rec_D.zip`. The latter was fetched
and hashed, and its contents match the stated file set and dry source
recordings. The inaccessible attachment's bytes could not independently be
compared with that download. Individual WAV, RIFF data and decoded-array
SHA-256 fingerprints, formats and frame counts are retained in
[Rec_C fingerprints](chorus-reference-v2/rec-c-fingerprints.json) and
[Rec_D fingerprints](chorus-reference-v2/rec-d-fingerprints.json). Decoded
fingerprints are little-endian interleaved array bytes after WAV decoding.
The owner supplied the Rec_D S01–S08 mapping in the current request; it
supersedes the older S01–S06 checklist. The M/V mappings are the agreed
settings, not independently embedded metadata. The actual external reference/macOS
versions, buffer, D-Mode, route and bounce mode were not supplied. New capture
instructions requested D-Mode Off, but that is not proof of its actual state.

## Rec_C: input, mix and stereo routing

[Rec_C verification](chorus-reference-v2/rec-c-verification.json) independently
checks all 16 files: M01 is sample-identical to the supplied 44.1 kHz
dual-mono input; each channel has 199 impulses. M05 and M12 are sample-identical.
Across both channels and the complete recording, M11 differs from
`0.5*M01 + 0.5*M05` by at most `1.1641532182693481e-10` absolute.
The supplied left-only wet probe has zero right-channel samples and its left
channel equals M05 left; the right-only probe has the reciprocal properties.
Both dry probes equal the corresponding supplied routing inputs. This is strong
evidence of independent channels **for the tested instance/settings**, not
a proof for every routing, mono-to-stereo mode, parameter or D-Mode setting.

The first Rec_C input is at sample 91575. The hypothesized origin is 90112;
the M captures use the same origin and constants, with no per-file phase,
delay or gain fitting. Rec_C's 10% and 75% values are owner-provided labels;
the archive does not independently encode displayed UI settings.

## V1/V2 construction and historical comparison

[chorus_reference_v12.py](chorus-reference-v2/chorus_reference_v12.py) is an
independent offline implementation. V1 is limited to 44.1 kHz; V2 adds the
empirical cross-rate base/range rules. Both use independent per-channel
modulated delay, complementary triangular targets, `.999*s + .001*target`
with **previous** state used for the current read, generic cubic Lagrange,
centered `.125/.75/.125` post-delay wet smoothing and linear mixing. A static
Rate-zero or Intensity-zero capture uses the static delay. Those endpoint
**transitions** remain unmeasured. No Side injection, frequency-selective bass
correction, crossfeed, feedback stage or speculative gain modulator is added.

Rec_B uses origin 0. The new captures use
`2048*floor(first_nonzero_input/2048)`: Rec_C 91575 → 90112, Rec_D 48 kHz
100188 → 98304, Rec_D 96 kHz 200047 → 198656, and each continuous source
88201 → 88064. The rule predicts this dataset without separate per-file phase
fitting, but it is only a capture/host-activation hypothesis; it is not a
verified Chorus internal block size, plugin reset rule or general host
scheduling contract. No input-triggered reset is proposed for production.

The retained [Rec_B comparisons](chorus-reference-v2/rec-b-v1-waveform.csv)
independently reproduce these full-recording residuals:

| Capture | Historical V0 dB | V1 dB |
|---|---:|---:|
| L05 | −15.51 | −61.13 |
| L06 | −14.97 | −54.53 |
| L07 | −15.31 | −50.81 |
| L08 | −15.22 | −39.35 |
| L09 | +2.98 | −72.39 |
| L10 | −19.73 | −59.29 |

These are `20 log10(RMS(model−reference)/RMS(reference))`, with no per-file
realignment. V0 is preserved and unchanged. Rec_B and Rec_C contributed to
the model hypothesis and are not pristine held-out datasets.

## Rec_C full waveform and alternative controls

The [complete V1 results](chorus-reference-v2/rec-c-v1-waveform.csv) include
left/right RMS and peak residuals; [event centroids](chorus-reference-v2/rec-c-v1-centroids.csv)
and [signed kernels](chorus-reference-v2/rec-c-signed-kernels.csv.gz) retain the
individual comparisons. The gzip table retains coefficients above its
documented `1e-13` normalized support threshold; the original archive retains
all samples. [Trajectory plots](chorus-reference-v2/rec-c-delay-trajectories.png)
show sampled L/R arrivals against the model.

| Capture | Full relative RMS residual dB |
|---|---:|
| M01 | exact |
| M02 | −201.48 |
| M03 | −62.19 |
| M04 | −54.39 |
| M05 / M12 | −48.44 |
| M06 | −44.77 |
| M07 | −42.41 |
| M08 | −42.30 |
| M09 | −73.38 |
| M10 | −69.23 |
| M11 | −53.12 |

This is much stronger than V0 across complete captures, including the old
5 Hz failure. At M05 the nominal result is −48.44 dB; zero origin,
unsmoothed triangle and sine alternatives produce approximately +3 dB;
linear interpolation is −20.88 dB, Catmull–Rom −27.89 dB and pre-delay
smoothing −45.03 dB. Full [negative controls](chorus-reference-v2/rec-c-negative-controls.csv)
use the same input, settings and origin with no per-file fits. They support
the tested equivalent model, not unique identification of internal code.

## Rec_D: sample-rate behavior

S01 and S05 are sample-identical to the independent native-rate impulse
inputs, with 199 events per channel. V01/V04/V07/V09 are sample-identical to
their respective supplied continuous inputs. [Verification](chorus-reference-v2/rec-d-verification.json).
Static signed centroids are exactly 102, 110 and 219 samples at 44.1, 48 and
96 kHz respectively, with the same dominant `[.125, .75, .125]` kernel.
`floor(100*Fs/44100)+2` matches these three observations; many other rules can
also match three points. A tiny secondary static response appears around twice
the main delay; its cause and musical relevance are unestablished, so no
feedback stage was invented for it.

The tested range scales as `1000*(Fs/44100)*Intensity`, while `.001` per
processed sample matches substantially better than a fixed 22.664 ms physical
time constant. This comparison does not uniquely establish the internal
coefficient or exclude nearby values. The implied constants are 22.664, 20.823 and 10.411 ms at
44.1, 48 and 96 kHz. The following RMS errors compare the **measured signed
centroid** with the candidate delay linearly evaluated at its fractional output
time. This is different from comparing the centroid of an independently
synthesized, time-varying interpolation kernel; both raw methods are retained.

| Capture | Fixed .001, samples RMS | Fixed physical time, samples RMS |
|---|---:|---:|
| S03 | 0.00271 | 1.07431 |
| S04 | 0.01101 | 6.07430 |
| S07 | 0.01169 | 17.72986 |
| S08 | 0.01479 | 90.00639 |

[Control statistics](chorus-reference-v2/rec-d-control-centroids.csv) and
[per-event data](chorus-reference-v2/rec-d-control-centroid-details.csv)
reproduce the owner's comparison; other negative controls include fixed-sample
range, unrounded base, unsmoothed/sine modulation, linear interpolation and
pre-delay smoothing in [rec-d-negative-controls.csv](chorus-reference-v2/rec-d-negative-controls.csv).
[Signed cross-rate kernels](chorus-reference-v2/rec-d-signed-kernels.csv.gz)
retain the measured and modeled support above `1e-13` normalized amplitude;
the unmodified WAV archive retains every sample.
[Cross-rate trajectories](chorus-reference-v2/rec-d-delay-trajectories.png)
visualize actual sampled arrivals and synthesized-kernel centroid residuals.
[Model-implied pitch ranges](chorus-reference-v2/model-pitch-summary.csv) are
derived from the delay derivative during the active input windows; they are
not a separately measured continuous external reference pitch trajectory.

| Capture | V2 full relative RMS residual dB |
|---|---:|
| S01 / S05 dry | exact |
| S02 / S06 static | −201.475 / −201.477 |
| S03, 48 kHz 0.5 Hz | −49.211 |
| S04, 48 kHz 5 Hz | −73.945 |
| S07, 96 kHz 0.5 Hz | **−36.485** |
| S08, 96 kHz 5 Hz | −52.438 |

The 96 kHz low-rate case is the weakest here. These figures establish a
scoped behavioral approximation, not an exact source-code reconstruction.

## Rec_D: continuous-audio validation

The same shared V2 constants and capture-origin rule were applied to all six
continuous outputs without per-signal fitting. These cross-signal tests were
specified before this independent replay, but the user had already reported
their numerical results and the broader discovery history is not blinded;
they are not claimed as a pristine, independently reserved statistical set.

| Capture | Relative RMS dB | Left / right dB | Peak absolute error |
|---|---:|---:|---:|
| V02, 997 Hz 0.5 Hz | −67.610 | −67.606 / −67.614 | 0.0001020 |
| V03, 997 Hz 5 Hz | −94.137 | −94.213 / −94.062 | 0.0000105 |
| V05, noise 0.5 Hz | −48.418 | −48.411 / −48.426 | 0.0008704 |
| V06, noise 5 Hz | −73.173 | −73.210 / −73.136 | 0.0000832 |
| V08, bass 50% Mix | −84.068 | −84.053 / −84.083 | 0.0000255 |
| V10, synthetic stereo 50% Mix | −79.979 | −80.416 / −79.419 | 0.0000174 |

[Full/channel/peak data](chorus-reference-v2/rec-d-waveform.csv),
[per-complete-cycle residuals](chorus-reference-v2/rec-d-cycle-residual.csv)
and [Welch band residuals](chorus-reference-v2/rec-d-spectral-residual.csv)
are retained. Cycles are bounded by active input and the common origin;
for example, V05's nine complete 0.5 Hz cycles span −48.44 to −48.39 dB.
For V05 left-channel noise, residual band power is −71.72 dB at 20–100 Hz
and −44.31 dB at 10–20 kHz relative to reference band power. Bins with less
than −100 dB of the signal's total Welch power are flagged as unsuitable for
interpreting a band-relative ratio; that is a reporting floor, not a quality
acceptance threshold. No claim is made about absent real vocals or subjective
musical preference.

## Measured external reference bass, not a flatness target

V07/V08 use the supplied bass-tone manifest and each four-second note's
middle three seconds, discarding 0.5 seconds at both edges. At 50 Hz the
measured stereo and mono RMS changes are −5.559 and −8.582 dB; at 60 Hz they
are −5.181 and −8.198 dB. The full 20–500 Hz table, L/R values and exact
windows are [rec-d-bass.csv](chorus-reference-v2/rec-d-bass.csv); a
[plot](chorus-reference-v2/reference-bass-response.png) shows the measured curve.
These values are for the stated signal, Rate, Intensity and 50% Mix, and are
not a universal bass characteristic. Prior Anamorph tests used different
signals, windows and controls; direct numerical equivalence is not assumed.

## Numerical investigations and real-time implications

The pre-specified V1/V2 model is the unmodified numerical control. In
[precision-controls.csv](chorus-reference-v2/precision-controls.csv), a
single-precision SciPy filter state is worse on most tested files, including
S07 −35.17 dB versus −36.48 dB nominal. Updating state before the current
read happens to improve S07 to −37.49 dB but degrades S08 from −52.44 to
−17.72 dB; it is not a jointly supported change. Quantizing triangle or delay
position in the tested ways does not resolve S07. These are implementation
variants, not identification of Apple's arithmetic or FMA behavior.

At 96 kHz / 50% Intensity the raw V2 complementary state initially steps by
1.0884 delay samples per sample, yielding a source-time step of −0.0884;
at 44.1 kHz / 100% it can be zero. [Causality and slope controls](chorus-reference-v2/causal-and-slope-results.json)
record the constructed counterexamples. The separately maintained raw state
and `±0.5`-sample read-slew seed keeps source time positive. It produced the
same output as unguarded V2 for the tested C and cross-rate D impulse files and
all six D continuous outputs;
[guarded-control results](chorus-reference-v2/guarded-control-results.json)
also retain the poorer direct-state-clipping negative controls. A 16-case
offline host-rate/OS-factor automation model bounds source-time steps at 0.5
or greater ([raw table](chorus-reference-v2/automation-safety-model.csv)). In
those deliberately abrupt simulated parameter steps, the guarded and
unguarded audio can differ by up to about 0.20 for a 0.1-amplitude synthetic
tone. The model also steps Amount directly rather than using the existing
production Amount smoother, so its jumps are diagnostic, not a plugin click
measurement. None of this establishes inaudible automation, actual wrapper
behavior or RT safety.

At OS Off, the one-sample-ahead wet evaluation uses only existing delay history
when delay is at least three samples. The offline [causal proof/probe](chorus-reference-v2/causal_probe.py)
matches the centered filter exactly for the tested continuous-state stream;
a trailing-FIR mutation fails. A future reset/base/OS change cannot be known
when the preceding output is emitted, so those boundaries remain explicit
review and regression obligations. A factor-`k` wet FIR requires `±k` working
samples to preserve the host-rate time separation. Choosing a substep pole,
prediction and transition behavior is research design, not measured external reference
OS behavior.

## Reproduction, acceptance and next decision

Source is in `worklogs/chorus-reference-v2/`; the original V0 source stays in
`worklogs/chorus-reference-v0/`. Python 3, NumPy and SciPy are required. Copy
the original Rec_D archive to the `--archive` path; use the SHA above. Extract
the original measurement-input ZIP and set `CHORUS_REFERENCE_INPUTS` to the
directory containing its `impulses/` and `continuous/` subdirectories; when
the variable is unset the local `/workspace/scratch/chorus-reference-deliverables/measurement-inputs`
path is used.

```bash
export CHORUS_REFERENCE_INPUTS=/path/to/extracted-measurement-inputs
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/analyze_captures.py --dataset all
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/analyze_d.py --archive /path/to/Rec_D.zip
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/centroid_negative_controls.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/test_reference.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/causal_probe.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/automation_safety.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v2/guarded_control.py --rec-d /path/to/Rec_D.zip
```

The test suite checks static taps, identity, mixing, endpoint cases, origin
calculation, five sensitive model mutations and the unsafe-startup detector.
On a fresh extraction of the portable package, re-running both capture
analyses with a separately extracted input ZIP reproduced the Rec_C waveform,
Rec_D waveform, bass and spectral CSV files byte-for-byte. The 64 MiB Rec_D
archive was supplied separately and its ZIP integrity was checked.
Supporting tests do not replace DSP/state, sanitizer, pluginval, native
macOS AU/VST3 or owner listening gates. The existing conventional-Chorus
Mid-preservation policy discrepancy remains open for human review. No new
reference recording campaign is required before **reviewing** the concrete
candidate, although transitions, 88.2/192 kHz, D-Mode and reset behavior remain
separately unverified.

The [review packet](chorus-reference-v2/CANDIDATE_REVIEW.md) asks one qualified
human to approve or revise the exact bounded nonshipping topology, `0.5` guard
seed, OS option, internal FIR/ADR-0003 deviation, parameter effects and
public-artifact safeguards before implementation. The owner's direction to
prepare a proposal is not that approval. Production compatibility, accepted
production architecture and Level 5 remain separate.
