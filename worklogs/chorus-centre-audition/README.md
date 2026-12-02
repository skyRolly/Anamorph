# Chorus centre-delay audition materials

These files support the two nonshipping Chorus draft candidates. Both retain
Anamorph's existing plugin identity. The owner will audition them before
choosing a candidate. The compatibility decision, human Architecture Review,
release checklist and Level 5 listening remain pending.

- [9 ms Draft PR #251](https://github.com/skyRolly/Anamorph/pull/251)
- [8 ms Draft PR #252](https://github.com/skyRolly/Anamorph/pull/252)
- [Installation and listening guide](INSTALL-AND-LISTEN.md)
- [Hosted VST3 measurements](MEASUREMENTS.md)
- [Direct DSP source diff](9ms-to-8ms-source.diff)
- [Archive checksums](SHA256SUMS.txt)
- [Final-head platform builds](final-head/README.md)
- [Factory-setting compatibility probe](FACTORY-SETTINGS.md)

Each platform archive is named for its centre and exact build commit. The
9 ms artifacts were built by the full passing matrix at
`21e5bfd631d31ab89687766ee5fe0d3ec9bf1a58`. The 8 ms artifacts were
built at `17ca090ef84e8a8fa7631fd4c306fd1d9d2441b9`, whose native platform
jobs passed. Its later test-fixture commit changes no production source or
build configuration. The final-head archives for both branches and their passing CI links are in
the [final-head record](final-head/README.md) and the two Draft PRs.

The labeled archive contains 14 ms, 9 ms and 8 ms WAVs. The blind archive
contains randomized level-matched 9 ms / 8 ms pairs. Its answer key is a
separate CSV. The waveforms are synthetic and were rendered from actual
Linux VST3 builds using the same host and parameter values. The measurements
document source versions, matching gains, processing and limitations.

This branch exists to retain nonshipping audition assets for review. It is
independent of either candidate PR and has no production merge target.
