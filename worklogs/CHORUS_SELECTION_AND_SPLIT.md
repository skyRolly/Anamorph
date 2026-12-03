# Chorus owner selection and PR split

## Owner-attested audio decision — 2026-12-04

The owner reports extensive actual-plugin testing in native macOS reference host, satisfaction with
LRV2-G50's musical behavior, and complete polarity-inverted cancellation against
the native external reference Chorus in multiple tested configurations. This is **PASS —
owner-attested** for native native macOS reference host audio quality and the audio component of
Level 5 for the unchanged experimental DSP. No individual settings, residual
levels, external reference/macOS versions, plugin formats, oversampling factors, automation
cases or binary hashes were supplied with that attestation. It does not assert
universal bit identity or identify proprietary implementation details. The owner
selected LRV2-G50 and waived further blind A/B tests. GUI/OpenGL appearance,
other platforms and any later materially different implementation remain separate.

The owner superseded the fixed 9 ms and 8 ms candidates and SHORT4 as algorithm
selection candidates. SIDE8-200 and SIDE4-200 were rejected after earlier owner
listening; #254 and #255 remain closed without merge. PRs #251–#253 remain
historical references. The selection is not a production compatibility waiver,
production Architecture Review, migration authorization, merge or release.

## Immutable split baseline

PR #256 originally had head `4a9a9fa9f8351fadc564aee501319d0347567f18`, merge
base `cd665d1cfe2af41a6eb4d544122147be4c9f19c8` and Git tree
`03f5702c42ed04ac6d346b5fbf46418edda54139`. Its successful historical CI was
[run 47159928536](https://github.com/skyRolly/Anamorph/actions/runs/47159928536).
The original head is preserved at the remote archive branch
[`archive/chorus-lrv2-g50-validated-4a9a9fa`](https://github.com/skyRolly/Anamorph/tree/archive/chorus-lrv2-g50-validated-4a9a9fa).
The [original commits](chorus-split/original-commits.txt),
[file inventory](chorus-split/original-files.txt),
[statistics](chorus-split/original-stat.txt),
[checks](chorus-split/original-checks.txt), and
[PR description](chorus-split/original-pr-description.md) are retained.

The first evidence commit copied the 308 original `worklogs/` files byte for
byte. The first core commit then restored the other 33 changed files. Its Git
tree was exactly `03f5702c42ed04ac6d346b5fbf46418edda54139`, the original
candidate tree, before the independently identified link, documentation and
owner-decision additions. This is a tree-identity check, not a new CI result.

## Evidence recovery and checksum boundaries

The original candidate carried exact Phase II–IV narrative snapshots, while
additional scripts and raw measurement tables remained in the earlier uncommitted
investigation worktree. A copy of the available support files, owner-provided
impulse and diagnostic archives, and the three reports is included; the source
worktree was not modified. The [recovery inventory](chorus-phase-iv/split-recovery-inventory.json)
records copied files, collisions and SHA-256 values. Large generated audition
archives and an unvalidated historical Linux plugin archive were not republished;
they remain in that worktree with names, sizes and hashes in the
[external archive record](chorus-phase-iii/EXTERNAL_AUDIO.md). Original blind
keys, scripts, raw measurements and generated-audio provenance remain included.

Several links to ADR-0077/0078/0079 point to their immutable original-head
versions so the evidence branch can be read before the core branch is merged.
Phase III's five links to external WAV archives now open the checksum record;
unchanged original report and README snapshots remain under
`chorus-reference-v0/previous-evidence/`. No measurement data were rewritten.

The original `chorus-reference-v2/SHA256SUMS.txt` already disagreed with the
validated head for `CANDIDATE_REVIEW.md` and `PROPOSED_POLICY_TEXT.md`. Its
hashes match their versions at commit `8bf98f753826ad43a88463b2dfdd0bfee551e759`;
commit `3e0237e5c982879e7c91e932031c2bd351b40536` later appended the owner's
research authorization to those two files. The historical manifest remains
unchanged. Link-only edits to other historical documents likewise change their
current file hashes; the original blobs remain in the archived candidate tree.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7f889726145859bbe1acd0654c595d129c84a35112304cf4c67932255adbe2c2 -->

The [current split manifest](chorus-split/SPLIT_EVIDENCE_SHA256SUMS.txt)
provides a separately labelled verification of this evidence branch. It also
covers the repaired replay scripts and the strict JSON encoding of the
retained guarded-control measurements. Use the phase manifests to verify
original snapshots and external artifacts.

The split checkout also differs from the historical manifest for
`chorus-reference-v2/package_research.py`:

| Version | SHA-256 |
| --- | --- |
| Historical V2 manifest | `67aeefe40f920628e782e05a38e311087c0caca8a360dea30e6484757f34a253` |
| Current split packager | `08a9677fee3bf97ae63bce4455b2d03e07bc0e19731dbdcf81522fff72ac39f8` |

The split packager checks for missing research inputs before writing a bundle,
keeps an existing output ZIP out of its own inventory, and refuses destinations
that would overwrite measurement inputs or research source files. The owner
subsequently authorized narrowly scoped research-script correctness fixes and
transparent checksum reconciliation. The historical manifest is retained in
the immutable Git history and in compressed form beside the current manifest.


<!-- /coderabbit-ai-generated:v1 -->

[Additional hosted diagnostics](chorus-lrv2-g50/post-validation/README.md)
retain the message-loop, dense-capture, same-toolchain unaffected-algorithm and
hosted timing checks performed after the original candidate's source build.
Those checks do not replace exact-head CI or the owner's DAW attestation.

## Owner production direction and evidence maintenance

The owner selected LRV2-G50, accepted its native DAW audio quality and waived
further blind listening. The owner now rejects the earlier dual-revision
proposal: old sessions, presets, A/B slots and automation must remain readable
with their stored values, but all conventional Chorus selections would use the
new sound. The owner accepts that audible change for this internal-testing,
pre-public-release transition. Existing annotated tags and unpublished Draft
Releases are not erased by that decision. A narrowly bounded policy exception
and qualified human production Architecture Review remain separate gates;
this evidence record neither grants them nor merges a production algorithm.
PRs #251–#253 were closed unmerged as superseded; #254 and #255 remain rejected.

The historical `clock_cost.cpp` driver executes its configurations in a fixed
order, sorting the seven samples before output. Its comparison is therefore an
order-sensitive diagnostic: warmup does not exclude thermal, frequency or cache
drift, and chronological raw timings cannot be recovered from that output.
The benchmark has not been rerun, and its historical figures remain unchanged.

The packager hash `6528f4d216fdca691e1fc65f4c16f9d22ffd71f21c63df9234c1c54f5593acda`
corresponded to intermediate review commit `94d2ad17`; the `08a967…` value
above was the final pre-naming script at commits `15912e69` and `ad7ef642`.
Subsequent neutral path names intentionally change that script's bytes again.
Current fingerprints are in the split manifest, while compressed historical
manifests preserve their original bytes and hashes. A separate V0 packager
collision was reproduced in a temporary fixture and corrected: a source path,
hard link or symlink cannot be used as the archive destination; missing inputs
also fail before the manifest or output is written. The isolated regression
script checks both packagers and safe replacement of their own earlier bundle.

Research paths and descriptive labels have been neutralized. Historical text
snapshots and original file inventories in this checkout are therefore
readable derivatives rather than byte-identical originals. Their exact
pre-naming bytes are retained in the parent commit `ad7ef642e1567819fef71787df4393b24f97e4c4`;
immutable historical URLs and binary capture archives retain their original
names. No numeric measurement was intentionally edited. The current split
manifest fingerprints the resulting files independently of the compressed
historical manifests.

`verify_numeric_evidence.py` compares 196 tabular/JSON datasets and captured
archives with the original Git blobs, including every numeric CSV cell in its
row and column, numeric JSON values and the exact bytes of the two retained
source archives. The compressed kernel table changes only its descriptive
channel label; its numeric body remains byte-identical. Plots were regenerated
from the retained tables to update labels. Pre-rename checksum lists are
archived byte-for-byte as `HISTORICAL-*.gz`; current manifests refresh hashes
for files available in the checkout while retaining recorded fingerprints for
external files that are not present. The split manifest checks all current
listed files and the added archival and verification records. The old manifest
and the original UTF-8 snapshots can also be read from the retained commit.

### Historical automation and Amount-zero observations

A fresh module-level witness, `chorus-split/amount_fixpoint.cpp`, compiled
against the unchanged candidate with `g++ -std=c++17 -O2 -ffp-contract=off`,
uses 48 kHz, OS Off and 128-sample blocks. After Amount moves from 1 to 0.5,
the existing float one-pole settles at wet `0.5000143051`, giving direct gain
`0.4999856949`. This reproduces the reported value and identifies ordinary
finite-precision smoothing convergence; it is not evidence of a delay or
voicing defect. The same witness sets Amount to zero and verifies bit-identical
module output for its finite stereo vectors.

A separate full-plugin witness, `chorus-split/hosted_zero_identity.py`, used
Pedalboard 0.9.22, independent stereo random input with seed 527, one second
of initial silence followed by one second of input, 48 kHz, 128-sample blocks,
Chorus, Amount 0, Mix 100%, neutral Width and OS Off. The LRV2, historical
14 ms and 8 ms binaries produced **bit-identical output to one another**.
Each differed from input in 34,907 of 96,000 samples, maximum absolute
`2.9802322387695312e-8`; all reported zero latency in this configuration.
Thus the full-plugin rounding difference is reproducible and pre-existing in
these tested paths, while the parked Chorus module itself is identity for the
fixture. This bounded result does not establish every host or processing path.
The respective Linux VST3 binary SHA-256 values were
`8d730f4af528f68e21e943fa3517bf5ea7b83fa0df3506a3f9a29535986ec62b`,
`d19ef8ced3cfbdfc2b5dcca9deac5f884de1ce18fe46a5a46129e2ee95b2cf45`, and
`e0452b7571a84cfc154d035a43f14f7a578ca51aa9d8a3ccbe69e938ecbccdcc`.
No voicing or gain change is justified by these observations.
