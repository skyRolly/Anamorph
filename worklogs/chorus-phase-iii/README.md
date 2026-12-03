# Chorus Phase III — review evidence

This directory contains a human-review packet, standalone mathematical probes,
measurements and audition **proxies**. It contains no modified Anamorph
plugin or production DSP source. See the [Phase III worklog](../CHORUS_PHASE_III_INVESTIGATION.md)
and [architecture review packet](ARCHITECTURE_REVIEW_PACKET.md). The parent
worktree remains on the 14 ms shared investigation baseline; the actual 8 ms
reference is the separately preserved candidate HEAD
`4f1b15cd683561e8a76e58191abe8a46c080441e`.

## Owner listening and immutable references

`decode_owner_phase.py` verifies the prior blind key SHA-256
`6b3bb139552eca96f35b8f05a8b6081b7ec9c5388846e4ff66ce6addf5ebbd2e`
and writes `owner-phase-blind-decoded.csv` / `owner-phase-blind-summary.json`.
Ambiguous answers remain ambiguous. The original [Phase II evidence](../chorus-phase-ii/README.md)
and its `SHA256SUMS.txt` are unchanged.

The actual 14, 9 and 8 ms VST3 references and Pedalboard host are the same
fingerprinted Linux bundles listed in `../chorus-phase-ii/host-bass-provenance.json`.
The primary 8 ms final-head module SHA-256 is
`e0452b7571a84cfc154d035a43f14f7a578ca51aa9d8a3ccbe69e938ecbccdcc`.
The two nonshipping phase-only plugins from Phase II are historical controls,
not new Phase III candidates. Neither existing PR nor its branch is modified.

## Reproduction

All commands below run from the parent worktree root on Linux. The standalone
C++ control probes do not include JUCE or link into Anamorph. They were built
with Debian g++ 14.2.0, `-O3 -ffp-contract=off -fno-fast-math`; Python 3.12.14,
NumPy 2.3.5 and SciPy 1.17.0. The source files and measured binary hashes are
retained in `probe-provenance.json`, `slew-summary.json` and `SHA256SUMS.txt`.

```bash
mkdir -p /workspace/scratch/anamorph-chorus-phase-iii-probe
worklogs/chorus-phase-iii/compile_probe.sh /workspace/scratch/anamorph-chorus-phase-iii-probe
python3 worklogs/chorus-phase-iii/decode_owner_phase.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/slew_matrix.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/slew_rate_transition.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/filter_grid.py
python3 worklogs/chorus-phase-iii/filter_rates.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/impulse_models.py
```

The independently hosted reference and hybrid controls additionally require
Spotify Pedalboard 0.9.22 and the existing bundles. In this workspace:

```bash
export PYTHONPATH=/workspace/scratch/anamorph-chorus-07169286/host
export ANAMORPH_PHASE2_BUILDS=/workspace/scratch/anamorph-chorus-candidates/builds
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/host_stereo_bass.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/host_filter_endpoints.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/filter_automation.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/compare_reference_audio.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/make_review_audio.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/endpoint_audition.py
python3 worklogs/chorus-phase-iii/plot_phase3.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/verify_phase3.py
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7d4ff254382dfa781cc41c3cc03668dd87c4e49d5671b0b8b168cca3e0109f21 -->

Before rerendering, verify the split checkout from the repository root with
`sha256sum -c worklogs/chorus-split/SPLIT_EVIDENCE_SHA256SUMS.txt`. The Phase III
`SHA256SUMS.txt` is historical: this README and the architecture packet differ
from the original, and the external WAV archives are absent from this checkout.
Use the historical manifest with the original files and archives.

<!-- /coderabbit-ai-generated:v1 -->

`make_review_audio.py` creates temporary `review-labelled`, `review-width` and
`review-blind` directories and packages them; their WAVs are retained in ZIPs.
`verify_phase3.py` checks the separately retained ZIPs and does not need those
temporary directories. Rebuilding a probe on another compiler/platform may
change its binary hash; record the new toolchain and hash rather than treating
it as the original build.

## Measurements and scope

- `slew_reference.cpp`, `slew_matrix.csv`, `slew-steady.csv`,
  `slew-summary.json` and witnesses: 960 bounded delay-control cases plus an
  unbounded negative control. The model's clipped total delay increment has a
  provable positive source-time step for finite initialized states. It uses a
  double oscillator and is **not** the product's float clock or audio thread.
  `slew-rate-transition.json` is a variable-clock control, not an actual OS
  filter/crossfade/latency transition.
- `clock_reference.cpp` reproduces the current block-seeded float clock for
  the audio/impulse comparison models; it deliberately does not fix the
  separately tracked precision issue. `audio-clock-control.csv` and
  `clock-negative-control.npz` retain the initially poor double-clock
  percussion match and the improved reference-clock match as a non-vacuity
  control. These models still do not implement a plugin.
- `filter-grid.csv` screens 1st/2nd-order 60–200 Hz filters, dynamic mapping,
  and 90°/180° combined hypotheses using ideal delayed sines; it includes
  mono and independent stereo inputs. `host-stereo-bass.csv` captures the
  actual 14/9/8 VST3s and an unchanged full-wet 8 ms VST3 followed by an
  **external offline** 100 Hz difference filter. `host-filter-endpoints.csv`
  samples additional Amount/Depth endpoints using that same hybrid path.
- `filter-automation.json` and its NPZ compare an offline Amount-after-filter
  control with filtering an Amount-scaled difference, using an actual unmodified
  8 ms full-wet capture. The warm/cold and NaN controls show issues that a
  future internal implementation must address; they are not product defects.
  `filter-rate-response.csv` analyzes coefficient transfer at working rates,
  not actual OS processing. `filter-math.json` verifies one ideal linear
  complementary identity with identical filters and initial state.
- `impulse-models.csv` and `phase-iii-measurements.png` show separately
  modeled direct/wet timing, time-window energy and dynamic/filter controls.
  Frequency response, timing, stereo level and perceptual fusion are distinct.

## Audition proxies

The three labeled archives (the links open their preserved filenames and hashes; the audio archives remain outside this PR) — [transients and keys](EXTERNAL_AUDIO.md),
[voice and stereo](EXTERNAL_AUDIO.md), and
[bass](EXTERNAL_AUDIO.md) — contain actual
unmodified 14/9/8 ms VST3 references plus **clearly labeled offline models**
for dynamic/combined controls and a host-plus-external-filter LF control.
They include identical-setting and K-weighted-level-matched versions of
synthetic percussion, keys/pluck, piano-like, voice-like, pads, stereo
ensemble, bass transients, sustained sub-bass, and kick+bass. These files are
not actual modified-plugin candidates, even where they approximate the same
mathematics. K-weighted total level is not a guarantee of matched perceived
bass loudness.

[Width-matched proxies](EXTERNAL_AUDIO.md) contain baseline and candidate
files for every source, including bass. Candidate filenames prefixed
`UNMATCHED-` are deliberate best-effort outputs when no exact K-weighted
Side/Mid match exists within Amount 0–100%; `review-width-match.csv` records
all settings and residuals. A metric match is not proof of perceived width.

[Blind review proxies](EXTERNAL_AUDIO.md) contain 12 randomized, level-matched
pairs: four unchanged hosted 8 ms versus the hosted wet-plus-external-filter
proxy, four fixed versus dynamic **offline models**, and four combined 90°
versus 180° **offline models**. The [separate answer key](review-blind-key.csv)
reveals them. These are preliminary review sounds, not substitutes for the
owner's requested actual-plugin DAW audition after the architecture and
compatibility boundary is resolved.

[Full-Amount bass diagnostic](PhaseIII-Full-Amount-Bass-Diagnostic.zip) compares the unmodified actual
8 ms full-wet plugin with the same capture plus the offline 100 Hz difference
filter at Depth zero. Its five synthetic bass notes expose an endpoint dip and
boost; the archive includes original-level and broadband RMS-matched files.

No new macOS AU/VST3, Windows or Linux candidate build is available. The
previous 8 ms control builds remain available in the prior audition evidence.
All potential new builds retain the same plugin identity, so any future
approved audition must use isolated scanning, one copy at a time, disposable
project copies and a verified restoration procedure.
