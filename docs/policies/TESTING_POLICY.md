# TESTING_POLICY.md

## Scope publication acceptance (Accepted ADR-0070)

Retain DSP Test 61’s serial contract and run State 150–151 in the normal state
suite. Deterministic production interleavings and immutable-original negative
controls must distinguish overwritten/mixed windows, including writes before
publication. Concurrent production-path stress and active-canary TSan complement
the source proof; silence alone is not race-freedom evidence. Rejected scratch
must not advance GUI silence/freshness state or replace accepted paint/FFT data.
Native atomic64/float32 guards/code-generation inspection, representative cost
acceptance and targeted visual/lifecycle checks remain ADR-0070 gates, with no
assumption that earlier manual approval covers this implementation.

Repository Governance Policy. Test acceptance levels and the release gate.

## Acceptance levels

| Level | Name | What | Where |
|---|---|---|---|
| **1** | Static analysis | Compiler warnings (recommended warning flags), **gated for first-party sources under Clang — no NEW warnings above `scripts/clang-warning-baseline.txt`**; CodeQL; MSVC `/analyze`; the source-portability and documentation lints | `juce::juce_recommended_warning_flags` (CMakeLists.txt:536, 565, 612); `scripts/check-clang-warnings.py` in the `linux` job (the Linux release build); `scripts/check-portability.py`, `scripts/check-docs.py`, `scripts/check-citations.py`, `scripts/check-realtime.py` (audio-path bodies vs the `REALTIME_AUDIO_POLICY` forbidden list); GitHub code scanning |
| **1b** | Dynamic analysis | ASan + UBSan over both suites, then valgrind memcheck over both suites from an unsanitized build; **RealtimeSanitizer over the DSP suite** in its own lane (ADR-0029 — the driver forbids combining it with the others), behind a liveness canary, enforcing `REALTIME_AUDIO_POLICY` on the annotated audio entry point; **ThreadSanitizer over the state suite's four cross-thread probes and the suite itself** in its own lane (`tsan`, ADR-0036 — likewise uncombinable), behind a seeded-race canary, enforcing the program-state ownership boundary `THREADING_POLICY` states; the **allocation guard** compiled into the DSP suite (Test 38 — `operator new` + malloc-family counters armed only around `process()`, self-checked for liveness, and the tier that reaches MSVC where RTSan cannot); `MALLOC_PERTURB_=1` on the per-push Linux self-tests (glibc fills fresh heap with `0xFE`, freed heap with `0x01` — the value is complemented for allocations, so it is **not** the fill byte) | `sanitizers`, `realtime` and `tsan` jobs in `.github/workflows/build.yml` |
| **2** | Unit / behaviour | Deterministic DSP assertions + state/parameter compatibility (schema shape, registry snapshot, raw-exact round-trip, legacy migrations, corrupt-state robustness, preset round-trip) + the wrapper audio path (real `processBlock`, own-FTZ denormal guard) | `tests/dsp_tests.cpp` (77 DSP tests + 1 A/B clamp guard) + `tests/state_tests.cpp` (state-compatibility tests, including State153–154, `AnamorphStateTests`); both suites additionally execute LTO-built in the `linux-lto-tests` job, so the assertions also run against shipped-class codegen |
| **3** | DSP validation | MS round-trip exact; no NaN/Inf/denormals across the algorithm × OS × feature matrix; latency==actual; bypass null; click-free transitions | `tests/dsp_tests.cpp` |
| **4** | pluginval | **VST3 conformance on all three platforms, AU conformance on macOS** — and on macOS both formats are gated twice, once on Apple Silicon and once on **native Intel**; editor open/close under `xvfb` | `scripts/run-pluginval.sh <strictness> <mode> [vst3\|au]` |
| **5** | Manual validation | Audio sound quality + GUI/OpenGL visual appearance (cannot be judged headlessly) | Load `.vst3` in a DAW |

## Hard release gate

- **Level 2/3 self-tests must pass** (the headless gate, `scripts/run-tests.sh`): the 77 DSP
  self-tests, the A/B state-restoration clamp guard, **and** the complete state-compatibility
  suite (`AnamorphStateTests` — both binaries are required; a missing one fails the gate, and an
  *ambiguous* one does too: exactly one match is required per binary, so a multi-config or stale
  build tree cannot let the gate report on a different configuration than the one just built).
  On macOS the suites run **three times**, and the three are not interchangeable: natively on
  **arm64**; for the shipped universal binary's **x86_64 slice under Rosetta 2** (translated, still
  executing on arm64 hardware); and on a **native Intel runner**, where a thin x86_64 build is
  executed by an actual Intel CPU. The product ships a universal binary and the packaging runner is
  Apple Silicon, so without the third the Intel half of the user base would be gated only by a
  translation layer — and the no-denormal invariant in particular depends on the hardware flush bits
  (MXCSR on x86_64, FPCR on arm64), not on the source.
- **pluginval must pass in BOTH modes on ALL THREE platforms** (Linux, Windows, macOS) and, on
  macOS, **for BOTH formats** (VST3 **and** AU — the AU is the only format the native macOS AU host and GarageBand
  load, and it exists on exactly one platform) **on both macOS execution environments** (the
  Apple Silicon job and the native Intel job — same strictness, same two modes, same three passes
  in each; an architecture is not gated by a job that only compiles for it). Each mode runs as
  **3 consecutive passes**:
  **deterministic** (`run-pluginval.sh <n> deterministic`) **and** **randomise**
  (`run-pluginval.sh <n> randomise` — `--randomise`). The randomise mode exercises state
  restoration under randomised test order that a fixed-seed run can miss; the deterministic mode
  pins the seed the tests themselves draw from, and that seed is **nonzero** — pluginval treats
  `--random-seed 0` as "generate a random one", so the previous `0` made this mode neither
  deterministic nor reproducible. **All are blocking** — there is no `continue-on-error`; a
  non-zero pluginval exit fails the job on every platform (Windows uses `run-pluginval.ps1`).
  **This policy states no strictness number.** `ANAMORPH_PLUGINVAL_STRICTNESS` in
  `.github/workflows/build.yml` is the single authority for the value, and
  `docs/procedures/CI_CD.md` describes how the pipeline is wired; a number restated here is the
  copy that goes stale on the next raise. Lowering it is a deliberate act to be justified in the PR.
- Level 5 is **required for final sign-off** but cannot gate CI; a green build + pluginval pass is
  "ready to audition," not "shipped."

Evidence [Verified]: scripts/run-tests.sh; scripts/run-pluginval.sh / scripts/run-pluginval.ps1
(mode handling + seed + 3-pass loop + crash classification + crash-only retry);
.github/workflows/build.yml (uniform
blocking gate; `env.ANAMORPH_PLUGINVAL_STRICTNESS`; the macOS AU install + AU gates).

## Rules

1. **Every bug fix ships a regression test** that fails on the old code and passes on the fix
   (the project's established practice — e.g. the 0.8.7 Solo+Multiband click test).

   **Exception (ADR-0025), narrow and disclosure-bound.** A fix may ship without one **only** when
   no reliable automated test can be written because **the repository has no stable automated
   surface that reaches the defect** — GUI/component lifetime, host-owned UI behaviour, or
   OS-level asynchronous behaviour. Difficulty, slowness or inconvenience do **not** qualify: if a
   surface exists, or a reasonable extension of one would reach it, this rule applies unchanged.
   Invoking the exception requires **all four** of: (a) why no reliable test exists, citing the
   surface and the specific reason it cannot reach the defect; (b) what manual or structural
   verification replaced it; (c) where the coverage gap is tracked — the register is
   `docs/procedures/TESTING.md` §"Gaps in the automated coverage"; (d) whether future test
   infrastructure could close the gap, named concretely if so. An exception lapses when the surface
   appears, and its register entry is then revisited rather than left standing.
   This changes nothing about the **release gate** above: Levels 2, 3 and pluginval remain blocking.
2. **DSP-policy invariants must have a guarding test** where feasible (see the invariant→test map
   in `DSP_POLICY.md`).
3. The pluginval **crash-only retry** is permitted (it works around a host-side JUCE/X11 crash,
   not a plugin defect) but never retries a real validation failure
   (`run_one_pass`, `scripts/run-pluginval.sh:186-228`). **What counts as a crash is decided by
   `classify_pass_exit`, not by the exit code alone** — macOS traps its own signals and exits 9,
   and reading the number alone reported that as a validation failure until 2026-09-06. Rule 4
   applies to that decision like any other gate: `run-pluginval.sh --self-test` proves it live.

3a. **A state-mutation test must CYCLE, not just transition.** A single `A -> B` pass can leave a
   defect invisible, because the first pass through a state path can be made correct by conditions
   that will not exist on the second. Cover the return leg and the repeat:

       A -> B -> C -> B          (does the cached view of B survive a detour?)
       valid -> invalid -> valid -> invalid   (where malformed recovery is involved)

   Apply to `setStateInformation`, preset loading, parameter migration and the restore paths.

   **This rule was bought with two wrong answers, which is why it is a rule and not advice.** The
   round-4 stale-latency defect (ER-STATE-11) was probed twice and REFUTED both times — the second
   time with a working non-vacuity control — because a first restore happens to be correct by
   accident: the live `InternalState` holds an int where a round-tripped blob holds a string, so
   `ValueTree::setProperty` sees a difference, fires the oversample callback and recomputes what
   the repair had silently left stale. Settle the property types with a second restore and the
   coincidence is gone and the defect appears. The same shape sank an earlier round: ER-STATE-07's
   first-restore result was correct for exactly the same reason. A test that exercises such a path
   once is not testing it; it is testing the coincidence. State test 24 restores twice on purpose
   and says so in place.

   This is a coverage-DESIGN rule, not a mandate to add tests: it governs how a state-path test is
   shaped when one is written, and it does not by itself require new tests for paths already
   covered.
4. **A checker must prove it is live before its silence is trusted.** Every lint in the pipeline
   ships a `--self-test`, and it runs **in the same job as the check it vouches for, ahead of that
   job's use of the checker** — never in a different job, a different workflow or an earlier run,
   because a liveness proof somewhere else proves nothing about the run whose silence is being read.
   The checker/job inventory includes `check-docs.py` (`docs`), `check-release-notes.py`
   (`source-lint`, also local preflight); `check-portability.py`,
   `check-realtime.py` and `check-citations.py` (`source-lint`); `check-clang-warnings.py`
   (`linux`); `check-gcc-warnings.py` (`linux-lto-tests`); `check-linux-abi.py` (`linux`).
   A checker that has stopped matching anything is indistinguishable from a clean tree, and a gate
   that cannot fail is indistinguishable from a gate that passes. Adding a lint without one is not
   adding a gate.

   **The requirement is the job and the order, not adjacency**, and the distinction is stated
   because some cannot be adjacent. These are the step immediately before their check:
   `check-docs.py`, `check-release-notes.py`, `check-portability.py`, `check-realtime.py`, `check-linux-abi.py` (the last at
   the end of `linux`, after the build it inspects). The other three are separated by the thing
   their check needs, not by a relaxation of this rule: the two warning gates classify a **build
   log**, so the build necessarily sits between the self-test and the gate — and
   `check-gcc-warnings.py --print-flags` is load-bearing one step earlier still, in that job's
   Configure, so a regression there surfaces as a configure failure rather than as a self-test
   failure; and `check-citations.py` compares against a **base revision**, so its self-test is its
   own step and the comparison follows in the step that resolves the base.

   **What a self-test must do.** Run the checker's own functions over synthetic input, in **both**
   directions: every "must fire" case is a defect the lint exists to catch, every "must stay silent"
   case is valid input an over-eager revision flagged. Depend on nothing the job does not already
   have — no build tree, no base revision, no network — because a self-verification that needs the
   thing it is verifying cannot run beside it. The measure of one is whether a broken checker fails
   it: each of them is written against the defects its checker has actually shipped, and is
   maintained by adding the next one.

   **The same rule applies to a gate that is not a lint.** The `realtime` job's liveness canary
   (`tests/realtime_canary.cpp`) and the two warning gates' baseline comparisons are checkers by
   another name, and each is proven able to fail: the canary must abort *with* a sanitizer report,
   and both warning gates were verified against seeded first-party diagnostics before being trusted
   to report a clean tree.

   **A one-time verification is not a liveness proof, which is what the leaf-layer
   `-Werror=function-effects` step used to have.** It was checked once, by hand, against a seeded
   allocating call — and a clean compile then became its entire output. That is
   the state this rule exists to forbid: Clang treats an unrecognised `-Werror=<name>` as a mere
   `-Wunknown-warning-option` **warning**, so the day the option is renamed or dropped the step
   keeps exiting 0 while checking nothing. Measured on the pinned Clang 22.1.8: with the option
   misspelled, a translation unit carrying a real seeded violation compiles with status 0. Since
   2026-08-19 the step compiles `tests/realtime_effects.cpp` **twice** — once as the gate, once with
   `-DANAMORPH_EFFECTS_CANARY`, which seeds the violation into that same TU and must FAIL with a
   `-Wfunction-effects` diagnostic — and passes `-Werror=unknown-warning-option` so a renamed option
   fails by name rather than by inference. Seeding into the gated TU rather than a separate file is
   deliberate: it proves the diagnostic against the exact include set and flags the gate uses.

   **A premise check is not a self-test, and the two are not interchangeable.**
   `check-portability.py --compile-canary` compiles two translation units against the pinned JUCE to
   assert the hazard the lint guards still exists — a question about the *dependency*, answerable
   only where JUCE is checked out, so it runs in `linux` rather than beside the lint. Both are
   required and neither substitutes: a green canary with a dead scanner reports a clean tree, and a
   green self-test with a moved hazard guards something that is no longer there.

## Linux plugin installer gate (Accepted ADR-0069)

The owner's 2026-10-31 instruction authorizes VST3-only Linux installation,
portable Standalone and preservation of legacy resources in corrected 0.10.0. The owner
confirmed final ADR approval and real-machine completion on 2026-10-31; PR #193 is
merged. Detailed host matrix NR-003 is Deferred, not passed. Source/package liveness and native integration
remain mandatory. The desktop publication feature and its test-only dependencies
are retired; shared native icons and other-platform gates are unchanged.

The package checker must reject obsolete desktop/AppStream payloads, unexpected
archive members, modified scripts and incorrect executable modes. The Linux
shipping job must run the complete real UID/root/sudo installer suite in disposable
private mount/PID/network roots against staged native files. No live workstation
destinations, mocked privilege metadata, user namespace or host security-setting
changes may replace it. Inability to isolate fails, never falls back to live paths.

Required coverage includes fresh user/system installs, no manual permission repair,
reinstall/repeated uninstall, upgrade with all legacy desktop resources kept, unrelated
file preservation, missing/malformed/modified/link/unknown legacy state, failed/killed
swap recovery, parked-copy handling, XDG/coexistence and clean archive extraction.
Same-invocation case omission/empty-suite controls and real preservation mutants
prove liveness. Failed/incomplete native validation blocks customer upload.
Local Bubblewrap behavior and ordinary plan tests are separate evidence only.

## Native installed macOS receipt gate (Accepted ADR-0066)

- After actual PKG creation, `receipt_liveness` must successfully run both
  `scripts/test-macos-receipts.py --self-test` and
  `scripts/test-macos-receipt-gates.py` in that same macOS job. Native installation
  and PKG artifact upload explicitly require its successful outcome; `!cancelled()`
  does not imply `success()` and must never bypass failed/skipped liveness.
- The production gate remains a default-full fresh install with exactly three
  canonical component receipts. Only an explicitly authorized disposable hosted Mac
  may install. Existing product paths/receipts cause refusal; no receipt forgetting.
- Parse the measured `install-location` key, normalizing its volume-relative value.
  Missing/wrong metadata and a `location`-only replacement must fail. Retain raw
  native plists/file lists as provenance-bearing fixtures; do not invent fallbacks.
- Receipt ownership covers every staged/installed regular file and symlink beneath
  its named component, including resources/signatures. Accept measured directory
  entries; reject omitted leaves, foreign/absolute/traversal/malformed/unknown paths.
  Full content and symlink-target equality remains an independent requirement.
- Same-job good/bad fixtures must expose omissions while filesystem trees match,
  and detect an ownership-bypass mutant for that specific reason. Fault injection
  against the actual workflow conditions must prove failed/skipped liveness schedules
  neither installation nor PKG upload; installation failure blocks PKG upload while
  retaining diagnostics from the started installation. A job's red status is insufficient.
- The loose macOS bundle ZIP has its existing independent build/both-slice/staging
  gate (and native icon checks where applicable). It is not a PKG receipt and need
  not be suppressed by a receipt-only failure. CI evidence artifacts are not a
  published release; release/signing policy is unchanged.
- Native reports record exact source/run, OS/architecture, package digest, raw
  installer/pkgutil output and measured choice XML. Selected-component and actual
  two-product co-installation need separate selection-aware, fresh-VM evidence; an
  empty sibling snapshot never establishes them. GUI/DAW results remain separate.
