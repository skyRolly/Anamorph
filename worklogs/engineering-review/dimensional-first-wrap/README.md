# Dimensional first-wrap diagnostic

This independent nonshipping diagnostic compared
`77a2abe0f475bba3924bb1096acbd2f8b217fdf6` with
`4bb4494837831dcc6b67a22af2aca9d990b5f685` on 2026-12-06 UTC using
GCC 14.2.0 and pinned JUCE 9.0.6 includes. It observed the first wrap
against the ceiling of working rate divided by the nominal rate. The
baseline exceeded one sample of error in 190 of the 192 cells. The
candidate was within one sample in all 192. The checkout's separate
regression checks elapsed phase in all cells and checks full periods
in four cells.

| Execution | Original outputs | Recorded build commands |
|---|---|---|
| Baseline | [Measured first wraps](dimensional-period-base.csv) | [Compiler and linker arguments](dimensional-period-base.commands.json) |
| Candidate | [Measured first wraps](dimensional-period-candidate.csv) | [Compiler and linker arguments](dimensional-period-candidate.commands.json) |

[Harness](dimensional-period-spectrum.cpp) and [SHA-256 manifest](SHA256SUMS).
These files match the original sequential-remediation archive. The paths in
the command records describe the original isolated workspace. For a replay,
substitute equivalent local paths and build each named source revision
against the same pinned dependency.

The candidate clock files have the same Git blob identities at the
diagnostic head and at `a54b04142642a08b61757996f20effab9f57f66a`.
`ChorusEngine.cpp` is `1abf57f8fb1d824f9f1f6822820800a6a6bd78d0` and
`ChorusEngine.h` is `0a87ed74d80f0dbaf713da659ad92a0dc59b46a6`.
The original [result note](https://github.com/skyRolly/Anamorph/pull/264#issuecomment-7449660447)
and the current checks have separate execution identities.
