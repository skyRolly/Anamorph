# Phase V registered HD-15 qualification

Observed 2026-12-19 UTC. Main
`fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4` and the measured Phase IV
combined head `9c58f251708abd49a262b51d95ded3d3328a1cd4` both resolve to
tree `86501163543510ecb0a8738e420f5b594345fd01`. A fresh exact Git fetch
and whole-tree diff confirmed the identity. The changed commit
ancestry does not change any tracked source, driver, tool selection,
dependency pin, patch, test or workflow input. The counts in the
Phase V column are the revalidated measurements of this identical
input tree.

| Bands | Production reference | Phase IV | Phase V applicable count | HD-15 ceiling | Margin |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 20,760,784 | 20,467,152 | 20,467,152 | 23,185,324 | 2,718,172 (11.7237%) |
| 3 | 28,958,793 | 32,557,385 | 32,557,385 | 33,693,474 | 1,136,089 (3.3718%) |
| 4 | 36,334,067 | 40,988,403 | 40,988,403 | 43,314,639 | 2,326,236 (5.3706%) |

HD-15 passes for all registered band counts. Three bands have the
tightest normalized utilization at 96.628163%. The production
reference values retain their historical scope. Native deadline
qualification is separate under [ADR-0074](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/design-decisions/ADR-0074-h4-dry-state-reentry.md#L183-L187).

## Workload and identity

- GCC 14.2.0 (Debian 14.2.0-19), Release without LTO, Haswell,
  `-ffp-contract=off`, Callgrind 3.24.0 with collection off at startup.
  The driver counts both `setParameters` and `process` for the 256
  measured blocks after 128 warm-up blocks, at 48 kHz, 128 frames, no
  oversampling, settled full Mix. All six retained commands carry
  those inputs. [Registered driver](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/worklogs/h4-dry-state-0102/h4_count.cpp)
- Driver SHA-256
  `200f6ae088d5f14c796f665dcfc87ca376d4aab67d3ba8f325ee614a6f64756b`.
  Frozen recipe manifest
  `ca493b0963468c83c5de339591b7ac440abdc92e0c827272ca8e6509a1c97b98`.
  The original receipt rebuilt the driver, AnamorphEngine, MonoMaker,
  MultibandWidth and SoloMonitor translation units. I verified all
  seven retained tool hashes, five linked runtime library hashes and
  18 reused object hashes against their receipts.
- JUCE pin `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The exact
  integrated X11 patch SHA-256 is
  `7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d`.
  The retained prepared source receipt records the same pin and patch
  with inventory SHA-256
  `2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6`
  for its 5,835 entries.
- Combined diagnostic count ELF SHA-256
  `cf96abad25dc291ed5f26eb5077a9685583fc1df0ecbec42f99916734625d12d`.
  Its allocated sections agree byte-for-byte with the separately
  rebuilt x86 parent apart from the build ID. Executable text SHA-256
  `d8ea581e27350a688f9aeff6fbf725ecea00e45a3bf3c74df991e3839113f0f1`
  covers the same 322,897 bytes and virtual placement.
- All three verified Phase IV archives came from immutable Git
  `619201b0bd72a8959b53e2422d4f3bd07e4cc262`. ZIP CRCs, external hashes,
  and all 362 manifest payload hashes checked. The 29-payload stack
  archive independently verified at
  `d4f2af8fb21d675b778eb334d66fe3234a2a096b2bb50fdfc42a6f749c7493b5`.
  All six Callgrind graph hashes and their summary and totals values
  match the counted receipts. Exit statuses were zero and the
  per-band checksum sinks repeated exactly. [Archive and raw receipts](https://github.com/skyRolly/Anamorph/tree/619201b0bd72a8959b53e2422d4f3bd07e4cc262/raw-receipts)

## Three-band cost attribution

I reconstructed self cost from both original registered 3-band traces,
excluding call arcs. Each sum closes at 32,557,385 Ir.

| Active owner | Self Ir | Share |
| --- | ---: | ---: |
| Stereo Wet bank lambda | 8,716,288 | 26.77% |
| Stereo Dry bank lambda | 8,060,928 | 24.76% |
| Prepared bank outer function | 2,698,496 | 8.29% |
| Engine processSlice | 7,372,688 | 22.65% |
| LoudnessMatch process | 3,417,429 | 10.50% |

Thus the three prepared-bank owners account for 59.82%. The inlined
paired load at LR4Xover.h line 242 has 1,343,488 self instructions
attributed to it, and the precommit grouped check at line 307 has
393,216. Debug line mapping couples generated instruction sequences
to these labels. The figures narrow an instruction-level live-range
and data-motion study. A measured candidate would need to preserve
pair rejection, state commitment and aliased Dry order with omitted-
protection controls and the registered ceilings.
