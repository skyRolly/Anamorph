# Third-party components in Anamorph

For a release, use its matching versioned NOTICE asset. Repository links below
point to the current development records.

Inventory of third-party software that Anamorph may compile, link or redistribute,
with the licence of each and the exact file the licence was read from. The
platform and final-link evidence limits are recorded below and in the upgrade review.

**This is a factual record, not legal advice.** No licensing or legal determination is made
here; open decisions are listed under [Open licensing decisions](#open-licensing-decisions)
and tracked in [`docs/architecture/RELEASE_HARDENING_PLAN.md`](https://github.com/skyRolly/Anamorph/blob/main/docs/architecture/RELEASE_HARDENING_PLAN.md).
The short attribution notices that must accompany a binary distribution are reproduced in
[`NOTICE`](https://github.com/skyRolly/Anamorph/blob/main/NOTICE).

**Historical 9.0.6 integration:** the SPDX inventory changes the bundled AAX SDK
version from 2.9 to 2.10. The owner retained the dependency under HD-10.
The [ADR-0076 record](https://github.com/skyRolly/Anamorph/blob/main/docs/architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md)
describes the scoped Linux object checks and the remaining platform
inventory and native verification.

**Integrated 9.0.7 (PR #271):** the source SPDX package tuples are unchanged after
normalizing JUCE's version, and the VST3 SDK tree is unchanged from 9.0.6.
The Ogg licence copyright line changed upstream. Representative Linux production-object
and disabled-codec checks passed (PR #271). Matching Release binary/debug
identities and selected linked-code witnesses for Linux, Windows and macOS are
recorded in the [0.11.0 attribution assessment](https://github.com/skyRolly/Anamorph/blob/main/worklogs/JUCE907_0110_ATTRIBUTION_FINALIZATION.md).
They do not constitute a complete final-link or transitive-component census.

## How this inventory was produced

Anamorph has exactly one declared dependency: **JUCE**, fetched by CMake `FetchContent` and
pinned to an immutable commit (`CMakeLists.txt:70-72` (`9.0.7`); ADR-0084). Every third-party component
below therefore arrives *inside the JUCE source tree* — nothing else is vendored, and no
package manager is used.

The previous inventory was verified against JUCE 9.0.5 and its build objects, not from
memory. The 9.0.7 assessment distinguishes selected source, compile and linked
witnesses from unobserved components; exact 0.11.0 release assets still require
their own validation. The verification procedure is:

| Question | How it was answered |
|---|---|
| Which components exist? | `JUCE.spdx.json` at the root of the fetched JUCE checkout — JUCE's own authoritative dependency list. **It moved there at 9.0.2**: `LICENSE.md` carried the inline list through 9.0.1 and now points at this SPDX software bill of materials instead (ADR-0054). |
| What licence does each carry? | the component's real licence file inside the JUCE tree (paths cited per row) |
| Which are actually compiled into Anamorph? | the generated `build/build.ninja` translation-unit list, plus `nm` on the produced object files (e.g. `jcopy_block_row` for libjpeg, `SBAlgorithmCreate` for SheenBidi, `FLAC__*`, `juce::OggVorbisNamespace::*`, `PVG_FT_*` for PlutoVG) |
| Which are present but *not* built? | the relevant compile-time or platform guard and selected build configuration (`#if`, platform guard, or a `FORMATS` value Anamorph does not build). A missing optimized symbol alone does not establish exclusion |

To re-verify after a JUCE bump, repeat exactly that: read the new `JUCE.spdx.json` (before 9.0.2,
the list inside `LICENSE.md`), then re-run the symbol probes against a fresh Release build. See
[`docs/policies/DEPENDENCY_POLICY.md`](https://github.com/skyRolly/Anamorph/blob/main/docs/policies/DEPENDENCY_POLICY.md).

Current main pin: **JUCE 9.0.7**, commit
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` — CMakeLists.txt:71 (`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`). Paths below are relative to that checkout
(`build/_deps/juce-src/` in a local build) unless stated otherwise.

---


**9.0.5 re-verification (ADR-0071, 2026-11-04):** HarfBuzz moves from 14.2.1 to 15.0.0;
its actual `COPYING` and the selected module licence/notice/readme files retain their text.
The SPDX adds no package or changed licence expression; the Gradle wrapper update is Android-only.
PlutoVG transitive FreeType/stb and OpenGL embedded grants were compared separately.
MP3/Opus/WebP remain excluded. Source hashes, compiled-component evidence and validation limits
are recorded in [`worklogs/JUCE905_UPGRADE_REVIEW.md`](https://github.com/skyRolly/Anamorph/blob/main/worklogs/JUCE905_UPGRADE_REVIEW.md).
Commercial JUCE and product distribution decisions remain unchanged.

## 1. Framework

### JUCE

| | |
|---|---|
| **Purpose** | The entire application framework: DSP primitives (oversampling, Linkwitz–Riley filters, `dsp::AudioBlock`), the parameter system (APVTS), GUI, and the VST3/AU/Standalone format wrappers |
| **Origin** | Raw Material Software Limited — <https://juce.com> |
| **Licence** | **Dual: AGPLv3 *or* the commercial JUCE 9 licence** |
| **Licence file** | `LICENSE.md` (JUCE checkout root) |
| **Shipped** | Yes — statically compiled into every Anamorph binary |

JUCE's own words: *"The JUCE Framework modules are dual-licensed under the AGPLv3 and the
commercial JUCE licence."* Every JUCE source file repeats the choice in its header comment
(see e.g. `modules/juce_audio_formats/codecs/juce_MP3AudioFormat.cpp:1-33`).

**The owner has stated the product model (2026-07-26): closed-source commercial.** That
model cannot satisfy the AGPLv3 arm, so the commercial JUCE 9 licence must be in place
before commercial distribution; obtaining it (and which tier) remains an open owner action —
see [Open licensing decisions](#open-licensing-decisions). The repository currently declares
no licence of its own.

---

## 2. Components in applicable builds

These components arrive via JUCE modules; none is separately vendored by this
repository. Applicable formats, platform guards and LTO affect the linked
binary. A source or object-file record alone does not prove final-link survival
in every VST3, AU or Standalone artifact.

| Component | Purpose in Anamorph | Licence | Licence file (in the JUCE tree) |
|---|---|---|---|
| **Steinberg VST 3 SDK** | The VST3 plug-in interface Anamorph implements | MIT (Steinberg Media Technologies GmbH, 2025) — but see §3 | `modules/juce_audio_processors_headless/format_types/VST3_SDK/LICENSE.txt` (identical texts in `base/`, `pluginterfaces/`, `public.sdk/`) |
| **HarfBuzz** | Text shaping for every label and readout in the GUI | "Old MIT" (HarfBuzz's own term) | `modules/juce_graphics/fonts/harfbuzz/COPYING` |
| **SheenBidi** | Unicode bidirectional text ordering for the GUI | Apache License 2.0 — © 2016-2025 Muhammad Tayyab Akram | `modules/juce_graphics/unicode/sheenbidi/LICENSE` |
| **LunaSVG** | SVG rasterisation in JUCE's `Drawable` path | MIT — © 2020-2025 Samuel Ugochukwu | `modules/juce_graphics/drawables/lunasvg/LICENSE` |
| **PlutoVG** | 2-D vector rasteriser used by LunaSVG | MIT — © 2020-2025 Samuel Ugochukwu | `modules/juce_graphics/drawables/lunasvg/plutovg/LICENSE` |
| **FreeType** (vendored *inside* PlutoVG) | Scanline rasteriser, path stroker and fixed-point maths — `plutovg-ft-raster.c`, `plutovg-ft-stroker.c`, `plutovg-ft-math.c` | FreeType Project Licence (FTL) — © 1996-2002, 2006 David Turner, Robert Wilhelm, Werner Lemberg | `.../lunasvg/plutovg/source/FTL.TXT` |
| **stb_truetype / stb_image / stb_image_write** (vendored inside PlutoVG) | TrueType glyph extraction and image encode/decode inside PlutoVG | MIT **or** public domain (Unlicense), at the recipient's choice — © 2017 Sean Barrett | licence text at the end of `.../plutovg/source/plutovg-stb-truetype.h` (same in the other two headers) |
| **libpng** | PNG image decoding | PNG Reference Library License v2 | `modules/juce_graphics/image_formats/pnglib/LICENSE` |
| **libjpeg (IJG)** | JPEG image decoding | Independent JPEG Group licence — **carries a mandatory acknowledgement** (see below) | `modules/juce_graphics/image_formats/jpglib/README` §LEGAL ISSUES |
| **zlib** | Deflate/inflate used by JUCE's zip and PNG paths | zlib licence — © 1995-2026 Jean-loup Gailly and Mark Adler | `modules/juce_core/zip/zlib/README` (§"Copyright notice") |
| **FLAC** | Audio-file reading via `juce_audio_formats` | BSD 3-clause — © Josh Coalson / Xiph.Org Foundation | `modules/juce_audio_formats/codecs/flac/Flac Licence.txt` |
| **Ogg Vorbis** (libogg 1.3.6, libvorbis 1.3.7, with JUCE-documented changes) | Audio-file reading via `juce_audio_formats`; Ogg and Vorbis compile as separate C translation units | BSD 3-clause - Xiph.org Foundation; Ogg copyright 2002, Vorbis copyright 2002-2020 | `modules/juce_audio_formats/codecs/ogg/COPYING`, `modules/juce_audio_formats/codecs/vorbis/COPYING` and their `JUCE_UPSTREAM.txt` files. The licence terms match; the copyright lines differ. |
| **GLEW / Mesa / Khronos OpenGL declarations** | The OpenGL entry points in `juce_gl.h` (used by the macOS/Windows GPU compositing path; Anamorph renders CPU-side on Linux per ADR-0011) | BSD (GLEW), MIT (Mesa), MIT (Khronos) | `modules/juce_opengl/opengl/juce_gl.h`, between the `BEGIN_GLEW_LICENSE` / `END_GLEW_LICENSE` markers |
| **AudioUnitSDK** | The AU wrapper — **macOS builds only** | Apache License 2.0 | `modules/juce_audio_plugin_client/AU/AudioUnitSDK/LICENSE.txt` |

FLAC and Ogg Vorbis are enabled for compilation because `JUCE_USE_FLAC` and
`JUCE_USE_OGGVORBIS` default to `1` (`modules/juce_audio_formats/juce_audio_formats.h:74-76,101-103`)
and Anamorph does not override them. Linked-code witnesses in the historical
Windows Release artifacts and the limits of other-platform symbol observations
are recorded in [`worklogs/JUCE907_UPGRADE_REVIEW.md`](https://github.com/skyRolly/Anamorph/blob/main/worklogs/JUCE907_UPGRADE_REVIEW.md).
Anamorph itself never reads audio files; the codecs come along with the module.

### Notices that are *mandatory*, not courtesy

Several of the above have attribution or licence-text requirements for binary distribution.
[`NOTICE`](https://github.com/skyRolly/Anamorph/blob/main/NOTICE) carries the pinned-source notice and licence texts, including the full
Apache 2.0 and OpenGL header grants. This file and `NOTICE` are published as
**version-named assets on every GitHub release**, next to the zips and installers. The
packages themselves are deliberately lean and, since 2026-07-26 (owner decision), each
`INSTALL.txt` inside them carries installation instructions only — so these release-page
assets are the **sole** carrier of the IJG acknowledgement, and a release must not be
published without them (`docs/policies/RELEASE_POLICY.md` §"Third-party attribution").
Anyone redistributing the binaries away from the release page must carry `NOTICE` and this
file along:

- **libjpeg (IJG)** — condition (2): *"If only executable code is distributed, then the
  accompanying documentation must state that 'this software is based in part on the work of the
  Independent JPEG Group'."* The IJG licence also forbids using an IJG author's or company name
  in advertising.
- **FLAC** and **Ogg Vorbis** (BSD 3-clause) — *"Redistributions in binary form must reproduce
  the above copyright notice, this list of conditions and the following disclaimer in the
  documentation and/or other materials provided with the distribution."* The third clause also
  forbids using the Xiph.Org Foundation name to endorse the product.
- **HarfBuzz** requires the copyright notice and its two disclaimer paragraphs to appear in all
  copies; **SheenBidi**'s and **AudioUnitSDK**'s Apache-2.0 terms require the licence and
  attribution notices to be carried along (AudioUnitSDK reaches the macOS AU binary only; its
  `NOTICE` section was added 2026-08-31 — engineering-review finding ER-DEP-01, which caught the
  two same-licence components getting opposite treatment).

- **FreeType** (FTL) requires binary distribution documentation to state that the software is
  based in part on the work of the FreeType Team. `NOTICE` includes that statement and the
  additional copyright credit encouraged by the licence.

zlib and libpng ask for acknowledgement but explicitly do *not* require it; it is given anyway.
**stb** offers MIT and public-domain alternatives. `NOTICE` includes the MIT
copyright and permission text; the choice and applicable distribution terms
remain part of the owner/legal review.

> **Two of these are not in JUCE's own dependency list** (`LICENSE.md` through 9.0.1,
> `JUCE.spdx.json` from 9.0.2). FreeType and stb reach the
> build *transitively*, vendored inside PlutoVG rather than by JUCE directly, so reading JUCE's
> list alone would have missed both. This is why the verification step above walks the actual
> compiled translation units (`juce_graphics_lunasvg.c` `#include`s `plutovg-ft-raster.c`,
> `plutovg-ft-stroker.c`, `plutovg-ft-math.c`, `plutovg-font.c` and `plutovg-surface.c`; the
> compiled object carries 30 `PVG_FT_*` symbols) instead of trusting an upstream manifest. Repeat
> that walk after any JUCE bump.

---

## 3. Steinberg VST 3 — separate review required

The VST 3 SDK **source code** bundled with JUCE 9.0.7 (byte-identical to the copies in 9.0.3 and 9.0.2) is under the **MIT licence**
(`.../VST3_SDK/LICENSE.txt`, "Copyright (c) 2025, Steinberg Media Technologies GmbH"). That is a
change from older SDK releases, which were dual-licensed GPLv3 / proprietary agreement — earlier
Anamorph documentation described that older arrangement and has been corrected.

The MIT grant covers the code. It does **not** cover the "VST" name and logo, or the terms on
which VST 3 plug-ins may be developed and distributed. Evidence in the pinned tree:

- `.../VST3_SDK/VST3_Usage_Guidelines.pdf` ships alongside the SDK.
- `.../VST3_SDK/README.md` states that the full VST 3 SDK obtained from Steinberg contains
  *"the **Steinberg VST 3 Plug-In SDK Licensing Agreement** that you have to sign if you want to
  develop or host **VST 3** plug-ins."*

> **Commercial VST3 distribution requires reviewing Steinberg's licensing requirements
> separately.** This repository makes no determination about which agreements apply, whether one
> must be signed, or how the VST trademark may be used. That review is an owner action and is
> tracked as an open item in `docs/architecture/RELEASE_HARDENING_PLAN.md`.

---

## 4. Present in the JUCE tree but NOT built into Anamorph

Listed for completeness so a future audit does not have to re-derive the source
guards and configuration. The recorded earlier Linux object check and later
binary-symbol observations have platform and optimization limits; absent symbols
alone do not prove that all possible inlined code is absent.

| Component | Licence (per JUCE's dependency list / its own file) | Why it is not in Anamorph |
|---|---|---|
| **JUCE MP3 decoder** | JUCE's own terms | **The module default flipped at 9.0.2** — `JUCE_USE_MP3AUDIOFORMAT` was **0** through 9.0.1 (`juce_audio_formats.h:117-119`) and is **1** from 9.0.2 (`:110-112` at 9.0.2, `:134-136` at 9.0.3), which also dropped the patent/IP disclaimer that stood beside it. Anamorph now pins the flag to **0** explicitly (`CMakeLists.txt:520`, and the five other targets), so `juce_MP3AudioFormat.cpp`'s body is still `#if`-ed out and **Anamorph still ships no MP3 decoder** — the sentence this row has always made, kept true by the pin rather than by the default. Anamorph calls no `AudioFormat` API, so the decoder would be dead code either way. |
| **Opus** (opus 1.6.1, opusfile 0.12-59-g6dfd29e, libopusenc 0.3) | BSD 3-clause — © 2001-2023 Xiph.Org, Skype Limited, Octasic, Jean-Marc Valin and others (per `opus/COPYING`; opusfile and libopusenc carry their own BSD 3-clause files) | **New in JUCE 9.0.3, and ON by default** (`JUCE_USE_OPUS`, `juce_audio_formats.h:110-112`). Anamorph pins the flag to **0** on every target (`CMakeLists.txt:529`, and the five other targets; ADR-0060), so `juce_audio_formats_opus.c` and `juce_audio_formats_opusfile.c` each compile to a single hidden placeholder symbol and no Opus code. Licence files: `modules/juce_audio_formats/codecs/opus/{opus,opusfile,libopusenc}/COPYING`. |
| **libwebp** 1.6.0 | BSD 3-clause — © 2010 Google Inc., with a separate patent grant (`PATENTS`) | **New in JUCE 9.0.3, and ON by default** (`JUCE_USE_WEBP`, `juce_graphics.h:127-129`). Anamorph pins the flag to **0** on every target (`CMakeLists.txt:530`, and the five other targets; ADR-0060), so the ten `juce_graphics_libwebp_*.c` translation units compile to objects with no defined symbols. Licence files: `modules/juce_graphics/image_formats/libwebp/COPYING` and `PATENTS`. JUCE's own build helper `juceaide`, which runs on the build machine and is not shipped, is built with JUCE's defaults and does contain libwebp. |
| **LV2 SDK** (lv2, lilv, serd, sord, sratom) | ISC | `juce_audio_processors_headless_lv2_libs.cpp` is compiled but its content is behind `#if JUCE_INTERNAL_HAS_LV2`; the object contains no `lv2_`/`lilv_`/`serd_`/`sord_`/`sratom_` symbols. Anamorph neither builds an LV2 plug-in nor hosts plug-ins. |
| **AAX SDK** | Proprietary Avid AAX licence / GPLv3 | AAX is **Not Supported** (`docs/policies/COMPATIBILITY_POLICY.md`); it is not in Anamorph's CMake `FORMATS`. |
| **Steinberg ASIO SDK** | Proprietary Steinberg ASIO licence / GPLv3 | Only the licence file and three headers are present (`modules/juce_audio_devices/native/asio/`); `JUCE_ASIO` is not enabled, and the SDK proper is not vendored. |
| **Oboe** | Apache License 2.0 | Android audio backend; Anamorph targets Linux/Windows/macOS only. |
| **CHOC (incl. QuickJS)** | ISC (CHOC), MIT (QuickJS) | Lives in `juce_javascript`, a module Anamorph does not link. |
| **Box2D** | zlib | Lives in `juce_box2d`, a module Anamorph does not link. |
| **pslextensions** | Public domain | Presonus VST3 extension headers; not referenced by Anamorph. |
| **ARA** | — | No ARA SDK is present in the pinned tree; the ARA translation unit compiles empty. |
| **reaper-sdk, Projucer icons, Android Gradle wrapper** | zlib / MIT / Apache 2.0 | JUCE examples, bundled apps and build tooling — not part of a plug-in build. |

---

## 5. Dynamically linked system libraries

These are resolved at load time. The following historical `ldd` list includes
transitive dependencies on that Linux system, not a universal list for every
distribution:

`libX11`, `libxcb`, `libXau`, `libXdmcp`, `libGL`, `libGLX`, `libGLdispatch`, `libEGL`,
`libfreetype`, `libfontconfig`, `libpng16`, `libz`, `libexpat`, `libbrotlicommon`,
`libbrotlidec`, `libbz2`, `libbsd`, `libmd`, `libstdc++`, `libgcc_s`, `libm`, `libc`.

The 9.0.7 Windows VST3 inspected in the upgrade record imports system DLLs and
Microsoft C++ runtime DLLs including `MSVCP140.dll`, `VCRUNTIME140.dll` and
`VCRUNTIME140_1.dll`. The inspected loose Windows artifact does not contain
those runtime DLLs; the installer source does not list them as files. Runtime
availability and redistribution terms require separate owner/legal review.
macOS imports system frameworks and libraries; platform and format differences
are recorded in the source-bound audit rather than assumed from the Linux list.

---

## 6. Build- and CI-only tools

Used to produce or validate releases; **never redistributed inside a release artifact**, so no
notice obligation attaches to the shipped product.

| Tool | Where | Note |
|---|---|---|
| **pluginval** (Tracktion) | `scripts/run-pluginval.sh` / `.ps1` — downloaded at validation time | The validation gate; not packaged. `scripts/pluginval-release.json` pins its release and per-platform archive and executable hashes. |
| **Inno Setup 6** | Preinstalled on the `windows-latest` GitHub runner; compiles `packaging/windows/Anamorph.iss` | Produces the installer; the compiler itself is not shipped. |
| **`pkgbuild` / `productbuild`** | macOS runner, `packaging/macos/build-pkg.sh` | OS-native tools. |
| **GitHub Actions** (`actions/checkout`, `actions/upload-artifact`, `actions/download-artifact`, `github/codeql-action`, `actions/dependency-review-action`, `microsoft/msvc-code-analysis-action`) | `.github/workflows/` | CI only. |

---

## Open licensing decisions

These require an **owner/business decision** and are deliberately left open here. None of them
is resolved by this document.

1. **Obtaining the commercial JUCE 9 licence tier.** JUCE 9 modules are AGPLv3 *or*
   commercial. The owner has stated the product intent (2026-07-26): **Anamorph is a
   closed-source commercial plugin.** The AGPLv3 arm requires offering the source under
   AGPLv3-compatible terms, which a closed-source distribution model does not do — so as a
   factual consequence of that stated intent, **a commercial JUCE licence must be in place
   before commercial distribution**. Which tier, and its acquisition, remain owner/legal
   actions; nothing in this repository records that purchase.
2. **Anamorph's own licence.** The repository root has **no `LICENSE` file**, so the terms under
   which Anamorph's own source and binaries are offered are undeclared. [`NOTICE`](https://github.com/skyRolly/Anamorph/blob/main/NOTICE) and
   `README.md` §Licensing state the product model; `docs/user/USER_MANUAL.md`,
   `docs/user/INSTALLATION.md` and each package's `INSTALL.txt` carry a copyright line only.
   None of them grants anything.
3. **An end-user licence agreement (EULA)** for the distributed binaries, if the product is to be
   sold. The installers do not currently present one. [`EULA.md`](https://github.com/skyRolly/Anamorph/blob/main/EULA.md) is an **unapproved
   draft** — not in force, not shipped — listing the ten decisions its approval needs.
4. **Steinberg VST 3 requirements** for commercial distribution and trademark use — see §3.

Blockers 1–4 are recorded in `docs/architecture/RELEASE_HARDENING_PLAN.md` (RH-R11 / RH-F1;
RH-R10 / RH-F2 for the Steinberg item) and indexed with the remaining owner decisions in
`docs/COMMERCIAL_STATUS.md` §4. They are **not** engineering tasks and cannot be closed
by a code change.
