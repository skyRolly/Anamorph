# Controlled Chorus research evidence

This directory accompanies [the execution record](../CHORUS_OWNER_EXPERIMENTS.md).
All files describe nonshipping, unsupported experiments; no production or
Level 5 acceptance is implied. The four isolated source heads are in the
execution record. Previously retained Phase I–IV evidence is not rewritten.

`leaf_safety.cpp` instruments the unchanged compiled Chorus class to record
sampled source-time progression, ring headroom and four Dimensional output
fingerprints; `snap_fixture_diagnostic.cpp` isolates a legacy settled-reference
mismatch. `leaf_cost.cpp` is a local relative timing probe, not a real-time
safety gate. Their compiler and platform are recorded in the worklog. Their
finite matrices are not proofs of every automation or host configuration.

`measure_hosted.py` and `audition_hosted.py` use Pedalboard 0.9.22 and the
four Linux VST3 builds under `/workspace/scratch/anamorph-chorus-owner-build/`.
They use the legally generated synthetic sources in the existing Phase I/II
models.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a877d1b5d66ee3d13f95003c072d1f2006022f6d969c4282e8a755863573f3df -->

Run both scripts from the repository root, with Pedalboard and the checkout's
research modules on the Python path:

```sh
export PYTHONPATH="/workspace/scratch/anamorph-chorus-07169286/host:$PWD/worklogs/chorus-phase-ii:$PWD/worklogs/chorus-temporal-fusion"
python3 -u worklogs/chorus-owner-authorized/measure_hosted.py
python3 -u worklogs/chorus-owner-authorized/audition_hosted.py
```


<!-- /coderabbit-ai-generated:v1 -->

The former uses a one-second warmup and four
seconds of steady measurement at 48 kHz, OS Off; the latter produces actual
hosted-plugin WAVs, not offline models. Git commit, JUCE, toolchain and binary
hashes must be checked before comparing a rerun. The WAV archives are kept
outside Git in the scratch audition directory; their checksums and locations
are recorded separately in the execution record. The blind key is separate.

A K-weighted Side/Mid width match is a numerical proxy, not a perceptual
match. Unreachable targets remain labeled UNMATCHED. Synthetic piano-like and
voice-like signals are not recordings of real instruments or singers. A
failed or unavailable mandatory pre-install gate prevents use of the
corresponding plugin for owner installation; WAV review does not waive it.

`host_latency.py` compares the four VST3s after an empirical 0.5-second pause
following restored OS state, at 44.1–192 kHz and Off/2x/4x/8x. Run it using
the same `PYTHONPATH` above. `host_latency_immediate.py`,
`host_latency_no_reset.py`, `host_latency_trace.py`, and
`host_latency_audio_control.py` preserve the immediate-restore observations;
the first two may fail their comparison assertions, as recorded. A fixed sleep
is not a synchronization proof. Do not interpret a displayed latency as
verified for a different host or transport schedule.

`processor_latency_probe.h` is a scratch-only processor probe, built with the
same pinned container. For each candidate, copy its `ChorusEngine.cpp` and
`.h` into a disposable build-source snapshot, include this header immediately
before `main` in a copied `tests/state_tests.cpp`, and after the existing
`ScopedJuceInitialiser_GUI` add a `--owner-latency-probe` dispatch returning
`ownerLatencyProbe()`. Build `AnamorphStateTests` and run that argument under
`xvfb-run`. The original candidate tests and production sources are untouched.
The four retained logs show the sample-rate/OS matrix and finite-output check.

`host_unaffected_os.py` and `check_host_unaffected.py` compare Haas, Velvet and
the four Dimensional styles across the four binaries at 48 kHz with all four OS
selections; the latter also checks nonvacuity against the input and distinct
algorithm/style hashes. `host_automation.py` exercises simultaneous stepped
Amount/Depth/Rate changes in the hosted VST3 at four rates and four OS settings.
The retained finite-output and step values are not manual click acceptance.
Run these with the same Pedalboard `PYTHONPATH` above.

[Installation and restoration guidance](INSTALLATION-AND-RESTORATION.txt)
requires a passed exact-artifact gate and a hash-verified backup. Actual owner
Mac installation and restoration have not been performed in this environment.

`wrap_macos_artifact.py` is a fail-closed packaging helper: it verifies the exact
completed successful GitHub Actions run, required safety jobs, all eight
native/universal AU/VST3 pluginval steps, current draft PR checks and disabled
auto-merge. It checks the CI archive digest against the artifact list for that run, compares AU/VST3 bundle identity
and VST3 module metadata to REF8, and nests the unchanged CI ZIP with installation guidance. A pending CI
negative control was refused without producing a package. It is not a substitute
for engineering validation or manual listening.

`collect_ci_artifacts.py` records labeled GitHub Actions artifacts and archive
digests only for exact candidate runs that have completed successfully; it
omits any candidate with pending or failed CI. `ci-artifacts.json` is the
snapshot from the latest collection, so recheck the linked run before use.

The three `source-*.patch.gz` files retain exact compressed `git diff` output for SHORT4
versus the authorized REF8 base, SIDE8 versus REF8, and SIDE4 versus SIDE8.
The latter contains only the two authorized centre/excursion expressions.
Each patch is limited to `src/dsp`; it does not hide the separate test and
documentation changes in the full PRs.
