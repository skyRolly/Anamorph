# COMPATIBILITY_MATRIX.md

**0.11.1 owner attestation, recorded 2026-12-30 UTC.** The owner
confirmed compatibility and Level 5 for the [tagged scope](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft).
No host-specific matrix entries or additional architecture approvals
are inferred from this confirmation.

**0.11.0 owner attestation - 2026-12-14 UTC:** The owner explicitly
confirms PASS for all applicable release-scope compatibility, Level-5
and human Architecture Review, including PRs #265, #261 and #268. Exact tested
hosts, formats, artifacts and individual observations were not supplied. This
human attestation does not turn the historical per-host rows below into new
recorded measurements. Final versioned-source CI remains separately required.

**Owner-attested candidate audio:** The owner reports extensive native macOS
DAW testing and accepts the LRV2-G50 Chorus sound. The individual host version,
plugin format, settings and artifact identity were not supplied. The broader
historical host/format matrix below remains scoped to its recorded evidence.

**JUCE 9.0.7 integration:** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) is merged on main under [ADR-0084](design-decisions/ADR-0084-juce-9.0.7-upgrade.md). The 2026-12-14 owner attestation above covers applicable 0.11.0 compatibility and Level-5 acceptance; dated results below retain their original version scope.

**JUCE 9.0.5 human acceptance: PASS — owner-attested**, recorded 2026-11-04
(Asia/Shanghai). Level-5 listening and native/manual acceptance are complete for this upgrade;
this is separate from the historical 9.0.4 approval. Architecture Review remains Accepted.
Exact tested payload/environment details were not supplied; see the [reconciliation worklog](../../worklogs/JUCE905_UPGRADE_REVIEW.md).
PR #213 is merged; no release publication is authorized.

JUCE 9.0.5 implementation is approved under ADR-0071 (owner: “approve ADR / dont merge PR”,
2026-11-04). Main at that integration selected `d60b7a78030661574a615b586d9325ba7a7fa7dd`;
[Automated validation and the new owner-attested human PASS](../../worklogs/JUCE905_UPGRADE_REVIEW.md)
are distinct evidence: automated results name tested sources; exact owner-tested payload binding
was not supplied.
Existing release/host attestations below retain their original dependency/artifact scope.

Status taxonomy: **Verified** (provable from build/CI/code) · **Partially Verified**
(README/CI claim, not fully provable here) · **Unverified** (could work, no evidence in repo) ·
**Not Supported** (deliberate, evidence-backed exclusion).

## Historical release attestation — 0.9.9 / JUCE 9.0.4

**Host matrix PASS**, explicitly attested by the repository owner **2026-10-21 UTC**;
compatibility **8/8 PASS**, Level-5 **PASS (A–G)**. Planned release: **2026-10-22**.
Specific DAWs, OS/CPU combinations, formats, devices, sessions and actual test dates are
**NOT RECORDED**. Per-host rows below describe separately recorded evidence, not named-DAW
test reports or an open release gate. See `procedures/RELEASE_COMPATIBILITY_CHECKLIST.md`
and `procedures/LEVEL5_AUDITION.md`.

## User preset replacement in the current source

[ADR-0085](design-decisions/ADR-0085-user-preset-replacement.md) adds a
choice for existing user files in the editor. A fresh Return or keypad
Enter activates the focused choice, initially Replace, after the opening
key has been released. Undo and Redo preserve the new clean reference for
the same user file in this instance. A new filename remains
one step. XML, project and factory identity, parameter IDs, latency and
recall rules are unchanged. Verified local storage is required. Test
actual volumes, assistive input and simultaneous editors per
[Testing](../procedures/TESTING.md). Earlier release attestations do not
cover this interaction.

## Plugin formats

| Format | Status | Evidence |
|---|---|---|
| **VST3** | **Verified** | Built on Linux/Windows/macOS; primary target; pluginval gate. CMakeLists.txt:425; build.yml all jobs |
| **AU (Audio Unit)** | **Verified (build + conformance)** / **Unverified (host)** | Built on macOS as `.component` (universal) and, since 0.9.4, put through the same blocking pluginval gate as the VST3 (both modes ×3, against the packaged bundle, after an install into `~/Library/Audio/Plug-Ins/Components/` + `AudioComponentRegistrar` restart) — and, since the `macos-intel` job, through that same gate a second time against a thin `x86_64` build on **native Intel** hardware. Still unverified against a *real* host: pluginval loads the AU through JUCE's `AudioUnitPluginFormat`, so the native macOS AU host/GarageBand loading is not tested in repo, and `auval` is not run (`docs/procedures/CI_CD.md` §"Known coverage limits"). CMakeLists.txt:426-428; .github/workflows/build.yml:2346 (the `macos` job header) |
| **Standalone** | **Verified** | Built on all three OSes. CMakeLists.txt:429-431 |
| **AAX** | **Not Supported** | Out of scope: needs an Avid account + PACE/iLok signing. docs/policies/COMPATIBILITY_POLICY.md. (DSP core is wrapper-agnostic, so a future AAX wrapper is low-cost, but it is explicitly not built today.) |

## Platforms / architectures

| Platform | Status | Evidence |
|---|---|---|
| **Linux x86-64** | **Verified (blocking gate)**, above a **declared ABI floor** *and* a **declared ISA floor** (Haswell 2013 / Excavator 2015 — ADR-0031) | CI builds VST3+Standalone; headless pluginval at the configured strictness (deterministic ×3 + randomise ×3) under xvfb — **blocking**. The shipped binaries' glibc/libstdc++ floor is asserted on every push against the exact stripped bytes (`scripts/check-linux-abi.py`, which holds the number; this table deliberately quotes none). Distributions **below** that floor are not supported: the dynamic loader refuses the library before any of this project's code runs. `.github/workflows/build.yml` |
| **Windows x86-64** | **Verified (blocking gate)**, above the **declared ISA floor** (Haswell 2013 / Excavator 2015 — ADR-0032, `/arch:AVX2` at non-contracting `/fp:precise`), asserted per push by the ≥ 14.30 toolset gate and the blocking `windows-avx2-ab` A/B | MSVC build; pluginval at the configured strictness, deterministic ×3 + randomise ×3 — **blocking** (`run-pluginval.ps1`, no `continue-on-error`). `.github/workflows/build.yml` |
| **macOS universal (arm64 + x86_64)** | **Verified (blocking gate)**; the `x86_64` slice is above a **declared ISA floor** (Haswell 2013 / Excavator 2015 — ADR-0031), the `arm64` slice above none | `CMAKE_OSX_ARCHITECTURES="arm64;x86_64"`, `lipo` verifies both slices; pluginval at the configured strictness, both modes ×3 — **blocking**. `.github/workflows/build.yml` |
| **macOS x86_64 on native Intel silicon** | **Verified (blocking gate)** | Distinct from the row above, which is built and validated on an **Apple Silicon** runner and executes its x86_64 slice only under **Rosetta 2** (translated onto arm64 hardware). The `macos-intel` job builds thin `x86_64` on `macos-15-intel` and runs both self-test suites plus the full pluginval gate (VST3 and AU, both modes ×3) on a real Intel CPU, after asserting `uname -m == x86_64` and `sysctl.proc_translated == 0`. It ships nothing — the shipped bundle is still the universal one. .github/workflows/build.yml:3140 (the `macos-intel` job header), .github/workflows/build.yml:2993-3049 (its rationale block) |
| **Linux arm64** | **Not Supported** | Deliberate exclusion, recorded per the platform-coverage audit (R-3): no CI job, no shipped artifact, no promise anywhere in the repository — the only Linux-aarch64 execution on record is the A7-5E qemu-user *experiment*, an instrument run inside a worklog. Not "unverified": out of scope by decision, the same taxonomy as AAX. Were it ever adopted, the ADR-0031 guards already behave correctly (the x86-64 regex fails, no x86 flags are applied, the build lands at AArch64 base ISA with FMLA contraction live — the macOS arm64 posture). worklogs/performance/PERF_AUDIT_PLATFORM_COVERAGE.md §7 |
| **Windows arm64** | **Not Supported** | Deliberate exclusion, recorded per the platform-coverage audit (R-3): no ARM64 toolchain or cross target exists in any workflow, and the packaging text ships one x64-only Windows artifact. worklogs/performance/PERF_AUDIT_PLATFORM_COVERAGE.md §7 |

### CPU instruction-set floor (x86-64)

**Every shipped x86-64 binary** carries the floor now: the GCC/Clang builds compile
`-march=haswell -ffp-contract=off` (ADR-0031 — Linux, and the `x86_64` slice of the macOS universal
build), and the MSVC Windows build compiles `/arch:AVX2` at the default non-contracting
`/fp:precise` (ADR-0032). **Intel Haswell (2013) / AMD Excavator (2015) is a hard requirement** on
all three; below it the plug-in raises an illegal-instruction fault inside the host process
(`SIGILL`; `STATUS_ILLEGAL_INSTRUCTION` on Windows) — a crash, not a diagnosable rejection. Only
the **arm64** slice carries no such requirement. `docs/policies/COMPATIBILITY_POLICY.md` ("Runtime
compatibility: the x86-64 ISA floor") is the authority; it also records that changing the floor —
raising it, lowering it, or extending it to a platform that has none — needs an ADR and a row here.

Note the interaction with the two macOS jobs: the `macos` job executes the `x86_64` slice under
**Rosetta 2**, which does not translate AVX2 by default, so that step probes for AVX2 first and
degrades to a `::warning::` rather than reporting a product failure. The blocking Intel coverage is
`macos-intel` on native `macos-15-intel` hardware, which is Haswell+ by Apple's own requirements for
macOS 15.

### Toolchains the ISA baseline is (and is not) validated for

The Class-A claim is demonstrated per toolchain, by the twin dump on that toolchain: **GCC and
Clang on x86-64** (ADR-0031, including AppleClang for the macOS `x86_64` slice), and — since
ADR-0032 — **MSVC on Windows x64**, where `windows-avx2-ab` measured 0/32 scenarios moved by
`/arch:AVX2` alone and now runs as a **blocking gate** on every push, alongside the `windows` job's
toolset ≥ 14.30 assertion (the properties are toolset-version behaviours on a floating runner, so
they are asserted, not remembered). **clang-cl remains NOT a supported or validated toolchain under
either ADR**, and the build system's `if(MSVC)` branch must not be read as evidence about it: CMake
sets `MSVC=1` for clang-cl, so it would take the MSVC branch and now inherit `/arch:AVX2` compiled
by a compiler no twin dump has ever run on — which is precisely why a clang-cl toolchain, if ever
introduced, is a *third* case (it takes the MSVC branch yet accepts GCC-style flags via `/clang:`)
requiring its own numerical investigation and its own ADR rather than inheriting ADR-0032.

### Numerical identity across architectures

**Not a goal, and measured.** The `arm64` and `x86_64` slices of the shipped macOS universal binary
do not produce identical bits: 32 of 32 twin-dump scenarios differ at shipped flags, 24 with FP
contraction disabled on both. Two causes — AArch64's base-ISA `FMLA`, and JUCE's oversampling
coefficients coming from a libm that does not agree with itself across Apple's own two architectures.
Every bit-identity claim in this repository is scoped **within one architecture and build
configuration**. `docs/policies/COMPATIBILITY_POLICY.md` ("Numerical compatibility"); evidence
`worklogs/performance/PERF_AUDIT_A7-2B_A7-5E_IMPLEMENTATION.md` §5c.

## I/O layouts

| Layout | Status | Evidence |
|---|---|---|
| stereo → stereo | **Verified** | src/PluginProcessor.cpp:36-37 (bus declaration) and src/PluginProcessor.cpp:252-261 (`isBusesLayoutSupported`). `testTransparentDefault` and State test 124 (`testTheDocumentedIoContract`) cover the layout. |
| mono → stereo | **Verified** | src/PluginProcessor.cpp:259-261 accepts mono input. src/PluginProcessor.cpp:460-463 duplicates it into the second channel before DSP. State test 124 checks bit-identical output against stereo input with equal channels and widening engaged. |
| **mono → mono** | **Not Supported** | src/PluginProcessor.cpp:254-258 requires stereo output. State test 124 rejects mono output for either input layout. |

## DAW hosts

The D261-DARWIN amendment to ADR-0083 covers the ordered AppKit Save
Preset route for the pinned JUCE base. It has its own effective dependency
receipt. Named-host Return and keypad Enter overlap, focus, and transport
acceptance remain open for AU and VST3.

No DAW compatibility matrix exists in the repository; pluginval (blocking on all three platforms) is
the **proxy** for host conformance, not a substitute for real-DAW testing. The strictness the three
rows above run at is `ANAMORPH_PLUGINVAL_STRICTNESS` in `.github/workflows/build.yml`.

| Host | Status | Note |
|---|---|---|
| REAPER | **Unverified** | Referenced for its parameter-listing behaviour (drove the 0.8.4 InternalState design) and as the suggested audition host; not a tested compatibility claim. docs/procedures/TESTING.md; src/InternalState.h:18-21 |
| Ableton Live, the native macOS AU host, GarageBand, Cubase, Pro Tools, Studio One, Bitwig, etc. | **Unverified** | No evidence in repo. AU build targets the native macOS AU host/GarageBand but host-load is untested here. |

`TODO: populate a real-DAW host matrix from manual validation (requires a machine with audio +
display; see TESTING.md "What cannot be verified headlessly"). Do not mark any host Verified
without test evidence.`

## Toolchain / dependency pins

| Dependency | Pin | Status | Evidence |
|---|---|---|---|
| JUCE | **9.0.7** — immutable commit `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` (FetchContent + `GIT_SHALLOW`) | **Integrated; applicable 0.11.0 compatibility and Level-5 PASS by owner attestation (2026-12-14 UTC). Individual native-host and binary details remain unrecorded.** | `CMakeLists.txt`; ADR-0084 |
| C++ standard | C++23 (`CMAKE_CXX_STANDARD 23`; ADR-0027) | **Verified** | CMakeLists.txt:16-18 |
| pluginval | Exact ordinary release and content hashes shared by both wrappers | **Verified** | `scripts/pluginval-release.json`; `scripts/acquire-pluginval.py` |

See `docs/policies/DEPENDENCY_POLICY.md` for the JUCE version-lock reasoning.

## Windows runtime requirement

The 0.11.1 VST3 and Standalone import `MSVCP140.dll`, `VCRUNTIME140.dll` and
`VCRUNTIME140_1.dll` (PE import tables in the [Windows release build](https://github.com/skyRolly/Anamorph/actions/runs/52663588589)).
Use the x64 v14 runtime. [Microsoft](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)
requires a redistributable at least as recent as the build tools.
The ABI family check cannot establish the version installed on a user's PC.

`windows-latest` floats and MSVC is auto-detected, so until 2026-08-18 nothing in the pipeline said
which toolchain produced a release: an image move changed the shipped compiler with no line in any
diff, and a released `.vst3` could not be traced back to the compiler that made it.

The `windows` job now reads the toolset out of the CMake cache, records it in the job summary, and
**asserts the ABI series is 14.x**. Gating on the family allows ordinary
compiler updates. Moving away from v14 would require a fresh review of
what users must install.

It runs as the job's **last step**, and for the same reason the Linux floor below does: the event it
detects is an image moving the compiler underneath the build, so failing *before* the build would
have destroyed the very evidence needed to judge it — no suites, no pluginval, no artifacts. Placed
last, a mismatch fails the run with all of that in hand, and remains just as release-blocking, since
the release depends on the workflow's aggregate result. It reads the CMake cache, so it is gated on
the configure step rather than on the build: the toolset is still recorded when a build fails, which
is when knowing the compiler is most useful.

Reporting must not decide whether a release ships, so a cache it cannot read is a `::warning::` with
the lines it looked at, never a failure — unlike the Linux floor below, which is about the artifact
itself rather than about a record of it.

## Linux runtime ABI floor

The Linux artifact's minimum system is not a choice this project made — it is whatever the runner
image's glibc and libstdc++ happened to be when the binaries were linked. Every imported symbol
carries the version that introduced it, and the **maximum** of those versions is the oldest system
that can load the library at all: below it the dynamic loader fails with
`version 'GLIBC_x.y' not found` before any of this project's code runs, so it is not a degraded
experience, it is a plug-in that does not appear.

`scripts/check-linux-abi.py` asserts that maximum against a declared floor on every push, as the
**last step of the `linux` job** — it reads what the strip step produced, which is the exact bytes
users receive, and it is judged only once the suites, pluginval, staging and every upload have run.
The floor is raised by the ENVIRONMENT rather than by this repository's code, so a breach is the one
case where withholding the evidence helps least: the run goes red *and* still hands over the test
results and the artifacts needed to diagnose it. It is no less mandatory for being last — the release
depends on the workflow's aggregate result, which a failed job decides wherever it failed. The number
lives in that script and
**this table deliberately does not restate it**, for the same reason nothing here restates the
pluginval strictness: two copies of a number is one copy that goes stale.

What the gate is for is the direction of travel. A runner-image move raises the floor silently and
retroactively — the artifact simply stops loading on systems it loaded on last week, with no
failure anywhere in CI and no line in any diff. This makes the run that raises it the run that
fails. Raising the floor is then a deliberate act: change the constant in the same change, and say
in the PR which systems it drops.

**Additional 0.11.1 loader dependency.** The tagged Linux ZIP's VST3 and
Standalone both list `libasound.so.2` in `DT_NEEDED`. Only the Standalone
lists `ALSA_1.2.10` in its version needs with flags `none` (`readelf -d -VW`).
The corresponding undefined symbols are weak. This observation concerns
the version node in the binary, outside the three-family CI check.

**Every declared family must be present, not merely within its floor.** Both inspected artifacts are
C++ binaries linked against the system libstdc++ and glibc, so each must import every declared
family — `GLIBC_*`, `GLIBCXX_*` and, since the GCC 16 migration, `CXXABI_*`. Comparing only the families a binary happens to reference made an *absent* one read as
a satisfied one: an artifact that stopped importing `GLIBCXX_*` altogether passed the libstdc++ half
of the floor vacuously. Since 2026-08-19 that is an error, because the two things which produce it
are exactly the two the gate exists to notice — the wrong file being inspected, and a link-topology
change such as `-static-libstdc++`. The second is a real way to lower the floor, and lowering it is
the deliberate, reviewable decision described below rather than something a gate should absorb while
reporting clean.

**Why `CXXABI_*` is declared as well.** It and `GLIBCXX_*` both come out of libstdc++ but move on
their own schedules, so a compiler change can move one without the other. Measured while GCC 16 was
being evaluated for the Linux build: that artifact asked for the same `GLIBCXX_*` as the GCC 13
build, while its exception path pulled a `CXXABI_*` symbol libstdc++ first shipped a major later. A
family the gate does not name cannot raise the floor loudly, so it raises it silently — the one
failure mode this gate exists to prevent, reappearing in an undeclared family. The declared value is
the one matching the `GLIBCXX_*` floor, so the three families describe **one** runtime between them
rather than two. The Linux artifact is built by Clang (ADR-0030) and sits under all three. The script
holds the numbers; this table still quotes none.

Lowering the floor is a different and larger question — it means building against an older
toolchain or a sysroot, which is a release-topology decision rather than a CI tweak. The gate does
not attempt it and does not pretend to; it makes the cost visible so the decision can be taken
knowingly.
