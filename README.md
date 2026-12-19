# Phase IV x86 diagnostic differential

This disposable harness branch has no product source, normal workflow, or PR.
Its push trigger is limited to `phase4/x86-platform-differential` in
`skyRolly/Anamorph`. Main and PR #289 continue their regular validation.

| Role | Immutable commit | Tree |
| --- | --- | --- |
| Integrated baseline | `1a07921358982a4a945c17932f3fc235de6c9bcf` | `3931025022b5f258700d9fe16d2801000d6bd56f` |
| PR #289 candidate | `b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9` | `29a487b843a6fce38d86fd014112cb50fdc58a5f` |

Each comparison uses fresh independent Release builds on one runner.
The Windows lane uses the Visual Studio x64 generator, MSVC 14.30 or later,
AVX2 and the repository's default non-contracting precise behavior. Intel
macOS uses thin x86_64 Ninja builds on `macos-15-intel`. The Apple Silicon lane
runs thin x86_64 under Rosetta with an explicitly checked AVX2 prerequisite.
Both Apple lanes use the normal Haswell and FP contraction flags and
deployment target 10.13. Only the numerical test and dump targets are built.

Both diagnostic routes are explicitly enabled. Each lane verifies the actual
sources and relevant flags used by CMake plus the pinned prepared JUCE source
and helper identity. It runs focused LR4 and H4, the complete DSP suite, and
the existing dump instrument with its negative controls. The existing parser
must accept and exactly match all 32 steady and all five transition records.
The two raw dump outputs must also match byte for byte within each lane.

The separate Linux job executes only the candidate. It uses the repository's
Clang 22 installer, original RealtimeSanitizer liveness canary and original
RelWithDebInfo driver flags with the diagnostic DSP route enabled. Its
evidence records the expected canary violation and the actual DSP exit.

The artifacts identify source, build, executable, runner and commands. They
retain partial logs and nonzero status, and include the relevant executables
when a test or a raw comparison fails. These executions provide diagnostic
numerical and runtime-safety evidence. Native callback timing, normal product
CI and production activation have separate gates.
