# Conventional Chorus parked-path optimization evidence

**Classification:** developer implementation and measurement evidence; not an
architecture decision, host performance acceptance, or merge authorization.
**Date:** 2026-12-04. The owner's production architecture review and unchanged
musical-audio attestation are recorded in ADR-0080. Native performance, PDC,
GUI, session reload and automation acceptance remain separate.

## Scope and reproducibility

The approved implementation is `df4bcb869ae0e920fdd64f1628eb794e7634b74a`.
The changed source has SHA-256
`af69385f3e73c605960e0ceee841141481159541332b51e0ca400150d87cae9c`
(`src/dsp/ChorusEngine.cpp`); its header has SHA-256
`f32c5036641f8ca0cc7081cf16625cb3de046a7cce006f20fa43dd07b27bbe9d`.
The only new skipped work is local forecast construction and ticks, forecast
cubic reads, and FIR arithmetic when the existing Amount-zero fixpoint parks
an entire segment. Live state, current reads, input and wet histories, shared
Dimensional trajectories and active-path arithmetic remain in place.

The approved source and header SHA-256 values are respectively
`06f8ce5b998fc8ea20e5084fccd730b8d0ef6f5fc8eb8a67834df908bc8a19a2` and
`f32c5036641f8ca0cc7081cf16625cb3de046a7cce006f20fa43dd07b27bbe9d`.
The retained upstream branch `archive/chorus-production-pre-parked-df4bcb8`
keeps the approved commit reachable if the implementation PR is squashed,
rebased or its topic branch is removed. Run the complete gate from the
repository root with Git 2.45 or newer. The gate rejects older or unrecognized
versions before the fixtures or verifier, because the no-lazy-fetch safeguard
is not available in older Git:

```sh
bash scripts/run-chorus-parked-gate.sh
```

The gate verifies the exact commit and required source blobs locally first,
without a network fetch. If they are missing or invalid, it fetches the pinned
SHA from `https://github.com/skyRolly/Anamorph.git`, then tries the archive ref
if needed. It verifies the pinned objects again and fails closed before the
witness if they are unavailable; a fork's `origin` or a different archive tip
is never used as the oracle. Local replacement refs and lazy object fetching
are disabled for the check and verifier. Same-job isolated Git fixtures cover
offline local use, fork routing, missing/moved refs, unavailable or incorrect
upstream data, and missing or corrupt source objects.
The fixtures independently mismatch each readable source blob's expected
digest and exercise corresponding bypass mutants; they also check the Git
version preflight. Their synthetic object IDs do not replace the real pins.
On 2026-12-04 UTC, a disposable single-branch checkout of main
`248a8d3da015dbad53a4d72b1d7f58a58ecbff66` had neither the approved commit
nor any topic-branch ref. After a local synthetic squash of the proposed tree,
the gate fetched only the retained archive ref and passed the full witness,
including all six mutation controls. This simulates a post-merge checkout; it
is not a merge or a claim about a future checkout's network availability.
On GCC 14.2, its 12 sample rates
(8–384 kHz) by four OS factors produced **328,805,664 identical bytes** of
output and field-by-field persistent-state snapshots, SHA-256
`644fb56cb004a57635df9f36361472f8eeaca6e6e29319e390ae98f1d906880a`.
The varying 1–4096-sample blocks cover fresh and settled zero, extended parked
histories, Rate/Depth changes, wet re-engagement, true nonzero-to-zero smoothing,
snaps, reset, voice and working-rate changes, and nonfinite inputs/controls.
The witness compares the module directly; it is not by itself a native-host
PDC or whole-plugin proof. Its six intentionally broken variants must differ:
frozen live control, cold wet history, cold delay history, frozen shared depth,
early wet parking, and missing active forecast. An instrumented work witness
also rejects the original unoptimized control and verifies that parked samples
keep two current cubic reads and one authoritative control tick. It verifies
that active and gliding samples retain the forecast work.

The unchanged earlier 112-scenario `tests/chorus_refactor_witness.cpp` was also
compiled against `37db01bdde63794af003ee5215f3393c24cf59bd` and the optimized
source, yielding identical output SHA-256
`4720906997e6705bef4554784b37d463dce22df13f9d82e08524c962077ba56d`.
That witness covers Chorus and all four Dimensional modes, not all host paths.
The local full DSP suite passed 5,788 checks, and the isolated full State suite
passed 16,559 checks; these do not replace exact-head platform CI.

## Same-toolchain hosted VST3 comparison

The retained `hosted-comparison.json` contains 40 bit-identical Linux VST3
output segments and matching reported latency values, using Pedalboard offline
process calls and identical seeded input. The four tested pairs were 44.1 kHz /
OS Off, 48 kHz / 2x, 96 kHz / 4x and 192 kHz / 8x. Each covers fresh parked
processing, active Chorus, nonzero-to-zero settling, parked Rate/Depth edits,
re-engagement, global Mix zero/restore, a Dimensional switch and return, and
host reset. Blocks varied from 7 to 1024 samples; the direct module witness
also covers single-sample blocks. This comparison uses fixed OS per case and
does not establish concurrent OS-transition equivalence, native-host PDC or
deadline behavior. Full-plugin guards and platform CI remain separate.

Both binaries used GCC 14.2 Release and the same local JUCE checkout pinned to
`654bdbc7a9db0dae90849b44abe91f339e9f0768`. The baseline product source at
`14923ff673f2750df644ab91b4f731d770b0648e` matches the approved source;
its CMake difference is a comment. The candidate product source is the
optimized source recorded above. Exact binary SHA-256 values and segment
hashes are in the JSON. The local linker produced the candidate shared object,
which the host loaded, but its command session disconnected before the final
bundle/manifest build status was observed. This is not a staged or installable
artifact validation.

With Python, NumPy, SciPy and Pedalboard available, replay with
`python3 worklogs/chorus-production-parked/hosted_compare.py --reference <approved-vst3> --candidate <optimized-vst3> --reference-source <sha> --candidate-source <sha> --output <new-json>`.
The capture uses the research host helpers under `worklogs/chorus-lrv2-g50/`;
the tested binaries and system libraries must be provided separately. Source
and binary identities matter when comparing a future replay. The replay
creates its JSON exclusively and rejects a path another run has claimed. The
exclusive create does not make the entire write atomic: an interrupted or
failed write can leave an incomplete file at the final path. Accept a replay
only after a zero exit status and the `HOSTED COMPARISON PASS` message, and
verify that the JSON parses, contains the expected 40 rows and correct source
and binary fingerprints, and reports matching outputs and latency. Preserve
any incomplete or uncertain file separately and retry at a new unused output
path; never overwrite it or treat it as completed evidence. The script checksum
tracks the current replay helper; the captured JSON is unchanged.
`python3 scripts/test-chorus-review-regressions.py` tests the JSON format and a
competing writer that creates the output after the initial existence check.
The new fixture rejected the previous overwriting implementation; its
missing-`lscpu` fixture rejected the previous uncaught exception as well.

## Counterbalanced compiled DSP timing

Run `python3 scripts/benchmark-chorus-parked.py --output <new-output-directory> --rounds 6 --iterations 256`;
the output path must not already exist.
The code builds the same leaf harness against historical REF8
`4f1b15cd683561e8a76e58191abe8a46c080441e`, the approved source, and the
optimized source. Six rounds use all order permutations and deterministically
shuffle the 48 configurations in each round. The attached compressed CSV retains
all 221,184 chronological observations. The summary retains median, P95, P99
and maximum for every combination of 48/192 kHz, OS Off/8x respectively,
64/128-sample host blocks, 1/2/4/8 serial instances and Amount 0/50/100%.
Metadata records compiler, flags, CPU, affinity, environment, source hashes,
seed and execution order. If `lscpu` cannot start, the CPU field records that
its details are unavailable. An interrupted run can leave a partial output
directory. Accept a replay only after a zero exit status and its `results:`
message, then parse its metadata and compressed timing and summary files, check
the requested settings and source hashes, and verify the expected counts:
`3 × 48 × rounds × iterations` timing rows and 144 summary rows, each with
`rounds × iterations` samples. Preserve an incomplete or uncertain directory
separately and retry using a new, nonexistent output path. Do not overwrite
historical evidence. To check the retained historical files and their recorded
hashes, run the following from the repository root:

```sh
cd worklogs/chorus-production-parked
sha256sum -c SHA256SUMS.txt
```
The regression script also tests that missing `lscpu` leaves completed timing,
summary and metadata files available. The historical REF8 input for this
optional benchmark is retained on `experiment/chorus-centre-8ms` at
`4f1b15cd683561e8a76e58191abe8a46c080441e`.

One representative configuration (192 kHz, 8x, 128-sample blocks, eight
serial instances, Amount zero), in microseconds per measured block:

| Implementation | Median | P95 | P99 | Maximum |
|---|---:|---:|---:|---:|
| REF8 | 39.39 | 62.43 | 126.31 | 393.53 |
| Approved unoptimized | 522.14 | 916.50 | 3512.11 | 10647.13 |
| Optimized | 172.64 | 278.32 | 1134.49 | 3631.76 |

The optimized median is approximately 67% below the approved unoptimized
median, but is still approximately 4.4 times REF8 in this one case. At 48 kHz,
OS Off, 128 samples, one instance and Amount zero, medians were 0.65, 4.86 and
2.72 microseconds respectively. Active-path stress-case medians remain roughly
545–554 microseconds; the optimization does not claim to improve them.

Measurements use a shared Linux Xeon Platinum 8573C and GCC 14.2; scheduling
outliers are visible. This is serial offline wall-clock timing of ChorusEngine,
excluding wrapper, oversampling filters and native host. It is **not** a native
DAW callback, proof of a deadline miss or proof of deadline safety. The named-
host final-binary performance requirement in ADR-0080 remains pending. The
±0.5 read guard can still induce substantial pitch movement during abrupt
control changes; a positive source-time bound does not establish transparency.
