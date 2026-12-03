# Chorus 14/9/8 ms production-path evidence

This experiment changes the conventional centre constant on two sibling
branches. The source model and independent findings are in the shared
[Chorus investigation](https://github.com/skyRolly/Anamorph/blob/99c92de3795babfdca0af67d80b9a22343de35bb/worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md).
The branch-level decisions appear in [Draft PR #251](https://github.com/skyRolly/Anamorph/pull/251)
and [Draft PR #252](https://github.com/skyRolly/Anamorph/pull/252).

## Retained data and audition downloads

The CSV files contain per-setting and per-phase figures, the compressed NPZ
contains the impulse and sampled trajectory witnesses, and the JSON records
the build fingerprints, hosted control hashes and engine dump comparison.
The retained logs include the first 9 ms fixture failure and the later
calibrated test results. The [comparison](COMPARISON.md) summarizes them.

The [audition evidence branch](https://github.com/skyRolly/Anamorph/tree/30fad5c92c31da56d4d8e01891fac838ec1b7e60/worklogs/chorus-centre-audition)
retains individually named macOS, Windows and Linux experimental builds,
the labeled 14/9/8 ms WAV archive, randomized 9/8 ms blind pairs and their
separate answer key. Its [checksums](https://github.com/skyRolly/Anamorph/blob/30fad5c92c31da56d4d8e01891fac838ec1b7e60/worklogs/chorus-centre-audition/SHA256SUMS.txt)
and installation guide identify the build commits and preserve plugin identity.

## Procedure

1. Copy this evidence directory to a scratch directory named `evidence`.
   Use Git worktrees named `common`, `9ms` and `8ms`. Point them at the
   commits recorded in the comparison report. Clone pinned JUCE into
   `juce` and check out `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
   Put the C++ source and tests of the immutable main control into
   `native/src` with `git archive cd665d1cfe2af41a6eb4d544122147be4c9f19c8`.
   The shared experiment baseline adds developer documents only.
2. Run the following configure and build from the experiment directory in
   the image documented in `native-toolchain.txt` with that directory
   mounted at the same path. Both compilers use Clang 22.1.8.

   ```sh
   cmake -S native/src -B native/build -G Ninja -DCMAKE_BUILD_TYPE=Release \
     -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 \
     -DFETCHCONTENT_SOURCE_DIR_JUCE="$PWD/juce" \
     -DANAMORPH_BUILD_TESTS=ON -DANAMORPH_BUILD_DSPDUMP=ON
   cmake --build native/build --parallel 2 --target Anamorph_VST3 \
     Anamorph_Standalone AnamorphTests AnamorphStateTests AnamorphDspDump
   ```

3. Run `bash evidence/build_candidates.sh` from the host. It saves the
   baseline output, asserts exactly which source/test paths differ
   from main, and builds each candidate with the same compiler switches.
   Cache the locked pluginval release as documented by the repository.
   Run `bash evidence/validate_release.sh <14ms|9ms|8ms>` in the same Linux
   image for each variant. The `validation-*.tsv` files hold exit codes.
   The candidate runs execute both three-pass pluginval modes at strictness
   10. The normal DSP suites also run the focused centre test.
4. Run the following host scripts under Python 3.12 with NumPy 2.3.5, SciPy
   1.17.0, and Spotify Pedalboard 0.9.22. The historical helper sources
   `measure.py` and `models.py` are retained on both branches.

   ```sh
   export PYTHONPATH="$PWD/common/worklogs/chorus-temporal-fusion"
   python3 evidence/measure_vst3.py --builds builds --evidence evidence --audition audition
   python3 evidence/check_wrapper_controls.py --builds builds --out evidence/wrapper-identity.json
   python3 evidence/compare_dumps.py --repo common --logs logs --out evidence/dump-identity.json
   python3 evidence/summarize.py --evidence evidence --table evidence/metrics-table.md
   ```

## Method and interpretation

- Unit impulses at 16 times separated by 125 ms cover one default LFO turn.
  The VST3 captures are at 48 kHz, 128 frames, OS Off, LR stereo with identical
  L/R impulses, and neutral processing around Chorus. The fixture covers
  Amount 25/50/75% by Depth 0/50/100%. The ±0.8 ms direct and +1.25 to +24 ms
  wet windows were set to separate even the 2 ms candidate taps. Spread and
  late energy use the full captured window. Late energy is at or after
  +12 ms. Both channels contribute to the energy.
- Impulse-spectrum ripple is a local coloration proxy from each snapshot
  over 125 Hz–10 kHz. This is a time-varying processor. These spectra cannot
  predict the sustained response or the onset of perceptual separation.
- A full-wet ramp recovers simultaneous delay offsets and pitch derived
  from a centred 2 ms delay derivative. Reset edges and startup are
  omitted. The witness is sampled every 24 frames within valid ramps.
  Nominal phase, excursion, clock code and slope are shared between builds.
  The sampled pitch trajectory has finite floating-point differences.
- Stereo correlation, mono fold-down, K-weighted Side/Mid and matching
  gains are measured on the actual clip renders. The five primary clips
  use identical parameters. The blind package is level matched and leaves
  the original Width controls in use. The figures are listening proxies.
- Local CPU process-time samples include host overhead, CPU load and the
  stereo buffer copy. This is a relative smoke measure. The leaf's two
  power-of-two buffer allocations follow the existing prepare expression.
  The engine suite verifies allocation and transition invariants. The
  independently hosted comparisons are stereo at OS Off, while engine
  dumps and the full test suites cover factor-only PDC, scheduler
  transitions and other sample rates.
- The session retains the same IDs, parameter bytes, plugin identity and
  schema. Either experimental branch can play back an existing Chorus
  configuration with altered wet timing and coloration. Vocal Air and Tape
  Chorus are included in that audible compatibility scope.
- The earlier modeled measurements and 14 ms investigations remain intact.
  This packet identifies a new actual production-path witness at the
  same-toolchain 14 ms control. Level 5 manual listening remains pending.
