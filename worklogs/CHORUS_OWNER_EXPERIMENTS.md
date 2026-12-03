# Owner-authorized Chorus experiments — execution record

> **Owner decision, 2026-12-03: SIDE8-200 and SIDE4-200 are rejected and
> unsuitable for further audition. Do not install or merge either candidate.**
> After actual DAW-hosted listening, the owner found neither sufficiently
> representative of a conventional Chorus despite favorable measured Mid,
> bass and transient proxies. PRs #254 and #255 are closed without merging;
> branches and historical evidence remain. The old artifact links below are
> historical, not current installation recommendations. Owner-authorized
> containment withdrew the downloadable CI installer artifacts for the
> experimental 8/9 ms, SHORT4 and Side branches; copied installers already
> downloaded cannot be revoked. Other experimental plugin archives may still
> exist; Side archives are rejected and must not be installed. An old CI
> workflow rerun could recreate installer artifacts, so do not rerun packaging
> without first fixing the warning/containment problem.

**Classification:** nonshipping research. Production Chorus remains 14 ms;
ADR-0077 is Proposed, and Level 5 and production compatibility remain pending.
The owner reviewed and authorized the bounded workflow and the one-state Side
amendment in [ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md).
No additional independent reviewer is implied. Governance is isolated in
`research/chorus-experiment-governance` at
`a49994f3` (the original approval plus the owner-authorized public-hosting amendment). Its research-only integration
with the immutable 8 ms candidate is `5e6c1f9c3ce5f77626c977eeef2d46dc539f52a8`.
No governance or DSP work was merged into production.

| Research candidate | Branch | Source commit | Mapping / processing |
|---|---|---|---|
| REF8 | `research/chorus-authorized-base` | `5e6c1f9c3ce5f77626c977eeef2d46dc539f52a8` | Original 8 ms source from `4f1b15cd683561e8a76e58191abe8a46c080441e`; source tree identical. |
| SHORT4 | `research/chorus-short4` | `d35582a892f478d7558d71de07d3fb775b444492` | 4 ms; excursion `0.3 + 1.7 * Depth` ms. |
| SIDE8-200 | `research/chorus-side8-200` | `076c4a248ded0cf37ea6987cf89a67454f02860b` | 8 ms original excursion; one 200 Hz high-pass on generated Side. |
| SIDE4-200 | `research/chorus-side4-200` | `70571bd44aff6103c55c28d223cddb0eb7692ce9` | 4 ms SHORT4 excursion; same Side processing. |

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

In the original run SHORT4 independently failed two existing DSP checks and
three state checks; the later fixture-only checkpoint below records their repair. The DSP wet-snap test's 200-block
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
superseded private hosting only for these experiments; see ADR-0078. At that earlier checkpoint no
experimental binary was represented as approved for installation; see the
exact-artifact status below.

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
pass 3 crashed during plugin-state or editor-automation checks, exhausting its
three allowed attempts. A full
repeat of all three randomized passes subsequently succeeded; the earlier
crashes and their unresolved cause remain recorded. SIDE8's full Linux DSP
suite failed one Level Match stimulus premise; its state suite failed three
assertions that assume the prior crossfade law. These original outcomes blocked installation at that checkpoint; the later
fixture-only checkpoint records the subsequent rerun. No tests were disabled or
weakened.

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
| `Actual-VST3-Width.zip` | `a5f855185f21460e9d3f1bf622f2bdd5864bf1f4d3758e59337c0b198720ce30` |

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
crashes and later full passing repeat retained as separate results. The original failed runs remain retained; the fixture-only checkpoint below
records later local results. See the exact-artifact status below for subsequent
CI results.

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

## Installation procedure after all pre-install gates pass

At the initial checkpoint all new candidates were blocked pending platform and
full safety gates. Once a specific artifact passes every required gate, download its labeled CI archive and verify both the archive and
the enclosed plugin binary against the recorded candidate SHA-256 and commit.
Close the DAW, inventory all existing Anamorph AU/VST3 copies in both user and
system scan locations, and preserve the original bundles and their hashes
outside every scan path. Use a disposable project copy. Install only one
candidate at a time in an isolated scan location where the host supports it;
external reference's AU registry may require a user Components location, so ensure no second
copy with the same identity is visible. Scan and verify the selected artifact,
then remove it from scanning before trying another. Afterward restore the saved
original, rescan, and compare its binary hash to the recorded original before
ordinary work. Never resave an important original session with an experimental
plugin. Actual macOS installation and restoration have not yet been performed
or verified in this environment.

## Topology-aware fixture checkpoint

The earlier failures led to fixture repairs, not DSP changes or tolerance
relaxation. The wet-snap reference snaps its Depth exactly before wet is
independently settled on silence. The Level Match check retains its stale and
settling thresholds and Depth 50%→0% edit while using a measured live stimulus
for each topology. SHORT4's state check observes the first 64 arrival-free
frames; its existing full reset-versus-fresh comparison remains. The Side
state check independently computes the 200 Hz filtered step response through
the first arrivals, preserves the `1e-6` tolerance and asserts nonzero effect.

| Candidate | Full local DSP checks | Full local state checks |
|---|---:|---:|
| SHORT4 | 5,831, zero failures | 16,556, zero failures |
| SIDE8-200 | 6,587, zero failures | 16,559, zero failures |
| SIDE4-200 | 6,587, zero failures | 16,559, zero failures |

A deliberately omitted snap fails 33 of 53 SHORT4 focused checks and 263 of
809 SIDE8 focused checks. The early wet-state witness deviated by 0.35–0.50
without snap and zero with snap; Side first-arrival witnesses deviated by
0.13–0.21 without snap and were nonzero with snap. See the retained negative
controls and full logs. The local binary measurements were built from the
identical DSP source preceding these test/documentation-only commits. Current
At that checkpoint GitHub CI still needed to validate each final commit; no
platform, full sanitizer, real-time or installation acceptance was inferred.
Subsequent exact-artifact status is recorded below.

For context, the nominal sinusoidal delay-slope calculation at 0.5 Hz and
Depth 50% gives ±3.5 ms excursion and approximately −19.14/+18.93 cents for
REF8/SIDE8, versus ±1.15 ms and approximately −6.27/+6.24 cents for
SHORT4/SIDE4. These are analytic tap estimates, not a measurement of perceived
pitch or a comparison at equal modulation strength. The shorter candidates
therefore have less pitch movement as well as shorter delay.


## Full local RealtimeSanitizer reruns

With Clang 22.1.8 `-fsanitize=realtime` and `RTSAN_OPTIONS` unset, the full
local RealtimeSanitizer test executable completed independently for SHORT4
(5,778 checks), SIDE8 (6,534 checks), and SIDE4 (6,534 checks), all with zero
failures and no RealtimeSanitizer reports. An instrumented unsafe-call canary
produced the expected RealtimeSanitizer error, demonstrating that the runtime
was active. The candidate source snapshots used the same DSP and corrected test
fixtures as their listed final commits; these local Linux results do not replace
exact-head CI or native macOS/Windows safety and platform validation.

The reproducible command used the pinned `rolly-linux-dev:ubuntu24.04-clang22`
container and isolated candidate source snapshot: `cmake --build
/workspace/scratch/anamorph-chorus-owner-build/rtsan --parallel 2 --target
AnamorphTests`, followed by
`/workspace/scratch/anamorph-chorus-owner-build/rtsan/AnamorphTests_artefacts/RelWithDebInfo/AnamorphTests`.
The [compressed logs](chorus-owner-authorized/logs/) include the canary and all
three runs. The existing REF8 macOS reference is the artifact from successful
[run 46862186596](https://github.com/skyRolly/Anamorph/actions/runs/46862186596)
at `4f1b15cd683561e8a76e58191abe8a46c080441e`; GitHub reports its
`Anamorph-macOS` archive SHA-256 as
`1c5c5545acbd6b182a49eaecec4383bf60e839640c2fff3113b29fdace1a1104`.
That historical archive predates the new nonshipping artifact-name labels;
it remains an experimental reference, not an approved production update.

The automatically triggered build matrix for the documentation-only evidence
branch was cancelled to avoid competing with the three candidate validation
runs; its documentation and citation checks were run locally. That cancellation
applies to the evidence branch only and does not cancel or waive any candidate
validation job.

The historical REF8 macOS artifact was independently retrieved from that CI
run and its GitHub archive digest verified. The enclosed AU and VST3 executable
SHA-256 values are respectively
`1c6f87921ccd25b307bd94ee307f673b0daa18e7df3ff0ddb9092e6a7b4d20a5` and
`8b2a5fab31e11d085e2f0c67f50f51b7396617b78fa15fb9a0275118a711d61e`.
A local, explicitly labeled nonshipping wrapper encloses the unchanged CI ZIP
and installation guidance at
`/workspace/scratch/anamorph-chorus-owner-build/Anamorph-Chorus-REF8-Experimental-UNSUPPORTED-macOS.zip`;
the wrapper SHA-256 is
`f7cdafca92939cfe4fb4594365a195ffa3adc7601ecb26fd1b2ce2fe3649dad7`.
Its warning and provenance do not alter the plugin binary or establish
validation for any newly built candidate.

To investigate the earlier local SHORT4 randomized pluginval crashes, the
three recorded seeds `0x1e81c12`, `0x536e65d` and `0x119efe3` were each
rerun once with `--randomise --random-seed` at strictness 10 under the same
Linux/Xvfb environment against both REF8 and SHORT4. All six individual
runs returned zero and printed SUCCESS. Their outputs and the original failed
run are retained. This did not reproduce the failure or establish its cause;
it is not evidence that an intermittent crash cannot recur. Each actual macOS
artifact still requires its own independent platform and installation gates.

## Oversampling and host-latency cross-check

A fresh processor-level host probe compared REF8, SHORT4, SIDE8 and SIDE4 at
44.1/48/96/192 kHz with OS Off/2x/4x/8x. It set the existing internal OS
selection before `prepareToPlay`, processed audio, and read the selected
index and reported latency both before and after processing. All 64 cases
were finite and all four candidates gave identical results: 0, 4, 6 and 6
samples respectively for Off, 2x, 4x and 8x in this toolchain. The scratch
probe header and four raw logs are retained; this is a processor host, not a
macOS AU host or a test of every OS transition.

A separate actual Linux VST3/Pedalboard comparison restored the OS field in
existing state. With a 0.5-second pause before preparation, all 64 matching
candidate/rate/OS cases reported the same 0/4/6/6-sample latencies. The
immediate-state-set probes did **not** consistently do so: one four-candidate
4x case returned 0/0/6/0, and a repeated immediate 4x REF8 trace returned 0
with the saved state still showing 4x. A same-input control found different
4x and Off audio in that host scenario; the mismatch therefore cannot be
explained away as a valid Off selection. These observations also occur on
REF8; they do not establish a new candidate-specific regression or a cause.
The existing `PluginProcessor.cpp` latency-delivery path and State test 22
explicitly defer off-message-thread latency reporting to a timer, which is a
possible explanation, but the Pedalboard call and message-thread schedule were
not traced. Its immediate probe is not a reliable general latency oracle. The
positive delayed-host and processor results do not prove behavior in external reference;
retain this unresolved host-timing observation for DAW review and do not use it
to waive any mandatory gate. Scripts, both negative runs, the trace, audio
control and raw matrix are retained in the evidence directory.

A further 48 kHz hosted VST3 comparison exercised Haas, Velvet Noise and all
four Dimensional styles with Off/2x/4x/8x selected. All 96 outputs matched
bit-for-bit within their algorithm/style/OS case across the four builds. The
outputs were all different from the input, and the six algorithm/style hashes
were distinct at each OS setting. This is a nonvacuous finite comparison, not a
claim about every input, transition or platform.

A separate hosted VST3 probe stepped Amount, Depth and Rate together at
128-sample block boundaries through five configurations, across all four
sample rates, four OS selections and four candidates. All 64 cases produced
finite output and matched the reference's selected-factor reported latencies
under the documented pre-prepare wait. Maximum observed sample-to-sample steps
were 0.01291 REF8, 0.01089 SHORT4, and 0.01637 for each Side candidate on the
specified low-level stereo sine stimulus; these include host buffer behavior and
are measurements, not a click-acceptance threshold or listening verdict.
The [scripts and raw tables](chorus-owner-authorized/) and logs are retained.


The width-comparison archive was repackaged to include the `width-results.csv`
manifest already referenced by its README; the WAVs and separate retained raw
measurements did not change. The initial archive, which lacked that embedded
manifest, had SHA-256
`4a78ab88dfe0db330a02fad8e12a97722b42833df2b06fe8805dea0cd23ca817`;
the corrected archive hash is in the table above. The render script now embeds
the manifest when reproducing the archive.

The owner-approved governance amendments can also be reviewed independently of
DSP in the public
[`experiment/chorus-experiment-governance` branch](https://github.com/skyRolly/Anamorph/tree/experiment/chorus-experiment-governance)
at `ad4e1f0d`; its diff from the shared `99c92de3` investigation baseline
contains no `src/` changes. The final commit on that branch is an empty
`[skip ci]` marker for this documentation-only review; candidate CI is
independent. Publication of this research branch does not authorize merging
governance into production.


## SHORT4 macOS artifact checkpoint

The exact-head [SHORT4 Build & Validate run](https://github.com/skyRolly/Anamorph/actions/runs/46985078189)
completed successfully at `d35582a892f478d7558d71de07d3fb775b444492`,
including full sanitizer/Valgrind, real-time, native Intel and universal macOS
AU/VST3 pluginval, and the other applicable CI jobs. Current Draft PR checks
passed and auto-merge remains disabled. The earlier separate local Linux
randomized pluginval failure and its unproven cause remain recorded above.

The [unmodified CI macOS archive](https://github.com/skyRolly/Anamorph/actions/runs/46985078189/artifacts/15665279601)
has SHA-256 `8f2401d57131f4e3ec5abe7976f96e93ec3a5ec36cfca36e3687cc513a51e425`.
Its AU executable SHA-256 is
`f8d1f4d3ba417a1a435944acab20a9284c76ad4cd3da02ffb512fc7f363f88d1`;
its VST3 executable SHA-256 is
`7e1cce99a058e1ceed79a77be2e406316acc72c1802fc05490d3d8ce136fd934`.
The explicitly labeled local wrapper, which nests that unchanged CI ZIP, is
`/workspace/scratch/anamorph-chorus-owner-build/Anamorph-Chorus-SHORT4-Experimental-UNSUPPORTED-macOS.zip`
with SHA-256
`7e69412bec62692cc2528f5dadb8e1de741e60fb86d889b14f70e598a6c0e6e1`.
The AU/VST3 bundle identities match REF8, and the VST3 module metadata is
byte-identical to the REF8 archive. These checks permit the reviewed
nonshipping audition subject to the installation guidance; they do not prove
external reference behavior, resolve the immediate Pedalboard timing observation, or grant
production compatibility, architecture adoption or Level 5 acceptance.

The CI workflow passes its run number as `ANAMORPH_BUILD_NUMBER`, which is
shown in the existing About box and is compiled only into the editor source.
Thus the historical REF8 artifact is build 2775, SHORT4 is 2790, SIDE8 is
2791, and SIDE4 is 2794; these are normal CI provenance differences, not DSP
parameter or plugin-identity changes. Hashes remain authoritative for the
installed bundle. The SHORT4 universal macOS job used `macos-26-arm64`,
AppleClang `21.0.0.21000101`, Release with `arm64;x86_64`, and JUCE
`654bdbc7a9db0dae90849b44abe91f339e9f0768` as recorded in its run log.

The independent governance branch was also checked directly against
`99c92de3`: `python3 scripts/check-docs.py` reported 221 clean files,
`python3 scripts/check-citations.py --check --base 99c92de3795babfdca0af67d80b9a22343de35bb`
kept 601 anchors, `git diff --check` passed, and the source diff was empty.
The local documentation logs are retained with the other evidence.

The [retained source diffs](chorus-owner-authorized/) show SHORT4 versus REF8,
SIDE8 versus REF8, and SIDE4 versus SIDE8. In the last comparison, the only
`src/dsp` differences are `8.0f` → `4.0f` for the conventional centre and
`1.0f + depth * 5.0f` → `0.3f + depth * 1.7f` for its excursion. Dimensional
constants are unchanged. The full PR diffs additionally contain the expected
candidate-specific tests, governance history, documentation and CI labels.

SIDE8's first exact-head CI attempt finished with an overall failure because
its `macos-crossslice` job was cancelled while queued. The job record had no
runner and no steps or available job log; the reason for cancellation is not
established. All executed SIDE8 jobs, including packaged universal AU/VST3,
passed. The cancelled job alone was rerun as attempt 2; its outcome must pass
and the overall run and PR checks must become green before the SIDE8 archive is
supplied for installation. No test or safety gate was removed. See
[the retained job record](chorus-owner-authorized/side8-crossslice-cancelled.json)
and [the run](https://github.com/skyRolly/Anamorph/actions/runs/46985078606).

GitHub's floating macOS image was not completely identical between the first
two builds: SHORT4 used `macos-26-arm64` image `20261130.0538.1`, and SIDE8's
packaged macOS job used `macos-26-arm64` image `20261123.0526.1`. Both job logs
report macOS `26.7.2 (25G332)`, AppleClang `21.0.0.21000101`, Release universal
`arm64;x86_64`, and JUCE `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
The distinct CI build numbers noted above also affect the About-box compilation.
The hosted measurement binaries, by contrast, came from the same recorded Linux
container. Do not treat the independently scheduled macOS builds as a bitwise
controlled toolchain comparison.

## SIDE4-200 macOS artifact checkpoint

The exact-head [SIDE4-200 Build & Validate run](https://github.com/skyRolly/Anamorph/actions/runs/46985542015)
completed successfully at `70571bd44aff6103c55c28d223cddb0eb7692ce9`,
including full sanitizer/Valgrind, real-time, native Intel and universal macOS
AU/VST3 pluginval, and all other applicable jobs. Current Draft PR checks
passed and auto-merge remains disabled. The [original CI macOS archive](https://github.com/skyRolly/Anamorph/actions/runs/46985542015/artifacts/15667832025)
has SHA-256 `b33b626ce215acc9eaf87b074e844b731c52ee3887335ba1d1a2d2c426c0f28b`.
Its AU and VST3 executable SHA-256 values are respectively
`7d8536a1853b20dd6149d0e554d5b6ef76ac2d0aa318a99de1c6530655441fa4` and
`b493f65f05c123f46ad2dbb6b056f188aa69a63cd487c5d80e18b40a18dd94bb`.
The local wrapper
`/workspace/scratch/anamorph-chorus-owner-build/Anamorph-Chorus-SIDE4-200-Experimental-UNSUPPORTED-macOS.zip`
has SHA-256 `3bf1ec1aca13132839f35b78eb3cfcb5638d8eabc2db456bfe8dd53275364682`.
Its AU/VST3 identities and VST3 module metadata match REF8. SIDE4's universal
job used the same image revision as SHORT4 (`20261130.0538.1`), macOS
`26.7.2 (25G332)`, AppleClang `21.0.0.21000101`, and the pinned JUCE commit.
These checks permit the reviewed nonshipping audition, not production or
Level 5 acceptance; the Side-cancellation negative control remains binding
research evidence.

## SIDE8-200 macOS artifact checkpoint

The exact-head [SIDE8-200 Build & Validate run](https://github.com/skyRolly/Anamorph/actions/runs/46985078606)
completed successfully at `076c4a248ded0cf37ea6987cf89a67454f02860b` after the
previously documented cross-slice job was retried alone. Full
sanitizer/Valgrind, real-time, native Intel and universal macOS AU/VST3
pluginval, and the other applicable jobs passed. Current Draft PR checks passed
and auto-merge remains disabled. The original CI macOS archive
([artifact 15667580680](https://github.com/skyRolly/Anamorph/actions/runs/46985078606/artifacts/15667580680))
has SHA-256 `d8383454837a2059318b099e615239ada55aaa515054f17aa808b89be4df1d61`.
Its AU and VST3 executable SHA-256 values are respectively
`081fb25195396e59e07fec008700aec7b853e8c8d2dacb6177d9bdb8af3525f6` and
`132e517d5defaa9ed61c7d86a0310a79e58052977ce271a5b0e87a2fafdac30b`.
The local wrapper
`/workspace/scratch/anamorph-chorus-owner-build/Anamorph-Chorus-SIDE8-200-Experimental-UNSUPPORTED-macOS.zip`
has SHA-256 `9e0d0dc9aea2b42878947f371695e41969049b190a60f67fff6eac0400a128cc`.
Its AU/VST3 identities and VST3 module metadata match REF8. These checks permit
the reviewed nonshipping audition, not production or Level 5 acceptance.

The successful retry's reporting-only A7-5E cross-slice job recorded 32 of 32
arm64/x86_64 scenario hashes different with shipped flags, and 24 of 32
with `-ffp-contract=off` on both. It is not a cross-architecture bit-identity
claim or evidence of a new regression; the job is explicitly reporting-only.
The earlier same-toolchain Linux comparisons and native platform validation
remain separate evidence. See [the retry job](https://github.com/skyRolly/Anamorph/actions/runs/46985078606/job/143877692496).

## Final research checkpoint

All three current candidate heads have successful Build & Validate runs and
passing current Draft PR checks. PRs #251–#255 remain open drafts against `main`
with auto-merge disabled. The [CI artifact index](chorus-owner-authorized/ci-artifacts.json)
records the 15 labeled macOS, Windows and Linux archives and their GitHub
SHA-256 digests; their `UNVALIDATED` names were fixed before the runs completed
and remain a conservative nonshipping label. The local
`/workspace/scratch/anamorph-chorus-owner-build/DELIVERABLE-SHA256SUMS.txt`
records the four macOS wrappers and the three audition archives; each entry was
verified after packaging. Production compatibility, production Architecture
Review, a final candidate selection and Level 5 owner acceptance remain open.
