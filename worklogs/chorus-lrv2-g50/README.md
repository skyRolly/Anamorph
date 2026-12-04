# LRV2-G50 reproducibility

This directory contains nonshipping research evidence. See the
[execution record](../CHORUS_LRV2_G50_EXPERIMENT.md), Accepted research-only
[ADR-0079](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0079-logic-inspired-chorus-research.md)
and the [earlier V1/V2 analysis](../CHORUS_REFERENCE_V1_V2_INVESTIGATION.md).
None confers permission to install an artifact before every mandatory gate
passes, or production/Level 5 acceptance.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:d2d699f063079ffd0448ea264c40d76f636cef90a950005a8de193b0aa03773e -->

Run these commands from the root of a combined checkout containing this
evidence and the neutral-named candidate source from PR #256. The evidence-only
branch deliberately does not contain the candidate's test declarations.
Use a C++17 compiler and NumPy/SciPy. The original, pre-naming scripts and
matching source remain together in archived candidate
[`4a9a9fa9f8351fadc564aee501319d0347567f18`](https://github.com/skyRolly/Anamorph/tree/4a9a9fa9f8351fadc564aee501319d0347567f18);
use that version's own README and paths when reproducing the historical build.

<!-- /coderabbit-ai-generated:v1 -->

```sh
c++ -std=c++17 -O2 -ffp-contract=off -I . -I src \
  worklogs/chorus-lrv2-g50/leaf_test_driver.cpp src/dsp/ChorusEngine.cpp -o /tmp/lrv2-test
/tmp/lrv2-test
python3 worklogs/chorus-lrv2-g50/mutation_witnesses.py
python3 worklogs/chorus-lrv2-g50/compare_dimensional.py --ref8 /path/to/ref8-checkout
python3 worklogs/chorus-lrv2-g50/compare_unaffected_leaf.py --ref8 /path/to/ref8-checkout
c++ -std=c++17 -O2 -ffp-contract=off -I src/dsp \
  worklogs/chorus-lrv2-g50/stream_render.cpp src/dsp/ChorusEngine.cpp -o /tmp/lrv2-stream
python3 worklogs/chorus-lrv2-g50/measure_stream.py \
  --binary /tmp/lrv2-stream --rec-d /path/to/Rec_D.zip
c++ -std=c++17 -O2 -ffp-contract=off -I src \
  worklogs/chorus-lrv2-g50/control_metrics.cpp src/dsp/ChorusEngine.cpp -o /tmp/lrv2-control
/tmp/lrv2-control > /tmp/lrv2-control.csv
```

The Ref8 checkout must be `4f1b15cd683561e8a76e58191abe8a46c080441e`.
The retained `Rec_C.zip` is in `worklogs/chorus-reference-v2/`; Rec_D is not
in Git and its verified SHA-256 is
`490e8ffa38ba9a25ebb82afad90d894b965d2655ded5bbb235edcea6608c37d7`.
`measure_stream.py` compares the real `ChorusEngine` module to the independent
guarded Python model and owner captures, with both a controlled capture origin
and a zero-origin render. It is **not** a wrapper or hosted-plugin test.
`hosted_validation.py` separately requires a built Linux VST3 and the
Pedalboard host, and must be reported as a different evidence level.

`control-metrics.csv` measures actual control state through a test-only friend
on one abrupt test sequence; slopes at the guard limit do not prove acceptable
pitch sound. `leaf-timing.csv` is a noisy local comparison including stimulus
synthesis and concurrent work; it is not a validated CPU budget. The retained
model mathematics, numeric observations and captured audio remain preserved;
descriptive names and current-file fingerprints changed in the later cleanup.

Hosted measurements and WAVs use the candidate Linux VST3 produced by the
repository build, a local Pedalboard 0.9.22 host and the retained owner archive:

```sh
PYTHONPATH=/path/to/pedalboard python3 worklogs/chorus-lrv2-g50/hosted_validation.py \
  --bundle /path/to/Anamorph.vst3 --rec-d /path/to/Rec_D.zip
PYTHONPATH=/path/to/pedalboard python3 worklogs/chorus-lrv2-g50/hosted_kernels.py \
  --bundle /path/to/Anamorph.vst3 --rec-d /path/to/Rec_D.zip
PYTHONPATH=/path/to/pedalboard python3 worklogs/chorus-lrv2-g50/hosted_safety.py \
  --candidate /path/to/Anamorph.vst3
PYTHONPATH=/path/to/pedalboard python3 worklogs/chorus-lrv2-g50/hosted_os_transitions.py \
  --candidate /path/to/Anamorph.vst3 --ref8 /path/to/ref8/Anamorph.vst3
```

`hosted_validation.py` reports both the literal 0.5 Hz reference-model output
and a second model using the exact parameter float decoded from the plugin's
serialized state. The latter is a measured host setting, not a fitted phase or
gain. The other binaries in the owner-audition WAVs came from earlier Clang 22
builds, while this candidate was built locally with GCC 14. The archive-level
checksums are retained in [audition-SHA256SUMS.txt](audition-SHA256SUMS.txt).
The live OS-state transition trace is not a passing host PDC test: it reports
an identical delayed-notification pattern for both tested binaries.
