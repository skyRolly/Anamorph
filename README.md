# Anamorph validation and research archive — 2026-12-19

This non-production archive preserves the exact original commits of four retired branches. The first parent links the previous verified archive (2026-12-13); four additional direct parents keep all original Git histories reachable, including the disconnected evidence root. This is not a merge into main or a release-gate waiver.

See [manifest](archive-evidence/20261219/manifest.json) for original branch tips, source blob IDs, original checksum files, nine workflow runs, 23 jobs (13 executed and 10 skipped), logs and artifact digests. The archive tree copies all 12 relevant source evidence ZIPs and the original sidecar checksums by their unchanged Git blob IDs. Three large ZIPs could not be independently read through the connector; the cleanup script requires byte-level SHA-256 and CRC verification before deleting any branch. The other nine source ZIPs were independently verified.

All 13 original Actions ZIPs (12 from the target runs and one earlier historical failing Test 61 artifact) are saved in the independent evidence package:
- Filename: Anamorph_CI_evidence_20261219.zip
- Bytes: 37161264
- SHA-256: 807130fdf4a3036dc7eab6ab9f8c5df62e4fd06e3aef71e73b72f3dbb1971934
- All 13 matched published artifact digests or the historical report and ZIP CRC.
- All 14 executed-job logs (including the historical failed job) are retained in the package and Git archive tree as decoded UTF-8 text, not a claim of preserving raw run-level log ZIPs. The historical log is split into ordered parts in Git; its full concatenated SHA-256 is in the manifest.

Earlier archive tree contents are preserved unchanged under archive-evidence. The previous root README is preserved in the previous archive commit and tag archive/validation-and-research-20261213.

No changes to main, the Intel AppKit observer, release gates, or unresolved Test 61 causal status. Final annotated tag must be created and verified before any original branch is deleted.
