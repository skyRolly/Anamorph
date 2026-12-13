# DEPENDENCY_POLICY.md

**JUCE 9.0.7 integration — 2026-12-13 UTC:** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) merged as `801270bd955737a400b501e34f741b94ecf6b8ba` under [ADR-0084](../architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md). The owner approved implementation; remaining compatibility validation, native/Level-5 acceptance and release approval remain separate.

**Historical JUCE 9.0.6 integration:** HD-10 retained the prior integrated pin under [ADR-0076](../architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md). Qualified verification and native/Level-5 acceptance remain separate. The 9.0.5 acceptance keeps its original scope. Both LR4 test profiles use the same JUCE pin. Their source selection only changes which first-party crossover implementation the tests compile.

**Integration — 2026-11-04:** owner-authorized [PR #213](https://github.com/skyRolly/Anamorph/pull/213) merged as `18a51df773d8701004fe86e85df820fdf6949f2d`; its tree equals approved head `520537e849b3f42a4300d55acc652a354d360025`. ADR-0071 remains **Accepted**. At that integration, `main` pinned JUCE **9.0.5** at `d60b7a78030661574a615b586d9325ba7a7fa7dd`. Level-5 listening and native/manual acceptance are **PASS — owner-attested**; execution date, exact payload and environment were not supplied. No new release is authorized.

Source-bound automated evidence and the actual post-merge CI links are in the upgrade worklog.


Repository Governance Policy. Third-party dependency locking and upgrade safety.

## Current dependencies

| Dependency | Pin | Mechanism | Evidence |
|---|---|---|---|
| **JUCE** | **9.0.7**, pinned by **immutable commit SHA** `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` — CMakeLists.txt:71 (`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`) | CMake `FetchContent` (`GIT_SHALLOW`), overridable via `-DANAMORPH_JUCE_PATH` | CMakeLists.txt:70-72, 89-96 (`9.0.7`) |
| **pluginval** | Exact release and archive/executable SHA-256 in `scripts/pluginval-release.json` | Both wrappers call `scripts/acquire-pluginval.py` (Python standard library) | `scripts/test-pluginval-acquisition.py`; RH-F6 |
| **C++ standard** | C++23 | `CMAKE_CXX_STANDARD 23`, extensions off (ADR-0027) | CMakeLists.txt:16-18 |
| **Clang** (the Linux **release** build `linux`, plus `merge-check`, the sanitizer, realtime and fuzz jobs) | **major pinned — 22**, upstream stable and **asserted to be the release build**: `setup-llvm-apt.sh` carries the `llvmorg-<version>` tag commit per major and refuses both an unrecorded major and a build from any other commit (ADR-0028 sets the rule; **ADR-0033** adds the assertion and records why 23 is not yet adoptable) | `ANAMORPH_CLANG_VERSION`, the single authority, consumed by every consuming job's install, their ccache lineages and `--clang-major`. Installed from **apt.llvm.org** by `scripts/setup-llvm-apt.sh`, which verifies the signing key by fingerprint and installs `clang-<n>`, `lld-<n>` and `libclang-rt-<n>-dev` together so the LTO link is version-matched by construction. **Since ADR-0030 this toolchain SHIPS the Linux artifact**, so a bump is no longer exempt from rules 2–3 | .github/workflows/build.yml:126-128 |
| **GCC** (`linux-lto-tests` only — the **compatibility** compiler; **ships nothing**) | **major pinned — 16**, patch deliberately unpinned: the floating `gcc:16` tag resolves to the newest stable 16.x | `ANAMORPH_GCC_VERSION`, consumed by the ccache lineage, the major assertion and `--gcc-major`. Supplied as the official upstream toolchain image because **no package source ships a released GCC 16** for a runner-available Ubuntu — noble stops at `g++-14`, and both `ubuntu-toolchain-r/test` and Ubuntu 26.04 carry only pre-16.1 trunk snapshots. A checker wants patch updates automatically; a shipping toolchain must not, which is why this is the one weak pin here | .github/workflows/build.yml:129 |
| Linux system libs | distro packages | `scripts/setup-linux.sh`, in two profiles (ALSA, JACK, X11, FreeType, GTK/WebKit, mesa, **EGL — required by JUCE 9's Linux GL context path**, plus `python3`; `full` adds the host toolchain, curl/unzip, xvfb and lld) | setup-linux.sh |
| **GitHub Actions** | **every ref pinned to a commit SHA**, with its version in a trailing comment | **Dependabot**, weekly, two semver-split groups (it reads and rewrites that comment) | .github/dependabot.yml |
| Runner images | floating `*-latest`, except `macos-15-intel` for native Intel and `ubuntu-24.04` for shipping `linux` and test-only `tsan` (Accepted ADR-0073). `linux-lto-tests` keeps its floating host and `gcc:16` compiler container | GitHub's rollout within the selected image family; explicit pins require review | build.yml `runs-on:` |

## Version-lock reasoning

- **Product icon inputs are vendored and content-pinned**, not fetched during a build.
  `resources/icons/PROVENANCE.json` records approved B0 source commit `35cf982` and SHA-256
  values; `scripts/check-icons.py` verifies both files and their ICON_BIG/ICON_SMALL bindings.
  This adds no code dependency and changes no JUCE/toolchain pin. Future artwork or source
  changes require owner approval and refreshed provenance. Decision and scope: ADR-0062.
  Its 2026-10-29 amendment uses macOS's existing `sips`/`iconutil` for complete compatible
  resources; native AppKit regressions use the developer tools' Swift compiler. No new
  product library, downloaded icon container, artwork version or JUCE/toolchain pin is added.

- **JUCE is pinned to an exact IMMUTABLE commit** (`ae9ad0d…` = tag 9.0.7; `ANAMORPH_JUCE_VERSION`
  carries the human-readable version), not a branch, `latest`, or a mutable tag *name* — since the
  0.8.13 cycle the SHA pin also protects against an upstream re-pointed tag (ADR-0022). JUCE is
  the framework for the entire DSP (oversampling, Linkwitz-Riley filters, `dsp::AudioBlock`),
  parameter system (APVTS), GUI, and plugin-format wrappers — an unpinned bump can silently change
  DSP behaviour, latency, the editor/X11 embedding path (the 0.8.5 incident lives in JUCE's X11
  host code), and the parameter/state ABI. The pin makes builds reproducible and keeps the audited
  behaviour stable. Evidence [Verified]: CMakeLists.txt:70-72, 89-96; the X11 dependency is
  documented in ADR-0011.
- **The pinned JUCE base and effective source have distinct identities.**
  ADR-0083 defines separate ordered-confirmation patches for X11, Darwin,
  and Windows.
  Both FetchContent and the clean pinned local checkout route verify the
  original Git object, apply their platform patch in a build-owned directory,
  and verify a canonical inventory of the complete effective tree. The
  effective binary directory and its juceaide cache share that identity.
  Explicit alternative comparisons use the original sources.
- **Cached 9.0.2/9.0.3/9.0.4/9.0.5/9.0.6 pins cannot silently survive the 9.0.7 upgrade.** Without a local JUCE path,
  configuration fails before FetchContent if either cached pin field still identifies 9.0.2, 9.0.3, 9.0.4, 9.0.5 or 9.0.6,
  and prints the command to reset both. Other overrides are retained; an intentional older-JUCE
  comparison uses `ANAMORPH_JUCE_PATH`. Evidence [Verified]: `cmake/CheckJuceCache.cmake`,
  `tests/juce_cache_tests.py` (fresh/reused caches, partial resets, overrides and local checkouts).
- **Three `JUCE_*` module defaults are pinned because upstream changed them under the product.**
  `JUCE_USE_MP3AUDIOFORMAT` defaulted to 0 through 9.0.1 and defaults to **1** from 9.0.2. Anamorph
  pins it to **0** on all six targets that carry the `JUCE_*` contract, which keeps the shipped
  binary's content and `THIRD_PARTY_LICENSES.md`'s "ships no MP3 decoder" claim as they were: the
  flag is the no-op, the omission would have been the change. Rule 5 governs it from here.
  Evidence [Verified]: CMakeLists.txt:520, 561, 613, 655, 698, 741; ADR-0054.
  **9.0.3 added two more by adding codecs rather than flipping one:** `JUCE_USE_OPUS` (vendored opus,
  opusfile and libopusenc) and `JUCE_USE_WEBP` (vendored libwebp) both arrive defaulting to **1**.
  Anamorph pins both to **0** on the same six targets for the same reason — the product reads and
  writes neither format, and two more third-party libraries in every binary would be dead code that
  `THIRD_PARTY_LICENSES.md` and `NOTICE` do not carry. Evidence [Verified]: CMakeLists.txt:529-530;
  ADR-0060.

## Update mechanisms

One row per externally maintained thing, and **why** that mechanism rather than a bot. Automation is
not the default here and neither is hand-maintenance; the question asked of each is whether an
automated PR would carry information a human could act on.

| Category | Mechanism | Why |
|---|---|---|
| GitHub Actions refs | **Dependabot**, weekly, two groups split by semver impact | The only Dependabot ecosystem this repository has. Every ref is a **commit SHA** with its version in a trailing comment (2026-08-18): a bare `@vN` is a mutable tag, and an action runs on the runner *with the job's credentials* — a privilege JUCE, which this project already pins by immutable SHA for the weaker reason, never has. The cost is accepted deliberately: a SHA pin is rewritten on every release rather than only on a major, so more dependencies move, which is what the update-type grouping absorbs. Grouping also keeps a multi-ref family (`codeql-action/{init,analyze,upload-sarif}`) moving together; splitting minor/patch from major is what stops one major blocking every safe bump. `microsoft/msvc-code-analysis-action` is excluded — see `.github/dependabot.yml` for the reason and `.github/workflows/msvc.yml` for the pin. |
| **JUCE** | manual, ADR + Architecture Review (rules 1–5 below) | An unpinned bump can silently move DSP behaviour, latency, the editor/X11 path and the state ABI. The evidence a bump needs is a twin dump and a Level-5 audition, which no bot can produce. CMake is not a Dependabot ecosystem in any case, and Renovate has **no CMake manager at all** (its only C/C++ manager is Conan), so "automate it" is not an available option, only a hand-written regex would be. |
| **Clang major** | manual, ADR-gated, and deliberately so — **re-tested after the move to apt.llvm.org, not inherited** | Still not expressible to Dependabot: it is a workflow `env:` value, and Dependabot parses no `env:` key in any ecosystem, nor any apt/deb one. Renovate *does* have a `deb` datasource and could point at an apt.llvm.org suite — so the honest reason is not "no tool can see it" but that **the PR could not be green**: `check-clang-warnings.py` exits 2 whenever the pin and the baseline's `# clang-major:` disagree, and reaching green means building with the new compiler and regenerating the site counts, which *is* the review. Every firing would also burn the full pluginval gate. The guard is the mechanism: it makes a stale pin a loud, specific failure instead of a silent comparison against another compiler's diagnostics. The human trigger is upstream's own release page — llvm.org's *Latest LLVM Release* banner, corroborated by the per-release documentation at `releases.llvm.org/<version>/` — checked when upstream cuts a stable major, and a release candidate does not qualify. ADR-0028 named `apt.llvm.org/llvm.sh`'s `CURRENT_LLVM_STABLE` as that one page; it is kept as cheap corroboration only, because it **lags**: it still read 22 five days after 23.1.0 shipped (ADR-0033). And a release existing is **not** the same as a release being installable: the second question is answered by the `.deb`'s own build commit, which `setup-llvm-apt.sh` now asserts against the `llvmorg-<version>` tag. |
| Runner images (`*-latest`) | GitHub's rollout, watched by hand | Labels float except `macos-15-intel` and the two measured `ubuntu-24.04` corrections in Accepted ADR-0073. Dependabot does not touch `runs-on:`. Renovate extracts runner labels but then **skips** any that are not a numeric version. A shipping-label change remains gated by `ARCHITECTURE_REVIEW_GATE.md` rule 3; detector failures require measurement before changing a pin. |
| apt / brew packages | unpinned, installed per job | No ecosystem covers either (`apt`, `deb` and `homebrew` are absent from Dependabot's 33). They are build-environment tools, not linked dependencies: `ninja`/`cmake` do not enter the artefact, and `ccache` is explicitly optional — the jobs fall back to no launcher with a `::warning::` rather than failing. The Clang packages are the exception and are pinned by major above. |
| Hand-run validation tools (`actionlint`; the SchemaStore `dependabot-2.0.json` schema) | unpinned, fetched when used | Neither runs in CI — they are local checks the contributor workflow leans on, so a version drift shows up as a different answer in front of a human, not as a silent gate change. Both are named here because this change made them load-bearing: `actionlint` 1.7.7 has a known false positive on this repository (`macos-15-intel` is absent from its built-in label list), and the SchemaStore schema is the **only** machine-readable Dependabot schema in existence — GitHub publishes none — so it is the authority a `dependabot.yml` edit is checked against. Pin either one only if it starts gating in CI. |
| **pluginval** | Manual reviewed content lock; no automatic updater | RH-F6 implemented: version, official URLs/asset IDs, archive lengths and SHA-256 values share one lock. Acquisition verifies before extraction and checks the entire extracted tree against the independently reverified cached archive on every use. See the upgrade procedure below. |

**Renovate was evaluated and not adopted.** It is the only tool that could reach the two categories
Dependabot cannot (the Clang env value via `custom.regex`, runner labels via `github-runners`), and on
inspection it delivers neither: the Clang PR could not be green, and the runner-label manager discards
`*-latest`. It has no CMake manager, so JUCE stays hand-written either way. Against that, adopting it
means a second bot's app install and config to maintain for one repository. The conclusion is about
capability, not preference — re-open it if Renovate gains a CMake/FetchContent manager or if this
repository ever grows a real package manifest.

## pluginval content lock and manual upgrades

`scripts/pluginval-release.json` is the only release authority for both wrappers. The initial
pin is the already used official **v1.0.4**, not a validator upgrade. Its annotated tag object is
`c6dfeaeac8e729c468d2b43a739e19ef4be922e1`, targeting source commit
`ed19c2c16b57a6d94db391bea3ef4a80b769d5bf`. The lock records the three official asset IDs,
URLs, byte counts, archive hashes and executable member hashes. The archives were independently
retrieved and rehashed before committing the lock. The upstream API digest fields were null:
these are measurements of official release bytes, **not upstream signed checksums or proof
that the binaries were built from that source commit**. The complete macOS bundle is verified
against those locked archive bytes, including metadata, resources and code-signature files.

A manual upgrade requires a reviewed change:

1. Select an official Tracktion/pluginval release; inspect its release/tag provenance and all
   three archives as data. Independently calculate archive SHA-256, lengths and executable
   SHA-256; inspect member paths/types and the full macOS bundle. Do not execute downloads
   merely to inspect them or derive a new expected hash during normal acquisition.
2. Update the single lock with those measured values and official asset URLs/IDs. Never replace
   a mismatched pin with the hash of whatever a failed download happened to return.
3. Run `python3 scripts/test-pluginval-acquisition.py` and the existing
   `scripts/run-pluginval.sh --self-test`; on Windows use
   `python scripts/test-pluginval-acquisition.py --require-powershell`. Review refusal cases
   and let ordinary CI exercise the unchanged production gates after source publication.
4. Review the lock, provenance and gate evidence together. No updater, package manager or new
   service is installed. This initial pin changes no product dependency or validation semantics;
   existing Accepted platform ADR provenance and unexecuted acceptance evidence remain effective.

## Upgrade rules

1. A JUCE version bump is a **Build System change** → `ARCHITECTURE_REVIEW_GATE.md` + an ADR.
2. After any bump: full DSP self-tests + pluginval at the configured strictness
   (`ANAMORPH_PLUGINVAL_STRICTNESS` in `.github/workflows/build.yml`) in **both modes**
   (deterministic and `--randomise` ×3) on all three OSes, **and** a manual audition (Level 5) — a
   JUCE change can move DSP/latency/editor behaviour invisibly to the headless gate. The
   **bit-identity proof uses the committed harness**, `tests/dsp_dump.cpp`
   (`-DANAMORPH_BUILD_DSPDUMP=ON`): build it against both JUCE checkouts with otherwise identical
   flags and `diff` the two outputs. Every previous bump satisfied this rule with a scratchpad tool
   that was thrown away afterwards, so the gate was permanent and the instrument was not — which is
   how the 8.0.14 → 9.0.0 run first produced a scenario set that left `algoAmount` at its identity
   default and hashed all four algorithms the same, reporting a confident nothing. The committed
   harness checks itself for exactly that before printing anything (`docs/procedures/TESTING.md`
   §Proving a dependency bump is bit-identical). **And re-verify ADR-0057's store-side precondition**
   (precondition 2): `AudioProcessorValueTreeState`'s `ParameterAdapter` must still store
   `unnormalisedValue` release-or-stronger (at 9.0.2, a `seq_cst` assignment in `parameterValueChanged`;
   unchanged through 9.0.5 (ADR-0071), where `juce_AudioProcessorValueTreeState.cpp` is byte-identical — ADR-0060 / ADR-0061).
   A relaxed store there lets the bulk-swap handshake trust a mixed snapshot on ARMv8, and no x86-64 test
   and no lint can see it.
3. Re-verify the `RELEASE_COMPATIBILITY_CHECKLIST.md` (latency reporting, session reload) after a bump —
   **and the two shipped attribution documents**: `THIRD_PARTY_LICENSES.md` *and* `NOTICE` both state
   the pinned JUCE version/commit, and both must move with the pin. (Added 2026-08-31: the 9.0.0 → 9.0.1
   bump's doc-sync list named only THIRD_PARTY_LICENSES + TRADEMARKS, so `NOTICE` shipped a wrong
   pin line for a full version — ER-DOC-02.) **The 9.0.1 → 9.0.2 bump found six more homes for the
   pin** and they are named here so the next one does not have to re-derive them: `README.md`,
   `docs/procedures/BUILD.md`, `docs/procedures/TROUBLESHOOTING.md`, `.github/dependabot.yml`,
   `TRADEMARKS.md` and `docs/COMMERCIAL_STATUS.md`. `grep -rn "JUCE 9\.0\." --include='*.md'` finds
   the set; a measurement dated against an older tree keeps its date and gains the re-verification,
   it is not rewritten. **The 9.0.2 → 9.0.3 bump found the other half: citations INTO JUCE move.**
   The pin homes are found by version string and checked by `scripts/check-citations.py`; a
   `juce_*.cpp:NNN` citation in a comment or document is checked by nothing, and 9.0.3 moved lines in
   six cited files (the VST3 wrapper by −1 past its line 2498, the macOS peer by +46, the X11 and
   Windows peers, the posix file stream, the Linux message queue). Map every cited file between the
   two trees, re-aim the live citations, and record the map in the bump's ADR (ADR-0060 §Citation
   map); accepted ADRs keep the line numbers of the tree they were written against.
4. Prefer the offline path (`-DANAMORPH_JUCE_PATH`) for reproducibility in restricted CI.
5. `JUCE_*` compile flags in `CMakeLists.txt:510-534` (no webview, no curl, no splash, strict
   ref-counted pointer) are part of the dependency contract; changing them is a build change.

## Compliance log

- **JUCE 9.0.5 to 9.0.6** - [ADR-0076](../architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md) records the integrated [PR #250](https://github.com/skyRolly/Anamorph/pull/250), the HD-10 retention decision and its historical verification scope.

- **JUCE 9.0.3 → 9.0.4** — **ADR-0061, Accepted (owner approval 2026-10-21 UTC)**, requested 2026-10-21 inside **0.9.9**, planned
  **2026-10-22**. Immutable commit `3fb5cbc0340758596dac39f7c8de47d562b4896e`; codec flags unchanged,
  all fifteen module declarations change version only, and no third-party package or licence moves.
  **32/32 twin-dump scenarios bit-identical**, latency included, from one frozen `e0532bc` tree;
  both self-checks pass. APVTS's implementation/store is unchanged. XML parser and built-format
  wrappers are unchanged; String/XML output, MessageManagerLock and platform GUI/device changes are
  audited. Seven cache tests and the actual wrapper cover refusal/reset of an existing 9.0.3 pin,
  with legacy 9.0.2 protection retained. Runtime measurements and the local GCC 14 ABI limitation:
  `worklogs/JUCE904_UPGRADE_0.9.9.md`. **Architecture Review APPROVED**, final 9.0.4 **Level-5 PASS
  (A–G)** and compatibility **8/8 PASS**, including host matrix and automation playback: final
  owner attestation **2026-10-21 UTC**, recorded in the standing engineering worklog. Required
  human gates are **COMPLETE**. Exact artifact, environments and actual human test dates are
  **NOT RECORDED**. ADR-0060 stays Superseded; no separate 9.0.3 audition is inferred.

- **JUCE 9.0.2 → 9.0.3** — recorded in **ADR-0060** (0.9.9 cycle, on the owner's instruction of
  2026-09-29 to ship it inside 0.9.9; originally **`Proposed`**, now **Superseded by ADR-0061** before
  the tag. The 9.0.3 human review/audition were not recorded; the 2026-09-28 audition was of 9.0.2). **Zero C++ source changes** (comments that
  cite JUCE line numbers aside), and **two build changes**: `JUCE_USE_OPUS=0` and `JUCE_USE_WEBP=0` pinned
  on all six targets, because 9.0.3 adds Opus (opus, opusfile, libopusenc) and WebP (libwebp) ON by
  default, which would otherwise have compiled two unused third-party libraries into every shipped
  binary, outside `THIRD_PARTY_LICENSES.md` and `NOTICE`. Pinned, the new translation units compile to a
  hidden placeholder (Opus) or nothing (WebP), and the shipped Linux binaries carry no codec symbol.
  No build-**dependency** change: all fifteen module declarations moved only their `version:` field.
  Exposure: `SystemStats::isOperatingSystem64Bit()` and the retroactive 9.0.2 `ThreadPool::addJob`
  entry, each checked by name — neither is used. Rule-2 verification: the committed twin dump, one frozen
  source tree against both checkouts, **32 scenarios bit-identical including reported latencies**,
  `--self-check` green on both sides, run with the new flags at JUCE's defaults and pinned; DSP suite
  944 checks and state suite 5600 checks green on the 9.0.3 build; pluginval strictness 10 green in both
  modes ×3 on its VST3. **ADR-0057 precondition 2 re-verified**: `juce_AudioProcessorValueTreeState.cpp` is
  byte-identical, the store still `seq_cst` at `:155`. Rule-3 re-verification: the checklist's six
  measured items re-run on the 9.0.3 build (items 5 and 7 reopened for the owner); every cited licence file
  byte-identical except Ogg Vorbis, whose identical text moved to `codecs/vorbis/COPYING` +
  `codecs/ogg/COPYING` with libogg upgraded 1.3.4 → 1.3.6; `JUCE.spdx.json` re-read. **New for this
  bump:** six cited JUCE files moved lines, so citations into JUCE were mapped between the trees and
  re-aimed (ADR-0060 §Citation map) — rule 3 now names that step. Rule 5: the two new flags join
  `JUCE_USE_MP3AUDIOFORMAT` in the contract. `CHANGELOG.md` `[0.9.9]` carries a **Changed** entry (rule 3
  admits it: upstream fixes reach the editor and the Standalone app).
- **JUCE 9.0.1 → 9.0.2** — recorded in **ADR-0054** (0.9.8 cycle; **`Accepted`** — the human
  Architecture Review and the rule-2 **Level-5 manual audition** were both completed and signed off
  by the owner on **2026-09-17**, on top of the headless evidence below. No audition observation is
  recorded beyond completion, because none was reported; no regression was reported either, which is
  the other half of why rule 3 admits no changelog entry here).
  **Zero C++ source changes**, and **one build change**: `JUCE_USE_MP3AUDIOFORMAT=0` is now pinned
  explicitly on all six targets, because 9.0.2 flips that module default 0 → 1 (and drops the
  patent/IP disclaimer beside it), which would otherwise have compiled an unused MP3 decoder into
  every shipped binary and falsified `THIRD_PARTY_LICENSES.md`'s standing *"Anamorph therefore ships
  no MP3 decoder"*. No build-**dependency** change: all fifteen module declarations Anamorph builds
  moved only their `version:` field, so `setup-linux.sh` is untouched. Exposure: the single 9.0.2
  breaking change (`AudioDeviceSelectorComponent::getMidiInputSelectorListBox` removed) and the two
  the 9.0.2 tree adds retroactively under its `Version 9.0.1` heading (`OpenGLImageType::create()`
  honouring `SingleChannel`; `setImageCacheSize()` counting bytes) were each checked **by name**
  against `src/` and `tests/` and none appears. Rule-2 verification: the committed twin-dump harness
  built from one source tree against both checkouts with otherwise identical flags — **32 scenarios
  bit-identical including reported latencies**, `--self-check` green on both sides, and the run
  repeated after the MP3 pin with the same result. The mechanism behind that: **`juce_dsp` and
  `juce_audio_processors` are byte-identical between the tags apart from their module `version:`
  field**, which is also why the repository's citations into JUCE internals survive verbatim
  (`juce_AudioProcessor.cpp`, `juce_AudioProcessorParameter.h`, `juce_AudioProcessorValueTreeState.{h,cpp}`,
  `juce_Oversampling.cpp`, `juce_FilterDesign.cpp`, `juce_MouseInputSource.cpp`, `juce_Desktop.cpp`,
  `juce_Slider.cpp`, `juce_StandaloneFilterWindow.h` — all compared, all identical). Rule-3
  re-verification: latency reporting (inside the twin dump) and session reload (state suite)
  unchanged; **all twelve licence files `THIRD_PARTY_LICENSES.md` cites re-compared** — ten
  byte-identical, and the FLAC and Ogg Vorbis files differ by a **deletion-only** 21-line JUCE
  preamble that moved into the new `JUCE_CHANGES.txt` / `JUCE_UPSTREAM.txt` companions, with no
  licence term changed. **JUCE's authoritative dependency list moved** from the inline list in
  `LICENSE.md` to a new SPDX SBOM, `JUCE.spdx.json`; `THIRD_PARTY_LICENSES.md` re-points both the
  inventory's provenance and its "how to re-verify next time" step at the SBOM. Rule 5: the
  `JUCE_*` flags are otherwise untouched. No `CHANGELOG.md` entry (rule 3 — not user-visible: by
  measurement nothing the user can hear or see through the host changed).
- **Clang major 22 → 23 — RE-MEASURED 2026-09-17; still blocked; the pin stays 22.** ADR-0033's
  lift condition is *an apt.llvm.org `-23` suite rebuilt from `ea7d852a` (or a later 23.x release
  tag)*, and it is **not met**. Measured against the live `Packages.gz` of three suites: noble,
  resolute and plucky all carry
  `1:23.1.2~++20260916012804+21a77e7bb6bf` for `clang-23`, `lld-23` and `libclang-rt-23-dev` alike
  (they differ only in build timestamp) — a **pre-release snapshot of 23.1.2 built from
  `21a77e7bb6bf`**, which is **no release tag at all**: the 23.x releases are `llvmorg-23.1.0` =
  `ea7d852a…` and `llvmorg-23.1.1` = `6dfe1677…`, and `llvmorg-23.1.2` does not exist. The `~++`
  in the Debian version is upstream's own marker for exactly that. `setup-llvm-apt.sh` would
  therefore exit 1 naming both commits, which is the guard working as designed rather than an
  obstacle to route around. The measurement also confirms the **current** pin is at the newest
  installable *release* build: noble-22 is `1:22.1.8~++20260714014902+ca7933e47d3a`, and
  `ca7933e47d3a` **is** `llvmorg-22.1.8^{}`, which is the newest 22.x release tag. **GCC** was
  checked in the same pass and needs nothing: the newest upstream release is **16.2.0**, still
  major 16, which the floating `gcc:16` tag already tracks. Rules 2–3 have nothing to act on — no
  toolchain moved. No `CHANGELOG.md` entry.
- **Clang major 22 → 23 — EVALUATED AND NOT TAKEN; the pin stays 22.** Recorded in **ADR-0033**
  (`Accepted` 2026-08-30). ADR-0028's revisit trigger fired — LLVM **23.1.0** released 2026-08-25 —
  and the move was prepared, measured and then **blocked on availability**, which is the outcome
  this log exists to make findable. **The blocker, measured 2026-08-30:** every apt.llvm.org `-23`
  suite (noble, resolute, bookworm, trixie) carried
  the same commit `55feb0a3b6b7` (noble's package is
  `1:23.1.0~++20260818083557+55feb0a3b6b7`; the others differ only in build timestamp), built
  2026-08-18 — **49 commits before**
  `llvmorg-23.1.0` (`ea7d852a`, 2026-08-25), and **no Ubuntu series publishes `clang-23` at all**
  (Launchpad: 22 reaches `1:22.1.6-1ubuntu2` in stonking, 23 is unpublished). A release existing is
  not the same as a release being installable, and rule 1's *upstream stable* means the compiler,
  not the version string on the package. **What landed instead** is the guard that makes the
  distinction machine-checkable: `setup-llvm-apt.sh` now carries an upstream **release identity**
  per major — the full version plus that release's `llvmorg-<version>` tag commit — refuses a major
  it has no identity for (**exit 2**), and reads the build commit from **four** sources — the
  compiler's own `clang --version` and the installed version of each of the three packages. Every
  source that carries a commit must agree, **at least one must carry one**, and it must be the tag's;
  anything else is **exit 1**. The "at least one" rule is the fail-closed half: absence of metadata is
  not evidence of a release, and the first implementation accepting it was a bypass, corrected in the
  same round. `--self-test` drives that decision function with recorded strings and runs in
  `source-lint` and `preflight.sh`. Proven on one machine: clang-22 passes with all four sources
  agreeing on `ca7933e47d3a`, which **is** `llvmorg-22.1.8^{}`; an unrecorded major exits 2; clang-23
  with the true 23.1.0 identity recorded exits 1 naming both commits; and the nine self-test cases
  cover missing, conflicting and package-only identity. **Rules 2–3 have nothing to act
  on:** no shipping toolchain moved, so no twin dump, no Level-5 audition and no compatibility
  re-verification are owed by this entry — the same position ADR-0028 was in, for a different reason.
  The evidence gathered while 23 *was* on the table is kept in ADR-0033 because it is what the next
  attempt starts from: 32/32 twin-dump scenarios bit-identical clang-22 vs clang-23, a
  `diff`-identical first-party warning census, 226+920 checks green on Release and 224+920 under
  ASan+UBSan+`vptr`, and an unmoved ABI floor. **The condition that lifts the block is single and
  checkable:** an apt.llvm.org `-23` suite rebuilt from `ea7d852a` (or a later 23.x *release* tag),
  at which point the identity line is added and the pin moves. No `src/`, `CMakeLists.txt` or
  packaging change; no `CHANGELOG.md` entry (rule 3 — not user-visible: the compiler did not move).
- **Clang major 18 → 22** (via 20 in the same unmerged change set) — recorded in **ADR-0028**
  (`Accepted` 2026-08-17; the versions-considered evaluation, the install mechanism and the revisit
  trigger live there, as does the correction of the first draft's claim that 21/22 had "no noble
  publication"). Scope first, because it decides which rules apply — **and this scope has
  since changed**. When ADR-0028 was accepted the pin was used by `linux-clang` and `sanitizers`
  only, **neither of which uploaded an artifact** — shipped Linux bytes were GCC's, Windows' MSVC's,
  macOS's AppleClang's — so no shipped binary, reported latency or serialized state was touched, and
  rules 2–3 (twin dump, Level-5 audition, compatibility re-verification) had nothing to act on. That
  reasoning was correct for that change and is recorded as it stood. **ADR-0030 moved the Linux
  release build to Clang**, so the next bump of this pin does touch shipped bytes and rules 2–3
  apply to it. Rule 1 **does** apply, and the ambiguity that made that a live question is now closed:
  ADR-0028 amends `ARCHITECTURE_REVIEW_GATE.md` with the *who chooses the version* rule, under which a
  repository-pinned compiler is gated and a runner-supplied one cannot be. **Why 22:** it is
  upstream **stable** (22.1.8, 2026-07-10; 23.1.0 is still rc3), which apt.llvm.org itself asserts via
  `CURRENT_LLVM_STABLE=22`. Ubuntu's archives stop at 20 for noble, so the toolchain comes from
  apt.llvm.org through `scripts/setup-llvm-apt.sh` — a packaging boundary in Ubuntu is not allowed to
  decide how current this project's detectors are. **One behavioural change, and it preserves coverage
  rather than adding it:** Clang 21 dropped `vptr` from `-fsanitize=undefined`, so the `sanitizers` job
  now names `-fsanitize=address,undefined,vptr`; without it the move past 20 would have silently
  stopped checking bad downcasts and bad vtables. Verification (all measured, one tree, JUCE at the
  pinned commit, clang-20 as the control): a **`diff`-identical 52-instance warning census** 20 vs 22
  — and identical to 18 as well — so the only line that changed in
  `scripts/clang-warning-baseline.txt` is `# clang-major:`; 140-check DSP + 894-check state suites green
  under the clang-22 build **and** under its ASan+UBSan+vptr build with `libclang-rt-22-dev`; the LTO
  `Anamorph_VST3` link and `check_linker_flag`'s lld probe both green at 22;
  `--compile-canary` still rejects the explicit `SIMDRegister` form; the gate demonstrably **refuses**
  the mismatched pair (exit 2); and the `vptr` loss reproduced directly by running one bad-downcast
  program under both majors. Costs, so they are not discovered later: a third-party apt source with an
  HTTPS-fetched signing key scoped by `signed-by=` to one suite, a **fail-closed** install (the two
  Clang jobs fail if apt.llvm.org is unreachable; the three shipping jobs do not use it), 15 packages /
  155 MB / 17.8 s per Clang job, one fresh ccache lineage each, and reproducibility that is now
  major-granular against a *snapshot*-versioned package rather than a release-versioned one. Synced:
  `ARCHITECTURE_REVIEW_GATE.md` (the new rule), `CI_CD.md` (§Cache lineages, §The Clang warning
  baseline, §Reproducing CI locally), `REPOSITORY_MAP.md`, this table and this log. No `src/`,
  `tests/`, `CMakeLists.txt` or packaging change; no `CHANGELOG.md` entry (rule 3 — not user-visible).
- **C++ standard 17 → 23** — recorded in **ADR-0027** (0.9.4 cycle, applied on top of the
  JUCE 9.0.1 tree with **no version bump**). Rule 1 (Build System change → gate + ADR) applied to
  the `CMAKE_CXX_STANDARD` line as a pinned dependency of this table. One C++ source change was
  required and is the whole of it: `#include <algorithm>` in `src/dsp/HaasProcessor.cpp`, because
  libc++ stops including `<algorithm>` transitively at `_LIBCPP_STD_VER >= 20` — found by the
  **macOS CI build failing**, not by inspection. Verification: builds green on all three
  platforms (GCC 13, AppleClang 15.4, MSVC `/std:c++latest`) plus a local Clang 18 + **libc++**
  build as the macOS proxy; DSP suite (140 checks) + state suite (894 checks, incl. the
  8.0.14-frozen parameter-registry snapshot passing unchanged) green under both standard
  libraries; engine output proven **bit-identical** C++17 vs C++23 by the 32-scenario twin dump
  incl. reported latencies (`worklogs/CXX23_MIGRATION_0.9.4.md`); 27 project translation-unit
  **compilations** — both self-test targets' command sets — produce a **byte-identical**
  29-instance warning set at both standards (the JUCE entry below cites 18/19 because it measured
  the `AnamorphStateTests` set alone; that narrower set still yields 18/19 at C++23, so the two
  are the same measurement at different scopes); pluginval strictness 10
  green in both modes ×3 locally and on the three CI gates. `CMAKE_CXX_EXTENSIONS OFF` and the
  CMake ≥ 3.22 floor are unchanged; no JUCE, packaging or system-library change. Rule 2's Level-5
  audition does **not** apply — it is a JUCE-bump rule, and here no framework code moved under
  the editor. Open caveat carried in ADR-0027 §Consequences: MSVC has no stable `/std:c++23`, so
  CMake requests `/std:c++latest` on Windows.
- **JUCE 9.0.0 → 9.0.1** — recorded in **ADR-0026** (0.9.4 cycle). Zero C++ source changes and
  **no build-dependency change**: neither 9.0.1 breaking change has project exposure (the vendored
  zlib/jpeg/png/flac C-language switch was already in force at 9.0.0 and Anamorph links no
  external copy; the relocated WebBrowserComponent package is unreachable with
  `JUCE_WEB_BROWSER=0`), and no module Anamorph uses altered its declared
  `linuxPackages`/`OSXFrameworks`/`windowsLibs` — only the `version:` field moved. Rule-2
  verification: DSP suite (140 checks) + state suite (894 checks, incl. the 8.0.14-frozen
  parameter-registry snapshot passing unchanged) green under 9.0.1; engine output proven
  **bit-identical** 9.0.0 vs 9.0.1 by the 32-scenario twin dump incl. reported latencies
  (`worklogs/JUCE901_UPGRADE_0.9.4.md`); pluginval strictness 10 green locally in both modes ×3
  plus the CI gates; the 18 project translation units produce a byte-identical warning set
  against both trees. Rule-3 re-verification: latency reporting (twin-dump latencies) and session
  reload (state suite) unchanged. Rule 5: the `JUCE_*` compile flags are untouched. The
  `THIRD_PARTY_LICENSES.md` re-verification required by `RELEASE_POLICY.md` was performed —
  JUCE's `LICENSE.md` and all twelve cited licence files are byte-identical between the tags.
  The **manual audition (rule 2, Level 5) was performed** by the maintainer against this build
  (2026-08-15) and **ADR-0026 is `Accepted`**; the same audition discharges the one ADR-0022 left
  open for the 9.0 line, which is now `Accepted` too.
- **JUCE 8.0.14 → 9.0.0 + immutable-commit pinning** — recorded in **ADR-0022** (0.8.13 cycle).
  Zero C++ source changes (no project exposure to the 9.0.0 breaking surface); Linux gains
  `libegl-dev` (JUCE 9 GL-context path uses EGL). Rule-2 verification: DSP suite (140 checks) +
  state suite (774 checks, incl. the 8.0.14-frozen parameter-registry snapshot passing
  unchanged) green under 9.0.0, **and** engine output proven **bit-identical** 8.0.14 vs 9.0.0
  by a 32-scenario twin dump incl. reported latencies (`worklogs/JUCE9_MIGRATION_0.8.13.md`);
  pluginval both modes ×3 runs on the CI gates. The **manual audition (rule 2, Level 5) was
  performed** (2026-08-15) and **ADR-0022 is `Accepted`**; it was carried out against the
  **9.0.1** build that succeeded this pin — engine output is bit-identical across
  8.0.14 → 9.0.0 → 9.0.1, so the later build's audition covers this one's editor surface too.
- **JUCE 8.0.8 → 8.0.14** — recorded in **ADR-0012** (the first dependency bump enforced under rule 1
  above; the bootstrap use of this rule). Verified green by CI (build + the then-current 23 DSP self-tests + pluginval
  strictness 10 on the Linux gate); commit `41acaa7`. The manual audition (rule 2, Level 5) **was
  performed** post-CI by the maintainer — a DAW audition of 8.0.14 against the 8.0.8 baseline with no
  perceptual regressions (2026-06-29) — and is recorded in **ADR-0012** (*Manual Audition (Level 5)*).
  It is a human sign-off, not headlessly reproducible. The forward-looking risk for *future* bumps
  stays tracked by RISK-001.

Namespace generation audit (2026-10-23, Accepted ADR-0063; final approval recorded 2026-10-24): the JUCE pin is unchanged.
BUNDLE_ID governs CFBundleIdentifier and unused framework/AAX/ARA defaults; independent AU
codes and non-VST2-compatible VST3 CIDs are preserved and checked in generated outputs.
No dependency or format is added.



## JUCE 9.0.5 implementation — 2026-11-04

**Accepted ADR-0071; owner approval: “approve ADR / dont merge PR”.**
The immutable pin is `d60b7a78030661574a615b586d9325ba7a7fa7dd`; stale 9.0.4
cache fields are refused alongside previous defaults. Custom pins/local comparisons and all codec
exclusions remain. Current cache tests: 28 passing; the new old-cache test fails on baseline CMake
for reaching the dependency boundary. Full automated evidence and remaining limitations are
recorded in [the implementation worklog](../../worklogs/JUCE905_UPGRADE_REVIEW.md).
**Level-5 listening and native/manual acceptance PASS — owner-attested for JUCE 9.0.5**,
recorded 2026-11-04 (Asia/Shanghai). Actual execution date and exact payload/environment binding
are not supplied; see the reconciliation worklog. PR #213 has since merged; no release approval is granted.

For Git-backed FetchContent sources, `cmake/VerifyJuceSource.cmake` reports actual JUCE-root
Git HEAD and refuses an
immutable SHA mismatch, including disconnected/stale source reuse. Its genuine local Git
positive/negative regression cases run in the same cache suite; local-path comparisons bypass
this guard and named custom revisions retain their resolution behavior.


## Explicit source-directory override provenance (ADR-0071, review follow-up)

`FETCHCONTENT_SOURCE_DIR_JUCE` retains CMake's existing offline source-override behavior.
If the supplied directory is itself a Git worktree, its HEAD must match an immutable pin.
A trusted archive without Git metadata is allowed with an unverified-identity warning, including
when it is extracted inside another repository. An ancestor repository's HEAD is not JUCE
provenance. Missing Git identity in a normal fetched source, or broken Git metadata in an
override, remains fatal. The unchanged `ANAMORPH_JUCE_PATH` branch permits intentional local
comparisons. Neither unversioned override mode establishes the exact official commit for release
or CI pin evidence; use a verified checkout for that evidence. The post-configuration check does
not prevent JUCE's CMake/helper configuration from running and is not an untrusted-code boundary.


## Damaged metadata and attestation reconciliation (ADR-0071)

The archive exception requires **no `.git` directory entry**. Dangling symlinks, unreadable files
or directories, malformed metadata and invalid/inaccessible metadata targets must not become
archives. `EXISTS` is insufficient for both links and unreadable entries; CMake 3.22/3.31-tested
literal entry detection preserves valid Git/worktree verification and no-Git archive warnings.
The intended post-configuration guarantee is unchanged; pre-configuration acquisition/verification
would be a separately reviewed design. Owner Level-5/native/manual PASS is current human evidence,
not machine-measured host metadata. Exact missing provenance fields remain visible in
`worklogs/juce905-review/acceptance-reconciliation.json`. Historical compliance rows are unchanged.
