# Final-head experimental builds

These packages retain the existing plugin identity. Install one candidate at a
time using the [listening and installation guide](../INSTALL-AND-LISTEN.md).
The archive names identify the exact source commit. Every ZIP includes its own
build provenance and checksums. Both final-head matrices passed, including the
retried 8 ms universal macOS and cross-slice jobs. Earlier source-equivalent
packages remain in the [parent directory](../README.md).

- 9 ms candidate HEAD `7a7780110d6277b1aee24b7105ce6a81ca4d215b`
- 8 ms candidate HEAD `4f1b15cd683561e8a76e58191abe8a46c080441e`

The final-head Linux VST3s produced bit-identical output to the local
measurement builds in three fixtures per candidate. These cover impulses
at default engaged settings, percussion at the same settings, and voice-like
material at Amount 25%, Depth 100% and Rate 5 Hz. The comparison records the
binary hashes, parameter settings and output hashes.
[Results](ci-render-comparison.json) · [Probe](verify_ci_renders.py)

For replay, follow the [main measurement procedure](https://github.com/skyRolly/Anamorph/blob/7a7780110d6277b1aee24b7105ce6a81ca4d215b/worklogs/chorus-centre-candidates/README.md)
to create the `builds/9ms` and `builds/8ms` local captures and install
Pedalboard 0.9.22. Extract the final-head Linux archives as
`builds/final-head-9ms` and `builds/final-head-8ms`, then run the probe
from that experiment directory.

```sh
export PYTHONPATH="$PWD/9ms/worklogs/chorus-centre-candidates:$PWD/9ms/worklogs/chorus-temporal-fusion"
OPENBLAS_NUM_THREADS=1 python3 audition-repo/worklogs/chorus-centre-audition/final-head/verify_ci_renders.py
```

Both are nonshipping experimental builds. The choice, Level 5 listening,
production compatibility and human Architecture Review remain pending.
