# CI_CD.md

## Chorus production preparation

The ADR-0082 clock correction adds a fixed reference patch to the
actual-candidate parked comparison. The original binary32-clock comparison
still runs against the original approved source using a test-only
reverse projection of the tracked clock patch. Both comparisons fail
if their specific reference cannot be built or applied.

The owner-approved [ADR-0080](../architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md)
restores the standard platform payload and installer producer contract below.
The production receipt, signing, staging and release checks remain binding;
their final-head results are not inferred from the research branch. The
`source-lint` job runs `scripts/run-chorus-parked-gate.sh`: the parked-Chorus
output/state comparison against the approved source, including mutation and
work-counter controls. The gate requires Git 2.45 or newer and fails early on
older versions, which cannot reliably disable promisor-remote lazy fetching.
The gate first verifies the pinned commit and both
source blobs locally without a fetch. If they are unavailable, it fetches the
commit from the canonical upstream, then tries the retained archive ref if
necessary; it never assumes `origin` is upstream or accepts a different tip as
the oracle. It fails closed if the exact commit or blobs remain unavailable.
Retain `archive/chorus-production-pre-parked-df4bcb8` as the durable fallback
after squash/rebase merge and topic-branch deletion. Same-job isolated Git
fixtures cover local, fork, fallback and incorrect-reference paths; the job also
tests evidence publication and missing CPU utilities. See the
[reproduction record](../../worklogs/chorus-production-parked/README.md).
Only the owner may perform the eventual merge; no release or tag is authorized.

**JUCE 9.0.7 integration:** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) is merged on main under [ADR-0084](../architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md). Remaining compatibility, native/Level-5 and release acceptance remain separate. Earlier results retain their original version scope.

## Linux runner rollout correction (PR #231, 2026-11-08 UTC)

Only `linux` and `tsan` select `ubuntu-24.04` after both failed on Ubuntu 26.04
and their targeted retries also failed. TSan's Ubuntu 24.04 container, pinned
Clang/lld 22, ABI ceilings, CPU flags and validation bodies are unchanged.
[Accepted ADR-0073](../architecture/design-decisions/ADR-0073-linux-ci-environments.md)
records the options, cleared review gate and measured evidence. The corrected
Linux and TSan jobs passed on PR #231's final head and after merge at
`130bb7e87f1b7757236a3bae5e587915908042bf` ([post-merge CI run](https://github.com/skyRolly/Anamorph/actions/runs/42498827779)).
Earlier dated runner observations below remain historical.

The Linux `fuzz` job now runs `tests/fuzz_isolation_tests.py` on its just-built
libFuzzer/ASan/UBSan target before the unchanged fixed-seed 90-second campaign.
It checks per-input filesystem teardown separately from JUCE global shutdown,
which the harness still deliberately avoids. Actual READY/CLEAN callback IDs and
post-cleanup acknowledgements replace the old exact `-runs=2` assumption; all
callbacks until exit are verified, with at least two required. Same-invocation
protocol corruption controls precede the real process controls. Cleanup refusal
remains a classified fail-closed harness abort. Lifecycle failures block the job;
detector options/corpus/budget are preserved. TESTING §Fuzz filesystem lifecycle
defines the controls and limits; this is not cross-platform fuzz execution.

The Linux/macOS `run-tests.sh` path and the Windows State step run
`tests/state_isolation_tests.py --full-suite` against the actual State executable,
including the unchanged State suite; the DSP suite still runs separately. The controls exercise distinct concurrent
test-owned roots, the real preset writer/loader, failed setup, replacement-root
cleanup and termination. Individual direct State probes also initialise the
test-only profile before constructing processors. The current workflow run is the
source of execution results; this is not native DAW or release acceptance.
The controller also requires the post-readiness EOF failure/cleanup, repeated
same-processor preset load and omitted-return control, read-only production-path
witness (independent CSIDL_APPDATA comparison on Windows), protected-tree snapshot (refusing protected symbolic-link/reparse redirects, with
disposable target-change/refusal controls in that same invocation),
and pre-construction overlap/override-bypass rejection. See TESTING §State-suite
filesystem isolation for exact exit codes and limits; fake-HOME sentinels alone
do not witness the Windows production directory. Full controls run on native
Intel, arm64 and Rosetta macOS as well as Linux/Windows. Direct sanitizer/TSan
binary launches install the fixture but do not run the Python controls.

The [JUCE 9.0.5 review packet](../../worklogs/JUCE905_UPGRADE_REVIEW.md) separates source-bound automated
validation from human evidence. Level-5 listening and native/manual acceptance are now **PASS —
owner-attested for 9.0.5**, recorded 2026-11-04 (Asia/Shanghai); exact tested payload/environment
fields were not supplied. The [reconciliation record](../../worklogs/juce905-review/acceptance-reconciliation.json)
identifies prior tested heads, while [PR checks](https://github.com/skyRolly/Anamorph/pull/213)
identify corrected-head CI. PR #213 merged as `18a51df773d8701004fe86e85df820fdf6949f2d`; ADR-0071 remains Accepted. No release is authorized. Post-merge CI links are in the review packet.

## Native editor key probes

The Linux validation job runs the Return and keypad Enter
fixture through `scripts/run-x11-key-probe.py`. The launcher owns Xvfb and
temporary preset storage. The test checks the Unix connection's peer
before it sends input. The same blocking step runs the queued physical-confirmation
matrix and requires exactly one save for each physical key pair. Linux customer
artifact upload requires this step to pass. Debug-symbol retention and existing
pluginval-only failure handling continue to use their independent conditions. The split-repeat
and stale-repeat replays use the same launcher and its isolated config, data
and test preset roots.

The macOS Apple Silicon and native Intel State test steps run the
Darwin Save Preset probe on test-owned AppKit peers. The probe checks the
native callback path and the edited preset's bytes in isolated storage.
In each job the same step runs `python3 scripts/run-darwin-key-probe.py --self-test`
before launching the replay. A zero exit requires [one complete AppKit result](TESTING.md#editor-return-and-keypad-enter).
The Apple Silicon step reads the temporary log back to the console. Only
native Intel requests an AppKit trace and retains the replay artifact.
Both jobs report controlled replay results separately from physical key
input in a named AU or VST3 host.

The Windows Release build writes `build/windows-state-build.json`
with the source revision and the State executable SHA-256. The custody
driver verifies the executable against that receipt before identifying
its built revision. An invocation without a receipt records the
invocation checkout separately and leaves the built revision unset.

The driver runs the existing-hook and known JUCE pump cases in separate
owned processes for each physical Return identity. Unproved native
input cleanup exits with code 76. An incomplete positive case or an
unaccepted comparison stops further launches in that session. The Windows
customer bundle and installer uploads both require a successful native
custody step. Partial evidence remains eligible for upload after a
failed case, and debug-symbol retention keeps its own conditions.

The separate constructed-message replay verifies its own stdout in the
Windows self-test step. The checker starts the selected State executable
with the fixed replay selector only. The ordinary State suite still runs
through filesystem isolation. The native exit, including a focus failure (77),
takes precedence. The same-job launch fixture requires the exact replay
result and rejects a successful custody line in its place. This check does
not consume or replace the native custody evidence.

The Windows custody omission workflow runs on every push to
`fix/save-preset-held-return`, without a changed-path filter. Each
comparison still requires its reached native premise and intended
assertion with cleanup complete. Controlled replay and physical
keyboard acceptance in a named host retain separate evidence.
[Windows custody omission workflow](../../.github/workflows/windows-save-custody-controls.yml)

The separate `macos-juce-preparation` job verifies the Darwin effective
source and its configure-time tool cache. It covers native FetchContent,
the explicit clean local checkout, ordinary and optimized Python driver
execution, retained-tree corruption, migration, rollback, and reapplication.
The driver matches CMake's canonical Custom juceaide import to the exact
executable it hashes. The job restores a separate optional ccache lineage
and passes its compiler launcher to the initial configuration and both
migration routes. It uses the native compiler directly when ccache is unavailable.

The Linux shipping job verifies its existing configured `Custom` juceaide
import, containing tools directory, and exact executable hash immediately
after configuration. The readback reuses that configure's helper build.

## Restore callback positive popup control

The Linux shipping job reuses its state binary and existing Xvfb installation to
run `--gui-restore-lifetime-probe popup-live`. This blocking positive control
ensures NR-025's lifetime guards preserve a surviving editor's production popup.
Both destruction paths, the surviving timer, restoration and reopen/stale-copy
controls run in the ordinary cross-platform suite and existing sanitizer jobs.
No sanitizer options, timeout budgets, detector rules or dependency pins change.
Virtual-display execution does not establish manual native GUI acceptance.

## Native evidence tool portability

`native-evidence-smoke` builds the existing opt-in Bench and test targets with
Ninja on Linux Clang22, native macOS AppleClang and Windows MSVC. It exercises
actual original/current compile/link overlays, raw-result controls and short
reader models. All output is synthetic, with performance/manual acceptance
unset; there is no timing threshold. Parser/negative controls also run in
`source-lint`. Started-step complete/partial logs survive via bounded `always()`
uploads where the runner remains available; hard runner loss can still prevent
retention. The sanitizer/pluginval requirements and their budgets are unchanged.
Linux tool smoke additionally compiles an ASan fault variant and the invalid
owner-scope control, requiring joined readers before storage destruction. These
derived test flags never alter shipping or measured binaries; their logs/hashes
are retained and temporary binaries excluded from the artifact.
The common step analyzes and packs the combined evidence directory. This reaches
the Linux control's nested temporary source links; excluded overlays are pruned,
retained symlinks remain rejected, and archive creation must succeed. Analysis
must match the original collection summary before writing derived metrics.
See [native package](../../worklogs/NATIVE_VALIDATION_PACKAGE.md). This is
nonshipping tool portability, not representative native hardware/host evidence.

## ADR-0070 scope protocol gates

`source-lint` runs `python3 scripts/check-scope-snapshots.py --self-test`: immutable
original-source old/fixed schedules and protocol-weakening liveness, compiled in
temporary storage. The normal state suite includes State 150–151; `tsan` also runs
`--scope-snapshot-probe` five times after its existing seeded race canary. No TSan
suppression or detector semantics are changed. Existing native matrix, RTSan,
allocation guard, leaf effects, 1 MB stack and strictness-10 pluginval gates remain.

The scope ring now occupies 262152 bytes on the local x86-64 toolchain. State tests
therefore construct their test-owned processors through scoped heap fixtures,
retaining the old assertions/callbacks and lexical destruction order; the former
823352-byte optimized main frame plus a 273832-byte registry-test frame exceeded
1 MB after the inline ring grew. The repaired full suite passes that same limit.
Native Windows on the first implementation head exposed the DSP counterpart:
output stopped before Test52’s first banner, with no failed DSP assertion. That
test has seven inline engines across sibling scopes (at least 7 × 256 KiB of
scope storage alone); MSVC’s SARIF estimates a 1,628,304-byte frame (C6262 at original line5031);
this is an analyzer estimate, not a measured runtime frame.
The DSP suite now uses the same scoped heap pattern for its 61 legacy test-owned
engine locals, preserving all 554 prior check expressions and guard scopes.
Local DSP945/0 passes the original 1 MB limit; a fresh native Windows full-suite
result is required before closing this introduced portability failure.
Earlier stack sizes/analyzer dispositions below describe their original source
revisions and are not new measurements. Native MSVC analysis still has to run.

## Customer release-note content gate (2026-10-30)

Build `source-lint` runs `check-release-notes.py --self-test` before the actual content check.
The checker uses the current CMake version and existing awk extractor; its negative controls
detect the former internal 0.10.0 draft-readiness paragraph without inspecting historical
entries as current release notes. Release's existing reusable Build dependency makes this a
gate for both new drafts and the authorized recreated 0.10.0 candidate. Release metadata,
extractor, required native jobs, caller permissions and manual-publication boundary are unchanged.
Draft creation now explicitly sets `--target "${GITHUB_SHA}"`, matching its manifest source
instead of retaining mutable `main`. The routing check executes the actual creation body with
a Bash function that records `gh` arguments. The fixture uses only builtins and an
isolated `PATH` so an unexecutable temporary file cannot redirect the test to
an installed CLI. It verifies one invocation, the immutable target, `--draft`,
`--verify-tag`, title, notes path and all 11 asset arguments.

## Release reusable-workflow permission contract (2026-10-30)

The Release `build` caller grants `contents: read` and `actions: read` to the reusable Build
workflow. GitHub checks all nested job permission requests before evaluating job conditions;
the optional macOS artifact review jobs therefore require the caller's Actions read grant even
when a normal release skips them. No review input or new job is enabled by this permission fix.
The draft-release job retains its independent contents-write scope and draft-only behavior.
`scripts/test-workflow-routing.py` checks the actual caller against every nested job, with
missing-grant and disabled-write-request negative controls. See the 0.10.0 readiness worklog
for the original startup failure and recovery provenance.

The routing checker verifies the Release dependencies and models the jobs' implicit success
conditions. The reusable Build waits for metadata validation and draft creation waits for
both validation and Build. Modeled failure, cancellation, and skip outcomes withhold dependent
jobs. The checker rejects local controls that remove the validation-to-Build or Build-to-draft
dependency.

Continuous integration / delivery. Source of truth: `.github/workflows/build.yml`
(build + validate), `.github/workflows/release.yml` (tag-triggered release pipeline
skeleton, RH-PR-8) and the security-scanning workflows listed in
[Security scanning](#security-scanning).

The `linux` and `merge-check` Configure steps first run `python3 tests/juce_cache_tests.py`.
These dependency-boundary probes check fresh/reused caches, refusal of cached 9.0.2 and 9.0.3 pins,
the two-field reset, partial resets, retained custom overrides and intentional local checkouts.
They use the real top-level CMake file and a local stand-in; they download and compile no JUCE.


## Normal validation restored (2026-10-25)

The temporary source-publication router and deliberate pending marker are retired.
Build push, PR and manual events use the normal deduplication conditions. Release
rehearsals reuse the full Build workflow at the caller commit, including on review
branches; reusable calls inherit the caller's event/ref. No publication-only branch exception or
reusable invocation contract remains. `scripts/test-workflow-routing.py` reads the production
Build/Release files and checks the review-branch dispatch collision, tags, main,
unrelated branches and fork PRs. Rehearsals retain the non-publishing release guard.

C++ CodeQL again runs `scripts/setup-linux.sh` before its unchanged manual target
build, extraction, queries and SARIF upload. The ordinary source checks remain
independent of native installation evidence. Existing project runtime, sanitizer,
compatibility and bounded fuzz gates run under their original event conditions.
Kernel/security settings are never changed: an unsuitable sanitizer or installer
isolation capability must fail with its precise missing prerequisite. The Accepted
ADRs, artifact gates and separate manual/GUI/DAW backlog remain in force. Earlier
publication-only evidence remains historical and does not certify these new runs.

## Icon resource checks

Icon validation (ADR-0062) uses `scripts/check-icons.py` with its `--self-test` in the same
job before each use. The self-test includes 49 matching-platform good/bad native fixtures
(only native API/utility boundaries are stubbed). `source-lint` also runs the eight actual-shell
preflight regressions in `scripts/test-icon-preflight.py`. `source-lint` and `merge-check`
verify the two vendored B0 hashes and CMake bindings;
`linux` checks native ELF outputs and absence of stale generated ICO/ICNS. Windows enumerates
actual EXE and VST3 PE icon groups through Windows resource APIs, checks generated ICO and
VST3 sidecars, and repeats against staged outputs. Both macOS jobs inspect their built
bundles/plists/ICNS using native plutil, iconutil and sips, then render the real application
bundle through AppKit (`NSWorkspace.icon(forFile:)`) at 16–512 points at 1x/2x. A build without
Standalone uses a disposable application fixture with the generated icon. Strict container
checks reject PNG in icp4/icp5/icp6 and require complete native coverage; RGB/alpha error and
silhouette checks compare against the optical/large approved inputs.
The pixel reference is an independent application fixture built from those inputs; both it
and the candidate pass through IconServices so macOS 26 styling is compared consistently.
Native render artifacts retain the reference ICNS as well as both PNG matrices. Both jobs run
`scripts/test-macos-icons.py`: real iconutil output is a positive control, the old encoding
is structurally rejected even when its PNG decodes, and its native render is measured as a
negative control (an OS that cannot reproduce it emits a warning), and a valid icon with
different artwork must fail the pixel gate. The universal job repeats
the native checker against signed staging. Reports, render PNGs and containers are retained in the
`Anamorph-Windows-icon-validation` and `Anamorph-macOS-icon-validation` artifacts.
These checks add no runtime dependency, installer customization, signing-policy change or
Launchpad/Finder/Dock/Explorer/DAW display claim. Staged macOS render evidence has its own
artifact; the Intel job retains its generated-icon fixture and native regressions separately.
See [the integration record](../../worklogs/NATIVE_ICON_INTEGRATION_ROUND1.md).

The Windows job runs `scripts/find-windows-vst3.ps1 -SelfTest` before pluginval/staging.
Both consumers use its shared selector for an actual `Contents/x86_64-win/Anamorph.vst3`
module, rather than counting JUCE's configure-time `desktop.ini`-only directories. The
self-test reproduces four configuration shells, accepts one built bundle (including the
Windows System attribute), and refuses zero or multiple built modules. Validation strictness,
pass counts and the existing PE/PDB staging checks remain unchanged. The shared
VST3 search and Standalone staging search must finish before public copying begins.
Selection, copying and staging checkpoints use literal paths.

## Triggers

`build.yml`: `push` to any branch (`"**"`), `pull_request`, `workflow_dispatch`, and
`workflow_call` (so `release.yml` can reuse the whole matrix — tag pushes do NOT trigger
`build.yml` directly, the `branches` filter excludes tag events). Permissions:
`contents: read`. Evidence [Verified]: build.yml (`on:` block).

**Concurrency.** One in-flight run per ref: `concurrency.group` is
`${{ github.workflow }}-${{ github.ref }}`, and `cancel-in-progress` is guarded on the ref
(`!startsWith(github.ref, 'refs/tags/')`) rather than set to a bare `true`. Three pushes in ten
minutes previously left three full matrices racing; now the older ones are cancelled — **except on
a tag**, where a release build must never be cancelled by an unrelated push, so tag refs queue.

**On the normal route, same-repo pull requests run `merge-check` and nothing else.** The build and lint jobs carry
`if: github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name != github.repository`.
`push: ["**"]` already builds the SHA, so the `pull_request` event was a duplicate 3-OS matrix per
commit for as long as a PR stayed open. **Fork** PRs are not covered by the push trigger (the push
happens in the fork), so they still run the full matrix — the only case that trigger uniquely serves.

The push build and the PR build are **not the same tree**, and that is what `merge-check` exists
for. `push` builds the branch **tip**; `pull_request` builds `refs/pull/N/merge`, the tip merged
with the base as it stands. A PR green on its own tip can be broken once the base moves under it,
and while every job was skipped that tree was never compiled until the merge landed. `merge-check`
carries the exact complement of the guard — same-repo PRs only — checks out the merge commit,
builds it and runs both self-test suites. It deliberately stops there: packaging, pluginval and the
other two platforms validate properties of the tip that the push build already gated, so re-running
them would restore the duplicate matrix the guard removed. It produces no artifacts.

Two further consequences: the guarded jobs report as **skipped** in a same-repo PR's checks list
(they can still be required checks if the branch protection accepts a skipped conclusion, and
`merge-check` is the one that actually runs there, so it is the one to require if only one can be);
and inside a reusable workflow `github.event_name` is the **caller's** event — `release.yml` fires
only on a tag `push` and `workflow_dispatch`, so the guard is true there and every guarded job runs
while `merge-check` is skipped, which is correct: a tag has no merge result. **Adding a
`pull_request:` trigger to `release.yml` would break that**; no job here gates on another job's
output, so the failure mode is a missing check rather than a green run that built nothing.
Evidence [Verified]: `.github/workflows/build.yml` (`concurrency:` block; each job's `if:`).

## pluginval release acquisition

The ordinary Linux/macOS shell and Windows PowerShell wrappers both call
`scripts/acquire-pluginval.py` and consume `scripts/pluginval-release.json`. This locks the
already used official release and content without changing strictness, modes, pass counts,
seed, timeouts, verdicts, retry policy, bundle selection or workflow event routing. Python's
standard library handles bounded HTTPS acquisition, pre-extraction digest/inventory checks,
private staging and full cached-tree verification (including all macOS bundle resources).
Each invocation proves archive-check liveness with a seeded wrong digest before preparation.
Concurrent first acquisition may prepare two private stages; the losing publisher reuses the
winner only after the same archive/inventory/full-tree checks as ordinary cache reuse. The
existing offline suite forces this race and rejects invalid winners and other publication errors.

The existing `source-lint` job runs `scripts/test-pluginval-acquisition.py`; the existing Windows
job runs it with `--require-powershell` immediately after checkout. Local preflight includes it.
These use inert fixtures and invocation boundaries, not product applications or downloaded
executables. An unavailable local PowerShell is an explicit skip, not Windows CI evidence.
Detailed refusal/recovery behavior is in TESTING's pluginval section; the manually reviewed
upgrade procedure and provenance limits are in `DEPENDENCY_POLICY.md`.

Consumer inventory: `build.yml`'s ordinary Linux, Windows, macOS and native Intel macOS gates use
these wrappers. The other current workflows (`rosetta-scope.yml`, `release.yml`, `codeql.yml`,
`msvc.yml`, `dependency-review.yml`) contain no direct release-download acquisition to migrate;
reusable Build calls reach the same ordinary wrappers. Historical reports and any source-built
validation evidence retain their original provenance and are not rewritten as locked downloads.

## Windows DSP dump validation

NR-011 adds a separate `--transitions` instrument mode and
`check-dsp-dump.py ab --suite transitions` comparison after the original A/B gate.
Five deterministic transition records carry audio hash, final engine latency and
before/after-block engine-latency trace hash. Invalid records fail INFRASTRUCTURE;
audio differences fail NUMERICAL; final/trace latency differences fail
TRANSITION_LATENCY. The existing A/B executables, toolset/flag liveness and
same-machine scope are reused. Optional C compares both suites informationally.
Raw `d-transitions-*.txt` and separate `dsp-dump-transitions-*.json` are retained
by the existing artifact patterns, including on failure. No legacy 32-row/JSON
schema or warning-only legacy latency rule is changed.

The instrument always runs its five transition repeatability/inert/sample/latency
controls, silently on the legacy path. Existing GCC/macOS dump self-check callers
therefore exercise them too. The parser's same-job inert self-test includes the
new fixture, malformed/mixed suites and a metadata-bypass mutant before use.

`windows-avx2-ab` invokes `scripts/check-dsp-dump.py ab` on the raw A/B output from
the existing `tests/dsp_dump.cpp` instrument. The helper's `--self-test` runs in
that same Windows job before builds/comparison, and in `source-lint` and local
preflight. It executes the public CLI with inert text, including a last-write-wins
duplicate mutant and evidence-output alias regressions; it builds and executes no
product. Local PowerShell execution is parser/invocation evidence, not native
Windows evidence.

For A and B the Windows job checks the recorded Release x64 compiler commands
for the dump target and matches their objects to its link inputs and output.
A must have no ISA override. B must use `/arch:AVX2`. Neither may override the
default floating-point mode. Missing or ambiguous evidence, opaque response
files or ambient driver overrides stop the comparison. `dsp-dump-flags.json`
records the selected command evidence and binary hashes. Each required run
checks its executable against that receipt. This check does not inspect emitted
instructions.

Before each dump, `Run-Dump` in `windows-avx2-ab` runs that executable's
`--self-check` for the selected suite. It requires exit zero, empty stderr
and exactly one complete stdout line matching the steady (32 scenarios)
or transition (5 scenarios) success message. PowerShell logs both streams
separately from the function's status. Missing or invalid completion stops
the affected dump before comparison. It blocks A/B as infrastructure and
only warns for C. The process controls exercise this check in the same
job before the real builds.

Both required checker processes must start and finish. Each invocation uses
fresh paths. Before emitting a verdict, the Windows step reparses both raw
dumps and verifies the schema, typed records, source lines, statuses,
differences and classification against the input bytes and completed exit. Missing or inconsistent evidence fails as infrastructure. An
informational C failure preserves the completed A/B result.

Complete records must cover exactly the current 32 scenario identities, once
each, with a 16-hex hash and nonnegative C++-int latency. Unknown, missing,
duplicate and malformed records fail as **INFRASTRUCTURE**, before comparison.
Only validated hash differences block as **NUMERICAL**, preserving ADR-0032's
same-machine baseline-versus-shipped contract. An IDENTICAL result describes
hashes only. Latency equality/differences are separate JSON/summary metadata;
differences name the scenario and both values and emit a **METADATA warning**.
The dependency-bump procedure still requires its own full latency review; this
Windows ISA gate is not general RH-F4 dependency-comparison automation.

`check-dsp-dump.py c` validates B/C before reporting informational hash and
latency results. Invalid/missing C data produces warnings, `NOT_COMPARED` and
no numeric comparison count. C build/run/checker/evidence failures cannot change
the completed A/B gate. The MSVC 14.30+ toolset requirement, routing and
timeouts are unchanged. The Windows A/B gate runs independently of the
[macOS cross-slice report](TESTING.md#macos-cross-slice-dsp-dump-report).

The always-attempted `Anamorph-Windows-dsp-dump-validation` evidence artifact
retains unmodified `d-*.txt`, `dsp-dump-ab.json`, optional `dsp-dump-c.json`, and
`dsp-dump-context.json` (source head, run/job, MSVC toolset and the target evidence filename).
Each comparison report records raw file SHA-256, validation status and, only for
valid inputs, records with hash/latency/source line. See TESTING's
[record contract and result schema](TESTING.md#validating-windows-ab-dsp-dump-records).
Before comparison or writing, both evidence paths are checked against both raw
inputs by resolved path and existing file identity, including hard links. Any
input alias refuses all evidence writes, including the report retry, with stdout
diagnostics only: infrastructure for A/B and warning-only for C. Same-job CLI
fixtures check unchanged raw bytes for both output options and detect a seeded
guard bypass that recreates both clobbers. Symlink fixtures explicitly warn if
the host cannot create them; canonical-path and hard-link controls remain required.

## pluginval strictness lives in one place

`ANAMORPH_PLUGINVAL_STRICTNESS` in `build.yml`'s `env:` block is the **single authority** for the
number. It replaced six literals spread across the three build jobs — six chances for a raise to
land in five of them — and the same rule now holds across the documents: `TESTING_POLICY.md` states
what the gate *requires*, this file states how it is *wired*, `RELEASE_POLICY.md`,
`DEPENDENCY_POLICY.md`, `COMPATIBILITY_MATRIX.md` and `RELEASE_COMPATIBILITY_CHECKLIST.md` state
that the gate must pass, and **none of them prints the value**. Read it from the workflow. The one
place a literal number still appears is `DEPENDENCY_POLICY.md`'s compliance log, where it records
the strictness a past bump was actually verified at — a fact about a run, not a requirement, and
correct to leave frozen.
Evidence [Verified]: `.github/workflows/build.yml` (`env:` block).

`release.yml`: `push` of an annotated bare-version `[0-9]+.[0-9]+.[0-9]+` tag (e.g. `0.9.9`, no prefix —
  ADR-0059; a prefixed tag matches no trigger and starts no release; the glob cannot refuse a leading zero,
  so `validate` is the authority: it asserts `check-docs.py`'s `RELEASE_TAG` grammar — no leading zero,
  which `check-docs.py --self-test` proves by running the step — and tag == CMake `project VERSION`), plus `workflow_dispatch`
as a no-release **rehearsal** (validate + full build only) from any ref, a tag included: `validate` takes the
release path only when `GITHUB_EVENT_NAME` is `push` *and* `GITHUB_REF` is a tag ref, so a rehearsal started
from a tag writes `is-release=false` and `draft-release` does not run (ADR-0059; the self-test runs the step with
each trigger's event and ref and evaluates `draft-release`'s `if:` on its outputs). Jobs: fail-closed metadata
validation (tag ⇄ `CMakeLists.txt` version ⇄ `CHANGELOG.md` section, annotated-tag check, and —
since the section is published verbatim as the release **notes body**, heading included — a check
that the heading carries an ISO release date, which rejects a bare undated heading as well as
`Unreleased`; the release *title* is set separately) →
`build.yml` via `workflow_call` (single build, identical gates and artifacts) → **draft**
GitHub Release (the validated `Anamorph-<OS>` staging trees archived as
`Anamorph-<version>-<OS>.zip` with the executable bits the artifact transport drops
restored and verified fail-closed, + the two installers (Windows Inno Setup exe, macOS
pkg; the Linux installer is `install.sh` inside the Linux zip), already version-named at
build time and moved unmodified after a fail-closed name/version check,
+ `Anamorph-<version>-UserManual.md` + `Anamorph-<version>-NOTICE.txt`
+ `Anamorph-<version>-THIRD_PARTY_LICENSES.md` + `Anamorph-<version>-SUPPORT.md`
+ `SHA256SUMS.txt` over all assets + `RELEASE_MANIFEST.txt` + the CHANGELOG section as notes; `contents: write` scoped to that one
job; publishing the draft stays a manual maintainer action per RELEASE_POLICY). No
third-party actions beyond `actions/checkout` / `actions/download-artifact` + the `gh` CLI
with the ephemeral `GITHUB_TOKEN`; no signing secrets exist in the repository.

**What `validate` actually runs against `CHANGELOG.md` (0.9.7 onward).** Not a `grep` alone: the
job runs the NOTES EXTRACTOR itself — `scripts/changelog-section.awk`, the same file the
`draft-release` notes step runs, so the check and the thing it checks are one implementation and
cannot drift — and requires the section to extract to something. A `## [x.y.z]` line that exists
only inside a fenced example satisfies a `grep` and extracts to nothing, and the job used to die on
the empty notes body after the whole 3-OS matrix had run; it now fails in seconds. The ISO-date test
then reads the FIRST LINE OF THE EXTRACTED SECTION rather than the file at large, so a dated heading
somewhere else cannot vouch for an undated real one. A `workflow_dispatch` rehearsal reports the
same two conditions as warnings against the `CMakeLists.txt` version, so a rehearsal stays green
while telling the maintainer what a real tag would reject. The Markdown subset that keeps a release
extractable — headings at column 0, no container markers, fences closed — is stated once in
`CHANGELOG_POLICY.md` §The structural grammar and gated on every push by `scripts/check-docs.py`
(the `docs` job); `release.yml` re-checks nothing that gate already covers.
Evidence [Verified]: release.yml (`validate` job), `scripts/changelog-section.awk`.

## Build matrix

Every push builds the full set of formats on all three desktop OSes — plus a **second macOS job
that ships nothing and exists only to execute on Intel silicon** — alongside nine non-packaging
jobs that guard classes the build matrix cannot see:

| Job | Runner | Builds | pluginval |
|---|---|---|---|
| **merge-check** | `ubuntu-latest` + **pinned `clang`** | VST3 + Standalone + tests, from `refs/pull/N/merge` — **same-repo PRs only**, no packaging, no artifacts | — |
| **docs** | `ubuntu-latest` | — (`scripts/check-docs.py --self-test` then the lint; the checkout fetches the full history, every branch and every tag, `fetch-depth: 0` and `fetch-tags: true`, because the `CHANGELOG.md` link check reads which versions were released from the git tags on the release line — the tags `origin/main` holds but those cut after `HEAD`, since a same-repo PR is checked at its tip — and requires an entry for each — `CHANGELOG_POLICY.md` rule 8) | — |
| **source-lint** | `ubuntu-latest` | — (each lint preceded by its own `--self-test`: `check-portability.py`, `check-realtime.py`, `check-dispatch.py`, `check-state-coverage.py`, then `check-citations.py --check`; plus `check-dsp-dump.py --self-test`, `test-pluginval-acquisition.py` and the two shell self-tests that need no lint of their own — `setup-llvm-apt.sh` and `run-pluginval.sh`) | — |
| **native-evidence-smoke** | `ubuntu-latest`, `macos-latest`, `windows-latest` | Existing opt-in Bench/DSP/state targets, Ninja Release; original/current overlays and parser controls | Complete/partial diagnostic logs only; synthetic, no cost threshold or native acceptance |
| **linux** | `ubuntu-24.04` + **pinned `clang`/`lld`** (Accepted ADR-0073) | **Clang: the shipped VST3 + Standalone (+ tests)**; also the portability canary, the first-party Clang warning gate, a `-fsyntax-only` compile of the two opt-in instruments, the **Windows-parity stack guard** (the state suite re-run under `ulimit -s 1024`, blocking — see below), the six blocking race probes, and the **XML boundary differential** (`tests/xml_boundary_differential.cpp`, ADR-0056 — compiled here like the two realtime canaries, Linux-only because it contains its parses in forked children on 1 MB `pthread` stacks) | VST3, **both modes ×3** (deterministic + randomise) — **blocking** |
| **sanitizers** | `ubuntu-latest` | Clang ASan+UBSan build, plus an unsanitized build for valgrind | — |
| **tsan** | `ubuntu-24.04`, `ubuntu:24.04` container (Accepted ADR-0073) | Clang ThreadSanitizer build of the state suite; the five cross-thread/scope probes ×5 and the suite once, behind a seeded-race canary (D-2 / ADR-0036/0070) | — |
| **windows** | `windows-latest` (MSVC, multi-config) | VST3 + Standalone (+ tests) | VST3, **both modes ×3** — **blocking** |
| **macos** | `macos-latest` (Apple Silicon) | universal VST3 + AU + Standalone (+ tests) | **VST3 and AU**, both modes ×3 each — **blocking** |
| **macos-intel** | `macos-15-intel` (**native Intel**) | thin x86_64 VST3 + AU (+ tests); Standalone off; **no packaging, no artifacts** | **VST3 and AU**, both modes ×3 each — **blocking** |
| **macos-crossslice** | `macos-latest` (Apple Silicon) | the twin-dump instrument for both universal slices (arm64 native + x86_64 under Rosetta); **no packaging, no artifacts; job-level `continue-on-error` — reporting-only by design** (a cross-architecture comparison is Class B, not a gate; ADR-0031 §Consequences) | — |
| **windows-avx2-ab** | `windows-latest` (MSVC) | two twin-dump builds — baseline vs `/arch:AVX2` — validated then compared hash-for-hash; **no packaging**; raw dump/JSON evidence artifact; **BLOCKING** on invalid A/B or differing scenario hashes, with NUMERICAL vs INFRASTRUCTURE labelled; latency is separate warning-only metadata, C stays informational | — |
| **linux-lto-tests** | `ubuntu-latest` + **floating `gcc:16`** (major pinned, patch not) | GCC `-flto`: both test targets only (Standalone off); **no packaging, no artifacts** | — (the suites against LTO codegen, the GCC warning gate, and the two instruments' liveness builds) |
| **realtime** | `ubuntu-latest` | Clang `-fsanitize=realtime`: the DSP suite only (Standalone off); **no packaging, no artifacts** | — (the audio path under RealtimeSanitizer, plus the leaf-layer `-Wfunction-effects` check) |
| **fuzz** | `ubuntu-latest` | Clang libFuzzer + ASan/UBSan: `AnamorphFuzzState` only (tests and Standalone off); **no packaging, findings uploaded on failure** | — (`setStateInformation` under libFuzzer) |

The default DSP, State and fuzz test builds use the same approved crossover
sources as the plugin, including the integrated H4 Dry recovery owner. The
Direct Build & Validate runs select independent production and LR4 diagnostic
variants for `sanitizers` and `fuzz`. Both variants retain their existing
detectors and test commands. Diagnostic artifacts and caches have a separate
`-lr4-diagnostic` suffix. Reusable Release calls select the production variant
for both jobs. The standard plugin, ordinary tests, RealtimeSanitizer and TSan
retain the production selection.

None of these jobs is in a `needs:` chain, in either direction. A prose defect, a
portability lint hit or a sanitizer finding fails the run without skipping a binary that is
otherwise fine, and a red build does not skip them.

**That is a statement about *this* workflow, and the release path is different.**
`release.yml` calls `build.yml` as a single `build:` job and its `draft-release` job is
`needs: [validate, build]`. The draft observes the called workflow's aggregate result.
Required release-tag jobs include the production `sanitizers` and `fuzz` variants,
`linux-lto-tests`, `realtime` and `windows-avx2-ab`. A failure in any required job
skips the draft release. Per-push artifacts remain independent. The one exception
is `macos-crossslice`, whose **job-level
`continue-on-error`** makes it reporting-only on every trigger, release tags included — the
deliberate ADR-0031 Class-B scoping, not a gap. That follows `RELEASE_POLICY.md` §Artifacts ("the existing
`build.yml` gates are reused unchanged") and is the intended behaviour; the absence of a `needs:`
edge above must not be read as release non-blocking.

`macos-crossslice` runs its own record controls before comparing the two flag pairs.
Each pair has a fresh build directory per architecture, a unique thin dump
executable, and successful self-check and dump commands. The reporter compares
hash and latency across all 32 unique scenario identities. It labels build,
execution or record failures **NO VERDICT** for the affected pair.
It writes each pair's summary and flushes the annotation before starting
the next pair. A cleanup error produces a separate warning and leaves
completed verdicts intact.

### What the non-packaging jobs are for

- **docs** — structural Markdown lint over the whole document set (table integrity, relative links,
  blockquote lazy continuation, unclosed fences, and the CHANGELOG entry-boundary rule the release
  notes extraction depends on). `--self-test` runs **first** and is the load-bearing half: a checker
  that has stopped matching anything is indistinguishable from a clean tree.
- **source-lint** — (a) the **JUCE SIMD overload hazard**: an explicit template argument on
  `juce::jmin/jmax/snapToZero` instantiates `dsp::SIMDRegister<T>`, which completes on Linux (where
  `size_t` IS `uint64_t`) and **fails to compile on macOS** (where it is not). The divergence is in
  the *typedef*, so no Linux compiler can see it — a lint is the only Linux-runnable guard, and
  the Clang gate would not catch it. The tree is clean of it; the job is a regression guard.
  (b) the **evidence-anchor gate**: `docs/` carries 184 `file.cpp:NNN` citations, and an edit above
  one silently re-aims it. See [Evidence anchors](#evidence-anchors).
  (c) the **static realtime lint** (`check-realtime.py`, ADR-0029): the bodies of audio-path
  functions are scanned for the `REALTIME_AUDIO_POLICY` forbidden list. Its scan root is **`src`**,
  not `src/dsp`, because the Policy's first named function,
  `AnamorphAudioProcessor::processBlock`, is not under `src/dsp`; module `reset`/`softReset` bodies
  are in scope for the same reason. It is the third realtime tier and the only one that reads code
  the DSP suite never executes — RTSan and the allocation guard are runtime tools, and the suite
  covers 93.4 % of lines / 79.9 % of branches in `src/dsp`.
  Function-scoped deliberately: `prepare()` is *required* to allocate, so a file-wide
  token scan would flag the eight legitimate `setSize` calls in `AnamorphEngine.cpp` and be switched
  off.
  **The scanned set is the audio thread's REACHABLE set, not a list of names** (2026-08-18). The
  Policy-named functions are the seeds; from each, every callee **defined in the same file** is
  scanned too, transitively. Before that, a helper was invisible purely because of what it was
  called — `AnamorphEngine::updateDerived()` (run at the bottom of a switch duck) and
  `VelvetNoise::updateWeights()` (run per block while the density glide moves) are audio-thread code
  that no version of a hand-maintained name list would have kept up with. 35 bodies became 61.
  `prepare`/`prepareToPlay`/`releaseResources` are never followed, which is how allocation stays
  legal where the Policy says it is legal. The forbidden set also gained the forms this codebase
  actually writes — `.assign`, `.insert`, `make_unique`, `make_shared` — which it had been missing:
  `.assign` is the allocation idiom of every DSP module and `make_unique` is how the engine
  allocates its oversamplers, so the likeliest regression was the one the lint could not see.
  (d) the **parameter-dispatch lint** (`check-dispatch.py`, ADR-0036 §30): every
  `setValueNotifyingHost` / `beginChangeGesture` / `endChangeGesture` / `replaceState` in `src/`
  must go through an `anamorph::param` wrapper, because the depth `flushDeferredCommands` reads is
  only as good as its coverage. The property is syntactic — those methods are non-virtual, so a
  call is spelled out or does not exist. It does **not** cover JUCE's own attachment write, which
  is bracketed at runtime by `AttachmentWitness` and regression-tested by State test 101 leg J.
  *(This entry was missing from this list until 2026-09-22; the lint has run in the job since it
  was added.)*
  (e) the **state-coverage lint** (`check-state-coverage.py`, round 54): every field of
  `EngineParameters` has a declared answer in each of `sameParameters`, `discreteDiffers`,
  `processingDiffers` and `copyContinuous`, and every DSP module of `AnamorphEngine` has one for
  each `ResetScope`. It exists for this repository's dominant recurring defect — an invariant held
  by a hand-maintained list that nothing compares to its subject — which produced round 4's
  `dimMode` duck and both of round 6's host-reset findings. It makes no judgement: it requires that
  one was made per member and holds the code to the declaration. Since round 8 it also requires the
  two SELECTION lists (`discreteDiffers`, `processingDiffers`) to attach the **same condition** to a
  field they both name — the narrowest rule that would have caught a measured defect, since R4
  guarded `dimMode` in one and left the other comparing it unconditionally and the lint stayed green
  for four rounds. A legitimate divergence is declared in `GUARD_DIVERGENCE` with a reason. It still
  does not claim the condition is *correct*; Test 58 is what catches a wrong one. Its blind spots are
  **scalar** engine state (`dryDelayWrite`, `pendingForced`), cleared by assignment rather than by a
  call and covered by State tests 57 and 118–120 instead; and **which** reset a module takes —
  `reset()` and `softReset()` both count, so swapping them between scopes passes (measured: the
  host-reset half of that swap fails State tests 118, 120 and 121; the re-prepare half is pinned
  by behaviour since ADR-0007's F13(2) amendment — `prepare()` keeps the published gain only at an
  unchanged rate with unchanged measurement inputs and flushes it otherwise, which State test 120
  (leg 2), State test 131 and Test 67 assert). A **partial** reset, `levels.resetLive()`, is deliberately not counted, so the
  full `levels.reset()` still cannot return to the host-reset path unseen; State test 122 pins the
  partial one.
  Each of the five runs its own `--self-test` **first**, in this job and ahead of the lint it
  verifies — the step immediately before, for the four that can be; for `check-citations.py` its own
  step ahead of the one that resolves the base revision and then compares, which is the job-and-order
  form `TESTING_POLICY.md` rule 4 requires. The same load-bearing move as `docs`. The
  portability self-test is not the same check as `--compile-canary` in `linux`: that one asks
  whether the pinned JUCE still *has* the hazard, this one whether the checker still *finds* it, and
  a green canary over a dead scanner reports a clean tree.
  (f) two **shell** self-tests with no lint of their own, here because their decision functions need
  nothing this job does not already have: `setup-llvm-apt.sh --self-test` (the toolchain's
  release-identity verifier, ADR-0033) and, since 2026-09-06, **`run-pluginval.sh --self-test`** —
  the release gate's own verdict, `classify_pass_exit`, which decides whether a non-zero pluginval
  exit is a **crash** or a **real validation failure** (§Reading a pluginval verdict, below). It
  belongs here rather than in the five jobs that validate for real: it needs no bundle, no
  pluginval, no display and no network, and those jobs could not prove it anyway — a *passing*
  pluginval step takes none of the classifier's branches. 22 cases, seconds.
- **linux (the Clang warning gate)** — `juce_recommended_warning_flags` picks its set by **compiler ID**, and Clang's is
  strictly larger than GCC's (`-Wshorten-64-to-32`, `-Wconditional-uninitialized`,
  `-Wsign-conversion`, `-Wcast-align`, `-Wshift-sign-overflow`,
  `-Wzero-as-null-pointer-constant`, `-Wimplicit-int-float-conversion`). Every one of those reached
  this project only from the macOS runner, minutes into a universal build — which is exactly how the
  four `-Wimplicit-int-float-conversion` sites below sat in the tree for months. The gate is
  **first-party warnings only** (`src/`, `tests/`), classified **structurally** by resolved path
  rather than by an anchored `grep` on one spelling the build system is free to change — this build
  emits **two** spellings of one header today (`src/dsp/ScopeBuffer.h` and
  `src/gui/../dsp/ScopeBuffer.h`), which the resolver folds into one key and a text match would not.
  `check-clang-warnings.py --self-test` proves the classifier **and the baseline comparison** are
  live before their silence is trusted.
  `-Werror` is not used and cannot be: JUCE's module sources compile into our targets, so a blanket
  `-Werror` would gate on a dependency's warnings and be switched off at the first JUCE bump.
  It is a **no-new-warnings** gate — see [The Clang warning baseline](#the-clang-warning-baseline).
  The job builds `Anamorph_VST3` as well as the suites because the plugin is the **only** target that
  links `juce_recommended_lto_flags` — a defect the optimiser acts on only at `-flto` is invisible to
  every non-LTO artefact in this pipeline, and LTO is what users install. Linux+Clang uses **lld**
  (`AnamorphHardening`, probed with `check_linker_flag`): GNU ld scans a static archive once, while
  Clang's LTO codegen runs after that scan and then needs members it passed over. The shipped
  Linux build uses Clang and lld (ADR-0073). The separate GCC compatibility
  job does not exercise that link.
- **sanitizers** — ASan + UBSan over both suites, then **valgrind memcheck** over both suites from a
  separate *unsanitized* Release build. The point is to catch **on Linux** defects that only
  *manifest* elsewhere: Linux hands back zero-filled pages and macOS does not, so an uninitialised
  read of DSP state is benign here and arbitrary there. MemorySanitizer is deliberately not used —
  it needs every dependency including JUCE instrumented, and an uninstrumented one produces false
  positives rather than silence; memcheck answers the same question with no rebuild. The UBSan list
  is `undefined` plus `vptr` (C++ only — Clang 21 dropped it from the group, ADR-0028) plus five
  groups outside `undefined`, added 2026-08-18 after a census run showed both suites execute ZERO
  diagnostics under them: `float-divide-by-zero`, `implicit-conversion`, `unsigned-shift-base`,
  `local-bounds` (trap-based — a hit can die by SIGILL with no diagnostic text), `nullability`. The
  **`implicit-conversion` carries one scoped exemption** (`scripts/ubsan-ignorelist.txt`,
  2026-08-21): the editor-lifetime test made the constructor shape text, which reaches vendored
  HarfBuzz inside JUCE, where `hb-face.cc` assigns `-1` to an `unsigned` as its documented
  "not computed yet" sentinel. UBSan is right that it narrows; it is not a defect and it is not
  this project's code. The ignorelist is a clang `[implicit-conversion]` section over `*juce-src/*`
  — **one sub-check, one tree**: every other sanitizer still instruments the vendored code in full,
  and no first-party path can match. Verified in both directions on clang-22, since an ignorelist
  that silenced everything would look identical to one that works: with a narrowing conversion
  seeded into a `juce-src` path AND into `src/PluginProcessor.cpp`, the vendored one goes quiet and
  the first-party one still fails the run. The alternatives were dropping `implicit-conversion`
  outright (weakens every TU, first-party included) or not constructing the editor under sanitizers
  (removes the coverage that test exists for). The
  **`float-divide-by-zero` carries a second, smaller exemption** (round 30, 2026-09-16): a
  `[float-divide-by-zero]` section over `*juce_Slider.cpp` — one sub-check, one FILE rather than a
  tree — for JUCE's own
  `(normRange.end - normRange.start) / sliderRegionSize` at juce_Slider.cpp:929, where
  `sliderRegionSize` is 0 for every rotary slider and the `+inf` that follows is the branch JUCE
  intends. It is reached whenever the velocity-swap modifier is held during a knob drag, which State
  test 106 was the first thing here ever to do. See the file's own header and ADR-0053 for the
  mechanism, and the ccache note under **The compiler cache** for why its first push had no effect.
  The
  full `integer` group is **deliberately absent**: its `unsigned-integer-overflow` half flags legal,
  intentional wraparound (JUCE string hash, `Random` LCG, tick arithmetic, libstdc++'s mersenne
  twister — all census-measured) and would fail the job under `halt_on_error=1` on correct
  third-party code. `ASAN_OPTIONS` adds `check_initialization_order=1:strict_init_order=1:`
  `strict_string_checks=1` (measured clean on both suites). valgrind runs
  **both** suites because the read that would matter runs through the real wrapper `processBlock`,
  which only `AnamorphStateTests` drives (`testWrapperProcessBlockAudioPath` — before 2026-08-18 no
  test in that suite called `processBlock` and this sentence was aspirational; the workflow comment
  says so too). `--error-exitcode=1` makes a finding fail the job (not
  valgrind's default). **`detect_leaks=1` — LeakSanitizer is a gate here now.** The old
  justification for `0` (JUCE singleton teardown reports) was retested 2026-08-18 and no longer
  held: both suites already ran leak-clean, so the flag was suppressing a detector that had nothing
  to suppress. It was flipped in the same cycle. The consequence is the point of the change — a leak
  introduced in an audio-plugin process is a leak in a host that stays open for hours — so a report
  here is to be **investigated**, never answered by setting it back to `0`. (The `fuzz` job is the
  one place that still runs with `detect_leaks=0`, for a specific and documented reason: see below.)
  The valgrind step sets **`ANAMORPH_TESTS_NO_FTZ=1`**, which relaxes exactly one assertion and only
  under this tool. `juce::ScopedNoDenormals` sets the CPU's FTZ/DAZ bits so a denormal result is
  flushed to zero *in hardware*; valgrind emulates floating point and does not honour those bits, so
  denormals survive into the output and "engine output free of NaN/Inf/denormals" fails on a build
  that is correct on every real CPU. Measured, not assumed: on that same run memcheck reports **zero
  errors** — the tool finds no defect and the test fails anyway. NaN and Inf stay failures; only the
  denormal half is relaxed, only in this step, and every native job asserts the full check, so the
  `DSP_POLICY` invariant is still gated on every push on every platform. Do not set the variable
  anywhere else. (Pointing valgrind at the state suite alone was the alternative and was rejected:
  that suite passes under memcheck untouched, but it would leave the DSP suite with no
  uninitialised-read detector at all.)
- **realtime** — the DSP suite built with **`-fsanitize=realtime`** and run (added 2026-08-18,
  ADR-0029). It is the first mechanical detector for `REALTIME_AUDIO_POLICY`, the repository's
  Priority-1 policy, which was previously enforced only by review and a hand-written audit: ASan,
  UBSan and valgrind all treat a `malloc` added to `AnamorphEngine::process` as a perfectly correct
  allocation, and RTSan is the only tool here that asks *where* it happened. It needs **its own job**
  by driver restriction — clang rejects `-fsanitize=realtime` alongside `address`, `undefined`, this
  pipeline's `address,undefined,vptr` set, or `thread`. The job sets **no `RTSAN_OPTIONS`** and that
  is load-bearing: RTSan halts on the first violation by default, and `halt_on_error=false` makes the
  process print its reports and still exit 0. A **liveness canary** (`tests/realtime_canary.cpp`)
  compiles and runs first and the step fails unless it aborts *with* a sanitizer report — the same
  prove-it-can-fail discipline as the seven lints' `--self-test`s.
  The job also runs **`-Werror=function-effects` over the JUCE-free leaf layer**
  (`tests/realtime_effects.cpp`, `-fsyntax-only`, seconds): a driver function annotated
  `ANAMORPH_NONBLOCKING` calls `MidSide`, `LR4Xover`, `ScopeBuffer`, `CorrelationMeter` and
  `LevelMeters` exactly as the audio path does, so the compiler proves those bodies effect-clean
  *before* any test runs them. That scope is the whole point and is measured, not assumed: over the
  leaf layer the flag emits **0** diagnostics and still fires precisely (the seeded
  `ANAMORPH_EFFECTS_CANARY` call to an allocating helper fails the step by name — *not* a call to
  `applyWidth`, which this page named until 2026-08-19: its definition is visible in that TU, so
  Clang infers its effects and the driver's own call to it is clean), while over `AnamorphEngine.cpp` it emits **52**
  from JUCE calls whose definitions the TU cannot see — JUCE carries no annotations of its own
  (measured at 9.0.1; absence of annotations re-verified at the 9.0.2–9.0.4 pins, ADR-0054/0060/0061).
  So the flag is enabled exactly where it is signal and stays off where it is noise; ADR-0029 §3
  records both measurements and the boundary between them.
  That TU is compiled **twice**, and the second compile is this gate's liveness proof: a clean
  compile is its whole output, and an unrecognised `-Werror=<name>` is only a *warning* to Clang, so
  a renamed or dropped `function-effects` would leave the step exiting 0 while checking nothing
  (measured on Clang 22.1.8 — with the option misspelled, a TU carrying a real violation compiles
  with status 0). The second compile adds `-DANAMORPH_EFFECTS_CANARY`, which seeds an allocating
  non-annotated helper and a call to it into the same file, and the step fails unless that compile
  fails *with* a `-Wfunction-effects` diagnostic. `-Werror=unknown-warning-option` on both compiles
  makes the renamed case fail on the *first* compile and by name; the canary would catch that case
  too — a name Clang no longer knows is a diagnostic it no longer emits — and additionally covers
  the one the flag never can, an option still accepted but no longer implemented.
  RTSan is the strongest of the three realtime tiers but the least portable — Clang, Linux/macOS
  only. The **allocation guard** compiled into the DSP suite (Test 38) covers the shipped toolchains
  it cannot reach, MSVC included, because `operator new` replacement is standard C++; it runs in
  the jobs that build that suite rather than in one of its own. Two builds compile it out and the
  test says so in both: the valgrind build by flag (`-DANAMORPH_NO_ALLOC_GUARD`), and **this job**
  by self-detection — the guard's interposers would otherwise shadow RTSan's allocation
  interceptors and blind the lane (measured, ADR-0029 §7).
  That self-detection is a single spelling — `__has_feature(realtime_sanitizer)` — and since
  2026-08-19 it is **cross-checked rather than trusted**: the job's `CMAKE_CXX_FLAGS` carry
  `-DANAMORPH_RTSAN_LANE=1` beside `-fsanitize=realtime`, and `tests/AllocationGuard.h` `#error`s if
  the lane is declared but the guard did not stand down. The two statements sit on one line and
  cannot drift apart; the check is deliberately *not* keyed on the feature macro, because a test
  that consults the signal it is verifying proves nothing. Without it, a renamed or removed feature
  name would silently compile the guard back in and the lane would report a clean run with its
  **allocation** detection switched off — lock and blocking-call interception survives, but
  allocation is the class this suite exists to police, and on a healthy tree the run exits 0 either
  way.
- **tsan** — the state suite built with **`-fsanitize=thread`** (added 2026-09-03, ADR-0036), the
  mechanical guard for D-2 / RISK-007: the plug-in's program state is message-thread-owned and a host
  thread reaches it only through two lock-free exchange cells, and this is the one tool in the
  pipeline that can see a torn read — ASan, UBSan, valgrind and RTSan all treat one as correct code.
  It runs the five opt-in probes the suite never runs on its own (`--state-thread-probe`,
  `--state-prepare-race-probe`, `--reprepare-race-probe`, `--d2-stress-probe`, `--scope-snapshot-probe`) **five times each**,
  because a race that failed to reproduce is not one that was eliminated, and then the whole suite
  once under the instrument. Its own job by driver restriction (clang rejects `thread` alongside
  `address`, `undefined` or `realtime`), its own build directory and ccache lineage.
  `TSAN_OPTIONS=halt_on_error=1:exitcode=66:report_bugs=1` is the gate: TSan reports and CONTINUES
  by default, so halting makes a red run short and its first report the one at the top; the exit
  code restates the default so a future change to it cannot turn a report into a green step. A
  **liveness canary** (`tests/tsan_canary.cpp`, two threads writing one plain int) runs first and
  the step fails unless it aborts *with* a `ThreadSanitizer: data race` report — both halves, for
  the reason the RTSan canary records. The job records the actual kernel and
  `vm.mmap_rnd_bits` without changing them. Compatibility is decided by the
  actual pinned-runtime canary, not inferred solely from an entropy threshold.
  Runtime initialization failure or a missing race report fails closed before
  the repeated probes and complete suite; no ASLR/security setting is lowered.
  A report from inside JUCE would fail this lane too, deliberately: the boundary being measured is
  the plug-in's, and a JUCE-internal report would be evidence that it is not where ADR-0036 says.
- **linux-lto-tests** — both suites built and run with `-flto` on GCC Release (added 2026-08-18),
  the **GCC-only first-party warning gate** (§The GCC warning baseline), and the liveness builds of
  the two committed instruments: `AnamorphBench` (built and smoke-run, no timing asserted) and, since
  2026-08-21, `AnamorphDspDump` (built and run with `--self-check`, which asserts its 32 scenarios are
  repeatable and mutually distinct and exits 3 if not; NR-011 additionally runs five
  silent transition controls on this existing entry point). Both are compiled here by the container's
  **g++ 16**, not by the Clang that builds the shipped artifact — the `linux` job covers that half
  with a `-fsyntax-only` compile of both translation units under the pinned Clang, so a Clang-only
  break in either still fails a gate.
  The shipped plugin is the only target linking `juce::juce_recommended_lto_flags`, and the test
  targets deliberately do not (so the sanitizers job builds them cleanly and quickly) — which meant
  no behavioural assertion had ever executed link-time-optimized codegen while the binary users load
  is exactly that. This job runs the identical `-flto` spelling through the CMake cache variables so
  no CMake structure changes (a CMake-structure change is a gated Build System change); pluginval
  still validates the shipped bytes for conformance, this job validates the numeric assertions under
  the shipped optimization class. Not in any `needs:` chain, same reasoning as `sanitizers`.
  It also carries the **GCC warning gate**, and carries it *here* rather than in a job of its own
  because its two targets are already the whole first-party surface: `AnamorphStateTests` compiles
  `${ANAMORPH_PLUGIN_SOURCES}` and both targets compile `src/dsp/*.cpp` through the `AnamorphDSP`
  INTERFACE library, so the gate costs one `tee` and one Python invocation rather than a runner.
- **fuzz** — `setStateInformation` under **libFuzzer**, with ASan + UBSan as the oracle (added
  2026-08-18). This is the one entry point where the plug-in parses bytes it did not write: a session
  saved by an older version, a preset from another machine, a host that truncated a chunk.
  `AnamorphStateTests` already drives the *shaped* cases — three legacy fixtures, a garbage blob, an
  out-of-range A/B index, unknown fields, a corrupt slot — and every one of them exists because a
  human thought of it first; this is the part that does not have to. A **rejected** blob is a pass,
  because refusing malformed state is what the path is for; the failure condition is a sanitizer
  report, not an assertion. It is **bounded** so it stays a gate rather than a background service: a
  fixed `-max_total_time=90` from the three legacy seeds and one wrapped Settings/A/B seed in
  `tests/fuzz-corpus/`
  (which libFuzzer also writes its own discoveries back into — harmless on a CI checkout, and
  `.gitignore`d so a local run cannot commit them)
  (real fixtures in JUCE's `copyXmlToBinary` framing, so the fuzzer starts from inputs that already
  reach the parser), under a **fixed `-seed`** — the same discipline `run-pluginval.sh` applies to
  its deterministic mode, and for a sharper reason: this job is release-blocking through
  `release.yml`'s aggregate dependency, and a release must not be able to fail on a lottery. The
  honest limit is stated rather than papered over: `-max_total_time` is wall-clock, so a slower
  runner executes fewer inputs and the *tail* of the exploration is machine-dependent (measured: 792
  vs 807 executions across two identical local runs). `-runs=N` would be exactly reproducible but
  would make the duration machine-dependent instead, and a release gate that can overrun its timeout
  on a slow runner is the worse failure. So a finding is reproduced from the **uploaded artifact**,
  never by re-running the fuzzer — the harness feeds its input to the real entry point unmodified,
  so those bytes reproduce exactly, on any machine. A crashing input is uploaded as `Anamorph-fuzz-findings` — libFuzzer writes the
  exact reproducing bytes and the harness feeds its input to the real entry point unmodified, so the
  artifact is a host chunk that reproduces by being handed back. `detect_leaks=0` here is deliberate
  and is **not** a gap: the harness leaks exactly one object on purpose (JUCE's
  `ScopedJuceInitialiser_GUI`), because letting `shutdownJuce_GUI()` run under libFuzzer's `exit()`
  produced a double-free in `DeletedAtShutdown::deleteAll()` during `__run_exit_handlers` — measured,
  on the empty input, within 60 s. Leak coverage for the same code lives in `sanitizers`, which now
  runs with `detect_leaks=1`.

`MALLOC_PERTURB_=1` is set on the `linux` self-test steps: glibc then fills **fresh**
heap with `0xFE` and **freed** heap with `0x01`, so an uninitialised read of audio state comes back as
≈ `-1.69e38` — enormous *and* wrong-signed, which every level, null, transparency and click-free
assertion in both suites fails on. It is the cheap version of the question valgrind answers slowly, on
every push. Not set on macOS, where libmalloc ignores it and the variable would read as coverage that
does not exist.

**The value is not the fill byte**, and this setting said `255` for one round on the assumption that
it was. glibc applies the variable asymmetrically —
`alloc_perturb(p,n) → memset(p, perturb_byte ^ 0xff, n)` but
`free_perturb(p,n) → memset(p, perturb_byte, n)` — so the fresh-allocation fill is the **complement**
of the value. `255` therefore wrote `0x00` into fresh buffers: precisely the benign zero-fill the step
exists to defeat, and *strictly worse than leaving the variable unset*, because unset a recycled chunk
still reads back real garbage while `255` zeroes that too. Measured, not inferred.

The original rationale — "`0xFF` fills a float buffer with NaN" — could not have held at **any** value.
A float whose four bytes are all `B` has exponent `((B & 0x7f) << 1) | (B >> 7)`, which is `0xFF` only
for `B = 0xFF`, and a fresh fill of `0xFF` needs `perturb_byte = 0`, which is glibc's
"perturbation off" sentinel. All 255 selectable values were swept: 254 give a loud finite float, `255`
gives zero, and none gives NaN, Inf or a denormal. NaN coverage is what the `sanitizers` job provides.

The three **shipping** jobs use the **floating** `*-latest` label; `macos-intel` is the one pinned
label in the workflow and is dealt with separately below. macOS moved off the pinned `macos-14`
image on 2026-08-15: `actions/runner-images` marks macOS 14 **deprecated** (deprecation opened
2026-07-06, October brownouts, **fully unsupported 2026-11-02**, after which a job carrying the
label is terminated with an error), and `macos-latest` currently resolves to **macOS 26 Arm64**.
The x86_64 half of the universal binary is cross-compiled on the arm64 runner and the packaging
step **asserts** both slices are present, so an image change that broke the fat build fails the job
rather than silently shipping a thin one. That step previously only `echo`ed the output of `lipo
-archs`, which verifies nothing — `lipo -archs` exits 0 for **any** valid Mach-O, thin ones
included — so an arm64-only build would have shipped labelled universal with a green tick and the
evidence sitting unread in the log. It now loops over the three bundles and fails if either `arm64`
or `x86_64` is absent.

The x86_64 slice is also **executed** now, under Rosetta 2, by a second self-test step.
After the universal Release build, the normal job prepares the evidence root and
invokes the same DSP-to-State suite for each slice:

```sh
EVIDENCE_ROOT="$RUNNER_TEMP/anamorph-test69-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
python3 scripts/run-macos-test69-evidence.py self-test
python3 scripts/run-macos-test69-evidence.py prepare --root "$EVIDENCE_ROOT"
python3 scripts/run-macos-test69-evidence.py arm64 --root "$EVIDENCE_ROOT"
python3 scripts/run-macos-test69-evidence.py x86_64 --root "$EVIDENCE_ROOT"
python3 scripts/run-macos-test69-evidence.py finalize --root "$EVIDENCE_ROOT"
```

The prepare step also receives `ANAMORPH_CCACHE_HIT` from the cache action;
the runner supplies `GITHUB_SHA` and the run identifiers used in the receipt.
The x86_64 invocation sets `ROSETTA_ADVERTISE_AVX=1`, uses
`ANAMORPH_TEST_RUNNER="arch -x86_64"` and supplies the architecture-specific
`ANAMORPH_MATCH_REPREPARE_DUMP` before running `scripts/run-tests.sh`. The
evidence runner accepts the default `build` directory, which is also the
directory that script searches. Until the translated step existed the slice was
compiled on every push and run by nothing on any platform: half the macOS user base had
compilation-only coverage, on a product whose `CMAKE_OSX_DEPLOYMENT_TARGET=10.13` exists precisely
to claim Intel support. The native job records the exact universal test binary,
its x86_64 slice and separate Test 69 captures for the native and translated
full-suite runs. A missing Rosetta or AVX2 prerequisite fails the translated
step because the required capture and State execution would be unavailable.
The two customer uploads require both test steps and the separate evidence
upload to succeed. Failure evidence is retained independently when the job is
not cancelled. The test process exit and evidence validation have distinct
records, and neither a missing capture nor a timeout can report success.

**`macos-intel` covers the other half — native Intel hardware.** Rosetta 2 translates the x86_64
instruction stream and runs the result on **arm64** hardware, so the Rosetta step answers "does the
*shipped* slice execute correctly?" and cannot answer "does an Intel CPU run this correctly?". The
`macos-intel` job answers the second: it configures **thin x86_64** (`-DCMAKE_OSX_ARCHITECTURES=x86_64`,
same `10.13` deployment target, `ANAMORPH_BUILD_STANDALONE=OFF`), so every object comes out of the
Intel code generator with no arm64 slice for the loader to pick instead, then runs both self-test
suites and the full pluginval gate — VST3 **and** AU, both modes ×3 each, at the same
`ANAMORPH_PLUGINVAL_STRICTNESS`. Four defect classes live only there: Intel code generation at
`-O3 + LTO`; the **denormal invariant**, which holds because `ScopedNoDenormals` flushes *in
hardware* — MXCSR's FTZ/DAZ on x86_64, FPCR's FZ on arm64 — and is therefore checked here against
the register the shipped Intel slice really sets; the Intel macOS AudioUnit/VST3 runtime; and a
**second AppleClang** on the macOS side (the two images do not carry the same Xcode, and the four
`-Wimplicit-int-float-conversion` sites below are what a single macOS toolchain cost last time).

Its first step fails if `uname -m` is not `x86_64` or `sysctl.proc_translated` is
not `0`. The universal job also fails its translated test step if Rosetta or AVX2 is
unavailable. A second assertion checks `lipo -archs` on both built
bundles is exactly `x86_64` — asserted, never echoed, for the same reason the packaging step
asserts rather than prints. The native Intel job uploads internal validation evidence. The
customer macOS artifacts contain the universal bundle built and gated by `macos`.

After both native Intel suites pass, the job invokes the existing AppKit replay with an
attempt-specific evidence directory. The launcher copies and hashes the exact thin State
executable before running it and records the checkout, Mach-O UUID, toolchain, selected CMake
configuration, effective JUCE receipt and runner identity. The artifact includes the raw replay
output, exit or timeout record and SHA-256 manifest. A failed replay still fails the job and
retains its evidence when the job is not cancelled. A preceding DSP or State failure leaves
the replay unattempted. The launcher collects the optional
[run-loop trace](TESTING.md#editor-return-and-keypad-enter) only after reaping the child.
The original Intel and AppKit deadlines and the customer upload
conditions still apply. [Build & Validate](../../.github/workflows/build.yml)

`macos-15-intel` is the one **pinned** runner label in the workflow, by necessity rather than
preference: per `actions/runner-images`, `macos-latest` / `macos-26` / `macos-15` are the **arm64**
images and the Intel ones are named separately (`macos-15-intel`, `macos-26-intel`, both GA;
`macos-14*` deprecated), so "latest" has no Intel reading to follow. **15 rather than 26** is also
deliberate — `macos-26-intel` would carry the same Xcode generation as `macos-latest` and differ
from `macos` in ISA alone, whereas `macos-15-intel` differs in toolchain as well, which is the
second-AppleClang coverage this project has already paid for the lack of. The cost of that choice,
stated rather than left to be discovered: a failure seen only on this job has **two** candidate
causes, ISA and toolchain, and the disambiguation is a one-word edit — re-run it on
`macos-26-intel`, and if it still fails the cause is the ISA. The runtime assertion is what makes
the pin safe rather than brittle.

Back to `macos-latest`, and to the 2026-08-15 move described above: that image carries the macOS
toolchain, so the move took the macOS compiler with it — **AppleClang
15.0.0.15000309 (Xcode 15.4) → 21.0.0.21000101 (Xcode 26.6)**, image `macos-26-arm64`
`20260728.0273.1`. `CMAKE_OSX_DEPLOYMENT_TARGET=10.13` is still accepted and both slices still
build. One measured consequence: AppleClang 21 raised
**`-Wimplicit-int-float-conversion` at four pre-existing sites** — `src/PluginEditor.cpp:245, 246`,
`src/gui/LookAndFeel.cpp:483` and `src/dsp/VelvetNoise.cpp:30`, each an `int` widened inside a
float expression (108 → 126 warning instances on that first job). No warning disappeared and no
other category appeared. **All four were then fixed** in the follow-up change: each `int` operand
now carries the explicit `(float)` cast that spells out the conversion the compiler was already
performing implicitly, which is why the three translation units compile to **byte-identical**
machine code before and after (verified object-for-object at the shipped flags with `-g0
-fno-lto`, so only real codegen is compared). Confirmed on the runner: the macOS job's warning set
is now **15 sites / 108 instances, `diff`-identical to the `macos-14` / AppleClang 15 set** — the
image change added four diagnostics and the fix removed exactly those four. Bit-exact macOS
output across the two compilers is **not** claimed: it is not provable headlessly from this
repository, and compiler-level numerical differences are the Class-B changes `DSP_POLICY.md`
permits (see RH-F4). What is proven is the behavioural gate — both suites and both pluginval
modes green on the new image.

Validation is **uniform and blocking on every platform**: there is no `continue-on-error` — a non-zero
pluginval exit fails the job everywhere (the old Windows/macOS `continue-on-error` masked real `exit 1`
failures as green and has been removed). Evidence [Verified]: `.github/workflows/build.yml`.

### The compiler cache

Every job that uses the Ninja generator — `merge-check`, `linux`, `sanitizers`,
`linux-lto-tests`, `realtime`, `macos`, `macos-intel` — compiles through **ccache**, restored from and saved to the GitHub Actions
cache (`actions/cache`, SHA-pinned like every other action — see §Action refs are pinned to commit
SHAs).

**Why, measured rather than assumed.** `.ninja_log` splits a cold Linux Release build into
**1409 CPU-seconds of compilation (75%) and 468 of LTO link (25%)**, and the compilation is
overwhelmingly JUCE: ~9k lines of first-party source against a framework that each of the three
JUCE-linking targets compiles separately. JUCE is pinned to an immutable commit
(`CMakeLists.txt:89-96`, ADR-0022/ADR-0026), so that 75% is byte-identical from run to run.
Measured on 4 cores — the runner's core count — the same build with a warm cache is **7m41s → 3m40s
(−52%)**, at **137 direct hits / 6 misses**, and the residual is the LTO link, which no compiler
cache touches. The then-separate `linux-clang` configuration, measured the same way against the **then-pinned Clang
18**, was **5m48s → 2m36s (−55%)** at **129 hits / 5 misses** (a figure from that measurement, not a
claim about the current pin — the compiler has since moved to 22). Both were measured with the build number
*deliberately changed between the two runs*, so they describe the CI case rather than a favourable
one.

**Measured in CI, not only locally.** Baseline run `31952680908` (before this landed) against warm run
`31959972853`, both the full matrix, all jobs green:

| | baseline | warm | build step: baseline → warm |
|---|---|---|---|
| **run wall clock** | **29m51s** | **17m13s** (−42%) | |
| `macos` (critical path) | 29m44s | 17m09s | 16m40s → **3m09s** |
| `macos-intel` | 21m26s | 13m12s | 10m21s → 3m04s |
| `sanitizers` | 15m07s | 6m38s | 12m14s → 3m31s (two builds) |
| `linux` | 10m57s | 6m21s | 8m04s → 3m34s |
| `linux-clang` (job since folded into `linux`) | 9m38s | 4m13s | 7m58s → 2m29s |
| `windows` (uncached) | 12m49s | 10m02s | runner variance only |

Restoring a cache costs 2–4s and saving one 2–4s, against ~104 MB per lineage — negligible against
the minutes recovered. The **shape of the pipeline has inverted**: `macos` is still the critical
path, but its cost is now the four pluginval passes (12m54s of its 17m09s), not compilation
(3m09s). Further wall-clock reduction has to come out of validation, which is not a trade this
project should make lightly.

**Why it cannot serve a wrong object.** ccache's own hash is the correctness boundary, not the cache
key: it hashes the preprocessed source, the complete command line (every `-D`, `-I`, `-f` and
`-arch`) and — via `CCACHE_COMPILERCHECK=content` — the bytes of the compiler binary. A GitHub cache
key can therefore only ever cost a *hit*; it cannot manufacture a wrong one.

**One exception, found the hard way (2026-09-16, round 31), and closed.** "The complete command line"
is the command line's TEXT. An option that names a FILE whose contents change the compiler's output
is only covered if ccache knows that option — and ccache 4.9.1, the runner image's version, has
special handling for the older `-fsanitize-blacklist=` spelling but not for
`-fsanitize-ignorelist=`. Same path, edited content, cache HIT, objects compiled under the previous
list. That is not hypothetical: round 30 added a `[float-divide-by-zero]` section to
`scripts/ubsan-ignorelist.txt`, verified it in both directions locally, and the `sanitizers` job
failed on the very check the section names (run 35136379451). Reproduced directly with ccache 4.9.1.
The `sanitizers` job now sets **`CCACHE_EXTRAFILES`** to that file — ccache's own
`extra_files_to_hash`, meant for an input that affects the output without appearing in the
preprocessed source — and the same sequence then misses and rebuilds. The general rule this leaves:
**any future option that names a file the compiler reads must either be one ccache knows, or be added
to `CCACHE_EXTRAFILES`.** The keys are
deliberately coarse for that reason and do **not** hash `CMakeLists.txt`: a key that changed on
every CMake edit would discard the cache for no correctness gain ccache is not already providing.
Multi-arch is included — the full `-arch` **list** is hashed, so a universal object cannot be served
to a thin build or the reverse, and the `macos` job's existing `lipo` assertion on both slices is
the backstop either way.

**Warnings survive a hit.** ccache replays the compiler's stderr verbatim — caret lines and
`[-Wflag]` included. That is load-bearing rather than incidental: `linux` gates on the
diagnostic text of its own build (see "The Clang warning baseline"), and a cache that swallowed
warnings would turn that gate green by deleting its input. Verified against the **then-pinned Clang
18** before enabling, by running that job's real build and its real gate twice: cold and warm produced
**54 warning lines each, `diff`-identical**, and the same verdict — *no new first-party warnings,
14 accepted sites in 7 baseline entries* — with 129 of the 134 compilations served from cache on the
warm run. Those three figures are from that measurement, under that compiler; the property they
establish (replayed stderr is byte-identical to compiled stderr) is a ccache property and is not
version-specific, and the *verdict* half still holds unchanged at Clang 22 — and, measured during
ADR-0033's evaluation, at Clang 23 as well: the first-party set came back `diff`-identical under both.
(The accepted set was 14 sites in 7 entries then; it is **17 sites in 9 entries** since
0.9.5: A7-9's three fixpoint gates
each compare two floats exactly, which is the point of them — `docs/architecture/PERFORMANCE_BUDGET.md`,
the A7-9 entry.)

**One repository property makes it work, and it had to be created.** `ANAMORPH_BUILD_NUMBER` is
`${{ github.run_number }}` and therefore changes every run. It was a *target-wide* compile
definition, and the two targets carrying it are **84.4% of compile time**
(`AnamorphStateTests` 57.7% + `Anamorph` 26.7%) — so every push was guaranteed to miss on 84.4% of
the build because an About-box string had incremented. It is now attached to the single translation
unit that reads it (`CMakeLists.txt`, `set_source_files_properties` beside the version block;
`src/PluginEditor.cpp` already carried the `#ifndef … "0"` fallback). Nothing else ever read it.
A second property is inherited rather than created: each job's build directory name is fixed
(`build`, `build-san`, `build-vg`, `build-lto`, `build-bench`, `build-dump`, `build-rtsan`,
`build-tsan`, `build-fuzz`), which matters because FetchContent puts JUCE
*inside* the build directory, so its path is in the `-I` flags of every compile — the same tree
built at two different directory names shares nothing.

**That same property is why `linux-lto-tests` fetched JUCE three times.** One `cmake -B` per build
directory means one FetchContent clone per build directory, and that job configures three
(`build-lto`, then `build-bench` and `build-dump` for the two committed instruments). Since
2026-08-21 the two secondary configures pass `-DANAMORPH_JUCE_PATH` at `build-lto/_deps/juce-src` —
the tree this job downloaded minutes earlier, at the SHA `CMakeLists.txt` pins. Nothing is cached
and nothing crosses runs; a missing directory fails `add_subdirectory` rather than silently
re-fetching. One cost, stated: `ANAMORPH_JUCE_PATH` takes the `add_subdirectory` branch, so those
two builds' JUCE `-I` paths move from their own `_deps` to `build-lto`'s — one cold ccache pass for
`build-bench` and `build-dump`, then stable. They are throwaway liveness builds, so that is a fair
trade for two fewer clones. `sanitizers` still fetches twice (`build-san`, `build-vg`) and the same treatment is
available there; it was left alone because that lineage is shared between a sanitized and an
unsanitized build and the change was not worth perturbing it without CI evidence.

**A cross-run `actions/cache` for the JUCE checkout was measured and declined.** The clone is
already `GIT_SHALLOW` at a pinned commit: fetching exactly that commit measured **5.0 s** for a
120 MB tree, while the cache that would replace it is 44 MB compressed and took **2.6 s** to
decompress and extract before any download. A cache hit therefore saves on the order of a second
and a half per configure, against jobs that run 6 to 21 minutes — and buys a key to maintain plus a
path by which the release build could link the wrong bytes. The waste worth removing was the
duplicate fetch inside one job, which needs no cache.

**Cache lineages.** `linux` and `merge-check` share one (`ccache-ubuntu-clang<major>-release-`): same
compiler, same configuration, same build directory name, and they never run in the same event, so a
PR's `merge-check` restores what the last push to the base branch wrote. That is the whole reason
`merge-check` is worth caching — it is the *only* build on the same-repo PR path and therefore that
path's entire critical path. `linux`, `merge-check` **and `sanitizers`** all key on the pinned Clang major, so
raising the pin starts clean lineages instead of restoring entries no build can hit again — ccache
hashes the compiler binary's own contents (`CCACHE_COMPILERCHECK=content`), so objects from the
previous major are dead weight rather than wrong answers, but a restored cache full of them is still
a restore that buys nothing. `linux-lto-tests` and `realtime` each have their own (`ccache-ubuntu-gcc<major>-lto-`,
`ccache-ubuntu-realtime-clang<major>-`) for the same
kind of reason: under `-flto` GCC emits GIMPLE bytecode objects, so it shares no entries with
`linux`'s native ones and a shared lineage would only have the two evict each other. `macos` and
`macos-intel` each have their own.

**Not on Windows.** ccache's MSVC support requires `/Z7`-style embedded debug info, and this project
compiles Release with `/Zi` precisely so the linker emits the PDB that ships as the
crash-symbolication artifact. Windows is also not the critical path (12m49s against macOS's 29m44s),
so the trade is not worth making.

Each cached job zeroes its statistics at configure time and prints them after the build, so the hit
rate is visible per run rather than inferred. **A cold cache is not a failure** — it is what the
first run on a new lineage looks like.

**And neither is an absent one.** *Required* tools fail loudly; the cache warns and steps aside.
Each install step resolves `ANAMORPH_COMPILER_LAUNCHER` into `$GITHUB_ENV` — `ccache` when it is
genuinely installed, empty when it is not — and the configure step passes that through to
`CMAKE_<LANG>_COMPILER_LAUNCHER`, where empty is how CMake spells "no launcher". A package-manager
failure therefore costs the cache and nothing else: the build falls back to an ordinary compiler
invocation, slower but never different, with a `::warning::` naming what was lost. Ninja keeps the
opposite semantics because it is a genuine requirement — though `|| true` is still correct there,
since it is **preinstalled** on the runner images and a Homebrew hiccup was never load-bearing for
it. That distinction was briefly lost: for one commit a bare `ccache --version` after
`brew install ninja ccache || true` turned any transient brew failure into a hard failure of a
release-gating job, which is the trade this paragraph exists to prevent being made again.

The native Intel lane uses the image's Ninja or attempts to install it when
missing. Its version check remains required. The lane uses a working
preinstalled ccache when available. Homebrew built optional cache dependencies
from source on this Intel image and delayed product validation.
[Intel setup log](https://github.com/skyRolly/Anamorph/actions/runs/48936668960/job/150511621386)

`.ccache` lives inside the workspace and is git-ignored. On a hosted runner the location is safe by
ordering — `actions/checkout` runs before the cache restore in every job, so there is nothing to
clean away — and it cannot reach an artifact, because every packaging step names `build/…` and
`dist/…` explicitly rather than globbing the root.

**Reviewed and confirmed by the maintainer (2026-08-16)** — the cache strategy, the preserved
validation coverage and the Intel job's validation scope are settled, not open review items.

### Job timeouts

**Memcheck scheduling correction — 2026-11-01.** Repeated serial DSP+state
memcheck work reached the existing sanitizer cap on main and several development
heads. Main attempt2 even completed both zero-error summaries before GitHub
recorded cancellation during the finalization boundary. `run-memcheck.py` now
overlaps those independent processes, streams labelled diagnostics and retains
raw per-suite logs/argv/exit statuses in `Anamorph-memcheck-results`. Workflow
commands remain unprefixed so existing coverage warnings retain their GitHub
annotations; whole output lines are serialized. Both statuses
are joined. Either failure, an unstartable validator or missing or contradictory
suite completion fails the step. A finished process records any completion
error separately from its native exit. The source lint and sanitizer step
exercise overlap, completion and failure propagation first.
The 60-minute cap, suite commands/options, build flags and detector/assertion
semantics are unchanged. Final-head real-suite timing is required; see
`worklogs/CI_MEMCHECK_BUDGET_FOLLOWUP.md` for failed-run evidence and limitations.

**Cancellation evidence correction — 2026-11-01.** The upload now uses `always()`
and an explicit started-step outcome set (success/failure/cancelled); skipped or
unstarted memcheck does not attempt an empty upload. `results.json` is atomically
checkpointed before launch and as each suite starts/finishes, with pending/running/
completed/interrupted/start-failed states and nullable exit codes. Partial evidence
never means a suite passed. The real runner is `exec`'d so cancellation reaches
Python; INT/TERM triggers bounded process-group cleanup and a nonzero runner exit,
retaining already completed results and flushed raw logs. The artifact action has
its own five-minute bound; the job limit stays 60 minutes and cancellation grace
can truncate the upload sooner.

Runner cancellation reevaluates step predicates; `always()` permits this cleanup
while the runner is available. A server hard kill, lost runner or expired final
cancellation grace can still prevent upload: an absent artifact remains unavailable
evidence, not a success. Local signal tests check completed-peer preservation,
partial statuses/logs, nonzero cancellation and TERM-ignoring child cleanup.
Workflow routing checks 15 outcome/job-status cases and rejects the former
cancellation predicate, unconditional empty uploads and implicit-success gating.


Every job carries an explicit `timeout-minutes` (10 for the two lint jobs, 30–60 for the build
jobs). Without one a wedged job runs to **GitHub's 6-hour default** while holding its slot in the
`concurrency` group, and because `release.yml` reuses this workflow whole, it would hold a release
for that long too. The ceiling is real rather than theoretical: `scripts/run-pluginval.sh` passes
`--timeout-ms 600000`, so `macos-intel`'s twelve pluginval passes have a two-hour worst case on
their own. Each value is roughly double the measured runtime, which leaves room for a cold cache and
a slow runner while still failing inside the hour.

**Dependency mirror correction (2026-10-22, Build & Validate #1777).** The `linux` and
`sanitizers` cancellations were their 40/60-minute job limits, independent of the macOS failure.
Dependency installation alone took 35:21 and 45:36: Azure's Ubuntu mirror delivered 79.1/80.8 MB
in 34:25/33:17, and the sanitizer job's valgrind download took another 11:26. The Linux composite
action now runs `scripts/configure-ci-apt-mirrors.sh --self-test`, then applies that helper before
the first apt transaction. It replaces only the exact Azure archive entry in the runner's
`/etc/apt/apt-mirrors.txt` with Ubuntu's official HTTPS archive, preserving priorities and other
entries. An absent list, as in the Debian GCC container, stays absent. The package lists, signing
checks, compiler pins and job limits are unchanged. The regression rejects the previous mirror
selection; it does not simulate Internet throughput.

Evidence [Verified]: `.github/actions/setup-linux-build/action.yml`,
`scripts/configure-ci-apt-mirrors.sh`,
[run #1777](https://github.com/skyRolly/Anamorph/actions/runs/39846676802) (attempt 1 job logs),
`worklogs/STATE_HOST_HARDENING_0.9.10.md` (CI follow-up).

**`sanitizers`: 45 → 60 minutes (2026-09-26, PR #156).** Its valgrind half grows with every test the
suites gain, and it had outgrown the rule above: green runs on this PR's heads took 29:08, 31:07, 33:55,
36:25, 34:13 and 42:28 (`3a779f5`: setup, the builds and the ASan run 8 min, memcheck 12:38 on the DSP
suite and 21:47 on the State suite), and the next head, `311fa70`, was cancelled at 45:14 inside State
test 137 under memcheck. That head added Test 73 and State test 137 (Test 73 took 56 s under memcheck
in that run; locally, under the lane's flags, 56 s and 69 s); on that runner the lane without them
projects to about 44 minutes, so the cap no longer left room for a slow runner at all. Both tests were
first made cheaper (slot B's edit at 3 s instead of 4 s, fresh lanes capped, Test 73's later-return
lane only where it asserts: 43 s and 57 s locally), and the head that carried the first cut of that,
`fba78ec`, took 44:37. The cap then moves to the 60 minutes the build jobs already use — still failing
inside the hour, with the command, the suites and their strictness unchanged. This is growth, not a
pathological test: the paced-spinner fix below is the precedent for the other kind. **Re-examined on
`b82a294`** (the owner asked for the change to stay only if the workload needs it): that head's green run
took **45:06**, its memcheck step alone 36:23, so the 45-minute cap would have cancelled it. The next head
adds Test 74 and State test 138 to both memcheck passes (32 s and 34 s under local memcheck). The cap stays
at 60 minutes, and nothing in the lane was weakened or skipped to fit it.

## Pipeline (per job)

1. **Checkout** (`actions/checkout@v7`), then — on every Ninja job — **restore the compiler cache**
   (`actions/cache@v6`; see "The compiler cache" above).
2. **Configure** — `cmake -B build [-G Ninja] -DCMAKE_BUILD_TYPE=Release
   -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
   -DANAMORPH_BUILD_NUMBER=${{ github.run_number }}` (the run number becomes the About-box build
   number). The launcher flags are absent on Windows alone. Windows uses the default VS generator; macOS adds
   `-DCMAKE_OSX_ARCHITECTURES="arm64;x86_64" -DCMAKE_OSX_DEPLOYMENT_TARGET=10.13`, and
   `macos-intel` the same deployment target with `-DCMAKE_OSX_ARCHITECTURES=x86_64` plus
   `-DANAMORPH_BUILD_STANDALONE=OFF` (that target recompiles the identical translation units and
   nothing in that job validates it — the same reason `codeql.yml` and `msvc.yml` turn it off).
3. **Build** — `cmake --build build --config Release`.
4. **DSP + state self-tests** — `scripts/run-tests.sh` runs `AnamorphTests` **and**
   `AnamorphStateTests` fail-closed (Linux/macOS); on Windows the step locates and runs both
   `AnamorphTests.exe` and `AnamorphStateTests.exe`. PowerShell stops on launch errors
   and checks each process exit. The [DSP checker](../../scripts/suite_completion.py)
   starts the selected executable, forwards its binary stdout through EOF and
   leaves stderr live. It reports a failed start with the original OS error.
   This avoids a temporary file that can stay open on denied startup. A nonzero
   DSP exit takes precedence over incomplete output. Either failure stops State.
   The [startup control](../../tests/windows_self_test_launch_tests.py) exercises the same
   step before the suites run. Both Windows searches must complete and uniquely
   resolve the configured Release executables before either suite starts. State
   build and replay hashes use literal paths. The startup control records the
   order and multiplicity of DSP, the State dispatcher and child, and replay.
   Discovery is fail-closed on **ambiguity** as well as absence, on all three platforms: exactly one
   match is required, and both binaries are located before either runs. The previous
   `find … | head -n1` / `Select-Object -First 1` took whichever path enumerated first, so a
   multi-config tree (which is what Windows always has) or a stale second build tree could gate on a
   *Debug* binary while the uploaded artifacts came from Release — a green report about the wrong
   build. Each POSIX job that uses the launcher runs
   [its controls](../../tests/run_tests_discovery_tests.py) first. A missing,
   out-of-order or contradictory DSP result stops the ordinary run before
   State. macOS then repeats the step for the **x86_64 slice under Rosetta** (see above), and
   `macos-intel` runs the same script a third time — unprefixed, because there the binaries are
   native.
5. **Symbol handling (RH-PR-2, ADR-0021)** — Linux extracts split debug info (`objcopy
   --only-keep-debug`), strips the shipped binaries (`strip --strip-unneeded`; `.gnu_debuglink`
   embedded) and asserts `GetPluginFactory` is still exported — ordered **before** pluginval so
   the gate validates the stripped bytes. The debuglink stores the **bare basename**, and always did:
   `objcopy` records only the basename of the `--add-gnu-debuglink` argument, so
   `--add-gnu-debuglink="dist/Anamorph-Linux-debug/…"` and the current form — run from inside the
   debug directory — produce a byte-identical `.gnu_debuglink` section. A debugger resolves that
   name relative to the *stripped binary's own* directory, then `.debug/`, then the global debug
   dir, so a user must place the downloaded `.debug` file next to its binary either way.
   macOS runs `dsymutil` → `strip -x` → ad-hoc codesign
   (in that order — stripping after signing would invalidate the seal) inside the packaging
   step. Windows retains the Release linker PDBs (now generated via `/Zi` + `/DEBUG`) and
   removes them from the public bundle copy.
6. **pluginval** — at `ANAMORPH_PLUGINVAL_STRICTNESS` in **two explicit, distinct, blocking steps on
   every platform**: **deterministic** (`--random-seed 1`) **and** **randomise** (`--randomise`),
   each repeated **3 consecutive passes**. Linux/macOS use
   `scripts/run-pluginval.sh <strictness> <mode> [format]`; Windows uses
   `scripts/run-pluginval.ps1 -Strictness <n> -Mode <mode>` (same structure). A non-zero pluginval
   exit fails the job — no swallowed exit codes.
   **The seed is nonzero, and that is a fix, not a detail.** Both scripts previously passed
   `--random-seed 0`, and pluginval treats **0 as "generate a random seed"** (`Source/PluginTests.h`;
   `Source/CommandLine.cpp` only forwards the flag when it differs from that default), so
   `--random-seed 0` is exactly equivalent to passing nothing — the "deterministic" half of the
   release gate was not deterministic on any platform, and a failure in it was not reproducible from
   the log. Verified against pluginval 1.0.4: seed 0 printed a different `Random seed:` every run,
   seed 1 printed `0x1` every time. The two scripts pin the same nonzero value so the three platforms
   validate against the same seed.
   **Both mode steps ALWAYS run** for a *validation* failure: they carry the same explicit condition
   (`!cancelled() && steps.<producer>.outcome == 'success'`), so a deterministic failure **never
   skips** randomise — both modes report independently every run. The producer is named rather than
   using a bare `!cancelled()`, which is true after *any* upstream failure: on Linux it is `strip`,
   on **macOS** it is `package`, on Windows it is `build`, and on **`macos-intel`** it is `thin` for
   the VST3 steps and `au_install` for the AU steps — in each case the step that produces the bytes
   being validated. (`macos-intel` names two because its AU is validated from an installed copy
   rather than from the build tree; `thin` carries no `if:` of its own, so naming it subsumes that
   job's build the way `strip` does on Linux.) Without it a compile error let the gates run against a tree with no
   plug-in and the job's last error was a cascade rather than the cause.
   **A failing DSP/state self-test does NOT skip pluginval, and that is the decision, not a side
   effect.** The producer step is `strip`/`build`/`package`, none of which depends on `tests`, so a
   red self-test leaves the binary intact and the format-conformance gates still report. One run
   therefore yields the whole picture — a behavioural regression and a conformance regression are
   different defects and are worth knowing about together — at the cost of two extra pluginval runs
   after a genuinely broken build. The customer uploads are unaffected: they gate on `tests`, so a
   failed self-test still blocks the artifact. **Reviewed and confirmed by the maintainer
   (2026-08-16); treat it as settled rather than as an open review item.**
   **On macOS the gates run after packaging**, against `dist/Anamorph-macOS/`, so they see the
   stripped and ad-hoc-signed bundles the artifact is uploaded from. They used to run before it, and
   every pass then described a bundle that `strip -x` and `codesign --force --deep` rewrote
   immediately afterwards. The trade is stated rather than discovered: a *packaging* failure now
   skips validation, which is the same trade Linux already makes and for the same reason — a
   half-packaged bundle is in a state nobody ships. The uploads are unaffected; they gate on
   `tests` + `package` and never on pluginval, so a validation-only failure still yields a beta
   artifact.
   **macOS also validates the AU**, at the same strictness, in the same two modes, ×3 each. It is the
   one format that exists on exactly one platform and the only one the native macOS AU host and GarageBand load, and
   until this landed the gate ran against the VST3 alone on all three OSes — so the AU shipped to
   the native macOS AU host users having passed no automated validation at all. The `.component` is **installed** into
   `~/Library/Audio/Plug-Ins/Components` first (and `AudioComponentRegistrar` killed to force a
   re-scan) because macOS resolves Audio Units through the AudioComponent registry, which only knows
   about bundles under a Components directory: a `.component` outside one can report zero plugin
   types however correct it is. The AU steps gate on that **install** (which itself gates on
   `package`), the VST3 steps on `package` directly, so neither format can hide the other's result.
   A final step removes the installed copy again, so reproducing the sequence by hand does not leave
   a plug-in behind in a real `~/Library`.
   **Windows** additionally runs with `--skip-gui-tests`:
   the GPU-less/headless `windows-latest` runner cannot host the editor GUI tests (environmental, not a
   plugin defect — the editor validates on Linux + macOS; see KI-007). This skips one *test category*
   on one runner, distinct from the mode-level "never skip" rule above; all non-GUI tests still block.
7. **Stage + upload artifacts** (`actions/upload-artifact@v7`) — per platform: the public
   `Anamorph-<OS>` loose-file artifact (also the source `release.yml` archives the release
   zip from) and a separate `Anamorph-<OS>-debug` artifact (crash-symbolication
   material; never mixed into the public one). All staging is strict: no `|| true`,
   `if-no-files-found: error`.
   **Customer uploads are fail-closed**: each requires the DSP self-tests AND its own
   strip/staging/packaging step to have succeeded, and the staging steps self-validate (no symbol
   table, no debug files in the public copy). A pluginval-only failure still uploads beta artifacts;
   developer `-debug` artifacts survive packaging failures.
   On macOS "the DSP self-tests" is **both** self-test steps: the native arm64 run and the x86_64
   run under Rosetta each gate the `Anamorph-macOS` artifact and the `.pkg`, because the product
   ships as one universal binary and the arm64 run alone is half its behavioural gate. The separate
   Test 69 evidence upload must also succeed. The
   `-debug` (dSYM) upload is unaffected, per the developer-artifact rule above.
   Two gating details are **step outputs rather than step outcomes**, deliberately. The Windows
   staging step emits `public_ok=true` at the moment the public copy is assembled and purged —
   before the developer-side PDB work that can abort — and the customer zip and the installer gate on
   *that*, not on the whole step: a purely developer-side symbol problem previously withheld the
   Windows beta artifact and its installer, while macOS treated the same class of failure as
   best-effort. The two platforms had opposite policies for one situation; this is the macOS policy,
   applied to Windows. Symmetrically, the Linux strip step and the Windows staging step each write
   `debug_artifacts=true` **last**, and the `-debug` uploads gate on that instead of on "the step was
   not skipped": both create their debug directory at the top of the step, so an abort part-way
   through would otherwise fire the upload against a directory that exists and may be empty, failing
   a *second* time on `if-no-files-found` and burying the real error under a cascade.
8. **Installers (0.9.0)** — the Linux zip itself carries `install.sh`/`uninstall.sh`
   (per-user install by default, system-wide on request, since 0.9.3; `release.yml`
   restores and then fail-closed-verifies their executable bits when it archives the
   release zip). After the Windows/macOS staging steps, a separate packaging step builds the
   user-installable installer from the same validated staging dir (Windows Inno Setup
   installer — component selection + dual-path destination page — via the preinstalled
   `ISCC.exe`; macOS `.pkg` with component selection via `packaging/macos/build-pkg.sh`,
   self-checked for components + customize attributes). Uploaded as
   `Anamorph-<OS>-installer` artifacts under the same fail-closed gate as the customer
   zips (tests + own step outcome). See `PACKAGING.md` §Installers.

Evidence [Verified]: `.github/workflows/build.yml`; `scripts/run-pluginval.sh`; `scripts/run-pluginval.ps1`.

## Validation is uniform and blocking on every platform

Each of Linux, Windows and macOS runs the SAME gate — pluginval at
`ANAMORPH_PLUGINVAL_STRICTNESS`, deterministic ×3 **and** randomise ×3 — and **all are blocking**.
macOS runs it **twice over**, once per format (VST3 and AU), and then **again on native Intel**
(`macos-intel`, both formats, both modes): a fourth job running half a gate would have made the
heading above false, and `randomise` draws a fresh seed per run, so on Intel it pushes values
through Intel-generated code on an Intel FPU — an (architecture × value) space neither the Intel
deterministic run nor the arm64 randomise run reaches. Linux runs headless under `xvfb`. The
`--randomise` mode randomises test order to surface order-dependent defects a fixed-seed run can
miss; the fixed seed (nonzero — see step 6) seeds the RNG the tests themselves draw from, so the two
flags are independent rather than two spellings of the same thing.
Evidence [Verified]: `.github/workflows/build.yml`.

### Reading a pluginval verdict (a crash is not an exit code)

The gate is uniform, but the *reading* of a failed pass was not until 2026-09-06. A pluginval step
now prints one of three things, and which one is decided by `classify_pass_exit` in
`scripts/run-pluginval.sh` from the host, the exit code **and** pluginval's captured output:

| The step says | What happened | What CI does |
|---|---|---|
| `PASSED …` | exit 0 | next pass |
| `FAILED … real validation failure, not a crash.` | a genuine conformance defect — or a pluginval **timeout**, which also exits 1 and is separable only by its `*** FAILED: Timeout after` line | fails the job at once, on every platform, with pluginval's own exit code |
| `CRASHED …` / `crashed … Retry n/3` | a signal death (exit ≥ 128), or a signal **pluginval trapped itself** — on macOS that is exit **9** plus `pluginval received <signal>, exiting immediately` | 3 attempts on Linux (the X11 XEmbed flake, RISK-004), 1 everywhere else; still a failure after them |

**Why the exit code alone is not the answer.** On Linux a crashing validator is killed by the
signal, so the shell reports 128+N. On macOS pluginval installs its own handler for SIGFPE, SIGILL,
SIGSEGV, SIGBUS and SIGABRT — `kill9WithSomeMercy` in `Source/CommandLine.cpp`, `#if JUCE_MAC` in
both the definition and the `CommandLineValidator` constructor that installs it — which logs that
line and calls `std::_Exit (SIGKILL)`. SIGKILL is 9, so a macOS crash arrives *below* the old 128
threshold and was announced as a plug-in that failed validation. Observed on
[PR #141](https://github.com/skyRolly/Anamorph/pull/141) (run 34019453055, job `macos`, AU randomise
pass 2/3): all 25 tests passed, pluginval printed `SUCCESS`, and only then did a
`std::bad_function_call` after test completion produce `(exit 9) -- real validation failure, not a
crash.` The line is matched on **every** host, not on Darwin alone, because gating proof of a crash
behind a platform check is the defect itself; a bare exit 9 counts only on Darwin, where it is that
handler's signature and pluginval otherwise exits 0 or 1.

The pass output is `tee`'d with `2>&1` so the classifier can read it — load-bearing, since pluginval
installs no `juce::Logger` and the line reaches `stderr` — and the verdict comes from
`${PIPESTATUS[0]}`, pluginval's own code, never the pipeline's. **The retry policy did not change**
(3 on Linux, 1 elsewhere), and Windows needs no counterpart: nothing installs that handler there,
and an abnormal exit still carries its Win32 exception code, which `run-pluginval.ps1` already calls
a crash. `run-pluginval.sh --self-test` proves the decision live in `source-lint` and in
`scripts/preflight.sh` — 22 cases over recorded strings and a stand-in validator, including the
verbatim tail of the run above. Evidence [Verified]: `scripts/run-pluginval.sh`;
`scripts/run-pluginval.ps1`; `docs/procedures/TESTING.md` §What counts as a crash.

Build 1957 repeats this post-SUCCESS AU abort on native Intel (run 41005362987,
job 123898933769, randomise pass 2/3, seed `0x3e1c70`). The retained tail does not
establish whether the throw originates in pluginval, a framework or the plug-in.
The branch-scoped `au-teardown-diagnostic.yml` initially reconstructs that source,
then reuses its hash-verified retained AU and the locked validator for a native
Intel macOS 26 comparison. The ordinary macos-intel gate still runs on macOS 15.
The LLDB observer's actual empty-function canary must stop at the first typed throw
before AppKit unwinds its caller. The same AudioToolbox CAEventReceiver throw is
now observed on both OS generations, so the label comparison did not establish a fix.
It changes no ordinary gate or retry. See
`worklogs/CI_1957_NATIVE_INTEL_AU_TEARDOWN.md` and `scripts/diagnose-au-teardown.py`.

The comparison also compiles and runs the independent Apple-only control:

```sh
xcrun clang++ -std=c++17 -g -fblocks tests/au_listener_teardown.mm \
  -framework AudioToolbox -framework CoreFoundation -o apple-au-listener-control
./apple-au-listener-control > apple-au-listener-control.log 2>&1
./apple-au-listener-control --queued-disposal > apple-au-queued-control.log 2>&1
./apple-au-listener-control --entry-disposal > apple-au-entry-control.log 2>&1
```

It loads Apple's LowPassFilter, verifies at least one listener callback, then
executes 2000 create/notify/dispose cycles with varied run-loop timing. Exit 0
means this limited control completed, not that the pluginval defect is absent.
Exit 2 means component lookup/API setup failed; exit 3 means callback liveness
failed. A signal/abort is a control failure requiring its own stack. The native
macOS 26 run reports 13744 callbacks and exits 0 while the real AU campaign throws;
that result does not establish the product/host cause or excuse a failed gate.
The queued-disposal follow-up makes a delivery timer and a disposal timer due in
the same run-loop turn, after blocking the main thread for 25 ms. Exit 4 means
the disposal timer did not execute, so the intended ordering was not exercised.
It remains an ordering probe until a native stack establishes a reproduction.
`--entry-disposal` uses a run-loop entry observer instead of the disposal timer,
placing disposal before the loop drains queued blocks. It has the same callback
and disposal liveness requirements and exit meanings; the two disposal modes are
mutually exclusive. This probes an ordering the timer alone cannot guarantee.
The workflow passes this executable to `diagnose-au-teardown.py --apple-control`,
which observes entry, drained and queued modes under the live typed-throw debugger before the AU
campaign, using `--cycles 128` per mode and a 180-second bound (standalone default:
2000 cycles; accepted range 2–2000). Progress records every 16 cycles distinguish
slow execution from an unentered path. Logs are
`au-teardown-evidence/apple-{entry,drained,queued}.log`; `report.json` records each outcome.
The current follow-up bounds the real AU campaign to one invocation, without changing
ordinary conformance or interpreting no reproduction as a fix.
A completed entry control whose callback count remains at its initial-cycle value
proves initial delivery and disposal, not that a delivery block was pending at disposal.
The native outcomes and exact callback counts are recorded in the worklog.

The additional `tests/au_pending_block_control.mm` tests the missing enqueue boundary:

```sh
xcrun clang++ -std=c++17 -g -fblocks -DANAMORPH_PENDING_CONTROL_LIBRARY \
  -dynamiclib tests/au_pending_block_control.mm -framework AudioToolbox \
  -framework CoreFoundation -Wl,-install_name,@rpath/libau-pending-control.dylib \
  -o libau-pending-control.dylib
xcrun clang++ -std=c++17 -g -fblocks tests/au_pending_block_control.mm \
  -L. -lau-pending-control -Wl,-rpath,@executable_path -o apple-au-pending-control
./apple-au-pending-control
```

This separate Apple-only executable interposes CFRunLoopPerformBlock to queue disposal
immediately before the intercepted AudioToolbox block, with both blocks enqueued before
disposal. It sets the value with AudioUnitSetParameter and sends AUEventListenerNotify,
matching the production wrapper's event path rather than legacy AUParameterSet notification.
The observer additionally traces at most 16 CF enqueue callers in this executable.
The AU remains alive while the original block runs. A bounded rendezvous handles
an off-main enqueue without racing the fixture's lifetime. Exit 5 means enqueue, disposal
or block return was not observed; exit 3 still means initial callback liveness failed.
`--pending-control ./apple-au-pending-control` first runs `--no-enqueue-hook`, requiring
exact inferior exit 5, then observes the armed fixture. Logs/report retain both outcomes.
Pass `--pending-library ./libau-pending-control.dylib` too; the observer sets the
inferior's DYLD_INSERT_LIBRARIES through LLDB and records the library hash. This avoids
losing the variable in the protected launcher and keeps the interposer outside the executable.
After the listener-only case, `--dispose-unit` additionally destroys the Apple AU
before the queued block runs, matching the host's listener-then-component teardown.
Read `apple-pending-component.log` and `pending_component_control` separately.
Run 41086686014 completes both pending-block cases with eight initial callbacks,
verified enqueue/disposal/block return and clean exit 0; the disarmed control exits 5.
Thus listener and component destruction before queued delivery alone do not reproduce
the real-host throw. The cause remains unproven. The owner permits treating it as
an occasional CI failure after this investigation; RISK-017 records reopen conditions.
The pending-block library never interposes the actual validator or changes a normal gate.
Original build logs live under retained/. The workflow's path filter skips unchanged
diagnostics on documentation-only pushes. TESTING.md describes the same interpretation.

### The Clang warning baseline

The Clang gate asserts **no new** first-party warnings, not **zero**. The tree carries 17 distinct
first-party Clang warning sites:

| Count | Flag | Path |
|---|---|---|
| 1 | `-Wfloat-equal` | `src/dsp/ChorusEngine.cpp` |
| 1 | `-Wfloat-equal` | `src/dsp/HaasProcessor.cpp` |
| 3 | `-Wfloat-equal` | `src/dsp/VelvetNoise.cpp` |
| 4 | `-Wmissing-prototypes` | `tests/state_tests.cpp` |
| 1 | `-Wshadow` | `src/PluginProcessor.cpp` |
| 1 | `-Wshadow-field` | `src/PluginEditor.h` |
| 2 | `-Wsign-conversion` | `src/dsp/ScopeBuffer.h` |
| 3 | `-Wswitch-enum` | `src/dsp/AnamorphEngine.cpp` |
| 1 | `-Wunused-but-set-variable` | `tests/dsp_tests.cpp` |

Fourteen of them are older than the job. **Three are not, and they were added deliberately in 0.9.5**
— the A7-9 fixpoint gates in the three DSP modules (`ChorusEngine`, `HaasProcessor`, and the third
`VelvetNoise` site). Each is an exact `==` between two floats, which is precisely what the gate they
implement asks: *can this glide still move?* An epsilon there would be the defect, not the fix — and
`VelvetNoise` has carried the same idiom for its density glide since long before the gate existed,
which is what the two pre-existing entries on that file are. `docs/architecture/PERFORMANCE_BUDGET.md`
(the A7-9 entry) carries the reasoning; that is what "read the diff, and the diff is the review"
means in practice for this file.

Clearing the rest means renaming a member across the editor, adding cases to engine switches and
changing float comparisons in DSP code — source work that belongs in its own review under
`DSP_POLICY.md`, not in a CI change. The alternatives were both worse: a job that lands **red**
teaches everyone to ignore it, and a job that **cannot fail** is not a gate. So the accepted set is
pinned in `scripts/clang-warning-baseline.txt` and anything above it fails.

**The baseline is a debt list, not a permission list.** It is keyed on `(path, flag)` with a
distinct-site count — deliberately **not** on line numbers, which drift on every unrelated edit above
a warning; a baseline that failed on changes introducing nothing would get regenerated blindly, which
accepts whatever else appeared alongside. The count is what stops a file that already has one
`-Wsign-conversion` from absorbing a second for free. A count that **falls** is a `::notice::` asking
for the file to shrink, never a failure — the commit that fixes a warning must not be the commit that
goes red. Regenerate with `--write-baseline` and **read the diff**; that diff is the entire review.

**The baseline describes one compiler, and the compiler is pinned.** Which diagnostics Clang emits is
a property of the major version — `-Wshadow-field`, `-Wsign-conversion` and
`-Wunused-but-set-variable` have all moved between majors — so counts taken from one say nothing
about another. Left unpinned, the reference point was whatever `ubuntu-latest` resolved `clang` to
that week, and a runner-image bump would have failed the gate on a push that changed nothing in the
tree: the same defect the "never key on line numbers" rule exists to avoid, one level up.
`ANAMORPH_CLANG_VERSION` in `build.yml` is the single authority for the major; each consuming job installs
`clang-<n>`/`lld-<n>` and configures with `clang-<n>`/`clang++-<n>`; `sanitizers` uses the same major,
which also lets it name `libclang-rt-<n>-dev` directly instead of scraping `clang --version` for it.
The baseline records the major in a `# clang-major:` line and `--clang-major` **refuses to run** when
the two disagree — exit 2, the code meaning *the check* could not run, not the 1 meaning the tree
regressed. An unrecorded version is refused for the same reason a wrong one is: it cannot be
confirmed to describe this compiler. Bump the pin and re-baseline in the **same** change.

**The pin is 22 — upstream stable — and it comes from apt.llvm.org.** The rule is *upstream stable*,
not *newest* and not *whatever Ubuntu packages*. Ubuntu's own archives stop at `clang-20` for noble,
the userspace retained for the test-only TSan container. The `linux` and `tsan` hosts select `ubuntu-24.04` (Accepted ADR-0073); other Ubuntu hosts still float. The toolchain is installed by
`scripts/setup-llvm-apt.sh` from **apt.llvm.org** — upstream's own Debian/Ubuntu channel. Ubuntu's
packaging boundary is a fact about Ubuntu's release process, not about this project, and it is not
allowed to hold the warning gate, the sanitizer host and — since ADR-0030 — the shipped Linux compiler
majors behind upstream. ADR-0028 carries the rule and the options it rejected (including the
intermediate 20 step and its mistaken reading of 21/22 availability).

**"Upstream stable" is now ASSERTED, and 23 is what forced that.** apt.llvm.org publishes rolling
BRANCH builds, so a `-N` suite can serve a commit from before N's release under a version string that
already reads like the release. `setup-llvm-apt.sh` therefore carries an upstream **release identity**
per major — the full version plus the `llvmorg-<version>` tag's commit — refuses a major it has no
identity for (exit 2), and reads the build commit from **four** sources — `clang --version` and the
installed version of each of the three packages. Every source carrying a commit must agree, at least
one must carry one, and it must be that tag's; anything else is exit 1. A compiler whose `--version`
omits the commit is therefore still verifiable from package metadata, and one for which **no** source
carries it fails **closed** rather than passing on a version string. `--self-test` proves that decision
function in `source-lint`. noble-22 passes because it is built from `ca7933e47d3a`, which **is**
`llvmorg-22.1.8^{}`.
**23 does not**: LLVM 23.1.0 released 2026-08-25 (tag commit `ea7d852a`), and on 2026-08-30 every
apt.llvm.org `-23` suite — noble, resolute, bookworm, trixie — still carried
the same commit `55feb0a3b6b7` (noble's package is
`1:23.1.0~++20260818083557+55feb0a3b6b7`; the rest differ only in build timestamp), built 2026-08-18 —
**49 commits before** that
tag, while no Ubuntu series publishes `clang-23` at all. **ADR-0033** carries the measurement, the
deferral and the single condition that lifts it.

### The GCC warning baseline

A second warning gate looks redundant next to the first, because
`juce_recommended_warning_flags` picks its set by **compiler ID** and Clang's set is strictly the
larger one. It is not redundant, because *larger* is not *a superset*. GCC reports two classes Clang
structurally does not:

| Count | Flag | Path |
|---|---|---|
| 1 | `-Wshadow` | `src/PluginParameters.cpp` |
| 1 | `-Wshadow` | `src/PluginProcessor.cpp` |
| 1 | `-Wmisleading-indentation` | `src/dsp/AnamorphEngine.cpp` |

Clang's `-Wshadow-all` does **not** report a parameter or local shadowing a member outside a
constructor, and Clang has no equivalent of `-Wmisleading-indentation` at all. (`src/PluginProcessor.cpp`
appears in *both* baselines under `-Wshadow`, for **different** sites — the counts are per `(path, flag)`,
not per line, so that one shared filename is a coincidence rather than duplicated coverage.) All three
sites are benign today and the gate does not ask for them to be fixed; it exists so the **next** one
fails the push that introduces it, on the cheapest runner in the matrix.

**The gated set is deliberately narrow, and the two exclusions are the interesting part.**
`-Wshadow`, `-Wmisleading-indentation`, `-Wduplicated-cond`, `-Wduplicated-branches` and
`-Wlogical-op` are in. The last three produce **zero** first-party hits today and are gated precisely
because of that: they cost nothing now and guard classes only GCC can see. Two are out:

- **`-Wnull-dereference`** produced four first-party hits, all of the "potential null pointer
  dereference" kind GCC emits after inlining when it cannot prove a branch unreachable. A four-entry
  baseline of unprovable warnings is the shape that trains people to regenerate a baseline without
  reading it — and the baseline diff *is* the review. It is also the one flag in the candidate set
  whose answer would depend on link-time inlining decisions in an `-flto` job.
- **`-Wmismatched-new-delete`** is a false positive **by construction** here.
  `tests/AllocationGuard.h` replaces the global `operator new`/`delete`; GCC attributes an
  allocation to the replaced `operator new[]` and does not follow it through to the `std::malloc`
  that actually produced the memory, so it reports `free` on "new[] memory" however the deallocators
  forward among themselves — verified **both** ways, by funnelling every deallocation through
  `::operator delete` and by calling `std::free` directly.

The flags are **not restated in the workflow**: the configure step asks the script for them
(`check-gcc-warnings.py --print-flags`), because a flag present in the build but unknown to the gate
is a warning nobody counts, and a flag known to the gate but absent from the build is a baseline
entry that can never be reproduced. None of the five affects codegen, so the LTO objects that job
exists to test are byte-identical with and without them, and all five are **front-end** diagnostics,
so `-flto` neither hides nor invents any of them.

**The comparison, the file format and the failure semantics are the Clang gate's**, restated rather
than imported so an edit aimed at one cannot break the other: structural path classification (resolve
the path, reject anything under `_deps`, require `src/` or `tests/`), `(path, flag)` keys with a
distinct-site count and no line numbers, a falling count as a `::notice::` and never a failure, an
unparseable baseline as exit 2, and `scripts/gcc-warning-baseline.txt` as a debt list rather than a
permission list.

**The compiler is pinned, and so is the image.** `-Wmisleading-indentation`'s heuristic and
`-Wshadow`'s treatment of members have both moved between GCC majors, so the counts mean nothing
against another one; the baseline records `# gcc-major:` and the gate exits 2 rather than 1 when the
two disagree. The *supply* differs from Clang's, though, and that decides the
mechanism. Clang comes from apt.llvm.org because upstream packages it there; the GNU project ships
only source, leaving packaging to distributions. **No package source ships a released GCC 16 for any
runner-available Ubuntu**: noble stops at `g++-14`; `ubuntu-toolchain-r/test` carries only a trunk
snapshot (`16-20260315`) and Ubuntu 26.04 the same class (`16-20260322`), both predating the 16.1
release; stable 16.2.0 exists in `apt` only for an unreleased Ubuntu series. Those snapshots are the
"newest, not stable" that ADR-0028 rejected for Clang 23, so the mechanism is the **official upstream
toolchain image** on `linux-lto-tests`.

**The tag floats on the major, and that is deliberate.** `gcc:16` resolves to the newest 16.x the
image publishes, so patch releases arrive without a commit here. This is the one weak pin in the
file, and it is weak because GCC is now a *compatibility checker* rather than the shipping toolchain
— a checker wants the newest 16.x automatically; a shipping toolchain must not. Nothing downstream
needs the patch: `gcc-warning-baseline.txt` records the **major**, and the job asserts the major
(`g++ -dumpversion`) rather than a full version, so 16.2 → 16.3 is silent and a 17 would be loud.

What the move cost the baseline was **measured, not assumed**, with clang-20 kept as the control: the
same three targets built from one tree under 20 and 22 emit a `diff`-identical **52-instance** warning
census, and `--write-baseline` at 22 reproduces all **7 entries / 14 sites** unchanged — so the only
line that moved in `scripts/clang-warning-baseline.txt` is `# clang-major:`. The same census also
matches Clang 18's, so this tree's accepted set has now been stable across three majors. Both suites
pass under the clang-22 build (140 and 894 checks) and again under its sanitizer build; the LTO
`Anamorph_VST3` link and `check_linker_flag`'s lld probe are green at 22
(`clang++-22 -fuse-ld=lld` resolves to `/usr/lib/llvm-22/bin/ld.lld`, LLD 22.1.8); and
`--compile-canary` still rejects the explicit `SIMDRegister` form.

**`-fsanitize=vptr` is now named explicitly, and that is coverage preserved rather than added.** Clang
21 removed `vptr` from the `-fsanitize=undefined` group, so the bare `address,undefined` the
`sanitizers` job used to carry would have silently stopped checking bad downcasts and bad vtables the
moment the pin passed 20. Reproduced rather than taken from a release note: one bad-downcast program,
`-fsanitize=undefined`, clang-20 reports *"downcast of address … which does not point to an object of
type 'B'"*, clang-22 reports **nothing**, and `-fsanitize=undefined,vptr` restores it on 22. It needs
RTTI, which this project never disables — so it is named on the **C++ compile flags only**. On a C
translation unit it is dead (a C TU emits the same `__ubsan` reference count with and without it), and
this job compiles 19 of them from the C sources JUCE vendors; clang-22 accepts it there silently, but
the driver already hard-errors on `vptr` + `-fno-rtti` even in C mode, and this job fails closed at
configure time rather than degrading.

The costs, stated so they are not discovered later. A **third-party apt source** is now in the two
Clang jobs. Its trust surface is narrowed three ways rather than merely acknowledged: the signing key is
fetched over HTTPS **and pinned by identity** — the keyring must hold *exactly one* primary key and it
must be `6084F3CF814B57C1CF12EFD515CF4D18AF4F7421` (*Sylvestre Ledru — Debian LLVM packages*), because
`signed-by=` trusts every key in the file — so a rotated, substituted or appended key fails the job with
a specific message rather than being trusted silently; `signed-by=` scopes that key to this one suite; and the
install is **fail-closed** — if apt.llvm.org is unreachable those two jobs fail saying so, while the
three *shipping* build jobs never touch it. The install is 15 packages / 155 MB / **17.8 s** measured on
a 4-core box, against 14 / 113 MB / 10.9 s for clang-20 from the stock archive and a no-op for the
preinstalled clang-18.

**Reproducibility is weaker than the stock archive, and that is the real trade.** apt.llvm.org
publishes *branch builds*, and the version string alone does not say which commit — noble-22 is
`1:22.1.8~++20260714014902+ca7933e47d3a-…` and the leading `~` makes it sort *below* a hypothetical
`1:22.1.8-1`. Suites are rebuilt while their branch is open and freeze once it closes, and the pool
keeps **only the current `.deb` per architecture** — which is also why an exact *package-version* pin
is not merely unenforceable here but impossible: it would stop resolving the next time the suite is
rebuilt. What IS pinnable is the compiler's own identity, and since ADR-0033 that is what the install
asserts: `ca7933e47d3a` is `llvmorg-22.1.8^{}`, so this suite serves the **release commit**, not merely
a build of its branch. **22.x is closed** (22.1.8 is upstream's newest 22 tag), and the mirror shows
it: noble-22's index has not moved since 2026-07-30. So the pin rests on a frozen suite carrying a
released compiler, and a rebuild from any other commit fails the install rather than passing silently.
One gain, too: apt.llvm.org publishes noble-22 for `amd64 arm64 s390x`, so a future
`ubuntu-24.04-arm` Clang job could install it — `clang-20` from the stock archive (amd64/i386 only)
could not.

**If you re-check apt.llvm.org and it seems to disagree, trust upstream's release page over
apt.llvm.org's own bookkeeping — and trust the PACKAGE over both.** On 2026-08-30 the site's homepage
still called 23 the development branch and `llvm.sh` still read `CURRENT_LLVM_STABLE=22`, five days
after 23.1.0 shipped, with no `llvm-toolchain-noble-24` suite published. Both lag, so llvm.org's
*Latest LLVM Release* banner and the per-release documentation at `releases.llvm.org/<version>/` decide
what upstream stable IS — the same resolution ADR-0028 reached when those two apt.llvm.org proxies
disagreed with each other. But "a release exists" and "this mirror serves it" are different questions,
and ADR-0033 is the round that learned to ask the second one: the `.deb`'s embedded build commit is the
only source that answers it, and it is now asserted at install time.

**The one upstream default worth naming, because it is a silent one.** Clang ≥ 20 turns on distinct
TBAA tags for incompatible pointers by default, which upstream says "may silently change code behavior
for code containing strict-aliasing violations" (`-fno-pointer-tbaa` disables it). *When this was
written* the job was not a shipping compiler — the Linux artefact was GCC's — but it was a *detector*,
so a codegen change here was worth having looked at rather than assumed away. **Since ADR-0030 the
clause no longer holds and the concern is larger, not smaller: this compiler ships the Linux
artefact.** The measurement below stands as taken: both suites pass under the clang-22 Release build
(140 + 894) and again under its ASan+UBSan+vptr build with `halt_on_error=1`, and the diagnostic set
did not move. The ABI changes in 20, 21 and 22 (Itanium construction-vtable mangling; larger records
returned in memory; the MSVC-ABI destructor change) cannot reach this pipeline: every job builds its
whole tree, JUCE included, from source with one compiler, so there is no mixed-major link anywhere, and
the MSVC-ABI item belongs to a compiler this project does not use on Windows.

**The baseline held still because the tree trips none of the new checks, not because the compiler
stood still.** Clang 21 and 22 add 51 and 26 new warning flags respectively and escalate three
diagnostics to error-by-default (chained comparisons and comparison fold-expressions in 21,
`-Wincompatible-pointer-types` in 22). The build log was checked for the ones most likely to reach
JUCE-style code and none appears: `-Wunnecessary-virtual-specifier`, `-Wcharacter-conversion`,
`-Wexperimental-lifetime-safety`, and the new default-on `-Wgcc-install-dir-libstdcxx` — that last one
is worth naming because it fires on images carrying several GCC toolchains, which this one does
(12/13/14). One loss is real but forward-looking: Clang 22 **removes
`-Wperf-constraint-implies-noexcept` from `-Wall`**, which cannot fire while nothing here is annotated
`[[clang::nonblocking]]`, and must be enabled explicitly if that ever changes.

**The standard library does not move with the pin.** Both clang-20 and clang-22 select the same
libstdc++ on this image (`Selected GCC installation: …/13`), so a Clang major bump changes no C++23
*library* surface here; that follows the runner's GCC, not `ANAMORPH_CLANG_VERSION`.

**Only judge a baseline against a FULL build.** A count also falls when the log simply lacks the
translation unit that carries the warning, which is what an incremental rebuild produces — ninja
recompiles only what changed. CI always builds from a fresh checkout, so its log is complete; a local
`cmake --build` after a one-file edit is not, and shrinking the baseline from one of those deletes
entries for warnings that are still in the tree. The notice says so; `rm -rf build-clang` first if
you intend to act on it.

### Evidence anchors

`source-lint` runs `scripts/check-citations.py --check --base <rev>` over every `file.cpp:NNN`
citation in `docs/` and the root Markdown whose path is listed in the script's `TRACKED` tuple —
every root-spelled source path the documents currently cite, 184 anchors at the time it landed.

**`--self-test` runs first, and this is the checker that most needs one.** The other three lints
report; this one also **rewrites** governed documents under `--fix`, so a defect does not merely miss
drift — it replaces a correct anchor with a wrong one and prints success. It has done that four
times (a `rev:`-qualified anchor reaching the ownership test, a compound citation left internally
contradictory, one span applied twice, a provenance sentence wrapping the sibling product's range),
and each is now a case in the self-test, in the direction it failed. The cases drive the real
ownership test, the real citation pattern, the real diff line-map and the real span rewriter over
synthetic input, so the run needs no base revision and cannot be satisfied by a clean tree.

**What it compares against.** On `push` (the normal path) the base is `github.event.before`, the
branch's previous tip: **one push of drift at a time**, which is sufficient only because every push
is checked — hence no `needs:` on the job. A first topic-branch push uses its
merge base with the fetched default branch when available. That keeps
citations and source edits together across multiple commits. With no usable
base, the job retains the `HEAD~1` fallback and notice. This includes an
unavailable force-push predecessor. On a **fork** pull request it uses
`base.sha` through `git merge-base`.

The checker reads the working document and its Git baseline before reusing
parsed citations for equal decoded text. The source-line maps, role of the
unreplaced Git view, and `--check` and `--fix` outcomes retain their existing
rules. The same source-lint job runs the complete bounded self-test before
the citation check.

**What it can and cannot do.** It detects that a citation no longer points at the same *text* it
pointed at in the base — the whole "an edit above shifted it" class. On its own it cannot tell you an
anchor was aimed at the wrong code to begin with, so anchors outside the set below are *adopted*,
not audited, and a clean run means none of them **moved**.

**Since 2026-08-21 that hole is closed for the anchors that say what they point at.** A citation
written in this repository's own convention carries the symbol beside the line number —
`` src/PluginProcessor.cpp:315-332 (`updateLatency`) `` — and the checker now reads that gloss and
asserts the token is in the cited lines. It needs no base revision, because it is not a question
about drift: it asks whether an anchor lands on what its own document says it lands on, in the tree
as it is now. Exactly two gloss shapes are claimed — one backticked identifier, or one double-quoted
source string, alone in the parentheses — so prose like `(24 Hz timer)` asserts nothing rather than
having an assertion invented for it.

It is **opt-in per document** (`GLOSS_CHECKED_DOCS`), and the list names documents rather than
anchors so it holds no line numbers and cannot itself go stale. Fourteen documents are in it — the
eight architecture documents, and the six that assert the JUCE pin — carrying 60 glossed citations,
13 of which land on a `VERSIONED_LINES` guarded line and are therefore compared to the value that
line ASSIGNS, by the entry's own matcher, rather than by the containment test the other 47 use.
That distinction is the 2026-09-18 correction: containment let a document claiming `9.0.2` resolve
against a source reading `9.0.20`, so a second, updated document could satisfy the line's watcher
while the first stayed stale and the run went green. Measured when it was written (seven documents then): 20 glossed
citations across them, **5 firing, all 5 genuine
defects, 0 false positives** — anchors that were fully qualified, parsed, and green at 342/342 while
pointing at unrelated code (`ScopedNoDenormals` cited 10 lines early, `isBusesLayoutSupported` 53,
`applyAutoGain` 53, `updateLatency` 10, and a Vectorscope sentence cited at 18-20 that lives on 21).
Repo-wide the same extraction fires 10 times, 9 genuine and 1 false, which is why it is opt-in.
`--fix` deliberately does **not** repair one: it re-anchors by the line map, which would carry a
wrong aim to a new line and change nothing about the aim.

`docs/architecture/SIGNAL_FLOW.md` **joined the list on 2026-08-22**, and how it got there is the
argument for the whole mechanism. It carried two qualified anchors and **33 bare ones** that no run
had ever seen — in the document that records DSP signal order, a `CLAUDE.md` hard-stop class. Sixteen
of them sat inside an ASCII diagram, where a 26-character path would have destroyed the column
alignment the diagram exists for; so the line numbers moved **out of the diagram** into a stage table
beside it and came back path-qualified. The diagram kept the order and the symbol — what it is for,
and what does not rot. The gate now sees **40 anchors there where it saw 2**, 23 of them glossed and
content-checked.

**`--fix` now reports the declarations it invalidates** (2026-08-18). A `DELIBERATE_REAIMS` entry is
a claim about a *spelling*, and a re-anchor can quietly falsify it: the anchor an entry names drifts
for an unrelated reason — an edit to the **cited** file — `--fix` re-anchors it correctly, and the
entry is left naming a string the document no longer contains, excusing nothing. Section 9 of the
self-test already fails on that, and that gate holds; what it could not do is tell the person who
caused it. It runs in CI, minutes later, in a different job, and knows only that an entry is dead —
while `--fix`, which killed it, is holding the replacement spelling. It now prints that spelling as
a `::warning::` at the moment of the rewrite. Observed twice in one change set (edits to
`run-pluginval.sh` and `CMakeLists.txt` moved anchors six entries named), and verified live
end-to-end: shifting `run-pluginval.sh` by one line produced a warning naming the replacement
spelling exactly (`update it to scripts/run-pluginval.sh:<the shifted line>` — the literal number is
left out because this is an illustration, not a citation, and a governed path with a number here
becomes a rewrite target of the very tool the sentence describes). A warning rather than an error, because `--fix`'s job
is to repair drift and refusing to do it because a declaration will need an edit would leave **both**
problems in place.

**When you re-anchor deliberately** — moving an anchor onto the code it should always have named —
the tool cannot distinguish that from drift, and the gate goes red on the commit that *fixed* it.
A line whose CONTENT changes on its own schedule is a different case and has its own table:
`VERSIONED_LINES` covers `CMakeLists.txt:14`, the `project(... VERSION ...)` line, whose text
changes at every release while the anchor never moves. `DELIBERATE_REAIMS` cannot express
that — it excuses a changed SPELLING, and `is_declared_reaim` returns false when the
spelling is unchanged. **That refusal alone did not stop an entry outliving its transition,
and until 2026-08-30 this paragraph said it did.** The table was keyed on ONE spelling matched
against either side of the change, so once the base caught up, every later movement of that anchor
arrived as `declared → something new` and was excused by a declaration written for a transition that
had already merged — silently, when the declared span was wide enough that the aim-check still found
its token. The key is now the **transition**, `(document, base anchor, current anchor)`, so a
declaration authorises one movement and stops matching the moment either end differs. For a `VERSIONED_LINES`
entry the base comparison is replaced by a permanent token check
(`verify_versioned_lines()`, a hard failure in every mode), it is keyed by one exact
`(path, line)` pair, and it applies only while the anchor has not moved. Both check paths -- the
paired one and the count-mismatch fallback reached when a document changes how many times it cites a
file -- go through one shared `anchor_still_right()`, because when they each carried their own copy
only one of them had the substitution, and a version bump landing beside an added citation was
reported as drift. Added for the
0.9.5 release, which was the first version bump after `CMakeLists.txt` came under the gate
and which the gate blocked; `worklogs/performance/PERF_AUDIT_0.9.5_IMPLEMENTATION.md` §4a.

Declare the pair in `DELIBERATE_REAIMS` in the **same change set** as the re-anchor, never in a
follow-up. The list is expected to return to empty: an entry stops matching once the
base carries the corrected spelling, and the next run reports it as removable — act on that only
when the base you ran against is the branch's **merge base**, which is the base that still needed it.
`--fix` re-anchors mechanically; anchors it reports as `UNMAPPABLE` (the cited lines were themselves
edited) need a human. Prose *examples* of a citation must use a path outside `TRACKED`, or they get
re-anchored too.

**Rewriting a tracked file is the other case that needs a declaration, and it is the one that bites
after a merge.** When a change set rewrites a cited source *and* re-anchors the citations into it,
every one of those anchors is `UNMAPPABLE` against the merge base — the text they named is gone, so
no line number satisfies the same-text test and `--fix` cannot repair it. Against the branch's
previous push the same anchors look clean, because that base already carries the rewrite, so the
gate is green on the branch and red on the first default-branch build after the merge. Declare them
in the same change set. The 0.9.4 round's six entries are that case, and the block in
`scripts/check-citations.py` records which region each one names.

## Artifacts

| Artifact | Contents | `if-no-files-found` |
|---|---|---|
| `Anamorph-Linux` | loose staged files (extract the artifact zip once → payload directly): stripped `Anamorph.vst3` + `Anamorph` (Standalone) + `install.sh`/`uninstall.sh` + `INSTALL.txt` | error |
| `Anamorph-Linux-debug` | `Anamorph.vst3.so.debug`, `Anamorph.standalone.debug` (split debug info) | error |
| `Anamorph-Windows` | loose staged files: `Anamorph.vst3` + `Anamorph.exe` (Standalone; PDBs removed) + `INSTALL.txt` | error |
| `Anamorph-Windows-installer` | `Anamorph-<version>-Windows-Installer.exe` (Inno Setup) | error |
| `Anamorph-Windows-debug` | `Anamorph.vst3.pdb`, `Anamorph.standalone.pdb` | error |
| `Anamorph-macOS` | loose staged files: universal stripped `Anamorph.vst3` + `.component` (AU) + `.app` + `INSTALL.txt` | error |
| `Anamorph-macOS-installer` | `Anamorph-<version>-macOS.pkg` (VST3 + AU + app components) | error |
| `Anamorph-macOS-debug` | Developer dSYMs for the VST3, AU and Standalone bundles that pass the per-bundle check (nonempty payload, matching UUID list and at least one compile unit across the slices). A partial upload can aid diagnosis on a failed run. | final job failure unless all six slices qualify |
| `Anamorph-macOS-Intel-AppKit-attempt-<attempt>` | Internal replay evidence. Exact thin State executable, build and dependency receipt, raw AppKit output, process result, optional pump trace and `SHA256SUMS`. An incomplete attempt can retain a subset. | error |

The final [symbol check](../../scripts/check_macos_lto.py) compares each
staged image and its dSYM to the matching pre-strip capture. See
[macOS Release link coverage](TESTING.md#macos-release-link-coverage).
The linker options in CMakeLists.txt:297-321 assign a distinct file
per configuration, consuming target and CPU. A missing receipt, stale
object, missing source line or partial dSYM fails the job, including
when called from the release workflow. Individual discards during
packaging still warn so the existing customer and installer upload
conditions can run independently.

Historically the [debug check](https://github.com/skyRolly/Anamorph/blob/b8092641a7e39b8a8244f25688576f3a4d23c038/.github/workflows/build.yml#L2643-L2655)
counted compile units across a whole dSYM. In the
[#322 job](../KNOWN_ISSUES.md#apple-silicon-au-validation-and-symbol-coverage-2026-12-26-utc),
`dsymutil` warned about the arm64 object and all reported compile units
were in the x86_64 slice. The [old retention directory](https://github.com/skyRolly/Anamorph/blob/555518104f02cfb8a5a0090a048792ba24354c81/CMakeLists.txt#L311-L316)
could pass the nonempty check with one file. The [#328 job](https://github.com/skyRolly/Anamorph/actions/runs/52022426603/job/160849634446)
listed a single lto.o, timestamp mismatches and arm64 object warnings,
yet accepted 48 units per bundle. The [staged images](https://github.com/skyRolly/Anamorph/actions/runs/52022426603/artifacts/17944112560)
and [developer symbols](https://github.com/skyRolly/Anamorph/actions/runs/52022426603/artifacts/17944231285)
matched by slice UUID. All arm64 slices lacked debug information and
line tables. Only the Standalone wrapper appeared among the x86_64
plugin-client roots. The five AU and VST3 entry points on each
architecture yielded no locations. All three x86_64 control addresses
and the Standalone x86_64 entry did resolve. See the [offline location
audit](TESTING.md#offline-macos-source-locations). The observation limits diagnosis of #322 and
does not establish how objects were retained or explain its abort.

#### Debug symbol coverage

The [0.11.1 release job](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/job/162995152196)
and the [integrated job](https://github.com/skyRolly/Anamorph/actions/runs/53109506499/job/164460070706)
also logged a single `lto.o`, timestamp mismatches and wrong-architecture
warnings. In both sets of three dSYMs the arm64 slices had no usable
line tables. The Intel slices had 48 compile units each, with only the
Standalone client root. The five Intel AU and VST3 entry points did
not resolve, although the Standalone entry and three control locations
did. A matching UUID and an aggregate unit count cannot establish
per-slice source coverage. Check each format, architecture and address
class separately. The logs alone do not prove which linker produced
the retained object or establish a runtime fault.

A [nonshipping comparison](https://github.com/skyRolly/Anamorph/actions/runs/53132460695/job/164531849042)
on 2027-01-01 UTC isolated a collision in a new build of `555518104f02`.
The [observer](https://github.com/skyRolly/Anamorph/blob/c9d24577bb7e6e77f9b23d1dc8aa1d1524b4b319/measure.py)
requested universal Release links in VST3, AU, Standalone order on an
Apple Silicon runner with Xcode 26.6 and ld-1267. The directory in
[CMake](../../CMakeLists.txt) did not give each link a distinct object.

- All six debug maps named the same `lto-objects/lto.o`. Immediately after
  each universal link only its Intel object remained. Extraction produced
  working Intel lookups and no arm64 line table. After the last link, the
  Intel VST3 and AU maps led to the Standalone object and all five exported
  entry lookups failed.
- Relinking the same inputs with separate output and per-format, per-slice
  LTO object paths retained six objects. All six dSYM slices matched
  their UUID and client. All 12 entry and 18 shared-function addresses
  resolved. Each slice's `__TEXT,__text` digest matched its baseline.
  This comparison does not establish whole-image or package identity.
- Withholding the VST3 arm64 object and substituting the Standalone Intel
  object broke those respective checks. The [first attempt](https://github.com/skyRolly/Anamorph/actions/runs/53131397998/job/164528508825)
  had stopped at a symbol-reader error before this comparison.

This isolates the mechanism in the controlled build. It cannot recover
missing historical data or prove the original writer schedule. Keep
production changes to the linker layout and validation under separate
review. No runtime or release gate changed.

The `Anamorph-<OS>` artifacts hold **loose files** so a downloaded artifact extracts
straight to the payload (no nested archive); the artifact transport drops Unix executable
bits on that route (`INSTALL.txt` documents the fallbacks). `release.yml` archives the
**same** trees into the published release zips, restoring those bits first and failing
closed if any expected executable is missing one — so release downloads always extract
runnable. Attribution/support files are **not** inside the packages; they ship as
release-page assets (`PACKAGING.md` §Third-party attribution).

The macOS job captures dSYMs, strips, then ad-hoc codesigns the bundles, **asserts** both arch
slices are present (not merely printing `lipo -archs` — see §Build matrix), and asserts the stripped
VST3 still exports `GetPluginFactory` — all strict (a failure fails the job; the `\|\| true`
swallowing was removed in RH-PR-2/ADR-0021).
Evidence [Verified]: `.github/workflows/build.yml`.

## Known coverage limits

Stated here rather than left to be rediscovered. None is a defect; each is a decision.

- **Every platform now validates the bytes it ships**, but by three different routes, so it is worth
  being precise about each. **Linux** strips *before* pluginval, so the gate sees the stripped `.so`.
  **macOS** validates *after* the packaging step, against `dist/Anamorph-macOS/` — the stripped,
  ad-hoc-signed tree the artifact is uploaded from — for the VST3 and the AU alike; this was not
  true until the gate was moved, and until then every macOS pass described a bundle that `strip -x`
  and `codesign --force --deep` rewrote immediately afterwards. **Windows** validates the build-tree
  bundle, and that *is* the shipped image: the staging step copies the bundle and deletes debug
  *files* from the copy, but nothing rewrites the `.vst3` module itself, so the validated and shipped
  bytes are the same. The residual asymmetry is only in what each staging self-check can assert —
  see the Windows bullet below.
- **Native Intel now runs, but not on the shipped bytes.** This limit used to read "no native Intel
  macOS runner"; `macos-intel` closed it, and what is left is narrower and worth stating exactly.
  Two things are covered and they are not the same thing: the `macos` job executes the **shipped**
  x86_64 slice under Rosetta 2 (translated, on arm64 hardware), and `macos-intel` executes a
  **separately compiled** thin x86_64 build on a real Intel CPU. Neither is "the shipped slice on an
  Intel CPU" — that would need the universal artifact carried to an Intel runner, which nothing here
  does. The residual gap is therefore a *toolchain* one, not an ISA one: the two builds come from
  different macOS images and different AppleClang majors, so an Intel defect that only the
  cross-compiler emits would be seen by neither. Both jobs are blocking, so the ISA half is gated;
  closing the last of it means uploading and revalidating the universal bundle on the Intel runner,
  which is a further step and not a substitute for either of these.
- **The Windows staging self-check is a delete-confirmation, not a property check.** It re-lists the
  debug extensions the step just deleted, so it can only fire if `Remove-Item` silently failed.
  Linux inspects ELF section headers and asserts the export; macOS asserts both slices. Windows
  asserts nothing about the shipped `.vst3` being loadable. The honest way to close it is to read
  the PE export table — the staging step already parses PE headers for the CodeView record. Do **not**
  substitute a raw byte-string search for `GetPluginFactory`: matching the name anywhere in the file
  is not evidence that it is exported.
- **`--skip-gui-tests` on Windows** skips one test category on one runner (KI-007, environmental).
- **The Clang warning gate is not `-Werror`** — see §Build matrix for why it cannot be yet, and
  [The Clang warning baseline](#the-clang-warning-baseline) for the 17 sites it currently accepts.
- **The AU is validated by pluginval rather than `auval`.** The gate hosts the `.component` through
  JUCE's `AudioUnitPluginFormat` — the same resolution path a JUCE-hosted DAW takes, and the same
  test set the other two platforms are held to. Apple's `auval` (`auval -v aufx Anmr RTec`) is its
  own conformance tool and tests things pluginval does not; adding it is a further step, not a
  substitute for this one. (The bundle it validates *is* the shipped one — see the first bullet.)
- **`ANAMORPH_TESTS_NO_FTZ=1` on the valgrind step** relaxes the denormal half of one DSP assertion,
  because valgrind emulates floating point and does not honour the CPU's FTZ/DAZ bits. NaN and Inf
  stay gated there, and every native job asserts the full check. See §Build matrix.
- **Native installation has an explicit scope** — merged Windows checks use disposable
  VMs; the installed-receipt gate uses its guarded disposable Mac. GUI/DAW and
  unexecuted component/co-installation cases remain separate (`TESTING.md`).

## Security scanning

Separate from the build/validate pipeline, four security workflows/configs run against `main`:

| File | What it does | Triggers |
|---|---|---|
| `.github/workflows/codeql.yml` | CodeQL: `c-cpp` (manual build — VST3 + `AnamorphTests`, Standalone off) + `actions`. Default query suite. Alerts are **not** filtered to repo-own code — see §Reading the Code Scanning surface. Uploads to Code Scanning **and** keeps the raw SARIF as an artifact. | push/PR to `main` (docs-only changes skipped), weekly, dispatch |
| `.github/workflows/msvc.yml` | MSVC `/analyze` (NativeRecommendedRules) → SARIF upload. Build step required (juceaide-generated files); JUCE under `build/_deps` treated as external, with one documented leak. Analyses every codemodel target, including `AnamorphStateTests`, which the build step never compiles. Uploads to Code Scanning **and** keeps the raw SARIF as an artifact. | push/PR to `main` path-filtered to `src/`, `tests/`, `CMakeLists.txt`; weekly; dispatch |
| `.github/workflows/dependency-review.yml` | Dependency Review on PRs (GitHub Actions deps only — the graph does not index CMake FetchContent). Comments only on failure. | PR to `main` |
| `.github/dependabot.yml` | Weekly `github-actions` version bumps in **two groups split by semver impact** — minor/patch in one PR (most of the volume: the `github/codeql-action` trio releases every week or two, and since every ref became a SHA pin the `actions/*` point releases land here too), majors in another, so one major cannot block every safe bump behind it. Both groups keep `patterns: "*"`, which is what holds a multi-ref family (`codeql-action/{init,analyze,upload-sarif}` — three dependency names) together. `microsoft/msvc-code-analysis-action` is **ignored**: its SHA pin carries no tag, and an untagged pin is followed to the latest *commit*, not the latest release. `cooldown` is unset — Dependabot already withholds a new version for 3 days by default. Nothing else in this repository is a Dependabot ecosystem; `DEPENDENCY_POLICY.md` §Update mechanisms says what maintains each of the rest. | weekly |

Both analysis workflows configure with `-DANAMORPH_BUILD_STANDALONE=OFF`: the Standalone format
recompiles the same translation units as VST3, so analyzing it doubles cost for zero extra
coverage. Evidence [Verified]: the four files above.

### Raw scanner SARIF artifacts

Both scanners also publish their SARIF as Actions artifacts — `codeql-sarif-<language>-<sha>` and
`prefast-sarif-<sha>`. The Code Scanning alert and check-run annotation APIs are not reachable from
every audit context; Actions artifacts are, and that is the whole reason these exist. Note the name
carries `github.sha`, which on a `pull_request` event is the merge commit, not the head commit.
Neither analysis runs a second time — each new step reads the SARIF the scanner had already written.

**The CodeQL artifact is the same bytes the dashboard got, not a richer superset.** This paragraph
used to claim it was richer, on the reasoning that `paths-ignore: build` filtered the JUCE tree out
of the alerts while leaving it in the raw file. That is wrong in both halves and was corrected on
2026-09-07: `analyze` writes `../results/cpp.sarif`, fingerprints *that file*, and uploads *that
file*, so artifact and upload cannot differ; and the filter does not apply at all (§Reading the Code
Scanning surface). Evidence [Verified]: the `Analyze (c-cpp)` job log for run 34066947393 —
`Exported results to SARIF` → `Post-processing sarif files: ["…/results/cpp.sarif"]` → `Uploading
code scanning results` → `Successfully uploaded results`, one file throughout.

**The raw scanner SARIF is kept on the same `!cancelled()` principle** the artifact gating in
§Pipeline uses — a report Code Scanning REJECTS is exactly when the raw SARIF is most worth having,
and a success gate would discard it precisely then. The two scanners need different conditions
because they are shaped differently: `msvc.yml` produces and uploads in SEPARATE steps, so its
artifact gates exactly on `steps.run-analysis.outcome == 'success'` and keeps
`if-no-files-found: error` unconditionally. `codeql.yml`'s `analyze` does BOTH, so its own outcome
cannot separate "no SARIF" from "SARIF written, upload refused": it gates on `outcome != 'skipped'`
and downgrades `if-no-files-found` to `warn` when the analysis itself failed — deliberately
avoiding the trap §Pipeline step 7 describes against the `-debug` uploads, where a second failure
on a missing file buries the real error. `warn` never publishes an empty artifact; upload-artifact
skips the upload when nothing matches.

Evidence [Verified]: `.github/workflows/codeql.yml`, `.github/workflows/msvc.yml`.

### Reading the Code Scanning surface (what each scanner actually covers)

Established by the 2026-09-07 audit against `main` @ `2ed512c6`, from the raw SARIF of both
scanners. Read this before triaging an alert: the two analyzers disagree about scope, and the
disagreement is not a defect in either.

| | CodeQL `c-cpp` | MSVC `/analyze` (PREfast) |
|---|---|---|
| Chooses what to analyse by | what the **build** compiles (`build-mode: manual`) | every target in the **CMake File API codemodel** |
| Sees `src/**` | yes, via `Anamorph_VST3` | yes |
| Sees `tests/dsp_tests.cpp` | yes, via `AnamorphTests` | yes |
| Sees `tests/state_tests.cpp`, `tests/AllocationGuard.h` | **no** — `AnamorphStateTests` is never built | yes — the target is in the codemodel (`ANAMORPH_BUILD_TESTS` defaults ON, CMakeLists.txt:27) |
| Sees `bench`/`dsp_dump`/`fuzz_state`/`realtime_*`/`tsan_canary` | no | only where the target is configured |
| JUCE under `build/_deps` | **not filtered** — all 50 results on `2ed512c6` are JUCE | filtered except one .cpp compiled into a first-party target |

**`paths-ignore` does not filter the C/C++ alerts.** GitHub documents `paths`/`paths-ignore` as
applying when a codebase is analysed *without building it* — interpreted languages, or a compiled
language under `build-mode: none`. This repository's `c-cpp` entry is `build-mode: manual`, so the
keyword is inert for it; it remains in the config only because the `actions` entry shares the block.
The consequence is concrete and must not be re-forgotten: the JUCE tree **is** extracted, **is** in
the results, and **is** uploaded, so those alerts stand on the dashboard.

**The triage rule for both scanners.** An alert whose path begins with `build/_deps/` is
third-party JUCE. JUCE is pin-locked to 9.0.4 and review-gated (`docs/policies/DEPENDENCY_POLICY.md`),
so such an alert is **accepted, not fixed here** — a JUCE change is an ADR-scoped dependency bump,
never an alert-driven edit. Genuinely removing them from the dashboard would mean relocating the
FetchContent tree outside the workspace, or post-filtering the SARIF before upload. Both are Build
System scope decisions under `ARCHITECTURE_REVIEW_GATE.md`, so neither was folded into the audit
that found this.

**Re-confirmed 2026-09-19 on `b6af84e`, over the whole retained artifact window.** Seventeen PREfast
SARIFs (every `push`/`schedule` run on `main` from `c7471d01` — the first with the artifact step —
through `b6af84e`, plus the six PR heads of the 0.9.9 series) and four CodeQL SARIFs. The head
carries **235 results**: PREfast 185 (`C6262` 169, `C26495` 8, `C26498` 4, `C28252` 4), CodeQL
`c-cpp` 50, CodeQL `actions` 0. The split above is unchanged — **every CodeQL result is JUCE, at all
four sampled commits, and on this head `src/**` draws no result from either scanner.** The analyzer version is
constant at PREfast 14.51.36256.0 across all seventeen, so a finding that appears or vanishes in
this window is a code change, never toolchain drift. `docs/procedures/TESTING.md` §Round 49 carries
the per-rule dispositions.

**A failed analysis leaves no record at all.** `msvc.yml` run 451 on `ca865f17` died in its Build
step; `run-analysis` never ran, so there is no SARIF, no artifact and no Code Scanning upload for
that head — the `if-no-files-found: error` gating protects the artifact from being empty, not the
head from being unanalysed. The next commit is the one to read. (Here `7076359`, which fixed the
MSVC-only `ssize_t` that broke the build.)

**What the raw artifacts cannot tell you.** They carry what each scanner *produced*. They do not
carry alert *state* — whether an alert is open, fixed or dismissed, and by whom. That is the Code
Scanning alerts API, and any claim about the dashboard's standing alert count has to come from
there.

### The Linux ABI floor

### The Windows-parity stack guard (`linux`)

Linux and macOS give the main thread **8 MB**; a Windows console EXE gets **1 MB**.
`AnamorphAudioProcessor` is ~138 kB and a compiler gives each of a function's sibling-scope locals
its own frame slot, so a test holding several of them overflows **on Windows alone** — and does it on
entry to the function, before its first statement. That is exactly how round 12's State test 59
failed: the suite died before printing anything, the Windows CRT's fully-buffered pipe took the log
with it, and CI reported one truncated line and no summary from the slowest job in the matrix.

The `linux` job therefore re-runs the self-test suites under `ulimit -s 1024` as a blocking step,
right after the ordinary self-tests and re-using the same binaries. It is a **proxy** — MSVC lays out
frames its own way — but it reproduces the failure it exists for, on the platform the suites are
developed on, in about a minute. The fix it points at is never "raise the limit": it is to put the
processors on the heap (`docs/procedures/TESTING.md`). Both suites additionally run with `stdout`
**unbuffered**, so a crash can no longer take the log with it on any platform.

**Both suites, since 2026-09-07.** The step used to run the state suite alone, justified by "the DSP
suite holds no processors". That is true only of `AnamorphAudioProcessor` — `AnamorphTests` compiles
`tests/dsp_tests.cpp` and nothing else (CMakeLists.txt:556-558), so it cannot construct one — and it
is the wrong test: what overflows a frame is a large automatic, not that particular class, and
`dsp_tests.cpp` declares `anamorph::AnamorphEngine engine;` as a local in dozens of tests
(:119, :189, :268, :304 …). Measured with `g++ -fstack-usage` on ninja's own compile line, the DSP
suite's largest frame is **289,440 bytes** (`testPendingDuckDoesNotSurviveActivation`,
`tests/dsp_tests.cpp:1434`) — 28% of the 1 MB reserve, against the state suite's **709,760**
(`testSettingsPublicationIsFieldLevelAndOrderedByObservation`, `tests/state_tests.cpp:22266`, 68%).
Widening the step armed a tripwire rather than introducing a failure: both binaries were verified
green under `ulimit -s 1024` first.

**Re-measured 2026-09-19 on `b6af84e`, and the anchors written in full.** The two figures above used
to read 707,824 at `state_tests.cpp:8967` — a bare filename, which `check-citations.py` does not
claim as a citation (it requires a `TRACKED` path verbatim), so the anchor drifted through eleven
merges unreported while the function moved to :21276. The state maximum is the same function and has
grown 1,936 bytes; the DSP maximum is unchanged to the byte. Nothing in either suite reaches 1 MiB:
of **1,683** functions measured across the two translation units, the largest frame is that 709,760.

**PREfast's `C6262` numbers are not frame sizes.** Its largest claim on `b6af84e` is 1,285,476 bytes
at `tests/state_tests.cpp:15566` (`runPresetSemanticsProbe`), against GCC's **284,800** for that
function — 4.5× — because /analyze sums a function's locals across disjoint sibling scopes, without
the lifetime overlap a real compiler applies. Across the 20 largest claims the overstatement runs
from 1.01× to 9.02× and never goes the other way. Use `-fstack-usage`, not the alert text, when
judging headroom. The `C6262` alerts are accepted as test-only; the control that actually holds this
line is the guard step, not the alert.

**Re-measured for the four PR #144 wheel tests (round 16)**, because those functions are new and the
figures above predate them: one `AnamorphAudioProcessor` automatic is `sizeof` 141,320 bytes, the
four real frames are **284,224 / 142,688 / 142,400 / 142,464** against PREfast's
569,696 / 432,084 / 142,296 / 426,672, and the worst of them is **27 %** of the reserve. The suite's
maximum is unchanged at 708,480 (`testSettingsPublicationIsFieldLevelAndOrderedByObservation`), which
none of the four approaches. `docs/procedures/TESTING.md` carries the per-function table.

**Re-measured for the five new claims of round 52 (ADR-0056), and DISPOSED `DO NOT FIX`.** The
`C6262` count went 169 → 174 between `4d0471d` (main) and the PR head. Diffing the *byte values*
rather than the line numbers — line anchors churn whenever a file grows, as the round-49 audit
recorded — shows **five added, none removed, and not one pre-existing value changed**, which is the
proof that the older large-stack findings in this file are historical and untouched by the round.
The five, against GCC on ninja's own compile line:

| Function | `/analyze` claim | `-fstack-usage` | Ratio |
|---|---|---|---|
| `testHostStateIsBoundedBeforeTheParser` (State test 116) | 1,142,408 | **284,192** | 4.02× |
| …its `restores` lambda | 142,776 | **141,968** | 1.006× |
| …its `slotA` lambda | 142,776 | **141,968** | 1.006× |
| `reportShape` (`--risk014-probe`) | 142,776 | **141,936** | 1.006× |
| `runRisk014Probe` (`--risk014-probe`) | 143,232 | **142,176** | 1.007× |

**The claims are re-measured on the head that carries the round's fixes**, not on the head the
findings were raised against — three of the five moved by tens of bytes as the test edits changed the
scalars around the processors (the raised values were 1,142,460 · 142,776 ×2 · 142,816 · 143,220, at
`state_tests.cpp:13862 / 13884 / 13964 / 34980 / 35010`). **None of them is resolved**, and the change
in a claim's number or line is not evidence that one was: the count is still 174, the five are still
there, and `reportShape` shrank by exactly the 40 bytes its deleted `canary` parameter occupied.

**The responsible object is the same one every row of this section names.** `sizeof
(AnamorphAudioProcessor)` is **141,888 bytes**, so it is 99.9 % of each of the four ordinary frames;
the remainder is scalars. And the outlier is arithmetic, not mystery: the test function declares
**eight** processor automatics outside its two named lambdas, 8 × 141,888 = 1,135,104, which is
`/analyze`'s 1,142,460 less 7,356 of scalars — a textbook instance of the sum-across-disjoint-scopes
behaviour described above. GCC's answer is the union of the deepest two that actually overlap:
2 × 141,888 = 283,776, plus 416.

**Why none of the five is fixed.** They are ordinary for this suite — **125 of the 1,575** functions
in the translation unit already have frames at or above 141,936, and the maximum is unchanged at
709,760 — and the control that holds the line is the guard step, which is green: both suites pass
under `ulimit -s 1024` on this head, State test 116 included, with its deepest real chain at
284,192 + 141,968 = **426,160 bytes, 41 % of the Windows reserve**. Heap-allocating the processors
would make this one test differ from a hundred siblings for no measured headroom.

**For `reportShape` it would be worse than pointless.** Its `AnamorphAudioProcessor proc;` is live on
the stack across `setStateInformation`, which is where JUCE's mutually recursive
`readNextElement`/`readChildElements` descend. Moving it to the heap hands 141,888 bytes back to that
recursion and therefore *moves the SIGSEGV depth the probe exists to measure* and ADR-0056 records.
The probe is opt-in, so the guard step never runs it; `--risk014-probe census` was run under
`ulimit -s 1024` separately and is green — `main` (80 bytes) → `runRisk014Probe` → `reportShape` is
**~284 KB, 27 %** of the reserve, and the two never nest more deeply than that.

**Re-measured for PR #156's one new claim, and DISPOSED `DO NOT FIX`.** Diffed by *byte value* across
the `prefast-sarif-*` artifacts: `main` at `659ca0a` carries 179 `C6262`, and every head of this PR
from `f155978` on carries 180 — **one added, none removed**: `Function uses '20528' bytes of stack` at
`tests/dsp_tests.cpp:7574`, `testLevelMatchEngagesAtTheLevelItMeasured` (Test 66, the F13(1b) test).
It is absent on `5f28e2b`, the commit before the test landed, and unchanged on every later head. The
other 127 claims in `state_tests.cpp` each moved by an exact multiple of **64 bytes** — one
`std::function` (MSVC's size) per stack-allocated `AnamorphAudioProcessor`, the State-test-129 seam
member this PR added (`Seams::atApplyMeasurement`); no `dsp_tests.cpp` value and no rule count moved.
`g++ -fstack-usage` on ninja's compile line measures the function's real frame at **14,480 bytes**
(`dynamic,bounded`; largest lambda 1,216) — **1.4 %** of the 1 MiB reserve, 5 % of the DSP suite's
largest frame. `/analyze`'s 20,528 is 1.42× that: it sums disjoint sibling scopes, and MSVC's
`std::function` is 64 bytes against libstdc++'s 32. The objects are the field sweep's `char verdict[5][36][48]`
(8,640 bytes, 60 % of the real frame), its `Row rows[36]` (48 bytes each here, 80 on MSVC, a
`std::function` apiece), and the other legs' local descriptor arrays and `char nm[96]` labels; the
engines are already on the heap. Test-only, green under the `ulimit -s 1024` guard step: nothing
to fix, and moving a 9 KB table to the heap would change nothing measurable.

**The A/B record's evidence (2026-09-26, `311fa70`) adds no `C6262`.** Still 180, none added or
removed: every claim that moved did so by an exact multiple of **48 bytes** — the engine's growth per
automatic (two A/B records at 16 bytes each and the matcher's 16) — and the new Test 73 and State test
137 raise none (GCC frames 8,016 and 2,592 bytes). `C26495` is unchanged. That head's two new `C26498`
findings, both on Test 73's non-finite constants (`inf`, `nan` not marked `constexpr`), are fixed at
the source in the following commit, not suppressed.

**ADR-0057's implementation (2026-09-27, `5f818da`) adds one `C6262`, disposed `DO NOT FIX`.** Diffed
by byte value against `f12cc80` (180 `C6262`, 8 `C26495`, 4 `C26498`): 181, 8 and 4 — the `C26495` and
`C26498` sets identical, no `C6262` removed, and one added: `Function uses '19136' bytes of stack` on
`testEveryInterleavingOfABulkSwapAdoptsOnlyCompleteStates` (State test 140, new). `g++ -fstack-usage` on
ninja's compile line measures its real frame at **7,392 bytes** (`dynamic,bounded`; largest lambda 352) —
**0.7 %** of the 1 MiB reserve, 1 % of the State suite's largest frame (712,320). `/analyze`'s 19,136 is
2.6× that: it counts every sibling scope's locals separately, and the function declares sixteen rigs
across its scenario scopes — 16 `Rig`s at 768 bytes (GCC's `sizeof`), 17 tallies and 7 parameter
snapshots sum to about 14.4 KB at GCC's type sizes, and MSVC's own type sizes and the temporaries make up
the rest; GCC lets the disjoint scopes share their slots. Re-audited before merge (2026-09-27): the test runs on
the main thread and starts no thread, `tests/state_tests.cpp` is compiled into `AnamorphStateTests` only
(`CMakeLists.txt:596`), never into the plug-in, and even the /analyze figure is 1.8 % of the Windows
main thread's 1 MiB, where the `windows` job runs the suite natively. Every claim that
moved did so by an exact multiple of the objects' growth: **88 bytes** per `AnamorphAudioProcessor` in
`state_tests.cpp` (the new `onSoundApplied` `std::function`, 64 bytes on MSVC; the bulk swap's two `int`s;
the engine's 16) and **16 bytes** per engine in `dsp_tests.cpp`. GCC's `sizeof` moves by 56 and 16 from
`f12cc80` to the head (its `std::function` is 32). Test-only, and the suite passes under the
`ulimit -s 1024` guard step: nothing to fix, and no suppression.

### Why the valgrind lane needs the suite's spinners paced (`sanitizers`)

`sanitizers` runs both suites twice: once under ASan+UBSan (about two minutes) and once under
`valgrind --tool=memcheck`, in a **45-minute** job (60 since 2026-09-26, see "Job timeouts").
memcheck is not just slow, it is **serialising**: it runs one thread at a time and instruments every
instruction. A state test that keeps an unpaced
background thread alive for the whole of an operation therefore hands that thread half the machine
while the thread under test sleeps in a bounded poll — and the D-2 tests do exactly that by design.
Measured on `3182e11`: the DSP suite cleared memcheck in 3 m 30 s, State tests 1–37 in about 25 s,
then **State test 38 took 5 m 05 s** (under half a second natively) and **State test 39 was still
running 30 minutes later** when the job hit its cap. The job had been dying this way since round 12;
earlier rounds masked it because a follow-up push cancelled the run first. On the PR's base
(`ac47151`) the same lane was comfortable — the state suite was 1506 checks and none of the D-2
concurrency tests existed yet.

The fix is in the suite, not in the lane: `d2::Pace` bounds a spinner's SHARE of the machine by
resting a multiple of its own last iteration's cost. The lane's command, its timeout and its
strictness are unchanged, every test still runs in it, and no environment variable makes the tests
behave differently there — see `docs/procedures/TESTING.md`. After it, State test 38 clears memcheck
in under a second and State test 39 in 6 s.

The `linux` job asserts, on the **stripped** binaries and as its **last step**, that the shipped VST3
and Standalone stay within a declared glibc/libstdc++ floor. This is a compatibility claim the
pipeline previously did not make: a Linux binary records the oldest version providing each imported
symbol, and the maximum of those is the oldest system that can load it — below it the dynamic
loader refuses before any of this project's code runs.

Nothing chose that number. It is whatever `ubuntu-latest` shipped when the binaries were linked, and
a runner-image move raises it **silently and retroactively** — the artifact stops loading on systems
it loaded on last week, with no failure in CI and no line in any diff. Measured when the gate landed:
`GLIBC_2.38` and `GLIBCXX_3.4.31`, i.e. Ubuntu 23.10+ and GCC 13+, so the artifact does **not** load
on Ubuntu 22.04 LTS. That was not a decision; it was an image move nobody saw.

The floor gained a third family, `CXXABI`, while GCC 16 was being evaluated for the Linux build
(2026-08-21). `GLIBC` and `GLIBCXX` did not move under it — the GCC 16.2 artifact still asked for
`GLIBC_2.38` and `GLIBCXX_3.4.31` — but its exception path pulled
`__cxa_call_terminate@CXXABI_1.3.15`, which libstdc++ first shipped in **GCC 14**. Reading `GLIBCXX`
alone, the gate would have reported a GCC 13 floor and passed an artifact needing a GCC 14 runtime.
A family the gate does not name cannot raise the floor loudly, so it raises it silently — and that is
the one failure mode this gate exists to prevent.

**The declared value is GCC 13's, `CXXABI_1.3.14`**, so the three families describe one runtime
between them rather than two. The shipped artifact is Clang's and needs only `CXXABI_1.3.9`,
comfortably under; the supported floor therefore stays **Ubuntu 23.10 / Debian 13**, unchanged from
before. A future move back to a compiler that emits `1.3.15` now *fails* this gate instead of passing
it, which is the point of declaring the family at all.

The floor lives in `scripts/check-linux-abi.py` and `COMPATIBILITY_MATRIX.md` defers to it rather
than restating a number. The gate does not attempt to *lower* the floor — that means an older
toolchain or a sysroot, a release-topology decision rather than a CI tweak — it makes the run that
raises it the run that fails, so raising it becomes deliberate and reviewable.

### Action refs are pinned to commit SHAs

Every `uses:` in every workflow names a **commit SHA**, with the version it corresponds to in a
trailing comment (2026-08-18). Before that, the `actions/*` refs were bare majors — `@v7`, `@v6` —
which are **mutable tags**: at the time of the change `actions/checkout@v7` and `v7.0.1` resolved to
the same commit, and nothing but the tag owner's restraint kept them that way.

The argument for pinning is not generic supply-chain hygiene, it is an **internal inconsistency**.
This repository already pins JUCE to an immutable commit SHA, and `DEPENDENCY_POLICY.md` gives the
reason in as many words: so the dependency cannot silently change under a re-pointed tag. JUCE is
source that gets compiled and never sees a credential. An action is code that executes **on the
runner with the job's token**. Pinning the weaker of the two and not the stronger was the gap.

**The cost is real and is accepted deliberately.** A bare major is rewritten only when the major
moves, so Dependabot's volume here used to be the `github/codeql-action` trio and essentially
nothing else. A SHA pin is rewritten on **every** release, so `checkout`, `cache`, `upload-artifact`
and `download-artifact` now produce updates too. The two update-type groups already in
`.github/dependabot.yml` are what absorbs that: more dependencies move, but they move together
within their semver class, so it is still at most two PRs a week. When reviewing one, **read the
version comment, not just the SHA** — the comment is the only human-legible half, and a bump that
changes the SHA without changing the comment is the shape to stop on.

`microsoft/msvc-code-analysis-action` was already SHA-pinned and stays excluded from Dependabot, for
the separate reason recorded in that file: its pin is *ahead* of the last release, so following it
would swap a documented deliberate pin for an untagged upstream HEAD.

### One composite action for the Linux setup

Seven Linux jobs opened with the same three moves — `chmod +x scripts/*.sh`, `setup-linux.sh`, then
a ccache install behind a fallback that must not fail the job. Four of them added one line for the
pinned Clang, two added a package, and the ccache block itself was **byte-for-byte identical in six
of the seven, comment included**.

That is a correctness hazard rather than untidiness. The ccache fallback is a *policy* — "an
optimization, never a requirement" — and a policy written out seven times is a policy that can hold
in six places. The round that introduced `.github/actions/setup-linux-build` is itself the worked
example: it had to add a compiler pin to exactly one of the seven copies.

The action takes two inputs (`clang-version`, `extra-packages`), both fail-closed, because a job
asks for those because it cannot work without them. What it deliberately does **not** absorb is the
per-job ccache **lineage** — the `actions/cache` key — which stays in `build.yml` because that is
the part genuinely different in every job and whose reasoning is *about* that job: which compiler
produced the objects, which build directory, and which other job it may share entries with. Folding
those into an input would turn seven readable explanations into one parameter nobody can read. The
two macOS jobs also keep their own block: `brew` and `apt` differ enough that a shared action would
be a conditional pretending to be a step. A `./`-prefixed local action is this repository rather
than a dependency, so Dependabot ignores it by design.

## Reproducing CI locally

The lint jobs need no toolchain and no build, so run them first — they are the ones that cost
seconds and catch the most:

```bash
python3 scripts/check-docs.py --self-test && python3 scripts/check-docs.py
python3 scripts/check-portability.py --self-test && python3 scripts/check-portability.py
python3 scripts/check-realtime.py --self-test && python3 scripts/check-realtime.py
python3 scripts/check-dispatch.py --self-test && python3 scripts/check-dispatch.py
python3 scripts/check-state-coverage.py --self-test && python3 scripts/check-state-coverage.py
python3 scripts/check-citations.py --self-test
python3 scripts/check-citations.py --check --base origin/main   # --fix re-anchors
python3 scripts/check-clang-warnings.py --self-test              # gate needs a clang build log
python3 scripts/check-gcc-warnings.py --self-test                # gate needs a gcc build log
python3 scripts/check-linux-abi.py --self-test                   # gate needs linked artifacts
```

`check-docs.py` reads the release tags from the checkout's own tag refs, with no network, and counts
only those this repository's `main` holds (but those cut after `HEAD`; a branch's own tag and a fork's
are no releases), so run it
from the root of a full clone that has them and `main` (the fetch the checker names, `git fetch --tags
--refmap= <remote> +refs/heads/main:refs/remotes/<remote>/main` from the remote that is this repository
-- a fork clone's `upstream`, not its `origin`; in a shallow clone, `git fetch --unshallow --tags`;
without `main`, the same fetch without `--tags`, as the checker prints it); a
copy that is not a git checkout, a shallow clone, or one without `main` cannot say which versions were
released, and the `CHANGELOG.md` links that depend on it are refused with that reason. `main` is read
from every remote whose URL is this repository (`origin` in CI, a fork clone's `upstream`) and then not
also from a fork's `origin`; failing any such remote, from `origin/main` when `origin` is the only remote;
and from the local branch only in a checkout with no remote at all. Any other checkout is unknown, with a
remedy that adds the repository as a remote (`git remote add upstream https://github.com/skyRolly/Anamorph`,
under a name neither a remote nor a removed one's leftover refs hold, at a URL form no `insteadOf` rule
rewrites away, or else saying to lift the rule). A remote under another URL -- a fork, another repository, or a
local mirror or proxy whose path ends in this one -- is not this repository, so in a fork clone add and
fetch the repository as a remote; a remote that is this repository but whose `main` was never fetched
leaves the line unknown, with the remedy.

The citation base depends on the event. A first topic push can use the
merge base with the fetched default branch. An incremental push can span
several commits. With the previous remote tip available locally in
`BEFORE`, check the committed candidate on a clean tree in addition to
preflight. For shared history the hosted step uses
`git merge-base "$BEFORE" HEAD`, normally the previous tip itself.

```sh
BASE=$(git merge-base "$BEFORE" HEAD) &&
    python3 scripts/check-citations.py --check --base "$BASE"
```

If the predecessor is unavailable, check the base reported by the hosted
step. A local comparison with `origin/main` can miss an anchor that
drifted relative to an earlier commit on the topic branch.

**`scripts/preflight.sh`** (added 2026-08-18) first validates the icon source contract and self-tests unconditionally,
then checks existing native Release outputs or reports exact skipped checks and build commands.
It runs the whole lint block above in one command — all
documentation structure, current-version release-note content, portability, realtime,
dispatch, state coverage, citations, warning-classifier and ABI checkers with their self-tests,
the two shell self-tests beside them
(`setup-llvm-apt.sh` and, since 2026-09-06, `run-pluginval.sh`, whose crash-vs-failure verdict a
green local pluginval run would not exercise), the citation gate against
`origin/main`, its merge base with HEAD when distinct, and an extra local
base when distinct from the merge base. The extra base is `HEAD~1` on a
clean tracked tree or `HEAD` with tracked edits. This check was added
2026-08-18 after three anchors drifted from an earlier commit on
the same branch, both `origin/main` bases already carried the re-aimed spelling, and preflight went
green while `source-lint` did not. It checks the ABI floor for real when a local Release build is present
(the one of the three build-dependent gates whose input an ordinary local build produces),
then `scripts/run-tests.sh` when a built tree exists at `./build` (skipped WITH A NOTE when
none does — never silently). Measured ~5 s on a built tree. It says out loud the one thing it
cannot cover: the full Clang warning gate needs a clang build log, so only that lint's self-test
runs locally.

**Read its exit status, not a filtered view of its output.** The script is `set -euo pipefail`, so
the FIRST failing checker ends the run and everything after it never executes — a non-zero exit is
not "one finding in an otherwise green preflight", it is an *unknown* result for every later stage.
Piping the run through `grep` substitutes grep's status for the script's and can swallow a finding
whose wording the pattern did not anticipate. Recorded because it cost a red run (round 21,
2026-09-02): `check-docs` — preflight's **second** command — was failing on a `DOCUMENTATION_COVERAGE`
line that began with a `|` character, the filtered view showed nothing, the round reported a green
preflight, and the `docs` job went red on the push.

Then the build and the release gate:

```bash
scripts/setup-linux.sh
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DANAMORPH_BUILD_NUMBER=0
cmake --build build --config Release
scripts/run-tests.sh
scripts/run-pluginval.sh 10 deterministic     # 10 = ANAMORPH_PLUGINVAL_STRICTNESS in build.yml
scripts/run-pluginval.sh 10 randomise         # --randomise x3 (the state-restoration gate)
```

The compiler cache is **not** part of that reproduction and `setup-linux.sh` does not install it:
it is a CI-time optimization, and a local tree already gets incremental rebuilds from Ninja. To
reproduce the CI build exactly, add what the workflow adds — `apt-get install -y ccache`, then
`-DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache` on the `cmake -B` line.
Note that a cache built at one build-directory name will not be hit at another (JUCE lives inside
the build directory, so its path is in every `-I`), which is why CI's directory names are fixed.

`scripts/run-pluginval.sh` takes an optional third argument, the format: `vst3` (default) or `au`.
`au` is macOS-only and **errors** on any other host rather than skipping silently; on macOS install
the `.component` first (or point `ANAMORPH_PLUGINVAL_BUNDLE` at an installed one), because the
AudioComponent registry only finds bundles under a Components directory.

`macos-intel` is reproducible only **on an Intel Mac** — on Apple Silicon the same commands compile
and then run under Rosetta, which is the coverage the job exists to go beyond, so a local "pass"
there proves the wrong thing. Check first, then use the job's own configure line:

```bash
uname -m                                   # must be x86_64
sysctl -n sysctl.proc_translated           # must be 0 (or absent) -- 1 means Rosetta
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_OSX_DEPLOYMENT_TARGET=10.13 \
      -DANAMORPH_BUILD_STANDALONE=OFF -DANAMORPH_BUILD_NUMBER=0
cmake --build build --config Release
lipo -archs build/Anamorph_artefacts/Release/VST3/Anamorph.vst3/Contents/MacOS/Anamorph  # x86_64
scripts/run-tests.sh                       # unprefixed: the binaries are native here
```

The `sanitizers`, `realtime`, `tsan` and `fuzz` jobs use their own build trees so they never collide with the one
above — `build-clang`, `build-san`, `build-vg`. All are covered by `.gitignore`'s `build*/`.

```bash
CLANG=22   # ANAMORPH_CLANG_VERSION in .github/workflows/build.yml is the authority
scripts/setup-llvm-apt.sh "$CLANG"   # Ubuntu has no clang-22 for noble; this is how CI gets it
cmake -B build-clang -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_C_COMPILER="clang-$CLANG" -DCMAKE_CXX_COMPILER="clang++-$CLANG" \
      -DANAMORPH_BUILD_STANDALONE=OFF
cmake --build build-clang --target AnamorphTests AnamorphStateTests Anamorph_VST3 2>&1 | tee clang-build.log
python3 scripts/check-clang-warnings.py --log clang-build.log --root "$PWD" \
        --build-dir "$PWD/build-clang" --clang-major "$CLANG"
python3 scripts/check-portability.py --compile-canary build-clang/_deps/juce-src/modules \
        --cxx "clang++-$CLANG"
```

Use the **pinned** major, not your distribution's default `clang`: the baseline records which
compiler it describes and the checker refuses to compare against a different one, so an unpinned
local run reports `exit 2` rather than a misleading pass or fail.

See `TESTING.md` for the validation gate and `PACKAGING.md` for the macOS signing/quarantine steps.

## Product namespace and independent identity gates

`scripts/check-product-identity.py --self-test` precedes every use: source-lint checks
CMake/package/Windows GUID declarations; Linux, Windows and both macOS jobs inspect actual
generated metadata and VST3 class IDs. macOS also checks all built plists/AU triples; Windows
reads VERSIONINFO without executing code. `build-pkg.sh` checks expanded PackageInfo and
Distribution IDs after its same-job self-test. Reports are under build/.
Named component ownership, choice references and payload filenames are checked together; an
unordered receipt-ID set is insufficient. Six-/nine-reference normalization stays supported.

## Windows installer icon and ownership gate

`check-installer-icon.py --self-test` precedes source/Setup MAINICON checks. Source-lint and
local preflight validate the approved ICO hash/provenance and unconditional installed-file
contract. The Windows job uses actual ISCC, checks primary PE icon resources, runs the native
behavior gate's self-test, then tests all three component combinations in its disposable VM.
The test replaces the installed icon and, when selected, the VST3 `moduleinfo.json`
with obsolete data before a same-version reinstall. It compares both installations
with staging and checks registry entries, shortcuts, uninstaller icon, System attribute
and owned-file cleanup. It refuses developer/self-hosted targets and existing installs.
Installer upload requires behavior success. The `Anamorph-Windows-installer-validation`
artifact records the input Setup SHA-256 in `installer_sha256`. Each installation
snapshot records the selected staged and installed hashes in `NativeFiles`.

## Linux VST3 installation and legacy preservation gate

The corrected 0.10.0 candidate replaces desktop publication with VST3-only
installation and portable Standalone. Source-lint runs the package checker's
self-test/source contract, shell syntax and native-plan/coverage-liveness tests.
Desktop-file/GTK/SVG test dependencies and the old helper recorder are retired.
Shared JUCE icon and other-platform native gates remain unchanged.

The Linux job stages exactly the plugin, portable executable, two scripts and
instructions. `package_source` validates the staged bytes after same-job liveness.
`plugin_install` then invokes `tests/linux_install_native_tests.py` through real
sudo on the disposable hosted VM. Actual ordinary/root UID and sudo capability
preflight, all required cases, archive round-trip, ownership/content preservation,
legacy preservation, failure/kill retry and user/system coexistence are mandatory.
The driver retains the established unshare/chroot mount/PID/network isolation,
read-only host runtime and setpriv UID transitions, without user namespaces or
host security-setting changes. Missing capabilities fail visibly.

The native report is always ineligible until the full unittest lifecycle completes,
including setup/cleanup errors. Coverage verification rejects omission of each
required case and a disabled empty-suite verifier. Incomplete/failed native results
keep customer upload blocked. `Anamorph-Linux-install-validation` retains the package
and native JSON evidence; customer upload explicitly requires `plugin_install`
success plus the existing tests/stage conditions. Other mandatory DSP/state,
pluginval, sanitizer, ABI, macOS and Windows gates are unchanged.

Local `linux_install_tests.py` runs actual scripts with Bubblewrap private roots.
It does not establish real-host sudo/root ownership. Native-plan tests execute no
installer or namespace; they cannot replace the staged real-UID gate.
The later dated ADR-0065 runtime records below remain historical evidence for
their recorded heads, not procedures for the corrected candidate.

## Native installed-receipt smoke test

`scripts/test-macos-receipts.py --self-test` exercises the installed-metadata parser,
payload comparison, receipt ownership, separation and environment guards. The macOS
packaging job runs it before `--package <actual.pkg> --staged-dir <validated tree>`.
Only this repository's disposable GitHub-hosted macOS VM may install. Existing product
receipts or system bundles cause refusal; no receipt is forgotten and no plug-in folder
is deleted. The real installer targets `/`; VM disposal is cleanup.

The gate reads real `pkgutil --pkgs`, `--pkg-info`, `--pkg-info-plist` and `--files`, checks
the three canonical `.vst3`/`.au`/`.app` IDs, versions, volume, installation locations,
component-owned file paths, installed bundle IDs/AU codes, and exact installed versus
staged payload bytes. Pre-existing receipt IDs remain present; sibling receipt metadata/file lists and
any sibling payload hashes must be unchanged. An empty sibling snapshot does not prove both products were co-installed.
The installed-receipts artifact retains JSON, installer log and raw receipt metadata.
PKG upload requires this gate. The smoke test covers default full installation; choice
combinations, broader upgrades, Finder/Dock and real DAW recall remain separate tests.
Linux self-tests are parser evidence, never a native installation pass.


Review-closure enforcement (2026-10-24): native `install-location` fixtures are
under `scripts/fixtures/macos-receipts`; the alternative `location` field is rejected.
Ownership covers all payload files and symlinks, not just plist/executable. Resource,
signature and symlink omission regressions leave both trees identical; bypass mutants
must fail specifically on missing receipt ownership. Content equality remains independent.

`receipt_liveness` explicitly gates native installation and PKG upload. Run
`python3 scripts/test-macos-receipt-gates.py` for production-condition fault replay,
including `!cancelled()` overriding implicit success. Failed/skipped liveness runs no
installer and yields no PKG; failed installation yields retained diagnostics and no PKG.
The separate bundle ZIP keeps its existing independent gate; this changes no release policy.
Raw native evidence also retains host/head/package digest and actual choice XML.

The TSan lane uses the disposable `ubuntu-22.04` runner image and checks its
existing shadow-memory capability before the unchanged canary and tests. It never
lowers ASLR entropy. An incompatible runner fails visibly; selecting this test-only
image changes no shipping compiler, dependency pin or product artifact.


Optional native macOS integration review consumes independently identified finished
package/staged artifacts through the direct Build manual input `integration-review`.
The JSON manifest names each product's repository, run ID, exact artifact head and
independently measured PKG SHA-256. Its default is empty; reusable Build calls define
no input and Release passes none. Normal validation always retains its full gates.
Seven selection jobs per product use separate fresh hosted Macs, measured choice
IDs and a selection-aware expected receipt/bundle set. The production default-full
exact-three assertion is unchanged. The Anamorph manual review also runs both real
two-product installation orders on separate clean Macs, requiring all six receipts
and preservation of the first product's metadata, listings and installed hashes.
These optional evidence consumers introduce no sibling build dependency, no live
host guard spoof and no receipt forgetting or pre-existing product deletion.
`python3 scripts/test-macos-integration-review.py --self-test` exercises pure fixture
validation only; native installs require the real disposable host guard and actual
identified artifacts. Archive digests are checked against GitHub metadata, and PKG
bytes against the independent manifest digest, before native installation.

The test-only TSan job uses Ubuntu 24.04 container userspace on the Ubuntu 22.04
host so the existing dependency setup and pinned Clang build use the proven package
set. A read-only host capability check precedes setup and retains its actual value.
Both the sanitizer canary and all state probes/suppression checks remain mandatory;
no kernel setting or container security profile is changed. The first Jammy-native
attempt failed during dependency setup; its exact package error was unavailable
through the permitted GitHub read tools, so no specific cause is asserted.

The containerized TSan run at head
ace86aeccf548904aa48bf14dc77d0822b468a6d reached the liveness canary, which
failed. That retained result is red; passing the entropy precheck is not sanitizer certification. Fresh
test-owned canary output/exit status is retained as structured diagnostic evidence
alongside the host capability artifact. The binary, compiler flags, required race
message, probes and suppression checks are unchanged; no failure is suppressed.


TSan workspace correction (2026-10-25): artifact 12580933816 at head
632d8917a1c1435e65fd82456fa1c24bebe3719f records exit 66 because the container
could not read the suppression file at the host workspace path. Resolve the
suppression file from the checked-out container working directory and export the
same sanitizer flags before the unchanged canary/probes. The production environment
body is exercised in an inert private directory containing spaces with an invalid
host workspace path. It executes no sanitizer, compiler, installer or privileged
operation. Keep the real canary mandatory and retain its output/options; this
fixture does not establish sanitizer liveness. No suppression rule, compiler pin,
container security profile or kernel setting changes.


Native installed-resource evidence (2026-10-25): push run 40147299614 at head
0a667695aa1684eef07c0bd085dc3d39c3a78c73 completed all 29 native tests with zero
failures/errors. Artifact 12582266259 has ZIP SHA-256
d16c68c3284ea57e6632bb91d475622a23e2e35c91687dd7f22150ed0b035830.
The genuine ordinary UID/sudo/root preflight returned 1001/0/0. There were 317 real
protected snapshot observations (root UID/GID, 0700 directory, 0600 single-link
file, pinned helper bytes and original assets argument), 93 reached cleanup cuts
(62 user, 31 system) and six TERM/HUP/INT signal cases. The exact embedded
bootstrap preserves signal status; the existing customer priv() maps failures to 1.
Actual customer artifact 12582391207 has ZIP SHA-256
c75b84fa50c4bef01ed0a082b54c62dcbb8a2c8f9fd727032ccc3c56e9942103; all 19
entries match that native run's staged hashes and modes (four 0755, fifteen 0644).
This supersedes earlier pending runtime statements for this tested head and bounded
contract only. It is not a distinct-principal exploit demonstration, GUI/DAW
certification, release approval or evidence for a later changed candidate. The
final-head normal checks remain required after the separate TSan workspace fix.


Release tag fixture reconciliation (2026-10-25): Anamorph's Accepted ADR-0059 uses
bare version tags. The routing fixture now derives its representative tag from the
production Release push trigger and CMake version, rather than assuming the sibling
product's prefix. This corrects the fixture, changes no Release trigger or product
version, and creates no tag/release. Both review-branch dispatch collisions and the
actual bare-tag push/manual contexts remain covered by production-file checks.

## 2026-10-25 staged-merge reconciliation

The owner merged PR #174 as `04e6ed48acc3532a112ab8a6ea1fb969f4abc83b`. Its complete
tree matches the reviewed first-PR head; both parent commits and relevant feature
bytes were checked against actual main. ADR-0066 remains Accepted and its
implementation is now effective on main. ADR-0065 remains Accepted, but its
implementation on main still awaits PR #175; importing actual main into this
feature branch does not perform that second merge. Owner confirmation remains
2026-10-25 and is distinct from formal GitHub reviews. Earlier Proposed/pending
entries and exact-head runtime results remain historical evidence.

The combined workflow preserves normal push/PR/manual/reusable caller semantics,
same-run routing liveness, dependency/security provisioning and both native
installer gates. Optional artifact-derived package consumers retain their own
selection/co-installation contracts and independent package inputs. Current normal
CI and affected installer/archive gates must complete on this combined candidate;
previous outer-workflow results do not certify its changed workflow.

The Linux helper bytes and both literal pins remain unchanged, with durable
journal cleanup and refusal of all ten receiptless resource paths preserved.
The real native gate and staged-to-uploaded archive contract remain mandatory.
The imported macOS receipt gate retains native install-location, full ownership
and content equality, explicit liveness and default-full exact-three semantics.
Anamorph's real TSan environment fixture remains present and accurately described.

Only the relevant conflict hunks were resolved; independent platform sections and
Accepted ADR rows were combined. No whole workflow/document was selected with
ours/theirs. Shared workflow/documentation overlap is now resolved against actual
main. Product versions, JUCE pins, identities, approved art and DSP/state/GUI are
unchanged. No GitHub PR merge, tag/release or deployment is performed here.

## Actual combined-main reconciliation (2026-10-26)

ADR-0065 and its helper amendment are effective through actual PR #175 merge
`14bde706e2d121c9970cf00c757cb12d3178b9a5`; ADR-0066 was already effective
through #174. Owner acceptance confirmation remains 2026-10-25. Earlier dated
pending statements are historical. The actual main Build 40221042187 failed
x86_64 Rosetta DSP Test 61 (940 checks, one failure); cause is unconfirmed and
no check is waived. Native gate results and the separate old AU teardown keep
their own scopes. See `worklogs/2026-10-25-normal-validation.md` for evidence.


## Bounded Rosetta characterization (2026-10-26)

`rosetta-scope.yml` is a dispatch-only nonshipping diagnostic workflow, guarded
by repository, event and the exact diagnostic branch. Publication does not run it.
There are no dispatch inputs for ordinary replay; the driver accepts only zero
ordinary invocations. Normal Build/Release routing and shipping gates are intact.
The workflow retains read-only contents permission, the 35-minute job limit and
original failing source `14bde706e2d121c9970cf00c757cb12d3178b9a5` in a separate
checkout, universal Release, deployment target 10.13 and build number 1878.
The ordinary executable is hashed and symbol-inventoried but never executed by
this route. Reconstructed bytes are not recovery of the original executable.

After normal setup, a single 600-second deadline includes basic Rosetta/AVX2
probes, focused configuration/build, one direct x86_64 invocation (at most 60
seconds), one requested LLDB session (at most 120 seconds) and diagnostics.
Every command clamps to the remaining deadline and reserves process termination
time. The executable AVX2 prerequisite uses the normal Build C source and
`cc -arch x86_64 -march=haswell -O0` with `ROSETTA_ADVERTISE_AVX=1`. Compilation
failure is a build prerequisite failure; execution failure is an unmet execution
prerequisite. Neither is a product DSP verdict, and neither permits later runs.

Direct completion/assertions and debugger results are recorded separately.
A direct pass cannot erase an LLDB timeout; exit zero without a valid completion
or with mismatch evidence fails. LLDB keeps ASLR enabled. No security policy is
changed to force a launch. Partial JSON/raw logs include exact commands,
timeouts/signals, surviving task-owned processes, compiler/SDK, flags, fixture
and binary hashes, UUIDs and symbols. Same-run inert controls run in source-lint
and before native orchestration. The original three ordinary passes and timeout
at run 40233979177 remain historical; a new pass cannot explain main 40221042187.


## Modern Linux capability measurement (2026-10-26)

The first candidate cf261315 measured ordinary UID 1001 on Ubuntu 24.04.5,
image 20261023.334.3, kernel 6.17.0-1022-azure. The real Bubblewrap probe failed:
`bwrap: setting up uid map: Permission denied`. Its failure/report is retained;
no namespace permission, ASLR, AppArmor, seccomp or container profile changed.
The TSan metadata step also failed with `python3: command not found` before
normal setup. That was an ordering error, not runtime incompatibility evidence.
Metadata now follows the existing complete dependency setup before the actual
pinned-runtime canary. The read entropy value is recorded without inferring
compatibility from it; the bounded real canary still must report its seeded race.

Source-lint uses `ubuntu-latest` for pure checks and ordinary inert capture/plan
fixtures. Its eight existing user functional cases were already inherited by
NativeCase; they now have a shared selector and a same-invocation omission
control in the genuine native gate. No case was removed or replaced by modeled
metadata. The existing full staged gate executes them with actual ordinary UID,
protected private mount/PID/network roots, and real project artifacts before
customer upload. New coverage metadata lists selected methods; only the real
suite result can certify completion and archive eligibility.

TSan retains Ubuntu 24.04 container userspace, pinned Clang, all flags/options,
canary, four repeated probes, complete state suite and suppression liveness.
Actual modern runtime and final-head outcomes remain required. No retired
source-publication route, job exclusion or skipped-success marker is added.

GitHub's image notices name 2026-09-17 deprecation and 2027-04-17 retirement for
Ubuntu 22.04. The latest-label rollout to 26.04 began 2026-10-19 and is scheduled
to finish 2026-11-19; a measured 24.04 runner does not fix that label forever.
See https://github.com/actions/runner-images/issues/14254 and
https://github.com/actions/runner-images/issues/14748. Earlier dated host/native
observations remain attributed to their own source and environment.


## Measured modern TSan result (2026-10-25)

Run 40238250380/job 121304339740 at 771c42d90d07338245be0850bb6a5c48c0e5f7bc
selected `ubuntu-latest`: Ubuntu 24.04.5/image 20261012.334.1, kernel
6.17.0-1022-azure, existing entropy 28 and seccomp mode 2. Pinned Clang 22.1.8 reported the seeded race;
all four probes x5, the complete 5942-check state suite and all four suppression
entries passed. No security setting changed. Artifact 12615374694 and the exact
limits are recorded in `worklogs/2026-10-25-normal-validation.md`. The result
does not certify the future 26.04 rollout, a 32-bit entropy host or other gates.
No legacy-host exception is needed for this measured environment.


## Diagnostic process cleanup correction (2026-10-26)

`scripts/diagnose-rosetta-scope.py::cleanup_process` uses the PGID captured from
its own `Popen(start_new_session=True)`. TERM does not depend on a successful
census. An unconfirmed group/direct child after the bounded grace requires a
best-effort KILL even if another census fails. Reaping the leader alone cannot
prove the group empty. Signals, waits and each observation have isolated error
records; a disappeared target does not skip bounded reaping or final reporting.
A single cleanup deadline is reserved before launch and clamped to the existing
execution deadline. No observation can consume the time reserved for escalation.
Unknown group state or inspection/signal/reaping errors remain visible and
conservatively fail verification, even when the direct child was reaped.

The existing inert `--self-test` includes the real production command/cleanup
path with fake dependencies and a rejecting no-op cleanup control. The separate
`python3 tests/rosetta_cleanup_process_tests.py --report <private-report-path>`
runs at most three harmless standard-Python fixture cases under an ordinary
Linux UID, within 20 seconds total. Only the fixture's owned new-session PGID
is eligible for group signals. A process-local subreaper role in the
fixture harness adopts/reaps its own same-group orphan child and is restored; no
host security/permission setting changes. Independent bounded finally cleanup
protects against a broken tested implementation. Source-lint retains both
inert and process reports as Anamorph-POSIX-cleanup-validation. These tests
establish measured Linux same-group behavior, not complete macOS LLDB cleanup. The fixture's
child publishes readiness only after its parent has finished writing its identity.
The source gate also runs `tests/rosetta_cleanup_handshake_tests.py`, whose observer
explicitly acknowledges the legacy readiness boundary or the corrected child's
gate before permitting publication, and `tests/rosetta_cleanup_fault_tests.py`,
which exercises unavailable identity, timeouts and cleanup errors. The independent
finalizer establishes ownership before signaling, reaps only fixture-group
children and fails on unknown cleanup. All controls restore their process-local
subreaper and use bounded isolated sessions; they do not change host policy.

Recorded native run 40285821331/job 121449104663 at de31f2c0 remains failed:
direct focused completion, then a 120-second LLDB timeout. Its driver reported
an empty invocation group, but runner cleanup terminated orphan debugserver
PID 4809. No ps failure was recorded; the census-error defect does not establish
that orphan's cause. Its PGID/ancestry are unknown. Do not add process-name
killing, host-policy changes or claim escaped-service cleanup from these tests.
The workflow stays dispatch-only with ordinary-runs zero; this correction
performs no new Rosetta/AVX2/DSP/focused/LLDB diagnostic session. Normal automatic
Build remains separate and unchanged except these source-gate regressions.


## Minimal debugger launch controls (2026-10-26)

The existing dispatch-only `rosetta-scope.yml` accepts an explicit `mode`.
Its default `scope` preserves the original pinned-source reconstruction and
zero-ordinary contract. `launch-control` selects only the new tiny control job;
publication, wrong repository/ref/event or an invalid mode selects no native
route. The modes are mutually exclusive. Normal Build/Release semantics and
all shipping gates remain unchanged. `scripts/diagnose-rosetta-launch.py
--self-test` evaluates production job selection, rejects a seeded missing route
and a no-op verifier, and checks real parser/control order using inert results.
Source-lint retains its report with the existing cleanup validation artifact.
No additional local live cleanup suite is needed for this routing extension.

The separately authorized launch session uses a genuine disposable Apple Silicon
host. An existing named Xcode 26.6 bundle is preferred through command-scoped
DEVELOPER_DIR; otherwise the runner current selection is measured as a variant.
Actual tool output is authoritative; no global selector or installation changes.
One 120-second driver deadline includes selected-tool/SDK metadata, tiny C
compilation, all controls, observations and cleanup. The job has a ten-minute
outer limit for checkout/artifact handling. Baseline thin arm64 and x86_64 hello
binaries use the same selected compiler with `-g -O0` and the measured SDK
passed through `-isysroot`, no JUCE or Haswell/AVX2 flags. They are not product binaries or an AVX2 prerequisite test. The ordered
maximum is one direct x86_64 invocation (10 seconds), one arm64 LLDB session
(30 seconds), then one x86_64 LLDB session (30 seconds). A failure, timeout,
denial, exhausted deadline or incomplete cleanup withholds later controls.
There are no ordinary/focused DSP runs or automatic native triggers.

Both debugger controls use identical minimal commands, `--no-lldbinit`, and
`target.disable-aslr false`, with actual help/setting output retained. This init
choice differs from the historical scope invocation. Success requires the real
inferior marker and zero inferior exit as well as debugger completion; echoed
commands or wrapper zero alone are insufficient. Source/binary/command hashes,
UUIDs, raw logs and the selected compiler/LLDB and on-disk debugserver candidates
are recorded. Candidate presence is not proof of an executing debugserver image.
See https://lldb.llvm.org/man/lldb.html and https://lldb.llvm.org/use/settings.html .

Bounded read-only observations retain only the invocation group, observed owned
descendants or matching previously observed identities, plus the controller's
prelaunch record. PID/PPID/PGID, platform session field, start label and executable
label are retained when supported. The repaired group cleanup is reused unchanged;
no fixture subreaper, process-name kill, outside-group signal or host-policy
workaround is introduced. Unseen/reparented services remain an explicit limit;
compare the runner's final cleanup log with captured identities. Empty group
census or absent runner orphan messages do not certify every service or host.

The source change prepares one minimal session, not a completed native result.
Exact consumer/run/tool/binary outcomes belong to the external handoff and PR
record. Historical de31f2c0/run 40285821331 remains direct completion followed
by LLDB timeout and an unconfirmed orphan debugserver. The original single-thread
Test 61 cause and original executable remain unresolved. A tiny control pass
would not certify the old focused binary, symbols or breakpoint command path.
No shipping assertion, FP policy, helper/pin, product identity or artwork changes.

## Retained-input handshake trace (2026-10-26)

The explicit `handshake-trace` choice in `rosetta-scope.yml` is mutually exclusive
with `scope` and `launch-control`; their meanings and the default remain intact.
It retrieves artifact 12657441997/run 40338130238 at producer
04d2dd431a980073e572cfb3855ff53f3edf55e8. The already-pinned download-artifact
action extracts it with job-local contents/actions read permissions. Run/head/ID
metadata and literal hashes of the exact executables, all dSYM members, original
C/command file and report are checked before use. ZIP-byte verification is not
claimed for direct action extraction. Only fresh private copies receive 0700
executable modes; bytes/signatures/security controls are unchanged. No compiler,
project reconstruction, DSP or focused target is selected.

`python3 scripts/diagnose-rosetta-handshake.py --self-test --report <report.json>`
is entirely inert. It evaluates production selection for all modes/defaults,
wrong branch/repository/event and seeded missing-job/no-op rejection. It checks
actual logging selection and command construction, retained provenance/hashes,
markers/inferior exits, later timeout after earlier completion, unknown backend
identity and the production runner with mocked clock/process/inspection/cleanup.
It checks cleanup reservation in the fixed deadline, refusal to spawn without
time, output-budget failure, later live samples and the six-snapshot maximum.
Normal source-lint retains its report; the native job repeats these controls
before use. No real process or target is spawned by the fixtures.

The actual Apple LLDB's `log list` and `help log enable` must support minimal
lldb process/host and gdb-remote packets categories plus append/timestamp/file
options. Unsupported metadata withholds all targets. Packet timeout is recorded
without changing it. Both debugger controls preserve `--no-lldbinit`, client
architecture selection and `target.disable-aslr false`; their command files
differ only in output paths. See https://lldb.llvm.org/resources/debugging.html
and https://lldb.llvm.org/use/troubleshooting.html .

After verified transfer/preparation, one fixed 120-second driver budget covers
metadata, execution, observation and cleanup inside a ten-minute job. At most
one same-host direct x86_64 hello (5 seconds), one arm64 LLDB hello (20 seconds)
and one x86_64 LLDB hello (30 seconds) run, in order. Failure, missing marker or
inferior completion, timeout, explicit denial, output limit, unknown cleanup or
deadline exhaustion withholds later controls. One shared append trace per
debugger has a 2 MiB hard child-only file-size limit plus bounded polling; raw
launch output is separate. No output is silently truncated into a pass.

At most six bounded identity snapshots per debugger cover spawn, elapsed
2/8/18 seconds while live, immediately before termination and after cleanup.
Observations request only the remaining assigned budget; late returns are
detected and enter cleanup without another execution-phase census. PID/PPID/PGID/session/start
and ps-observed executable paths are retained, with current on-disk hashes where
available; these are not kernel/memory-image digests. Verified ancestry/current
identity may associate a backend. A name-only unmatched candidate stays unknown
and is never signalled. The unchanged group cleanup remains independent of ps
success; no outside-group killing, subreaper or debugger/host-policy workaround
is introduced. Compare final runner orphan cleanup with captured identities;
the raw report's scoped cleanup flag does not certify all services.

The SDK-bound producer's native ARM debugger/direct x86 controls completed while
translated LLDB timed out and runner orphan PID 1372 lacked captured ancestry.
This trace adds a discriminating observation, not a product repair, Haswell/AVX2
certification or another ordinary/full scope campaign. Matching binary/dSYM
UUIDs do not establish complete symbols. Its actual result belongs to the
exact-head external handoff and PR record. A tiny trace does not certify the
original focused debugger route or explain single-threaded Test 61. No shipping
gate, query target, sanitizer strictness, installer/archive contract or budget
changes. Existing Linux process tests remain distinct from native macOS evidence.

The traced 919c7bd3 session exposed a sampler boundary error: its final extra
census started just after the target execution deadline. The sampler schedules
that observation before the deadline and omits it when no time remains. The
2026-10-27 correction additionally records assigned deadline, actual start/finish,
elapsed time and complete/incomplete/expired status in driver-relative monotonic
seconds. At the deadline is expired. Successful empty ps output, parsing or a
file read that returns late cannot certify complete observation or cleanup.
Phase checks bound requested ps/hash work to the 0.35-second sample and remaining
execution/global budget; optional hashing needs at least 50 ms to start and the
existing final driver reserve. Omitted hashes invent no image identity. Post-
cleanup observation uses remaining driver time, independently of the earlier
target execution deadline. Inspection errors/expiry immediately transition to
the unchanged bounded group termination/reaping; they remain visible even if
the client is reaped. No outside-group signal authority is added.

Python process creation, scheduling and filesystem work can return late. This is
cooperative budget enforcement with completion accounting, not a hard realtime
guarantee. See https://docs.python.org/3/library/subprocess.html#subprocess.run
and https://docs.python.org/3/library/time.html#time.sleep . Inert controls now
exercise the actual observer, parser, hashing and cleanup with controlled OS/file/
clock boundaries, including late empty results and completion/empty-census mutants.
The existing same-job source-lint command runs these controls. No native session
validates the corrected timing or repairs the measured translated attach stall.

Optional image hashing has a narrower failure boundary than census inspection.
An in-budget executable open/read `OSError` records `file_hash_error` on that
row, preserves its identity and permits later rows/controls. No digest is
invented. Budget checks run after failed and successful hashing outside the
file-error handler, so observation expiry/ps/parser errors and the digest's
deadline `RuntimeError` remain incomplete and enter existing cleanup. Mandatory
hashing and `Driver.digest` are unchanged. Inert production observer/runner/
controller cases and an exception-handler-removal mutant guard this distinction;
an unreadable service image still cannot erase a separate/unknown survivor.


## Source-provenance check scope

`FetchContent_MakeAvailable(JUCE)` configures JUCE (including its helper tools) before
`cmake/VerifyJuceSource.cmake` runs. The check verifies source identity before product targets
are generated; it is **not a pre-execution trust gate for dependency CMake code**. Configure only
trusted sources. Normal fetched checkouts must have a JUCE-root Git identity and immutable pins
must match HEAD. Explicit archive overrides are permitted with an unverified-source warning;
they do not establish release/CI pin provenance. See `BUILD.md` and `DEPENDENCY_POLICY.md`.


Source-metadata review (2026-11-04, ADR-0071): retain the documented post-configuration
ordering. JUCE package checks/module setup and juceaide may run before verification. The verifier
checks source identity before product targets, not dependency CMake execution or dirty-tree content.
Directory-entry checks reject dangling/unreadable metadata; explicit metadata-free archives retain
their warning policy. Alternatives and executed boundary evidence: `worklogs/JUCE905_UPGRADE_REVIEW.md`.


## B2 Knob lifecycle acceptance

The existing State target includes `knob_lifetime_tests.h` in every ordinary suite
configuration, without a new target, dependency or sanitizer suppression. Its
`--knob-lifetime-probe` also executes State86/88 and 111/112 for focused component,
gesture/history, coalescing and recursive-binding validation. Normal platform,
ASan/UBSan/Valgrind, TSan, realtime, fuzz, pluginval and static/documentation lanes
remain at their existing strictness. A local partial GUI-module ASan experiment
is separate evidence and never replaces those complete final-head gates.


Post-B2 combined-source verification at `6dcf93f0`: Linux GCC14 executes 945 DSP / 16,074 State checks, including all 166 B2 lifecycle observations and the unchanged State isolation controls. The actual fuzz entry passes repeated/concurrent/EOF/ownership/failure controls with five calls per positive process in the local direct driver. This is not libFuzzer or sanitizer execution. [Separate combined record](../../worklogs/engineering-review/post-b2-isolation-combined.json) retains binaries, source hashes, commands and raw streams; final-head real fuzz/platform/sanitizer CI remains separate.

### Replay provenance guard controls (2026-11-15)

`source-lint` runs the synthetic `test_replay_provenance.py` Git and small
CMake/Ninja controls, including diagnostic path restrictions, generated include
shadowing, compiler-dependency and declared-result checks. This adds no product
DSP build or historical benchmark to the lint lane. Actual receipt-controlled
replays and platform validation are separately recorded; the synthetic gate
cannot establish their numerical results or attest to system toolchains.
