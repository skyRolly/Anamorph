# Anamorph Chorus experimental comparison

## Scope and identity

Draft PRs [#251, 9 ms](https://github.com/skyRolly/Anamorph/pull/251) and
[#252, 8 ms](https://github.com/skyRolly/Anamorph/pull/252) are siblings
against `main`. Both contain the immutable shared investigation commit
`99c92de3795babfdca0af67d80b9a22343de35bb`. The 14 ms source and build control
is `cd665d1cfe2af41a6eb4d544122147be4c9f19c8`, which has identical source,
tests and CMake inputs to the shared commit. The only differing DSP line
for the candidates is the conventional arm of `baseMs`, which is either
`9.0f` or `8.0f`. The maximum-Depth ranges are 3–15 and 2–14 ms.
[Direct DSP diff](9ms-to-8ms-source.diff)

**Level 5 and final selection are pending.** The captured audio and binary
artifacts are available in the [audition evidence branch](https://github.com/skyRolly/Anamorph/tree/30fad5c92c31da56d4d8e01891fac838ec1b7e60/worklogs/chorus-centre-audition).

The local Linux VST3s were built in Release with Ubuntu Clang 22.1.8,
JUCE `654bdbc7a9db0dae90849b44abe91f339e9f0768` and the same Ninja
configuration. Hosted binary commits are `b0c34a0a147b5cb788d5ead4d591a452a97d776f`
for 9 ms and `17ca090ef84e8a8fa7631fd4c306fd1d9d2441b9` for 8 ms.
Their source and CMake inputs match the subsequent test-fixture heads.
VST3 module information matches the 14 ms build byte for byte.

## Hosted figures

All measurements below use actual VST3 outputs. The primary setting is
Amount 50%, Depth 50% and Rate 0.5 Hz. The control and both candidates ran
in the same independent host at 48 kHz and 128 frames, OS Off.
Direct peaks occurred at 0 ms in both channels at the exact expected
amplitude, 0.125 for the 0.25 impulse at 50% Amount.

| Hosted VST3 metric | 14 ms | 9 ms | 8 ms |
|---|---:|---:|---:|
| Median impulse spread (ms) | 7.05 | 4.47 | 4.15 |
| Observed wet peak times (ms) | 10.52 to 17.48 | 5.52 to 12.48 | 4.52 to 11.48 |
| Mean energy in wet arrivals (%) | 41.21 | 39.94 | 40.99 |
| Mean energy at or after 12 ms (%) | 27.62 | 8.55 | 0.00 |
| Maximum simultaneous wet L/R tap difference (ms) | 4.950 | 4.950 | 4.950 |
| Default pitch range (cents) | -19.18 to 18.97 | -19.18 to 18.97 | -19.18 to 18.97 |
| Pitch range at Rate 5 Hz, Depth 100% (cents) | -361.66 to 298.94 | -361.66 to 298.94 | -361.66 to 298.94 |
| Maximum sampled pitch difference vs 14 ms (cents) | 0.000 | 0.022 | 0.022 |
| Median impulse-spectrum 90th–10th percentile (dB) | 15.86 | 15.78 | 15.83 |
| K-weighted Side/Mid difference vs 14 ms across five clips (dB) | 0.00 to 0.00 | -0.12 to 0.75 | -0.18 to 0.24 |
| Stereo correlation difference vs 14 ms across five clips | 0.000 to 0.000 | -0.089 to 0.015 | -0.031 to 0.020 |
| Mono fold-down RMS difference vs 14 ms across five clips (dB) | 0.00 to 0.00 | -0.77 to 0.27 | -0.33 to 0.29 |
| Median local process CPU time per 4 s clip (ms) | 15.45 | 15.28 | 15.42 |

The timing distribution covers 16 LFO time positions at each setting.
The primary spread is about 36.5% smaller at 9 ms and 41.1% smaller at 8 ms.
The retained wet energy, similar spectral ripple and stereo metrics show
the effect still measures as a moving, stereo delayed contribution.
Spectral peaks and notches shift when the tap gets shorter. The original
offline frozen comparison used different interpolation phases, so its
spread and late-energy values differ slightly. Level 5 listening is pending.

The raw record also covers Amount 25/50/75% at Depth 0/50/100% for all three
binaries and retains the pitch/depth/Rate control traces. The direct window
ends at +0.8 ms and the delayed window begins at +1.25 ms. Even the nominal
2 ms minimum remains inside the delayed window. The separate full-wet
ramp measures inter-channel offset and pitch on the same phase grid.

## Preservation and test calibration

Hosted Amount-zero and transparent-default outputs match the 14 ms control
bit for bit. At a neutral configuration, the stereo capture's largest
difference from the input is ordinary, baseline-identical float rounding.
Mix-zero at OS Off nulls exactly. Twenty-four other hosted controls are byte
identical across builds, including all four Dimensional styles, Haas and
Velvet Noise across LR and M/S and two Amount values.

The existing Level Match re-prepare test requires the published measurement
to be at least 0.3 dB stale after a live Depth edit. The original 250 Hz test
tone measured just 0.015 dB at 9 ms. The actual flush and restored output
assertions still passed. The same 175 Hz right-channel tone on both branches
makes this test discriminatory again. Offsets at 14, 9 and 8 ms measured
4.46, 4.10 and 3.65 dB respectively. The published level moved less than
0.004 dB before each edit. The thresholds, restore controls and other test
programmes are retained. This calibration changes test inputs only.

Same-toolchain engine dumps retained all 24 Dimensional, Haas and Velvet
hashes across four oversampling factors and LR/M/S modes. Eight Chorus
hashes changed. All 32 latency values were identical. Four of five transition
audio hashes were identical and the algorithm/oversampling transition changed
where it exercises Chorus. All transition latency traces remained identical.

The corrected test fixture heads are `21e5bfd631d31ab89687766ee5fe0d3ec9bf1a58`
for 9 ms and `b4fbbbad3a81927156e363ea1e53ad5a21fb33fa` for 8 ms.
Each passed 5,831 DSP checks locally. Each candidate's corresponding hosted
source passed 16,556 state checks and all six VST3 pluginval strictness-10
passes. The local 9 ms third deterministic pass had two exit-139 crashes,
which the repository runner classified as the known X11/XEmbed editor flake.
It passed on the third allowed attempt. The local 8 ms passes succeeded on
their first attempts. The 9 ms full platform matrix passed at `21e5bfd6`. On the earlier
`17ca090e` 8 ms run, the Linux, Windows and macOS native jobs passed.
Its sanitizer and TSan jobs encountered dependency-install failures and were
retried separately. Current-head CI results are linked from the Draft PRs.

Allocated delay buffers per leaf instance at 44.1, 48, 96 and 192 kHz are
128, 128, 256 and 512 KiB respectively in all builds. CPU time above includes
host and buffer copy overhead, with run-to-run data retained. It cannot
quantify cost in other DAWs or on macOS. The existing DSP suites exercise
zero-Amount behavior, oversampling-path ownership, reset and transition
behavior, nonfinite recovery and real-time allocation contracts.

## Status

Both candidates remain experimental. Existing Chorus user and factory
presets, sessions, automation and A/B slots can render differently even
though they load the same state. Vocal Air and Tape Chorus are affected
voicings. Production compatibility, human Architecture Review, the Release
Compatibility Checklist, Level 5 and final owner selection remain pending.
The source records retain the pre-existing Mid-policy discrepancy and the
separate LFO clock, extreme pitch and automation findings.

[Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/experiment/chorus-centre-9ms/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md) · [Install and listen](https://github.com/skyRolly/Anamorph/blob/30fad5c92c31da56d4d8e01891fac838ec1b7e60/worklogs/chorus-centre-audition/INSTALL-AND-LISTEN.md)
