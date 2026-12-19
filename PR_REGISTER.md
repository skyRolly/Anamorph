# Phase IV pull requests

| PR | Head / tree | Exact base | Scope | Review order |
| --- | --- | --- | --- | --- |
| [289](https://github.com/skyRolly/Anamorph/pull/289) | b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9 / 29a487b843a6fce38d86fd014112cb50fdc58a5f | 1a07921358982a4a945c17932f3fc235de6c9bcf | Diagnostic x86 headroom and shared independent Wet oracle | First |
| [290](https://github.com/skyRolly/Anamorph/pull/290) | 9c58f251708abd49a262b51d95ded3d3328a1cd4 / 86501163543510ecb0a8738e420f5b594345fd01 | b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9 | Diagnostic direct ARM64 NEON and paired validation witness | After 289; recheck target base upon any owner-authorized integration |

Both PRs are unmerged and auto-merge is disabled. Exact-head CI and
findings are recorded separately. No activation or merge authorization
is supplied by Phase IV.

Final normal CI results were 18 success, one failure and three
configured skips for #289, and 19 success with three configured skips
for #290. The independent exact-source AI reviews found no corrective
issue. GitHub submitted reviews and inline threads were zero on each.
Both are in draft. The #290 base remains held by its mandatory
native Intel AppKit RISK-022 recurrence.
