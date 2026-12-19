# Phase V integrated main baseline

Verified live GitHub and fetched source in an isolated Git object
store on 2026-12-19 UTC. The original local checkout remained at
07169286357dee133e6e313cc4af9278047341fd with starting tracked/untracked
status digest 3b2cb146487ba9cc539b52538f046380cd032431582d9e0e126f35119cdc5d2e
and 73 worktrees with listing digest
d643e696a03ab86f09a4a68557c7fc0d183849f1355229c437073e3c19165233.

| Revision | Commit | Tree |
| --- | --- | --- |
| Phase IV base | 1a07921358982a4a945c17932f3fc235de6c9bcf | 3931025022b5f258700d9fe16d2801000d6bd56f |
| #289 original x86 candidate | b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9 | 29a487b843a6fce38d86fd014112cb50fdc58a5f |
| #290 stacked candidate | 9c58f251708abd49a262b51d95ded3d3328a1cd4 | 86501163543510ecb0a8738e420f5b594345fd01 |
| #290 merge into #289 at 17:16:00 UTC | 05e96c6285aed66d08f3a6954b4801eeb7195b87 | 86501163543510ecb0a8738e420f5b594345fd01 |
| #289 merge and live main at 17:26:56 UTC | fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4 | 86501163543510ecb0a8738e420f5b594345fd01 |

The actual #290 merge parents are b44cc32f and 9c58f251. The #289
merge parents are 1a079213 and 05e96c62. GitHub names skyRolly as
merger of both. No open pull requests at the initial readback. The
two PRs have no submitted GitHub reviews or inline comments. Their
discussion retains the draft review skips and the owner's review
commands. The branch endpoint reports protected=false, the ruleset
endpoint returned an empty list, and the legacy branch-protection
endpoint was inaccessible to the integration (HTTP 403).

Fresh diff from 1a079213 to main contains only the diagnostic
LR4Xover.h, lr4_exceptional_tests.h, PERFORMANCE_BUDGET.md,
TESTING.md, and DOCUMENTATION_COVERAGE.md changes. CMake, all
workflows and dependency overlays, PluginProcessor, PresetManager,
the production crossover directory and the AppKit replay fixture
match the Phase IV base. The combined push 50516106385, CodeQL
50516114113, and MSVC 50516113962 finished after the merge. Their
recorded success remains separate from the exact main results.

Product version 0.11.0. JUCE 9.0.7 pin
ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a. CMake blob
b01fad58951475ceabf242d33aa7a21e0a2e460e and diagnostic selector
blob 44dac940fe43df8207455c89d1ceea101e44b96a. Production crossover
tree 9e0db91ae9f14df3f47636eb762214188dcc49d4. The three plugin
formats consume AnamorphDSP (CMakeLists.txt:407-418, 425-431, 537-540).
DSP/State/fuzz and bench/dump diagnostic routes remain separate
opt-ins with defaults OFF. Root LR4Xover.h forwards to the production
header for ordinary builds. Its diagnostic blob
6e55a470aaab546fc7306c9cfe6e99ac7cbd2993 retains the x86 zero inactive
words and compiler-selected VPTEST/movemask, the guarded ARM64
two-lane NEON arithmetic, and scalar recovery. The independent Wet
oracle in test blob 7517a97e8397e111f7b6e4ba200ab3510aab7858 preserves
the Phase IV corrected re-prepare setup and exceptional controls.

[PR 289](https://github.com/skyRolly/Anamorph/pull/289)
[PR 290](https://github.com/skyRolly/Anamorph/pull/290)
[Exact main](https://github.com/skyRolly/Anamorph/commit/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4)
