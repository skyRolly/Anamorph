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
models. Run from the repository root with
`PYTHONPATH=/workspace/scratch/anamorph-chorus-07169286/host python3 -u worklogs/chorus-owner-authorized/measure_hosted.py`
or `.../audition_hosted.py`. The former uses a one-second warmup and four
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
