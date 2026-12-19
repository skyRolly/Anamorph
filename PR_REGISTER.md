# Phase V pull requests

| PR | Exact head | Tree | Base |
| --- | --- | --- | --- |
| [291](https://github.com/skyRolly/Anamorph/pull/291) | 788fc1bcf4c70bbb92df21e0b42a54d8030ade8b | c05ca81d9d67c5a7354b0cff3ecf1907bcce459a | fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4 |

Bounded test-only AppKit evidence and the corresponding risk/testing
documentation. The reviewed source preserves the original assertion,
native receiver and Save boundaries, optional observer semantics,
existing workflows and shipping LR4 selection. No other Phase V PR
must precede this standalone diagnostic follow-up. The independent
technical review and omission results are in risk-review and risk-observer.

| Workflow | Run |
| --- | --- |
| Normal push Build & Validate | [50521623984](https://github.com/skyRolly/Anamorph/actions/runs/50521623984) |
| PR merge check | [50521636244](https://github.com/skyRolly/Anamorph/actions/runs/50521636244) |
| CodeQL | [50521636199](https://github.com/skyRolly/Anamorph/actions/runs/50521636199) |
| MSVC | [50521636156](https://github.com/skyRolly/Anamorph/actions/runs/50521636156) |
| Dependency review | [50521636185](https://github.com/skyRolly/Anamorph/actions/runs/50521636185) |

Both Phase IV PRs were owner-merged before this phase. Phase V has no
merge authorization.

## Actual terminal result

Normal push attempt 1 had 19 successes and three configured skips.
The PR check ran one successful merge-preview job and 17 configured
skips. Its merge preview db32e455 has the exact candidate tree.
Both CodeQL jobs, MSVC and dependency review passed. CodeQL and
PREfast primary locations contained no finding in the changed files.
The hosted native Intel run had 635 passing AppKit checks and a
verified complete trace. All source and review findings identified
during implementation were addressed. PR 291 was marked ready for
owner review once these scoped gates passed. It remains open with
auto-merge disabled. [Full native and CI readback](risk-review/PR291-CI.md)
