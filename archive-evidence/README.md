# Unified historical branch retention

This is an **archive-only, nonshipping** commit. Do not merge it into main or use it as a release or installer source. The normal main source tree is retained for context, and original historical source trees remain accessible at their exact commits. All 20 branch tips in the manifest are Git ancestors of this archive (the first 13 through the previous archive, and 7 additional tips directly).

Proposed non-release annotated tag: `archive/validation-and-research-20261205`. The tag must be created and verified before deleting the temporary archive branch. Original branch names and exact full SHAs are in [manifest.json](manifest.json). Git reachability is not independent preservation of Actions artifacts, external evidence or local untracked files.

The Actions subdirectory preserves 29 selected decoded job logs, including success, failure and cancellation. Their job IDs, outcomes and blob hashes are recorded in the manifest. These are connector-returned text, not an assertion of original ZIP byte equivalence, all attempts, or all CI artifacts. Previously downloaded seven CI artifacts are a separate package; not embedded here. Experimental Chorus binaries/audio are preserved only as historical Git objects at their original audition-evidence commit; do not install or republish rejected or superseded builds.

The two Chorus archive baselines and live AU, Rosetta D-01, Scope R7 and H4 diagnostic branches are deliberately kept. The pre-parked baseline is an explicit refs/heads fallback in the mandatory parked witness. Fix current-main symbolic URLs before retiring the governance and owner-evidence branch names. No production change or approval follows from archiving.
