# Chorus temporal fusion evidence

Nonshipping lab for the [owner investigation](../CHORUS_TEMPORAL_FUSION_INVESTIGATION.md) and [Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md). Production baseline `07169286357dee133e6e313cc4af9278047341fd`, originally clean branch `work`. Framework pin `d60b7a78030661574a615b586d9325ba7a7fa7dd` (JUCE 9.0.5). See [literature](LITERATURE.md) for external source provenance.

## Retained data

| File | Contents |
|---|---|
| `scenarios.json` | Plain settings for current and historical leaf, Release engine and AudioProcessor runs. Oversample field is an index 0/1/2/3 for Off/2×/4×/8×, converted to storage ID 1–4 at the processor. VST3 settings are derived from the matched OS-Off subset, with actual normalized reads in its identity file. |
| `leaf-identity.json`, `full-identity.json`, `vst3-identity.json` | Compiler, archive commit and exact blob hashes, invocation args, SHA-256 of the linked executable and its objects, and independently hosted bundle/parameters. Paths describe the original execution directory. |
| `baseline-impulses.csv`, `baseline-metrics.json`, `baseline-witnesses.npz` | 209 real capture groups, including 11 separately hosted VST3 renders, comparisons and per-configuration full-stream hashes. Compressed raw f32 pulse windows and waveform excerpts, delay/pitch witness tables, time domains and stereo metrics. |
| `candidate-pulses.csv`, `candidate-audio.csv`, `candidate-trajectories.csv`, `candidate-witnesses.npz` | Frozen 16-phase candidate impulse series, rendered audio metrics, motion/phase tests, raw frozen waveforms and sampled automation trajectories. Files tagged `-full` in the prototype case names use Amount 1. |
| `pitch-grid.csv`, `automation.json`, `interpolation.csv`, `filters.csv` | Steady and automated slope, detuning, stereo divergence, interpolation gain and error, and wet filter transfer/group delay. |
| `clock-projection.csv`, `leaf-cost.csv` | Float-phase projection and seven local leaf timing replicates per row. Linux x86-64 Xeon Platinum 8370C, GCC 14 with -O3, Haswell target and no contraction. Timings are for one stereo working frame, without format/OS/filter graph cost. Multiply by the working factor for an approximate per-host-frame leaf cost. Cloud contention and timer overhead limit predictive value. |
| `full-latency.tsv`, `validation.txt`, `*-tests.log.gz`, `build-clang.log.gz` | Reported engine/processor timing before and after each run, run provenance and retained baseline suite/build logs. The independent VST3 capture negotiated two channels at OS Off and does not directly query PDC. |
| `timing-and-pitch.png` | Hosted VST3 arrivals, 16-phase fixed-centre pulse spread, and analytical Rate/Depth example. |
| `SHA256SUMS.txt` | Checksums of all retained evidence files, including sources. |

Raw `baseline-witnesses.npz` keys are `group/case`. Pulse arrays are [16 pulses, frames, L/R]. Each retained window spans 65 ms from input onset, plus a 2 ms lead for windowed-sinc pulses. Unit pulse input amplitude is .25. Ramp witnesses are [time seconds, delay L/R ms, cents L/R], sampled ~0.5 ms apart for the retained data. Extrema in JSON use the full valid ramp index set. Raw ramp input is a periodic exactly representable linear ramp. Excluding startup, the periodic discontinuity and the largest delay guard allows `delaySamples = (input−output) / rampSlope` at unity wet. A centered two-sided 2 ms difference estimates slope and suppresses sample-coordinate float noise. Reported finite-rate measurements use the retained observation window, whereas the numerical projection measures first turn. Tone and noise witnesses are contiguous windows at offsets in the source. Transition captures use the 512 samples before the event and 120 ms after. Very low powers in dB use a −300 dB floor. For zero direct energy the resulting dB ratio is a sentinel and should be read as “direct absent.”

In native measurements early energy is summed before 6 ms and delayed energy from after 7.5 ms to 24 ms, including both channels. Impulse centroids are energy weighted. The wet peak is the largest magnitude within the delayed window. It may fall on either of two interpolation samples. Band-limited pulses give a better indication of energy-equivalent gain than a single-sample spike. At Phase=0 with frozen taps, the measured impulse equals the analytical three-arrival control sample for sample. LFO Rate=0 is internal to that probe. Frozen model rows use equal steps across phase and a 90 ms window from onset, including feedback decay through that window. Their phase spectrum covers 125 Hz–10 kHz and reports P90–P10 plus minimum magnitude. Those metrics do not assume time-invariant real audio. Group delay is from each wet filter's frozen response. Audition level matching is stereo ungated BS.1770-style K-weighted power at 48 kHz and, in the matched cohort, its broadband Side/Mid ratio. It is an electrical control subject to listening and per-band balance checks.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0373d60a13ebcb17042367c002f02e095f9b94191971b45b8d2f2dba355adde9 -->

## Reproduce

Use the repository root, a dedicated scratch directory and the pinned clean JUCE source. The fresh Linux Release build here used Ubuntu 24.04, Clang 22.1.8, Ninja and the same repository CMake. Native leaf probes used the outer Debian x86-64 GNU compiler. Choose storage outside the product build-discovery tree for ordinary replays. The original Cloud run temporarily used an isolated subdirectory of `build/` because its container mounts the checkout; the scratch tree was relocated after validation. Its binary/command identities retain the original paths. Avoid relying on the old CMake cache at a different path. Use dedicated XDG roots for the AudioProcessor and VST3 captures. State tests use the repository's disposable caller harness.

```bash
evidence="$PWD/worklogs/chorus-temporal-fusion"
base=07169286357dee133e6e313cc4af9278047341fd
lab="$(mktemp -d "${TMPDIR:-/tmp}/anamorph-chorus.XXXXXX")"
juce=/absolute/path/to/clean/JUCE-9.0.5
mkdir -p "$lab/baseline" "$lab/results" "$lab/probe-user/config" "$lab/probe-user/data"
git archive "$base" | tar -x -C "$lab/baseline"
cmake -S "$lab/baseline" -B "$lab/clang-release" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 \
  -DFETCHCONTENT_SOURCE_DIR_JUCE="$juce" -DANAMORPH_BUILD_TESTS=ON
cmake --build "$lab/clang-release" --parallel 2 \
  --target AnamorphTests AnamorphStateTests Anamorph_VST3

export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python3 "$evidence/run_probe.py" "$lab"
python3 "$evidence/run_probe.py" "$lab" --build "$lab/clang-release" --juce "$juce"
python3 "$evidence/measure.py" "$lab" prepare
"$lab/probe-head" "$lab/head.tsv" "$lab/head"
for revision in original v02 pre-recurrence recurrence; do
  "$lab/probe-$revision" "$lab/history.tsv" "$lab/$revision"
done
env XDG_CONFIG_HOME="$lab/probe-user/config" XDG_DATA_HOME="$lab/probe-user/data" \
  xvfb-run -a "$lab/probe-full" "$lab/full.tsv" "$lab/full" >"$lab/full-latency.tsv"

```

For a host-free replay, keep `"$lab/vst3"` absent, run the following analysis,
and skip the hosted replay below:

```bash
python3 "$evidence/measure.py" "$lab" analyze --out "$lab/results"
python3 "$evidence/models.py" "$lab/results" --audition "$lab"
```

For the independent host replay, complete the optional host setup in this
scratch directory before running either VST3 capture or `read_evidence.py`:

```bash
python3 -m pip install --no-deps --target "$lab/host" pedalboard==0.9.22
mkdir -p "$lab/pedal-config" "$lab/pedal-data"
env PYTHONPATH="$lab/host" XDG_CONFIG_HOME="$lab/pedal-config" XDG_DATA_HOME="$lab/pedal-data" \
  python3 "$evidence/vst3_host.py" \
  "$lab/clang-release/Anamorph_artefacts/Release/VST3/Anamorph.vst3" "$lab"

python3 "$evidence/measure.py" "$lab" analyze --out "$lab/results"
python3 "$evidence/models.py" "$lab/results" --audition "$lab"
# Add the real VST3 baseline to the audition archive when the host is available.
env PYTHONPATH="$lab/host" XDG_CONFIG_HOME="$lab/pedal-config" XDG_DATA_HOME="$lab/pedal-data" \
  python3 "$evidence/vst3_host.py" \
  "$lab/clang-release/Anamorph_artefacts/Release/VST3/Anamorph.vst3" "$lab" --audition
cp "$evidence/read_evidence.py" "$lab/results/"
python3 "$lab/results/read_evidence.py"
```

The native timing and regression checks can run independently of Pedalboard:

```bash
c++ -std=c++23 -O3 -march=haswell -ffp-contract=off -I"$lab/leaf-head" \
  "$evidence/clock_cost.cpp" "$lab/leaf-head/ChorusEngine.cpp" -o "$lab/clock-cost"
"$lab/clock-cost" >"$lab/results/clock-projection.csv"
"$lab/clock-cost" cost >"$lab/results/leaf-cost.csv"

"$lab/clang-release/AnamorphTests_artefacts/Release/AnamorphTests"
xvfb-run -a python3 "$lab/baseline/tests/state_isolation_tests.py" --full-suite -- \
  "$lab/clang-release/AnamorphStateTests_artefacts/Release/AnamorphStateTests"
```

`read_evidence.py` checks the retained 209-capture independent-host scope and requires the VST3 captures. Verify retained checkout files before rerendering with the
[current split manifest](../chorus-split/SPLIT_EVIDENCE_SHA256SUMS.txt);
the local `SHA256SUMS.txt` is the historical record.


<!-- /coderabbit-ai-generated:v1 -->

A different compiler/BLAS/host can yield minor differences, especially lab floating-point state, hashes, interpolation boundary values and timing. Recalculate numeric summaries from the new output rather than expecting build hashes to be portable. Snapshot-check the host-hidden OS index before comparing. An exploratory first wrapper run accidentally set zero-based values into the one-based state field. The runner now checks the decoded configuration, and the corrected wrapper runs are the retained evidence. The first CMake configure also mixed GCC's C and Clang's C++ diagnostics for JUCE's helper. The retained fresh Release uses Clang for both.

### Audition archive

`models.py --audition` writes a 48 kHz stereo PCM archive including a per-file settings/gain manifest. Lab clips are labeled by stimulus, Amount, Depth, Rate, design and matching. The `baseline-14` audition is the double model of the original voice. The supplied archive also has four level-matched `production-vst3` references from the actual immutable plugin at A=.5, Depth=.5, Rate=.5. The host identity retains raw-render hashes and model residuals. Actual engine and hosted impulse acquisitions remain in the baseline witnesses. Primary comparisons are 14/9/8 ms on percussion, keys/pluck, voice-like and stereo-pad, with dry and other candidates included. The level pair matches K-weighted energy. The level-and-Side pair also applies a constant Side gain to match the baseline proxy, and all members use common extra headroom. Compare names through a randomized player or external labeling before scoring. Route headphone, loudspeaker and mono tests as separate trials. **Level 5 pending**. The fixtures are synthetic and the package has no third-party recordings or commercial effect audio.
