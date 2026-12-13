# Rosetta Test 61 recurrence: evidence and bounded proposal

## Scope and disposition

The original failing main run is a real failure with an unresolved cause.
This packet contains source and retained-binary analysis, not a product fix or
an executed Rosetta diagnostic. No retry of the failed job was requested. The
retained 2026-10-25 observation and the current occurrence remain distinct.

## Original and comparison identities

- Main source `98232689b7dd689b61ff3c56a1842a3d79ed9d25`, tree
  `65f37e55175e5fe797f40eb184bb96306afbb7e6`; run 49167681691,
  macOS job 151250943811, attempt 1, artifact 16699975625.
- Original ZIP SHA-256
  `731099d4570c1dc2430846690c35b7aa060530179984a99eaf633e6df85a1c05`;
  ZIP CRC and all 24 payload manifest entries verified.
- Original universal executable SHA-256
  `6aa6d87330b26267c758f8d10ffbfc1609d99473ad7ce3dc48f040283de81e6a`;
  x86_64 slice SHA-256
  `eca9b6a17cc7a5741d99275e6742aaf5dd5a7e5baedbb969f86af6cf39ea9d45`.
  UUIDs: x86_64 `43572FD5-D839-3405-8364-6AE0D273610F`, arm64
  `F7A7E042-F669-3D8B-B2E8-C353F86AEBF2`. The thin x86 bytes were verified
  against the universal file's actual fat slice. The workflow checked the
  executed file against its receipt both before and after execution.
- Effective JUCE commit `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`, Darwin
  overlay SHA-256 `e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015`,
  prepared inventory `dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab`.
- Runner image `macos26` / `20261207.0551.1`, macOS 26.7.3 build 25G342,
  VirtualMac2,1 arm64, 3 reported logical CPUs, Xcode 26.6 build 17F113,
  SDK 26.5, Apple clang 21.0.0 (clang-2100.1.1.101). The retained command
  uses Release `-O3`, C++23, x86_64 `-march=haswell` and
  `-ffp-contract=off`; the DSP target link command does not contain LTO.
  `ROSETTA_ADVERTISE_AVX=1`, `ANAMORPH_TEST_RUNNER=arch -x86_64`.
- Reviewed-pass source `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`, run
  49156834747/job 151216250289, artifact 16695215070; ZIP SHA-256
  `dbc773602e71478031359420ed2f006f34ca7b028f16f3cccd1379f6351cc0fc`.
  All 24 entries were verified. Its x86_64 slice SHA-256 is
  `1a1e39e7315cb9e67e75c2d6429d31b0ce29846fe6bdb1c103a95be22a37d97d`;
  UUID `83486F3F-E5BB-3822-A6AE-07C4870A3E89`. The source files under
  `src/`, `tests/`, `cmake/` and CMakeLists.txt did not change between
  these two source commits.

The x86_64 executables differ as complete files and have different UUIDs.
All 22 named file-backed Mach-O sections compared by the included script,
including the complete 1,571,312-byte `__TEXT,__text`, `__TEXT,__const`
and `__TEXT,__cstring`, match byte for byte. The text SHA-256 is
`ead5660534782aa3351ce2a6932a723aae62456c632437460fbb4e891084c991`.
This does not compare headers, link-edit data, runtime libraries, ASLR,
translation or dynamic process state. Recorded library names/versions match;
the paths in the receipts differ. The reviewed runner reported 5 logical CPUs;
ccache reported 204/210 hits there and 27/210 in the failing run. These
differences do not establish causality.

## What failed and what was not captured

The failing x86_64 DSP process exited 1: 7,621 checks, one failure. Test 61
reported `written=17199`, `got=16384`, `index=10949`, with both printed
pairs `(0x1.6fap+13,-0x1.6fap+13)`. The expected integer is 11,764
(`0x4637d000`, negative `0xc637d000` as float32). Counts were exact. The
following translated State suite was not executed. Native arm64 DSP and
State passed in that job; they are not the failed translated run.

The historical main 14bde706/run 40221042187/job 121252472086 reported the
same write and count, index 15933 and equal printed pairs; it had 940 checks
and one failure before translated State. The Test 61 function body is
byte-identical to the present source, but the old ring used plain arrays and
JUCE 9.0.4; current main uses ADR-0070 atomic slots and JUCE 9.0.7. Both
failures occurred at the 39th 441-frame write. With oldest frame 815, the
current index maps to ring slot 11764 before the window wrap, whereas the
historical index maps to slot 364 after it. This does not establish a common
cause or implicate either ring implementation.

The actual retained x86 code in the ordinary loop is in
`test61-main-loop-x86-disassembly.txt` (unslid Mach-O addresses). At
`0x100034bb5` it loads the left float into xmm2; `vucomiss` at
`0x100034bbb` compares that register with expected xmm1. If left compares
equal, the right float is loaded into xmm0 and compared with the negated
expected value at `0x100034bd3`. `jne` and `jp` take the mismatch path.
For the later print the left value is converted from xmm2, while the right
value is loaded again from the destination at `0x100034c04`. Thus the log
does not reveal which side took the branch, the right operand used by the
comparison, or the flags then. A changed first read versus reload, bad operand,
comparison/branch execution, compiler/codegen interaction, prior memory
corruption and reporting/conversion faults remain hypotheses. The machine
code inspection identifies the path; it does not establish what Rosetta did.

The printed values are finite normal integers exactly representable in
float32. Signed-zero treatment and denormal flushing cannot by themselves
explain inequality of those printed values. The artifact has no Test 61
operand-bit, branch-flag or FP-control snapshot. Test 69 later reports x86
MXCSR `0x00001fbf` before its guard in both runs, but it executes after
Test 61 and is not evidence of the FP environment at the failing comparison.
The Test 69 captures concern a different test and do not contain Test 61's
destination buffers.

## Capture primitive: local feasibility only

`capture-primitive.cpp` is a standalone, nonshipping native Linux x86_64
control, not an altered Test 61. It records both XMM input words, MXCSR
before/after `vucomiss`, ZF/PF/CF as read by `setcc`, and the `jne`/`jp`
branch outcome. Those flag reads are not independent hardware truth: the
translator or observer could also misexecute them. Its
disassembly is retained. With Clang 22.1.8, `-O3 -march=haswell
-ffp-contract=off`, nine equal, unequal, signed-zero, infinity and quiet-NaN
controls passed. Four disposable mutations, respectively corrupting operand
capture, ZF, unordered status and branch direction, each exited 1 at the
intended control. These are native Linux controls, not a Rosetta run or proof
that an instrumented full suite reproduces this failure.

## Proposed bounded experiment for owner review

1. On isolated owned macOS runners, execute the preserved original universal
   executable at most once under Rosetta and once as the identical x86_64
   slice on native Intel. Verify its SHA before/after, AVX2 availability,
   environment, OS/runtime, CPU and process status. Capture the full output
   and label any State run separately. This is a differential control, not a
   retry that turns the original failure green.
2. In a separate nonshipping full-suite diagnostic build of the exact main
   source, retain Test 61's input sequence, short-circuit evaluation and all
   original count/frame/clamp/oversized assertions. A test-only comparison
   observer based on the primitive records, at the first failed comparison,
   the side, input XMM float32 words, expected words, ZF/PF/CF, actual
   `jne`/`jp` branch outcome and MXCSR around that same comparison. It also
   records written/got/index, source/expected identity and later destination
   or atomic-slot reads, explicitly labeled as later observations. Do not use
   a reload or recomputed comparison as the original operand/branch witness.
3. Before a native run, inspect the diagnostic machine code to confirm that
   the stored input words are the registers consumed by the same `vucomiss`,
   and that `setcc` stores do not change flags before the `jne`/`jp` branch.
   Demonstrate a deliberately wrong sample, a captured-operand mutation and
   a flag/branch mutation each fail the unchanged assertion or observer. Run
   the diagnostic at most once per architecture; retain each result, process
   status, executable/slice hashes and raw evidence. A signal or missing
   record is incomplete, never a pass.
4. If operand words differ, compare the first captured destination, expected
   value and separately labeled later slot/tag/source observations. If equal
   finite words produce unequal/unordered flags, investigate comparison or
   captured-state execution. If flags indicate equality but the branch says
   otherwise, investigate branch/flag handling. None alone proves a Rosetta
   defect: the diagnostic changes code layout and can perturb reproduction.
   Nonreproduction is inconclusive. Native Intel and Rosetta have different
   host/runtime conditions even with the same executable.

The earlier standalone `scope_ring_diagnostic.cpp` captured once, but did not
run the full suite and did not capture the actual original compare flags. Its
translated LLDB route timed out and left debugger-service cleanup limitations.
The proposed first pass needs no debugger, global process signaling or change
to the accepted ADR-0070 protocol, realtime path, JUCE pin or shipping gates.
Any production change requires causal evidence and applicable review.
