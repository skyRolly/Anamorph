# Owner-authorized Chorus experiments — execution record

**Classification:** nonshipping research. Production Chorus remains 14 ms;
ADR-0077 is Proposed, and Level 5 and production compatibility remain pending.
The owner reviewed and authorized the bounded workflow and the one-state Side
amendment in [ADR-0078](../docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md).
No additional independent reviewer is implied. Governance is isolated in
`research/chorus-experiment-governance` at
`a49994f3` (the original approval plus the owner-authorized public-hosting amendment). Its research-only integration
with the immutable 8 ms candidate is `5e6c1f9c3ce5f77626c977eeef2d46dc539f52a8`.
No governance or DSP work was merged into production.

| Research candidate | Branch | Source commit | Mapping / processing |
|---|---|---|---|
| REF8 | `research/chorus-authorized-base` | `5e6c1f9c3ce5f77626c977eeef2d46dc539f52a8` | Original 8 ms source from `4f1b15cd683561e8a76e58191abe8a46c080441e`; source tree identical. |
| SHORT4 | `research/chorus-short4` | `38dc5923e362739f5caefe30dd9feb4a3c1d783d` | 4 ms; excursion `0.3 + 1.7 * Depth` ms. |
| SIDE8-200 | `research/chorus-side8-200` | `8e23dbdb387db3c83154f56a1bca777a73756dd7` | 8 ms original excursion; one 200 Hz high-pass on generated Side. |
| SIDE4-200 | `research/chorus-side4-200` | `81616ce40f12239593563de62d6535ec20218616` | 4 ms SHORT4 excursion; same Side processing. |

The Side implementation's outputs use one common effect sample with opposite
signs, adding to the original stereo input. Its working-rate filter stays warm
at Amount zero; the parked output remains bit-identical to input. Dimensional
retains the original parked path. This changes conventional Chorus Amount
semantics for research. The owner has explicitly accepted the known
Side-cancellation and ideal mono-cancellation risks for research; neither is
an engineering-safety waiver or evidence of musical quality.

## Evidence and live status

The detailed machine-readable measurements and reproducible programs are in
[chorus-owner-authorized](chorus-owner-authorized/). The earlier Phase I–IV
records and checksum manifests remain untouched in the separate investigation
worktree. Owner listening is not final Level 5 acceptance.

At 48 kHz, OS Off, Amount/Depth 50%, Rate 0.5 Hz, the actual newly built VST3
REF8 reproduces −7.045 dB stereo power and −9.579 dB mono RMS at 60 Hz. SHORT4
measures −2.757 / −2.852 dB at 60 Hz but −10.320 / −12.997 dB at 120 Hz.
This is a controlled mono-input, two-cycle measurement, not a listening result.
[Raw values](chorus-owner-authorized/host-ref-v-short.json).

A same-toolchain leaf stimulus, four Dimensional modes, resets and an
Amount-zero/re-engagement segment produced the same four floating-point output
hashes for all candidates. Its 128 trajectory cases per candidate covered
44.1–192 kHz, 1x/2x/4x/8x working rates, eight initial phases and simultaneous
step changes of Amount, Depth and Rate. The minimum sampled source-time step
was 0.5000 samples for the 8 ms laws and 0.8296 for the 4 ms laws, with valid
ring headroom; this finite block-size-one matrix does not establish every
automation or OS-transition case. [Source and raw data](chorus-owner-authorized/leaf_safety.cpp).

REF8's Linux full DSP suite passed 5,831 checks, the state-isolation full suite
passed 16,556 checks, and VST3 pluginval strictness 10 passed three
deterministic and three randomized runs. These results apply only to that
specific build and platform.

SHORT4 independently failed two existing DSP checks and three existing state
checks, and is **not installable**. The DSP wet-snap test's 200-block
asymptotically settled reference stalls about 0.00183 sample short of its
Depth target; the shorter delay makes its output differ by up to 0.00085 in an
independent diagnostic, exceeding the unchanged `1e-5` test. The second DSP
check's fixed stimulus moves 0.0202 dB in the half-second before the edit,
violating its existing <0.01 dB settled premise. The state failures assume a
256-frame block is shorter than every Chorus tap; SHORT4's tap arrives within
that block. The state reset/fresh comparisons were bit-identical at the tested
OS settings, but this does not turn the failing suite green. No assertion,
tolerance or gate was disabled. [Fixture diagnostic](chorus-owner-authorized/snap_fixture_diagnostic.cpp).

Build provenance: `rolly-linux-dev:ubuntu24.04-clang22`, image
`sha256:a160ef99fd80eb50a0ea0ac01ae54f92abf3b83ea98d040da610b366acb36932`,
Clang 22.1.8, CMake 3.28.3, Release, pinned JUCE 9.0.6 commit
`654bdbc7a9db0dae90849b44abe91f339e9f0768`. Linux VST3 binaries retain the
plugin identity and were stripped before pluginval. Mac AU/VST3 artifacts and
platform gates run through the owner-authorized public GitHub Actions route.
The earlier attempt to create a private research repository received `Resource
not accessible by integration (createRepository)`. The owner then explicitly
superseded private hosting only for these experiments; see ADR-0078. No
experimental binary is represented as approved for installation.

The focused Chorus-only tests also ran under Clang AddressSanitizer and
UndefinedBehaviorSanitizer: SHORT4 53 checks, SIDE8 and SIDE4 809 each, zero
failures. These focused probes do not substitute for the repository's full
sanitizer, RealtimeSanitizer, ThreadSanitizer, valgrind or platform gates.

## Public research drafts

The owner approved public research hosting while retaining all safety and
production boundaries. The three independent Draft PRs target `main`:
[SHORT4 #253](https://github.com/skyRolly/Anamorph/pull/253),
[SIDE8-200 #254](https://github.com/skyRolly/Anamorph/pull/254), and
[SIDE4-200 #255](https://github.com/skyRolly/Anamorph/pull/255). REF8
remains [#252](https://github.com/skyRolly/Anamorph/pull/252). All remain
nonshipping, mutually exclusive alternatives, with auto-merge disabled.
The experimental branches label CI artifacts `EXPERIMENTAL-NONSHIPPING-
UNVALIDATED`; an artifact is not approved for owner installation while any
required pre-install gate is failed or unavailable.

SHORT4 Linux pluginval strictness 10 passed deterministic 3/3; randomized
pass 3 crashed during editor automation after three allowed attempts. A full
repeat of all three randomized passes subsequently succeeded; the earlier
crashes and their unresolved cause remain recorded. SIDE8's full Linux DSP
suite failed one Level Match stimulus premise; its state suite failed three
assertions that assume the prior crossfade law. These outcomes remain blockers,
with no disabled or weakened tests.

SIDE8 Linux VST3 pluginval strictness 10 passed three deterministic and three
randomized passes on the stripped local binary. SIDE4's independent full DSP
suite failed two checks and its state suite failed three of the same early
Chorus assertions; its reset-vs-fresh comparisons remained bit-identical for
the tested OS Off/2x and Amount 0.7/1.0 cases. These results do not waive
any failing test or demonstrate platform acceptance.

## Actual-plugin audition renders

The following local archives contain 48 kHz/24-bit WAVs rendered through the
four Linux VST3s with the same user settings, not offline Chorus models. Sources
are synthetic, including piano-like and voice-like material. These files are
for research listening; they are not installable plugins or Level 5 acceptance.

| Archive | SHA-256 |
|---|---|
| `Actual-VST3-Labeled.zip` | `24411977d8bdf93239d76ca5a3bf5b2687522af379c06c23366ef77d6be07e50` |
| `Actual-VST3-Blind.zip` | `d6bb1b44cda6ee97e7ded7ca68b0e3e9981d7ac3deb707f275e76f7657f08360` |
| `Actual-VST3-Width.zip` | `4a78ab88dfe0db330a02fad8e12a97722b42833df2b06fe8805dea0cd23ca817` |

They are in `/workspace/scratch/anamorph-chorus-owner-build/audition/`.
The labeled archive contains both identical-setting and K-weighted-level
matched files for nine sources; the separate blind archive has 16 pairs and
[its answer key](chorus-owner-authorized/blind-key.csv). The width package
contains 36 pair/source comparisons, including all bass sources. Twenty are
explicitly marked UNMATCHED because an exact 0–1 Amount solution was absent
or the actual re-render missed its numerical target by 0.25 dB or more. That
0.25 dB is a reporting convention for this comparison, not an acceptance
threshold or proof of perceived-width equality.

In the 48 kHz, OS-Off hosted comparison, 24 Haas, Velvet and four Dimensional
LR/M/S/Amount controls were bit-identical across the four binaries. Amount-zero,
Mix-zero and transparent-default controls also matched, and the reported
latency was zero for each at OS Off. This does not cover every OS transition
or automation configuration. Local Linux VST3 pluginval strictness 10 passed
both three-pass modes for each candidate, with the initial SHORT4 random-mode
crashes and later full passing repeat retained as separate results. All new
candidates still fail their full DSP/state suites; they are not approved for
installation.

## Hosted comparison and negative control

The completed [hosted bass grid](chorus-owner-authorized/host-bass.csv)
contains 1,216 actual-plugin rows from 20–500 Hz. Default Amount/Depth 50%
uses a denser grid; Amount 0/25/75/100% and Depth endpoints use staged coarser
checks, with mono and phase-offset stereo inputs. It measures two nominal LFO
cycles after a one-second warmup. The following are mono-input summaries at
48 kHz, OS Off, 0.5 Hz Rate and Amount/Depth 50%:

| Candidate | Stereo power at 60 Hz | Mono RMS at 60 Hz | Lowest sampled stereo power, 20–500 Hz | Median impulse spread |
|---|---:|---:|---:|---:|
| REF8 | −7.045 dB | −9.579 dB | −7.207 dB at 55 Hz | 4.149 ms |
| SHORT4 | −2.757 dB | −2.852 dB | −10.320 dB at 120 Hz | 2.049 ms |
| SIDE8-200 | +0.031 dB | 0.000 dB | +0.001 dB at 20 Hz | 2.290 ms |
| SIDE4-200 | +0.004 dB | 0.000 dB | 0.000 dB at 20 Hz | 1.128 ms |

The impulse spread includes the Side filter tail and is a timing proxy, not a
measure of auditory fusion. The Side candidates' near-unity mono response in
this mono-input test follows from cancellation of the generated Side in mono;
it does not prove preservation of original stereo Side or a conventional Chorus
sound. In the retained **constructed stereo cancellation control**, the actual
hosted SIDE8 and SIDE4 outputs reduced the input Side by 133.9 dB and 126.8 dB
respectively, while peak Mid residual was `1.12e-8`; the test derives the
adversarial input from that candidate's own mono response. It is an intentional
counterexample, not a representative music statistic. See the raw
[stereo controls](chorus-owner-authorized/host-stereo-controls.csv),
[impulses](chorus-owner-authorized/host-impulses.csv), and
[host/build provenance](chorus-owner-authorized/host-provenance.json).

A three-repeat local leaf-only timing proxy at 48 kHz/128 frames measured
median Amount-zero cost of about 10.7 ns/sample for REF8 and 25.5 ns/sample for
SIDE8, reflecting the latter's warm-history processing. At Amount 50%, the
medians were about 14.6 and 30.3 ns/sample. SHORT4 and SIDE4 show similar
respective patterns in [the raw runs](chorus-owner-authorized/leaf-cost-repeat.txt).
The process and machine were not isolated, so these are comparative local
proxies, not CPU guarantees. `sizeof(ChorusEngine)` in this toolchain rose from
128 to 168 bytes; delay-line capacity did not change.
