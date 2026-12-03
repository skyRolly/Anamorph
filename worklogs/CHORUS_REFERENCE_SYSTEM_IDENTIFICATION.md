# external reference Chorus — behavioral reconstruction, first offline model

**Status:** offline research only. No new Anamorph DSP implementation or plugin
build is authorized by this work. ADR-0077 remains Proposed. The owner has not
given final Level 5 acceptance or production compatibility approval.

## Owner decision and containment

The owner reports that, in actual DAW-hosted listening, SIDE8-200 and SIDE4-200
were insufficiently representative of a conventional Chorus despite favorable
Mid, bass and transient proxies. This is a direct owner report; the specific
sessions and settings were not supplied. Both candidates are rejected, not
selected for further optimization. PR [#254](https://github.com/skyRolly/Anamorph/pull/254)
and [#255](https://github.com/skyRolly/Anamorph/pull/255) were closed without
merging and carry the rejection warning. Their branch heads remain
`076c4a248ded0cf37ea6987cf89a67454f02860b` and
`70571bd44aff6103c55c28d223cddb0eb7692ce9`. PRs #251, #252 and #253 remain
open Draft, their source heads unchanged and auto-merge disabled. A public
[superseding owner-evidence warning](https://github.com/skyRolly/Anamorph/blob/experiment/chorus-owner-evidence/worklogs/CHORUS_OWNER_EXPERIMENTS.md)
retains the earlier results rather than rewriting history.

**Installer containment [Verified, bounded]:** SHORT4 and Side workflow source
used a normal product-named `.pkg` or Windows installer inside an externally
labeled artifact; the experimental warning was added to the staged macOS
directory after `build-pkg.sh`, not embedded in that earlier-built package.
The Windows installer likewise had a normal product-name output. Older 8/9 ms
installer artifacts also lacked the experimental label on the outer artifact.
This could be
mistaken for a supported installer after extraction, irrespective of the CI
archive label. The audit inventoried 40 Build & Validate runs across the five
candidate branches and found 14 installer artifacts in seven runs. With owner
authorization all 14 were deleted from Actions; the API subsequently returned
404 for each. [Before inventory](chorus-reference-v0/installer-audit-before.json),
[deletion results](chorus-reference-v0/installer-withdrawal.json) and
[verification](chorus-reference-v0/installer-withdrawal-verification.json) retain
artifact IDs, source commits, sizes and digests. Validation reports and source
branches were not deleted. This does not revoke copies already downloaded or
installed; the owner's Mac and restoration status were not inspected. The
other plugin-bundle archives may still be downloadable and the rejected Side
ones must not be installed. The four local Side wrapper/raw archives were moved
without changing their bytes into an `OWNER-REJECTED-DO-NOT-INSTALL` evidence
directory, so the prior owner-facing links no longer resolve; their old paths,
new paths and hashes are in [the quarantine record](chorus-reference-v0/local-quarantined-bundles.json).
Historical workflow reruns could recreate unmarked
installers; packaging must be corrected before a future rerun. No global search
for copies outside these five branch runs is claimed.

The primary source checkout `/workspace/Anamorph` retained its pre-existing
dirty worktree, HEAD `07169286357dee133e6e313cc4af9278047341fd`. This isolated
documentation/research worktree began at owner-evidence commit `22578f05`,
which includes the prior REF8 research source, not the 14 ms production base.
There are no new changes to `src/`; production behavior is not changed. The
immutable Phase I baseline is `99c92de3795babfdca0af67d80b9a22343de35bb` and
the original 8 ms candidate is `4f1b15cd683561e8a76e58191abe8a46c080441e`.
The Phase II/III/IV records are retained in the earlier investigation worktree;
selected verbatim snapshots and original computational evidence are also in
[previous-evidence](chorus-reference-v0/previous-evidence/). Historical
relative links in those snapshots refer to the original worktree.

Pre-existing documentation drift was reported before these index updates:
the repository map's tree still says JUCE 9.0.5 while `CMakeLists.txt:67–71`
pins 9.0.6; this unrelated tree entry is left unchanged. The prior Handover
text still mentions a private-build blocker even though the owner superseded
that requirement for the four named experiments; a current dated clarification
was added without rewriting the historical entry.

## Reference data and independent verification

The owner supplied `Rec_B.zip`; the attached and retained copies both hash to
`912837eacf0ea011a58bd8b2a985d2221c7e81cbbe8db9a46d32e906553f06b6`.
All ten WAV and decoded-PCM hashes and formats are retained in
[reference-summary.json](chorus-reference-v0/previous-evidence/reference-summary.json)
and [reference-SHA256SUMS.txt](chorus-reference-v0/previous-evidence/reference-SHA256SUMS.txt).
The owner confirmed the L01–L10 Rate, Intensity and Mix table in
[RECORDING_MANIFEST.md](chorus-reference-v0/previous-evidence/RECORDING_MANIFEST.md).
The external reference version, D-Mode and instance/routing used for **these original
captures** were not recorded; in particular, D-Mode Off cannot be assumed for
them. New capture instructions explicitly set and record D-Mode Off.

An independent `scipy.io.wavfile` decoder and the prior hand-written 24-bit
PCM parser agree on the 44.1 kHz stereo samples. The latter's analysis and all
three retained timing, area and kernel-fitting programs were rerun on copies;
their eight generated JSON/CSV/checksum outputs were byte-identical to the
retained originals. [Replay output](chorus-reference-v0/replay-output.txt).
The reference has 21 events, beginning at samples 1222, 43053, 87153, etc.;
subsequent events are exactly one second apart. The first input amplitude is
0.554648519, unlike the later approximately full-scale events. The last L07
response window is truncated; steady-state statistics exclude it. Repeated
impulses are not independent LFO-phase coverage.

**Verified within these captures:** L02/L03/L04 have identical decoded PCM;
their steady normalized static response at offsets 101, 102 and 103 is
`[0.125, 0.75, 0.125]` to within `8.95e-8` per coefficient, with signed centroid 102 samples, or
2.312925170 ms. L10 differs from `(L01 + L06)/2` by at most
`5.960464477539063e-08` across both channels and the full recording: half one
24-bit step. This supports linear mixing for that tested configuration, not
an inference that every parameter/mode uses the same law. The static transfer
is `exp(-jω·102) * (0.75 + 0.25 cos ω)`; its magnitude is 0 dB at DC,
−2.087 dB at 10 kHz and −6.021 dB at Nyquist at 44.1 kHz. Among the 20
L05–L09 event-1/2 channel kernels, the retained `1e-7` absolute support
detector finds 16 with six samples, two with seven and two with five; the most
negative normalized coefficient is approximately −0.01281. These counts
depend on the threshold and are not an internal tap-count measurement.

**Partially Verified:** L05–L08 steady arrival pairs and pulse-area changes
are closely explained by a fixed minimum of 102 samples and a complementary
triangle-like modulation with full delay range `1000 * Intensity` samples,
evaluated at the **output** time. The previously fitted common origin/scale
gave triangle 0.00803 samples RMS versus sine 8.42302, on the sparse L05–L08
training phases. The same fit gives 5.41885 samples RMS on held-out L09;
the nominal 1000-sample origin gives 5.43344. An unconstrained L09-only fit
reduces its training error but is phase-aliased and is **not** used in V0 or
presented as a solution. Initial responses also differ substantially. The
source-time arrival equation and raw observations are in
[reference-arrivals.csv](chorus-reference-v0/previous-evidence/reference-arrivals.csv).
At 0.5 Hz, Intensity 50%, the triangle hypothesis predicts areas 0.98879 and
1.01147, versus measured 0.98876–1.01189; interpolation, sampling and
quantization affect the estimate. This is consistent with varying delay slope,
not proof of an extra gain-modulation stage.

For V0's ideal triangle, the absolute delay slope is `4 * Rate * D`, with
`D = 500 * Intensity / 44100` seconds. Away from corners its predicted pitch
extremes are as follows; these are **model calculations**, not a measured
continuous external reference pitch trajectory:

| Rate / Intensity | Absolute slope | Predicted cents, min / max |
|---|---:|---:|
| 0.5 Hz / 25% | 0.005669 | −9.84 / +9.79 |
| 0.5 Hz / 50% | 0.011338 | −19.74 / +19.52 |
| 0.5 Hz / 100% | 0.022676 | −39.71 / +38.82 |
| 1 Hz / 50% | 0.022676 | −39.71 / +38.82 |
| 5 Hz / 50% | 0.113379 | −208.33 / +185.93 |
| 5 Hz / 100% | 0.226757 | −445.21 / +353.82 |

The 5 Hz model is already contradicted by the held-out arrival timing, and the
5 Hz/100% row is an unmeasured prediction; neither establishes external reference behavior.

**Unverified:** complete waveform shape, exact 180° phase at unsampled times,
rate-dependent range, initialization/reset, 48/96 kHz scaling, feedback,
linearity, stereo channel transfer, D-Mode, and any proprietary internal
algorithm. In particular, dual-mono excitation cannot distinguish independent
channels from certain crossfeed or Mid-derived matrices. Delay extrema and
the 75% Intensity range are predictions, not directly observed full cycles.

## Fractional-delay hypotheses

The independent generic per-kernel fitting replay gives cubic Lagrange plus
three-point smoothing median relative L2 **0.6947%**, maximum **8.2083%**
for its selected events. Those fits allow each kernel its own position and
gain: they do not establish predictive end-to-end accuracy or Apple code.
The complete results, including Catmull–Rom, linear and Lanczos alternatives,
are [kernel-model-fits.csv](chorus-reference-v0/previous-evidence/kernel-model-fits.csv).

Separately, this work tests a no-prefit, end-to-end model with cubic Lagrange,
Catmull–Rom, fifth-order Lagrange, linear, and centered quadratic B-spline,
with the three-point filter before or after the varying delay where applicable.
At an integer position the centered quadratic B-spline has the observed static
`[1/8, 3/4, 1/8]` weights, but this nonnegative basis alone cannot explain
negative measured moving-kernel coefficients. In this restricted dataset,
post-delay three-point smoothing plus cubic Lagrange is the best of the tested
families at the low-rate steady sampled phases. Pre-delay smoothing differs
when delay varies; the fit is evidence for an *equivalent hypothesis*, not
unique placement or interpolation identification. The offline centered
post-filter also uses one future output sample; any causal implementation must
separately account for timing, automation and latency. No implementation or
host PDC decision follows from the centered mathematical expression.

## ChorusReferenceV0 and full waveform comparison

[chorus_reference_v0.py](chorus-reference-v0/chorus_reference_v0.py) implements
linear dry/wet mixing, separate-channel delay as an **untested routing
assumption**, the 102-sample minimum, a 1000-sample full range at Intensity 1,
the complementary triangle-like trajectory with common nominal origin sample
1000, cubic Lagrange, and three-point post-delay smoothing. Rate-zero or
Intensity-zero uses the observed static response. Time constants are stored in
physical-time form, but their scaling beyond 44.1 kHz is an unverified
hypothesis. The model is offline, stateless, time-varying, permits the centered
post-filter, and has no automation, production real-time or host guarantees.
It neither incorporates Side injection nor adds bass compensation.

The primary comparison makes **no** per-file arrival, phase or gain fit and
does not align recordings after the fact. Relative residual is
`20 log10(RMS(model − reference) / RMS(reference))`. Full columns include the
first event and all recorded frames; the steady columns use complete event
windows after the first event only. The fitted comparison applies the **same**
origin 999.8559076 and full-range scale 999.9807554 samples, learned from
L05–L08 event 1/2 timing only, to every file. It is a globally constrained
phase/scale calibration, not separate per-file fitting; L09 is held out for
the timing fit, but these old captures do not provide a full held-out waveform
validation set.

| File | Nominal full residual dB | Nominal steady residual dB | Shared-fit steady residual dB |
|---|---:|---:|---:|
| L01 | −∞ | −∞ | −∞ |
| L02 | −138.33 | −138.47 | −138.47 |
| L03 | −138.33 | −138.47 | −138.47 |
| L04 | −138.33 | −138.47 | −138.47 |
| L05 | −15.51 | −61.07 | −50.96 |
| L06 | −14.97 | −54.46 | −44.40 |
| L07 | −15.31 | −32.90 | −39.44 |
| L08 | −15.22 | −39.28 | −35.47 |
| L09 | +2.98 | +2.98 | +3.01 |
| L10 | −19.73 | −59.22 | −49.16 |

Here −∞ means exact digital zero difference. The high full-recording errors
are dominated by the first response in low-rate modulated files; its cause is
not established. At L06 event 0 the model's left/right centroid errors are
approximately −3.03/+90.03 samples; event 1 errors are +0.00185/+0.00012.
At L09 event 1 they are approximately +5.12/−5.69 samples. The **positive**
L09 waveform residual means the error RMS exceeds the reference RMS. Applying
the common fitted timing parameters does not solve it. Strong residuals on a
few sparse impulses do not demonstrate continuous-signal fidelity or satisfy
the proposed −40 to −60 dB research target.

Full [waveform comparisons](chorus-reference-v0/all-models-waveform-results.csv),
[per-event centroids, signed areas and kernel errors](chorus-reference-v0/all-models-event-results.csv),
[signed sample coefficients](chorus-reference-v0/all-models-signed-coefficients.csv)
and [model settings](chorus-reference-v0/all-models-verification.json) are retained.
[Kernel examples](chorus-reference-v0/v0-kernel-examples.png) show the steady,
initial and 5 Hz cases without per-file alignment.
No human audition of this model has occurred.

## Next measurements and unresolved questions

The [measurement-input instructions](chorus-reference-v0/INPUTS-README.md)
contain the exact M01–M12 44.1 kHz table, S01–S06 native-rate table, stereo
transfer probes, required M05/M12 repeat and export instructions. The generated
archive `Chorus-Reference-Measurement-Inputs.zip` has SHA-256
`69610a12a18d7b8d6c2102a4d59cdc6b9b2a055ac1c7223536755dc27653b931`.
It contains 32 verified files: 20-second jittered trains at 44.1/48/96 kHz,
mono, dual-mono, L-only, R-only and antiphase routing probes, an 86-second
slow train, continuous and synthetic verification signals, individual event
manifests and a blank recording manifest. Trains have ≥2 seconds of silence
on each end, fixed per-rate seeds and single-sample impulses at −12 dBFS.
The 44.1 kHz slow train spans over 80 seconds between its first and last
impulses. The 48/96 kHz files are generated natively, not resampled.

Priority for future captures and analysis:

1. M01–M12: continuous phase coverage, startup versus later events, repeated
   initialization, the 5 Hz discrepancy, and the new 10%/75% settings.
2. S01–S06: physical-time versus fixed-sample or resampling behavior; no
   inference from the 44.1 kHz constants alone.
3. Left-only and right-only stereo-to-stereo plus their dry controls to identify
   both transfer-matrix columns; antiphase and mono-to-stereo as separately
   routed controls. Dual-mono is insufficient for channel identification.
4. Long isolated impulse, 997 Hz, bass, noise and multitone captures: kernel
   shape, feedback/tails, bass cancellation and modulation sidebands. Test
   gain/linearity, Mix sweep, automation and very-low-Rate separately.
5. Fit shared model parameters only on a specified training subset and score
   held-out settings, complete cycles and continuous captures. Retain raw,
   unaligned residuals and a single documented constrained phase alignment;
   do not use arbitrary per-file gain, delay or phase fits to hide errors.
   D-Mode remains a separate later investigation.

Apple's [public Chorus documentation](https://support.apple.com/en-bh/guide/logicpro/lgcef266d395/mac)
describes LFO-controlled delay, Intensity, Rate, D-Mode and Mix but does not
identify the internal algorithm; its [PCM bounce documentation](https://support.apple.com/en-am/guide/logicpro/lgcpb7e35135/10.7/mac/11.0)
documents version-dependent output settings. Both were accessed 2026-12-03.
The new capture instructions require the owner to record actual supported
values, version, D-Mode and routing. The original 0/0.5/1/5 Hz and
0/25/50/100% values were owner-confirmed in Rec_B; 10%, 75% and 0.05 Hz
remain unverified for the owner's current version.

## Candidate implementation boundary and test plan

The controlled-research rule in [ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
expressly limits accepted scope to REF8, SHORT4, SIDE8-200 and SIDE4-200 and
excludes external reference emulation. The present owner request authorizes offline system
identification and instructions, **not** a new plugin topology. Once the
reference is sufficiently identified, a new bounded nonshipping proposal and
human DSP/audio Architecture Review must specify the exact channel matrix,
delay trajectory, Rate and Depth/Intensity mapping, interpolation and
smoothing, state initialization, zero/transition behavior, permitted
semantic/automation changes, baseline, bounds, pre-install tests, artifact
labeling, audience, containment and restoration. The existing Chorus Rate
registry is 0.05–5 Hz, so external reference's measured zero-Rate case cannot simply be
exposed by changing an existing parameter range. At zero Depth a model with
zero excursion also changes the present residual-modulation semantics.

The existing Chorus delay ring allocates `ceil(0.030 * maxRate) + 8` samples
before power-of-two rounding (`ChorusEngine.cpp:15–16`). A 24.989 ms model
maximum at 44.1 kHz suggests nominal room, **not** a proof for future
sample-rate scaling, interpolation support, smoothing, automation, positive
source-time progression or other mappings. A proposed internal smoothing
operation at the oversampled Chorus rate must separately address Accepted
ADR-0003 and the DSP Graph/Signal Flow gate; an outside-wrap alternative must
address reconstruction, phase and latency. Preserve shared Dimensional state
and demonstrate unchanged Haas, Velvet and all four Dimensional modes.

The eventual validation must cover held-out trajectories and signed kernels,
unaligned/constrained residuals, channel transfer, continuous spectra and
pitch, sample-rate and oversampling behavior, initialization, repeated
captures, Amount-zero identity/history, Mix-zero reconstruction, default and
latency, ring bounds, finite/denormal recovery, automation and transitions,
real-time allocation/locking, state compatibility and platform gates. Tests
must include sensitive negative controls and define thresholds only after
baseline and held-out evidence. Subjective owner DAW comparison with external reference is
separate from numerical proxies. Production adoption additionally requires the
unchanged four-part compatibility exception, human Architecture Review,
release checklist and Level 5 acceptance; none has been granted here.

## Reproduction and evidence confidence

Requirements: Python 3, NumPy and SciPy. In this environment Python/NumPy/SciPy
versions and the generated archive hash are in the reproduction metadata.
From the repository root:

```bash
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-reference-v0/analyze_v0.py --all-models
python3 worklogs/chorus-reference-v0/test_chorus_reference_v0.py
python3 worklogs/chorus-reference-v0/generate_inputs.py --output /tmp/reference-inputs --zip /tmp/reference-inputs.zip
python3 worklogs/chorus-reference-v0/verify_inputs.py /tmp/reference-inputs --zip /tmp/reference-inputs.zip
```

The model test passed endpoint, static-kernel, mixing and finite controls,
with deliberate wrong-delay, interpolation and filter-order mutations detected.
The generated inputs passed 129 checks, including every SHA-256, sample rate,
impulse index/spacing, stereo routing, silence margins and ZIP integrity.
An independent second generation reproduced every per-file SHA-256. ZIP
container timestamps may differ between runs; individual generated file hashes
are the reproducibility comparison. The original archive, raw tables,
prior fitting code, per-file checksums and separate evidence snapshots are
preserved. This record uses the repository's **Verified / Partially Verified /
Unverified** terminology; measured behavior is scoped to the stated captures.
