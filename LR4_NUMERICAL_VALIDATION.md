# Phase V LR4 numerical and recovery qualification

Integrated main `fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4`, tree
`86501163543510ecb0a8738e420f5b594345fd01`, was fetched independently.
This full tree equals the Phase IV ARM finalist and differs from
pre-Phase-IV main only in the diagnostic LR4 header, focused tests
and three supporting docs. The production-selected crossover copies,
CMake routing, both independently default-off diagnostic options,
JUCE pin and overlays, and overall workflow definitions match the
prior integrated main. [Integrated tree](https://github.com/skyRolly/Anamorph/tree/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4)

## Actual integrated execution

Build & Validate 50517253295 attempt 1 completed at 18:04:00 UTC on
2026-12-19. The following counts come from the actual job logs and
retained Memcheck artifacts. Each listed suite had zero failures.

| Job and scope | DSP | State | Realtime or execution witness |
| --- | ---: | ---: | --- |
| 155874441306 Linux Clang release | 7,667 | 17,362 | Native X11 98 ordinary and 159 queued checks |
| 155874441755 Linux LTO | 7,667 | 17,362 | Full suites under shipping LTO codegen |
| 155874441650 Windows x86-64 | 7,642 | 17,197 | Win32 owned replay 116 and actual custody controls |
| 155874441601 macOS native arm64 | 7,642 | 17,207 | AppKit 635 and native production wrapper checks |
| 155874441601 Rosetta x86-64 | 7,642 | 17,207 | Separate translated DSP and State steps |
| 155874441740 native Intel macOS | 7,642 | 17,207 | AppKit 635 and native production wrapper checks |
| 155874441612 production ASan/UBSan | 7,642 | 17,362 | Both instrumented suites |
| 155874441641 diagnostic ASan/UBSan | 8,615 | 17,385 | Both instrumented suites, including LR4 assertions |
| 155874441612 production Memcheck | 7,614 | 17,362 | Both completed with zero Valgrind errors |
| 155874441641 diagnostic Memcheck | 8,587 | 17,385 | Both completed with zero Valgrind errors |
| 155874441731 production RealtimeSanitizer | 7,614 | -- | Seeded liveness canary and instrumented full DSP suite |
| 155874441667 production ThreadSanitizer | -- | 17,362 | Seeded race and D-2/Scope probes x5 |

The production and diagnostic libFuzzer jobs executed 6,769 and 6,688
bounded runs, respectively. The fuzz finding uploads were configured
skips on these successful executions. Both Memcheck ZIP digests
and CRCs were independently verified and each archived result names
two completed commands with exit 0. The checks use the run's original
instrumented profile. The numerical inventory differs between
configurations as recorded above. [Integrated run](https://github.com/skyRolly/Anamorph/actions/runs/50517253295) [Production Memcheck artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17322598725) [Diagnostic Memcheck artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17322072839)

- Production Memcheck artifact 17322598725, 57,439 bytes, SHA-256
  `e5c8a7f9a917cbc5a5d4ed08b519cde4bc8bc2113a233f70b77431d8682f334f`.
- Diagnostic Memcheck artifact 17322072839, 57,501 bytes, SHA-256
  `0ae055fd0c833012945fa76ae2254cefc25bf3e01e74966aeea7fea769aea647`.

## Matched Phase IV execution on the same source or guarded ancestor

Seven original hosted archives were read back in memory and checked
against their GitHub SHA-256 metadata, every ZIP CRC and all 1,354
manifest payloads. The actual composed ARM finalist tested the full
integrated tree. Its scalar b44cc32f baseline and the finalist agree
on all 32 steady and five transition dump records in each execution
environment. The x86 Windows, Intel and Rosetta differential lanes
tested b44cc32f against the earlier diagnostic x86 baseline. Composition
preserved the x86-active runtime. The independent frozen x86 registered
probe rebuilt both x86 parent and composed finalist and found identical
allocated executable text and data apart from the build-ID note.

| Artifact ID and scope | Payloads | Verified ZIP SHA-256 | Original result |
| --- | ---: | --- | --- |
| 17318390805 Apple M1 Virtual native arm64, AppleClang 21.0.0 | 199 | 1b809257e86a2e67a90c338060421524810ddce4dbab121769270b7f6677c47a | Integrated-tree DSP 8,619 and State 17,230, exact dumps |
| 17317568590 native virtual Linux AArch64, GCC 13.3 | 124 | 828da6fcf33d0ceb4fbfba8c3790a07824952a32167a8fbcadde87cf2a70f1ed | Integrated-tree DSP 8,644 and State 17,385, exact dumps |
| 17317432198 native Intel macOS, AppleClang 17.0.0 | 80 | 49b652a7041074daef9a8fc36decdba61c395df28ad8bf58fbe9f46ff1a74b12 | x86 ancestor diagnostic DSP 8,615 and exact dumps |
| 17317386575 native Windows MSVC x64 | 83 | 9699d5f0f6079f71c07560fd1ea5c7da26411fcc5402f1a049fba32e117c89bd | x86 ancestor diagnostic DSP 8,615 and exact dumps |
| 17317323667 Rosetta x86-64, AppleClang 21.0.0 | 87 | 1ee86a3adb94c421e056bb9f2fb64bc4e0fd39525a7f1c8b7d137452d6aec61a | x86 ancestor diagnostic DSP 8,615 and exact dumps |
| 17316149750 Clang 22.1.8 diagnostic realtime | 16 | 55cefccba72519449caf39c1becc2f5e0250723d5e44579bbedc798bb580ef3d | x86 ancestor seeded violation exit 43 and 8,587 clean DSP checks |
| 17316649191 original Apple Silicon tournament | 765 | 21c28049770c8f932b1cd85775f87f84a26168ff9098834efc97531c7072ffbb | Five original variant test and timing identities retained |

Each hash comparison is within its own compiler, execution architecture
and FP mode. Linux AArch64 remains exploratory. The preceding GCC
14.2 and Clang 19.1.7 AArch64 QEMU comparisons cover low-level direct
NEON and SIMD opt-out under default and disabled contraction. The raw
normal, contraction-off and forced-scalar traces and mutation receipts
retain their earlier emulation scope. [Finalist run](https://github.com/skyRolly/Anamorph/actions/runs/50507264926) [x86 comparison and RTSan](https://github.com/skyRolly/Anamorph/actions/runs/50506094032) [Original ARM64 tournament](https://github.com/skyRolly/Anamorph/actions/runs/50503933488)

## Reviewed numerical boundaries and detector liveness

The x86 path zeroes inactive upper words. Target VPTEST and generic
movemask check the same lane-wise grouped exponent before stores.
The ARM64 path requires JUCE NEON/SIMD and excludes the Windows
platform. It follows the scalar full expressions and preserves the
compiler's contraction policy. Dry inputs prevalidate before FP
arithmetic. Both architectures validate all tentative output and
state before either lane commits. A rejected pair reaches the existing
scalar owner at the first unprocessed leaf. The mono/scalar build
route and the default production header remain separate.
[Paired leaf](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/src/dsp/LR4Xover.h#L232-L376)

Existing focused tests cover exact paired and scalar Wet output and
JUCE reference re-prepare history, signed zero, subnormal inputs,
close cutoffs, Dry pre-arithmetic validation and cross-aliasing,
healthy split and surviving banks, finite-last-output, repaired-block
timing, and mixed cutoff changes. The ARM finalist H4 342, Mix-zero
430 and LR4 980 checks ran on both native ARM platforms. Phase IV's
right-lane omission detected 16 failures. The independent 192 kHz
re-prepare reset omission detected four failures. Missing ARM Dry
preguard and premature state commit failed their intended witnesses.
The full integrated diagnostic suites exercise the same tests with
their architecture-specific SIMD selection. [Focused LR4 tests](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/tests/lr4_exceptional_tests.h) [Read-only Phase IV evidence](https://github.com/skyRolly/Anamorph/tree/619201b0bd72a8959b53e2422d4f3bd07e4cc262)

The diagnostic evidence supports unchanged LR4 optimization and
recovery on the integrated tree. Native wrapper PDC, paced callback
deadline qualification, unsupported ARM platform behavior, and owner
activation remain separate requirements.
