# Phase V serial group wall and thread CPU timing

The exact integrated diagnostic sources at
`fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4` with tree
`86501163543510ecb0a8738e420f5b594345fd01` ran a single repeated cell.
The experiment used the existing `AnamorphBench` four-band, eight-engine
serial group, 192 kHz, 64 frames, 8x oversampling, Drive 8 dB and Mix
0.85. This is offline unpaced guest execution with a reference period
of 333.333 us. The measurement window was 18:35:03.145 to 18:36:51.539
UTC on 2026-12-19.

## Matched observations

Each fresh process warmed one second and measured 30,000 groups, ten
seconds of audio. Pair order was off/on, on/off, off/on. Values are
median, P95, P99 and maximum in microseconds, with nearest-rank
percentiles. Crossings compare integer nanoseconds to 64/192,000 seconds.

| Rep | Observer | Wall median/P95/P99/max (us) | Thread CPU median/P95/P99/max (us) | Crossings wall / CPU out of 30,000 |
| ---: | --- | ---: | ---: | ---: |
| 1 | off | 373.672/1,400.134/2,564.565/45,201.391 | -- | 28479 |
| 1 | on | 374.272/1,426.318/2,520.812/48,904.098 | 374.717/1,410.877/2,484.718/47,685.572 | 28676 / 28911 |
| 2 | on | 375.094/1,363.749/2,437.812/53,001.876 | 375.515/1,361.732/2,423.939/53,004.897 | 28584 / 28818 |
| 2 | off | 369.142/1,356.614/2,489.198/15,622.474 | -- | 28283 |
| 3 | off | 374.411/1,346.244/2,374.048/87,729.214 | -- | 28124 |
| 3 | on | 371.621/1,310.140/2,263.285/9,103.862 | 372.214/1,307.892/2,260.073/9,105.755 | 28646 / 28897 |

- Observer-off wall crossings were 84,886 / 90,000 (94.32%).
  Observer-on wall and CPU crossings were 85,906 / 90,000 (95.45%)
  and 86,626 / 90,000 (96.25%). All wall crossings also exceeded the
  period on the CPU bracket. There were 720 CPU-only crossings.
  All 8,053 wall durations above 1 ms also exceeded the
  nominal period on the CPU bracket.
- Observer-on wall medians ranged 371.621 to 375.095 us. Thread CPU
  medians ranged 372.215 to 375.516 us. The guest-accounted work already
  occupies more than the reference period at typical throughput.
- Extreme spans vary. Rep 2 group 28,690 measured 53.002 ms wall and
  53.005 ms thread CPU. Rep 2 group 14,789 measured 24.432 ms wall and
  4.463 ms CPU. The latter has a 19.969 ms residual. Per-process cgroup
  data recorded no throttling during observer-on runs and one 1,122 us
  throttle in the first off run.

The observer reads CLOCK_THREAD_CPUTIME_ID outside the existing wall
interval around the eight calls. The wider CPU bracket includes the
wall reads and associated driver costs. Both clocks reported 1 ns
nominal resolution. Negative wall-minus-CPU residuals are retained
with median -0.428 to -0.420 us and minimum -2.338 ms. Clock bracketing
and guest accounting limit scheduling attribution. Virtualization,
preemption at different layers and variable execution costs remain
unresolved. A positive unaccounted wall gap coexists with substantial
guest-accounted work. Actual callback deadlines, physical execution
and the Apple Silicon outliers require their own evidence.

## Source and artifact identity

- Intel Xeon Platinum 8573C, KVM full guest, Linux 6.18.64 x86-64,
  pinned guest CPU 2. Cgroup quota 200,000/100,000 CPU us.
  GCC 14.2.0 (Debian 14.2.0-19), CMake 4.5.1, Release LTO, Haswell and
  `-ffp-contract=off`. The command list SHA-256
  `ef7a353c745ccd06af107edb49469942e9f172f1b8f9768046fd01432cb322a3`
  matches the Phase IV candidate compile and link commands byte for byte.
- Rebuilt executable SHA-256
  `dd6e403a9d4df8d01f98b85facde76940a8bae6a6f307e4ed7cf536e3fc3ee6e`.
  Both modes used this executable. The private patch changes only the
  benchmark header and adds an optional CPU timestamp sidecar. Its
  exact Drive precondition produces a disposable `-Wfloat-equal`
  warning. Timing scope, JSON schema and product code are preserved.
- JUCE pin `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`, X11 patch
  `7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d`,
  prepared inventory
  `2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6`.
- Drive 8 dB exceeds the engine's active-wrap threshold, and the reset
  settles the wrap engaged with the actual x8 factor. All eight engines
  reported six latency samples. Every input/output hash and both scope
  counts matched the Phase IV OS8 outputs in all six processes.
  Every process exited zero with 1,920,000 measured frames per instance.
- The raw ZIP is 895,399 bytes and has 33 verified payloads.
  SHA-256 `996728d02bdcc75bd94c3ac0f8c9d2f1647e14c0d4da47ff0c3ceec5db970b8d`.
  Remote readback verified every digest, CRC and paired timing array,
  and independently recomputed the table. The ZIP contains the executed
  recipe, source-only observer diff, commands, build logs, dependency
  receipts, six raw wall and three raw CPU arrays. [Verified raw ZIP](https://github.com/skyRolly/Anamorph/blob/457eefa37921aa036a2355fa81fb9796b19196ce/raw-receipts/Anamorph-Phase-V-serial-thread-cpu-20261219.zip)
