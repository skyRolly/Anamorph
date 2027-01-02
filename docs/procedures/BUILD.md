**JUCE 9.0.7 integration:** main pins `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` under [ADR-0084](../architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md) ([PR #271](https://github.com/skyRolly/Anamorph/pull/271)). Remaining validation, native acceptance and release approval remain separate. Reset both cached JUCE fields when upgrading.

# BUILD.md

## macOS retained LTO objects

Use one build root per independent build. Keep the intermediate objects
until `dsymutil` finishes. Xcode already separates the target, configuration
and architecture in its own Objects-normal hierarchy. Ninja and Make
retain files named for all three under `lto-objects` using a grouped
Apple driver option per selected architecture. They use a build-relative
filename if the absolute directory would split an argument. See [the six-slice check](TESTING.md#macos-release-link-coverage).

## Deferred LR4 diagnostic

The VST3, AU and Standalone formats always use the approved crossover
sources. The DSP and State tests, fuzzer, benchmark and DSP dump use those
sources by default. Configure a separate build directory with
`-DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON` for the candidate DSP, State and fuzz
tests. To measure the candidate in the benchmark or DSP dump, enable the
desired tool and set `-DANAMORPH_LR4_DIAGNOSTIC_TOOLS=ON` independently.
Both options are compile-time selections for console targets.
[ADR-0009](../architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md#compile-time-production-deferral-hd-37).

The historical JUCE 9.0.5 pin is under [Accepted ADR-0071](../architecture/design-decisions/ADR-0071-juce-9.0.5-upgrade.md).
The prior 9.0.5 pin was approved for that version. The [review packet](../../worklogs/JUCE905_UPGRADE_REVIEW.md)
records acquisition, comparisons and remaining validation; owner approval is recorded in the ADR.

How to configure and build Anamorph. Headless, command-line only (CMake + JUCE; no IDE/Projucer).

The shipping `linux` job selects `ubuntu-24.04` with the existing pinned Clang/lld.
Ubuntu 26.04's libm raised both shipping formats' imported GLIBC requirements above
the unchanged production ABI ceiling. [Accepted ADR-0073](../architecture/design-decisions/ADR-0073-linux-ci-environments.md)
records the measured environment correction and owner approval.

## Product icon inputs

The conventional JUCE build uses the approved B0 PNGs vendored under `resources/icons/`:
1024 px via ICON_BIG and the dedicated 32 px optical input via ICON_SMALL. CMake paths are
anchored to the source tree; no icon checkout or asset download is required. Provenance and
SHA-256 values are in `resources/icons/PROVENANCE.json` and
[the Round 1 record](../../worklogs/NATIVE_ICON_INTEGRATION_ROUND1.md) (ADR-0062).

Windows retains JUCE's ICO/RC/PE resources and VST3 sidecars (16/32/48/256 frames).
On macOS, `cmake/MacIcon.cmake` runs after `juce_add_plugin` finishes its configure-time
generation. `GenerateMacIcon.cmake` replaces the sparse JUCE ICNS using native `sips` and
`iconutil`: all ten standard 1x/2x iconset names, the optical source for actual pixels <=32,
and the 1024px source for >=64. Both PNGs and the generator are explicit build dependencies
of every format's resource copy, before signing. Reconfigure also regenerates the corrected
container; no manual bundle copy, external icon checkout or downloaded ICNS is required.
The 10.13 deployment target and all compiler/JUCE settings remain unchanged. Linux's ELF icon behavior is unchanged; Accepted ADR-0069 removes desktop publication
and keeps Standalone portable. Launchpad cache/display observation
and Icon Composer authoring remain distinct. See the dated fallback amendment in ADR-0062.

On multi-config Windows builds, JUCE creates `desktop.ini` directories for configurations
that have never been built. `scripts/find-windows-vst3.ps1` selects only a bundle containing
`Contents/x86_64-win/Anamorph.vst3`. Pluginval and staging share this selector; zero built
bundles or multiple built configurations still fail. No configuration is silently preferred.

Evidence [Verified]: `CMakeLists.txt` (`juce_add_plugin`), `resources/icons/PROVENANCE.json`,
`scripts/check-icons.py`; pinned JUCE `juce_Icons.cpp` and `JUCEUtils.cmake` (ADR-0062).

## Toolchain

- **CMake ≥ 3.22**, a **C++23** compiler, **Ninja** (recommended generator). Verified on Clang 22 (which builds the Linux release artifact, ADR-0030), GCC 16.2,
  AppleClang 21 (Xcode 26.6 — the `macos-latest` image, `macos-26-arm64`) and MSVC (VS 2022 on
  `windows-latest`); on MSVC, CMake requests C++23 as `/std:c++latest` (ADR-0027). The macOS
  figure moved with the CI runner: the C++23 migration was verified on the then-current
  `macos-14` image, whose AppleClang identifies as 15.0.0.15000309 (Xcode 15.4) — the compiler
  version, not the Xcode version, is what `CMAKE_CXX_COMPILER_VERSION` reports.
- **JUCE 9.0.7** is fetched automatically (CMake `FetchContent`, pinned to the tag's immutable
  commit SHA `ae9ad0d…`) — or pointed at a local checkout. See
  `docs/policies/DEPENDENCY_POLICY.md` for the version-lock reasoning, ADR-0022 for the move to
  the 9.0 line and the SHA pin, ADR-0026 for the 9.0.1 bump, ADR-0054 for the 9.0.2 bump and
  ADR-0060 for the 9.0.3 bump and ADR-0061 for the 9.0.4 bump.

Evidence [Verified]: CMakeLists.txt:1 (`cmake_minimum_required(VERSION 3.22)`), :16-18 (C++23),
:67-72 (JUCE 9.0.7 commit pin), :81-89 (FetchContent).

On Linux, macOS, and Windows, [ADR-0083](../architecture/design-decisions/ADR-0083-x11-confirmation-dispatch.md)
defines separate ordered-key overlays on the pinned JUCE commit. Use
the latest held-Space receipts for all three replacement controls. The
build-owned `juce-src` and `juce-build` directories share the upstream-commit and
patch-checksum identity. This keeps the nested `juceaide` cache tied to its source
and lets each patched revision coexist with previous builds. Configuration
verifies the complete effective tree and its inventory receipt against
the pinned source and patch. The isolated archive repository uses SHA-1
even when the caller's Git defaults to SHA-256. If validation reports a difference, keep the
affected identity directory for inspection and move it aside before retrying.
The source and binary layout remains the same
when reconfiguring an existing build. The same rule applies to a clean pinned
checkout supplied with `ANAMORPH_JUCE_PATH`. Alternative comparison revisions
use their original layout. Reconfiguring the unpatched
project revision with its original dependency setting reuses the original
JUCE binary directory.

## Linux dependencies (Ubuntu)

```bash
scripts/setup-linux.sh     # safe to re-run; installs build + X11/audio/GTK/WebKit deps + xvfb
```

Installs: `build-essential cmake git ninja-build pkg-config`, `curl unzip`, ALSA/JACK/libcurl,
FreeType/Fontconfig, X11 (`libx11/xcomposite/xcursor/xext/xinerama/xrandr/xrender`),
`libglu1-mesa-dev mesa-common-dev libegl-dev`, `libwebkit2gtk-4.1-dev libgtk-3-dev`, and `xvfb`.
**`libegl-dev` is required since JUCE 9** (it creates Linux OpenGL contexts via EGL instead of
GLX; ADR-0022). If `libwebkit2gtk-4.1-dev` is unavailable, try `libwebkit2gtk-4.0-dev`.

The pluginval editor tests use `xvfb` for a display. The full profile also
installs `curl` and `unzip` as general utilities. Both pluginval wrappers use
Python's standard library to download, verify and unpack the locked release.
Evidence [Verified]: scripts/setup-linux.sh:66-74 (the core package list), :83-88 (what the
`full` profile adds), :18-20 (the EGL note),
:13-17 (the curl/unzip note).

## Configure + build

```bash
# Recommended (Ninja, Release):
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release

# ...or the convenience wrapper (prints the produced .vst3 path):
scripts/build.sh            # scripts/build.sh [Release|Debug]
```

Evidence [Verified]: scripts/build.sh:14-15.

An existing `build/` configured on JUCE 9.0.2, 9.0.3 or 9.0.4 now fails configuration before fetching:
CMake retains the cached pin despite the updated defaults. From the repository root, reset
**both** values once, then use the normal wrapper:

```bash
cmake -S . -B build -UANAMORPH_JUCE_TAG -UANAMORPH_JUCE_VERSION
scripts/build.sh
```

The check does not rewrite cache overrides. A deliberate older-JUCE comparison uses
`-DANAMORPH_JUCE_PATH=/path/to/JUCE`; other custom pin/version pairs remain cached as supplied.
Evidence [Verified]: `cmake/CheckJuceCache.cmake`, included before FetchContent by `CMakeLists.txt`.

## Build options (CMakeLists.txt)

| Option | Default | Effect |
|---|---|---|
| `ANAMORPH_BUILD_TESTS` | ON | Build the `AnamorphTests` + `AnamorphStateTests` console apps (CMakeLists.txt:27, 555) |
| `ANAMORPH_BUILD_STANDALONE` | ON | Add the Standalone target (CMakeLists.txt:28, 429-431) |
| `ANAMORPH_JUCE_PATH` | "" | Use a local JUCE checkout instead of fetching (CMakeLists.txt:64-66, 78-81) |
| `ANAMORPH_JUCE_TAG` | `ae9ad0d…` (= tag 9.0.7) — CMakeLists.txt:71 (`ae9ad0d`) | JUCE git rev to fetch when no local path; `ANAMORPH_JUCE_VERSION` carries the readable version — CMakeLists.txt:70-72 (`9.0.7`) |
| `ANAMORPH_BUILD_NUMBER` | 0 | CI build/dev number shown in the About box (CMakeLists.txt:483) |

Offline build (no network) with a local JUCE:
```bash
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DANAMORPH_JUCE_PATH=/path/to/JUCE
```

## Formats produced

`VST3` everywhere; `+ AU` additionally on macOS; `+ Standalone` when `ANAMORPH_BUILD_STANDALONE`
is ON. Evidence [Verified]: CMakeLists.txt:425-431.

## Artifact paths

```
build/Anamorph_artefacts/Release/VST3/Anamorph.vst3
build/Anamorph_artefacts/Release/AU/Anamorph.component        # macOS only
build/Anamorph_artefacts/Release/Standalone/Anamorph[.app|.exe]
build/.../AnamorphTests                                       # the DSP self-test app
build/.../AnamorphStateTests                                  # the state-compatibility self-test app
```

Evidence [Verified]: scripts/build.sh:19-54; .github/workflows/build.yml (build/stage steps).

**Symbols (ADR-0021):** local Release builds carry full debug info (`-g` / `/Zi` via the
`AnamorphHardening` flags) and are **never stripped locally** — debugging a local build works
out of the box. Stripping (with debug-info retention as separate `Anamorph-<OS>-debug`
artifacts) happens only in CI packaging; see `docs/procedures/CI_CD.md` / `PACKAGING.md`.

## The x86-64 instruction-set baseline (ADR-0031, ADR-0032)

`AnamorphHardening` adds, for GCC/Clang x86-64 targets:

```
-march=haswell -ffp-contract=off
```

and, since ADR-0032, for MSVC: **`/arch:AVX2`** at the default (non-contracting) `/fp:precise` —
deliberately with no `/fp` flag; the VS2022+ non-contracting default is the decision, and it is
asserted per push by the `windows` job's toolset ≥ 14.30 gate and the blocking `windows-avx2-ab`
A/B rather than trusted.

so a local Release build on an x86-64 Linux or Intel Mac needs an **Intel Haswell (2013) / AMD
Excavator (2015)** CPU or newer — the same floor the shipped binaries carry. A configure on such a
target prints `Anamorph: x86-64 ISA baseline (ADR-0031) ...` so the log says which branch was taken.

Three things about this are easy to get wrong when editing `CMakeLists.txt`:

- **The two flags are one decision and must never be separated.** `-march=haswell` introduces an FMA
  instruction the frozen baseline did not have; `-ffp-contract=off` forbids its use, which is the
  only reason the change is bit-exact. Dropping the second flag moves 88.9 % of output samples and
  costs the GCC/Clang cross-check.
- **arm64 gets nothing**, deliberately (ADR-0031 option 4); MSVC's flag is ADR-0032's, not a
  variant of the GCC/Clang pair. On Apple the flags are
  passed as `-Xarch_x86_64` so a universal build reaches only the `x86_64` slice; an unqualified
  `-march=haswell` is handed to the arm64 driver invocation as well and fails the build.
- **They are compile options, not link options.** Under LTO the codegen happens at link time, but
  both toolchains stream the target CPU/feature set per function into the IR, so the compile-time
  `-march` is what governs the emitted code.

To reproduce the frozen pre-ADR-0031 baseline for a comparison — which the `DEPENDENCY_POLICY`
rule-2 twin dump needs, since a Class-A claim has to be checked both ways — configure with
**`-DANAMORPH_X86_ISA_BASELINE=OFF`**, which emits a `WARNING` naming what was given up.
`-DCMAKE_CXX_FLAGS="-march=x86-64"` does **not** work: the flags live on the `AnamorphHardening`
target, and CMake places target compile options *after* `CMAKE_CXX_FLAGS` on the command line, so
the target's `-march=haswell` is the later one and wins. Since ADR-0032 the option governs MSVC
too (`OFF` drops `/arch:AVX2`), which is exactly how the `windows-avx2-ab` blocking gate builds its
baseline side. A build with the option OFF is measurably slower and is not the shipped
configuration; nothing in CI turns it off outside that gate's baseline half.

Evidence [Verified]: CMakeLists.txt (the `AnamorphHardening` x86-64 baseline block);
`docs/policies/COMPATIBILITY_POLICY.md` ("Runtime compatibility: the x86-64 ISA floor").

## Network domains the build needs (restricted sandboxes)

- Ubuntu apt mirrors (`archive.ubuntu.com` / `ports.ubuntu.com`) — `setup-linux.sh`.
- `github.com` — JUCE source (pinned commit SHA via FetchContent).
- `github.com` for pluginval, including HTTPS redirects to
  `release-assets.githubusercontent.com` or `objects.githubusercontent.com`
  (scripts/acquire-pluginval.py:174-192).

Evidence [Verified]: scripts/setup-linux.sh:8-12.

## Compile definitions (part of the build contract)

`ANAMORPH_VERSION_STRING`, `ANAMORPH_BUILD_NUMBER`, `JUCE_WEB_BROWSER=0`, `JUCE_USE_CURL=0`,
`JUCE_USE_MP3AUDIOFORMAT=0`, `JUCE_USE_OPUS=0`, `JUCE_USE_WEBP=0`, `JUCE_VST3_CAN_REPLACE_VST2=0`,
`JUCE_DISPLAY_SPLASH_SCREEN=0`, `JUCE_REPORT_APP_USAGE=0`, `JUCE_STRICT_REFCOUNTEDPOINTER=1`. `ANAMORPH_BUILD_NUMBER` is the one
of these attached to the single translation unit that reads it rather than to the targets — its
value changes every CI run, and a target-wide definition put that changing value on the command
line of every TU.

`JUCE_USE_MP3AUDIOFORMAT=0` joined the list at the JUCE 9.0.2 bump and is the one entry that
**restates a former default rather than overriding a live one**: the module defaulted it to 0
through 9.0.1 and defaults it to 1 from 9.0.2, so without the pin every shipped binary would gain
an MP3 decoder the product never calls. ADR-0054 carries the reasoning; the five other targets
(`AnamorphTests`, `AnamorphStateTests`, `AnamorphBench`, `AnamorphDspDump`, `AnamorphFuzzState`)
carry the same definition so no build configuration disagrees with the shipped one.
Evidence [Verified]: CMakeLists.txt:505-534 (the `Anamorph` block, `JUCE_USE_MP3AUDIOFORMAT=0` at
:506), :547, :592, :634, :677, :720 (the other five targets).

`JUCE_USE_OPUS=0` and `JUCE_USE_WEBP=0` joined at the JUCE 9.0.3 bump for the same reason from the
other direction: they switch off codecs 9.0.3 **added**, both on by default — Opus (vendored opus,
opusfile and libopusenc) in `juce_audio_formats` and WebP (vendored libwebp) in `juce_graphics`.
Without the pins every shipped binary would compile both, and neither is read or written anywhere
in the product. The new `juce_audio_formats_opus*.c` and `juce_graphics_libwebp_*.c` translation
units are still compiled (JUCE's module build globs every top-level source) but emit no code: one
hidden placeholder symbol per Opus unit, none at all per WebP unit. ADR-0060 carries the reasoning;
the same five targets carry both definitions. Evidence [Verified]: CMakeLists.txt:529-530 and the
two lines after `JUCE_USE_MP3AUDIOFORMAT=0` in each of the other five targets.

## Product namespace (ADR-0063)

CMake uses `tech.rolly.anamorph`; JUCE writes that base to Standalone/VST3/AU
CFBundleIdentifier. Receipt suffixes `.app/.vst3/.au` are a different namespace. RTec/Anmr,
RollyTech/Anamorph and Windows AppId remain unchanged. Run the identity checker self-test and
`python3 scripts/check-product-identity.py --build-dir build` after a native Release build.

Windows installer packaging (Accepted ADR-0064) uses the checked-in independent approved ICO
at `resources/icons/windows/Anamorph.ico`, with no build-time download. It is distinct from
JUCE's generated four-frame resource container. Source/native installer gates reject missing
or altered inputs; ordinary plugin CMake/PNG inputs and compiled runtime behavior are unchanged.


## Explicit offline source-directory overrides

CMake's existing `-DFETCHCONTENT_SOURCE_DIR_JUCE=/path/to/JUCE` override remains supported,
including extracted source archives. A Git checkout rooted at that directory is checked against
an immutable pin just like a fetched checkout. An archive without its own Git metadata is accepted
for trusted offline/development use with an **unverified source identity** warning; no commit SHA
is inferred from its version string or an enclosing repository's HEAD. Broken Git metadata is an
error, and normal fetched sources cannot silently use the archive exception.

The stale-cache checks still apply: reset both `ANAMORPH_JUCE_TAG` and
`ANAMORPH_JUCE_VERSION` when upgrading an existing build. The separate
`-DANAMORPH_JUCE_PATH=/path/to/JUCE` escape hatch retains its intentional local-comparison
behavior. Release/CI evidence for the default 9.0.7 pin must use a verifiable Git checkout.
Verification follows JUCE's configuration; it is not a gate on executing untrusted CMake code.


### Damaged Git metadata (ADR-0071, 2026-11-04)

An explicit archive qualifies only when the source has no `.git` directory entry. Dangling or
unreadable entries are errors, not archives; valid worktree/git-directory links still verify HEAD.
Missing Git tooling permits metadata-free trusted archive overrides, but cannot verify a checkout.
The check still follows JUCE configuration and is not a pre-execution trust boundary. The 28-case
suite covers these cases on CMake 3.22.6 and 3.31.6; see `worklogs/juce905-review/metadata-review.json`.
