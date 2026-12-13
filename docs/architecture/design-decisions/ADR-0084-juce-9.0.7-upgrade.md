# ADR-0084 - JUCE 9.0.7 and native confirmation overlays

**Status: Accepted for implementation.** The owner approved the Architecture
Review implementation scope on 2026-12-13 UTC. This does not approve a merge,
a release, native-host acceptance or Level-5 listening. Those remain separate.

**Integration (2026-12-13 UTC):** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) merged as `801270bd955737a400b501e34f741b94ecf6b8ba`;
its tree matches the final reviewed head. See `worklogs/JUCE907_UPGRADE_REVIEW.md`
for the integration evidence. This records the merge, not release or manual acceptance.

## Context and problem

At this proposal, main selects JUCE 9.0.6 at `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
The official 9.0.7 tag resolves to the immutable commit
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The dependency is shared with
Anabasis, but each product retains independent source and validation records.
A default-pin-only change would select an unpatched comparison source because,
at the baseline, ADR-0083's preparation recognizes the 9.0.6 base only.

## Options

Retain 9.0.6, or select the verified 9.0.7 commit and reconcile the three
existing native overlays and cache identities. A mutable tag or an unpatched
shipping keyboard path would not preserve the dependency contract.

## Decision

Select 9.0.7 by immutable commit. Preserve the X11, Darwin and Windows ordered
confirmation mechanisms, source verification, isolated build-owned effective
roots, complete inventory checks, nested juceaide identity and explicit
comparison-source behavior. Reject stale 9.0.6 default cache fields until both
fields are reset. The X11 and Darwin patch bytes are retained; Windows patch
hunk positions are rebased onto 9.0.7 without changing the applied overlay's
behavioral delta. ADR-0083 records the receipts and historical identities.

Keep the product version, plugin identities, parameter IDs, state format,
latency, DSP/transition order, thread model, codec exclusions, production
crossover selection and HD-15/HD-37 restrictions unchanged. This decision
permits no unrelated product behavior or toolchain-policy change.

## Consequences

A fresh prepared dependency has a new complete-inventory identity even where
patch bytes do not change. Old build caches must reset both JUCE fields. A
zero-context patch-application success alone is insufficient: the Windows
upstream edits shift overlay insertions, and the old patch can apply at the
wrong positions. `tests/verify_juce_overlay_rebase.py` compares the actual
applied trees against the upstream delta and detects the stale Windows patch.
Native confirmation and named-host tests remain required.

## Related code

`CMakeLists.txt`, `cmake/CheckJuceCache.cmake`,
`cmake/PrepareJuceOverlay.cmake`, `cmake/patches/`,
`tests/juce_cache_tests.py` and `tests/verify_juce_overlay_rebase.py`.

## Evidence and confidence

The official release comparison contains 82 commits. Relevant changes include
`AudioBlock` channel alignment, `AudioBuffer` allocation checks, VST3 state
and Windows DPI handling, AU restore/notification behavior, graphics and
vendored codec updates. The source SPDX package tuples are unchanged after
normalizing JUCE's version; Ogg's copyright line changes. Source inspection
alone proves neither DSP identity nor state, timing or host compatibility.

The old-patch negative control detects a Windows peer mismatch; the rebased
patches produce the old applied sources plus the exact upstream changes for
all touched files. Full prepared-tree inventories and subsequent validation
are recorded separately in `worklogs/JUCE907_UPGRADE_REVIEW.md`. Platform
CI, pluginval, named-host checks and Level-5 acceptance must not be inferred
from a source comparison.
