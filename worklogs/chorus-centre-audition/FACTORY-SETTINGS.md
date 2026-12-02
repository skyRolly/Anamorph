# Factory-setting compatibility probe

The candidate VST3s were exercised with the values in the factory table for
Vocal Air and Tape Chorus. Each capture began with a fresh plugin instance.
The probe applied those table overrides as parameter values. It did not
exercise the factory-menu selection or preset serialization. Both are
covered by the state suite separately. The default host-hidden oversampling
setting was Off. Simple and Advanced mode are reported independently. In
Advanced mode the fresh-instance Multiband default remains enabled.

The source was a deterministic 4-second synthesized voice-like signal for
Vocal Air and a keys/pluck signal for Tape Chorus, at 48 kHz and 128 frames.
The direct waveform residual is RMS(candidate − 14 ms) divided by RMS(14 ms)
and expressed in dB. It establishes a different render for the fixture. The
residual does not measure perceptual preference.

| Factory-table setting | Mode | 9 ms residual vs 14 ms | 8 ms residual vs 14 ms |
|---|---|---:|---:|
| Vocal Air | Simple | −1.59 dB | −2.12 dB |
| Vocal Air | Advanced | −2.64 dB | −3.16 dB |
| Tape Chorus | Simple | +1.37 dB | +1.53 dB |
| Tape Chorus | Advanced | +1.37 dB | +1.53 dB |

To replay from the experiment directory described in the main procedure,
retain the three local VST3 bundles under `builds/14ms`, `builds/9ms`
and `builds/8ms`. With Pedalboard 0.9.22 installed, run

```sh
mkdir -p evidence
export PYTHONPATH="$PWD/9ms/worklogs/chorus-centre-candidates:$PWD/9ms/worklogs/chorus-temporal-fusion"
OPENBLAS_NUM_THREADS=1 python3 audition-repo/worklogs/chorus-centre-audition/factory_preset_probe.py
```

The hosted probe used exactly the same VST3 builds as the main comparison.
[Factory table](https://github.com/skyRolly/Anamorph/blob/cd665d1cfe2af41a6eb4d544122147be4c9f19c8/src/PresetManager.cpp#L36) ·
[Raw results](factory-presets.csv) · [Parameter readback](factory-parameter-readback.json) ·
[Probe source](factory_preset_probe.py) · [Capture and replay methodology](https://github.com/skyRolly/Anamorph/blob/7a7780110d6277b1aee24b7105ce6a81ca4d215b/worklogs/chorus-centre-candidates/README.md)
