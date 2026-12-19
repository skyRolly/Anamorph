# Anamorph 0.11.0 Draft Release verification

NEXT-001, observed 2026-12-19 UTC. The repository contains an unpublished
`Anamorph 0.11.0` Draft, ID `482511893`, with `draft=true` and
`published_at=null`. Its tag and target match the validated versioned commit.
All 11 downloaded assets matched their GitHub byte lengths and SHA-256 digests.
[Draft](https://github.com/skyRolly/Anamorph/releases/tag/untagged-598cea7cdf8b5fa7c083)

## Source and execution identity

| Item | Verified identity |
| --- | --- |
| Annotated tag | `0.11.0`, object `f99e240e7085a929609589b45792cc705f52ed84`, tagged 2026-12-14T23:56:54Z |
| Tag and Draft target | `0b7ff30d2b1f1af4ca693e44622c50942b9dc7a1`, tree `9913d23500bb98056feb6799ed62839ff801dbaa` |
| Reviewed version PR | [#277](https://github.com/skyRolly/Anamorph/pull/277), head `ce6b18528666c542ae02375abb78245626d2c32b`, same tree as the tag target |
| Product and dependency | `0.11.0`, JUCE `9.0.7` at `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`, confirmed against the upstream `9.0.7` ref and [ADR-0084](../docs/architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md) |
| Source after the release | `main` observed at `1a991539e95f2794d689eca2e8c5894956b119e9`, tree `09a8f947ae5393329ae58edc69fc7f92fb2b24c7`, after [#278](https://github.com/skyRolly/Anamorph/pull/278) updated the CodeQL and MSVC action pins |
| Exact integrated versioned main | [Build & Validate 49408978436 attempt 2](https://github.com/skyRolly/Anamorph/actions/runs/49408978436/attempts/2), 19 successful, 3 configured skips. [CodeQL 49408978312](https://github.com/skyRolly/Anamorph/actions/runs/49408978312) and [MSVC 49408978305](https://github.com/skyRolly/Anamorph/actions/runs/49408978305) succeeded on the same commit. |
| Later main validation | [Build & Validate 50423367812](https://github.com/skyRolly/Anamorph/actions/runs/50423367812), [CodeQL 50423367795](https://github.com/skyRolly/Anamorph/actions/runs/50423367795) and [MSVC 50423367890](https://github.com/skyRolly/Anamorph/actions/runs/50423367890) succeeded on `1a991539` |

The owner merged #277 at 2026-12-14T22:28:36Z while two jobs in the final
PR-head run were executing. The macOS native-evidence smoke completed
successfully at 22:31:53Z and macOS JUCE preparation at 22:32:52Z.
Final PR-head validation recorded 19 successful jobs and 3 configured skips.
The merge preceded completion of those two jobs.
[PR attempt 2](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/attempts/2),
[Smoke](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/job/152077108006),
[JUCE preparation](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/job/152077107367)

Release run `49424368397` began at 2026-12-14T23:56:59Z from the tag push.
Attempt 1 recorded 16 successful jobs, two pre-runner cancellations
(`runner_id=0`, no steps), and four skips including Draft creation.
JUCE preparation is required. Cross-slice comparison is reporting-only.
[Attempt 1](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/1),
[JUCE preparation cancellation](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152132833386),
[Cross-slice cancellation](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152132833146)

GitHub records `skyRolly` as the triggering actor of attempt 2. Both
macOS jobs succeeded and the validated platform-build jobs retained their
original execution times. The result was 19 successes including the Draft
job and three configured skips (PR merge check, macOS installer selection
review and macOS co-installation review). The macOS job passed native and
Rosetta DSP and State and VST3/AU pluginval. The Intel job passed native
DSP, State, the AppKit replay and VST3/AU pluginval. Linux, Windows, the
shipping sanitizer and Memcheck lane, TSan, fuzz, realtime, source and
documentation jobs passed. The Draft job completed at 2026-12-15T00:54:03Z.
[Attempt 2](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/2),
[macOS](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152159119937),
[Intel](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152159204093),
[Draft job](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152163635793)

The Release job used the build workflow at the tag source. The manifest
records the tag, commit, build number `9`, workflow run and staging timestamp
`2026-12-15T00:53:56Z`. Its nine payload digests agree with
`SHA256SUMS.txt`. The API digests cover both metadata files as well.
The Draft body matches all 7,822 bytes extracted by the tagged
`scripts/changelog-section.awk` from the dated 0.11.0 entry
(SHA-256 `70cd841b525019745d8466de194e55443c196d6f51237f5f924d5e557fdf8005`).
The entry date is the UTC tag date and the comparison link is
`0.10.1...0.11.0`. The manual, notices, third-party licences and support
bytes match the tagged source. The asset list contains no debug archives.
[Release workflow](https://github.com/skyRolly/Anamorph/blob/0b7ff30d2b1f1af4ca693e44622c50942b9dc7a1/.github/workflows/release.yml)

## Asset readback

| Asset | GitHub asset ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Anamorph-0.11.0-Linux.zip | 882563102 | 6043845 | `bdae6661272254720cefc7f56a601eff6e2c738ec598584c9d85a16a3dbde0a8` |
| Anamorph-0.11.0-Windows.zip | 882563098 | 7725017 | `3e287e11f2bfbb6c51f5d884fcdcd04ededd00be6574f0869b5eabfc6f4c927c` |
| Anamorph-0.11.0-macOS.zip | 882563109 | 17292724 | `bcb8053861a68cb4771155a2a3832e635f092540f6d71b0794b69077e6c75ab6` |
| Anamorph-0.11.0-Windows-Installer.exe | 882563101 | 7462183 | `f5de4f7fce84eacc6f9acbf11575cc2ea477eb96fbf06da99cefe6dfe4015b79` |
| Anamorph-0.11.0-macOS.pkg | 882563112 | 17312101 | `549f5fe8b0ffda9dd57ed0d79733582b22e5ecbbadfa40f7367cb44b2d0499df` |
| Anamorph-0.11.0-UserManual.md | 882563177 | 39742 | `affbe3115c5743183e1584e1703bc63edc82b42f954c88607399c7f99787d074` |
| Anamorph-0.11.0-NOTICE.txt | 882563182 | 36999 | `2f3d29e01ed987938e8d51d381300654fe7730a23aed9610cf86724cf6896858` |
| Anamorph-0.11.0-THIRD_PARTY_LICENSES.md | 882563191 | 21781 | `584779531dea231c6c44441c7aa81fc7550dd9c00c9c7c64b895f86ede9cf773` |
| Anamorph-0.11.0-SUPPORT.md | 882563216 | 8825 | `d95e441ded3411093df3c4161ae65db79d5a64beca490c122595ff700eedc54f` |
| SHA256SUMS.txt | 882563227 | 862 | `9c07772ca2704c9bb11795bc0cacdff975feefc0ad770610efee5550557e036d` |
| RELEASE_MANIFEST.txt | 882563235 | 1187 | `1034421f11cb8de464fbdd9556e5c1d4b228145b7efd9f335cc12ec9a6a28661` |

The eight listed Actions artifact archives were downloaded and checked
against their own sizes and digests. The five customer artifacts belong to
the Release run above. For every regular file in each platform archive,
the relative path and bytes matched the corresponding staging archive.
Both Draft installer files matched their staged files byte for byte.

| Release run artifact | Artifact ID | Actions archive SHA-256 |
| --- | ---: | --- |
| Linux staging | [16826891797](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16826891797) | `a7560ffd02b3e2e9b9b56542bec9b59d955e233d02df49f2e6bc0883005861ab` |
| Windows staging | [16827139631](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16827139631) | `4ade094106f0fd14865f0223b17b9580821bf3cb9f50f59deb98764ebdfee117` |
| macOS staging | [16828057050](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16828057050) | `18429dc6c78a6d05ff505241d7dd6e062877f707fdb4cd44f120831c23246a18` |
| Windows installer | [16827902056](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16827902056) | `978682691524eec10a9e6d9d8eb155e54b414807509442641d8d1ba1fef41d68` |
| macOS installer | [16827408518](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16827408518) | `e6629928ab38b81580842109aa93dbf7cc66324e8b42e1d13ab5392f9975568c` |
| Linux installation validation | [16826616988](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16826616988) | `37ff9b87652541c94eface68fca9275debeb7960d23f1514d68c9591af3ae6fa` |
| Windows installer validation | [16827244200](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16827244200) | `5f3c712710a1f1dd126bb66c482b5f86af4f74cd28942887f44264dd4ab0537a` |
| macOS installed receipts | [16827398551](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/artifacts/16827398551) | `cf2641db47d14aaab6881c76c5811a729616e91994936db80ac506d8de59f3e6` |

## Package and installation observations

- **Linux x86-64.** The VST3 and portable Standalone are x86-64 ELF.
  The bundle binary, Standalone and both package scripts have mode 0755.
  All six regular files matched staging. The source-bound hosted Linux
  receipt reports 17 cases, zero failures and zero errors with exact file
  hashes. A separate actual user install in a disposable Linux profile
  installed 0.10.1, upgraded to the 0.11.0 asset, reinstalled it and removed
  the installed VST3. The installed member hashes and modes matched the
  new ZIP, and the preset, legacy launcher and sibling-path fixtures
  survived. That check used a sibling-path fixture. It did not load a real
  sibling product or any DAW.
  [Linux job](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152159182656)
- **Windows x86-64.** All six ZIP files matched staging. The VST3 and
  Standalone PE files report version `0.11.0` in VERSIONINFO strings and
  fixed version `0.11.0.0`. The installer uses an i386 Inno Setup launcher
  for the x86-64 product. Its `ProductVersion` string is `0.11.0`, its
  fixed file and product version fields are `0.0.0.0` and `FileVersion`
  is empty. The script supplies `AppVersion` and preserves the AppId.
  The hosted installer receipt records six staged-copy checks with exact
  matches. Both customer PEs and the installer have empty Authenticode
  certificate directories.
  [Windows job](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152159119960),
  [Installer source](https://github.com/skyRolly/Anamorph/blob/0b7ff30d2b1f1af4ca693e44622c50942b9dc7a1/packaging/windows/Anamorph.iss#L22-L47)
- **macOS arm64 and x86-64.** All 18 regular ZIP files matched staging.
  VST3, AU and Standalone each have both Mach-O slices, an embedded
  code-signature load command on each slice, mode 0755, bundle identifier
  `tech.rolly.anamorph` and bundle versions `0.11.0`. Audio Unit identity is
  type `aufx`, subtype `Anmr`, manufacturer `RTec`. Independent XAR and
  cpio inspection of the unsigned `.pkg` found all three package IDs and
  respective version `0.11.0`. All 17 regular bundle files matched the
  loose bundles and their executable modes were preserved. The native
  receipt records the exact `.pkg` SHA-256 and successful default
  installation with sibling receipts preserved. Both-product
  co-installation was outside that run.
  [macOS job](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/job/152159119937)

Each VST3 reports version `0.11.0`, vendor `RollyTech`, processor CID
`ABCDEF019182FAEB52546563416E6D72` and controller CID
`ABCDEF011234ABCD52546563416E6D72`. Platform archive inspection read
headers, resources and metadata as data. Native behavior is limited to
the hosted receipts and the scoped Linux procedure above. Signing chain,
notarization, both-product co-installation and new named-host testing
remain outside this verification.
[Packaging procedure](../docs/procedures/PACKAGING.md)

The owner's 2026-12-14 Compatibility, Level 5 and human Architecture Review
PASS attestation retains its documented 0.11.0 scope. The exact asset and
attribution checks add engineering evidence. The earlier linked-component
census keeps its stated binary and LTO limits, and publication and legal
decisions remain with the owner.
[Owner checklist](RELEASE_0.11.0_OWNER_CHECKLIST.md),
[Attribution assessment](JUCE907_0110_ATTRIBUTION_FINALIZATION.md),
[Commercial status](../docs/COMMERCIAL_STATUS.md)

RISK-021 and RISK-022 remain **OPEN** under their documented dispositions.
The successful candidate and Release jobs add passing source-bound
executions. Both historical failures and their recurrence criteria remain
in the risk register.
[Future risks](../docs/FUTURE_RISKS.md)
