# Phase V tail-latency readback

Both Phase IV ARM64 benchmark archives were retrieved again and verified from
their exact GitHub artifacts. ZIP CRC and all manifest files passed. The test
was offline, serial `AnamorphBench --engine-group-json` execution on hosted
Apple M1 Virtual. Both machines report macOS 26.7.3 build 25G342, three vCPUs,
Apple clang 21.0.0, SDK 26.5 and native arm64. The tournament used runner image
20261215.0569.1 and the finalist used 20261207.0551.1. Cross-campaign variation
is informative and lacks a controlled common machine. The raw sample groups
time one serial batch of engine calls. There is no DAW wrapper, pacing, GUI,
audio device, scheduler wait trace, dropout count or per-callback CPU time in
the timed groups. The nominal period is the comparison threshold.
[Timing scope in the source](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/tests/native_validation_bench.h#L516-L553)

| Campaign | Archive ID | Bytes | SHA-256 | Verified manifest payloads |
| --- | ---: | ---: | --- | ---: |
| Tournament | 17316649191 | 3,244,326 | 21c28049770c8f932b1cd85775f87f84a26168ff9098834efc97531c7072ffbb | 765 |
| Finalist | 17318390805 | 1,232,703 | 1b809257e86a2e67a90c338060421524810ddce4dbab121769270b7f6677c47a | 199 |

[Tournament artifact](https://github.com/skyRolly/Anamorph/actions/runs/50503933488/artifacts/17316649191) [Finalist artifact](https://github.com/skyRolly/Anamorph/actions/runs/50507264926/artifacts/17318390805)

| Campaign role | Source | AnamorphBench SHA-256 | Mach-O UUID |
| --- | --- | --- | --- |
| Tournament scalar | 1a07921358982a4a945c17932f3fc235de6c9bcf | 2c15948b2a966208bdc8ea61a07ceb46f4f031af1c50436f774e612d092baab7 | E86BC361-9554-3422-98C7-363C33BC6CE7 |
| Tournament direct | f635cac1dc619838b157e3ab19ffbcc5f35f0d09 | bd22a702f6b9455bc3b1ff12a31c0dff4b903ddffcd19e80ca20de432e5386cf | 76372351-77F6-3186-BF93-433923394139 |
| Finalist scalar | b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9 | f3f0fecb4d58b1f96c046404f6f504c74194fd0016a28706945a9f4249ed5ccf | 8D784CB2-7ECE-3469-A5EB-CD0757BCB270 |
| Finalist direct | 9c58f251708abd49a262b51d95ded3d3328a1cd4 | 5ae0a7289458a8da03bd330cb9e226fb3b5bbbbe62174fa4e78f2d91b17b8072 | 3BC34803-7127-3436-B9A4-FCA55C74810C |

The finalist tree `86501163543510ecb0a8738e420f5b594345fd01` is the integrated
main tree. The exact executed binaries remain the Phase IV artifact identities.
Both 192 kHz cells use four active LR4 bands, 8x oversampling and five
ten-second repetitions. The first cell uses four engines at 64 frames. The
second uses eight engines at 128 frames. Their periods are 333.333 and 666.667
microseconds. Per-repetition medians and nearest-rank P95/P99 are aggregated
by their median. Maximum and crossing counts retain every sample.

| Campaign / instance count | Variant | Median / P95 / P99 / max, us | Period crossings by repetition | Total | Rate |
| --- | --- | --- | --- | --- | --- |
| Tournament / 4 | Scalar | 96.625 / 113.667 / 121.916 / 356.500 | 0, 0, 0, 0, 1 | 1/150000 | 0.00067% |
| Tournament / 4 | Direct | 81.959 / 97.709 / 105.916 / 1516.959 | 0, 22, 4, 1, 0 | 27/150000 | 0.01800% |
| Tournament / 8 | Scalar | 387.209 / 445.041 / 470.500 / 5908.166 | 1, 0, 181, 0, 0 | 182/75000 | 0.24267% |
| Tournament / 8 | Direct | 327.458 / 368.375 / 395.000 / 807.459 | 1, 2, 0, 0, 0 | 3/75000 | 0.00400% |
| Finalist / 4 | Scalar | 113.666 / 131.708 / 164.500 / 7701.875 | 9, 5, 1, 239, 15 | 269/150000 | 0.17933% |
| Finalist / 4 | Direct | 94.250 / 111.333 / 138.500 / 1106.041 | 5, 7, 3, 7, 1 | 23/150000 | 0.01533% |
| Finalist / 8 | Scalar | 469.688 / 516.709 / 591.000 / 2849.708 | 22, 38, 49, 161, 47 | 317/75000 | 0.42267% |
| Finalist / 8 | Direct | 397.167 / 447.458 / 520.667 / 4272.458 | 21, 35, 46, 6, 333 | 441/75000 | 0.58800% |

The exact finalist reduced paired median time by 17.229% and 13.790% in the
two cells. No peak occurred at the same group ordinal in separate repetitions
of a variant. The direct path had no shared crossing ordinal between the
two campaigns in either stress cell. Repetitions of the same variant all
use the same input, output, latency and scope hashes. For the finalist
eight-engine direct arm, 441 crossings covered 436 distinct ordinals. Five
ordinals recurred. Paired repetitions of scalar and direct share only two
crossing ordinals, both in the fifth pair. Pooling ordinals across all five
pairs gives nine shared positions. The two scalar campaigns share zero
four-engine and five eight-engine positions. The concentrated, shifting
crossings disfavor a deterministic input-position-only trigger that would
repeat for the same binary and stimulus. The small cross-campaign overlap
also follows naturally from sparse crossings. Matching audio receipts include
output hashes and scope counts for the group execution. They carry no trace of
internal per-block recovery or instruction paths. Wall-time spans permit both
execution and descheduling or competition effects. Some ordinary execution
or cache state could differ after scheduling. Scheduling, thermal, allocation,
exceptional-path and cache-pressure attribution remain unverified.

The four- and eight-engine rows change block size as well as instance count.
They do not isolate a same-buffer per-instance scaling law. Prepared RSS
in the finalist medians was 12.078 to 12.156 MiB for four instances and
16.000 to 16.062 MiB for eight. Benchmark text was 177752 to 182348 bytes.
These are guest-process benchmark identities. Cross-run code layout and
runner changes limit comparisons to the respective pairs.

## Discriminator for an authorized next pass

Repeat the two existing stress cells with alternating start order and the
recorded input and parameter trajectories. A clean timing pass remains the
authoritative raw timing trace. In a separate paired observation pass,
collect externally correlated callback entry/exit, thread running/off-CPU
intervals and device period/dropout records for the test-owned process
where the chosen environment supports them. A parallel test-only offline
experiment may bookend the existing isolated engine group with thread CPU
time outside the timed production call. Calibrate the observer with a
deliberate out-of-window pause on the offline test harness and preserve
paired unobserved results for overhead comparison. Record if the platform
can resolve the actual timing boundary. A wall excursion with stable
running time and matching observed off-CPU interval would localize an
observed tail to scheduling for that event. Increased running time would
keep the execution/cache/affected-path hypotheses live. Retain whichever
events are observed and explicitly mark all unobserved cases.

## x86 stress contrast and environmental receipt

The prior x86 comparison gives a separate sustained-pressure result.
Rechecked all 40 original decompressed timing JSON digests and all 20 matched
baseline/candidate per-engine output receipts. The 192 kHz/64/8x eight-engine
cell used one pinned CPU in an Intel Xeon Platinum 8573C KVM guest with a
two-CPU cgroup quota, GCC 14.2.0 and Release LTO. The scalar and optimized
diagnostic binaries executed as
`a4ece0e865b53146a7fb919e827eb9fbfca7d7dcd5ca91581bcabce18f45c662` and
`4c45105736c44266ce25684207a97d86c7671d24f0d15b9f6b04261c5121e7f2`
respectively. Preserve those Phase IV timing build identities.

| Variant | Median / P95 / P99 / max, us | Period crossings by repetition | Rate |
| --- | --- | --- | --- |
| x86 baseline | 399.281 / 1569.727 / 2883.220 / 70738.369 | 30000, 30000, 30000, 30000, 30000 | 100% |
| x86 optimized | 373.406 / 1423.651 / 2489.662 / 91051.901 | 28302, 28739, 28292, 27942, 28059 | 94.22267% |

The optimized median of every repetition exceeded the 333.333 us group
period. This is sustained pressure in that offline serial eight-engine
cell. The 40-run cgroup snapshots show 43 throttled periods over 2209
new periods and 583589 us additional throttled time. Those aggregate
counters lack per-repetition and per-callback correlation. They cannot
account for individual observed maxima or characterize host device
scheduling. The x86 cell and the ARM eight-engine cell use different
block sizes and machine classes. Retain them as separate comparisons.
[Verified x86 records](https://github.com/skyRolly/Anamorph/tree/619201b0bd72a8959b53e2422d4f3bd07e4cc262/raw-receipts)
