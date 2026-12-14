# Test 61 Phase II nonshipping observer

Owner authorization: one preserved-binary full DSP run and one observer full
DSP run on each of Apple Silicon with Rosetta and native Intel. The base is
`98232689b7dd689b61ff3c56a1842a3d79ed9d25`. No result here changes the failed
main gate, production ScopeBuffer, JUCE, a release decision, or ADR-0070.

The diagnostic branch changes only the Test 61 observation, its isolated
controls and the manually dispatched diagnostic workflow. No other product
source or default-branch workflow is changed. The full DSP order, inputs,
short-circuit ordering, exact floating equality requirement and existing
check/failure propagation remain. The standalone bad-sample selector changes
one test-owned destination word only when explicitly selected; it is not used
by the full-suite diagnostic.

## Observer limitations

The original compiler emitted inline `vucomiss` and `jne`/`jp` branches in the
Test 61 loop. The diagnostic uses a non-inlined test-only function: it copies
both XMM operands, reads MXCSR, executes `vucomiss`, records ZF/PF/CF using
`setcc`, follows `jne`/`jp`, and reads MXCSR again. C++ left-before-right
short-circuit evaluation remains, but the additional function calls, stores,
FP-control observations, and changed code layout can perturb timing,
register allocation, optimization, and translation. A diagnostic pass is
therefore inconclusive about the original failure. `setcc`, the captured
operands and branch marker are observations by the same execution environment;
they are not independent proof that the translator or observer is correct.

The first reported failing comparison is printed, with comparison-time
XMM words, flags, branch marker, and MXCSR. The observer also retains the
comparison-time record at the historical position (`written=17199`,
`got=16384`, `index=10949`) even if no failure occurs there; it reports an
unreached or short-circuited comparison explicitly. Later destination words and the
atomic ring slot tag/payload are explicitly labeled `PHASE2_LATER`; they are
not represented as the values at the comparison. A source-vector word is
reported only if the failing absolute position belongs to the most recently
filled source block. No logging or new access is placed in shipping DSP.

The actual diagnostic x86_64 machine code is checked before full execution:
the ABI XMM operands must be stored from the same registers consumed by the
`vucomiss`; the flag stores and `jne`/`jp` sequence must match the verified
bytes. A positive focused Test 61 run, a one-bit seeded sample failure and
independent operand/flag/branch capture mutations must reach their intended
outcomes before either observer full-suite execution is dispatched. The
machine-code verifier has independent code-byte mutation controls. Compilation,
setup failures, missing markers, timeout or a crash are incomplete controls,
not successful negatives. No debugger is used.

## Phase A observations

The original artifact `16699975625` and its manifest were verified. The first
workflow attempt used `lipo -extract`, which produced a one-architecture fat
container and failed a thin-file comparison before any DSP execution. The
setup was corrected to `lipo -thin`; both verified original executions then
completed once in run `49182657685`. Both reported 7,621 DSP checks and zero
failures. The original x86_64 SHA-256
`eca9b6a17cc7a5741d99275e6742aaf5dd5a7e5baedbb969f86af6cf39ea9d45`
matched before and after on both runners. These are separate nonreproductions,
not a retrospective pass or a causal explanation of the original failing run.
