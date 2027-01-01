# REPOSITORY_MAP.md

Directory and file map with per-component responsibilities. Architecture rationale is in
`docs/architecture/ARCHITECTURE.md`.

The integrated 9.0.7 pin (PR #271) and its remaining validation are recorded in
[ADR-0084](architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md).

`docs/architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md` records the
historical Proposed JUCE 9.0.6 upgrade; its recorded review and acceptance boundary is unchanged.
The [JUCE retention decision record](../worklogs/engineering-review/juce906-owner-decision.md)
contains the owner-delegated authorization for the unchanged upstream pin.

Developer decision record: [Accepted ADR-0073](architecture/design-decisions/ADR-0073-linux-ci-environments.md)
records PR #231's measured Linux shipping/TSan runner correction, owner approval and verified CI evidence.

## Top level

[Reference Chorus V1/V2 investigation](../worklogs/CHORUS_REFERENCE_V1_V2_INVESTIGATION.md)
and `worklogs/chorus-reference-v2/` hold independent capture fingerprints,
offline models, comparisons and the retained review packet. The owner accepted
the specific nonshipping [ADR-0079](architecture/design-decisions/ADR-0079-reference-inspired-chorus-research.md)
scope. [LRV2-G50 execution evidence](../worklogs/CHORUS_LRV2_G50_EXPERIMENT.md)
is research evidence. The owner selected LRV2-G50 and attested its audio quality;
[Accepted ADR-0080](architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md)
records the owner's separate production compatibility and Architecture Review.
PR #256 integrated the implementation on main at `2e47cdc6`. Manual validation and the release checklist are open.
`tests/chorus_refactor_witness.cpp` provides a same-toolchain comparison of
the selected module before and after neutral naming and dead-branch removal.
[ADR-0082](architecture/design-decisions/ADR-0082-dimensional-lfo-clock.md) records the Dimensional clock compatibility exception.

Accepted [ADR-0081](architecture/design-decisions/ADR-0081-chorus-depth-default.md)
records the separate Chorus Depth default and persisted-fallback review.

[Reference Chorus system identification](../worklogs/CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md)
and `worklogs/chorus-reference-v0/` retain the owner rejection, input generator,
offline model, capture checksums, timing and kernel comparisons. These are
research evidence, not a production DSP change.

Current engineering review follows `worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md`.
NR-023 transport controls and NR-024 callback controls retain independent provenance:
[`transport-arithmetic.json`](../worklogs/engineering-review/transport-arithmetic.json) and
[`editor-command-lifetime.json`](../worklogs/engineering-review/editor-command-lifetime.json).
NR-027's scale teardown probes retain separate original/fixed/guard-removal controls:
[`gui-scale-callback-lifetime.json`](../worklogs/engineering-review/gui-scale-callback-lifetime.json).
Historical standing-programme rounds retain their dated source scopes.

The [Option B continuation](../worklogs/NR026_OPTION_B_REVIEW.md) and `worklogs/engineering-review/nr026-option-b/` contain a rejected nonshipping B1 overlay, executed sources, source/build/result identities, compressed streams and verifier, plus B2 implementation and acceptance status. They are supporting developer
evidence; ADR-0072 records the owner's Accepted B2 architecture decision.

The bounded [GUI callback lifetime review](../worklogs/GUI_CALLBACK_LIFETIME_REVIEW.md)
explains the NR-025/026 investigation. Supporting engineering-review evidence keeps
the [historical JUCE 9.0.4 witness](../worklogs/engineering-review/gui-restore-lifetime.json)
and the [JUCE 9.0.5 NR-026 ledger](../worklogs/engineering-review/nr026-juce905.json)
distinct. The [NR-026 reproduction package](../worklogs/engineering-review/nr026-repro/README.md)
contains diagnostic sources, exact commands, and retained outputs. These records
support review; the roadmap owns current execution status.
The [protected redirect review](../worklogs/engineering-review/state-isolation-symlink-review.json)
records disposable original/corrected snapshot evidence and the unsupported linked-profile boundary.
The [State isolation Linux record](../worklogs/engineering-review/state-isolation-linux-2026-11-05.json)
and its compressed output retain test-only execution evidence, not a product decision.
The [Accepted ADR-0072](architecture/design-decisions/ADR-0072-wheel-callback-lifetime-review.md)
records owner-approved B2, integrated through separately owner-reviewed #222 at `2b256e90`.
`src/gui/KnobParameterBinding.h` owns the stable record and focused parameter binding;
`SliderEventBoundary.h` connects Knob/ValueBox event scopes. Actual-component
regressions live in `tests/knob_lifetime_tests.h`; separate source/build/mutation
evidence lives in `worklogs/engineering-review/nr026-b2/`. No release is approved.

```
Anamorph/
├── CMakeLists.txt          Build: JUCE FetchContent (9.0.7, pinned by commit SHA), AnamorphDSP INTERFACE lib,
│                           AnamorphHardening flags (ADR-0021), plugin target
│                           (VST3 [+AU on macOS] [+Standalone]), tests app.
├── README.md               Project façade (features, status, quick start, docs nav).
├── CHANGELOG.md            Version history (Keep a Changelog; evidence-cited).
├── AGENTS.md               Primary contributor/agent entry point: mandatory policy pre-read + repo constraints.
├── CLAUDE.md               Claude-compatible import of AGENTS.md.
├── NOTICE                  Third-party attribution that must accompany a binary distribution
│                           (published as a version-named asset on every GitHub release — the
│                           sole carrier of the mandatory IJG acknowledgement).
├── THIRD_PARTY_LICENSES.md Verified inventory of every third-party component: purpose, origin,
│                           licence, obligations, what is compiled in vs only vendored, and the
│                           open licensing decisions. Re-verify after any JUCE bump.
├── EULA.md                 Anamorph's own end-user terms — an UNAPPROVED DRAFT, not in force and
│                           not shipped by any installer; every open owner/legal decision marked.
├── PRIVACY.md              What Anamorph collects (nothing), sends (nothing) and writes to disk;
│                           every claim cited to source. Legal class, derived from the code.
├── TRADEMARKS.md           Product/company name status, third-party marks used descriptively, and
│                           the naming obligations the dependency licences impose.
├── SUPPORT.md              Internal-testing guide: what a tester may do with a build, what to
│                           check first, and what a test report must contain.
├── cmake/CheckJuceCache.cmake  Refuse stale 9.0.2/9.0.3/9.0.4 cache entries before fetching; preserve overrides.
├── src/                    Source (wrapper + GUI + DSP core).
├── resources/icons/        Approved B0 1024/32 PNG inputs and immutable provenance for JUCE icons.
├── tests/                  Headless self-tests (DSP + state compatibility), fixtures, and the
│                        opt-in benchmark / fuzz / compile-only realtime targets.
├── worklogs/               Current forward execution register: NEXT_RELEASE_DEVELOPMENT_ROADMAP.md;
│                           release execution/history: RELEASE_READINESS_0.10.0.md.
│                           release readiness and verification: RELEASE_READINESS_0.11.0.md, RELEASE_VERIFICATION_0.11.0.md.
│                           MULTIBAND_FREQUENCY_INPUT.md — focused text-entry/animation investigation.
│                           CHORUS_TEMPORAL_FUSION_INVESTIGATION.md — Chorus evidence and proposals.
│                           CHORUS_RESEARCH_AUTHORIZATION.md — owner-reviewed nonshipping scope and provenance.
│                           CHORUS_OWNER_EXPERIMENTS.md — candidate implementation and gate evidence.
│                           chorus-owner-authorized/ — reproducible controlled research measurements.
│                           chorus-phase-iv/ — updated single-state design and historical review evidence.
│                           chorus-temporal-fusion/ — literature, replay probes and retained measurements.
│                           chorus-centre-candidates/ — nonshipping hosted comparison and replay data.
│                           chorus-production-parked/ — parked-path equivalence and raw timing evidence.
│                           engineering-review/nr026-juce905.json — supporting NR-026
│                           measurements and provenance, not an architecture decision.
│                           engineering-review/nr026-repro/ — nonshipping probe sources,
│                           reproduction procedure, and checksummed raw observations.
│                           Session-local investigation records for future agents (NOT
│                           architecture docs; e.g. performance/WAVE3_INVESTIGATION.md,
│                           release-hardening/RH_PR2_INVESTIGATION.md — finalized decisions
│                           graduate to ADRs; worklogs are the raw evidence trail). Some
│                           worklogs also have a rendered .html companion beside them
│                           (the three performance/PERF_AUDIT_*_REPORT.html pages, and
│                           engineering-review/ENGINEERING_REVIEW_REPORT.html — the
│                           standing review programme's live dashboard, updated and
│                           re-committed each round). Every companion is a VIEW of the
│                           .md beside it, never a second source: the worklog is what a
│                           later round reconciles against. (The map said "one worklog
│                           has a companion" for two rounds after there were three —
│                           corrected 2026-08-31.)
├── scripts/                setup (incl. the pinned-Clang apt source) / build / test / pluginval,
│                           plus the seven CI lints
│                           (check-docs, check-portability, check-realtime,
│                           check-citations, check-clang-warnings,
│                           check-gcc-warnings, check-linux-abi — each with its
│                           own self-test).
├── packaging/              Per-platform install notes + installer assets (linux/, windows/, macos/).
├── .github/                CI + security tooling: workflows/ (build + validate on 3 OSes with
│                           retain-then-strip symbol pipeline; doc/source lints; Clang AND GCC
│                           warning gates; ASan/UBSan + valgrind; RTSan; state fuzzing; CodeQL;
│                           MSVC /analyze; Dependency Review), actions/ (the shared Linux setup)
│                           and dependabot.yml (github-actions ecosystem only; every `uses:` in
│                           this tree is pinned to a commit SHA).
└── docs/                   This documentation library.
```

Current ScopeBuffer decision/implementation evidence: [`worklogs/NR006_SCOPE_PUBLICATION_REVIEW.md`](../worklogs/NR006_SCOPE_PUBLICATION_REVIEW.md), supporting NR-006 and owner-Accepted ADR-0070; implementation review and native/performance/manual gates remain separate from integration.

Current CI budget evidence: [`worklogs/CI_MEMCHECK_BUDGET_FOLLOWUP.md`](../worklogs/CI_MEMCHECK_BUDGET_FOLLOWUP.md), an independent validation-orchestration correction; no product threading change or merge authorization.

Current static-diagnostic evidence: [`worklogs/NR017_STATIC_DIAGNOSTIC_INVENTORY.md`](../worklogs/NR017_STATIC_DIAGNOSTIC_INVENTORY.md) with the source/run-bound CSV; roadmap NR-017 owns progress.

## `src/` — wrapper + GUI

| File | Responsibility |
|---|---|
| `PluginProcessor.{h,cpp}` | VST3/Standalone wrapper: bus layouts, `processBlock`, state save/recall, PDC, custom Undo/Redo, A/B compare. |
| `PluginParameters.{h,cpp}` | APVTS layout (`createAnamorphLayout`), `pid::` IDs, atomic cache, `toEngine` → `EngineParameters`. |
| `InternalState.h` | Host-hidden session/view params (Oversampling, UI Scale, Persistence, Tooltips, Animations, Meters). |
| `PresetManager.{h,cpp}` | Factory + user `.anamorph` presets (sound params only). Factory presets carry an immutable internal id, user presets are identified by their file — the `Selection` that keeps a shared name from mis-ticking the menu, and that is carried in plug-in state so the indicator survives a reload (ADR-0024). |
| `PluginEditor.{h,cpp}` | Simple/Advanced UI, OpenGL context (macOS/Windows only), 24 Hz + VBlank timers. |

## `src/gui/` — GUI components

| File | Responsibility |
|---|---|
| `LookAndFeel.{h,cpp}` | Dark "digital" look; knob/slider drawing incl. reset-sweep easing. |
| `Vectorscope.{h,cpp}` | Diamond/Lissajous goniometer (reads `ScopeBuffer`). |
| `ScopeSnapshotCache.h` | GUI-owned preallocated scratch + accepted stereo windows; only validated snapshots commit. |
| `SpectrumImager.{h,cpp}` | Multiband spectral editor (FFT + drag-to-split bands); writes crossover/width/solo params. |
| `LevelMeter.{h,cpp}` | Per-channel L/R Peak + RMS meters. |
| `CorrelationMeter.{h,cpp}` | Phase-correlation + balance meters (GUI class `StereoMeter`). |
| `FrameClock.h` | Adaptive display-rate refresh driver shared by the four visualizers (VBlank-paced, ~125 Hz cap; 0.8.10). |

## `src/dsp/` — format-agnostic DSP core (`AnamorphDSP` INTERFACE lib)

| File | Responsibility |
|---|---|
| `EngineParameters.h` | POD snapshot driving the engine (the wrapper↔engine boundary). |
| `AnamorphEngine.{h,cpp}` | The serial DSP chain orchestrator; switch machine; crossfades; latency. |
| `MidSide.h` | MS matrix (1/√2) + `applyWidth`. |
| `HaasProcessor.{h,cpp}` | Precedence delay widening. |
| `VelvetNoise.{h,cpp}` | Velvet-noise decorrelation (mono→stereo). |
| `ChorusEngine.{h,cpp}` | Chorus + Dimensional. |
| `MonoMaker.{h,cpp}` | LR4 low-freq mono (post-Mix). |
| `MultibandWidth.{h,cpp}` | 1–4 band per-band width + phase-matched A(dry). |
| `LR4Xover.h` | Flat-state Linkwitz–Riley crossover clone (Wave-2 H6; bit-identical to the `juce::dsp` original). |
| `SoloMonitor.{h,cpp}` | Post-everything Band-Solo audition band-pass. |
| `LoudnessMatch.{h,cpp}` | BS.1770 Level Match (Measure + absolute Predict). |
| `Correlation.h` | Phase-correlation estimator. |
| `LevelMeters.h` | L/R Peak+RMS metering with NaN self-heal. |
| `ScopeBuffer.h` | Fixed generation-validated atomic stereo ring; one audio producer, exact committed windows or single-attempt rejection (ADR-0070). |
| `RealtimeAnnotations.h` | `ANAMORPH_NONBLOCKING` — the guarded spelling of Clang's `[[clang::nonblocking]]` **type** attribute (it goes after the parameter list; the prefix form is a hard error). Declares the `REALTIME_AUDIO_POLICY` contract on the audio entry point for the `realtime` job to enforce; `__has_cpp_attribute`-guarded, so it is inert on GCC/MSVC/AppleClang and changes no object code anywhere (ADR-0029). |

## `tests/`, `scripts/`, `packaging/`, `.github/`

The nonshipping `worklogs/native-validation/verify-adr0070-archive.py` checks the
owner-supplied ADR-0070 archive, source hashes and raw aggregate calculations.

Native validation: `tests/native_validation_bench.h` is an opt-in JSON mode of
the existing Bench; `scripts/run-native-validation.py` / `native_validation.py`
collect/analyze/archive paired evidence without shipping changes or installs.
`tests/native_validation_tests.py` tests parsers, incomplete/inert controls and
archive handling. [Owner-native instructions](../worklogs/NATIVE_VALIDATION_PACKAGE.md)
and [worksheet](../worklogs/native-validation/manual-acceptance-template.json)
are developer records; shared-runner `native-evidence-smoke` is tool portability,
never representative performance or native/manual acceptance.
`scripts/test-native-reader-lifetime.py` runs Linux/Clang ASan failure-path and
owner-scope mutation controls using the actual built Bench, without tracked edits.

Native-icon integration evidence is in `worklogs/NATIVE_ICON_INTEGRATION_ROUND1.md`;
`scripts/check-icons.py` validates sources and actual native resources (with matching-platform
good/bad fixtures); `scripts/test-icon-preflight.py` guards the actual local shell entry point,
and ADR-0062 records the approved conventional JUCE build decision.
Its 2026-10-29 fallback amendment adds `cmake/MacIcon.cmake` and
`cmake/GenerateMacIcon.cmake` for native macOS resource generation,
`scripts/render-macos-icon.swift` for application-bundle pixel evidence, and
`scripts/test-macos-icons.py` for real iconutil/AppKit positive and negative controls.

| Path | Responsibility |
|---|---|
| `tests/juce_cache_tests.py` | Seven dependency-boundary probes of the real CMake file: reused 9.0.3 caches and legacy 9.0.2 fields fail with the two-field reset command; fresh/repeated configurations, custom overrides and local comparisons remain supported. Runs before Configure in `linux` and `merge-check`; no JUCE download. |
| `tests/dsp_tests.cpp` | 76 headless DSP acceptance tests (Test 1 to Test 76; Tests 3 and 4 run as one) + 1 A/B state-restoration clamp guard (`check(cond, "...")` harness; `main` runs all). Also carries four opt-in probes that assert nothing and print: `--match-inject-probe`, `--os-latency-probe`, `--forced-swap-probe` and `--os-off-probe`. The asserting `--bypass-endpoint-probe` selects the ordinary Test 76 endpoint/transition regression. |
| `tests/bypass_selfheal_tests.h` | Test 59 extension: bit-exact raw-history oracle across wet self-heal, bypass endpoints/ramps, forced duck and recovery. Its 1,358-check probe separately proves modulation-only OS execution and wet self-heal. Selectable by `--bypass-selfheal-probe`. |
| `tests/bypass_overflow_tests.h` | Test 76 extension: actual production finite-endpoint overflow, normal float-bit controls, exceptional wide-reference and curve/step checks. Also selectable by `--bypass-overflow-probe`. |
| `tests/nonfinite_bypass_tests.h` | Test 59 extension over the production engine: processed/routing-discarded NaN and infinities, raw-delay history, bypass endpoints/transitions and finite bit-preservation controls. Also selectable by `--nonfinite-bypass-probe`. |
| `tests/AllocationGuard.h` | The audio-path allocation guard (Test 38, ADR-0029): replaceable `operator new`/`delete` plus glibc malloc-family interposition, armed only around `process()`. The tier that reaches **MSVC**, where RTSan does not run. Covers the plain, nothrow **and C++17 over-aligned** `operator new`/`delete` forms (the over-aligned pair uses `posix_memalign`, not C11 `aligned_alloc`, which libc++ withholds below a macOS 10.15 deployment target — this header compiles on both macOS jobs). Self-checks its counters before reporting a zero; stands down entirely under **RTSan** (self-detected — its interposers would otherwise shadow RTSan's allocation interceptors and blind that lane) and for the valgrind build (`ANAMORPH_NO_ALLOC_GUARD`), and drops its malloc half under ASan — each disclosed with a `::warning::`. |
| `tests/realtime_canary.cpp` | Liveness proof for the `realtime` job: an annotated function commits a real, *escaping* heap allocation, so the job can assert the lane is able to fail. Compiled directly by the workflow step (no CMake target — a liveness probe should not be a Build System change). The escape sink matters: at `-O2` Clang deletes a non-escaping `malloc`/`free` pair before the sanitizer pass sees it. |
| `tests/tsan_canary.cpp` | Liveness proof for the `tsan` job (D-2 / ADR-0036): two threads write one plain `int` with no synchronisation, so the job can assert that ThreadSanitizer is instrumenting before its silence over the four cross-thread probes is trusted. Compiled directly by the workflow step, like its RTSan sibling (no CMake target). |
| `tests/realtime_effects.cpp` | Compile-time realtime proof for the **JUCE-free leaf layer** (`realtime` job, `-fsyntax-only -Werror=function-effects`, seconds, no CMake target): an `ANAMORPH_NONBLOCKING` driver calls `MidSide`, `LR4Xover`, `ScopeBuffer`, `CorrelationMeter` and `LevelMeters` exactly as the audio path does, so the compiler proves those bodies effect-clean *before* any test executes them. Measured 0 diagnostics over that layer against 52 over the engine TU (all transitive through JUCE) — which is why the flag is scoped here and nowhere else (ADR-0029 §3). |
| `tests/bench.cpp` | The `PERFORMANCE_BUDGET` §"required benchmark procedure" harness, behind `ANAMORPH_BUILD_BENCH` (OFF). Shipped-Release flags, the full SR × block × algorithm × oversampling × multiband matrix, median ns/sample + worst single block over ≥5 reps with the spread reported. **Enforces constraint C2**: exits 2 rather than print an unattributable number when it cannot identify the CPU and `ANAMORPH_BENCH_CPU` is unset. CI builds and smoke-runs it but does **not** gate on the numbers — measured run-to-run spread is 7.2% (median) and 65.4% (worst block). |
| `tests/fuzz_state.cpp` | libFuzzer target over `setStateInformation`, the one entry point that parses bytes the plug-in did not write (`fuzz` job, ASan + UBSan as the oracle; a rejected blob is a **pass**). Behind `ANAMORPH_BUILD_FUZZ` (OFF); `-fsanitize=fuzzer` is **target-scoped** because libFuzzer's `main` breaks CMake's compiler probe. Leaks JUCE's `ScopedJuceInitialiser_GUI` deliberately — letting `shutdownJuce_GUI()` run under libFuzzer's `exit()` double-freed in `DeletedAtShutdown::deleteAll()`, which the fuzzer found on the empty input. |
| `tests/dsp_dump.cpp` | The **DEPENDENCY_POLICY rule-2 instrument**, behind `ANAMORPH_BUILD_DSPDUMP` (OFF): one FNV-1a hash over every output byte plus the reported latency, for 32 scenarios (4 algorithms × 4 oversampling factors × M/S). Build against two JUCE checkouts and `diff` — an empty diff is the bit-identity proof. Committed because the two bumps that passed this rule before it each used a scratchpad tool that was then thrown away. **Checks itself every run** and exits 3 rather than print: all 32 must be repeatable AND distinct, which is the exact defect the first scratchpad run shipped (`algoAmount` at its identity default hashed the algorithms the same and proved nothing). Deliberately does **not** link the LTO flags — it isolates the dependency, and link-time inlining is a second variable. |
| `scripts/check-dsp-dump.py` + `scripts/fixtures/dsp-dump/valid.txt` | Windows A/B production CLI: exact current 32-key complete-record validation, duplicate refusal before insertion, blocking hash comparison, separate latency metadata, warning-only C; evidence outputs reject input aliases by resolved path and existing file identity before either write. `--self-test` drives that same CLI with inert text, raw-byte preservation cases (canonical paths, hard links, symlinks where permitted) and seeded duplicate-overwrite/evidence-guard-bypass mutants; source-lint, local preflight and Windows A/B before use. The fixture has synthetic hashes, not golden DSP output; `tests/dsp_dump.cpp` remains the only DSP scenario generator. |
| `tests/fuzz-corpus/` | Three retained legacy fuzzing seeds (`*.bin`, one per legacy fixture) and one wrapped Settings/A/B seed use JUCE's `copyXmlToBinary` framing. State test 116 leg F2 checks each binary against its intended migration on fresh and preloaded processors. The unnumbered State corpus control verifies that the wrapped seed applies its hidden Settings and separately parsed B sound and preset identity. **Historical RISK-016 (resolved 2026-09-21):** the original three legacy seeds were zlib-framed, which no pinned JUCE writes, so all three decoded to nothing and the fuzz budget began from inputs that reached no parser at all. They were regenerated through the shipped framing — magic, length, plain single-line XML, NUL — and **State test 116 leg F2 asserts on every push that each of those three legacy seeds still carries that framing and still MOVES A PARAMETER through the real `setStateInformation`**, which is the observable that makes this claim checkable rather than remembered. **libFuzzer also WRITES here** — this directory is its first positional argument, so it saves newly discovered inputs into it, named after the SHA-1 of their contents. In CI the checkout is discarded; locally it lands in the working tree, and 62 such files were once committed by a `git add -A` alongside documentation saying the corpus held three. The root `.gitignore` now tracks `tests/fuzz-corpus/*.bin` only, so a discovery cannot be committed by accident and a seed still can be, deliberately — the rule lives at the root rather than in this directory because a `.gitignore` inside it would itself be read as a corpus entry (measured: seed count 3 → 4). |
| `tests/state_tests.cpp` | 149 numbered headless state-compatibility tests (State tests 1–152, 13–15 unassigned; schema shape, parameter-registry snapshot, raw-exact round-trip, 3 legacy migration fixtures, corrupt-state robustness, preset round-trip, A/B + view-param preservation, factory/user preset identity under a shared name, factory-id integrity, indicator identity across a session reload, wrapper audio path through the real `processBlock`, first activation honouring a restored session, and the **cross-version field capture** — a session written by a rebuilt 0.9.5 binary reproduced exactly, which is what discharges the compatibility checklist's "Session reload verified" box, and the legacy A/B reset — a restore carrying no A/B data must not leave the previous project's slots loaded — and the restore/latency integrity guards: a root claiming to be ours but carrying no `ANAMORPH` sound child must adopt no metadata, the D-1 request/timer machinery must leave the host holding what the settled state predicts, and a malformed Setting in a pre-0.8.4 session must resolve to a valid setting rather than an undefined integer conversion, and a `prepareToPlay` on a thread that is not the message thread must deliver no latency report from that thread and still be served the prepared value by the timer, and a restore with no A/B data must not carry the previous session's per-slot Level-Match gains into the first switch, and a malformed scope-persistence value must not reach the vectorscope non-finite, and a present-but-invalid modern Setting must be repaired on restore and the repaired value persisted, and — D-2 / ADR-0036 — the program-state ownership contract under off-message-thread host restores and saves: A/B coherence, restore cycles with the audio thread running, preset transitions under concurrent saves, restore with re-prepare, and the undo history a host restore only clears) plus the five opt-in ThreadSanitizer probes the `tsan` job runs — own console target `AnamorphStateTests` compiling the plugin sources. |
| `tests/fixtures/` | Compatibility fixtures: `parameter_registry.snapshot` (re-frozen only via `AnamorphStateTests --write-snapshot` for INTENTIONAL parameter changes) + 3 frozen legacy session XMLs (0.2 / pre-0.6.4 / pre-0.8.4) + `field_capture_0_9_5.session` and its `.manifest` — the one fixture that is **not** a reconstruction: a real `getStateInformation` blob WRITTEN by a 0.9.5 binary rebuilt from the tree at `2c5e760^`, with the manifest recording what that binary believed the state was. The three legacy XMLs can only contain what current code thinks an old format held; this one cannot. Both capture files are kept byte for byte as that binary wrote them, the manifest's `emitter=v0.9.5` label included (captured output, exempt from ADR-0059's bare notation), and State test 25 pins them by content hash (`.gitattributes` marks both `-text`, so no checkout converts them); a mismatch is reported as the fixture's integrity failure and nothing is then read from the file. |
| `scripts/setup-linux.sh` | Linux build dependencies, in two profiles. `full` (the default, and what a developer runs) = the core set + the host toolchain, general developer curl/unzip tools, xvfb and lld for the Clang/LTO link. `headless` = only what compiling and linking the JUCE targets needs — used by the GCC compatibility job, which runs inside a toolchain container and builds no GUI. Both name `python3` explicitly, since every checker in `scripts/` is Python and a container may carry an interpreter only transitively. |
| `scripts/setup-llvm-apt.sh` | Installs ONE Clang major (compiler + `lld` + `libclang-rt`) from **apt.llvm.org** for the **five** jobs that consume it — `merge-check`, `linux`, `sanitizers`, `realtime` and `fuzz`, of which `linux` builds the SHIPPED artifact (ADR-0030) — since Ubuntu's archives stop at `clang-20` for noble while the pin is upstream stable (ADR-0028). Takes the major as an argument so `ANAMORPH_CLANG_VERSION` stays the single authority; reads the suite codename from `/etc/os-release`; verifies the apt.llvm.org signing key by fingerprint. **Verification is RELEASE IDENTITY, not the major** (ADR-0033): the script carries the upstream release version and its `llvmorg-<version>` tag commit per major, refuses a major it has no identity for (**exit 2**), and reads the build commit from four sources — `clang --version` and the installed version of each of the three packages. Every source that carries a commit must agree, **at least one must carry one**, and it must be the tag's; otherwise the install **fails closed** (exit 1), because a version string alone cannot separate a release from a branch build wearing the same number. `--self-test` drives that decision function with recorded strings (no apt, no network) and runs in `source-lint` and `preflight.sh`. |
| `scripts/build.sh` | CMake + Ninja build; prints artifact paths (VST3, Standalone, both suites). |
| `scripts/test-citation-integrity.py` | Offline disposable-Git path, content-bound review, byte-preserving repair and final-verification controls, invoked by the citation self-test. |
| `scripts/run-tests.sh` | Runs `AnamorphTests` + `AnamorphStateTests`, fail-closed on absence **and** ambiguity (exactly one match each). `ANAMORPH_TEST_RUNNER` prefixes both invocations — the macOS job passes `arch -x86_64` to execute the universal binary's other slice. |
| `scripts/preflight.sh` | Local pre-push aggregate (2026-08-18): the source checkers with their `--self-test`s, including the inert DSP dump CLI regression, the citation gate against `origin/main`, the merge base when different, and the latest local edit (`HEAD~1` or `HEAD` for tracked edits, unless already the merge base). See [local CI checks](procedures/CI_CD.md#reproducing-ci-locally) for a known remote predecessor. It then runs `run-tests.sh` when a built tree exists — skipped **with a note**, never silently. States its own limits: the two warning gates need a build log from the pinned compiler, and the ABI floor needs the linked artifacts — so those run as self-tests only, except the ABI floor, which also runs for real when a local Release build is present. |
| `scripts/pluginval-release.json` | Single ordinary-release authority: exact version/provenance, official assets, lengths and archive/executable SHA-256. |
| `scripts/acquire-pluginval.py` | Shared standard-library preparation for both wrappers: live digest assertion, bounded official HTTPS, safe private extraction, version/content-specific storage and full cached-tree verification. Never executes downloads. |
| `scripts/test-pluginval-acquisition.py` | Offline inert ZIP/refusal regressions and real wrapper setup with counting invocation boundaries; source-lint, local preflight and Windows (PowerShell required). |
| `scripts/run-memcheck.py` | Concurrent independent DSP/state memcheck with unchanged argv, joined exit statuses, live labelled/raw logs and overlap/failure-propagation controls. |
| `scripts/run-pluginval.sh` | pluginval on Linux/macOS (strictness + mode + **format** args — `deterministic` \| `randomise` each ×3, `vst3` \| `au`; fixed **nonzero** seed; `ANAMORPH_PLUGINVAL_BUNDLE` names the VST3 or installed AU explicitly, otherwise discovery must finish with one match; crash-only retry **scoped by `uname -s`** — 3 attempts on Linux for the X11 XEmbed flake, **1 on macOS**, which shares none of that machinery; `classify_pass_exit` + `--self-test` decide what a *crash* is, since macOS traps its own signals and exits 9). |
| `scripts/run-pluginval.ps1` | pluginval on Windows (same strictness/mode/×3/seed structure; exit code is the sole signal; `--skip-gui-tests` for the GPU-less runner, KI-007). |
| `scripts/find-windows-vst3.ps1` | Shared Windows pluginval/staging discovery: exactly one bundle with a compiled x86-64 module; ignores JUCE's configure-only icon directories. `-SelfTest` seeds missing, one-built and multiple-built cases. |
| `scripts/ubsan-ignorelist.txt` | Clang instrumentation ignorelist for the `sanitizers` job, with two scoped rules. `implicit-conversion` excludes `*juce-src/*` (including HarfBuzz's intentional narrowing). `float-divide-by-zero` excludes `*juce_Slider.cpp` for rotary drag handling. Other enabled checks still apply. The sanitizer build includes this file in the compiler cache key. |
| `scripts/check-docs.py` | Structural Markdown lint over the whole document set (table integrity, relative links, blockquote lazy continuation, unclosed fences; for `CHANGELOG.md` also the entry-heading grammar and newest-first order, the Keep a Changelog category names/order/once-each rule, the version link definitions — checked against the repository's git tag refs on the release line (the tags this repository's `main` holds but those cut after `HEAD` — never a branch's own or a fork's), read locally, which say which versions were released, each of which needs its entry — and the entry-boundary rule). One Markdown grammar throughout: `atx_heading` decides every heading (closing `#` runs are decoration and are stripped, so `### Fixed ###` is the category `Fixed`), `deep_heading` dedents and defers to it, `fence_delimiter` states CommonMark §4.5's two rules a regex cannot — three **columns** of indent at most, and no backtick in a backtick fence's info string — and `release_like` decides which headings must satisfy the entry grammar, so one that lost a bracket is a defect rather than preamble. `--self-test` first — and it **runs `scripts/changelog-section.awk`** on fixtures, so the extractor whose behaviour the entry-boundary rule assumes is proved rather than described, and **runs `release.yml`'s tag validation** in scratch repositories, so the release tag grammar it enforces is `RELEASE_TAG`'s. |
| `scripts/changelog-section.awk` | Extracts one `CHANGELOG.md` release section verbatim (`-v ver=x.y.z`), heading included, from its `## [` heading to the next one. Fence-aware per CommonMark §4.5, so a `## [x.y.z]` line inside an example is data, not a section boundary — as is a backtick-fence line whose info string carries a backtick, which CommonMark makes a paragraph, and a tab-indented delimiter, which is four columns and so an indented code block. **One implementation, two callers in `release.yml`**: `validate` runs it to reject a tag whose section would extract to nothing and to read the release date off the extracted heading, and `draft-release` runs it to produce the published notes — so the check and the thing it checks cannot drift apart. |
| `scripts/check-realtime.py` | Static realtime lint (`source-lint`): scans the bodies of the functions `REALTIME_AUDIO_POLICY` binds — `processBlock` (wrapper included, so the scan root is `src`, not `src/dsp`), `process`, every module's `reset`/`softReset`, and `setParameters`/`toEngine` (ER-RT-02: `processBlock` calls both every block) — **plus every callee defined in the same file, transitively**, for its forbidden list (allocation, container growth, locks, threading, IO). **Function-scoped on purpose** — `prepare()` is required to allocate, so a file-wide token scan would flag the eight legitimate `setSize` calls in `AnamorphEngine.cpp`; comments and string literals are blanked before matching. That closure is **same-file**: a callee defined in another translation unit is covered only if its own name is a seed, which is the enforcement boundary `REALTIME_AUDIO_POLICY.md` and `REALTIME_SAFETY_AUDIT.md` state and the periodic census re-measures. The third realtime tier (ADR-0029): the only one that reads code the suite never executes. `--self-test` proves it fires and stays quiet — including over the two lexical constructs that would otherwise blank a line and swallow a real violation (an unbalanced quote inside a raw string; an encoded character literal such as `L'a'`, whose opening quote has the same alphanumeric-both-sides shape as a digit separator), and over a definition whose opening brace sits far from its signature — the brace search is unbounded, because a bounded one dropped such a definition from the scanned set with no diagnostic. |
| `scripts/check-linux-abi.py` | Asserts the shipped Linux binaries stay within a declared **glibc/libstdc++ floor** — the maximum symbol version they import, which is the oldest system that can load them at all. Runs as the `linux` job's **last step**, on what the strip produced (the exact shipped bytes), so a breach fails the run without withholding the suites' results or the artifacts needed to diagnose an image move. Holds the floor itself; `COMPATIBILITY_MATRIX.md` defers rather than restating a number. Exists because a runner-image move raises that floor **silently and retroactively**, with no failure in CI and no line in any diff. `--self-test` covers the ordering trap (2.38 outranks 2.9 numerically, not lexically) and treats "no version references found" as an error rather than a pass — **per declared family as well as per binary**: a family the binary does not reference at all used to be skipped, so a shipped artifact that stopped importing `GLIBCXX_*` would have passed that half of the floor vacuously. |
| `scripts/check-portability.py` | Rejects explicit template arguments on `juce::jmin/jmax/snapToZero` (instantiates `dsp::SIMDRegister<T>` — compiles on Linux, fails on macOS); also checks the Linux installer/uninstaller scratch-name sets agree. Two different proofs: `--self-test` (in `source-lint`, beside the lint) proves the **checker** still fires and still stays quiet; `--compile-canary` (in `linux`, where JUCE is checked out) proves the **hazard** still exists in the pinned JUCE. |
| `scripts/check-citations.py` | Keeps `file.cpp:NNN` evidence anchors in `docs/` pointing at the text they named at a base revision, and -- for the documents in `GLOSS_CHECKED_DOCS` (architecture references, dependency-pin records and ADR-0006) -- that each anchor whose citation names a symbol or a value beside it actually names what the cited line holds, which is the one question the base comparison structurally cannot ask. Governs `src/`, `tests/`, the four `scripts/`, **`CMakeLists.txt` and `.github/workflows/build.yml`** -- the last two added after 96 anchors into them drifted while the gate reported clean; `packaging/*/INSTALL.txt` and `NOTICE` remain outside it. `--check` reports drift, `--fix` re-anchors; deliberate re-aims are declared in `DELIBERATE_REAIMS` -- keyed on the **transition** `(document, base anchor, current anchor)`, so a declaration authorises one movement and expires the moment either end differs, rather than exempting its anchor for ever -- and a line whose CONTENT changes on its own schedule -- `CMakeLists.txt:14`, the `project(... VERSION ...)` line, and the three lines of the JUCE pin block -- is declared in **`VERSIONED_LINES`**, which replaces the base comparison for that line with a token check and a named GUARD on the value the token stops watching (`verify_versioned_lines()`, a hard failure in every mode), and applies only while the anchor has not moved. The guard is either another gate, printed on every run, or the documents' own glosses -- and each gloss covering a guarded line is compared to that line's assigned value by the entry's own matcher, so one updated document cannot cover for a stale one. Added for 0.9.5, the first version bump after this file came under the gate, which the gate blocked. `REVIEWED_CONTENT_TRANSITIONS` separately binds an unchanged citation to its reviewed old and new complete content. `--self-test` proves the ownership test, the line map and the span rewriter are live -- this is the only lint that **writes** to the documents, so a defect corrupts rather than merely misses. `--fix` also **reports the `DELIBERATE_REAIMS` declarations its own rewrite invalidates**, naming the replacement spelling: the self-test catches a dead declaration, but in CI minutes later and without knowing what killed it. A misaimed declaration is a hard failure in `--check` (the mode CI runs) but only a warning in `--fix`, which then repairs everything else and still exits non-zero: declared anchors drift for ordinary reasons -- two are single lines in `build.yml` -- and stopping the whole run over one blocked the repair of every unrelated citation too (measured: 0 re-anchored vs 31 across 16 documents). The document that **owns** the misaimed declaration is withheld from the rewrite, because re-deriving one anchor while its excused neighbour stays put is how a sentence ends up naming one line twice. |
| `scripts/check-clang-warnings.py` | The first-party warning gate for the `linux` job (the Clang release build): classifies each Clang diagnostic **structurally** by resolved path (`src/`, `tests/`, never through `_deps`). `--self-test` proves the classifier is live. |
| `scripts/check-gcc-warnings.py` | The **GCC-only** first-party warning gate (`linux-lto-tests`). Not redundant beside the Clang gate: Clang's `-Wshadow-all` structurally does not report a parameter or local shadowing a member outside a constructor, and Clang has no `-Wmisleading-indentation`. Five gated flags, held here and read by the workflow via `--print-flags` so build and gate cannot drift; `-Wnull-dereference` and `-Wmismatched-new-delete` are excluded with the measurements that rejected them. Same structural classifier, baseline format and exit-2-on-version-mismatch semantics as the Clang gate. `--self-test` proves the classifier and both comparison directions are live. |
| `scripts/gcc-warning-baseline.txt` | The accepted GCC-only first-party sites (3 today) — a **debt list, not a permission list**. Keyed on `(path, flag)` with a distinct-site count and no line numbers; records `# gcc-major:` and the gate refuses to run against another major. |
| `src/SerializedXml.h` | Private-copy NaN-safe XML formatting shared by session, A/B and preset writers; existing finite and invalid-token semantics are preserved. |
| `tests/p1_resolution_tests.h` | State tests 147–148: every processor parameter/ingress/lifecycle, authoritative raw restore windows and complete nested restore callback state/lock admission. |
| `tests/ab_undo_tests.h` | State test 149: completed unpolled edits across direct/toggle A/B cycles, independent slot history, same-slot no-op and automation/empty-gesture controls; included in the ordinary state suite. |
| `worklogs/NR011_DSP_TRANSITION_COVERAGE.md` | Additive five-scenario differential transition suite, instrument/parser negative controls, unchanged legacy output and exact validation limitations. |
| `scripts/fixtures/dsp-dump/transitions.txt` | Independent inert four-field text fixture; synthetic hashes are parser inputs, not golden audio expectations. |
| `tests/experiments/nr012_aliasing_study.cpp` + `scripts/run-alias-study.py` | Nonshipping calibrated engine alias study and Linux/Ninja reuse of actual dump-target compile/link commands; no product target change. |
| `worklogs/NR012_OVERSAMPLING_ALIAS_STUDY.md` + `worklogs/nr012-alias-study/` | 36 repeated coherent-tone observations, controls/provenance and retain-current-assertions disposition; no universal quality threshold. |
| `tests/state_hardening_tests.h` | The legacy binary witnesses for State test 116 leg F2, State tests 142–146 and focused non-finite/F9 probes, included after the existing state fixtures in the same console target. |
| `worklogs/STATE_HOST_HARDENING_0.9.10.md` | State/host implementation evidence from the original development version, RISK-015 owner decision package, conditional payload bounds and validation limits. |
| `worklogs/RELEASE_READINESS_0.10.0.md` | Original draft provenance, current P1 decision/diagnostic evidence, required approvals and guarded replacement/recovery plan. |
| [`worklogs/RELEASE_READINESS_0.11.0.md`](../worklogs/RELEASE_READINESS_0.11.0.md) | Preparation matrix, evidence scopes, acceptance checkpoints and final-source validation plan. |
| [`worklogs/RELEASE_VERIFICATION_0.11.0.md`](../worklogs/RELEASE_VERIFICATION_0.11.0.md) | Tag and Draft identity, workflow attempts, asset hashes and package provenance. |
| `worklogs/CI_1957_NATIVE_INTEL_AU_TEARDOWN.md` | Native Intel AU post-SUCCESS abort investigation; captured first throws, hash-verified native controls and intermittent-failure disposition with reopen conditions. |
| `scripts/diagnose-au-teardown.py` | Nonshipping bounded LLDB observer, inert outcome controls and actual empty-function throw canary; never a validation-gate substitute. |
| `scripts/au_teardown_lldb.py` | Native Intel LLDB exception-type filter: stop on the first bad_function_call before AppKit unwinds the originating frame. |
| `tests/au_listener_teardown.mm` | Nonshipping Apple-only AU listener lifecycle controls: drained, timer and entry-observer disposal, actual delivery/disposal liveness; no Anamorph/JUCE linkage. |
| `tests/au_pending_block_control.mm` | Apple-only enqueue-boundary experiment: observe an AudioToolbox block queued before listener disposal; disarmed absence control must fail with exit 5. |
| `.github/workflows/au-teardown-diagnostic.yml` | Investigation-branch-only reuse of Build 1957's hash-verified retained AU reconstruction; official locked validator, native controls, stacks and retained build logs. |
| `worklogs/release-0.10.0-original/` | Internal historical original release body/metadata, annotated tag/tagger, manifest and checksums; no replacement binaries. |
| `worklogs/release-0.10.0-p1/` | Candidate validation/human-attestation provenance and the executed replacement draft record: tag/source/run identities, all 11 asset hashes and fresh same-run payload verification. |
| `scripts/check-release-notes.py` | Current-version extraction/content guard with same-job positive/negative liveness controls; optional downloaded-notes input. |
| `docs/architecture/design-decisions/ADR-0067-finite-processor-parameter-snapshots.md` | Accepted finite processor parameter contract, implemented and validated in PR #187 / 0.10.0. |
| `docs/architecture/design-decisions/ADR-0068-restore-latency-notification-commit-boundary.md` | Accepted restore/latency callback completion contract, implemented and validated in PR #187 / 0.10.0; distinct lock residual retained. |
| `docs/architecture/design-decisions/ADR-0069-linux-plugin-only-installation.md` | Accepted corrected 0.10.0 Linux installer/legacy-preservation decision; effective via PR #193. |
| `docs/architecture/design-decisions/ADR-0070-validated-atomic-scope-windows.md` | Accepted NR-006 generation-validated atomic stereo windows and explicit GUI affinity; #199/#202 integrated, native codegen and current-main CI verified; representative cost/owner and native visual acceptance pending. |
| `tests/gui_accessibility_tests.h` | State152: actual rotary attachments/captions, delivered keys/modifiers, unrelated values and editor reopen; no native accessibility/focus claim. |
| `tests/experiments/nr014_rotary_metadata_control.py` | Nonshipping Linux/Ninja pinned-original editor control against the same real state regression/flags, without checkout or assertion changes. |
| `worklogs/NR014_ROTARY_ACCESSIBILITY.md` + `worklogs/nr014-rotary-accessibility/` | Rotary title defect, original/corrected controls, component/software comparison and remaining native UX/assistive-device limits. |
| `tests/scope_snapshot_tests.h` | State tests 150–151: deterministic production overlap/lifecycle/consumer retention and concurrent producer/two-reader validation; normal suite + scope probe. |
| `scripts/check-scope-snapshots.py` + `tests/scope_legacy_snapshot_control.cpp` | Frozen original-source negative control; deterministic old/fixed schedules, validation/invalidation mutants, source-lint liveness. |
| `tests/fixtures/scope-legacy/` | Immutable original ScopeBuffer/provenance; regression and historical prototype reference, never product-linked. |
| `tests/experiments/nr006_production_bench.cpp` | Standalone production/original API cost probe and generated-code canaries; nonshipping. |
| `worklogs/nr006-production/` | Production-source digests, original/fixed controls, serial cost/codegen and sanitizer evidence; limits documented in NR-006 §11. |
| `tests/experiments/nr006_scope_protocol.cpp` + `tests/experiments/nr006_memory_model.py` | Nonshipping standalone protocol stress/benchmark and bounded memory-model controls; never linked into product targets. |
| `worklogs/nr006-research/` | Source-digested prototype results, seeded TSan liveness, model controls and seven-repeat synthetic timing/metadata; not native production acceptance. |
| `src/AbSlotIndex.h` | `anamorph::kNumAbSlots` + `clampAbSlotIndex` — single source of truth for A/B slot sizing/clamping. |
| `packaging/macos/INSTALL.txt` | macOS installer and ZIP instructions, ad-hoc signing limits, blocked installation guidance and AU rescan. |
| `packaging/macos/build-pkg.sh` | Builds the macOS `.pkg` installer (three component packages + productbuild, component selection with a full-install default, every component non-relocatable so a re-install always writes its declared destination) from the CI-staged payload. |
| `packaging/windows/Anamorph.iss` + `INSTALL.txt` | Inno Setup installer script (stable AppId; component page + dual-path destination page, VST3 → Common Files) + Windows install notes (shipped in the zip). |
| `packaging/linux/install.sh`, `uninstall.sh`, `INSTALL.txt` | VST3-only user/system installation and parked-copy recovery; legacy desktop resources are preserved and Standalone stays portable. |
| `docs/user/USER_MANUAL.md` | Full end-user manual (interface, signal flow, algorithms, presets, workflows, troubleshooting); attached to GitHub releases. |
| `docs/user/INSTALLATION.md` | End-user installation guide for all three platforms (installer + manual routes). |
| `.github/actions/setup-linux-build/` | Composite action carrying the Linux setup the Linux jobs share: `setup-linux.sh` at the requested `dependency-profile` (`full` by default, `headless` for the containerised GCC job), optionally the pinned Clang (`clang-version`) and extra apt packages (`extra-packages`, both fail-closed), then the ccache install behind its non-fatal fallback. **The ccache fallback is a policy, and this is its one copy** — it used to be written out seven times, six of them byte-identical. The per-job cache **lineage** deliberately stays in `build.yml`: that part genuinely differs per job. |
| `.github/workflows/build.yml` | 3-OS build + DSP **and state** self-tests + pluginval (both modes ×3, **blocking on all three platforms**, VST3 everywhere and **AU on macOS**; strictness held once in `env.ANAMORPH_PLUGINVAL_STRICTNESS`); plus `macos-intel` on `macos-15-intel`, which runs the same suites and the same VST3+AU gate against a thin `x86_64` build on **native Intel** hardware and ships nothing (the `macos` job's Rosetta step executes the *shipped* slice but on arm64 hardware, so the two are complements); plus nine non-packaging jobs with no `needs:` in either direction — `merge-check` (the same build from `refs/pull/N/merge`; its `if:` is the exact complement of every other job's, so it runs only on the same-repo PR event and is the only job that runs there), `docs`, `source-lint`, `sanitizers` (ASan+UBSan with **LeakSanitizer now a gate**, then valgrind memcheck), `linux-lto-tests` (**GCC compatibility build — floating `gcc:16` container, major pinned, patch not**: both suites built and run with `-flto`, the only place a behavioural assertion executes LTO codegen, plus the GCC-only warning gate and the liveness builds of both committed instruments — the benchmark build+smoke and `AnamorphDspDump --self-check`; `linux` compiles the same two TUs `-fsyntax-only` under the pinned Clang, the compiler this container does not have), `realtime` (the DSP suite under **RealtimeSanitizer** behind a liveness canary, plus the leaf-layer `-Werror=function-effects` check — the first mechanical detectors for `REALTIME_AUDIO_POLICY`; ADR-0029), `fuzz` (`setStateInformation` under libFuzzer, bounded, corpus-seeded), `macos-crossslice` (the twin dump for both universal slices, arm64 + x86_64-under-Rosetta; **reporting-only** — job-level `continue-on-error`, ADR-0031 Class-B scoping) and `windows-avx2-ab` (baseline vs `/arch:AVX2` twin-dump diff; **blocking** — the ADR-0032 per-push Class-A assertion). Stages the per-platform packages — flat `Anamorph-<OS>` artifacts (loose files; release.yml archives the release zip from the same tree), Windows/macOS installers, `-debug` symbols. One run per ref (`concurrency`, tags exempt from cancellation); same-repo PR events skipped as duplicates of the branch push. Every job carries an explicit `timeout-minutes`, and every Ninja job compiles through **ccache** restored from `actions/cache` (Windows excepted — `/Zi` is required for the shipped PDB). Also callable (`workflow_call`) by release.yml. |
| `.github/workflows/release.yml` | RH-PR-8 release skeleton: annotated `x.y.z` tag (the bare version with no leading zero, ADR-0059; the trigger glob is coarse and the validate step's grammar, `check-docs.py`'s `RELEASE_TAG`, is the authority) → fail-closed metadata validation → reused build.yml gates → **draft** GitHub Release (versioned artifacts + SHA-256 sums + manifest), for a tag **push** only; `workflow_dispatch` = rehearsal from any ref, a tag included (ADR-0059). |
| `.github/workflows/codeql.yml` | CodeQL (`c-cpp` manual build + `actions`); alerts are **not** scoped to repo-own code — `paths-ignore` does not apply to a built compiled language, so the JUCE tree raises alerts that are triaged as third-party. See `docs/procedures/CI_CD.md` §Reading the Code Scanning surface. |
| `.github/workflows/msvc.yml` | MSVC `/analyze` → SARIF; JUCE treated as external (one .cpp compiled into a first-party target still reports); analyses every codemodel target, so it covers `AnamorphStateTests`, which CodeQL does not; path-filtered triggers. |
| `.github/workflows/dependency-review.yml` | Dependency Review on PRs to `main` (GitHub Actions deps; comment on failure only). |
| `.github/dependabot.yml` | Weekly `github-actions` bumps in two semver-split groups (minor/patch, major), with the SHA-pinned MSVC-analysis action ignored. Everything else is maintained by another mechanism — `DEPENDENCY_POLICY.md` §Update mechanisms. |
| `.github/ISSUE_TEMPLATE/` | `bug_report.yml` — the "Test report — bug" form (version+build, OS, DAW, format, install route, repro — the fields triage actually needs; carries the closed-source/public-tracker notice) + `config.yml` (links to the install guide, FAQ, known issues and the internal testing guide). |

## `docs/` — documentation library

[ADR-0085](architecture/design-decisions/ADR-0085-user-preset-replacement.md)
governs the Save overlay and [local preset storage](../src/PresetStorage.h).
[Replacement regressions](../tests/preset_replacement_tests.h) run in State.

The historical 9.0.5 decision is `docs/architecture/design-decisions/ADR-0071-juce-9.0.5-upgrade.md`;
its execution record is `worklogs/JUCE905_UPGRADE_REVIEW.md`. At that checkpoint main pinned 9.0.6;
HD-10 retains it. ADR-0076 still tracks separate qualified and native verification. The JUCE904 and ADR-0060
records retain their dated 9.0.4/9.0.3 evidence.

```
docs/
├── SOURCE_OF_TRUTH.md, HANDOVER.md, REPOSITORY_MAP.md, DOCUMENTATION_COVERAGE.md,
│   POSTMORTEMS.md, KNOWN_ISSUES.md, FUTURE_RISKS.md, COMMERCIAL_STATUS.md
│   (COMMERCIAL_STATUS.md = internal index of the product model, distribution model and the
│    open owner/legal decisions; it indexes, never overrides, the records it cites)
├── user/           (end-user class: USER_MANUAL, INSTALLATION)
├── architecture/   (system reference: ARCHITECTURE, SIGNAL_FLOW, DSP_GRAPH_REFERENCE,
│                    THREAD_MODEL, API_REFERENCE, PARAMETER_*/SERIALIZATION_*/STATE_*,
│                    LATENCY_MODEL, PERFORMANCE_BUDGET, REALTIME_SAFETY_AUDIT,
│                    DSP_ALGORITHMS, COMPATIBILITY_MATRIX, RELEASE_HARDENING_PLAN,
│                    design-decisions/ADRs)
│   └── design-decisions/ADR-0072-wheel-callback-lifetime-review.md
│                           Proposed NR-026 review; no implementation approval.
├── procedures/     (DEVELOPMENT, BUILD, CI_CD, PACKAGING, TESTING, RELEASE_PROCESS,
│                    RELEASE_COMPATIBILITY_CHECKLIST, LEVEL5_AUDITION, TROUBLESHOOTING)
└── policies/       (REALTIME_AUDIO, THREADING, DSP, COMPATIBILITY family,
                     ARCHITECTURE_REVIEW_GATE, ADR, DOCUMENTATION_LIFECYCLE, AI_AGENT,
                     CHANGELOG, TESTING, RELEASE, DEPENDENCY, CODE_STYLE)
```

Evidence [Verified]: file tree from the repository, CMakeLists.txt:126-396 (hardening interface),
CMakeLists.txt:407-419 (`AnamorphDSP` and the separate LR4 diagnostic selection),
CMakeLists.txt:433-450 (`juce_add_plugin`), and the `src/` listing.

`scripts/check-product-identity.py` verifies source and generated bundle/package namespaces
and independent plugin/GUID identities. `worklogs/2026-10-23-product-namespace.md` records
the inventory, stack dependencies, comparisons and native limitations for Accepted ADR-0063, with final owner approval and merge evidence.

`resources/icons/windows/` contains the exact approved installer ICO/provenance.
`scripts/check-installer-icon.py` checks source ownership and actual primary PE groups;
`scripts/test-windows-installer.ps1` checks disposable-VM component/reinstall/uninstall behavior
and exposes a portable snapshot self-test. Evidence: `worklogs/2026-10-23-windows-installer-icon.md`.

Linux VST3-only correction (Accepted ADR-0069): `packaging/linux` contains two
installer entry points and `INSTALL.txt`; legacy desktop resources are left untouched.
`scripts/check-linux-package.py` checks source/staged archive contracts with liveness;
`tests/linux_install_tests.py` runs actual scripts in disposable roots;
`tests/linux_install_native_tests.py` runs the full real-UID/root/sudo gate required
for customer upload. Standalone remains portable; no desktop assets/helper ship.
The native-plan recorder checks planning/coverage without privileged execution.

`scripts/test-macos-receipts.py` adds installed PackageKit/pkgutil receipt validation
on the repository's disposable hosted Mac only; `--self-test` needs no native installer.
It never forgets receipts or removes installation folders. See the CI/testing procedures.


Installed-receipt decision: [ADR-0066](architecture/design-decisions/ADR-0066-installed-receipt-validation-boundary.md) is Accepted by the owner's direct
confirmation on 2026-10-25. PR #174 merged as `04e6ed48acc3532a112ab8a6ea1fb969f4abc83b`;
its installed-receipt implementation is effective on main. ADR-0065/PR #175 is historical and superseded by Accepted ADR-0069/PR #193.
Native fixtures are in `scripts/fixtures/macos-receipts`;
`scripts/test-macos-receipt-gates.py` checks the production scheduling contract.

### Review checker inventory (2026-10-25)

| Script | Review validation responsibility |
|---|---|
| `scripts/test-workflow-routing.py` | Production Build/Release expression and needs selection, with same-run valid and seeded skipped-Release liveness controls before the real check. No dispatch or installer. |
| `tests/linux_install_native_plan_tests.py` | Ordinary native-executor plans, private writable mounts, mandatory-case omission/liveness and incomplete-report ineligibility. No privileged operation or installer. |
| `scripts/test-macos-integration-review.py` | Optional seven selections and real two-product co-installation from independently identified artifacts; native PackageInfo/Distribution and staged bundle metadata establish artifact-specific receipt versions before installation. Pure metadata/extraction `--self-test`. |


### Bounded Rosetta diagnostic inputs

- `.github/workflows/rosetta-scope.yml`: dispatch-only nonshipping native characterization;
  zero ordinary replays, normal Build/Release routing and shipping gates unchanged.
- `scripts/diagnose-rosetta-scope.py`: fixed original-source checkout contract,
  native input inventory, executable AVX2 prerequisite, one direct focused run,
  one debugger session and a shared ten-minute deadline. Its inert `--self-test`
  runs in source-lint and rejects malformed results and disabled verification.
  Its production command/cleanup controls inject census, signal and reap faults
  without spawning processes; real POSIX cases are a separate entry below.
- `scripts/diagnose-rosetta-launch.py`: dispatch-only tiny baseline hello control;
  one shared 120-second deadline, direct x86_64 then arm64/x86_64 LLDB, explicit
  no-init/ASLR setting, owned identity observations and existing group cleanup.
  Inert parser/route controls run in normal source-lint; this is not the scope
  campaign, AVX2 certification or a shipping analysis target.
- `scripts/diagnose-rosetta-handshake.py`: separate dispatch-only trace of exact
  retained hello/dSYM bytes, bound to artifact/run/head and literal file hashes.
  Actual LLDB channel/help inspection precedes targets; packet timeout is read,
  not changed. One 120-second budget, 2 MiB trace cap, later identity snapshots
  and existing group-only cleanup. Inert source-gate controls cover selection,
  results/stop behavior, bounds and unknown backend identity. Actual observer/
  parser/hash completion accounting, late-result cleanup and same-run completion/
  empty-census mutation rejection use inert OS/file/clock fixtures. Budgets are
  cooperative; native timing and outside-group service cleanup stay unverified.
  Optional image-hash I/O warnings retain census rows and valid control flow;
  same-run exception-handler mutation and real observer/controller fixtures
  keep deadline and mandatory-integrity failures distinct. No target rebuild.
- `tests/rosetta_cleanup_process_tests.py`: three harmless ordinary-user Linux
  process cases, with a shared 20-second limit, known PID/PGID reporting and
  independent finally cleanup. Tests census failures and a same-group child
  after leader exit; fixture-local child adoption/reaping prevents orphan leaks.
  This does not execute Rosetta, DSP, an installer or a debugger.
- `tests/scope_ring_diagnostic.cpp`: separately instrumented single-threaded
  newest-frame fixture with exact operand-bit/boolean/FP/address diagnostics.


## JUCE 9.0.5 upgrade (2026-11-04)

- `docs/architecture/design-decisions/ADR-0071-juce-9.0.5-upgrade.md` — Accepted decision under owner approval; implementation merged into main in PR #213.
- [`worklogs/JUCE905_UPGRADE_REVIEW.md`](../worklogs/JUCE905_UPGRADE_REVIEW.md) — investigation/review packet and native acceptance worksheet.
- `worklogs/juce905-review/evidence.json` — source/acquisition/local-check evidence.
- `worklogs/juce905-review/baseline-ci.json` — captured 9.0.4 baseline jobs/statuses, not target validation.

The worklog/ledgers are supporting investigation evidence under SOURCE_OF_TRUTH, not a new authority class.

`cmake/VerifyJuceSource.cmake` records the actual FetchContent checkout HEAD and refuses
a mismatched immutable SHA; local-checkout comparisons retain their separate branch.
`worklogs/juce905-review/implementation.json` and `citation-map.json` retain approved execution
and upstream-coordinate evidence; these ledgers do not establish manual acceptance.

The same packet retains `target-ci.json` / `target-ci-retry.json` (timestamped jobs/provenance), `completed-baseline-ci.json`,
`steady-comparison.json` / `transitions-comparison.json`, and the independent `session_probe.cpp`
plus `build_session_probe.py` reproduction helper. They are validation evidence, not shared product code.

`worklogs/juce905-review/review-followup.json` records owner-review corrections, archive-override
regressions, exact test/configuration evidence and final-head CI scope.


`worklogs/juce905-review/acceptance-reconciliation.json` records the new 9.0.5 owner attestation,
its scope and unsupplied provenance fields; `worklogs/juce905-review/metadata-review.json` records
source-classification, before/after/partial-fix tests and retained configuration-order evidence.

The [post-integration record](../worklogs/engineering-review/post-b2-integration.json) and its compressed streams retain actual-main component/path evidence. They are supporting engineering data, not policy or native/release acceptance.

The [0.10.2 second DSP audit archive](../worklogs/dsp-numerical-audit-0102/README.md) preserves N2-01–07/V2-01 reports, original probes, diagnostic controls and compressed raw evidence.

- `worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md`, `worklogs/h4-dry-state-0102/` — N2-01/V2-01 owner decision, source/pin/binary identities, correctness/recovery/performance probes, diagnostic patches and raw gzip results.
- `docs/architecture/design-decisions/ADR-0074-h4-dry-state-reentry.md` records HD-04's approved H4 warm-state and lane recovery scope.

- `worklogs/0102_DSP_DELIVERY_2026-11-13.md` — N2-02/N2-03 independent review heads, combined validation, H4/V2-01 decision and preserved P3 queue.

`tests/n2_test_support.h`, `n2_control_tests.h` and `n2_processor_control_tests.h` provide nonshipping N2-02 observers and discriminating engine/processor regressions (DSP77/State159). `worklogs/ORDINARY_DSP_CORRECTIONS_0.10.2.md` records implementation and validation.

- `tests/n2_endpoint_tests.h` — actual Multiband Enable kernel and engine endpoint coverage (Test 23 extension).
- `worklogs/MULTIBAND_ENDPOINTS_0.10.2.md`, `worklogs/n2-endpoints-0102/` — N2-03 source identities, controls, logs and portable replay.

- [Independent H4 recovery follow-up](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/H4_RECOVERY_POLICY_2026-11-15.md) — committed nonshipping policy, history and N2-09 evidence at reviewed source `70bbdc22`.

- `docs/architecture/design-decisions/ADR-0075-mix-zero-recovery-ownership.md` — Accepted HD-06 architecture scope for N2-05 output selection. Recovery ownership, state safety and candidate validation remain open, including the H4 Dry dependency.

- `tests/n2_conditioned_history_tests.h`, `worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md` — N2-04 self-heal history regression and scoped evidence.

## Chorus research evidence

[Owner selection and split record](../worklogs/CHORUS_SELECTION_AND_SPLIT.md)
indexes the preserved Phase I–IV reports, measurement tables, source scripts,
external reference models and experimental execution evidence. Research evidence
is distinct from production behavior and its required architecture decision.
The [parked-path evidence](../worklogs/chorus-production-parked/README.md)
records the current implementation comparison and compiled timing limitations.
