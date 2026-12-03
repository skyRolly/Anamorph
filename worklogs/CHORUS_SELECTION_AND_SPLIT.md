# Chorus owner selection and PR split

## Owner-attested audio decision — 2026-12-04

The owner reports extensive actual-plugin testing in Logic Pro, satisfaction with
LRV2-G50's musical behavior, and complete polarity-inverted cancellation against
the native Logic Chorus in multiple tested configurations. This is **PASS —
owner-attested** for native Logic Pro audio quality and the audio component of
Level 5 for the unchanged experimental DSP. No individual settings, residual
levels, Logic/macOS versions, plugin formats, oversampling factors, automation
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
`logic-reference-v0/previous-evidence/`. No measurement data were rewritten.

The original `logic-reference-v2/SHA256SUMS.txt` already disagreed with the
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
`logic-reference-v2/package_research.py`:

| Version | SHA-256 |
| --- | --- |
| Historical V2 manifest | `67aeefe40f920628e782e05a38e311087c0caca8a360dea30e6484757f34a253` |
| Current split packager | `08a9677fee3bf97ae63bce4455b2d03e07bc0e19731dbdcf81522fff72ac39f8` |

The split packager checks for missing research inputs before writing a bundle,
keeps an existing output ZIP out of its own inventory, and refuses destinations
that would overwrite measurement inputs or research source files. This is the
technical reason visible in the code changes. The owner's reason for accepting
this exception has not yet been confirmed. The historical manifest is unchanged.


<!-- /coderabbit-ai-generated:v1 -->

[Additional hosted diagnostics](logic-lrv2-g50/post-validation/README.md)
retain the message-loop, dense-capture, same-toolchain unaffected-algorithm and
hosted timing checks performed after the original candidate's source build.
Those checks do not replace exact-head CI or the owner's DAW attestation.
