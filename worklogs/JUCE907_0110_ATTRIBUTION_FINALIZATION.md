# JUCE 9.0.7 attribution assessment for 0.11.0

Recorded 2026-12-14 UTC. This is an engineering assessment, not legal advice
or a complete transitive or optimized-binary census. Integrated main
`e5a8853125af78ab33071d97aaccfc3335b19354` selects JUCE 9.0.7 commit
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The relevant `src/`, `tests/`,
`cmake/`, CMake and build-workflow files are byte-identical between main
`4c585246ba0812ba76e3c0d9692d40d7ab9733db` and `e5a88531`; binaries from
the separate jobs and the future versioned release are not assumed identical.

- **Pinned source and notices:** a clean checkout at the exact 9.0.7 pin passed
  `python3 scripts/verify_juce_attribution.py --self-test --juce /dev/shm/juce-907`
  and the same command under `python3 -O`. The selected upstream Apache,
  HarfBuzz, PNG, zlib, OpenGL, FLAC, Ogg, Vorbis, VST3, LunaSVG, PlutoVG and
  stb texts and required IJG/FreeType credits match NOTICE under that tool's
  checks. Its 15 omission and section/source controls passed. This is a
  selected-text verification, not a legal conclusion. The prior source SPDX
  comparison found 63 package records at each 9.0.6/9.0.7 pin and matching
  package tuples after normalizing JUCE's version; FreeType and stb were also
  assessed as transitive PlutoVG components. See [the upgrade review](JUCE907_UPGRADE_REVIEW.md).
- **Windows Release, including /GL and LTCG:** [main 4c585246 Windows job
  151362620260](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/job/151362620260)
  passed. Its actual Release [product artifact 16715454439](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/artifacts/16715454439)
  and [debug artifact 16715414845](https://github.com/skyRolly/Anamorph/actions/runs/49202352620/artifacts/16715414845)
  had SHA-256 `41f56af0644bbb2f71b43ad868fac2c2d67a0d4e6310aac29cc0c54daa019ead`
  and `f81690d37c2656c3a86b27a093730d109824dc1f18aae8f5f79a2ae215664ab8`.
  Matching VST3 and Standalone PE/PDB GUID/age, pinned-source hashes and
  final code-address witnesses establish selected linked FLAC, Ogg, Vorbis,
  JPEG, PNG, SheenBidi, HarfBuzz, PlutoVG and zlib code, plus LunaSVG and all
  three stb headers. The [VST3 report](juce907-release-attribution-20261214/windows-vst3-main4c.json)
  and [Standalone report](juce907-release-attribution-20261214/windows-standalone-main4c.json)
  retain exact PE/PDB hashes, source records, tools and code ranges; their
  separate `SHA256SUMS.main4c` is verified without replacing the older manifest.
  FreeType source entries alone do not prove final-link survival. This is an
  inspection of the shipping-configuration artifacts, not a non-LTO rebuild.
- **Linux and macOS:** matching split-debug build IDs and macOS dSYM UUIDs
  establish selected code in the [bounded platform inventory](juce907-release-attribution-20261214/README.md).
  The cited main 4c585246 Linux VST3/Standalone and macOS VST3/AU/Standalone
  artifacts have selected LunaSVG, PlutoVG, stb truetype and stb image
  witnesses. Missing stb image-write or other names do not prove exclusion
  after LTO, stripping or inlining. The later 0.11.0 binaries need their own
  identity and artifact verification.
- **Excluded paths:** the checked CMake targets set JUCE MP3, Opus and WebP
  flags to zero and the pinned JUCE implementations are guarded accordingly.
  This establishes those configured paths, not the absence of every possible
  independently supplied decoder or optimized fragment. AAX and other formats
  outside the selected product targets remain outside that target selection.
- **Redistribution:** the inspected platform archives, imports and installer
  sources are described in the bounded inventory; they do not prove every
  transitive or final installer member. The unchanged `release.yml` stages
  `NOTICE` and `THIRD_PARTY_LICENSES.md` as separate version-named Draft assets.
  Check their bytes and all 0.11.0 assets after the release workflow completes.

The PDB and debug-inventory self-tests passed in ordinary and optimized Python;
source, symbol, GUID/age, code-range and mismatch controls retain their actual
scope. Previously recorded Linux/macOS and 98232689 Windows manifests remain
unchanged. The inspected main 4c585246 workflow failed separately on the Intel
AppKit replay; its Windows job passed. The later main e5a88531 Build & Validate
passed, but does not retroactively change that historical outcome.

The JUCE commercial licence/tier, the product's own licence and proposed EULA,
VST3 terms/trademarks, Microsoft runtime distribution and other decisions in
[COMMERCIAL_STATUS](../docs/COMMERCIAL_STATUS.md) remain owner/legal matters.
No legal approval is inferred. These commercial-distribution decisions do not
by themselves prohibit the owner-authorized unpublished internal Draft.
