# Phase IV execution graph

Base for P4-00 through P4-50 was 1a07921358982a4a945c17932f3fc235de6c9bcf.
Sources were assembled in disposable object stores and private worktrees
from that base. The shared user checkout and retained worktrees were
read-only. Full registered or matched measurement settings apply as
stated in the associated receipts.

| Task | Priority / lead role | Requires | Branch and isolation | Deliverable and acceptance |
| --- | --- | --- | --- | --- |
| P4-00 | P0 / integration | Live origin and access | Read-only main; shared object store alternates | Commit, source tree, dependency, per-job, review and release custody receipts |
| P4-10 | P1 / x86 | 00 | Phase III-derived private candidate objects; phase4/x86-lr4-headroom | Three distinct measured hypotheses; registered Ir twice per band, grouped native timing, exact histories, omission and independent review |
| P4-20 | P1 / direct ARM | 00 | Private direct tree; phase4/arm64-neon-direct | AArch64 split and allpass equivalence, input/commit omissions, opt-out, no shipping or x86 delta |
| P4-21 | P1 / alternate ARM | 00 | Private shift and threshold trees | Equivalent arithmetic and validation, reviewed code-generation and native timing. Reject without meaningful benefit |
| P4-22 | P1 / portable scalar | 00 | Private snapshot and healthy-start trees | Separate controls, raw output and recurrence equivalence across two compilers, native selection |
| P4-30 | P1 / independent oracle | 00 | Private test trees, promoted with 10 | Independent Wet histories vs JUCE, signed-zero and subnormal sets, actual re-prepare with omission |
| P4-40 | P2 / native CI | 20, 21, 22, 30 | phase4/native-arm64-evidence and unmodified runtime inputs | Five variant full/focused suites, dumps and six matched native cells |
| P4-41 | P2 / native x86 | 10 | Single reserved local timing window | Four matched LTO cells, exact binary receipts, all latency/tail/crossing metrics, output and latency invariants |
| P4-42 | P2 / differential CI | 10, 30 | phase4/x86-platform-differential orphan | Native MSVC, Intel and translated x86 matched dump/focused tests, Linux Clang22 diagnostic realtime canary |
| P4-43 | P2 / finalist CI | 40, 60 | phase4/native-arm64-finalist orphan, staged exact 9c58f251 and b44cc32f | Full/focused ARM DSP/State and exact dumps, matched rotating rare-tail experiment, Linux ARM compiler lane |
| P4-50 | P2 / native host | 00, 41 resource release | Authorized #287 launcher, private Xvfb and owned test data | Verify focus, transport, two physical key symbols, exact atomically promoted files and isolation. Physical/named-host acceptance remains open |
| P4-60 | P1 / integration and independent review | 10, 20, 30, 40 | PRs 289 and 290, stacked at exact b44cc32f | Reviewed scope, exact-head normal CI, no production changes, final x86 requalification |
| P4-70 | P3 / integration | 41, 42, 43, 50, 60 | Owner report and engineering record | Per-area HD-37 evidence, all blockers, no authorization implied, exact final release check |

Repeated host stress metrics describe offline serial groups. The active
combined-head checks belong to P4-43 and P4-60. The first ARM workflow
syntax fault and the pre-execution timing-schedule cancellation are
preserved in CI_REGISTER.md with separate identities.
