# JUCE 9.0.7 upgrade review

## 0.11.0 owner and attribution update - 2026-12-14 UTC

The repository owner directly attests PASS for applicable 0.11.0 compatibility,
Level-5 audio/visual acceptance and human Architecture Review, including the
integrated JUCE scope. Exact tested hosts, artifacts and individual observations
were not supplied. The later [attribution assessment](JUCE907_0110_ATTRIBUTION_FINALIZATION.md)
records selected pinned-source and platform final-link evidence and its LTO
limits. The 2026-12-13 decision and pending statuses below are historical;
the versioned candidate and tag-triggered workflow still require their own CI.

## Decision and scope

On 2026-12-13 UTC the owner approved the Architecture Review implementation
scope for the shared JUCE 9.0.7 upgrade. Merge, release, native-host and
Level-5 acceptance are separate and remain open. The candidate base is
Anamorph main `77061b8bd63c1a658ae644bc991149db07ab3ba9`.
The old and new upstream commits are respectively
`654bdbc7a9db0dae90849b44abe91f339e9f0768` and
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The latter is the direct commit
of the official 9.0.7 tag, not a floating tag used by the build.

## Upstream source audit

The official comparison reports 82 commits and 216 changed files. Relevant
changes include AudioBlock per-channel allocation alignment, AudioBuffer
allocation overflow handling, VST3 state-stream and host validation, AU state
validation and non-parameter state notifications, Windows DPI and vblank
lifetime handling, graphics, file paths and format readers. APVTS and the
Linkwitz-Riley filter source files are unchanged across these commits. APVTS
`ParameterAdapter::parameterValueChanged` still assigns its `std::atomic<float>`
`unnormalisedValue` using the default sequentially consistent store. This
source evidence does not establish bit-identical audio or host compatibility.
The source SPDX inventory has 63 package records at each pin; package name,
version, licence and download tuples match after normalizing JUCE's own version.
The VST3 SDK tree is unchanged. Ogg's licence copyright line changes upstream;
`NOTICE` now retains the distinct Ogg and Vorbis copyright lines. Per-object
compiled-component and platform attribution checks remain required.

## Native overlay rebase

The X11 and Darwin patch bytes are unchanged. The Windows patch hunk
coordinates were rebased around the upstream peer edits; keeping the old
zero-context patch would apply without error but misplace some insertions.
The `tests/verify_juce_overlay_rebase.py` positive control applies each old
patch to 9.0.6 and each new patch to 9.0.7, then requires the latter to equal
the former plus the exact upstream delta for every touched file. Its stale
Windows patch negative control detects the peer mismatch. This does not
substitute for actual Windows or AppKit execution.

| Platform | 9.0.7 patch SHA-256 | Complete inventory SHA-256 |
| --- | --- | --- |
| X11 | `7f2dfe7fad1668fd2c450c01847a1daddc1a84f5cd95fb4f5423263b0d3cb97d` | `2d6562e970195a269ec5dfbd9d37474d2019ef923aa3dcb88a75beb376a0aed6` |
| Darwin | `e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015` | `dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab` |
| Windows | `ec7e88c3a70bebe5fb01976de53aed407f622d25f6a8cb46a6c58bf4d7fb4c58` | `aab117268aa3f3176cbabdcac5cf6f1bc81dbcc5b0cc732ef707b3bab0ffacf2` |

The inventories were independently calculated from Git archives and validated
against the existing 9.0.6 inventories first. The build-owned preparation also
calculates its own expectation from the selected base and copied patch bytes.

## Validation status

Local preliminary checks on 2026-12-13 UTC: the cache migration suite passed
30 tests; the Linux preparation driver passed with ordinary and optimized
Python, including its corruption, rollback and provenance controls. The
rebased-overlay source proof and stale-Windows negative control passed. These
are not native Windows/macOS results. The Darwin and Windows preparation
drivers also passed as Linux-hosted source simulations, not native execution.

On Linux x86-64, Clang 22.1.8, Release and the existing Haswell/noncontracting
flags, the unchanged 9.0.6 baseline and 9.0.7 candidate at `2241e5d` each
passed 7,646 DSP checks. The 32-scenario DSP dump outputs, including their
sample-bit FNV-1a hashes and latency values, were byte-identical (output
SHA-256 `be9f3d9c2ea9243afc62aee5160f3ec450dd5b96257d7e26503c5e4b908df75c`).
The five transition scenarios also matched (output SHA-256
`338aa3d93380b81c31f047c6bc9ea6825fc9902d9297d14fd84bf395acda4723`).
These finite hash comparisons do not prove identity for every input. Hosted
Windows omission run 49130744691 passed all three controls on `2241e5d`;
that result is not physical-keyboard acceptance. The
9.0.6 and 9.0.7 State suites each passed 17,362 checks and their filesystem
isolation controls. The 9.0.7 private X11 runs passed 98 ordinary and 159
queued checks, and the launcher cleanup control passed. These local candidate
executables were built from `2241e5d`; the later notice and record edits do
not change their source, test, CMake or overlay inputs.

At this preliminary checkpoint the complete hosted candidate validation was
still open. The later integration record below identifies the reviewed-head
runs separately. Named-host, physical-keyboard, PDC, callback-performance,
Level-5 and release acceptance remain separate; the historical preliminary
results are not relabelled as final-source validation.

## Integration — 2026-12-13 UTC

[PR #271](https://github.com/skyRolly/Anamorph/pull/271) merged into `main` as `801270bd955737a400b501e34f741b94ecf6b8ba` at 21:28:13 UTC. The merge tree equals the final reviewed head `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`. The final-head [push Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/49156834747), [Windows custody controls](https://github.com/skyRolly/Anamorph/actions/runs/49156834692) and all four PR workflows succeeded. The [merged-main Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/49166214237), [CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/49166214210) and [MSVC analysis](https://github.com/skyRolly/Anamorph/actions/runs/49166214192) are separate runs; their conclusions are not asserted here. The PR records finite Linux session/render comparisons and representative Linux production-object/codec-exclusion checks, not universal bit identity or other-platform attribution. Named-host compatibility, physical-keyboard acceptance, remaining attribution, Level-5 and release approval remain separate. No product version, tag, draft or release asset is changed by this documentation reconciliation.

## Attribution and 0.11.0 preparation - 2026-12-14 UTC

The clean pinned 9.0.6 and 9.0.7 source trees each contain 63 SPDX package
records. Package name, version, licence and download tuples agree after
normalizing JUCE's own version; this is source-inventory evidence, not proof of
final linked contents. The Ogg copyright and upstream provenance files change
at 9.0.7. The prior Linux Release object check at `2241e5d` remains historical;
the object files are no longer available locally to rerun. No files under
`src/`, `tests/`, `cmake/` or `CMakeLists.txt` differ between that source and
main `98232689b7dd689b61ff3c56a1842a3d79ed9d25`.

A bounded source audit found that the main `NOTICE` did not contain the full
pinned Apache 2.0 text or OpenGL header grants, the complete HarfBuzz, PNG and
zlib texts, or the explicit FreeType Team attribution sentence. This
preparation restores those selected texts without asserting legal sufficiency.
Against a clean pinned JUCE checkout, run from the repository root:

```sh
python3 scripts/verify_juce_attribution.py --self-test --juce /path/to/clean/JUCE-9.0.7
```

The verifier normalizes whitespace and checks selected source texts, not every
transitive licence or final linked binary. Its fixture controls detected eleven
omissions and differing Apache source copies; main's pre-change `NOTICE` failed
all six categories listed above. The full Apache licence copies in the pinned
SheenBidi and AudioUnitSDK trees are byte-identical, SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
Owner/legal review of licensing and distribution remains required.

An attribution-only, nonshipping build on branch
`codex/juce907-attribution-audit` changed no product, test, CMake or overlay
inputs from main. Its first [macOS and Windows run](https://github.com/skyRolly/Anamorph/actions/runs/49188053312)
built production targets but produced partial inspection results: the macOS
`nm` probe could not read universal LTO bitcode and the Windows object matcher
used the wrong MSVC filename form. Both failures are retained, not reported as
passes. The follow-up [macOS object audit](https://github.com/skyRolly/Anamorph/actions/runs/49189512444)
at `394159edd343ff7960e419cb1e6a3099cd0c8877` built universal Release VST3,
AU and Standalone targets. It extracted each selected LTO object slice and
inspected LLVM definitions without changing the shipping build flags. All 12
selected component checks found definitions on both arm64 and x86_64,
including FreeType and stb in PlutoVG. The disabled MP3, Opus and WebP
compiler definitions were observed, but final-link exclusion and a complete
binary inventory were not established. The job and its artifact are scoped
object evidence, not DSP/State, host or release validation.

The historical 9.0.7 reviewed-head build passed 19 jobs and had three
configured skips. Its merged-main Build & Validate run `49166214237` was
cancelled. Later main run `49167681691` failed Test 61 under Rosetta; its
translated State suite did not run. The bounded Test 61 Phase II
nonreproduction and separate release-readiness requirements are recorded in
[the readiness matrix](RELEASE_READINESS_0.11.0.md). No later result turns the
historical failure into a pass or establishes its cause.

The follow-up [Windows object audit](https://github.com/skyRolly/Anamorph/actions/runs/49189242269)
at `463bcae328ba4d9b6a09cc29af2fa5c02bc7a7d3` built the Release VST3 and
Standalone targets. Eleven selected names appeared in the shared-code archive
index, but MSVC `/GL` objects did not provide the selected per-object symbols;
the stb symbol and final-link exclusions remain unproved. The disabled MP3,
Opus and WebP compiler definitions were observed. The audit's collection job
succeeded while its report correctly remains PARTIAL. It did not run DSP,
State, physical-keyboard or named-host tests.

The original and corrected platform artifacts, selected source-inventory
comparison, notice controls and their manifest are preserved in the separate
[attribution evidence archive](https://github.com/skyRolly/Anamorph/blob/619b09492fea0acc1a859cab866ddb5613c8ac42/evidence/Anamorph-JUCE907-attribution-20261214.zip),
SHA-256 `090ab73333604e410af8e7453fa85ea97729d0c0f4d57b304c868512a8f98edf`.
All 11 manifest payloads and four nested ZIPs were verified. This evidence
retains the incomplete inspections; it does not establish the entire linked
inventory or waive the distribution and legal review.

The archived `source-audit-after.json` was recorded against an intermediate
notice with SHA-256 `9f9f50a8c1442772d101f49970271f837c88da993fd8f45307cdc82e3336ed40`;
its source inventory is unchanged, but that notice hash is not the final
proposal. The later positive notice control in the archive used the final
`NOTICE` bytes, SHA-256
`2f3d29e01ed987938e8d51d381300654fe7730a23aed9610cf86724cf6896858`.
The two observations retain their original execution identities.

## Matched shipping-build debug evidence - 2026-12-14 UTC

After PRs #274 and #275 were integrated, main is
`4c585246ba0812ba76e3c0d9692d40d7ab9733db`, tree
`42d64a3bbd494dc2644deced42b33405c535d397`. The
[bounded attribution inventory](juce907-release-attribution-20261214/README.md)
records matching Release PE/PDB identities and LTCG executable-code witnesses
for selected components, including all three stb headers, on the historical
`98232689` Windows job. It also records matching integrated-main Linux build
IDs and integrated-main macOS image/dSYM UUIDs for both slices. These are selected witnesses,
not complete final-link inventories; source entries or absent optimized names
alone cannot establish that particular code is linked or excluded. No build
flags or production binaries were changed for the inspection.

The source verifier now separately checks the pinned LunaSVG, PlutoVG and stb
licence alternatives against their own NOTICE sections. The selected JUCE
MP3, Opus and WebP paths are disabled by the actual configuration and upstream
guards. Final 0.11.0 artifacts, applicable installer payloads and legal and
redistribution decisions still require their own review. Main's current
[Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/49202352620)
and [CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/49202352815)
runs were incomplete at 03:52 UTC; a later pass does not resolve RISK-021.
