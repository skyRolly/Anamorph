# Anamorph Phase IV decision record

## A. Executive summary

Main baseline 1a07921358982a4a945c17932f3fc235de6c9bcf, tree
3931025022b5f258700d9fe16d2801000d6bd56f. The diagnostic x86 candidate
reduces registered instruction counts in all bands. Direct stereo-paired
NEON won the Apple Silicon tournament for diagnostic review. Typical
time and P99 improved in all six ARM workloads. Extreme tails at 192 kHz
were mixed. Scalar recovery and current production routing are retained.
The optimization, numerical comparison, and source-review work is complete.
CI readiness is held by the native Intel AppKit recurrence on PR 289.
The stacked PR remains unmerged and in draft.

## B. Registered x86 HD-15

| Bands | Production reference | Phase III replay | Phase IV | Ceiling | Margin | Reduction |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 20,760,784 | 21,024,976 | 20,467,152 | 23,185,324 | 2,718,172 (11.724%) | 2.653% |
| 3 | 28,958,793 | 33,542,729 | 32,557,385 | 33,693,474 | 1,136,089 (3.372%) | 2.938% |
| 4 | 36,334,067 | 43,249,395 | 40,988,403 | 43,314,639 | 2,326,236 (5.371%) | 5.228% |

The production column is the registered reference. The fresh Phase III
and IV counts used the same GCC 14.2 Release non-LTO, Haswell,
noncontracting Callgrind 3.24 probe. It retained 48 kHz, 128 frames,
settled full Mix, no oversampling, 128 warm-up and 256 measured blocks.
Each fresh baseline and selected runtime count repeated exactly. Three
bands now have the tightest relative headroom. The selected measured
source is 1277c48f9f5ba5451bb4b12269eb026b1167eb4a, tree
b2f8e4449f74783724560f7d84fde122d86f750b, with identical runtime
inputs at PR 289. The exact stacked ARM head 9c58f251 independently
repeated all six registered x86 runs with the same counts and sinks.
The two freshly rebuilt x86 ELF .text sections matched in size, bytes
and placement. The only changed allocated section was the build ID.

## C. ARM64 native tournament

Apple M1 Virtual, macOS 26.7.3, AppleClang 21.0.0, Release thin arm64.
Run 50503933488 attempt 1 job 155833139008. Artifact 17316649191 is
3,244,326 bytes, SHA-256
21c28049770c8f932b1cd85775f87f84a26168ff9098834efc97531c7072ffbb.
Independent verification covered 765 manifest payloads and the raw
timings. Readback 50506301724 recalculated results without new execution.
The table gives medians of five repetition medians in microseconds.

| Workload | Integrated scalar | Direct NEON | Shift NEON | Scalar snapshot | Scalar healthy-start |
| --- | ---: | ---: | ---: | ---: | ---: |
| Settled 2 bands | 9.875 | 8.250 | 8.166 | 9.708 | 9.084 |
| Settled 3 bands | 13.542 | 9.250 | 9.333 | 13.583 | 13.833 |
| Settled 4 bands | 19.292 | 11.875 | 12.083 | 19.875 | 20.125 |
| Moving 4 bands | 83.875 | 55.834 | 56.708 | 85.833 | 86.750 |
| 192 kHz, 8x, 4 instances | 96.625 | 81.959 | 82.333 | 96.625 | 97.584 |
| 192 kHz, 8x, 8 instances | 387.209 | 327.458 | 329.541 | 386.500 | 390.188 |

The median paired change for direct was -17.702%, -31.694%, -38.390%,
-33.367%, -15.105% and -15.431%. Each pair improved in all five repeats.
The eight-instance P95/P99 improved from 445.041/470.500 to
368.375/395.000 us and crossings fell from 182 to 3 of 75,000. The
four-instance P99 fell from 121.916 to 105.916 us while crossings
increased from 1 to 27 of 150,000, mostly in one repetition. The
original data cannot attribute this to scheduling or the DSP path.
Bench __text grew by 4,596 bytes (2.59%). These are offline serial
engine groups. Named-host callback deadlines remain open.

The exact stacked finalist repeated both stress cells in alternating
order. On the virtual M1, group median/P95/P99 fell from
113.666/131.708/164.500 to 94.250/111.333/138.500 us at four instances,
and from 469.688/516.709/591.000 to 397.167/447.458/520.667 us at eight.
Every paired median improved. Crossings fell 269 to 23 of 150,000
for four instances and rose 317 to 441 of 75,000 for eight. In the
latter cell, 333 finalist crossings were in one repetition. Maxima
were 7.702 to 1.106 ms at four instances and 2.850 to 4.272 ms at
eight. The reversal across campaigns preserves the rare-tail
uncertainty. The typical improvement and exact outputs support the
diagnostic candidate.

## D. Candidate selection

| Candidate | Performance | Assessment |
| --- | --- | --- |
| Zero inactive x86 lanes | 20,565,456 / 32,819,529 / 41,447,155 Ir | Retained within selected combination |
| Higher-stage x86 pairing | 20,959,440 / 32,852,297 / 42,266,355 Ir | Larger recovery interface and slower at every registered band count |
| Zero-upper with packed validation | 20,467,152 / 32,557,385 / 40,988,403 Ir | Selected; retains occupied-lane arithmetic and scalar recovery |
| Direct NEON | Lower medians and P99 in all measured cells | Selected for diagnostic review; mixed rare stress tail |
| Shift/threshold NEON | Fewer static validation instructions; faster settled 2-band median | Direct won the other medians and both stress crossing comparisons |
| Scalar snapshot | Bit-identical in five matched compiler settings | No consistent Apple gain; retain current scalar |
| Scalar healthy-start | Bit-identical with omission witness; larger code | Improves settled 2-band, lacks broad gain; retain current scalar |

The x86 path validates packed float representations using VPTEST on
Haswell, and the existing ISA floor on generic x86. The ARM path follows
the scalar full-expression contraction behavior. It checks Dry input
before FP arithmetic and writes tentative states only after both lanes
pass. The existing scalar leaf owns ambiguous and rejected pairs.

## E. Numerical and exceptional correctness

The measured x86 runtime matched all 37 Phase III audio records and
passed 8,636 DSP, 342 H4, 972 LR4 and 21 Mono Maker checks. The exact
x86 PR head passed 976 focused assertions each under Haswell and
baseline x86-64. Omitting right-lane validation caused 16 intended
failures. The new Wet re-prepare oracle compares paired and forced
scalar histories to pinned JUCE and catches an omitted reset. The H4
reference, finite-last sample, repaired return and Dry ownership
remain independent.

All five native ARM variants passed their focused/full DSP and State
tests and matched 32 steady and five transition audio records. The
tournament direct candidate passed 8,619 DSP and 17,230 State checks.
GCC 14.2 and Clang 19.1.7 AArch64 QEMU runs directly compared scalar and
NEON raw words within each normal, noncontracting and opt-out mode.
On the direct path, omitting preguard or committing early fails the
fault witnesses. A deliberate intermediate multiply rounding fails
under default contraction and passes under contract-off. Rounded data
from dissimilar FP/compiler settings are kept distinct.

## F. Native and realtime performance

In 40 matched x86 Release LTO offline results, settled 2-band, 3-band
and moving 4-band medians fell 20.596 to 19.594, 168.031 to 142.180 and
261.500 to 237.532 us. The eight-instance 192 kHz/64/8x median fell
399.281 to 373.406 us. Both medians exceeded the 333.333 us period.
P99 there fell from 2,883.220 to 2,489.662 us. Crossings fell 150,000
to 141,334 of 150,000 while the maximum rose 70,738.369 to 91,051.901
us. Linked text grew by 704 bytes. NATIVE_X86.md has P95, P99,
maximum, RSS, hashes, matched configuration and exact binary receipts.
These measurements used an Intel Xeon Platinum 8573C KVM guest. The
seeded realtime canary and full diagnostic DSP run were also executed
with Clang 22 RTSan on the x86 PR head. Controlled KI-009 REAPER replay
has separate storage, focus and Save evidence and no deadline claim.

## G. Pull requests and verification

CI_REGISTER.md and PR_REGISTER.md bind results to exact sources and job
attempts. PR 289 covers x86 and the independent oracle. The direct
NEON review builds on this change. The development branch workflows
collect evidence with existing build options. They leave release and
normal validation routing unchanged.

## H. HD-37 decision

NOT READY - INCOMPLETE EVIDENCE. See HD37_ACTIVATION_READINESS.md.
Shipping source selection is unchanged. Actual candidate plugin PDC,
named-host performance, human Architecture Review and owner activation
approval remain distinct requirements.

## I. Release custody

The 0.11.0 Draft is ID 482511893. RELEASE_CUSTODY.md records beginning
and end identity, publication state, tag and eleven assets. RISK-017,
RISK-021 and RISK-022 retain their original dispositions.

## J. Recommended Phase V

1. Review the evidence-only follow-up for the same-window text
   completion failure in RISK022_RECURRENCE.md. Use the failing normal
   test process as the evidence target and retain the mandatory gate.
   Review the held diagnostic changes in dependency order after that
   gate can be addressed.
2. Obtain paced callbacks and actual PDC evidence in supported named
   hosts with exact candidate binaries, including 192 kHz, 64/128-frame
   buffers and 8x oversampling where supported.
3. Complete outstanding physical and named-host focus/transport,
   compatibility and audio/visual acceptance cases. Keep KI-009 open.
4. Pursue another three-band cost refinement only if a measured
   bottleneck warrants it. Keep numerical, recovery and activation
   requirements intact.
