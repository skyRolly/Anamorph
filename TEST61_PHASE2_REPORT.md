# Anamorph Test 61 Phase II investigation

All times are UTC. This is a diagnostic investigation, not release validation
or a product fix. The owner authorized at most four native full-DSP-suite
executions: original and observer on Rosetta and native Intel, once each.

## Immutable starting evidence

- Main `98232689b7dd689b61ff3c56a1842a3d79ed9d25`, tree
  `65f37e55175e5fe797f40eb184bb96306afbb7e6`.
- Original failing run `49167681691`, job `151250943811`, artifact
  `16699975625`: Test 61 reported `written=17199`, `got=16384`,
  `index=10949`, with equal printed hexadecimal pairs. DSP: 7621 checks,
  one failure. The subsequent translated State suite did not run.
- Original artifact ZIP SHA-256
  `731099d4570c1dc2430846690c35b7aa060530179984a99eaf633e6df85a1c05`;
  the x86_64 thin executable SHA-256
  `eca9b6a17cc7a5741d99275e6742aaf5dd5a7e5baedbb969f86af6cf39ea9d45`.
  All 24 original manifest entries were verified. The original full evidence
  package and earlier analysis are preserved at
  https://github.com/skyRolly/Anamorph/tree/6154beeabd224f718d71f4a5ad840bc45505b421
- Effective JUCE commit `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`;
  Darwin patch SHA-256
  `e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015`;
  prepared inventory SHA-256
  `dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab`.

## Phase A: preserved original executable

Run https://github.com/skyRolly/Anamorph/actions/runs/49182657685 at diagnostic
head `6f1f1b2948ccee4e2f52b59c716cd16655aef3d3` executed the verified original
thin x86_64 slice exactly once on each runner, following all preceding DSP
suite tests. The binary digest matched before and after both runs. Both
reported 7621 checks and zero failures; neither performed the State suite.

- Rosetta job `151298998118`, artifact `16704772941`: macOS 26.7.3 (25G342),
  Apple M1 Virtual, runner image macos26 `20261207.0551.1`. AVX2 probe passed
  and reported `translated=1`. Process exit 0, no timeout, Test 61 observed.
  Execution 2026-12-14T00:05:44.575264+00:00 to 00:06:24.642584+00:00.
- Native Intel job `151298998407`, artifact `16703819504`: macOS 26.7.3
  (25G342), Intel Core i7-8700B, runner image macos26 `20261208.0923.1`.
  AVX2 probe passed and reported `translated=0`. Process exit 0, no timeout,
  Test 61 observed. Execution 2026-12-14T00:06:06.013590+00:00 to
  00:06:50.362023+00:00.

These are two nonreproductions under specified later environments. They do not
turn the historical failure into a pass, reproduce its process state, or
establish a cause. The extracted thin slice is byte-identical to the slice of
the original universal file; its enclosing file format differs from the
universal file used by the original workflow.

Before those executions, run `49182541399` failed at a setup check on both
runners, before the DSP command started. `lipo -extract` made a single-arch
fat container (`cafebabe`) while the retained artifact was thin. All 24
original artifact entries had verified. The setup changed to `lipo -thin`;
the failed job logs and setup artifacts remain in this package.

## Observer construction and controls

The nonshipping diagnostic uses `vucomiss`, stores the actual XMM inputs and
reads ZF/PF/CF through `setcc`, follows `jne`/`jp`, and captures MXCSR before
and after. It preserves Test 61's exact equality requirement, left-to-right
short circuit, inputs and existing assertion. It is not the original binary:
extra calls, stores, comparisons for the retained target observation and changed
code layout can affect reproduction. The observer and flag reads themselves
are not independent proof against translator or instrumentation faults.

The historical position is captured even on a pass; a first failing
comparison is reported separately. Slot/tag, destination and any available
source-vector reads are explicitly later observations. The first diagnostic
build run `49183790567` was cancelled before any diagnostic full-suite run
because it lacked the target-position snapshot. Build `49184121676` compiled
successfully but its verifier found two same-named Mach-O symbol-table entries
and stopped before the native controls or full suite. Inspection showed a
`N_FUN` debug record and one section-defined symbol at the same address.
The verifier was corrected to distinguish them, reject duplicate real
definitions, and check its instruction-byte mutation controls. The actual
retained x86_64 build from that attempt matched the expected compare sequence;
that attempt remains a failed prerequisite, not a passed native suite.

Supporting local Linux x86_64 controls passed nine equality cases and detected
four observer mutations (operand, zero flag, unordered flag, branch). A
standalone harness derived from the actual Test 61 body passed six checks,
then a selected one-bit destination fault produced the expected captured word
and the original frame-order assertion failure. Runner status mocks detected
wrong hash, timeout, missing marker and nonzero DSP outcomes. These are local
controls, not macOS or full-suite evidence.

The corrected observer build was produced in run `49184611291`, job
`151305220730`, at diagnostic commit
`82faea049b8a613924c9e5251aea239d4d1fe07d`, tree
`6505d4c3f870ba84bb734c68fd6a9a86fcca5fee`. It preserved the exact main base,
changed only diagnostic workflow/test/support files, and used the verified
JUCE identity above. Build commands retain `-march=haswell` and
`-ffp-contract=off`. The universal executable SHA-256 is
`cce4a5faafcfb19edd5c8349e52020d10ffce02d7540bda7533c6f6881fab10c`;
the x86_64 slice SHA-256 is
`dc7aefa505472a5da70e9b133a060fc539b3bc9537370f174ab5c16925ed79c4`.
The build artifact `16706051208`, SHA-256
`83c76229a394fae70cb7ee07d66d8b2d8fb3eb4b75fd21dd4b39da20f9857b21`,
passed ZIP CRC and all 53 payloads in its manifest.

The actual x86_64 function at `0x1000050c0` stores xmm0/xmm1, compares those
registers with `vucomiss` at `0x1000050d1`, records flags with `sete`, `setp`
and `setb`, then follows `jne` and `jp`. The machine-code verifier's debug
symbol, duplicate-definition and three instruction mutation controls passed.
The Apple-hosted focused observer controls passed nine comparisons and detected
four mutations. Its focused positive Test 61 run passed six checks; its seeded
one-bit destination fault recorded `lhs=4637d001 rhs=4637d000`, zero equality
flag and the intended original frame-order assertion failure (exit 1). These
focused executions preceded the observer full-suite dispatch and are not
reported as full-suite results.

## Phase B: full-suite observer

Run https://github.com/skyRolly/Anamorph/actions/runs/49185139218 used the
validated x86_64 observer slice above, once on each platform. Both downloads
verified the complete 53-payload build manifest, and both executions verified
the binary SHA-256 before and after. Both completed the full DSP suite with
7621 checks and zero failures; neither ran the State suite.

- Rosetta job `151306925896`, artifact `16705956978`: Apple M2 Pro Virtual,
  macOS 26.7.3 (25G342), image `20261207.0551.1`. AVX2 passed and the
  process reported `translated=1`. Execution
  2026-12-14T00:27:54.515110+00:00 to 00:28:26.821083+00:00, exit 0.
  Artifact ZIP SHA-256
  `a2a6e89be93cf94c9de386eb62347a0cfb86a372a7ef8dee78896fc6283657d3`.
- Native Intel job `151306925626`, artifact `16705567808`: Intel Core i7-8700B,
  macOS 26.7.3 (25G342), image `20261208.0923.1`. AVX2 passed and the
  process reported `translated=0`. Execution
  2026-12-14T00:28:07.495331+00:00 to 00:28:36.394635+00:00, exit 0.
  Artifact ZIP SHA-256
  `82cf61977734a8352d63dd8ba09b49d71242b47fc2ce5e4009d5b133096a82cd`.

At the historical position in both nonfailing runs, the observer reported:

```text
side=L lhs=4637d000 rhs=4637d000 zf=1 pf=0 cf=0 branch_equal=1 mxcsr_before=00001fbf mxcsr_after=00001fbf
side=R lhs=c637d000 rhs=c637d000 zf=1 pf=0 cf=0 branch_equal=1 mxcsr_before=00001fbf mxcsr_after=00001fbf
```

No `PHASE2_COMPARE` failure record occurred in either run. These observations
are from new passing processes and a changed test executable; they do not
supply the original failed comparison operands, flags, or FP controls. A
matching target-position observation is not proof that the original failure
had equal operands or the same flags. All four authorized native full-suite
executions are now consumed; no further execution is implied by this report.

## Causal status and release implications

**INCONCLUSIVE NONREPRODUCTION.** No newly confirmed Test 61 recurrence,
comparison-time mismatch, flag anomaly or branch anomaly was observed. The
original failure remains a real, unresolved failure. Its print path reloads the
right sample, so the equal displayed pair cannot distinguish a comparison-time
operand difference from a comparison/branch or reporting anomaly. Historical
and current failures used different ring implementations, so a common cause
is not established. The prior static comparison found identical file-backed
x86_64 code sections in the failing and reviewed passing binaries, but that
does not establish identical headers, runtime state, translation or host state.

Remaining hypotheses include comparison-time sample corruption or a transient
reload difference, incorrect comparison/flag or branch execution, compiler or
runtime interaction, Rosetta translation, earlier memory corruption, and a
fault in the reporting or diagnostic observer. No one hypothesis is confirmed.
The observer adds calls, stores and code-layout differences, and its register,
flag and branch observations share the same execution environment they inspect.
The local and hosted seeded controls establish diagnostic liveness only.

No ScopeBuffer, DSP, JUCE, floating-point, test-tolerance, gate or product
change is proposed without causal evidence. A production change that modifies
ADR-0070's atomic-window contract, threading, DSP order or other gated areas
requires the applicable human Architecture Review and compatibility/realtime
validation. The owner's Phase II diagnostic approval is not that production or
release approval.

For 0.11.0, practical choices are to keep the existing failed gate blocking and
defer release while obtaining an owner-approved, evidence-driven follow-up; or
to ask the owner and repository governance process to consider the residual
risk and any specific release decision. These diagnostic passes alone are not
a gate waiver, a causal repair, State-suite success, or authorization to
release. No further native full-suite experiment is authorized by this record.
