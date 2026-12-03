# Chorus Phase II reproduction package

Developer research evidence, not shipping code or Level 5 acceptance. See the
[Phase II worklog](../CHORUS_PHASE_II_INVESTIGATION.md) and
[literature register](LITERATURE.md). This local branch is based on
`99c92de3795babfdca0af67d80b9a22343de35bb`; it contains no `src/**` changes.

## Inputs and provenance

- `Rec_B.zip` is the owner's original archive. Its SHA-256 and each enclosed
  WAV hash are in `reference-SHA256SUMS.txt`. Each file is stereo 24-bit PCM,
  44.1 kHz, 882,000 frames. The owner confirmed the L01–L10 settings table
  in the request. external reference version, D-Mode and routing remain unknown.
- `original-blind-key.csv` is the prior audition key. Its SHA-256 is
  `5ccbc57481b76049d2f6f82726691e010df6a9401f32f161f8a8162997221a44`.
  `decode_blind.py` produces `owner-blind-decoded.csv` without assigning a win
  to ambiguous responses.
- `host-bass-provenance.json` records actual Linux VST3 fingerprints, 48 kHz,
  128-frame host, and software. The 14 ms control binary SHA-256 is
  `d19ef8ced3cfbdfc2b5dcca9deac5f884de1ce18fe46a5a46129e2ee95b2cf45`;
  final 9 ms is `eecdaa45c87d5982a6ba904a86c29350a35fec29953ee957a4f82502342b0687`;
  final 8 ms is `e0452b7571a84cfc154d035a43f14f7a578ca51aa9d8a3ccbe69e938ecbccdcc`.
  They correspond to the previously validated 14 ms control and final-head
  CI candidate builds, respectively. The additional phase-only scratch builds
  are identified separately in `phase-plugin-build-provenance.json`; their
  90° control is the local 8 ms build from `17ca090e`, whose `src/**` and
  CMake match final head `4f1b15cd`. Prior platform test/latency and
  unaffected-algorithm controls are retained in the candidate PRs.
- Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8; Spotify
  Pedalboard 0.9.22 for hosted captures. Linux x86-64 kernel 6.18.64.
  Source is reproducible mathematical code, not an audio-thread implementation.

## Reproduction

Run from the Phase II worktree root. The initial PCM and analytical commands consume only the
supplied archive, previous key and retained reference CSVs; no proprietary
application or plugin is required. `prototypes.py` imports the unchanged Phase I
`models.py` and `measure.py` in the adjacent directory.

```bash
python3 worklogs/chorus-phase-ii/analyze_reference.py
python3 worklogs/chorus-phase-ii/reference_theory.py
python3 worklogs/chorus-phase-ii/reference_sampled_spectrum.py
python3 worklogs/chorus-phase-ii/fit_reference_waveforms.py
python3 worklogs/chorus-phase-ii/interpolation_fit.py
python3 worklogs/chorus-phase-ii/decode_blind.py
python3 worklogs/chorus-phase-ii/filter_response.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/prototypes.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/waveform_sidebands.py
python3 worklogs/chorus-phase-ii/automation.py
python3 worklogs/chorus-phase-ii/plots.py
```

The hosted scripts additionally require Pedalboard and the same three VST3
bundles. Set `ANAMORPH_PHASE2_BUILDS` to a directory with
`14ms/Anamorph.vst3`, `final-head-9ms/Anamorph.vst3`, and
`final-head-8ms/Anamorph.vst3`. In this workspace the default resolves to
`/workspace/scratch/anamorph-chorus-candidates/builds`. The package is available
at `/workspace/scratch/anamorph-chorus-07169286/host` in this environment.
Set `PYTHONPATH` to a compatible Pedalboard installation elsewhere. These
commands create no plugin or shipping source changes:

```bash
export PYTHONPATH=/workspace/scratch/anamorph-chorus-07169286/host
export ANAMORPH_PHASE2_BUILDS=/workspace/scratch/anamorph-chorus-candidates/builds
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/host_bass.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/host_filter.py
python3 worklogs/chorus-phase-ii/gain_review.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/make_audition.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/width_match.py
export ANAMORPH_PHASE2_PHASE_LAB=/workspace/scratch/anamorph-chorus-phase2-build
export ANAMORPH_PHASE2_PHASE_BUILDS="$ANAMORPH_PHASE2_PHASE_LAB/builds"
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/measure_phase_plugins.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/measure_phase_cost.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/make_phase_audition.py
python3 worklogs/chorus-phase-ii/package_phase_builds.py
OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-ii/verify.py
```

`verify.py` checks archive integrity, expected PCM controls, the negative 5 Hz
model result, blind decoding, bounded model delays and zero-Amount algebra,
the reference model against the actual hosted LF control, and the generated
WAV packages' CRC and level matching. These are research checks, not production
self-tests or an architecture approval. Replaying the full product gates is
required if a real DSP change is subsequently approved.

## Retained data

- `reference-summary.json`, `reference-arrivals.csv`, `reference-kernels.csv`,
  `reference-area.csv`, `reference-sampled-impulse-spectrum.csv`: decoded sparse PCM, including first event and truncated
  final-window flags. `reference-waveform-fit.json`, `reference-waveform-models.csv`
  and `kernel-model-fits.csv`: generic competing hypotheses, not identification.
- `host-bass.csv`: 14/9/8 actual hosted results. `host-filter-bass.csv`:
  unchanged 8 ms host followed by offline difference or wet-only filtering.
  The filters are not inside an actual plugin. Both use individual sine inputs,
  two complete nominal LFO cycles and a one-second pre-roll.
- `prototype-designs.json`, `prototype-bass.csv`, `prototype-impulses.csv`,
  `prototype-modulation.csv`, `prototype-audio.csv`,
  `prototype-automation.csv`, `waveform-sidebands.csv`, `frozen-filter-response.csv`, and
  `width-match.csv`: isolated models, phase controls, hypothetical automation,
  frozen response and matching limitations. `phase-ii-comparisons.png` plots
  selected figures and labels host, external-filter and model paths separately.
- `gain-review.csv`: same-toolchain hosted 14/9/8 check for the PR review's
  100%→50% settled Amount observation.
- `phase45-source.patch`, `phase180-source.patch`, `phase-plugin-build-provenance.json`,
  `phase-plugin-results.json`, `phase-plugin-bass.csv`,
  `phase-plugin-impulses.csv`, `phase-plugin-trajectories.npz`, and the
  non-authoritative local `phase-plugin-cost.csv`: two actual
  nonshipping Linux VST3 phase controls, same-toolchain isolated from the PRs.
  The 180° compiled source retains the old 90° comment in its scratch-only
  snapshot; the modified expression and measured trajectory are explicit.
  The control's host-reported latency is measured at OS Off only. The plugin
  archive includes exact source snapshots, license notices and build hashes.
  `build_phase_plugins.sh` can reproduce these in a new scratch directory
  using a local repo, JUCE checkout and the documented container image; it
  requires that the destination not already exist. A replay builds its control
  from final 8 ms head rather than the original `17ca090e` build; set
  `ANAMORPH_PHASE2_CONTROL_SOURCE=4f1b15cd683561e8a76e58191abe8a46c080441e`
  before packaging that new replay, so provenance stays accurate.

## Audition

`Anamorph-Chorus-Phase-Plugin-WAVs.zip` contains actual hosted 8 ms 90°,
45° and 180° plugin outputs. `Anamorph-Chorus-Phase-Plugin-Blind.zip` contains
12 randomized, level-matched 90° versus one alternative pairs; the separate
`phase-plugin-blind-key.csv` is the answer key. The 45°/180° source change
is confined to conventional Chorus's right-channel delay expression; its
code and complete source fingerprints are retained. These are synthetic
4-second materials, not final musical acceptance.

`Anamorph-Chorus-Phase-Controls-Linux-Experimental.zip` contains three Linux
x86-64 VST3s with the **same plugin identity**. Close the DAW, test only one
copy at a time in an isolated plugin path, use disposable project copies,
and restore the prior plugin afterward. They are not macOS AU/VST3 builds;
use the WAVs on macOS. They are nonshipping, not full-validation artifacts.

`Anamorph-Chorus-Phase-II-Audition.zip` contains synthetic percussion,
keys/pluck, voice-like, pad, stereo-ensemble and 55 Hz bass material. It
contains original-level and separately K-weighted-level-matched renders.
`host-8ms` is the unchanged actual candidate; `host-8ms-plus-offline-…` is
that output followed by an external filter and is **not** a modified plugin.
All `model-*` files are offline mathematical prototypes; compare them with
`model-phase-90`, not as though their engines were identical to the VST3.
The archive's manifest records each gain and common per-source headroom.

`Anamorph-Chorus-Phase-II-Width-Matched.zip` contains separate offline model
pairs with per-source Amount adjusted to match K-weighted Side/Mid and total
level. It intentionally omits cases that cannot match at Amount 0–100%; see
`width-match.csv`. An equal numeric ratio is not a perceptual match and the
adjusted Amount changes the effect. Listen to the equal-setting material too.
The packages are labeled, not blind; do not infer a winner from filenames or
assume that a level or width proxy establishes fusion.

The files are nonshipping experiments. Use headphones and loudspeakers, mono
fold-down, transient-rich and sustained material. The owner may compare a
future approved actual-plugin prototype separately in disposable sessions;
these renders do not grant Level 5 acceptance or resolve compatibility.

## Execution notes

The phase build's initial patch-output redirection referenced the older checkout
and failed because that evidence directory did not exist there; the retained
patch was then written in this isolated worktree. The older checkout was not
modified. The initial packager invocation used an unsupported `gzip.open`
`mtime` argument; it was corrected to `gzip.GzipFile` and rerun. The existing
`check-docs.py` emits Python invalid-escape SyntaxWarnings, but its self-test
and documentation scan pass. These observations did not establish a DSP defect.
