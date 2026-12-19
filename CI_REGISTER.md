# Phase IV CI register

The integrated baseline has its own terminal CI receipt. Candidate
validations are bound to their commit, profile and declared scope.

| Scope | Exact source | Run | Observed state |
| --- | --- | --- | --- |
| Integrated main | 1a079213 | [50497399886](https://github.com/skyRolly/Anamorph/actions/runs/50497399886) | 19 passed, three configured skips |
| First ARM64 experiment | 78a2e97f | [50503685403](https://github.com/skyRolly/Anamorph/actions/runs/50503685403) | Workflow rejected job-level runner context. Zero jobs executed |
| Repaired ARM64 experiment | cb7c24ac | [50503933488](https://github.com/skyRolly/Anamorph/actions/runs/50503933488) | Terminal success; original five-candidate evidence retained |
| x86 PR 289 ordinary push | b44cc32f | [50505049007](https://github.com/skyRolly/Anamorph/actions/runs/50505049007) | Terminal results recorded below |
| x86 PR 289 merge check | b44cc32f | [50505082422](https://github.com/skyRolly/Anamorph/actions/runs/50505082422) | Terminal results recorded below |
| x86 PR 289 CodeQL | b44cc32f | [50505082432](https://github.com/skyRolly/Anamorph/actions/runs/50505082432) | Terminal results recorded below |
| x86 PR 289 MSVC analysis | b44cc32f | [50505082612](https://github.com/skyRolly/Anamorph/actions/runs/50505082612) | Terminal results recorded below |
| x86 PR 289 dependency review | b44cc32f | [50505082632](https://github.com/skyRolly/Anamorph/actions/runs/50505082632) | Terminal results recorded below |

The Apple Silicon startup repair only moved the cache environment
assignment into runner setup. It preserved candidate identities,
flags, test premises, gate thresholds and workflow obligations. Normal
Build & Validate also started on these temporary evidence revisions.
Its results do not substitute for the scoped variant job.

## Isolated evidence and second PR

| Scope | Exact source / harness | Run | Execution record |
| --- | --- | --- | --- |
| First ARM tournament and artifacts | cb7c24ac | [50503933488](https://github.com/skyRolly/Anamorph/actions/runs/50503933488) | Apple M1 Virtual, native arm64. Full diagnostic DSP and State, dumps and 30 benchmark repetitions per arm. 765 manifest payloads verified. |
| ARM readback | 59de0dd0 | [50506301724](https://github.com/skyRolly/Anamorph/actions/runs/50506301724) | Restored exact artifact 17316649191 and recomputed observations. No rerun. |
| x86 differential and diagnostic RTSan | e6a42bd1, 1a079213 vs b44cc32f | [50506094032](https://github.com/skyRolly/Anamorph/actions/runs/50506094032) | Matched platform comparisons. Linux Clang 22.1.8 RTSan canary exit 43 and diagnostic DSP 8,587/0. |
| ARM PR 290 ordinary push | 9c58f251 | [50506997387](https://github.com/skyRolly/Anamorph/actions/runs/50506997387) | Normal product and diagnostic matrix. |
| ARM PR 290 merge check | 9c58f251 | [50507031534](https://github.com/skyRolly/Anamorph/actions/runs/50507031534) | PR base is x86 head b44cc32f. |
| First finalist harness | 3d09ab9d | [50507116984](https://github.com/skyRolly/Anamorph/actions/runs/50507116984) | Both jobs cancelled before starting. Detected that two order transformations cancelled and fixed order would confound timing. Zero executions. |
| Corrected finalist harness | 49425051, b44cc32f vs 9c58f251 | [50507264926](https://github.com/skyRolly/Anamorph/actions/runs/50507264926) | Two stress-cell orders verified ABABA and BABAB. No change to candidate, inputs, assertions, or normal workflows. |

No missing native or skipped CI stage is counted as an execution.

## Local documentation controls

The exact #290 citation CLI checked 702 anchors against the integrated
base. The first local self-test exceeded its citation integrity
integration bound and exited 1. The exact-head hosted source-lint
receipt has a separate passing self-test. An initial local docs check
detected that the disposable checkout lacked origin/main. After
fetching that read-only ref and tags, the same checker reported 269
files clean. No checker, timeout or acceptance gate was changed.

Native GCC AArch64 on Ubuntu 24.04.5 ran the corrected finalist exact
sources in job 155843494798. Artifact 17317568590, 601,650 bytes,
SHA-256 828da6fcf33d0ceb4fbfba8c3790a07824952a32167a8fbcadde87cf2a70f1ed.
All 124 payloads verified. GCC 13.3 baseline/finalist DSP 8,636/8,644,
State 17,385 on each, LR4 972/980, H4 342, Mix-zero 430, N2 720 and
Mono Maker 21 with zero failures. Both complete steady/transition dump
files matched. This Linux lane ran no timings.

The exact macOS ARM64 finalist job 155843495051 also passed in 50507264926
attempt 1. Artifact 17318390805, 1,232,703 bytes, SHA-256
1b809257e86a2e67a90c338060421524810ddce4dbab121769270b7f6677c47a.
Verified all 199 payloads and 20 timing arrays. In Release thin arm64
with AppleClang 21.0.0, base/finalist DSP 8,611/8,619, State 17,230
each, LR4 972/980, H4 342, Mix-zero 430, N2 720 and Mono Maker 21,
all zero failures. Both exact dump files and all matched group
output/latency/scope matched.

The separate x86 comparison completed all four jobs in 50506094032
attempt 1. Native MSVC, native Intel and actual Rosetta each passed
972/976 baseline/candidate LR4, 342 H4 and 8,611/8,615 DSP checks.
All syntax and content checks and 37 output records per platform
matched. Clang 22.1.8 diagnostic RTSan caught the seeded violation
(exit 43) and passed all 8,587 DSP checks. All 266 manifest payloads
in the four hosted artifacts were independently verified.

## Terminal PR 289 result

Build & Validate 50505049007 attempt 1 ended with 18 successes, three
configured skips and one failure. Native Intel job 155836639798 passed
7,642 DSP and 17,207 State checks before AppKit check 23 failed.
Separate VST3/AU pluginval stages on Intel passed all deterministic
and randomized runs. The macOS job passed 7,642 DSP and 17,207 State
checks in each of native ARM and Rosetta, and 635 native AppKit checks.
The Intel replay artifact itself verified.

The production ASan/UBSan counts were 7,642 DSP and 17,362 State;
Memcheck 7,614 DSP and 17,362 State. Diagnostic ASan/UBSan ran 8,615
DSP and 17,385 State; its Memcheck ran 8,587 DSP and 17,385 State.
Both Memchecks reported zero errors. The PR merge-check, both CodeQL
languages, MSVC analysis and dependency review passed. The separately
verified MSVC SARIF had no primary location in the five changed
files. The mandatory Intel failure keeps #289 held.

The separate #290 native Intel replay completed 635 checks with zero
failures. Original artifact 17318561514 (4,424,347 bytes) SHA-256
d081c0660f8daa471280af7d9c18e86b7f2004af4723ca4292e4bb47702e1dc3
and its four manifest payloads verified. Its binary SHA-256
02614c02736578f8b92c748328e9205c92c35dcf0fbae6ba8064a87537598089
identifies the passing #290 execution and differs from #289's failed
run. The passing execution does not localize the RISK-022 recurrence.

## Terminal PR 290 result

Build & Validate 50506997387 attempt 1 completed at 16:32:42 UTC with
19 successful jobs and three configured skips, zero failed/cancelled.
PR merge-check 50507031534 attempt 1 passed 7,667 DSP and 17,362 State
checks. Its 17 other jobs were configured skips. CodeQL, MSVC and
dependency review apply to the main-targeted PR in this stack. Their
branch filters exclude the current #290 topic-base PR.

Native Intel ran 7,642 DSP, 17,207 State and 635 AppKit checks. Apple
Silicon and actual Rosetta both ran 7,642 DSP and 17,207 State. The
Apple Silicon AppKit replay passed 635 checks. All 24 Test 69 evidence
files verified in the job. The Intel and universal VST3/AU pluginval
paths passed. The #289 base remains held. No mandatory failure was
retried.
