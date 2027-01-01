# Next release investigation and development roadmap

## Verified 0.11.1 unpublished Draft

Verified 2026-12-31 UTC. The annotated tag `0.11.1` (object
`5b070c0a210b658e94d1cdd49c9c72f8ca7d3f21`, 2026-12-30 UTC) points to
[PR #348's integration](https://github.com/skyRolly/Anamorph/commit/7d6b7093aa16b80881af627e222893303f6b8ba1),
tree `3ef52898d1ae02e72ab16efee4f9967207f0d580`. The private handoff
and a fresh download agree on all eleven assets of Draft 503385252.
The notes match the tagged Changelog. Public distribution remains on hold.

- The owner confirmed [compatibility](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md)
  and [Level 5](../docs/procedures/LEVEL5_AUDITION.md) before tagging.
  No additional host observations or changes to ADR scope are inferred.
- [Integrated build](https://github.com/skyRolly/Anamorph/actions/runs/52644551719/attempts/3),
  [CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/52644551716)
  and [MSVC](https://github.com/skyRolly/Anamorph/actions/runs/52644551747)
  succeeded. [Release attempt 1](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/attempts/1)
  failed after two macOS jobs acquired no runner.
  [Attempt 2](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/attempts/2)
  retained the completed work and produced build 10. Both main and Release
  recorded 19 successful jobs and three configured skips. Neither ran the
  merge check or optional macOS selection and co-installation reviews.
- The nine versioned payloads match both indexes. SHA-256 of
  `SHA256SUMS.txt` is `bf037303439d86df68ee0a416b7e33110896c1ceeb9ae5ebc74109632ac433e3`.
  SHA-256 of `RELEASE_MANIFEST.txt` is
  `05e068a6722ee3a9e080aa75d2023b6ce5f2e3cc8dcf91591a038049b623f692`.
  The manual, support guide and both attribution assets match the tag.
  For both 0.11.0 and 0.11.1, the two versioned notice digests match
  `NOTICE` and `THIRD_PARTY_LICENSES.md` at their respective tags.
  Carry both notices with every authorized transfer outside the release page.

| Release-run evidence | Verified scope |
|---|---|
| [Linux](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/artifacts/18205965403) | All six files inside the ZIP match staging. The hosted installer suite ran 17 cases with real UIDs in private namespaces. |
| [Windows](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/artifacts/18205533739) | Exact installer hash and all installed payload hashes match. VST3, Standalone and both selections covered install, reinstall and removal. |
| [macOS](https://github.com/skyRolly/Anamorph/actions/runs/52663588589/artifacts/18208098836) | Exact package hash and 17 installed files match the default three-component ZIP payload. No claim about custom selections or co-installation. |

## Proposed 0.11.2 scope - 2026-12-31 UTC

Prepare a no-charge release on all three platforms. Start with isolated
Linux installation and upgrade checks. Keep the [distribution terms and
support plan](../docs/COMMERCIAL_STATUS.md) under review. The owner has
confirmed the applicable JUCE, Steinberg and brand conditions for this
scope. Do not infer a distribution grant or sales approval.

Verify SHA-256 and describe the limits of an unsigned download. Keep
public release and any change to signing, package contents or the hosting
model separate. Review same-name preset replacement separately before
changing the existing no-prompt behaviour (State test 102 leg K). A new
version would still require the full release gates and source-bound checks.

The current Windows installer and payloads have no embedded Authenticode
signatures. The macOS bundles are ad-hoc signed and the package is unsigned.
Hosted installs do not establish end-user OS trust. Keep RISK-017,
[RISK-021 and RISK-022](../docs/FUTURE_RISKS.md) open. Stop on a mandatory
recurrence and preserve that process. No production LR4 activation.

### Integration check - 2027-01-01 UTC

PRs #350 through #355 integrated at `555518104f02`, tree
`8fe75a369e40c05581efba4eeb4cfbdf8868eb48`. Intermediate main builds
for #350 through #354 were cancelled. The [final push](https://github.com/skyRolly/Anamorph/actions/runs/53109506499)
ran 19 jobs successfully. Two review-only installer jobs and the PR
merge check were skipped. Both [CodeQL jobs](https://github.com/skyRolly/Anamorph/actions/runs/53109506508)
passed. No MSVC analysis run is attributed to this final push.

- Linux install evidence covers the six staged files and 20 hosted
  cases. Isolated offline checks also exercised upgrade and rollback
  against the tagged package. Check the loaded host libraries and
  duplicate installations on a clean target.
- Windows receipts cover all three component selections. macOS receipts
  cover the default install only. Keep [symbol lookup limits](../docs/procedures/CI_CD.md#debug-symbol-coverage)
  separate from successful installation.
- The 0.11.1 Draft predates this integration. None of these checks
  authorize publishing it or certify a future version. The proposed
  agreement is absent from all five download routes. Prepare a single
  [in-installer decision](../docs/procedures/PACKAGING.md#installer-agreement-review)
  and review access, notice delivery and support before opening any route.
  Keep #349's branch replay on hold.

## Historical 0.11.1 release candidate - 2026-12-29 UTC

**Hold before tagging.** [PR #347](https://github.com/skyRolly/Anamorph/pull/347)
integrated as `64f4a03a`. [Main Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/52580330431)
ended with 14 successes, one failure, four cancellations before runner
acquisition and three configured skips. Native Intel AppKit replay check
23 reopened [RISK-022](../docs/FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure).
Preserve this result. Resolve the failure and all unexecuted gates, check
the actual UTC tag date and obtain applicable 0.11.1 manual acceptance
before resuming. A successful PR run covers only its own execution.

The owner selected a separate unpublished patch Draft. Integrated main
[409bc3f8](https://github.com/skyRolly/Anamorph/commit/409bc3f875e44566dea666c1b947909c323a583f)
includes #342 and #343 (preset identity, safe names, initial title and
control names), #341 and #344 (installation, manual and release guidance)
and #346 (Windows installation checks). #345 was closed without merging.
Keep the existing crossover scale, icons, error text and intentional
same-name overwrite. Review overwrite confirmation before public evaluation.

| Gate | Required evidence |
|---|---|
| Source | The 0.11.0 JUCE 9.0.7 pin and overlays, shipping crossover selection, parameter IDs, state schema and latency remain unchanged. #284 re-clamps a retained cutoff on direct Mono Maker prepare under ADR-0009. The engine continues to apply its parameters. HD-15 and HD-37 still apply. |
| Compatibility and Level 5 | Use the [compatibility checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md) and [audition procedure](../docs/procedures/LEVEL5_AUDITION.md) on the candidate. Include prior sessions, rate changes, preset selection after rescan, failed Save, retry, overwrite, reopen, initial title and accessible names. Keep 0.11.0 attestations within their recorded scope. |
| Before tagging | Check the version, UTC date, release notes, human sign-off and full automated validation on the integrated release commit. Preserve actual failures under RISK-017, RISK-021 and RISK-022. Stop on recurrence and retain evidence from the failing process. |
| Draft | Push the annotated bare tag from validated main. Verify the release run's own eleven assets, checksums, manifest and notes. Keep both Drafts unpublished. Retain two private symbol copies and review macOS symbol coverage separately. |
| External distribution | Confirm the [licence and product terms](../docs/COMMERCIAL_STATUS.md), signing, notarization, clean install, both attribution files on every route, private support and privacy handling before any public evaluation. Separate owner authorization is required. |

## Verified 0.11.0 unpublished Draft

The versioned main `0b7ff30d`, annotated tag `0.11.0` and successful
tag-triggered [Release 49424368397](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/2)
identify the eleven verified assets in Draft 482511893. JUCE remains pinned
to 9.0.7 at `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. Development main
advanced to `1a991539` via #278, which updated the CodeQL and MSVC action pins.
See the [readiness record](RELEASE_READINESS_0.11.0.md) for owner attestation
scope, check chronology and the distinct tagged-source validation. RISK-021
and RISK-022 are still OPEN under their recorded owner dispositions. Public
publication awaits separate owner authorization.

## Post-tag release review - 2026-12-29 UTC

**Hold public distribution.** The 2026-12-14 owner attestations cover the
reviewed 0.11.0 scope. Keep the original tag and unpublished Draft intact.
[Development main](https://github.com/skyRolly/Anamorph/commit/0e581b0a4c9c72d894a8c1963a97dff083e74537)
has since incorporated the [Mono Maker prepare fix](https://github.com/skyRolly/Anamorph/pull/284)
and test and diagnostic work. The product still selects the production
crossover. HD-15 and HD-37 still apply. A later candidate needs its own
source and binary evidence, even when the About version matches.

| Decision or check | Evidence and next action |
|---|---|
| Candidate | Prefer a separate patch candidate if shipping post-tag corrections. Choose the included PRs before versioning. Never move the previous tag or substitute a development binary in its manifest. |
| Install and update | Verify the release manifest, checksums and loaded binary path. Test upgrades with both legacy and current scan paths. Check the x86 CPU and Linux library requirements, both macOS slices and install locations. Follow the [installation guide](../docs/user/INSTALLATION.md). |
| Presets and interface | If including preset and accessibility changes, verify list reordering and removal, failed Save and retry, explicit overwrite and reopen. Use a disposable preset folder. Check long names, warnings and control names with the host's assistive tools. Record shortcuts and focus after closing and reopening the editor. |
| Native and audio | Apply the [compatibility checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md) and [Level 5 procedure](../docs/procedures/LEVEL5_AUDITION.md) to the selected changes. Use the [host cases](RELEASE_0.11.0_OWNER_CHECKLIST.md) as a procedure. Keep actual PDC, callback deadlines, physical keyboard routing, graphics and listening results separate from automated checks. |
| CI and open risks | Inspect exact-source [Build and Validate](../.github/workflows/build.yml) jobs including native Intel, ARM64, Rosetta, both plug-in formats where applicable, native replay, analyzers and both sanitizer profiles. A skipped job gives no execution evidence. Preserve failure logs before triage. [RISK-017, RISK-021 and RISK-022](../docs/FUTURE_RISKS.md) have distinct signatures and reopen rules. The Intel AppKit check 23 record now includes nine observations through PR #337. A later pass cannot explain an earlier failure. |
| Release and sales | Apply the [release policy](../docs/policies/RELEASE_POLICY.md) and [release process](../docs/procedures/RELEASE_PROCESS.md) on the exact integrated candidate. Secure the applicable owner and legal decisions in [Commercial status](../docs/COMMERCIAL_STATUS.md) before distribution. Decide on code signing and notarization separately. Approval of a test build, a tag and public availability are separate decisions. |

Use the UTC date, source SHA, run and attempt, loaded binary SHA-256, OS and
CPU, format, host version, settings and observed result for new evidence.
Record unavailable cases explicitly. Do not infer a device or host from an
owner attestation.

### Crash-report handoff for the 0.11.0 Draft

The customer ZIP members and both installers match their staging inputs
from [Release 49424368397](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/2).
The following offline checks pair those images with the separate developer
archives. Protect the originals privately before their recorded GitHub
expiry on 2027-03-14 UTC. Keep debug files out of customer packages.

| Platform and archive ID | What the available evidence supports |
|---|---|
| Linux `16827335725` | Both build IDs, debug-link names and CRCs match. LLVM 19.1.7 resolves the entry addresses of processBlock, prepareToPlay and the two state callbacks to processor source lines in both formats. GNU addr2line 2.44 returned `ld-temp.o:?` at these entries. Cross-check the original address with LLVM before concluding a source line is absent. |
| Windows `16827224339` | Each image matches its own PDB GUID and age. Both images record the basename `Anamorph.pdb`. Keep the VST3 and Standalone files separate. Their processor and editor line tables carry the tagged source hashes with CRLF line endings. Actual crash resolution remains untested. |
| macOS `16828615471` | [Per-slice inspection](../scripts/audit_macos_symbols.py) against `16828057050` found six matching UUIDs. All three arm64 slices have no readable compile units or positive source rows. Both Intel plug-ins have 48 units each but show the Standalone wrapper and only partial lookup evidence. Intel Standalone demonstrates sampled locations only. |

Collect format, architecture, loaded image identity and a redacted crash
report. A matching UUID alone cannot establish file and line coverage.
Treat the arm64 limitation as a support risk. A comparison of private
per-link object paths would need a separate build review under
[ADR-0021](../docs/architecture/design-decisions/ADR-0021-build-hardening-strategy.md).
The archive inspection does not establish the cause or change a release gate.

## Historical 0.11.0 readiness boundary - 2026-12-14 UTC

The owner concluded active Rosetta Test 61 diagnosis while keeping the issue
OPEN. Main `98232689` failed Build 49167681691; four bounded Phase II DSP
executions did not reproduce it. [RISK-021](../docs/FUTURE_RISKS.md#risk-021---recurrent-rosetta-test-61-failure-cause-unresolved)
records the evidence and reopen triggers. The source version at that
checkpoint was 0.10.1. The subsequent 0.11.0 Draft is recorded above.

After separately authorized review and integration of preparation changes,
run one unchanged normal Build & Validate on the actual integrated candidate.
It must execute the DSP and State suites, including x86_64 Rosetta, and every
other mandatory release gate. Stop and retain evidence on any failure. A pass
is source-bound validation, not a causal fix or final risk acceptance. Native
host, Level-5, attribution and owner release decisions remain separate.
The existing 0.10.1 unpublished draft and historical approvals below retain
their own identities and scope.

## Historical 0.10.1 unpublished draft - 2026-11-07 UTC

The owner-merged [PR #229](https://github.com/skyRolly/Anamorph/pull/229) produced
release commit `8a0bdbc0e1beb48988fe73e0aca193c2d8d1d18c`, with the reviewed tree.
Annotated tag `0.10.1` is object `0c9340e48b1a9a05f1dcb12475aecec645b16849` and peels
to that commit. [Release workflow 42361592620](https://github.com/skyRolly/Anamorph/actions/runs/42361592620)
passed as a tag push (build number 8): 16 selected build jobs, metadata validation and
draft creation passed; merge-check and two optional macOS review jobs were skipped.
Final-main Build 42358123032, CodeQL 42358123009 and PREfast 42358123012 also passed.
The configured Valgrind gate disables leak detection; the code-scanning alert inventory
was inaccessible (HTTP 403), so neither is represented as a clean result outside its scope.

[Draft release 437502618](https://github.com/skyRolly/Anamorph/releases/tag/untagged-83cae18fbcf2649340f4)
is **unpublished** (`draft=true`, no publication timestamp). Its extracted notes match
the dated `0.10.1` Changelog section. All eleven downloaded assets match GitHub's
SHA-256 digests; the nine payload checksums and manifest agree. The three archives and
two installers match, byte for byte by payload, the corresponding validated artifacts
from this release run. Archive structure, executable modes, VST3/AU identities,
`0.10.1` versions, Windows installer version, macOS component IDs, and arm64/x86_64
bundle slices were inspected. The manual, support and required attribution assets match
the tagged source. The manifest identifies the source commit and workflow run; JUCE
`9.0.5` at `d60b7a78030661574a615b586d9325ba7a7fa7dd` is verified separately from
the tagged source and build logs, not stated as a dependency field in that manifest.
The five matching workflow staging artifact IDs are Linux `13569599378`, Windows
`13570343140`, macOS `13570691683`, Windows installer `13570725471`, and macOS
installer `13570477949`; each downloaded staging archive matched its GitHub digest.

| Release asset | Asset ID | Bytes | SHA-256 |
|---|---:|---:|---|
| `Anamorph-0.10.1-Linux.zip` | 720373559 | 5932953 | `0d740a6f5215c1f921af52de0415528b95ad5f35a2ea4f321ebeb3a6f50a8781` |
| `Anamorph-0.10.1-Windows.zip` | 720373567 | 7767653 | `c688a04304352fd817c9b25a5e5e04ece470f96482248f017fd160e37bca3442` |
| `Anamorph-0.10.1-macOS.zip` | 720373570 | 17043028 | `fd06dc02140482f39e5ed15316e5e14423539fe489a20c88ff3e179320dab17c` |
| `Anamorph-0.10.1-Windows-Installer.exe` | 720373565 | 7479979 | `519fffec239346a2f35b5254e3f980593dafaf9d65e60fc4a73eebf1eaf2af70` |
| `Anamorph-0.10.1-macOS.pkg` | 720373564 | 17067078 | `6481bf001675d1b97770257ad8092cb4ef1fcfbf4f45156b2907216e6d649390` |
| `Anamorph-0.10.1-UserManual.md` | 720373607 | 39261 | `074ff9c913aa1bfe12fa21e0e805ee044a6ff24d76781b060df34ac5e3de5610` |
| `Anamorph-0.10.1-NOTICE.txt` | 720373605 | 17369 | `932000fdf57cd77e0ff9c1d3de795f7102083f66153b3c1049f8923d4510db7d` |
| `Anamorph-0.10.1-THIRD_PARTY_LICENSES.md` | 720373609 | 19859 | `c2496c1dd901b665a30325ef639fc53b6af6184ca2406a84515847244f33621f` |
| `Anamorph-0.10.1-SUPPORT.md` | 720373619 | 8841 | `00ebf8f6ebc80888a999cee28b500f4f11d132b06b19a12fd3e3fa86cdd9dd92` |
| `SHA256SUMS.txt` | 720373627 | 862 | `caf110e54540695161467ea3362735072227b70522f18e0c014ecdce0549279b` |
| `RELEASE_MANIFEST.txt` | 720373629 | 1187 | `669a4c87913b3674a1d515c2e1f8f9aaa108f3ebfbcee93aafbf89b9c9f33e2b` |

Level-5 is **PASS — owner-attested**; completed roadmap work and all other applicable
manual validation are also owner-attested. ADR-0070 item 5 is owner-approved within
the measured Intel Mac/workload scope. Manual test dates, hosts, observations and tested
artifact identities remain **NOT RECORDED**. The existing 0.10.0 tag, draft and eleven
asset identities remain unchanged. Wider host/native coverage, signing/notarization and
commercial/legal decisions retain their separate dispositions; publication is not
authorized. The Windows installer has no embedded Authenticode signature and the macOS
package has no XAR signature record; the macOS bundles follow the existing ad-hoc,
non-notarized route. This post-tag record is not part of the tagged 0.10.1 source.

## Historical 0.10.1 reader-consumption verification register — 2026-11-07 UTC

Owner-merged PR #228 produced main `82a0a54867dc6c237d5d7de1dafeff347afff3b6` with
the reviewed tree. Its Build [42325517624](https://github.com/skyRolly/Anamorph/actions/runs/42325517624)
passed 16 selected jobs with three conditional skips; CodeQL 42325776630 and PREfast
42325776544 passed on that commit. Valgrind's configured gate disables leak checking.

Before tagging, a new evidence-verifier gap was reproduced: a reader can report accepted
windows while its checksum remains at the initial FNV value. A consistently repacked
archive with that altered raw control and a refreshed manifest passed the old verifier.
The supplied archive itself is unchanged and all 20 active/stalled reader checksums differ
from the initial value. This branch corrects the collector and verifier and adds direct
and repacked regression controls; see the [native record](NATIVE_VALIDATION_PACKAGE.md).
It does not alter shipping behavior or the owner's ADR-0070, Level-5 and completed-roadmap
acceptances. [PR #229](https://github.com/skyRolly/Anamorph/pull/229) requires separate
owner review and merge, followed by CI on the actual resulting main. Recheck the provisional
2026-11-07 Changelog date against the actual UTC tag date. No 0.10.1 tag or draft exists;
the 0.10.0 draft remains unchanged.

## Historical 0.10.1 UTC date-correction register — 2026-11-07 UTC

Owner-reviewed PR #227 head `4e98cd0ab8cca340dfb147f53478ec0020e08d0f` merged as
`31cec040a7daf2d637e3e2f9e1ba33ca29de6102`, with the same tree. It integrates the
corrected archive verifier, its four repacked negative controls, ADR-0070 item-5 owner
acceptance and completed applicable manual attestations. Its exact-head Build
42311608546, merge check 42311613211, CodeQL 42311613379, PREfast 42311613132 and
Dependency Review 42311613204 passed. Post-#225 main Build 42309303938, CodeQL
42309303932 and PREfast 42309303934 passed. Post-#227 main Build 42316248559 passed
16 selected jobs with three conditional skips; CodeQL 42316248679 and PREfast
42316248708 passed. Valgrind leak checking was disabled in the configured gate.

The previous 0.10.1 heading, 2026-11-06, was provisional; no tag was created that UTC
day. This branch proposes 2026-11-07 as the planned UTC tag date. Confirm it matches
the actual UTC date immediately before tagging; if the date changes, correct it through
a separately reviewed PR. This date-correction branch requires owner review/merge and
its own CI. Only #227 was authorized for merge; no new PR is authorized automatically.
No 0.10.1 tag or draft exists. The existing 0.10.0 tag, draft and eleven assets remain
unchanged. Owner-attested Level-5 and other applicable manual validations, completed
roadmap acceptance and ADR-0070 item 5 remain complete within their recorded scopes.

## Historical 0.10.1 owner-acceptance and release register — 2026-11-07 (Asia/Shanghai)

Owner-reviewed PR #225 head `a0a48290479cac99f74c6a1391990263c82dbf29` merged as
`1a4927636f7229ddb64748590f2bf295c6f865ec`. Its first parent is PR #226's merge
`13a0df9934dee4d8bfb951dd696c6f2144f9460f`; the measured #225 head differs from the
merge tree only in #226's CodeQL/MSVC action pins (4.39.1 → 4.39.2). The post-merge
Build 42309303938, CodeQL 42309303932 and PREfast 42309303934 require their own final
conclusions; do not equate earlier-head CI with them. PR #226's head CI passed; its
main Build 42307791341 was cancelled when main advanced. No new PR has merge authorization.

The owner explicitly attests **Level-5 PASS**, completion of all other applicable
manual validations, and human acceptance of completed roadmap work. Individual host
observations, manual dates and tested artifact identity are **NOT RECORDED**.
The owner also explicitly **approves ADR-0070 item 5**, accepting the measured cost on
the supplied physical Intel Mac and specified workloads. Archive integrity, independently
recomputed metrics and remaining measurement boundaries are in the [native evidence](NATIVE_VALIDATION_PACKAGE.md).
The historical raw worksheet's null fields are not altered. The acceptance does not
claim measurements on untested hardware or actual GUI/FFT/DAW processing.

| Release item | Current disposition |
|---|---|
| NR-006 / ADR-0070 item 5 | **APPROVED — owner-accepted measured native cost.** Integrated engineering and Level-5/manual acceptance retained; technical coverage limitations are documented, not treated as another request for that decision. |
| NR-004/005/007/008/009/013; KI-008/018/019/020 and Level Match | Existing bounded, trigger-dependent or external dispositions remain; no new reproducible release defect is established. |
| NR-010/014 and NR-003/015 | Owner confirms applicable manual validation is complete; unrecorded individual host/accessibility results and unmeasured broader hardware/cost cases are not fabricated. |
| NR-018/019 | Commercial/legal and signing/provisioning decisions remain applicable to their distribution routes; they do not themselves prevent an authorized unpublished draft. |
| NR-021 | Version 0.10.1 is integrated. This evidence/acceptance update requires its own owner review and merge; final-main CI, the actual UTC tag date and tag-triggered Release remain to be verified. |

The `0.10.1` Changelog heading dated 2026-11-06 is provisional. Confirm it matches the
actual UTC tag date; if not, correct it through a separately reviewed PR before tagging.
No 0.10.1 tag or draft has been created. Existing 0.10.0 tag/draft/11 assets remain
unchanged. The [compatibility record](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md)
distinguishes human acceptance from automated source and artifact checks.


## Historical 0.10.1 release-preparation register — 2026-11-06 UTC

Remote main at investigation: `55bdbdea090152f635d442916f4f0547e4626600` (PR #224).
The owner selects **0.10.1**, retains the existing 0.10.0 tag/draft unchanged, and authorizes
an independent draft after the mandatory PR and release gates. The present branch prepares
that version; it is not release source until reviewed and merged. No PR merge or auto-merge
is authorized. The dated Changelog heading is a **provisional planned UTC tag date**:
confirm it is the actual tag date before tagging and update through review if it changes.

**Human evidence:** Level-5 **PASS — owner-attested**; all work items already completed in
this roadmap have completed applicable human review and acceptance, **owner-attested**.
The attestation is for completed development work in its actual scope; exact test dates,
hardware, DAW versions, artifacts and measurements are **NOT RECORDED**. It is not an agent
execution or a claim that deferred work was completed. See [Level-5](../docs/procedures/LEVEL5_AUDITION.md)
and the [candidate checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md).
Accepted ADR-0070/0071/0072, integrated ScopeBuffer, State/fuzz isolation, Undo, transport,
restore, callback and B2 work retain their completed engineering and owner-accepted scopes.
NR-026/KI-035 is resolved within the surviving-processor component contract only.

| Candidate | Disposition for an unpublished 0.10.1 draft |
|---|---|
| NR-004/005/007 | Defer under the existing recurrence/supported-host triggers. Historical Intel AU abort, lock witness and Rosetta diagnostics do not establish a present supported-host defect or failing baseline gate. Do not weaken tests or speculate about ownership. |
| NR-008/009 | Retain the bounded parser and multiband models under Accepted ADRs; changes need a specific compatibility/threading decision and Architecture Review. |
| NR-013/KI-009 | Blocked on the pinned REAPER/OS reproducer; no evidenced bounded fix. |
| NR-006 | Integrated engineering and human Level-5 acceptance retained. **ADR-0070 acceptance condition 5 remains open:** representative native performance measurements and owner cost acceptance were deferred, not supplied by the completed-work attestation. This is a pre-tag architecture condition, not a request to repeat Level-5. |
| NR-010/014, NR-003/015 | Broader representative budget, assistive/visual and named-host/install coverage remain deferred or unverified, except for the completed work expressly accepted above. No unsupported cases are marked passed. |
| KI-008/018/019/020; Level Match finite burst | Retain documented external/interaction limitations and the existing ADR-0007 measurement behavior; no newly evidenced mandatory correction. |
| NR-018/019 | Legal/commercial decisions and signing/notarization provisioning remain open for their respective distribution routes. They do not prevent creating the authorized unpublished draft; no commercial entitlement or signature is inferred. |
| NR-021 | 0.10.1 source and independent identity are selected. Release preparation, exact final-source CI, ADR-0070 condition 5, owner PR merge and tag-triggered validation remain open. |

No new production engineering fix has been established by this review. Baseline Build
[42283851839](https://github.com/skyRolly/Anamorph/actions/runs/42283851839) passed 16
selected jobs; merge-check and two optional macOS review jobs were skipped. This is baseline
CI, not release-PR or tag-triggered evidence. The historical Valgrind configuration disables
leak checking; successful analysis does not establish an empty inaccessible alert inventory.
The 0.10.0 tag object `1190e455c7c3a1b97bd4262360fdbeb8cea3c5b0`, its source
`4c136881f245470577d66a7603f15b177ddcf3dc` and unpublished draft `429760301` with eleven
assets were verified unchanged. No 0.10.1 tag or release existed at inspection.

### 0.10.1 release gate and packaging evidence

| RELEASE_POLICY precondition | Current assessment |
|---|---|
| 1 Tests green | Baseline Build 42283851839 passed its selected matrix on `55bdbdea`. Exact release-PR head and post-merge main tests/pluginval remain required; the old local cache resolves JUCE 9.0.4 and is not candidate evidence. |
| 2 Compatibility checklist | Candidate evaluation is recorded in `RELEASE_COMPATIBILITY_CHECKLIST.md`; final-source CI and release-tree completion remain open. Pre-0.9.1 `Anmf` to `RTec` identity break and documented re-insertion/preset recovery remain unchanged (ADR-0023/KI-016). |
| 3 Version | Prepared as 0.10.1 in CMake; pending merge. |
| 4 Changelog | Release entry and 0.10.0 comparison link prepared; date provisional pending actual tag day. |
| 5 Architecture | ADR-0070/0071/0072 accepted and their completed work owner-accepted. ADR-0070 §Acceptance and rollback item 5 still requires representative native performance measurements and owner cost acceptance; the owner explicitly left deferred work outside the completed-work attestation. |
| 6 Documentation | Candidate records updated on this branch; final documentation/citation checks and owner review remain required. |
| 7 Manual audition | **PASS — owner-attested Level-5** for the accepted completed baseline. Exact tested artifact/environment is NOT RECORDED. Not an agent-performed test. |

`CMakeLists.txt` supplies `PROJECT_VERSION` to JUCE and the About display; the Windows
installer and macOS package scripts receive the CMake version from `build.yml`. Build number
remains CI's run number. `RTec`/`Anmr`, `tech.rolly.anamorph`, Windows AppId
`D1E3D8F8-C9CE-415C-AC73-A6AA842987BD`, macOS component receipt identifiers and VST3/AU/
Standalone format selection are unchanged against 0.10.0. This source inspection does not
certify yet-unbuilt 0.10.1 binaries or installer metadata.

`release.yml` uses `validate → build → draft-release`, requires an annotated bare tag and
matching CMake/dated Changelog, and reuses the full build gates. It restores and checks Unix
executable bits, stages the two installers without repacking, extracts the version section,
and creates a draft with Linux/Windows/macOS ZIPs, Windows installer, macOS package, manual,
NOTICE, THIRD_PARTY_LICENSES, SUPPORT, SHA256SUMS and manifest (eleven assets). Debug symbols
remain separate CI artifacts. No 0.10.1 assets or tag-triggered workflow exist yet.

NOTICE and THIRD_PARTY_LICENSES identify JUCE 9.0.5. ADR-0071 and
`JUCE905_UPGRADE_REVIEW.md` record the 47-file licence-text comparison and compiled-object
inventory; MP3/Opus/WebP remain disabled. These source and prior-build findings do not
constitute a new final-artifact audit or a commercial licence grant. The workflow attaches
both required notice assets. Existing CI uses ad-hoc macOS signatures without notarization;
Windows installers are not Authenticode signed. Signing, legal entitlement and public
distribution decisions remain separate from the authorized unpublished draft.

Next: validate the review branch and obtain independent owner review/merge. Before any tag,
verify actual main, date, exact-source gates, ADR-0070's outstanding cost condition and absence
of conflicting release identities. Do not tag or create a draft from this branch.


## Historical execution register — 2026-11-07 (Asia/Shanghai)

This opening register alone owns current execution status. Dated checkpoints below
retain their original source/result identities and historical approval/PR states.
The stable NR work-item index and detailed NR-026 disposition refer to this register.

Current main is `395e06d3cf9c19b3f59b64c026c83f2baf55a0d0`, with tree
`2d3887df75a0298896d1577e9e5c23d7c355a85e`. The owner separately authorized #223
and #219 after human review. #223 merged first; #219 then merged the new main into
its existing branch. The synchronization tree and final main tree both equal the
reviewed #219 tree. No newly created PR is authorized to merge or auto-merge.

| Work item | Actual integration state | Evidence and remaining boundary |
|---|---|---|
| ADR-0072 / B2 | Accepted architecture and owner-reviewed #222 head `5888bb6578aa2ead92cc8b862da6a2349190a407` integrated at `2b256e90adab35077fa5906419743ee6a69c606e`. Official JUCE 9.0.5 is unchanged. | Reviewed-head Build 42201478195, merge 42201486922, CodeQL 42201487056, MSVC 42201486907 and Dependency Review 42201486953 passed. Post-#222 main Build 42218768056, CodeQL 42218768047 and MSVC 42218768022 also passed. |
| NR-026 / KI-035 | Resolved within the verified surviving-processor component scope on integrated main. Both previously confirmed standalone and held-Wheel lifetime failures are corrected. | A fresh actual-main build passes 945 DSP / 2,443 focused checks, all 166 lifecycle observations, exact host-route gestures, real Undo/Redo and reopening. [New execution record](engineering-review/post-b2-integration.json); immutable original/B1 failures are retained. Native DAW behavior and simultaneous processor destruction remain unmeasured, separate boundaries. |
| #223 documentation and evidence | Reviewed head `fbca30d2639d24925e81febac06d319ad30b9a24` merged as `a0b9d4bb9b1b1615ec8aec9cdbcf41318a596b24`, with its reviewed tree. | Preserves scoped KI-035 closure, Accepted ADR-0025/0072 and the source-bound [post-B2 record](engineering-review/post-b2-integration.json). Reviewed-head Build 42226952744, merge 42226962237, CodeQL 42226962154, PREfast 42226962327 and Dependency Review 42226962372 passed. |
| #220 fuzz isolation | Reviewed head `03e6e1f627099046f67cae65abfeaa35338f1c59` merged into the #219 parent as `de66265e31fdfcb10b77cc6fc1aada9033849d5f`; that commit is now in main ancestry through #219. | Per-input profiles, actual READY/CLEAN accounting, processor-before-cleanup ordering and classified fail-closed refusal are retained. #220 was not reopened or merged separately into main. |
| #219 combined isolation | Reviewed head `7490b296d9b77de3e3a53780fd40c2875e0c9945` synchronized with #223 as `dabe1c329087df37ca3b6d586cfcc55ca77c7f1c`, with no tree change; merged as `395e06d3cf9c19b3f59b64c026c83f2baf55a0d0`. | Exact synchronized-head Build 42244850092 passed 16 selected jobs with three conditional skips; merge check 42244859399, CodeQL 42244859267, PREfast 42244859273 and Dependency Review 42244859248 passed. The final tree equals the reviewed tree. |
| Combined main CI | Build [42251214855](https://github.com/skyRolly/Anamorph/actions/runs/42251214855), CodeQL [42251214698](https://github.com/skyRolly/Anamorph/actions/runs/42251214698), and PREfast [42251214765](https://github.com/skyRolly/Anamorph/actions/runs/42251214765) ran on exact main `395e06d3`. | **Passed:** Build completed 16 selected jobs with three conditional skips; CodeQL and PREfast passed. For #223 main `a0b9d4bb`, Build 42244646995 attempt 1 failed after 14 selected jobs passed because two macOS jobs never acquired a hosted runner; attempt 2 was cancelled when main advanced. CodeQL 42244646991 and PREfast 42244647088 passed. |

State isolation retains real same-processor A→B→C→B preset loads and the omitted-return
control, actual JUCE/Windows shell-folder path witnesses, separated temporary files,
EOF/ownership/concurrency controls and fail-closed symlink/reparse refusal. Fuzz
isolation retains actual numbered callbacks, checked per-input cleanup, classified
abort controls and its distinct JUCE teardown model. No fixture or detector is relaxed.
The snapshot controller refuses linked/reparse protected profiles rather than
following them. Snapshot equality does not prove the absence of reads, transient
writes, access-time changes or hostile filesystem races.

An isolated Linux GCC 14.2 run on final main `395e06d3` passes 945 DSP / 16,074
State checks, the State isolation controls and 166 B2 observation rows. Its binaries were
built at synchronized head `dabe1c32`, whose tree equals final main, and reused after
checkout of the merged commit. DSP binary SHA-256 is
`90e20e693e57d62b7bb66f9215e688da8f836d11a659d2243fb12d3d7fdbe933`;
State binary SHA-256 is `1f40cbef74adad546757e407a9e6f3e89131735f570af9fb8d3c1a7e31f73ea9`.
The raw stream is retained only in the local workspace; its SHA-256 is
`d5e97246761328f1fcc580a3c32256aee84beccb2131e4414ddba1ab5d4e208c`;
it is local evidence, not a substitute for the separately identified main CI.

The merged-main sanitizer job passed ASan/UBSan and Valgrind for both suites.
The existing Valgrind gate disables leak checking and relaxes the denormal
assertion under emulation; native lanes retain it. Valgrind disables the allocation
guard, and Windows/macOS do not compile its raw-malloc half; the separate
RealtimeSanitizer lane covers exercised paths below its annotated engine entry.
The reporting-only cross-slice
comparison observed 32/32 differing scenarios with default flags and 24/32
with contraction disabled; cross-architecture bit identity is not its contract.
Current code-scanning alert state and a sampled raw artifact download returned
HTTP 403, so successful analysis jobs do not establish an empty diagnostic inventory.

NR-006/010/014, NR-013 and broader native host/install acceptance remain deferred.
Version 0.10.0, official JUCE pin, protected tag, unpublished draft and eleven assets
are unchanged. Development integration is not release, commercial, legal or signing
authorization. This status reconciliation and any later PR require separate review;
new production investigations require fresh evidence.

### Next-work dispositions

| Candidate | Evidence, governing contract and disposition |
|---|---|
| Combined-source regression | The isolated Linux run on final main `395e06d3`, using binaries built from identical tree `2d3887df75a0298896d1577e9e5c23d7c355a85e`, passes 945 DSP / 16,074 State checks, the filesystem controls and 166 B2 observations. The synchronized-head platform and sanitizer gates passed; track the separate main run above and investigate a reproducible failure before proposing a focused correction. No new regression is established by the local run. |
| NR-026 / KI-035 | The Accepted ADR-0072 and #222 evidence close the confirmed component defects within the surviving-processor contract. Preserve the correction and the original/B1 witnesses; native DAW behavior and simultaneous processor destruction are unmeasured, not additional closed cases. |
| NR-013 / KI-009 | A host-specific focus failure is reported but its pinned REAPER/OS reproduction is unavailable. Defer the correction until that reproducer exists; changing focus speculatively would not validate the reported behavior. |
| NR-004/005/007 | The intermittent Intel AU abort, restore/listener lock witness and Rosetta diagnostics remain distinct. Preserve their recurrence or supported-host triggers; neither a blanket retry nor a threading change is justified by the present evidence. |
| KI-008/018/019/020; Level Match finite burst | Documented external/interaction limitations and the finite-burst measurement remain. Preserve the existing contracts or seek an owner/architecture decision on a specific changed contract; no in-scope correction is established here. |
| NR-008/009 | Parser acceptance and multiband snapshot changes affect compatibility or threading. Preserve the bounded current models pending a specific owner decision and required Architecture Review. |
| NR-006/010/014, NR-003/015 | Representative performance, visual/accessibility and broader host/install acceptance are deferred by the owner or need a selected scope and suitable machine. Keep their unexecuted results unverified. |
| NR-018/019/021 | Distribution/legal terms, signing provisioning and candidate identity require owner decisions. Hold the existing draft and use the [candidate decision package](RELEASE_READINESS_0.10.0.md); no release operation follows. |

The completed bounded NR-011/012/017 work and integrated callback/restore fixes do
not justify repeating their investigations without new evidence. Beyond the focused
status reconciliation, no independently executable correctness fix has been selected
from this register.

## Historical B2 implementation and isolation review — 2026-11-06 (Asia/Shanghai)

Current main is `b9f94d83bb7ed3fde97240ca0868ed7ac1d97512`, the authorized #221
merge of reviewed head `89af3c19`. Reviewed-head Build 42140914740 passed 16 selected
jobs with three intentional skips (including completed macOS/sanitizers); merge
check 42140922089 and Dependency Review 42140921925 passed. Post-merge main Build
42152331590 passed. Merge tree equals the reviewed tree; shipping inputs, approved
JUCE 9.0.5 and historical NR-026/B1 evidence were unchanged by that integration.

The owner explicitly approves ADR-0072 B2 in this assignment. The Accepted decision
record accompanies the separate production implementation; it is not a CI-derived
approval or invented GitHub review. No further architecture approval is needed
for this conforming scope. Actual implementation review/merge authorization and
all native/release acceptance remain separate.

| Work item | Current implementation / evidence | Integration boundary |
|---|---|---|
| NR-026 / KI-035 B2 | [Implementation PR #222](https://github.com/skyRolly/Anamorph/pull/222), code `f9d8cbd3`: stable focused binding/event record, exact-once gestures, processor endpoints/Undo, synchronous mouse/text staging, early detachment and post-write weak-handle anchor banking. Local 945 DSP / 16,074 State / 2,443 focused checks pass; partial GUI-module ASan passes 2,115 assertions. Seven copied-source controls detect missing/duplicate End, lost endpoint, wrong Redo, record reuse failure, lost bank completion and missing press staging. [Separate evidence](engineering-review/nr026-b2/README.md). | Independent branch based on this main, open/unmerged, auto-merge off. Consult #222's actual final-head check rollup; human implementation review/merge authorization remain separate. Main is still affected. No Option C risk acceptance. |
| #219 State isolation | Head `e28d03281cab0f5d4eb231abe28b9dae2f15cc0d`, includes main #221 without history rewriting. Protected redirects in root/ancestors/descendants are explicitly refused; no arbitrary target traversal. Original unchanged-link/changed-target miss and corrected refusal retained. Full local 945/13,959 plus isolation controls pass. Exact-head Build 42154388149, merge check 42154394743, CodeQL 42154394893, MSVC 42154394794 and Dependency Review 42154394791 pass. | Open/unmerged, auto-merge off. Linked production profiles are unsupported by the nonshipping snapshot controller; this does not change product symlink behavior. |
| #220 fuzz isolation | Stacked on #219; current head `03e6e1f627099046f67cae65abfeaa35338f1c59`. Actual READY/CLEAN callback IDs replace the exact `-runs=2` assumption. Local direct driver verifies five calls/process. Exact-head Build 42162158196 passes real Clang/libFuzzer/ASan/UBSan controls (eight actual calls/process) and 6,923 inputs / 91 seconds, peak 435 MB. Merge check 42162164219, CodeQL 42162160794 and MSVC 42162165418 pass. Cleanup abort remains fail-closed with explicit harness classification and replacement preservation. | Open/unmerged, auto-merge off. No prior-head result substitutes for this head. Main-targeted Dependency Review is unavailable for this stacked base. |

B2 staging exposed an anchor-parity regression before review: reentrant host
feedback delivered Width 0.8 but the first candidate resumed at 0.53. Guarded
post-write completion now continues at 0.8 while Undo/Redo preserves the owned
0.5/0.53 endpoints. Original, initial-candidate and corrected observations have
separate source/binary/output identities. Normal direct recursive attachment
writes remain synchronous; State111/112 and State86/88 pass. No second coalescer,
new thread, audio work, dependency patch or unrelated attachment rewrite is added.

Initial local ENOSPC interrupted a mutant and preset I/O checks; an uninitialized
synthetic Wheel fixture also failed repeated-scroll assertions. Those runs are
retained as troubleshooting, not final acceptance. Fields were initialized and
compilation serialized with bounded cache/task-owned temporary storage. Final
full State and all seven controls pass their expected classifications; no failure
was suppressed. A clean ASan exit alone cannot pass the gesture/history oracle.

Implementation CI checkpoint `c0a2796c` completes successfully: Build 42167007315
(16 selected jobs / three intentional skips), merge check 42167014032, CodeQL
42167013815, MSVC/PREfast 42167013716 and Dependency Review 42167013723. Linux
passes 945 DSP / 16,074 State; Windows 941 / 15,909; macOS arm64, Rosetta and native
Intel 941 / 15,919 each. Full ASan/UBSan and Valgrind execute the lifecycle matrix;
both State runs pass 16,074 checks, with zero Valgrind errors (leak checking remains
disabled). Configured TSan/realtime, LTO, fuzz and pluginval lanes pass. Static
artifacts retain 64 dependency CodeQL observations, zero Actions observations and
15 PREfast observations; no affected production-file primary location is reported.
The first push's citation-base failure remains historical; no exemption was added.
The final documentation head requires its own check rollup in #222.

Next execution is independent human implementation review of #222, preserving
the final-head gates for any subsequent correction. Only #221 was authorized to
merge. NR-026 is not resolved on main until a verified correction is integrated.
NR-006/010/014, NR-013, broader host/installation and native DAW incidence remain
deferred or unmeasured in their recorded scopes. No new hardware/DAW request.
Version 0.10.0 and protected tag/draft/eleven assets remain untouched; no release,
commercial, signing, legal or distribution authorization follows.


## Historical owner-approved B2 implementation — 2026-11-06 (Asia/Shanghai)

PR #221 reviewed head `89af3c19` merged at `b9f94d83bb7ed3fde97240ca0868ed7ac1d97512`.
Build 42140914740 completed with 16 selected jobs successful and three intentional
skips, including successful macOS and sanitizers; merge check 42140922089 and
Dependency Review 42140921925 succeeded. Shipping source, approved JUCE pin and
historical NR-026 evidence are unchanged by that integration.

The owner explicitly records completed human Architecture Review and approves
ADR-0072 B2. The ADR/index acceptance records that instruction, not a GitHub approval
state. B2 implementation is authorized on a separate branch based on this main;
production acceptance, integration and release remain outstanding. NR-026/KI-035
stays unresolved until verified correction is integrated. B1 remains rejected.

#219 symlink-target snapshot coverage and #220 callback-count/cleanup-abort reviews
are being addressed on the existing unmerged stack. Only #221 is authorized to
merge. All other PRs retain auto-merge off. Prior execution snapshots below remain
history; no old CI pass establishes correctness of a changed head.


## Historical fuzz review correction — 2026-11-06 (Asia/Shanghai)

#220 remains stacked on corrected #219, which includes integrated #221 main at
`b9f94d83`; histories and original evidence are preserved without force pushing.
The callback oracle now consumes actual READY/CLEAN sequence IDs, verifying every
callback until exit with a minimum of two, independent of exact libFuzzer budget
semantics. Protocol corruption controls precede actual process controls.

Cleanup refusal remains fail-closed abort, classified `FUZZ_HARNESS_FAILURE=cleanup`.
A restore input cannot legitimately replace the owned root/marker; environmental
IO/ownership failure must fail the campaign and preserve replacement data, without
being automatically labeled product memory corruption. The replacement control
requires that abort marker and no additional ASan corruption report. Existing
corpus, fixed-seed campaign, detector options and JUCE teardown model are preserved.
Current source/control changes require their own final-head execution; earlier
6,918-input evidence below remains historical. This PR is not authorized to merge.


## Historical State isolation review continuation — 2026-11-06 (Asia/Shanghai)

#221 is merged at `b9f94d83`; its reviewed-head Build 42140914740 completed
successfully, including macOS and sanitizer lanes (16 successful jobs, three
intentional skips). This main was merged into #219 without rewriting history.
The owner's current assignment approves ADR-0072 B2 architecture and separate
implementation work; that does not integrate a product correction or authorize
merging #219/#220. Historical B1 and NR-026 evidence is retained.

Confirmed snapshot gap: unchanged symbolic-link metadata could miss target content
changes. The controller now refuses protected redirects at the root, in ancestors
or descendants; it does not traverse arbitrary targets. Disposable controls cover
regular mutation, unchanged/modified/changed/broken/outside-boundary redirects.
The original function misses the controlled linked-target mutation and fails the
new controls. `state-isolation-symlink-review.json` records actual Linux evidence;
Windows junction/macOS and full final-head results require this branch's CI.
All earlier #219 results below describe their named historical heads.


## Historical execution register before owner approval — 2026-11-06 UTC

`main` refreshed read-only: `c2f8f19b87daae709c015a062a8b771f049da012`, owner-merged
#218. Historical NR-026 source ledgers remain byte-for-byte intact. This is the
pre-approval snapshot; the opening execution register owns current status.

| Work item | Current review state | Actual evidence / remaining boundary |
|---|---|---|
| #219 State filesystem isolation | Open, unmerged; head `b2e36abf423813adb1db126192b7690354f99863`; main merged into existing branch without history rewriting; auto-merge off | A: EOF failure/cleanup documented; B: same-processor A→B→C→B plus omitted-return failure; C: actual JUCE path witness, independent Windows CSIDL_APPDATA, protected snapshot and overlap/override-bypass rejection. Final-head Build 42117181553 and merge check 42117188690 pass; CodeQL 42117188656, MSVC 42117188626 and Dependency Review 42117188774 pass. |
| #220 fuzz filesystem isolation | Separate open review PR, based on unmerged #219; head `046569242ed7b570c0b45636a663260cab2f3a6d`; auto-merge off | Per-input profile, processor destruction then checked cleanup, original JUCE shutdown avoidance retained. Build 42118522365, merge check 42118625016, CodeQL 42132849955 and MSVC/PREfast 42132855537 pass at this head. Actual Clang/libFuzzer/ASan/UBSan lifecycle controls pass; fixed-seed campaign executes 6,918 inputs / 91 seconds, 76/sec, peak RSS 436 MB. Dependency Review does not trigger for this stacked base (main-only event), and cannot be manually dispatched. |
| NR-026 / KI-035 / ADR-0072 | Unfixed in production. Preferred B direction authorized; B1 rejected, B2 proposed/unimplemented, human review pending | [Concrete package](NR026_OPTION_B_REVIEW.md): exact B1 overlay, 49-case host-observer matrix (31 pass, 12 ASan failure, six contract failure including omit-End), separate source/build/result identities and B2 stable gesture-owner proposal. D remains production disposition; ADR stays Proposed. No Option C risk acceptance. |
| #221 NR-026 architecture review | Open, unmerged; based on current main | Separate review-only ADR-0072, B1 evidence and B2 design package. No shipping Wheel change or JUCE pin change. Consult the PR check rollup for its final pushed head; the human architecture decision remains pending. |

#219 actual full controls run on Linux (945 DSP / 13,959 State), Windows (941 /
13,794), native Intel macOS (941 / 13,804), arm64 macOS and x86-64 Rosetta (941 /
13,804 each). Windows witnesses `C:\Users\runneradmin\AppData\Roaming` and its
production `RollyTech/Anamorph/Presets` child, independently compared with the shell
API; no actual-preset sentinel is written. Protected snapshot equality checks
persistent changes, not transient writes/reads/atime or hostile races. Native CI
passes do not establish arbitrary user-profile layouts; unreadable/unsupported
protected entries refuse the controller. macOS deployment target stays 10.13.

#219 ASan/UBSan, TSan, realtime, LTO, fuzz, pluginval, source and documentation
lanes pass in configured scopes. Valgrind reports zero errors for both suites,
with leak checking disabled (934 DSP / 13,959 State in that lane). Build selects
16 successful jobs and three intentional conditional/routing skips. No prior-head
pass is substituted. Local GCC14 run also completes 945/13,959 with the corrected
controls; State binary SHA-256 `4bee71166c9f809e930153646e49c2a1825257f8b907f6959bafd9cac72e61da`.
Branch-protection settings are inaccessible (403), not inferred from check status.

Independent engineering found an oracle hazard: parameter-listener removal during
JUCE's backwards array dispatch can repeat the test observer. B1 retains its
initial evidence and uses the surviving host-route observer for final gesture
counts. Missing held End/Undo remains a real rejection under that oracle. Press
begin/end teardown also reaches unguarded framework continuations in B1's unchanged
mouse paths. These inform B2's review boundary, not a new broad GUI rewrite.

Next independent tasks: owner review of B2's stable
record/binding/synchronous staging boundary, then a separate exact implementation
and complete parity matrix if approved. No additional unsupported production
finding is manufactured. Deferred NR-006 representative performance/visual,
NR-010 physical budgets, NR-014 native usability, NR-013 pinned REAPER/OS and
host/installation matrices remain deferred. No repeat hardware/DAW request.

Read-only release refresh: version 0.10.0; annotated tag object
`1190e455c7c3a1b97bd4262360fdbeb8cea3c5b0`, source
`4c136881f245470577d66a7603f15b177ddcf3dc`, unpublished draft `429760301` and
its eleven original asset IDs/sizes remain unchanged. Old draft predates current
corrections. No release/signing/legal/commercial/distribution authorization.

## Historical continuation — PR #219 review corrections (2026-11-05 UTC)

## Separate fuzz isolation candidate — 2026-11-05 UTC

Based on corrected PR #219 `b2e36abf`, as a separately reviewable dependent branch.
The earlier one-input Linux trace established enumeration only, not preset writes,
damage or an actual libFuzzer/sanitizer result. Source confirms refresh at each
processor constructor, making caller-specific preset enumeration a reproducibility
dependency. Selected candidate: per-input disposable storage, with processor
destruction then checked filesystem cleanup before callback return. Reuse the
nonshipping seam/ownership checks without reusing State's process-level JUCE
teardown. The existing intentionally leaked JUCE initialiser stays unchanged.

Alternatives: process-lifetime profile with exit cleanup risks exit-handler order;
controller-only cleanup does not protect direct fuzz launches; preserving current
enumeration retains caller-state dependence. Per-input storage has added IO cost,
to be measured from actual campaign statistics rather than hidden by a larger budget.
Dedicated actual-entry lifecycle controls cover repeat/concurrency/exit, EOF,
replacement refusal, forced kill, setup failure and override bypass. Fresh native
entry and CI libFuzzer/sanitizer results are required; no cross-platform fuzz or
user-data damage claim is made. This candidate stays separate from Wheel design.

## Historical continuation — PR #219 review corrections (2026-11-05 UTC)

Remote `main` is `c2f8f19b87daae709c015a062a8b771f049da012`, the owner-merged
PR #218. Its historical NR-026 files and source hashes are preserved unchanged.
PR #219 started at `10146f35ddc954c9a3468e6540f6a4de6bc78e66`; main was merged
into its existing branch without rewriting history. Earlier snapshots below keep
their dated scopes. PR #219 stays open/unmerged, auto-merge disabled.

The supplied review findings A–C are corrected in this branch: inventory the
existing EOF failure/cleanup control; exercise normalized Width
0.13→0.73→0.41→0.73 on one processor via two real preset loads and require an
omitted-return-load control to fail before readiness; witness actual production
JUCE paths, independently compare Windows CSIDL_APPDATA, and compare a read-only
protected-tree snapshot before/after controls. No sentinel is written to that
production tree. Effective fixture preset/temp paths and separate temporary-file
creation are checked. Overlap and override-bypass controls reject setup before
processor construction. Snapshot equality cannot prove absence of transient
writes or reads; unreadable/unsupported protected entries fail closed.

Documentation/citation and source-check validation is local; full Linux execution
and corrected-head cross-platform/sanitizer/analysis CI must be recorded against
the pushed head in PR #219. Earlier-head CI does not satisfy this requirement.
The integration cannot read branch-protection configuration (HTTP 403), so no
claim about inaccessible required-check settings is made.

The owner now prefers ADR-0072 Option B and supplies an explicit surviving-processor
gesture/Undo contract for bounded design and nonshipping validation. This is
direction authorization, not final architecture acceptance. ADR-0072 stays Proposed;
production NR-026/KI-035 remains unresolved. A separate review package follows
the State corrections, then a separate fuzz-isolation disposition/PR as warranted.
No new Wheel architecture, dependency modification, version/release operation or
deferred native work is approved here. NR-006/010/014, NR-013 and host/installation
acceptance remain pending in their recorded scopes.

**Integration — 2026-11-04:** owner-authorized [PR #213](https://github.com/skyRolly/Anamorph/pull/213) merged as `18a51df773d8701004fe86e85df820fdf6949f2d`; its tree equals approved head `520537e849b3f42a4300d55acc652a354d360025`. ADR-0071 remains **Accepted**. `main` pins JUCE **9.0.5** at `d60b7a78030661574a615b586d9325ba7a7fa7dd`. Level-5 listening and native/manual acceptance are **PASS — owner-attested**; execution date, exact payload and environment were not supplied. No new release is authorized.

See [upgrade worklog](JUCE905_UPGRADE_REVIEW.md) for source-bound validation and actual post-merge CI. Prior roadmap entries below are dated snapshots.

## #216 / #217 integration and follow-up — 2026-11-05 UTC

Owner-authorized PR #216 merged as `f15236d5598efb5346a962643fecd1aca778a38a`;
PR #217 followed as `09cf18876d6ad09dabf9878fc0c719d0c49f10c7`. Both reviewed
heads are merge parents in the ancestry and the combined tree equals the
independently computed merge tree. No conflict resolution was needed. Current
main is `09cf18876d6ad09dabf9878fc0c719d0c49f10c7`, with JUCE 9.0.5 pinned at
`d60b7a78030661574a615b586d9325ba7a7fa7dd` and product version 0.10.0.
[Combined-main Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/42044417919),
[CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/42044417652), and
[MSVC analysis](https://github.com/skyRolly/Anamorph/actions/runs/42044417697)
completed successfully on `09cf1887`. Build selected 16 successful jobs; its
merge-check and two optional macOS review jobs were intentionally skipped. Linux
ran 945 DSP and 13,959 State checks, and strictness-10 VST3 pluginval passed
deterministic and randomise modes three times each. The sanitizer lane also ran
both suites under Valgrind with zero reported errors (leak checking disabled).
The #216 merge's superseded Build run 42044253482 was cancelled by the next push.

The [NR-026 runner](engineering-review/nr026-repro/README.md#source-bound-execution-after-integration)
rejects combined main: its exact-byte product guard sees the #217 comment change
in `src/PresetManager.h`. The #216 merge retains both the runner and the original
guarded inputs and is the documented detached-worktree baseline. Its retained
observations still verify; no current-tree observation or binary identity is
claimed. The comment change does not authorize rewriting the historical source.
An independent archival rerun on that worktree passed nine isolation controls
and 13,959 State checks, then reproduced both live controls and both expected
ASan teardown observations. Its [separate manifest and streams](engineering-review/nr026-repro/observed-archival-rerun-2026-11-05/manifest.json)
retain checkout, product, dependency, toolchain and command identities; the
previous observations are unchanged. This is not a combined-main execution.

NR-026/KI-035 remains unresolved, with two distinct component-test UAF paths.
[ADR-0072](../docs/architecture/design-decisions/ADR-0072-wheel-callback-lifetime-review.md)
remains Proposed; ADR-0053 and ADR-0071 remain Accepted and binding. Continue D
(defer production implementation) while the owner reviews the gesture/Undo
contract and A/B/C alternatives. A merged proposal is not a design, risk or
release approval. See the [decision packet](GUI_CALLBACK_LIFETIME_REVIEW.md#architecture-review-decision-package).

The ordinary State executable is a separate isolation gap: its production
`PresetManager` can read and write the caller's presets, while several fixed test
names also live in the shared temporary directory. NR-026's Linux profile wrapper
does not cover direct launches, normal scripts or other platforms. A bounded
cross-platform test-only correction and platform execution evidence remain the
next priority; do not run the existing unisolated suite against real user data.
Deferred NR-006/010/014 and NR-013 native work and host/installation matrices remain
pending. The older draft predates these changes; no release operation is authorized.

## Independent preset-path source audit — 2026-11-05 UTC

The Linux NR-026 isolation investigation exposed a separate comment drift:
`PresetManager.h` named a macOS `Application Support` preset path, while the
pinned JUCE `juce_Files_mac.mm` resolves application data under `~/Library` and
the existing user manual already names `~/Library/RollyTech/Anamorph/Presets`.
Correct the source comment in a focused review-only PR; no preset path or user
data moves. Windows resolves `CSIDL_APPDATA` through the shell API, and Linux's
`~/.config` is a default subject to JUCE's `user-dirs.dirs` mapping. This is
source inspection, not a native platform run. A general State-suite isolation
mechanism remains a separate cross-platform follow-up; do not assume changing
only HOME or XDG variables isolates every platform.


## Cross-platform State filesystem follow-up — review branch

The investigation starts from combined main `09cf18876d6ad09dabf9878fc0c719d0c49f10c7`,
after owner-authorized #216 (`f15236d5598efb5346a962643fecd1aca778a38a`) and #217.
ADR-0072 remains Proposed; NR-026/KI-035 and the release/native gates remain open.

Source inspection found that the ordinary State executable constructs the real
`PresetManager`, including in State 8, 10, 12, 51/52/57, 109, 117, 130/131/133,
141 and the state-hardening fixture. It enumerates the preset directory and
some fixtures save, load, park, rename or delete files there. Fixed names under
JUCE's temporary directory are another collision/cleanup surface. The diagnostic
runner's isolated Linux profile does not protect those direct or normal CI runs.

Pinned JUCE Linux uses `HOME`, reads `~/.config/user-dirs.dirs`, and otherwise
uses `~/.config`; XDG_CONFIG_HOME alone does not override that implementation.
macOS uses `NSHomeDirectory()` and `~/Library`; Windows asks the shell for
`CSIDL_APPDATA`. JUCE uses TMPDIR on Linux/macOS and `GetTempPath` on Windows.
These are source findings; no native host test is implied.

The review-branch correction installs a unique test-owned preset root in the
nonshipping State target before processor construction and moves its temporary
fixtures under that root, retaining the real save/load/list code. It checks root
identity and marker before cleanup, fails closed if setup fails, and leaves an
owned temporary tree on forced termination. Direct-launch controls cover real
save/load, separate concurrent roots, fake caller-home/temp sentinels during the
complete suite and direct probes, invalid
setup, replaced-root cleanup and interruption. This is not a hostile-user
sandbox; the read-only production-path check can consult user configuration.
Linux/macOS/Windows execution is established only by completed runs on the
actual review head. NR-026's historical guard and production event architecture
remain unchanged. The proposed correction is unmerged pending review.

The local Linux Release run completed 945 DSP and 13,959 State checks with zero
failures, plus the full-suite and direct-launch isolation controls. The separate
[execution record](engineering-review/state-isolation-linux-2026-11-05.json)
identifies the input and binary hashes, toolchain and retained output. A prior
symlinked-build invocation failed at binary discovery and is recorded as setup
failure. macOS and Windows execution for this candidate remains CI-dependent.
With the test fixture macro omitted, normalized preprocessing of
`PresetManager.cpp` matched combined main; retaining the macro produced a
different output containing the test setter. This source control is not a
shipping-binary identity comparison.

The initial review head `fe7024dd` [failed native-Intel macOS compilation](https://github.com/skyRolly/Anamorph/actions/runs/42053478101/job/127336364638):
`std::filesystem` requires macOS 10.15 while this repository's deployment target
is 10.13. The subsequent test-only correction uses `realpath` and exclusive
`mkdir` on POSIX, keeping the existing deployment target. Corrected head
`12a0129d` completed [Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/42056675277):
all 16 selected jobs passed and three conditional jobs skipped. The State suite and
isolation controls actually ran on Linux, Windows, and both macOS configurations;
the failed initial run remains a failure. MSVC analysis subsequently flagged an
ignored return value in the new isolation probe. The follow-up makes a disconnected
probe controller fail explicitly and checks cleanup on that path. Fresh checks are
required on the resulting head; do not attribute the earlier green CI to it.
The separate [Linux disconnect-control record](engineering-review/state-isolation-linux-2026-11-05-disconnect.json)
retains its own input and binary hashes and output: 945 DSP and 13,959 State
checks passed, including the new failure-and-cleanup control. The earlier
execution record and output remain intact.

Independent follow-up: `tests/fuzz_state.cpp` constructs a processor for each
input, and the manager constructor calls `refresh()`, which enumerates the
resolved user preset directory. The fuzz target does not install the State
profile. This is a source-reviewed read/dependency on caller state, not evidence
that fuzzing writes user presets: `encodeSelection`/`decodeSelection` carry
metadata and do not open a preset file. The harness deliberately avoids JUCE
static teardown at libFuzzer exit, so a State-style RAII profile needs its own
lifetime and cleanup validation. Investigate separately before claiming fuzz
isolation; no fuzz runtime observation was collected here.

<a id="historical-integrated-baseline--2026-11-05-utc"></a>

## Historical baseline before #216/#217 — 2026-11-05 UTC

Owner-reviewed PR #215 merged as `b0a063d2db982e3b6cdd1c403abce08098d1cfa1`;
its tree is identical to approved head `a43c9964d21a9c6332f4511a25458280309c3a85`.
The post-merge [Build & Validate run](https://github.com/skyRolly/Anamorph/actions/runs/42011193651)
completed successfully on that merge: 16 selected jobs passed, with three
conditional/routing skips. Local documentation self-tests/full checks (700 cases,
189 files), citation self-tests (298 cases) and the base-specific 609-anchor check
also passed on the merge tree. GitHub retargeted #216 to `main`; its
history is preserved through an additive merge of the integrated branch. #216
remains open, unmerged and without auto-merge, pending separate human review.

The #216 preset-isolation finding was confirmed from the actual pinned JUCE Linux
path resolver and production `PresetManager`: the old procedure did not isolate
HOME, and XDG_CONFIG_HOME alone is ineffective. The nonshipping reproduction now
verifies an isolated HOME, JUCE application-data and preset path, and TMPDIR for
the full State suite and each wheel case. Nine isolation controls, two weakening
mutation controls and the separately retained isolated observation are in the
[reproduction package](engineering-review/nr026-repro/README.md)
and [ledger](engineering-review/nr026-juce905.json); original outputs remain historical.
The new run completes 13,959 State checks and reconfirms both live and teardown
outcomes. This resolves diagnostic isolation only: NR-026/KI-035 remains open and
requires the Architecture Review disposition in the callback review packet.
The formal [Proposed ADR-0072](../docs/architecture/design-decisions/ADR-0072-wheel-callback-lifetime-review.md)
prepares that decision: A combined bounded correction, B product-owned wheel route,
C explicit risk retention, or D continued deferral. D remains recommended pending
owner selection and a teardown gesture/Undo contract. No production patch is approved.

Independent follow-up: `scripts/run-tests.sh` and direct State-suite invocations
still use the caller's environment, and test 8 plus other preset cases can park,
write or delete there. The existing testing procedure already required serial
execution; it did not provide disposable profiles. A general fix needs verified
JUCE path resolution and safe cleanup on Linux, macOS and Windows, while keeping
the full suite and its existing CI runners meaningful. Do not copy a Linux-only
assumption into those general commands. Preserve this confirmed scope for a focused
cross-platform follow-up; no separate unvalidated production or test-runner PR is
created here. Native/manual acceptance, release and commercial gates remain separate.

## Historical baseline before #215 integration — 2026-11-05 UTC

At that checkpoint, remote `main` was `f1d3ff81e0f239d0bec7c8873f54ebfce78e15c7` (PR #214). PRs
#207/208/209/210/211/212/213/214 are merged; NR-023/024/025/027/028/029
are integrated. #212 merged `82c98e45`, resolving KI-037 within its tested
scope; retained controls and boundaries are in [INC-025](../docs/POSTMORTEMS.md#inc-025--spectrumimager-synchronous-callback-teardown-nr-029--ki-037).
NR-026/KI-035 remains confirmed on JUCE 9.0.5; see the current revalidation
packet below. Architecture Review is required before gated production changes.

JUCE #213 post-merge [Build](https://github.com/skyRolly/Anamorph/actions/runs/41840722187),
CodeQL and MSVC analysis succeeded on `18a51df`. The separate #214 main
[Build attempt 6](https://github.com/skyRolly/Anamorph/actions/runs/41861863098/attempts/6)
completed successfully: all 16 selected jobs passed and three optional/routing
jobs were skipped. Attempts 1–5 had one or more cancelled macOS jobs; retain
that runner history without treating it as the final result. Native NR-006/010/014
work remains owner-deferred; NR-018/019 remain separate commercial/provisioning
gates. The [candidate assessment](RELEASE_READINESS_0.10.0.md) distinguishes
the protected draft from current source.

At that checkpoint, PR #215's #214 CI-history correction and PR #216's NR-026
indexing/reproduction corrections were being prepared on their review stack;
both were open and unmerged. The later owner authorization and #215 integration
are recorded above. No release authorization follows from this evidence work.

## Historical #211 integration and #212 provenance review — before #212 merged

Owner-authorized PR #211 merged as
`c35a9d6b68c53142d42c957d9ef6e5ab1b7caac9`; its tree equals reviewed head
`58a0dc4f264f3350fd36555a64b0f8c04efe1caa`. Production sources remain exactly
those integrated by #209/#210. State157's same-processor A→B→C→B coverage is
integrated once beside State155/156. Actual main local preflight ran 945 DSP /
13,454 state checks; full strict ASan/UBSan/vptr ran 941 DSP / 13,454 state.
Both completed with zero failures; displayed popup32, focused timer/preset201
each and six strictness10 VST3 pluginval passes also completed. Actual main Build41660239454 attempt2 completed16 selected jobs with3 intentional
optional/routing skips; CodeQL41660239752 and MSVC/PREfast41660239461 also pass.
Independently digest-verified memcheck artifact13247606458 records DSP934 / state13,454,
both completed/exit0/zero errors, with existing leak checking disabled. Retained
dependency/capacity failures and complete provenance are in the
[post-merge record](https://github.com/skyRolly/Anamorph/pull/211#issuecomment-6607693944).

PR #212 remains open and unmerged for separate owner review, with auto-merge
disabled. The missing changelog Evidence Source is corrected using implementation
commits `af8edfdd` and `05b207e3`, explicitly on an unmerged review branch.
The additive synchronization retains State157 and both SpectrumImager fixtures;
production and Spectrum regression bytes equal reviewed `9a00894b`. KI-037/NR-029
remains distinct from the unfixed, architecture-gated KI-035/NR-026 Slider issue.
The [current review evidence](https://github.com/skyRolly/Anamorph/pull/212#issuecomment-6604302597)
records the final pushed SHA, validation and CI; pending or failed jobs are not passes.

Native NR-006/010/014 acceptance remains owner-deferred; NR-003 remains Deferred.
The annotated 0.10.0 tag, unpublished draft429760301, eleven assets and version
metadata are unchanged. These post-tag source fixes are absent from that draft;
no rebuild, publication, distribution or release authorization follows.

Combined #212 local validation completed **945 DSP / 13,959 state** checks;
full strict sanitizers completed **941 DSP / 13,959 state**, zero failures.
Generic456, inline-frequency49 and held-Width17 restored controls pass. Six original
routes and the one-guard mutant fail on invalid-vptr under the unchanged detectors.
All reviewed source hashes are restored. Full preflight,18 Python controls, the
actual ABI/warning gates, popup32 and both strictness10 pluginval modes×3 pass.
The first Release build command's unexplained exit1 remains recorded separately;
an unchanged confirmation exited0. Final pushed-head CI is recorded in the linked
review evidence; local or historical results do not substitute for that head.

The multiband bullet was introduced without a citation by `8779db97`; the actual
implementation is in `af8edfddd3a88fceaee9f672cb753548a35403b6` and
`05b207e34ff9920e39abfc22be31ee35c5baaa33`, both ancestors of #212 and absent
from integrated main. Citation correction `a6f01bcd` and additive merge `15cdd42e`
preserve reviewed shared history. No production or regression-body change was
needed for the finding. All eight Unreleased Fixed entries carry evidence.

Independent priorities remain the bounded callback inventory and separately gated
NR-026 dependency decision. Do not manufacture a fix or repeat completed/Deferred
work without new evidence. No additional PR merge is authorized; the remaining
native, commercial, signing and candidate-specific release gates retain their scope.



Historical reviewed-head validation is tracked in the [PR #212 evidence comment](https://github.com/skyRolly/Anamorph/pull/212#issuecomment-6604302597); pending jobs remain pending until that exact head completes.

Historical reviewed-head validation is tracked in the [PR #211 evidence comment](https://github.com/skyRolly/Anamorph/pull/211#issuecomment-6604296936); pending jobs remain pending until that exact head completes.


Historical combined-main `0cd95120` Build41634987301, CodeQL41634987240 and MSVC41634987355 completed successfully. Linux ran945 DSP/13,054 state checks; full sanitizers941 DSP/13,054 state; memcheck934 DSP/13,054 state, both suites completed with zero errors. Linux strictness10 pluginval completed both modes×3 on first attempts. Three optional/routing jobs were intentionally skipped. The pinned-Clang ABI gate passed; the historical local GCC shipping preflight failure is not reclassified or claimed repaired.

## Historical baseline and SpectrumImager review — 2026-11-03 (Asia/Shanghai)

Owner-approved #209 merged at `0d395366237ac0b5ae10f74be644de3835a8f104`;
#210 merged at `0cd95120162b7913a5656f828f27eb96034c1b34`, actual current main. Its tree equals
validated #210 head `7208bdc2`. Build41619737257 (16 successful jobs, 3 intentional
skips), PR41619744561, CodeQL41619744502, MSVC41619744513 and dependency41619744547
completed. Combined local full-module sanitizer suites ran 941 DSP / 13,054 state
checks; focused State15579, State156741 and Xvfb popup32. Original-editor controls
fail on invalid-vptr access with the strict vptr detector; historical ASan/mutants
remain retained. Digest-verified memcheck artifact13224979657 records both suites
completed/exit0/zero errors, with existing leak checking disabled. One local
pluginval attempt exited139 before the unchanged retry policy completed all
strictness10 deterministic/randomized passes; its cause is not established.

**PR #212 / NR-029 remains open, unmerged and review-only.** The review finding
is accepted: its description understated the implemented reset, inline-frequency,
solo/removal and wheel probes. The verified production routes, selectors, live/
destructive controls, gesture/Undo oracles and remaining gaps are documented in
TESTING and the evidence ledger. Synchronize additively with main and preserve
both integrated editor guards. The original SpectrumImager production correction
and test bytes remain unchanged apart from current source-citation anchors.
No dependency on unmerged #211 is needed; #209 supplies its overlapping guards.

Synchronized local full-module strict sanitizers run941 DSP/13,559 state checks;
generic callback sweep456 and dedicated inline frequency49. The source and test
bytes equal authoritative remote `2f1a8e7c`; only integrated editor guards and
citation anchors are reconciled. Original/control refresh and final-head CI are
tracked in the evidence comment before human review.

Six refreshed original routes (Width reset begin, crossover reset end, inline
frequency value, solo removal value, split wheel value and held Width wheel value)
and the held-wheel guard-removal mutant all fail on invalid-vptr under strict
full-module sanitizers. The restored held-wheel control passes17 checks; final
preflight runs941 DSP/13,559 state. Historical ASan UAF and gesture/history
witnesses remain retained; vptr was not disabled to obtain a later ASan report.
Current-head CI is separately recorded in the linked comment. A bounded driver
audit confirms State153/155/156 are wired once in their CLI and ordinary suites;
no missing-registration change is justified. Preserve native and unprobed callback
limits rather than infer global safety from this inventory.

Assign **KI-037** to NR-029 after confirming it unused. The old provisional
KI-035 collided with the independently confirmed, still-unfixed NR-026 JUCE
Slider wheel-scope defect. Preserve KI-035 for NR-026; do not conflate the two.
#211's State157 return/repeat correction remains separately review-only.
Native/manual execution is owner-deferred; acceptance is outstanding. NR-003 stays
Deferred. The 0.10.0 tag, unpublished draft, 11 assets and version remain unchanged.

## Historical integration and restore-cycle review — 2026-11-03 (Asia/Shanghai)

Owner-approved #209 merged at `0d395366237ac0b5ae10f74be644de3835a8f104`;
#210 merged at `0cd95120162b7913a5656f828f27eb96034c1b34` (current integrated main).
The merge tree equals validated #210 head `7208bdc205a9401b345a2c7ad8b027bb6685d517`.
Both approved corrections and the unmodified State155/156 headers are present once.
Final #210 Build41619737257, PR41619744561, CodeQL41619744502,
MSVC41619744513 and dependency41619744547 completed successfully; optional/skipped
jobs are not claimed as executed. Combined local full-module ASan/UBSan/vptr
previously ran 941 DSP / 13,054 state checks. Six original-editor controls report
invalid-vptr access before ASan can reach the later read; historical ASan/mutant
records remain retained. Strictness10 pluginval completed deterministic/randomized
three passes each; one deterministic attempt exited139 before a successful retry.
That signal has no established attribution. #209 post-merge Build41615975342,
CodeQL41615975298 and MSVC41615975279 also completed.

**PR #211 / NR-028 remains open, unmerged and review-only.** Its old single
adoption test did not satisfy TESTING_POLICY rule3a. The revised State157 executes
A→B→C→B on the same processor for both real timer/preset callbacks, with live and
synchronous-destruction controls on every leg, reopened editors, Settings/latency,
A/B payload, baseline/history and exact repeated-B parameter oracles. Validation
and negative-control results are recorded in the linked evidence ledger.
Focused timer and preset selectors each pass201 checks. Full strict sanitizer
preflight runs941 DSP/13,454 state checks. Skipping only final adoption fails14
checks per selector; truncating before return B fails6 per selector. Original
editor-source controls still fail both paths on invalid-vptr access; corrected
source passes. Raw logs and hashes are retained in the ledger and persistent
scratch evidence, without new suppressions or expectation changes.
Its old source fix duplicates the guards now integrated by #209: retain main's
exact guards and names, avoiding duplicate guards and the old shadow warning.

The old #211 source-lint failure was stale citation declarations; Linux failed a
real `-Wshadow-uncaptured-local` warning. Neither was a disk failure. Its sanitizer
job passed on that historical head. The earlier local eleven file-operation
failures and interrupted rebuild remain non-passing historical evidence. A fresh
checkout and writable private preset-directory mount preserve test requirements.
#212 remains separately open for coverage-description correction and validation.
Native/manual execution is owner-deferred; acceptance is outstanding. NR-003
remains Deferred. No version, tag, draft or asset operation is authorized.

## Historical checkpoint: #208/#207 integrated; restore callback investigation — 2026-11-03 (Asia/Shanghai)

Owner-approved #208 merged at **`a78b73334dbbbd70dc6ab6de9fd155643983d1f6`**;
#207 merged at **`29150f312ec4a43ec85f35e61028d8338057d927`**, current integrated
main. #207 retains reviewed `5e10d26` via additive synchronization `52039ae` and
validated final head `ab7998804a2b2161a532ff1e3de26a8ec6e8039b`. No shared history
was rewritten. The merge tree equals the validated tree; reviewed processor and
editor source bytes and both original control records are preserved exactly once.
Actual combined-main preflight executes **945 DSP / 12,234 state / 18 Python**
checks. Focused current-wrapper UBSan passes208 and editor-command ASan passes3;
the original wrapper still fails33 checks/four UBSan categories, and original and
borrowed-reference editor controls still fail all three commands under ASan.

Final #207-head Build41472583420 (16 successful jobs/3 intentional skips),
PR41472595108, CodeQL41472595084, MSVC41472595111 and dependency41472595092
completed. Independently verified memcheck artifact13159780263 records both
suites completed/exit0/zero errors, with leak checking disabled by the existing
configuration. Actual main Build41480257211 (16 successful jobs/3 intentional
skips), MSVC41480257258 and CodeQL41480257255 subsequently completed successfully.
Main memcheck artifact13161163476 was independently downloaded/digest-verified:
both suites completed/exit0/zero errors, existing leak checking disabled. The prior
#208-main Build41469471520 attempt1 lost two unacquired macOS hosted jobs (no steps
or runner); annotations explicitly report capacity acquisition failure. Attempt2
completed without changing checks. Preserve that infrastructure history.

**New source evidence:** NR-025/P1 confirms preset-menu and timer post-restore
use-after-free through real latency notification and editor teardown. Implement
only message-thread lifetime guards in [PR #209](https://github.com/skyRolly/Anamorph/pull/209),
**open and unmerged**; State155 includes live, reopen, completed
restore and stale-copy controls. Native/manual work remains owner-deferred.
NR-026/P1 separately confirms a pinned-JUCE wheel-scope destructor reading a
deleted Slider; editor-only instrumentation missed it, actual GUI-module ASan
detects it. No dependency/pin/protocol change is authorized. Prepare review options
and preserve the reproduction before any gated implementation. New PRs require
separate merge authorization. See the [callback review](GUI_CALLBACK_LIFETIME_REVIEW.md).

The existing native package and all NR-006/010/native NR-014 acceptance stay
outstanding. NR-003 remains Deferred; recurrence/legal/product/provisioning and
release gates remain unchanged. No hardware request, release or version operation.

## Historical #208 integration and combined #207 validation — 2026-11-02 (Asia/Shanghai)

The owner authorized PRs #207 and #208. #208 reviewed head
`e12e1a5b8a3480341627d714aebf3a2d2340c805` is integrated at
`a78b73334dbbbd70dc6ab6de9fd155643983d1f6`; #207 reviewed head
`5e10d262535dc422c0db51e3cc444456e2fb96f1` is integrated at current main
`29150f312ec4a43ec85f35e61028d8338057d927`. Both corrections and their regression
sets are present. The actual post-integration Build41480257211, CodeQL41480257255,
MSVC41480257258 and digest-verified memcheck artifact13161163476 completed; DSP and
state memcheck suites exited0 with zero reported errors. Original/fixed/mutant
controls for NR-023/024 remain source-scoped in their evidence records.

**Current additional PR:** #209 / NR-025 is open and unmerged at head
`2ac19a67e7c7a673c5aab9cf84c0ba78f684be86`. Its refreshed exact-head Build run
41488872878 completed successfully (all selected jobs passed; the three optional
review selections/co-installation jobs were intentionally skipped). PR merge-check
41488879744, CodeQL, MSVC analysis, PREfast, and dependency review also pass. The
branch contains restore-menu/timer teardown work; separate NR-026 remains an
architecture/dependency review proposal. No merge authorization for #209 or a new PR
has been given.

**NR-027 / KI-036, P1:** the real editor's host-DPI, timer scale, timer mode and
Advanced-button scale/layout paths can be destroyed synchronously by a parent
`childBoundsChanged` callback. At main baseline `29150f3`, actual-editor ASan reproduces
heap-use-after-free in all four paths. Commit `15a8995a89bd4718bc650b276ad418aa8e2eeca7`
adds stack-owned `SafePointer` checks after `setSize` and `setTransform` and guards both
timer continuations. State156 passes741/741 focused checks; corrected ASan passes four
close plus four live controls. Removing each guard restores sanitizer failure; an
apply-suppression mutant fails live scale/layout controls. This is a controlled real
JUCE-parent repro, not a supported-DAW occurrence or native visual acceptance.

The corrected candidate's full local suites pass **945 DSP / 12,975 state** checks.
Native/manual NR-006/010/014 execution remains owner-deferred, acceptance is not waived,
and NR-003 remains Deferred. The 0.10.0 tag/draft/assets/version remain unchanged.
Continue with a systematic source-backed inventory of remaining notifying GUI entry
points and other independently testable ownership paths; do not merge new PRs without
separate owner authorization.

## Historical NR-023 independent-branch checkpoint: #206 integrated; independent engineering review — 2026-11-02 (Asia/Shanghai)

The owner explicitly authorized #206. Reviewed head`3670e7d81e4f89aa706cbda6fbe8b44dd96e09d5`
merged as **`06527b1f5f56e60068818c65d1af0b6d29f9e468`**, current integrated main.
Parents are `109d183`/`3670e7d`; tree`e575cdf04a7cef1be13815902c4ac28cc5ff2c9c`
equals the reviewed head. Exact-head Build41404429212 completed16 jobs/3 intentional
skips; PR41404435805's merge check and dependency41404435802 passed. No reviews,
inline threads or new blocking findings were present. #205 main's previously
incomplete Build41402900891, CodeQL41402900875 and MSVC41402900872 also completed
successfully. Post-#206 local preflight completed945 DSP/11911 state and18 Python
controls with the shipping-Clang ABI gate. Post-merge Build41422157397 completed
16 jobs/3 intentional skips. Its digest-verified memcheck artifact13131618856
records both suites completed, exit0, zero errors. Documentation-only changes
did not trigger CodeQL/MSVC; prior main's analysis remains separately source-scoped.

**New owner direction:** defer native execution for this assignment. NR-006/010
representative measurements, native scope/FFT/editor/host and NR-014 assistive
acceptance, hardware-dependent installation and NR-003 host matrices are not this
round's work. Preserve the package, worksheets, provenance, Accepted ADR-0070 and
all outstanding human/release gates. Deferred means unperformed, not passed or
waived. Do not ask again for hardware/access/results. Native prerequisites do
not block independently testable engineering fixes.

**Selected work: reproduce first, then correct bounded defects on separate PRs.**
The current review examined wrapper transport arithmetic, state admission/Undo,
preset failure handling, DSP buffer boundaries, editor callbacks and existing
diagnostic/CI evidence. It is a bounded review, not a whole-codebase certification.

| Candidate | New evidence and disposition |
|---|---|
| NR-023, P2, transport arithmetic | Confirmed: real-wrapper State153 fails33/208 on main's code; actual-TU UBSan reports signed add/subtract/abs overflow and NaN-to-int conversion. Fix only scalar metadata handling; corrected208/208 and no UBSan reports. |
| NR-024, P1, editor command lifetime | Confirmed separately: closing the real editor from a Width notification during its Undo callback yields ASan heap-use-after-free at PluginEditor.cpp's post-Undo animation assignment. Proceed next on an independent branch; no supported-host incidence is asserted. |
| Restore/Undo admission | Retain: StateCommandGate checks refusal before nested admission, drains before replacement locking and queues on failed try-enter. Existing restore/transaction regressions and NR-022 are not reopened without a new witness. |
| Preset write failures | Retain: TemporaryFile write, flush/status, byte count and final replacement failures precede metadata adoption; State117 covers real failed writes. No new defect established in the inspected path. |
| DSP large/empty blocks | Retain inspected guards/slicing and existing tests; no allocation, graph, numerical, parameter, state or latency change is justified. No universal correctness claim. |
| Native-only/recurrence items | Preserve owner deferral and documented triggers. No host-focus or install correction without the required reproducer/environment. |

NR-023 code commit`137ad083be4a5b2a34c9654ba072f383aeffe5b3` is **implemented on its
review branch, not integrated** in [#207](https://github.com/skyRolly/Anamorph/pull/207). [Raw control/provenance](engineering-review/transport-arithmetic.json).
The PPQ arithmetic for ordinary finite clocks is unchanged. Reject invalid or
unrepresentable derived positions before casting; compare full-range integer
distances without signed overflow. Missing tempo keeps120 BPM, the existing finite
tempo floor remains1 BPM, sample clocks retain priority, and valid seek/restart
controls remain live. Test/CI/realtime and human PR review remain mandatory.

Local pluginval initially failed all3 permitted deterministic Editor attempts
with exit139 under the unconfigured runtime. An otherwise equivalent bundle
containing main's original processor object fails the same way. With the existing
toolchain environment sourced, both corrected strictness10 modes complete3 passes
on first attempts. Resolved X11/GL/PNG library paths differ between environments;
the exact signal cause remains unattributed. Preserve both failures and controls,
not an external/product attribution inferred from a later pass. No retry budget,
strictness or requirement changed. Source movement also re-anchors citations and
18 declaration targets; their expected tokens and checker logic are unchanged.
Corrected full preflight completes **945 DSP /12119 state /18 Python** checks,
shipping-Clang ABI, citation liveness276 and documentation liveness700/checks.
Final-head CI remains a distinct requirement; no local signal failure is erased.

**Release remains held:** existing0.10.0 tag`1190e455`→`4c13688`, draft429760301
and11 assets are unchanged. The old draft contains the same unchecked transport
body as main's baseline, in addition to its prior post-tag gaps. No supported-host
crash or field rate is inferred. New fixes require separate merge approval; native
deferral does not authorize release or remove acceptance requirements.

## Historical NR-024 independent-branch checkpoint: #206 integrated; independent lifetime correction — 2026-11-02 (Asia/Shanghai)

The owner-approved #206 reviewed head`3670e7d81e4f89aa706cbda6fbe8b44dd96e09d5`
is merged at **`06527b1f5f56e60068818c65d1af0b6d29f9e468`**, current integrated main.
Parents109d183/3670e7d and tree`e575cdf04a7cef1be13815902c4ac28cc5ff2c9c` match
the reviewed change. Exact-head Build41404429212 (16 jobs/3 skips), PR41404435805
merge check and dependency41404435802 completed. Post-merge Build41422157397 also
completed16 jobs/3 intentional skips; digest-verified memcheck artifact13131618856
records both suites completed, exit0/zero errors. Local integrated baseline
preflight passed945 DSP/11911 state/18 Python controls and shipping-Clang ABI.
Earlier #205-main Build41402900891/CodeQL41402900875/MSVC41402900872 finished;
documentation-only #206 did not trigger new CodeQL/MSVC analyses.

**Owner direction:** defer native/hardware/manual execution for this round,
including NR-006/010 representative costs, native scope/FFT/editor/DAW/NR-014
assistive acceptance, installation/co-installation and NR-003 matrices. Preserve
the collector, worksheets, ADR-0070 acceptance and release requirements; deferred
tests are not passed. Do not request machines, access, measurements or worksheets.
These deferrals do not block independent source/test investigations.

**New engineering evidence:** wrapper transport arithmetic, state/Undo admission,
preset failure paths, DSP buffer boundaries, GUI callbacks and validation evidence
were reviewed. Retain existing state gate/failed-write/large-block safeguards and
documented recurrence dispositions where no new violation is established; this is
a bounded review, not a certification of every path.

- **NR-023 / [#207](https://github.com/skyRolly/Anamorph/pull/207):** transport
  overflow/invalid-cast correction is implemented but **unmerged**, head
  `5e10d262535dc422c0db51e3cc444456e2fb96f1`. Original33/208 versus corrected208/208,
  actual-wrapper UBSan four categories versus none; local945/12119/18 and six
  configured strictness10 passes. All five exact-head workflows passed:
  Build41429415372, PR41429422386, CodeQL41429422430, MSVC41429422403 and
  dependency41429422458. Source and raw evidence remain on that independent PR;
  this branch does not include its processor correction or State153.
- **NR-024 / KI-033 / [#208](https://github.com/skyRolly/Anamorph/pull/208):** all three editor Undo/Redo/A-B post-command callbacks write
  after destruction by a synchronous parameter listener. Earlier uninstrumented probe
  aborts134 with allocator corruption; actual-editor-TU ASan independently reports
  UAF for each command, exits1. Corrected115/115 component checks and all three
  ASan probes exit0. A seeded captured-reference mutant again fails all three
  with UAF: the weak pointer must be copied onto the stack before the command,
  because the component-owned callback itself may be destroyed during it.

NR-024 code `bdeeadb7f4430107223f374b748075e4dc37180e` is **implemented in
[#208](https://github.com/skyRolly/Anamorph/pull/208), not integrated**. Local preflight completes **945 DSP /
12,026 state / 18 Python** checks, documentation/citation liveness and pinned-Clang
shipping ABI. Configured pluginval strictness 10 completes three deterministic
and three randomized passes, all first attempts. Exact-head remote CI is tracked
in #208's discussion; incomplete jobs are not passing evidence. [Controls/provenance](engineering-review/editor-command-lifetime.json).
Keep the processor action and history transition; skip only accesses to the dead
editor. Normal live callbacks still refresh preset metadata, and recreated editors
show the result. No parameter, serialization, latency, DSP graph/numerics, thread
model, event-routing, dependency or build contract changes. Full CI and human PR
merge review remain separate; native occurrence/visual acceptance is not inferred.

The0.10.0 tag`1190e455`→`4c13688`, unpublished draft429760301, all11 asset digests
and version metadata are unchanged. Its original callbacks also contain this
defect; no native host crash rate is established. Native deferral does not waive
release acceptance or authorize release replacement/publication.

## Historical #205 integration and native handoff — 2026-11-02 (Asia/Shanghai)

The owner explicitly accepted both #205 review corrections and authorized its
merge. Approved head **`014a24a6424e7d3f58be50cea5bcc82d5620a7bd`** merged as
**`109d1830a946d16e0a1d2f3f8eb2fd4ad71de0f6`**, the current integrated main.
Its parents are `34cc369` and `014a24a`; tree
`ada904cd526243a19414c44ef756ede0757bda7e` equals the approved head and PR test
merge `5335844` exactly. All six approved branch commits are ancestors; production
`src/`, CMake, dependency pins, version metadata and release workflow are unchanged.

Before merging, exact-head Build41398574252 completed **16 jobs / 3 intentional
skips**, PR41398580114's merge check, CodeQL41398580160, MSVC41398580193 and
dependency41398580083 completed successfully. Three native smoke jobs ran all18
Python controls, analysis and packing; Linux also ran the real ASan lifetime
control. Digest-verified platform packets each reproduce20 synthetic records,
equal collection/analysis metrics and paired outputs/latency. Repacked manifests
verify all103 Linux /88 macOS /88 Windows retained files with overlays absent.
Memcheck artifact13121139534 records both suites completed, exit0, zero errors.
The [integration/control record](native-validation/integration-and-tool-controls.json)
retains exact run/artifact hashes and post-merge outcomes. Historical successes
remain source-scoped, never substitutes for current-head gates.

Post-merge local preflight completed **945 DSP /11,911 state** checks and the
pinned-Clang shipping ABI gate; all18 Python controls remain live. Main's three
tool packets independently verify the new source identity,20 synthetic records
each, equal summaries, pending acceptance fields and every repacked file hash.
These validate the integrated collector, not native cost or GUI acceptance. Main's
[Build41402900891](https://github.com/skyRolly/Anamorph/actions/runs/41402900891),
[CodeQL41402900875](https://github.com/skyRolly/Anamorph/actions/runs/41402900875) and
[MSVC41402900872](https://github.com/skyRolly/Anamorph/actions/runs/41402900872)
are in progress at this checkpoint; incomplete work is not counted as passing.

**Next action: execute the existing package, not develop another instrument.**
The [owner-native handoff](NATIVE_VALIDATION_PACKAGE.md#pin-the-integrated-test-source)
pins a clean checkout to `109d183`, uses fresh build/evidence directories and
preserves the >=5-repeat raw collection, manual worksheet and checksummed return.
The integrated CLI and three-platform workflow are executable; no remaining
collector defect or new optimization target is established. Available execution
is still the shared Linux container: no native workstation, VPN, remote identity
or authorized native execution endpoint is configured. Previously requested
OS/version, CPU/model/architecture and access-versus-owner-return information is
still missing; do not assume workstation access or repeat the pending request.
No representative measurements or native visual/assistive observations were made.

**Disposition after source/roadmap review:** NR-006 implemented/integrated,
representative cost and native scope/FFT/lifecycle acceptance Pending; NR-010
tooling integrated/tested, native measurements and owner cost/budget acceptance
Pending; NR-014 bounded correction integrated/tested, native acceptance Pending.
NR-011/012 remain completed for their defined scope. NR-017's approved-tree SARIF
retains65 dependency C++ /0 Actions /15 PREfast observations, with no new diagnostic
set; inaccessible alert state remains unknown. NR-013 stays Blocked on pinned
REAPER/OS reproduction; NR-015 stays Deferred without useful scope and an
authorized disposable native system. NR-003 remains owner-Deferred; recurrence
triggers and NR-018/019/020 decisions are unchanged. No independent product change
is justified by current evidence. Continue with native evidence analysis when
the machine/access information or result packet arrives.

**NR-021 / release:** tag`1190e455`→`4c13688`, unpublished draft429760301 and all11
asset digests remain unchanged. #205 adds test tooling, not a replacement release.
The old draft still lacks post-tag corrections. Native/owner acceptance, candidate
selection and separate release authorization remain required. Any new PR stays
unmerged until separately authorized; this section supersedes the dated checkpoints
below and the live item register supplies per-NR acceptance details.
The documentation reconciliation and pinned handoff are in
[#206](https://github.com/skyRolly/Anamorph/pull/206), open and unmerged; its CI and
separate owner merge review are distinct from the completed #205 integration.

## Historical #205 reported evidence review — 2026-11-02 (Asia/Shanghai)

Accepted both findings supplied in chat; GitHub currently has no inline review
threads. Baseline df1ede2's exact-head Build41387826769, PR/dependency, CodeQL and
MSVC gates completed successfully, but did not exercise combined packet packing
or compare analysis against the collection summary. Passing CI did not disprove
the findings. The actual Linux packet reproduces the excluded-src symlink error;
a valid raw timing edit produces two unequal summaries with the old analyzer.

Corrections on the existing #205 branch: prune every excluded original-overlay
tree before traversal/symlink inspection, preserve rejection of retained links,
and reject missing/drifting collection summaries before writing analysis. Preserve
raw/collected/prior-analysis evidence on rejection. Tests distinguish all6 old
failures; the corrected Python suite passes18 tests. The three-platform smoke
now invokes the documented pack command, including the actual Linux lifetime
control. [Native procedure](NATIVE_VALIDATION_PACKAGE.md#return-and-evaluate-evidence).

Final correction-head CI is tracked in the #205 discussion; the baseline success
above does not qualify that head. #205 remains open/unmerged with separate owner
merge authorization required. NR-006/010 representative costs/owner acceptance
and native GUI/AX acceptance remain Pending; NR-003 remains Deferred. No production
DSP/threading, numerical target, release/tag/assets/version or approval changes.

## Historical #204 integration and native package development — 2026-11-02 (Asia/Shanghai)

The owner explicitly approved #204. After refreshing its reviewed head
`5b4b506ad5a6745d76e1740af3b7b80bf707a7c2`, all current-head gates, reviews,
threads and merge requirements, it merged at actual main
**`34cc369669a01e9f5f242dfaf2c226686572e4f1`**. Parents are `4255393` and
`5b4b506`; tree `9b7a71dbf62c3bb5d4dd375e657866eabf5c4611` equals the reviewed
head exactly. No additional source or unrelated changes entered the merge.
[Integration ledger](https://github.com/skyRolly/Anamorph/pull/204#issuecomment-6563023725).

Post-merge [Build41339340041](https://github.com/skyRolly/Anamorph/actions/runs/41339340041)
completed 13 jobs with three intentional skips; main
[CodeQL41339340007](https://github.com/skyRolly/Anamorph/actions/runs/41339340007) and
[MSVC41339340000](https://github.com/skyRolly/Anamorph/actions/runs/41339340000)
completed. Local integrated suites: **945 DSP / 11,911 state**, exits zero.
Main's memcheck artifact13097646593 is digest-verified: both suites completed,
exit zero and zero error summaries; no partial outcome was counted as passing.
The integrated NR-014 correction retains original36/924 versus corrected924/924
negative-control evidence. Native UX/assistive-device acceptance is still Pending.
Historical GCC ABI failures and validator signal exits retain their recorded
classification; CodeQL execution does not establish inaccessible alert state.

**Selected next batch: prepare NR-006/010 native evidence, without optimization.**
Existing Bench supplies engine timings but lacks a complete paired/raw evidence
workflow and native host worksheet. Reuse its opt-in target and flags: a new
nonshipping mode/collector compares the immutable original ScopeBuffer with the
integrated implementation, >=5 repetitions, push/read and full-engine cells,
observed per-call peaks, memory, active/stalled reader models and consumption/
output/latency controls. The old ring is serial only; executing its known data
race is not a valid performance baseline. No shipping code, CMake target, atomic
protocol, dependency or numerical contract changes. The default Bench remains.

[Owner-run package](NATIVE_VALIDATION_PACKAGE.md) supplies platform commands,
machine/source/compiler/build provenance, raw logs and partial statuses, deterministic
audio stimulus, exact host/visual/accessibility checklist, analysis and checksummed
evidence return. Available execution is a shared Linux container, with no configured
native hardware access. A specific owner machine/access question is pending.
Tool smoke and CI establish operation/portability, not representative costs,
actual GUI rendering, callback deadlines or manual acceptance. Native data,
owner cost acceptance and native visual/lifecycle/assistive observations remain
**Pending**. Tooling source commit`ec450edae1197960dbc02e159cd5b37f04c049b0`
and follow-up portability corrections are in
[PR #205](https://github.com/skyRolly/Anamorph/pull/205), **open/unmerged**
against actual main34cc369. Exact-head CI is tracked in the PR; this new merge
requires separate owner authorization.

Local package controls:14 Python tests including partial-journal and real owned
child timeout/log retention;20 paired smoke records with output/latency identity,
active/stalled reader progress, and pending acceptance fields. A compiled mutant
omitting measured engine processing exits2 as inert; the legacy executable
rejects a concurrent-reader request before execution. Raw original fixture
signedness warnings and the unchanged engine switch-enum warning are retained,
not suppressed. An initial command-selection preparation failure was a tooling
defect, repaired before collection; its failed journal is preserved. Detailed
[control/provenance record](native-validation/integration-and-tool-controls.json).
Portability follow-up: pair C/C++ compilers (JUCE helper), isolate Windows header
min/max macros, mirror/record the callback FP environment, and parse CMake's
absolute Windows cmd wrapper without launching a shell. Linux/macOS tool smoke
completed atdc48c19; Windows initially failed in link-command parsing after
successful compilation. Retain these as tool defects; final-head status is in
#205, not inferred from earlier runs. A local compiler change reset opt-in cache
options in one preparation attempt; the failed journal is preserved and the
workflow now directs a fresh build directory.
Final tool audit confirmed that skipped timed pushes/read copies were masked by
the static prefill in two compiled mutants (both exit0, old validator accepted).
Independent publication/new-tail and poisoned-output consumption controls now
reject both with exit2. Raw probe schema2 records these controls; earlier schema1
primitive smoke is historical, superseded for current acceptance. No production
protocol, tests or performance target changed. See the retained before/after
records and source hashes in the package control/provenance record.
Windows completed all20 schema1 collection rows ate2eadd0 but its parser-test
step failed a POSIX-separator expectation; the fixture now tests POSIX and Windows
path flavors explicitly, preserving exact parent/basename expectations.
An exception-path audit then confirmed a benchmark-only ownership defect: the
inner engine could be destroyed before its outer reader joined. Storage now
outlives the reader under reverse destruction; an actual-source ASan fault and
old-scope mutation test covers the shutdown read. This strengthens the nonshipping
tool; accepted production threading/DSP and measured work are unchanged. Existing
sanitizer gates/budgets remain. Final-head results remain in the #205 ledger.

**Reassessment:** NR-006 integrated/acceptance Pending; NR-010 measurement workflow
prepared/native execution and numerical budget review Pending; NR-011/012 closed
for their integrated scope; NR-014 bounded correction integrated/broader audit
Pending; NR-017 inventory retained; NR-013 needs pinned REAPER/OS reproduction;
NR-015 remains Deferred absent an authorized disposable environment and useful
scope. NR-003 remains owner-Deferred. Recurrence-triggered items and NR-018/019
owner/legal/provisioning boundaries are unchanged. No new product defect or
optimization target is demonstrated; do not manufacture another implementation.
Next executable batch is owner-native collection and evidence review, followed
by focused corrections only if supported by reproducible observations.

**Release disposition:** keep the unchanged 0.10.0 tag/draft/11 assets and version
metadata. Its source `4c13688` excludes the post-tag corrections, including rotary
titles. Current-main CI is not old-draft validation. Candidate selection, rebuild,
retagging and publication require separate explicit authorization.

## Historical integrated baseline and NR-014 development — 2026-11-02 (Asia/Shanghai)

The owner explicitly reviewed and authorized all five integrations. They are
**merged**, using merge commits and additive branch synchronization; no shared
history was rewritten. The original approved heads and retained evidence are
ancestors of actual main **`425539385ebfcd1ca2bab1befe3de37618ce02d2`**.

| PR / scope | Final reviewed head | Actual merge commit, in integration order |
|---|---|---|
| [#203](https://github.com/skyRolly/Anamorph/pull/203), parallel memcheck and cancellation evidence | `a70ba452adea0af8e5209b851ec359f0ade6b9b7` | `9217fbbff36bcc3ba0c0617aea1525038cd93368` |
| [#201](https://github.com/skyRolly/Anamorph/pull/201), NR-012 | `6916ee193ed6ec2019c47c265cb67b4f036c04d0` | `7c007e7c4f41a0663ea2af2274e784d4d5b9efa1` |
| [#199](https://github.com/skyRolly/Anamorph/pull/199), Accepted ADR-0070 | `b0d37ab9f1271b271803dbd458b1b6bd3e3e11f3` | `303d37c3b6d469d4c0a67231b19a9a3dcbfb9e1b` |
| [#200](https://github.com/skyRolly/Anamorph/pull/200), NR-011 | `91e7850fda58c3b033d8876c076ad5e4c03b498f` | `54da68e754c91b61605e98ea0e53ac02a97acf91` |
| [#202](https://github.com/skyRolly/Anamorph/pull/202), atomic ScopeBuffer and repaint retry | `ddc48792baded089618f55701018c9fd6af2b2cc` | `425539385ebfcd1ca2bab1befe3de37618ce02d2` |

**Dependency/ancestry verification:** #203→#201 landed first, then #199→#200→#202
as a temporary integration sequence. Every merge has its expected two parents
and exactly the validated candidate's tree. GitHub retargeted children to main
when their parents landed. Documentation overlaps retained both histories and
re-anchored moved citations. Final #202 product/scope/state sources equal the
approved `0df1cb8` source; NR-012 probe, runner, CSV and metadata equal the original
study. Final main tree `042265b5dc588556a3c83f46d553217a81d326cb` equals the
fully validated `ddc4879` tree. No parent changes were dropped or applied twice.

**Refreshed validation:** all selected exact candidate gates completed before
merge. Final-main [Build 41315639676](https://github.com/skyRolly/Anamorph/actions/runs/41315639676)
completed with 13 successful jobs and three intentional skips (push merge-check,
optional macOS selections and co-installation). Final-main
[CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/41315639648) and
[MSVC analysis](https://github.com/skyRolly/Anamorph/actions/runs/41315639638)
succeeded. Digest-verified memcheck artifact **13087303676** records both suites
completed, exits zero, zero error summaries (instrumented DSP934/state10987).
Combined local shipping-Clang suites passed **945 DSP / 10,987 state**; legacy
and transition dumps exactly match the retained NR-011 fixtures, and original/
fixed/weakened scope controls still discriminate. Existing GCC14 ABI preflight
failure remains historical and unrepaired; GitHub alert-state access remains403,
so successful CodeQL execution is not a claim that there are zero open alerts.
No detector, negative control, strictness, timeout or repository gate was weakened.
The [integration identity record](nr014-rotary-accessibility/integrated-main.json)
preserves actual run/job states and the verified memcheck digest.

**NR-006 decision:** ADR-0070 is Accepted and implemented on main through #199/#202.
Native shipping compile guards and matching generated-code inspection, atomic
ordering/model controls, concurrent stress, repaint rejection controls and current
CI are complete for their recorded configurations. Representative native push/read
and full-engine/GUI cost measurements, owner acceptance of those costs, and
native scope/FFT visual/editor-lifecycle acceptance remain **Pending**.
The Accepted ADR tracks integration and cost/visual acceptance separately;
TESTING_POLICY's Level5 is a hard release/final-sign-off gate, not an explicit
pre-merge prerequisite. The owner separately approved integration. This records
that authorization without waiving or fabricating the remaining acceptance.

**Continued batch, NR-014:** the available headless component surface establishes
that all 12 existing rotary controls lack an accessibility title. Reuse their
existing visible captions, preserving UI wording, focus routing, parameter/DSP/
state/latency contracts and the accepted rendering path. Add State152: real
attachment identification, metadata, delivered-arrow and modifier routing,
unrelated parameter preservation and Simple→Advanced→Simple editor lifetimes.
The pinned original editor fails36/924 checks; corrected code passes924/924.
Local full suites are **945 DSP / 11,911 state** after this new test. This work is
in [PR #204](https://github.com/skyRolly/Anamorph/pull/204), source commit
`d49736e9a496cfb83db67804a8439daa55200f26`, **not integrated**; its final-head
CI is tracked in that PR, and separate merge authorization remains required. [Evidence and limitations](NR014_ROTARY_ACCESSIBILITY.md).

**Priority/dependency adjustment:** promote this bounded NR-014 correction to P2;
it does not need the deferred NR-003 matrix or unpinned NR-013 host reproduction.
Keep the broader visual, global keyboard traversal and assistive-device audit
pending. NR-006/010 representative measurements are blocked on controlled native
hardware; this shared container is not a substitute. NR-013 remains blocked on a
pinned REAPER/OS reproducer; no speculative refocus change. NR-015 remains Deferred
until a separately authorized disposable Mac and useful selection/co-installation
scope exist. NR-004/005/007 retain recurrence triggers, NR-008/009 their owner/
architecture boundaries, NR-018/019 owner/legal/provisioning gates, and NR-020
unselected product scope. NR-011 and NR-012 are completed/integrated; no reason to
reopen their instruments or impose universal oversampling quality claims.

**NR-021 disposition prepared:** hold the unchanged 0.10.0 draft for publication.
It still points at `4c13688`, not current main, and lacks NR-022 and NR-006 fixes.
Recommend a separately authorized candidate from an explicitly selected integrated
source after remaining native acceptance; neither replacement nor a version number
is selected here. [Candidate comparison and remaining gates](RELEASE_READINESS_0.10.0.md).
Tag `1190e455`→`4c13688`, draft429760301, all 11 assets and version metadata remain
unchanged. Future PR merges and all release operations require new authorization.
NR-003 stays Deferred; missing native metadata and auditions are never invented.

The dated checkpoints below retain their original source/approval scope. Statements
about open PRs, old main or future implementation in those checkpoints are historical;
this section and the live item register govern continuation.

**Investigation checkpoint:** 2026-10-31 UTC; PR #194 merged. **Historical checkpoint status:** #195–#198 integrated with explicit owner authorization; NR-006 ADR-0070 explicitly approved for implementation; native/performance/validation gates remain. NR-011 #200 and NR-012 #201 independently submitted.

## NR-012 parent synchronization — 2026-11-01 (Asia/Shanghai)

Inherited #203 cancellation-evidence correction `a70ba452adea0af8e5209b851ec359f0ade6b9b7`
by additive merge, preserving the prior `c7225be` study head and both histories.
Dependency remains **main ← #203 ← #201**. Alias probe/script/raw data and source
metadata are byte-identical to `c7225be`; no result was regenerated or reclassified.
The earlier successful #201 run41265770494 qualifies that historical head only;
this merge needs fresh CI, recorded in the #201 ledger. Local supervisor, routing,
docs/citations and whitespace checks cover the inherited repair. No PR merge,
auto-merge, release operation or additional roadmap batch is authorized.

## #203 cancellation-evidence review — 2026-11-01 (Asia/Shanghai)

Accepted the reported missing-timeout-artifact finding. The old `!cancelled()`
predicate excluded the very incomplete runs needing evidence. The upload now
uses `always()` with explicit started-step outcomes. The runner atomically
checkpoints partial statuses/logs, preserves completed results and terminates/
joins its child groups on INT/TERM with bounded escalation. Cancellation is
nonzero, never a fabricated pass. `exec` delivers signals to Python. The upload has its own five-minute bound; the sanitizer job cap remains
60 minutes. Server cancellation grace may truncate retention sooner. Hard runner loss
or final forced termination can still prevent upload and remains unavailable
rather than passing evidence.

Local controls cover both suite statuses, real overlap, missing inputs, annotation
forwarding, two signal interruptions/partial journals and child cleanup. Four
wrapper mutants (ignored state result, prefixed annotations, late journal and
serial execution) are rejected; routing checks 15 cases plus three negative
predicates against the actual workflow. See the [budget evidence](CI_MEMCHECK_BUDGET_FOLLOWUP.md).
The prior successful `2c242e5` matrix/memcheck qualifies only that historical head;
corrected-head CI/artifacts are tracked in #203’s discussion. Product/test/build
inputs, detector options and release state are unchanged. Dependency order remains
main ← #203 ← #201; this branch has inherited the additive synchronization.

## Historical NR-012 validation dependency — 2026-11-01 UTC

PR [#201](https://github.com/skyRolly/Anamorph/pull/201) now depends on the
unmerged CI correction [#203](https://github.com/skyRolly/Anamorph/pull/203),
head `2c242e5537636b3c4a0a444030787693bdd8fd1a`. Its original independent-main
head `2d56eac297300a5ac65ad62efd4d17b40ff65055` hit the unchanged 60-minute
sanitizer limit twice. This is a verified validation dependency: the correction
joins the independent suite processes concurrently with identical detector argv,
assertions, warning annotations and job cap. It does not modify the alias probe,
raw 36-row results, DSP/CMake/version inputs or their recorded provenance.
The additive branch merge retains both reviewed parent heads; three documentation
insertion conflicts retain both records. No shared history was rewritten.

#203's complete exact-head matrix, PR merge-check, CodeQL and dependency review
pass. Real memcheck artifact `13065128972` records both child exits/error summaries
zero; memcheck28m06s, sanitizer job36m11s. That evidence is **not** #201's new gate:
fresh final-head CI is required, tracked in the
[#201 ledger](https://github.com/skyRolly/Anamorph/pull/201#issuecomment-6549206340).
Previous cancelled runs remain cancelled. This is not a third unchanged retry or
a timeout/detector/expectation relaxation.

Actual main remains `00de8c7`, after authorized #195→#196→#197→#198 merges.
New dependencies are **main ← #203 ← #201**, **main ← #199 ← #202**;
#200 independently targets main. NR-006's current implementation head is
`89d2d8f32a14a83b756197a1808cbb995aefddaf`: native codegen verified for reviewed
configurations, test-only memcheck pacing repaired, final-head CI running,
representative cost and native visual/lifecycle acceptance still open. #199 and
#200 complete exact-head gates pass. Their current source/validation details are
in the [#202 ledger](https://github.com/skyRolly/Anamorph/pull/202#issuecomment-6549093755)
and the [master handoff](https://github.com/skyRolly/Anamorph/pull/198#issuecomment-6546761558).

All five new PRs remain open and unmerged; no auto-merge or release operation is
authorized. NR-003 remains Deferred; NR-010 needs controlled hardware, NR-013 a
pinned REAPER reproducer, NR-018/019 owner/legal/provisioning decisions. The prior
GCC14 shipping ABI preflight remains failed and alert-state API still returns403.
The unchanged 0.10.0 draft/tag/11 assets/version require a separate release
decision; NR-006 mitigation/risk disposition remains necessary before publication.
Older checkpoints below retain their source/date scope, including the initial
independent-main alias study and pre-implementation NR-006 status.

## CI budget follow-up — 2026-11-01 UTC

Actual main remains `00de8c7796f37d08a338256e01830bb312ba105c` after the
owner-authorized #195→#196→#197→#198 integration. The new PRs remain unmerged:
#199 records owner-Accepted ADR-0070, #202 implements it (current reviewed source
2b2fc50; final-head CI pending), and independent #200/#201 cover NR-011/NR-012. Their full execution
record and stable exact-head ledger are in #202; the older snapshots below
retain their dated historical scope. Architecture approval does not grant
new merges, representative performance/visual acceptance or release permission.

[CI_MEMCHECK_BUDGET_FOLLOWUP.md](CI_MEMCHECK_BUDGET_FOLLOWUP.md) records main’s
repeated 60-minute sanitizer cancellations. The second attempt completed both
zero-failure suites and zero-error memcheck summaries but is still recorded
cancelled. Source-identical #199/#200 retries succeeded; #201 and NR-006’s
native-repaired #202 also exhausted the serial budget. The bounded correction
on branch `ci/parallel-memcheck-suites` overlaps only the independent memcheck
processes and joins both statuses. Commands/options, 60-minute cap, assertions,
strictness and product/build/release inputs stay unchanged. Local orchestration
controls pass; final-head real CI timing/status must be refreshed in its PR.
No merge is authorized. NR-003 remains Deferred, NR-006 performance/manual
acceptance stays open, and prior GCC shipping-ABI failure/403 alert-state limits
retain their exact scope.

**Investigation checkpoint:** 2026-10-31 UTC; PR #194 merged. **Historical checkpoint status:** #195–#198 integrated; #199–#203 open; ADR-0070 owner-Accepted, separate new merge authorization required.
**Repository:** `skyRolly/Anamorph`. **Baseline:** `main` at
`4c136881f245470577d66a7603f15b177ddcf3dc` (PR #193).
**Original investigation scope:** documentation, read-only inspection and existing checkers;
no product or release changes. Later execution is separately authorized as recorded below.

This is the current **forward execution register**. It replaces the forward priorities in
the older product-readiness/global-review roadmaps and the historical residual list in
[RELEASE_READINESS_0.10.0.md](RELEASE_READINESS_0.10.0.md), not their measurements or approvals.
That readiness worklog remains the release execution/history record; the
[engineering-review programme](engineering-review/ENGINEERING_REVIEW_PROGRAMME.md) remains the
historical finding register. Update the NR IDs here as subsequent assignments execute.
Worklogs do not override [source authority](../docs/SOURCE_OF_TRUTH.md), policies or Accepted ADRs.

## Historical authorization and architecture selection — 2026-11-01 (Asia/Shanghai)

**Subsequent owner architecture decision:** the owner explicitly replied
“Approve ADR-0070 for implementation” to PR #199's architecture question,
subject to its native portability/performance/validation gates. ADR-0070 is now
Accepted; the focused atomic-window implementation is recorded below and in
[packet §11](NR006_SCOPE_PUBLICATION_REVIEW.md#11-approved-production-implementation--2026-11-01-asiashanghai).
This is not authorization to merge #199 or a later PR, or operate on a release.
Independent NR-011 [#200](https://github.com/skyRolly/Anamorph/pull/200) and bounded
NR-012 [#201](https://github.com/skyRolly/Anamorph/pull/201) are submitted from main,
with their own validation/review requirements. NR-012 now depends on the independent
memcheck scheduling repair [#203](https://github.com/skyRolly/Anamorph/pull/203).
The approved NR-006 implementation is submitted separately as
[#202](https://github.com/skyRolly/Anamorph/pull/202), based on #199. No new PR is merged.

The owner's new pasted assignment explicitly authorizes merging **#195, #196, #197,
#198**, then NR-006 investigation/technical selection and independent roadmap work.
It does **not** approve a new threading design, later PR merges or release operations.
This section supersedes the earlier pending-merge checkpoints below without rewriting
their historical evidence. NR-003 remains Deferred.

### Actual integration

Refreshed heads, full conversations, reviews, threads, push/PR workflows and
repository merge state before integration. No new reviews or inline threads were
returned. Each exact approved head's mandatory push matrix and PR merge-check
completed successfully; optional review-job and duplicate PR matrix skips were
kept distinct. #195 dependency review and #196 exact-source CodeQL/MSVC also
succeeded. Main branch metadata reported `protected:false`/checks off and rulesets
`[]`; the administrative protection endpoint still returned 403. Merge endpoints
reported CLEAN/MERGEABLE, with no required review decision outstanding. No gate was
changed or bypassed.

| PR | Reviewed head | Actual merge commit | Exact-head Build push / PR run |
|---|---|---|---|
| [#195](https://github.com/skyRolly/Anamorph/pull/195) | `e038f23f8912a8ee591b04bec8062c493ad42052` | `3df74eab68de85cc3db897b551da7333d9868d3d` | [41224491946](https://github.com/skyRolly/Anamorph/actions/runs/41224491946) / [41224494636](https://github.com/skyRolly/Anamorph/actions/runs/41224494636) |
| [#196](https://github.com/skyRolly/Anamorph/pull/196) | `31ae5366eecf60e783e86051b4403df08186288c` | `49958aed942a2e5eefb602e151d4d8c2ac461c41` | [41224607380](https://github.com/skyRolly/Anamorph/actions/runs/41224607380) / [41224612982](https://github.com/skyRolly/Anamorph/actions/runs/41224612982) |
| [#197](https://github.com/skyRolly/Anamorph/pull/197) | `b63dd65f418caab8146b7b441390f45f21fc278a` | `e426cc2f79e3416591ac153c053020d79972b8f6` | [41227858250](https://github.com/skyRolly/Anamorph/actions/runs/41227858250) / [41227862824](https://github.com/skyRolly/Anamorph/actions/runs/41227862824) |
| [#198](https://github.com/skyRolly/Anamorph/pull/198) | `42ebbbc6bce5f68f60d93942f894a63b022f4f39` | `00de8c7796f37d08a338256e01830bb312ba105c` | [41227975494](https://github.com/skyRolly/Anamorph/actions/runs/41227975494) / [41227979254](https://github.com/skyRolly/Anamorph/actions/runs/41227979254) |

Merged sequentially using merge commits and expected-head leases. After each
merge, fetched actual main, checked both parents and exact tree equality with
that PR's reviewed head. Retargeted only the next PR to main; its computed merge
tree equaled its already validated head. No shared history rewrite, conflict,
source correction or duplicate patch application. All four reviewed heads are
ancestors of final main **`00de8c7`**, whose tree exactly equals final #198 `42ebbbc`.
All four are now closed/merged, not merely ready for review.

Fresh integrated local checks: docs self-test **700** / **179** files; citation
self-test **276** / **610** anchors against pre-stack main; whitespace/ancestry/tree
checks; full `MALLOC_PERTURB_=1` suites **945 DSP / 10,953 state**, zero failures.
The prior GCC14 shipping ABI failure at CXXABI_1.3.15 > 1.3.14 remains a historical
failed preflight, not repaired by Clang or by integration. Existing invalid-escape
Python checker warnings remain. Final-main CI is reported separately from head CI.
Final-main Build [41231806213](https://github.com/skyRolly/Anamorph/actions/runs/41231806213)
was in progress at the proposal checkpoint. Its first attempt then hit the
unchanged 60-minute sanitizer limit during Valgrind state tests (ASan/UBSan and
DSP memcheck passed, state memcheck incomplete). Other executed jobs succeeded.
Only cancelled sanitizer job `124628545860` was retried; refreshed attempt status
is in the PR handoff ledger. This is not a final-main pass claim. Proposal-local checks additionally cover 180 documentation files,
610 citation anchors, 742 table rows, new relative links/headings, source/artifact
digests and unchanged production/release inputs.

### NR-006 selection and changed priority

**Priority decision:** promote NR-006's investigation to **P1 / first architecture
batch**, as explicitly requested, because the cross-thread payload violation is
confirmed at source level. This does not establish a supported-host crash or
automatically declare a release-blocking runtime defect. The old NR-011-first
ordering below is historical; NR-011 becomes the independent implementation lane
after the architecture proposal was ready. Architecture approval has since been
granted; NR-011 is submitted as #200 and does not depend on integrating NR-006.

The [expanded research packet](NR006_SCOPE_PUBLICATION_REVIEW.md#6-post-integration-investigation)
reconstructs writer/readers, JUCE OpenGL locking, count/payload ordering, wrap,
oversized pushes and editor/prepare/reset lifetimes. Independent comparison of
atomic samples, packed pairs, owned snapshots, tagged atomics and bounded queue/
seqlock/reclamation variants selects **generation-validated atomic stereo windows**.
[ADR-0070](../docs/architecture/design-decisions/ADR-0070-validated-atomic-scope-windows.md)
is now **Accepted** by the owner's explicit 2026-11-01 implementation approval.
Its complete protocol accepts only exact committed
positions or rejects once, never waits/retries, retains last accepted display,
and preserves serialized JUCE OpenGL reads in the approved implementation. The
affinity amendment applies to that atomic implementation; it grants no exception
to the old plain shared access still on main while #202 is unmerged.

Nonshipping research provides deterministic weaker-contract and order-weakening
controls, concurrent two-reader tagged / one-reader owned stress, Clang22/GCC14
compile guards, bit-preservation controls, and active-canary TSan. Seven-repeat
serial benchmark artifacts/metadata are retained in `nr006-research/`; native
Mac/Windows/ARM performance/guards and representative production costs remain
pending. The subsequent approved implementation is recorded below; no native/
representative-cost/manual acceptance is inferred from local evidence. Original
main scope blob remains `ed24ceab5ced2784d9fe96effdc46f8aeb03f472`.

### Production and independent roadmap checkpoint — 2026-11-01

**NR-006 implemented:** source commit `7f44bdc699d1509b33f5bdd33d1f50fb017a7a56`,
branch `fix/nr006-validated-scope-windows`, based on
Accepted ADR branch #199 `89694f24c940947fbbf70b9f32c07a6d31a3f07b`.
The focused diff is atomic scope storage/protocol, three GUI consumers, regression
surfaces and affected contracts. Main remains `00de8c7`. The approval authorizes
implementation, not this PR’s merge or acceptance of unmeasured production cost.
See [packet §11](NR006_SCOPE_PUBLICATION_REVIEW.md#11-approved-production-implementation--2026-11-01-asiashanghai)
for deterministic original/fixed/weakening controls, genuine production-path
concurrency, 1 MB stack-fixture failure/repair, byte-identical legacy engine dump,
local safety/pluginval/ABI and measured footprint/synthetic cost. Native/performance/
manual acceptance are explicitly pending. Final-source TSan full state **10,980/0**
with all four unchanged suppression entries used, active canary and five scope
probes are now recorded in `nr006-production/validation.json`. The [#202 exact-head
ledger](https://github.com/skyRolly/Anamorph/pull/202#issuecomment-6549093755)
tracks final SHA/CI after evidence-only commits; source commit and initial submitted
head `ee06f355cd8f14d3fd390b1d8627c8a669bc74a8` are historical checkpoints.
The first implementation’s Windows DSP gate subsequently failed before Test52’s
entry banner: seven sibling-scope inline engines exceeded the MSVC stack budget
after the ring grew. The 61 legacy DSP engine fixtures now use scoped heap
ownership with all 554 check expressions/guard scopes retained; local DSP945/0
passes at the same 1 MB limit. Native Windows head `0991b2f` subsequently passed
DSP 941 / state 10,815, confirming the repair; its separate memcheck harness failure
is recorded below. The initial failure is not called an infrastructure flake or
marked resolved solely on push. No new PR has been merged.

| Review unit | Head at submission | Dependency / disposition |
|---|---|---|
| [#199](https://github.com/skyRolly/Anamorph/pull/199) / ADR-0070 | `89694f24c940947fbbf70b9f32c07a6d31a3f07b` | main; owner architecture Accepted, PR integration not authorized |
| [#200](https://github.com/skyRolly/Anamorph/pull/200) / NR-011 | `104f60eb2ee246babba739e989f320d1811f73dd` | main, independent; preserves legacy32 and adds five transition/audio+latency-trace oracles, native CI/review separate |
| [#201](https://github.com/skyRolly/Anamorph/pull/201) / NR-012 | `2d56eac297300a5ac65ad62efd4d17b40ff65055` | main, independent; 36 repeated alias rows support retaining current DSP assertions; no universal/monotonic dB gate justified |
| [#202](https://github.com/skyRolly/Anamorph/pull/202) / NR-006 implementation | source commit `7f44bdc699d1509b33f5bdd33d1f50fb017a7a56`; final head/PR in handoff ledger | depends only on #199; not #200/#201; runtime mitigation unmerged |
| [#203](https://github.com/skyRolly/Anamorph/pull/203) / bounded CI memcheck scheduling | `2c242e5537636b3c4a0a444030787693bdd8fd1a` | main, independent; both existing suites run concurrently with both exits joined, same options and 60-minute cap; exact-head matrix passes |

### Refreshed native/CI findings — 2026-11-01 UTC

This update supersedes the pending snapshots below; the stable
[#202 ledger](https://github.com/skyRolly/Anamorph/pull/202#issuecomment-6549093755)
records the final review SHA and subsequent final-head results without restarting
CI for every evidence update. #199 and #200 exact-head push matrices/analyzers
now pass. #201's second sanitizer attempt is **cancelled**, not a pass; its other
executed mandatory jobs/analyzers pass. Integrated main's second sanitizer job
printed both complete zero-failure suites and zero memcheck summaries, then
GitHub finalized it as **cancelled**. That overall status is not relabeled green.

#202 head0991b2f passed all executed push jobs except sanitizers, and its PR
merge-check plus explicitly dispatched exact-head CodeQL/MSVC passed. Native
Windows fixture failure is closed by the successful full run; macOS ARM/Rosetta
counts are 941 / 10,825 each. Matching Windows PE/PDB and macOS product/dSYM review
verifies the ordered atomic instructions/no hidden lock or RMW fallback in the
scope protocol slices. Source-head/artifact IDs, ZIP digests, debug identities and
six slices are committed in `nr006-production/native-0991/`. Product source is
unchanged by the test-only follow-up. Representative full-engine/GUI/large-block
cost and targeted native visual/lifecycle acceptance remain unperformed.

The sanitizer retry on `0991b2f`, run 41243991217 attempt 2 / job 124704449433, instead
found an introduced **test-scheduling defect**: state 10,980 / 2, with zero memcheck
errors. Busy `yield()` loops can starve the producer/readers under a serializing
checker, violating the suite's existing pacing rule. Local unpaced probes
reproduce the completion failure; other schedules pass. Existing `d2::Pace` now
paces the test's waiting/independent loops uniformly, outside production APIs.
All 27 checks, two readers, million-frame advance, sample assertions and 10-second
bound are retained. Five focused memcheck runs pass; full-suite/TSan and fresh
native CI outcomes are in the #202 ledger. Prior failed/cancelled jobs remain
recorded; no detector, timeout or expected result is weakened.

The recurring serial memcheck budget is separately corrected in #203, final head
`2c242e5`, without changing product/test source, options or the 60-minute cap. All 13
executed final-head push jobs, PR merge-check, CodeQL and dependency review pass.
Actual concurrent memcheck completes in 28m06s, sanitizer job 36m11s: DSP 934 / 0,
state 10,953 / 0, both child exits 0 and ERROR SUMMARY 0. Its raw artifact 13065128972
has verified ZIP SHA256 f8c385315c475ca29ca6de52b1819707fab33267cbee3234bfba2abc29d49ae6.
The wrapper's initial annotation-prefix drift was also corrected: existing FTZ/
allocation-guard warnings remain recognized workflow commands, with control and
mutation coverage. These are observations from one run, not controlled speedup
or representative timing evidence. See the [#203 ledger](https://github.com/skyRolly/Anamorph/pull/203#issuecomment-6551635744).
Its success does not retroactively pass main/#201/#202 or authorize its merge.

**Next:** confirm #202's test-pacing repair on its final mandatory matrix; review
#203 for a separately authorized early integration to address the recurring CI
budget, then refresh affected final-head gates. Complete representative NR-006
cost/visual acceptance and human implementation review. All #199–#203 remain
open/unmerged; dependencies are main ← #199 ← #202, with #200/#201/#203
independently on main. No further integration or release action is authorized.

NR-011’s mandatory push run `41234815844` also hit the unchanged sanitizer time
limit during Valgrind state tests; only cancelled job `124636244763` was retried.
Passing PR-event summary/analyzers do not substitute for the incomplete push
matrix. Exact-head statuses and subsequent attempts must be read from GitHub.
#199 and #201 initial push matrices also reached 60-minute sanitizer cancellation.
#201 printed both full-suite zero failures and zero memcheck errors immediately
before cancellation, but its **job still did not pass**. Only cancelled jobs were
retried, with commands, limits, suppressions and criteria unchanged. #202’s initial
native matrix and manually dispatched exact-head CodeQL/MSVC were running at this
evidence snapshot; its evidence-only final head is tracked in the ledger. The
connector does not expose scanning-alert reads; the direct GitHub API freshly
returns **403**. NR-017 alert state remains unknown, without a clean-alert inference
from CodeQL workflow success.

**Next evidence/decisions:** native final-head CI/codegen, representative NR-006
cost/visual acceptance, then explicit new-PR merge authorization. NR-010 remains
blocked on controlled identified hardware; NR-013 repository issue search found
no pinned REAPER reproducer, so no host-focus fix/claim is invented. NR-003 stays
Deferred. NR-004/005/007 recurrence dispositions and NR-018/019 owner/legal/
provisioning boundaries remain. Release readiness is evaluated separately under
NR-021: unchanged draft still requires NR-006 mitigation/risk disposition before
publication. There is no version/tag/asset/publishing operation.

### #202 rejected-silence paint review — 2026-11-01 (Asia/Shanghai)

Accepted the reported GUI bug independently of the prior green CI. Polling could
commit silence before a paint rejected, then suppress every subsequent silent
repaint. The existing dirty flag now persists until a valid window is painted,
including silent and frozen-publication retries. Seven scheduling assertions in
State 150 use actual repaint invalidations, not unconditional manual recovery.
The old scheduler fails three of 34 focused checks; fixed 34/34, full state
10,987/10,987 and DSP 945/945 pass locally. Retained
[review evidence](nr006-production/REPAINT_RETRY_REVIEW.md) records validation and
the corresponding PR discussion tracks corrected-head CI. No ScopeBuffer protocol,
atomic ordering, audio work or ownership/lifetime contract changed; Accepted ADR-0070
and its representative cost/native visual/implementation acceptance gates remain.

### Release and next actions (historical 2026-11-01 checkpoint)

For unchanged 0.10.0, NR-006 disposition is **requires mitigation or additional
validation before publication**, with a reviewed mitigation or explicit human
architecture/risk disposition required for the source-level policy gap. More clean
runs alone do not legalize it. No field failure rate/crash is established. Existing
tag `1190e455` → `4c13688`, draft 429760301, 11 assets and version stay unchanged;
post-tag NR-022 is not in those assets. Prior owner manual/ADR attestations keep
their original scope. Publication/replacement remains separately unauthorized.

**Next:** complete review corrections and final-head verification for #199–#203.
ADR-0070's architecture selection is Accepted; do not request that decision again.
#202 still needs its native/performance/validation and targeted visual acceptance
gates, including representative cost evidence. #200 contains the bounded NR-011
transition batch; #201 contains the independent NR-012 study and depends on #203.
No later PR may be merged without separate owner authorization. NR-010 needs
controlled identified hardware; NR-013 a pinned REAPER reproducer; NR-018/019
owner/legal/provisioning decisions. NR-004/005/007 recurrence dispositions and
NR-017's unknown GitHub alert state remain unchanged.

### Approval-status review correction — 2026-11-01 (Asia/Shanghai)

Accepted the #199 finding at the former next-action line: the live instructions
contradicted the recorded owner acceptance. Reconciled this section, the NR-006
register/detail and open-decision list with Accepted ADR-0070. Architecture selection
is complete; implementation review, native/cost/visual gates and separate merge
authorization remain. Dated pre-acceptance checkpoints below retain their evidence
and are historical, not current instructions. The #199 discussion records the
correction commit and its exact-head validation.
Local checks: documentation self-test 700 cases / 180 files, citation self-test
276 cases / 610 anchors against main, Markdown tables/relative links and whitespace
clean. Earlier #199 CI qualifies `89694f2` only; corrected-head CI must be refreshed.

## Initial independent alias study / architecture approval — 2026-11-01 (Asia/Shanghai)

The owner authorized and the agent integrated #195 → #196 → #197 → #198 using
merge commits `3df74ea` → `49958ae` → `e426cc2` → `00de8c7`; final main exactly
equals reviewed #198 and retains all four heads. Prior pending-merge snapshots
below are historical. New main CI and future PR checks are separate evidence.

The NR-006 architecture investigation/recommendation is [PR #199](https://github.com/skyRolly/Anamorph/pull/199).
The owner explicitly answered **“Approve ADR-0070 for implementation”**, subject to
its native portability/performance/validation gates. Record human acceptance in
that ADR, then implement the selected generation-validated atomic stereo protocol
in a focused PR. This approves the architecture, not a new PR merge or release.
Production ScopeBuffer remains unchanged at this measurement checkpoint.

Independent NR-011 is submitted as [PR #200](https://github.com/skyRolly/Anamorph/pull/200),
head `104f60eb2ee246babba739e989f320d1811f73dd`; five transition cases and separate
latency traces preserve default 32-row behavior. Native final-head CI remains a
distinct gate. This NR-012 branch is independently based on verified main `00de8c7`.

[NR-012 measurements](NR012_OVERSAMPLING_ALIAS_STUDY.md) now cover actual Drive
through Off/2×/4×/8× with coherent high tones, calibrated folded-bin analysis,
linear/bypass controls, two rates and repeated captures. All 36 observations
repeat exactly locally; no universal alias dB or monotonic-factor assertion is
justified. **Disposition: retain existing behavioral assertions; no DSP fix**.
The new research utility reuses existing built engine/JUCE objects without changing
the build architecture. No production, parameter, latency or release edit.

NR-003 remains Deferred. NR-010 needs controlled identified hardware; NR-013 a
pinned reproducer (a fresh REAPER issue search returned none). NR-004/005/007 retain
recurrence triggers; NR-018/019 owner/legal/provisioning gates remain. NR-017 alert
state is still unavailable, not inferred fixed. The historical GCC14 ABI preflight
failure remains failed. Existing 0.10.0 tag/draft/11 assets/version are untouched;
post-tag NR-022 and new test work are not in those assets. NR-006's publication
mitigation/risk review remains separate from the implementation approval.

## Historical #200 action-control review correction — 2026-11-01 (Asia/Shanghai)

Accepted the reported aggregate-oracle finding: comparing the complete action
schedule with an inert projection does not prove each action matters. Added 57
independent omission replays with unrelated actions and inputs preserved: 54
require changed audio, three masked parameter writes require changed actual
engine adoption without claiming audibility. Granularity is one phase/field,
crossover ramp segment or reset/transport edge; repeated holds/input epochs are
not counted. A final stop and edge-only transport calls expose resume effects.
Legacy 32-row output, record schemas, comparator/latency gates and production
inputs are preserved. See [NR-011](NR011_DSP_TRANSITION_COVERAGE.md) for the census,
compiled negative controls and new source/evidence identities. Five individual
mutants pass the aggregate-only oracle and fail the new named controls.
Local repeated/no-ISA transition comparisons and legacy byte-preservation checks
pass, as do parser162, docs700/180 files, citation276/610 anchors, tables/links and
whitespace. Exact source/log identities are retained in the NR-011 review evidence.

Current dependency order: main ← #199 ← #202, main ← #203 ← #201; #200 is
independent on main. This correction inherits no unrelated implementation. All
new PRs remain open/unmerged; prior `104f60e` CI is historical and the discussion
tracks corrected-head validation. NR-003 remains Deferred. NR-006 architecture
is already Accepted; its representative cost/native visual/implementation gates
remain. GCC14 ABI failure, code-scanning alert-state 403 and unchanged 0.10.0
release objects retain their limitations. No new batch or merge is authorized.

## Historical authorization / independent NR-011 batch — 2026-11-01 (Asia/Shanghai)

The owner explicitly authorized merging #195–#198 and continuing NR-006 research
and independent roadmap work. The four are **Merged / Integrated**, in order:
#195 `3df74eab68de85cc3db897b551da7333d9868d3d`,
#196 `49958aed942a2e5eefb602e151d4d8c2ac461c41`,
#197 `e426cc2f79e3416591ac153c053020d79972b8f6`,
#198 `00de8c7796f37d08a338256e01830bb312ba105c`.
Each actual main tree equaled its reviewed head, and all four heads remain
ancestors of final main `00de8c7` (tree equals #198 `42ebbbc`). Exact-head mandatory
push/PR gates passed before merge; new main CI is separate evidence. Fresh local
integrated suites pass **945 DSP / 10,953 state**. Historical pending-merge
checkpoints below are superseded, not claims about current integration status.

**Priority update:** NR-006 architecture investigation is first/P1 as requested.
The owner accepted ADR-0070 in [PR #199](https://github.com/skyRolly/Anamorph/pull/199).
The selected generation-validated atomic stereo windows/serialized-GUI affinity
are implemented separately in [#202](https://github.com/skyRolly/Anamorph/pull/202).
Architecture selection is complete; implementation, representative cost/native
visual acceptance and merge authorization remain gates. Main/this independent test
branch retain original ScopeBuffer blob `ed24ceab5ced2784d9fe96effdc46f8aeb03f472`.

**NR-011: implemented / Ready for Review.** This independent branch starts from
verified main `00de8c7`; it does not depend on the #199/#202 architecture lane. Added five
bounded transition cases, separate audio/final-engine-latency/latency-trace evidence,
inert/sample/latency controls and an explicit parser suite. Default 32-row output
is byte-identical to the pre-change instrument. The Windows comparison adds a
separate transition A/B gate with optional C; existing GCC/macOS dump self-checks
exercise silent transition controls. No production DSP or threading change.
Detailed validation/limits: [NR011_DSP_TRANSITION_COVERAGE.md](NR011_DSP_TRANSITION_COVERAGE.md).
Native final-head CI and human PR review remain separate; no later PR merge is authorized.

NR-003 stays Deferred; recurrence-triggered NR-004/005/007 remain deferred.
NR-010 still needs controlled identified hardware, NR-013 a pinned REAPER
reproducer, NR-018/019 owner/legal/provisioning. NR-017's unavailable GitHub alert
state remains unknown. The historical GCC14 ABI preflight failure is not repaired
or waived by these tests. Existing 0.10.0 tag/draft/11 assets/version are unchanged;
NR-022 and this batch are post-tag development. NR-006 publication mitigation/
human risk disposition remains separate from earlier manual/ADR approvals.

## Historical review-and-repair handoff — 2026-11-01 (Asia/Shanghai)

**Integration gate:** all four PRs remain open and unmerged. No auto-merge, release
operation, version change or next implementation batch is authorized. This checkpoint
prepares owner review; green CI or earlier ADR/manual approval does not grant merge
permission. Final exact-head CI outcomes and the final #198 SHA are maintained in
the [PR handoff ledger](https://github.com/skyRolly/Anamorph/pull/198#issuecomment-6546761558),
which accompanies this worklog-bearing commit. The dated checkpoints below remain
historical; they are not final-head validation claims.

### Heads and dependency integrity

`main` remains `6ae102ca72d83eb07c0a84d76465b26c457cdc16`.
Review order is **#195 → #196 → #197 → #198**, each PR based on the preceding branch.
Local `archive/review-start-pr195` through `archive/review-start-pr198` preserve the
fetched heads. No shared history was rewritten and no contributor commit discarded.
Each descendant merged its repaired parent; coverage-audit insertion conflicts were
resolved by preserving both entries. Individual PR diffs retain their original scope.

| PR / head branch | Original head | Repaired head / correction |
|---|---|---|
| [#195](https://github.com/skyRolly/Anamorph/pull/195) `docs/roadmap-owner-approval-2026-10-31` | `f64f9d1b3dc53a75eda8b01c4d2935a9284996cf` | `e038f23f8912a8ee591b04bec8062c493ad42052` — ADR/release-history documentation correction |
| [#196](https://github.com/skyRolly/Anamorph/pull/196) `fix/nr022-ab-pending-undo` | `4a431cac2e32493b1d2290fb9fd8d6570b41393f` | `31ae5366eecf60e783e86051b4403df08186288c` — additive parent merge and independent review; implementation retained |
| [#197](https://github.com/skyRolly/Anamorph/pull/197) `docs/nr006-scope-publication-review` | `017a2e458dce498aa647c087361c8b6702c7fbe1` | `b63dd65f418caab8146b7b441390f45f21fc278a` — retained parent/coherence/reader-affinity corrections plus PERFORMANCE_BUDGET drift repair |
| [#198](https://github.com/skyRolly/Anamorph/pull/198) `docs/nr017-diagnostic-inventory` | `ccf1743f2682c9b0946580208b572de0f9790f36` | Review merges `726a964` / `228aa3a`, documentation records and this additive synchronization of #197's final `b63dd65`; exact final head in the linked PR ledger |

### Findings and dispositions

- **#195 ADR table: accept/fix.** Actual row had four cells under three headings,
  rather than the reported five. Restored record/status/effectivity meaning, historical
  acceptance/helper amendment and #175 provenance, with current supersession by Accepted
  ADR-0069/#193. Same-file ADR-0050's unescaped `||` also broke GFM columns; escaped it.
  SOURCE_OF_TRUTH now labels desktop-era acceptance/effectivity as historical.
- **#195 release instructions: accept/fix.** Read-only tag/PR/Release APIs and readiness
  history prove #193 merged at `4c13688` and Release 7 / 41173229942 rebuilt draft
  429760301. Procedure now separates completed operations, current verification and
  future separately authorized release/replacement/publication. Tag/draft/11 assets
  remain untouched; missing human test metadata stays NOT RECORDED.
- **#196 NR-022: preserve implementation.** Reproduced the negative control and reviewed
  adopted coalescer, same-slot no-op, open/settled gestures, owned endpoints, Undo/Redo,
  preset/restore/pending-state and RT/admission boundaries. No additional code fix
  justified; no new synchronization or architecture decision. Details follow below.
- **#197 coherence: accept/fix documentation; defer runtime decision.** Release/acquire
  index publication orders prior writes but does not transfer ownership/protect reusable
  plain samples during a GUI copy. Corrected architecture and binding policy without
  granting an exception to the non-atomic shared-state prohibition. NR-006 stays Ready
  for Review (packet only); no new protocol or Accepted ADR. ScopeBuffer blob remains
  `ed24ceab5ced2784d9fe96effdc46f8aeb03f472`.
  Additional source tracing found `Vectorscope::paint` can read on pinned JUCE's
  macOS/Windows OpenGL thread under the message-manager lock. GUI reads are serialized,
  but the packet's all-message-thread claim was false. Corrected the description and
  recorded its mismatch with the retained policy-affinity rule; no new exception was
  granted. The architecture decision must explicitly resolve both affinity and payload.
- **#198 NR-017: retain dispositions, clarify evidence/reproduction.** Independently
  verified archive digests and all 257 primary-result tuples/multiplicities. Counts,
  ownership and source-context dispositions agree. Added a runnable reproduction recipe
  and clarified primary locations/absent levels versus related SARIF context. CSV,
  scanner settings, warnings and gates remain unchanged. Alert state is still unknown:
  authenticated API returned HTTP 403; no fixed/dismissed/open claim is inferred.

### Validation outcomes and limits

Fresh local environment: retained Debian 13 x86-64, Clang **22.1.8**, pinned JUCE 9.0.4,
Release configuration. This differs from the earlier GCC 14 container. On the unchanged
NR-022 implementation/test inputs: focused control **126 checks / 10 failures** with
exact main processor source; **126 / 0** before/after restoration. Complete suites under
`MALLOC_PERTURB_=1`: **945 DSP / 10,953 state**, zero failures. No expectations or
negative controls were weakened. Both local Clang VST3/Standalone pass the existing ABI
gate: CXXABI_1.3.9 / GLIBC_2.38 / GLIBCXX_3.4.31. The earlier GCC 14 aggregate preflight
still **failed** at CXXABI_1.3.15 > 1.3.14 and its later aggregate stages did not run;
it was not repaired or relabelled by this Clang result. No new aggregate full-preflight
pass is claimed.

Applicable local checks include docs **700** self-tests / **179** files, citations
**276** self-tests / **610** anchors against main and the repaired parent on the
committed tree. An intermediate merge-index check counted repeated unmerged paths
and printed 798; that is not the final committed-tree count. Checks also cover GFM table widths
(with original-defect controls), local links/heading anchors, ADR lifecycle/ancestry,
whitespace and unchanged implementation/CSV comparisons. Realtime **97**, dispatch **52**,
portability **120**, state coverage **110** self-tests and their ordinary scans passed;
release-note self-test/check passed. Existing Python invalid-escape SyntaxWarnings remain
unchanged. Locked Linux pluginval at strictness **10** completed deterministic ×3 and
randomise ×3, all six passes on their first attempts. The linked ledger records the
final verification alongside the exact PR heads.

**Exact-head CI at this recording step:** #195 push
[41224491946](https://github.com/skyRolly/Anamorph/actions/runs/41224491946) and PR
[41224494636](https://github.com/skyRolly/Anamorph/actions/runs/41224494636) are in progress;
dependency review 41224494633 succeeded. #196 push
[41224607380](https://github.com/skyRolly/Anamorph/actions/runs/41224607380) and PR
[41224612982](https://github.com/skyRolly/Anamorph/actions/runs/41224612982) are queued;
exact-head manual [CodeQL 41224608045](https://github.com/skyRolly/Anamorph/actions/runs/41224608045)
is queued and [MSVC 41224610787](https://github.com/skyRolly/Anamorph/actions/runs/41224610787)
is in progress. #197 push [41224708753](https://github.com/skyRolly/Anamorph/actions/runs/41224708753)
and PR [41224714388](https://github.com/skyRolly/Anamorph/actions/runs/41224714388) are queued.
#198's final-head runs begin after this commit is pushed; the ledger records their
IDs and final observed states. Pending jobs are not passes; same-repository PR event
skips do not replace the push matrix. No CI configuration/gate was changed. Analyzer
filters exclude these stacked/doc-only updates, so #196's existing manual workflows
were dispatched at its repaired ref. Descendants have identical implementation/test inputs.

The subsequent reader-affinity trace added documentation-only #197 commit `80f5075`
and its additive #198 synchronization. The earlier #197 run IDs above describe the
`57e11d0` checkpoint and must not be presented as final `80f5075` results. Final #197
and #198 run IDs/states are recorded in the linked ledger after this push; no source
or test input changed and no new runtime/native experiment is claimed by that trace.

The original #196 Build 41216103432 and analyzer runs 41217038192/41217041554 are now
completed/success, including formerly pending ARM macOS/sanitizers/CodeQL. These are
refreshed historical outcomes, separate from the repaired heads above. Branch-protection
API access is HTTP 403; repository ruleset listing is empty, which does not establish
that branch protection is absent. No required check is bypassed. Review/inline-thread/
conversation APIs were empty initially and must be refreshed after PR updates; only
evidence-supported dispositions may be reported resolved.

### Owner review and continuation

The documentation/inventory corrections and retained NR-022 fix are prepared for
human review; pending/failed mandatory CI remains an approval blocker until verified.
#197 is reviewable as an investigation packet, not a fixed concurrency implementation.
The NR-006 architecture decision is separate from approval to merge this documentation.
Existing real-machine attestation is preserved for its original candidate; no new
manual result is invented or assigned to NR-022.

After an explicit owner decision, refresh states/required checks and integrate only
the authorized portion in order **#195 → #196 → #197 → #198**. No integration into main
is claimed here. Reconcile the actual main tree/worklog before starting any later
implementation. **NR-011 remains the proposed first batch after authorized integration**:
bounded differential DSP transition tests with old/new and liveness controls. NR-003
stays Deferred; NR-006 stays gated; NR-010 needs identified quiet hardware; NR-013 needs
a pinned reproducer; NR-018/019 remain owner/legal/provisioning work. Further execution
awaits explicit owner merge authorization.

## PR #197 review disposition — 2026-11-01 (Asia/Shanghai)

**Accepted and corrected:** release/acquire publication of the ScopeBuffer index
orders prior writes, but gives the reader no ownership of reusable plain arrays.
The producer can overwrite storage while `readLatest` copies it; stable stereo
pairs, coherent blocks/windows and race-free access are not guaranteed. Corrected
THREADING_POLICY's unconditional claim and communication row alongside THREAD_MODEL;
the prohibition on unsafe non-atomic sharing and all RT/Architecture Review gates
remain binding. This records an unresolved implementation gap, not a new exception.

NR-006 remains **Ready for Review (packet only)**. The existing options/recommendation
and validation surface are retained in [its packet](NR006_SCOPE_PUBLICATION_REVIEW.md).
The owner must select the best-effort versus whole-window contract and approve the
corresponding architecture/ADR before runtime implementation. Existing general ADR
approvals and earlier manual testing do not choose this future design. ScopeBuffer
blob `ed24ceab5ced2784d9fe96effdc46f8aeb03f472` and all implementation/tests are unchanged;
single-thread DSP Test 61 cannot prove concurrent payload safety.

**Additional finding from the final call-site trace: accepted/documented.**
`Vectorscope::paint` reads the ring; pinned JUCE 9.0.4's OpenGL rendering thread can
execute that component paint under its message-manager lock on macOS/Windows.
GUI reads are serialized, but not all message-thread-affine. Corrected the
THREAD_MODEL/packet claim and recorded the existing mismatch beside the policy's
retained literal reader-affinity prohibition. That GUI lock never excludes audio
overwrites. NR-006's owner-reviewed ADR must explicitly resolve affinity as well as
payload ownership/coherence; no runtime change or new policy exception was enacted.

**Performance-contract follow-up — 2026-11-01 (Asia/Shanghai): accepted and corrected.**
The owner flagged PERFORMANCE_BUDGET's unconditional whole-committed-block claim.
Re-reading `ScopeBuffer::pushBlock/readLatest` confirms the conflict with NR-006's
later-overwrite exposure. The same file's Wave 4 explanation repeated that false
premise and is corrected too. The row now specifies fixed 16384-frame storage and
copy work bounded by the valid block/request size and capacity, constant per copied
frame; one index publication does not establish coherent or race-free snapshots.
Historical segmented-copy measurements and all runtime/policy/architecture gates
remain unchanged. Updated the packet/coverage audit; source blob remains
`ed24ceab5ced2784d9fe96effdc46f8aeb03f472`. Commit `b63dd65` records the repair on #197;
this additive #198 merge retains both coverage entries and the complete parent history.
Fresh documentation checks: 700 self-tests / 178 files on #197, 179 on #198; citation
checks: 276 self-tests / 610 anchors against the relevant repaired parent and main.
Table/link/anchor/whitespace and unchanged-source checks also apply; the linked PR
ledger records the final merge SHA and exact-head CI. Earlier #197/#198 CI snapshots
above are historical and cannot certify these new heads. No runtime tests/benchmarks
were rerun for this documentation-only correction or claimed as fresh results.
No merge authorization was supplied. NR-003 stays Deferred; NR-006 remains gated;
NR-011 and all release operations remain unstarted.

## PR #196 independent review — 2026-11-01 (Asia/Shanghai)

**Disposition: preserve the implementation.** `abSwitchToAdopted` polls the existing
coalescer after same-slot refusal and before the outgoing slot's `syncCommitted`
reset. Both switch APIs reach it after existing restore admission. The adopted helper
does not drain again or introduce an audio call, lock, atomic ordering or callback
route. It respects open gestures/transactions and records the existing owned-parameter
endpoints; Undo/Redo, preset flush and restore-cleared histories keep their contracts.
No new architecture decision or product correction was justified by this review.

Fresh deterministic negative control in the retained Debian 13 environment, Clang
22.1.8 Release: State 149 with **exact `origin/main` PluginProcessor.cpp** and current
tests fails **10/126**; restoring the reviewed processor passes **126/126**, before
and after the control. No sleeps, expectation changes or source changes were kept.
The test covers explicit/toggle switches, repeat cycles, independent histories, exact
step counts, same-slot no-op, empty gestures and post-gesture host automation.
The full state suite retains preset/restore/pending-state and deferred-command
boundaries. Source inputs remain identical to reviewed source head `4a431ca`.

Refreshed historical CI: Build 41216103432, merge-check 41216269049, CodeQL
41217038192 and MSVC 41217041554 are now **completed/success**, including the formerly
pending ARM macOS and sanitizers. This refresh does not certify a later head: the
additive parent-sync/review commit must receive its own Build/merge-check, and the
existing analyzer workflows will be dispatched on its exact ref without changing
their filters. Preserve the historical rejected GCC 14 ABI preflight; a new Clang
result cannot convert it into a pass. No owner real-machine approval is assigned to
this new code, and no merge or next roadmap implementation is authorized.

## PR #195 review disposition — 2026-11-01 (Asia/Shanghai)

Owner handoff findings accepted with two precision corrections: the malformed ADR-0065
row contains **four**, not five, cells under three headings; RELEASE_PROCESS's obsolete
paragraph refers to the Linux correction context rather than naming #193 explicitly.
Both defects are real. The index now preserves historical acceptance/helper amendment,
PR #175 implementation and supersession by Accepted ADR-0069/PR #193 in the intended
columns. A same-file audit also found and escaped ADR-0050's pre-existing `||` table
separator. SOURCE_OF_TRUTH now labels its older desktop effectivity as historical.

Release instructions now distinguish completed #193 merge at `4c13688`, Release 7
run 41173229942 and draft 429760301 replacement from current verification and future
authorized operations. Fresh PR/tag/run/release APIs confirm that history, all 11
assets and unpublished status; no rebuild or release modification was performed.
Historical approval/manual records remain intact. NR-003 remains Deferred.

At review start all four PRs had no submitted reviews, inline threads or conversation
comments through the GitHub APIs; the owner's findings are tracked here regardless.
Existing heads `f64f9d1` → `4a431ca` → `017a2e4` → `ccf1743` were preserved locally.
Repairs are additive and descendants will merge their updated parents without
rewriting shared history. This branch's review correction commit identifies its head;
final stack heads/CI evidence will be recorded in #198's handoff and PR discussions.
All four PRs must remain open and unmerged. No auto-merge, release operation or next
implementation batch is authorized; explicit owner merge authorization is required.

## Historical execution — owner decisions recorded 2026-10-31 (Asia/Shanghai)

Execution base: `6ae102ca72d83eb07c0a84d76465b26c457cdc16` (merged PR #194);
product/test/packaging/build/workflow inputs equal the investigated `4c13688` candidate.
The owner explicitly confirms all relevant ADRs manually approved and real-machine
testing manually completed and approved. This is the authority for NR-001/002 closure.
ADR-0069 becomes Accepted; ADR-0065 remains Superseded. Other existing ADR lifecycle
states are preserved; no unwritten future architecture is pre-approved.

**NR-001 Completed; NR-002 Completed; applicable NR-016 Completed** in the owner-decision
review branch. Integration is pending human review/merge. Real-machine results are
recorded as owner-attested; actual test dates, hosts/versions, hardware, format/device,
individual outcomes and selected tested-artifact hashes remain NOT RECORDED.
**NR-003 Deferred** by explicit owner instruction; no unexecuted matrix case is passed.
These decisions supersede the initial missing-approval/manual-evidence observations below.

NR-022 is now confirmed, implemented and locally validated on its separate review branch
(source correction `0e5e644`, review head `4a431ca`); remaining native/analyzer CI and
human PR review are pending. NR-006's architecture packet is Ready for Review and
NR-017's source-bound static-diagnostic inventory is Completed. Neither approves a new
threading protocol. NR-011 is the next independent headless implementation increment.
NR-004/005/007 retain their recurrence triggers. NR-013 still needs a pinned reproducing
REAPER environment; the general real-machine attestation does not prove that specific
reported focus failure fixed. NR-018/019 owner/legal/provisioning blockers remain.
No PR merge, tag change, release modification or publication is authorized.

## 1. Recommendation

Hold the already-built 0.10.0 draft unchanged. It predates the integrated ScopeBuffer,
Undo, callback-lifetime and B2 corrections, as well as JUCE 9.0.5. NR-021 recommends
a separately selected source and candidate identity under owner authorization, with
candidate-specific automated, compatibility and applicable human acceptance evidence.
Current-source CI does not validate the older draft's bytes.

PR #211/#212 and the B2 implementation #222 are integrated, alongside #207–#210.
NR-026/KI-035 is resolved within the tested surviving-processor component contract;
native DAW behavior and simultaneous processor destruction remain unmeasured.
Investigate another product change only when new reproducible evidence justifies it.
Native/manual/hardware execution is owner-deferred for this round; preserve the
[package](NATIVE_VALIDATION_PACKAGE.md) and outstanding acceptance. Do not request
native inputs. NR-013 still requires a pinned host reproducer and NR-015 useful
scope/authorized isolation when resumed. NR-018/019/020 remain owner-dependent.
Stable NR IDs include decisions and investigations, not just bugs.

## 2. Verified baseline

This section preserves the original 2026-10-31 release/investigation snapshot.
The opening current execution register supersedes its main/PR/approval statuses.

### 2.1 Repository, versions and release identities

Evidence [Verified]: fresh `git fetch origin --prune --tags`, GitHub repository/PR APIs,
authenticated Releases REST listing, annotated tag object, downloaded manifest and assets.
API/read-only evidence was collected on 2026-10-31; these are snapshots, not permanent claims
about a mutable draft.

| Surface | Observed state |
|---|---|
| Default branch / head | `main` / `4c136881f245470577d66a7603f15b177ddcf3dc` |
| Source version | `project(Anamorph VERSION 0.10.0 ...)` in `CMakeLists.txt`; empty `[Unreleased]`, dated `[0.10.0] — 2026-10-30` in `CHANGELOG.md` |
| Dependencies / language | JUCE 9.0.4, immutable `3fb5cbc0340758596dac39f7c8de47d562b4896e`; C++23; pluginval 1.0.4 content-locked through `scripts/pluginval-release.json` |
| Current annotated tag | `0.10.0`, object `1190e455c7c3a1b97bd4262360fdbeb8cea3c5b0`, peels to the baseline; tagger date 2026-10-31 05:35:42 UTC |
| Current 0.10.0 release | ID **429760301**, title `Anamorph 0.10.0`, `draft=true`, `prerelease=false`, `published_at=null`, target commit = baseline; [draft URL](https://github.com/skyRolly/Anamorph/releases/tag/untagged-5c0f02d1d702f1d4bf30) |
| Current release build | [Release run 41173229942](https://github.com/skyRolly/Anamorph/actions/runs/41173229942), About build **7**; manifest timestamp 2026-10-31 06:17:41 UTC |
| Older version | Annotated `0.9.9` at `c4f390f9cccaa9551d680cb1305fa4a669b24587`; release ID 419665361 is also Draft, `published_at=null` |
| Other tag | `archive/recovery-0.10.0-draft-assets-20261031` is a recovery reference, not a later product version |
| Publication | The authenticated listing contains two releases, both drafts. No published GitHub Release or version superseding 0.10.0 was observed. A dated changelog/tag alone does not mean publication. |

The current tag annotation explicitly records replacement of draft 429645975 and tag object
`13e59971da17aa68adb67400798dc02c94d7dac7` after manually merged PR #193. The readiness worklog's
P1 draft 428664381 / source `b085c87` / Release 5 is **historical**, not the current candidate.
The archived original and P1 JSON records remain provenance, not current release metadata.
This assignment observed those later operations; it did not perform or authorize them.

### 2.2 Recent integration and review state

Evidence [Verified]: GitHub metadata confirms all rows below merged into `main`; ancestry was
checked locally. No open PRs or issues were returned by repository-scoped searches. Issue-only
search also returned no historical issue records. Worklogs, rather than issue tickets, carry most
of this project's backlog. Fifteen relevant recent PRs were checked for review threads:
#193, #192, #191, #190, #189, #188, #187, #186, #185, #184, #183, #182, #181, #178, #177;
each returned an empty thread list. Conversation retrieval for #193/#191/#189 was also empty.
This establishes no unresolved GitHub thread in that inspected set, not universal design approval.

| PR / main merge | Result and present disposition |
|---|---|
| [#193](https://github.com/skyRolly/Anamorph/pull/193) / `4c13688` | Linux legacy desktop cleanup removed; preservation is current behavior |
| [#191](https://github.com/skyRolly/Anamorph/pull/191) / `cf51bc3` | Linux VST3-only installer, executable-mode/package/native gates; its legacy-cleanup feature was superseded by #193 |
| [#192](https://github.com/skyRolly/Anamorph/pull/192) / `16caf34` | Three CodeQL action pins updated to v4.39.1 |
| [#189](https://github.com/skyRolly/Anamorph/pull/189) / `2e578c3` | Bounded native Intel AU investigation/controls; no product fix; RISK-017 retained |
| [#190](https://github.com/skyRolly/Anamorph/pull/190), [#188](https://github.com/skyRolly/Anamorph/pull/188) | Reconciled the earlier P1 draft's completion; later Linux rebuild now supersedes that candidate |
| [#187](https://github.com/skyRolly/Anamorph/pull/187) / `b085c87` | Non-finite snapshot/display/restore-window and nested-restore commit fixes, Accepted ADR-0067/0068 |
| [#185](https://github.com/skyRolly/Anamorph/pull/185) / `a5973c6` | Release caller permission startup failure repaired; later normal Release runs succeed |
| [#183](https://github.com/skyRolly/Anamorph/pull/183), [#182](https://github.com/skyRolly/Anamorph/pull/182), [#181](https://github.com/skyRolly/Anamorph/pull/181) | Native macOS icon correction; strict Windows dump parsing; pluginval acquisition/cache integrity implemented |

### 2.3 CI, failures and what a green result means

Evidence [Verified]: workflow source, latest job/step APIs and selected failure/current logs.
Latest baseline [Build & Validate 41167465458](https://github.com/skyRolly/Anamorph/actions/runs/41167465458)
has 13 successful executing jobs and three expected skips (PR merge-check and optional macOS
selection/co-installation consumers). Baseline [CodeQL 41167465482](https://github.com/skyRolly/Anamorph/actions/runs/41167465482)
and [MSVC analysis 41167465497](https://github.com/skyRolly/Anamorph/actions/runs/41167465497)
also succeeded. Release 41173229942 has 15 successful jobs, including metadata validation and
draft creation, and the same three expected skips.

The reusable Build workflow covers Linux Clang shipping builds, Windows/MSVC, universal macOS,
native Intel macOS, GCC LTO, ASan/UBSan/Valgrind, RTSan, TSan, seeded state fuzzing, docs/source
checks and Windows AVX2 differential output. The macOS cross-slice numerical report is explicitly
non-blocking; it must not be cited as a cross-architecture identity guarantee. Ordinary VST3
pluginval on all platforms and AU on ARM/native Intel remain blocking at configured strictness
**10**, deterministic and randomized, three passes per group. The current Release Linux log
records **945 DSP / 10,827 state checks, zero failures**, also exercising State 146–148.

The seven workflow files are `build.yml`, `release.yml`, `codeql.yml`, `msvc.yml`,
`dependency-review.yml`, plus the dispatch-only `rosetta-scope.yml` and
`au-teardown-diagnostic.yml`. The latter two are diagnostic consumers, not substitutes for the
normal build. A sample of the latest 300 runs (2026-10-26 09:26:23 through 2026-10-31 05:35:46 UTC)
contains 252 success, 33 cancelled, 14 failure and one startup_failure. It includes experimental
branches/controls; **it is not a product reliability rate**. Cancellation is not a defect count.

| Failure evidence | Current interpretation |
|---|---|
| [41005362987](https://github.com/skyRolly/Anamorph/actions/runs/41005362987), native Intel AU randomise, job 123898933769 | Post-SUCCESS `bad_function_call` / exit 9; recurring diagnostic captures on macOS 15/26. Root cause unresolved, owner permits occasional CI failure; NR-004. Every ordinary macOS crash still fails immediately. |
| [40953216526](https://github.com/skyRolly/Anamorph/actions/runs/40953216526), job 123726496183 | ARM display oracle expected `-0.0 dB` where the specified NaN default formats `0.0 dB`; corrected in PR #187. Current gate passes; do not reopen the fixed parameter defect. |
| [40880140543](https://github.com/skyRolly/Anamorph/actions/runs/40880140543), job 123469156120 | 16pt macOS icon comparison failed on an intermediate #183 head; current native generator/staged icon gates pass. Completed work. |
| [40599339270](https://github.com/skyRolly/Anamorph/actions/runs/40599339270), job 122523254764 | Rosetta Test 69 floating equality failed; current test requires literal +0 bits with negative controls. Historical comparison cause remains unknown; separate from Test 61 and AU teardown. NR-007. |
| [40221042187](https://github.com/skyRolly/Anamorph/actions/runs/40221042187), outside the 300-run sample | Rosetta Test 61 newest-frame assertion failed; captured printout does not establish cause. Current runs pass; NR-007 retains the original record. |
| [40349275028](https://github.com/skyRolly/Anamorph/actions/runs/40349275028), 40338130238, 40323699873 | Bounded Rosetta debugger attach/cleanup failures; not evidence of a DSP fix or a justified test waiver. NR-007. |
| Original Release startup_failure / PR #185 | Static nested-workflow permission mismatch repaired, with routing liveness controls; subsequent releases run normally. Closed, not a new blocker. |

Code-scanning alert-state retrieval still returns **HTTP 403, “Resource not accessible by
integration”**. Workflow success does not prove zero diagnostics. Historical SARIF counts in the
P1 worklog are not today's open-alert count; NR-017 must obtain/triage current evidence.

### 2.4 Installation, packages and actual downloaded bytes

All **11** assets of draft 429760301 were downloaded read-only. Sizes and SHA-256 values match
the GitHub asset API digests. The nine payload/document assets also match both SHA256SUMS and
the manifest; the two index files have independent API digests. No installer was run on this
workspace. Full hashes are preserved here so evidence survives a future mutable-draft replacement.

| Asset | SHA-256 |
|---|---|
| `Anamorph-0.10.0-Linux.zip` | `033188e31a1d53c78141cbfdf15f19e4b3c99cb439cb97104df088219c3ad9a3` |
| `Anamorph-0.10.0-Windows.zip` | `beef3082c9bc83b320d67ed456292134292a44ccf809b4c6b2a4f08210075c22` |
| `Anamorph-0.10.0-Windows-Installer.exe` | `cfb47d01ff00bb6c26fff4ffb377a69fd6065313a5115dc186e8b7ac52b6b46e` |
| `Anamorph-0.10.0-macOS.zip` | `80f90e98af5b80f0ba0d527159724540a0a3c434c4cd8c0bc11287eec18c7dd0` |
| `Anamorph-0.10.0-macOS.pkg` | `75a458f212375e45311459351f4e1f923c6093fe4650df4f17f3b902f70a47ca` |
| `Anamorph-0.10.0-UserManual.md` | `074ff9c913aa1bfe12fa21e0e805ee044a6ff24d76781b060df34ac5e3de5610` |
| `Anamorph-0.10.0-NOTICE.txt` | `ffc0e6d6e3dbce4355325805f50e25d8a5b6322e0a52143304a988de403be7f2` |
| `Anamorph-0.10.0-THIRD_PARTY_LICENSES.md` | `47f623c519505dc9c7ba02ba27c8f360c19b67f7633a3e56e2714f7a69ddf081` |
| `Anamorph-0.10.0-SUPPORT.md` | `00ebf8f6ebc80888a999cee28b500f4f11d132b06b19a12fd3e3fa86cdd9dd92` |
| `RELEASE_MANIFEST.txt` | `b61646ee91443d55e0e18e33f0db948c6f9982c0a5a3b8723f4d321ed7570beb` |
| `SHA256SUMS.txt` | `5531e19b4ab20a3781aa0fcc40fddd8334c92fb702ba77d116287180263d86d1` |

Evidence [Verified]:

- **Linux:** ZIP contains exactly the intended top-level VST3, portable `Anamorph`, two entry
  scripts and INSTALL.txt. Both scripts and both ELF payloads have 0755 archive modes; script
  and INSTALL bytes match baseline source. Existing package checker self-test/staged check pass
  on an extracted scratch copy with archive modes restored. Existing ABI checker/self-test pass:
  CXXABI_1.3.9 / GLIBC_2.38 / GLIBCXX_3.4.31 (within its declared floors). Native artifact
  [13031478194](https://github.com/skyRolly/Anamorph/actions/runs/41173229942/artifacts/13031478194)
  SHA-256 `84c82843a5a1f1523f7d8a0cfeb55be8900a446c94fed17e65904e475f416497`
  was independently downloaded/inspected: exact baseline source, **17 tests / 0 failures / 0
  errors**, real UIDs and sudo in private mount/PID/network roots, no user namespace or security
  setting changes, `customer_archive_eligible=true`. All six staged-file hashes match the ZIP.
  The current scripts install/remove VST3 only and leave **all** legacy launchers, icons,
  receipts, journals and old installed/staged Standalone copies untouched. Do not resurrect
  #191's cleanup test or infer that manual stale-launcher removal has occurred.
- **Windows:** actual release EXE/ZIP digests verified; baseline Release job's install/reinstall/
  uninstall and icon gates passed. Downloaded evidence artifact
  [13032576591](https://github.com/skyRolly/Anamorph/actions/runs/41173229942/artifacts/13032576591),
  SHA-256 `d70d68fca05e087cec39cbaddc4ec0cd6343e75fcb12b1b3f647b81e08e0cf01`,
  records no failure across VST3-only, Standalone-only and combined configurations, native-copy
  equality, stable uninstall icon, and unmanaged-file preservation. This is isolated native
  installer evidence, not a SmartScreen/GUI/DAW certification.
- **macOS:** downloaded ZIP plists report 0.10.0 and `tech.rolly.anamorph` for app/AU/VST3.
  Universal-bundle/native-Intel conformance and icon/dSYM gates pass. Downloaded installed-receipt
  artifact [13032568029](https://github.com/skyRolly/Anamorph/actions/runs/41173229942/artifacts/13032568029),
  SHA-256 `5fb91eab4c80d752404dc4c4513f4a5a79f56106cab0c2aa3e27b8a17fb38685`,
  records baseline source, macOS 26.6.2/arm64, **the exact downloaded PKG digest**, three canonical
  component receipts, no failure and payload hashes. It explicitly says default-full only,
  sibling count 0, `both_product_coinstallation_tested=false`. Selection/upgrade/moved-copy and
  real two-product coverage remain separate (NR-015). macOS removal follows documented manual
  bundle removal; no missing generic uninstaller is asserted.

The first CLI CI-artifact redirect returned HTTP 403; the GitHub connector successfully retrieved
all three evidence archives and their digests were checked. This did not block the investigation.
Release assets downloaded successfully through the normal authenticated route.

### 2.5 Supported contracts and current source inspection

Evidence [Verified]: `CMakeLists.txt`, `PluginProcessor.cpp`, `PluginParameters.cpp/.h`,
`PresetManager.cpp`, `XmlBoundary.h`, `dsp/ScopeBuffer.h`, DSP/state tests, and the linked policies.

- VST3 + Standalone on Linux/Windows/macOS; AU additionally on macOS. Stereo→stereo and
  mono→stereo are negotiated; mono→mono, AAX, Linux ARM and Windows ARM remain **Not Supported**,
  not defects to fix. x86-64 Haswell/Excavator AVX2 floor and Linux ABI floor are deliberate.
  `prepareToPlay` primes current parameters before preparation; `processBlock` duplicates mono,
  uses `ScopedNoDenormals` and passes fresh snapshots between bulk-completion reads.
- `src/dsp/` is unchanged from tag 0.9.9. Tests cover transparent/default and Mix-0 nulls,
  serial post-Mix Mono Maker/post-output Solo, oversampling factor latency and skipped-wrap delay,
  wrap crossfades, discrete transitions, rapid bulk swaps, oversized host blocks, NaN self-heal,
  Level Match/AB/re-prepare and host reset. No new bypass, latency, channel-layout or signal-order
  regression was established. This is not an exhaustive proof for every DAW/audio stimulus.
- `ParamPointers::toEngine` substitutes immutable declared defaults for non-finite raw values,
  retaining sequentially consistent loads; State 146/147 cover ingress/readback/audio/lifecycle
  and raw-restore windows. `latencyDeliveryIsSafe` and restore application scopes commit metadata
  before callbacks; the pending-restore drain rechecks callback publication (State 148).
  RISK-009's remaining lock reachability is not the fixed F9 metadata bug.
- Preset writes use `writeTextVerified`: hidden temporary, explicit stream status/size checks,
  then replacement before selecting the saved preset. Byte/document boundaries and deferred
  command completions are already covered. No current lost-save/false-success defect was
  established. The outstanding Save Preset **focus report** is NR-013, not evidence of data loss.
- No current allocation/lock/IO violation was established on the inspected audio path. Static
  reachability checks, the process allocation guard, RTSan canary/engine lane and state TSan
  probes exist. They do not prove every wrapper, GUI-reader or supported-host interleaving safe.
  ScopeBuffer's plain sample arrays and unacknowledged next overwrite retain the specifically
  documented cross-thread issue (NR-006).
- GUI open/close/gesture/Undo coverage is substantial; it is not absent as the 0.8.13 roadmap
  once said. REAPER refocus, platform visuals and accessibility need real interaction evidence;
  no accessibility failure is inferred merely from an absence of custom handler declarations.

## 3. Reconciliation: completed, retained and obsolete work

| Historical item | Verified current disposition / evidence |
|---|---|
| KI-029 / non-finite processor semantics | **Completed**, PR #187 / ADR-0067, State 146/147; numeric NaN writer fix also retained in State 142/INC-014. Never confuse this reused ID with the earlier fixed preset-baseline KI-029. |
| F9 nested restore metadata tail | **Completed**, PR #187 / ADR-0068 / State 148; RISK-009 lock residual is separately NR-005 |
| F10 nested band-move mouse release | **Completed**, PR #168 / State 143 / ADR-0050; no second replay should be added |
| F1/F5/F6 parser/fuzz/probe vacuity; F2/F3/F4 reset/tail/preset IO; F8/F11 transitions; F12 dispatch; F13 match cases | Completed portions are traced by the global-review R4–R7, NONFINITE_PARAMETERS_AND_F13 and STATE_HOST_HARDENING worklogs and current regression functions. Old “investigate next” labels do not reopen them. Remaining explicit coverage/scope decisions map to NR-005/006/008/009/011/012. |
| KI-010/013/027/028; RISK-003/007/011/014/016 | Closed as documented in KNOWN_ISSUES/FUTURE_RISKS and current tests/ADRs: gesture/physical release, latency dispatch, tags, state ownership, undo, parser bounds and fuzz seeds. Do not copy their historical open labels into new assignments. |
| No installer, no user docs/support, no dSYM, floating pluginval, no dump harness | **Obsolete backlog**: current packaging, docs/user, SUPPORT/bug template, native dSYM gates, PR #181 and `tests/dsp_dump.cpp` exist |
| Linux desktop publication and migration cleanup | **Superseded intentionally**, PRs #191/#193; retain portable Standalone and all legacy desktop resources. Neither automatic cleanup nor Linux desktop integration is proposed here. |
| Golden stored waveform | **Retain rejection**, RELEASE_HARDENING_PLAN RH-F4 and TESTING §Gaps: conflicts with permitted Class-B changes. Extend differential tests, not a frozen cross-platform audio hash (NR-011). |
| Fast split-drag FM, masked multiband cold start, pre-0.9.1 identity break | **Retain as-is** (KI-012/001/016, ADR-0015/0023): chosen contracts, no new contradictory evidence |
| Extreme finite-input Level Match memory | **Retain pending product decision**, R7 §C3 / ADR-0007: a very loud finite burst before a saturating Drive produces a real dry/wet energy difference remembered by the matcher. No input clipper/outlier rejection is approved; do not reinterpret this as the fixed non-finite-parameter bug. |
| RISK-012/013 undo scope | Preserve the shipped-format closure and accepted raw-store scroll-grouping residual. They do not establish that every unrelated A/B pending-step candidate is closed; NR-022 verifies that separate path. |
| Per-user/system coexistence, moved macOS copies, AVX2/Linux floor | **Retain/document**, KI-021/022/023/026. Do not remove other copies, lower floors or broaden support incidentally. |
| Tooltip fixes awaiting visual retest, async-resize tear, macOS repeat keys, popup double-click/app-switch/cross-instance limitations | Carry as low-priority manual triage/accepted external constraints under NR-014. They are not confirmed new regressions; do not invent JUCE patches or replace accepted Linux CPU rendering. |
| Performance waves/idle gates, premature wrapper extraction | Retain measured decisions; reopen optimization only after NR-010 identifies a real target. File size alone does not justify architecture churn. |

**Historical drift inventory, now reconciled by NR-001/016:** README/readiness/source-of-truth formerly described the older
P1 draft or Linux work still in review; ADR-0069/index still say Proposed despite #193's owner merge
and subsequent rebuilt tag. `COMMERCIAL_STATUS.md` still says 0.9.10/in places 0.9.9 and “first tag
not yet cut”; REPOSITORY_MAP has an older ADR-0065 pending sentence. RELEASE_HARDENING_PLAN still
describes committing a now-committed dump harness and reserves old future ADR numbers. These are
documentary conflicts, not permission to accept ADRs or change legal terms. This PR adds current
navigation/baseline notices; NR-001 and NR-016 handle the remaining explicit decision/small
corrections. Historical dated statements and unprovided host details must remain identifiable.

## 4. Work-item register

This is the stable NR work-package index. The opening current execution register is the sole authority for present branch, integration and check state; historical checkpoint statements do not override it.

Priorities follow demonstrated user impact and release risk, not old commercial “P0” labels.
**P0:** confirmed severe/release-blocking defect; **P1:** important near-term gate/reliability;
**P2:** meaningful bounded defect, investigation or engineering gap; **P3:** optional polish/content.
Confidence uses source-of-truth terminology: Verified, Partially Verified, Unverified. A verified
mechanism is not proof of a field failure. Every item requires a human PR review; extra architecture,
owner/legal or manual requirements are stated below. Statuses are execution states, not defect verdicts.

| ID | Priority | Status | Kind / disposition | Phase / target |
|---|---|---|---|---|
| NR-001 | P1 | Completed | Approval-record gap — confirm decision, then reconcile | 0 / current 0.10.0 |
| NR-002 | P1 | Completed | Current Linux acceptance evidence — validate | 0 / current 0.10.0 |
| NR-003 | P2 | Deferred | Named host/lifecycle coverage — establish evidence | 1 / next validation cycle |
| NR-004 | P2 | Deferred | AU teardown cause — retain occasional-failure disposition | 1 / recurrence-triggered |
| NR-005 | P2 | Deferred | Restore/listener lock edge — investigate only on trigger | 1 / conditional maintenance |
| NR-006 | P1 | Integrated / owner acceptance complete for recorded scope | ADR-0070/#202 and measured native cost approved; broader unmeasured cases remain explicit | Completed within accepted scope |
| NR-007 | P2 | Deferred | Rosetta assertion/debugger causes — bounded recurrence work | 1 / recurrence-triggered |
| NR-008 | P2 | Deferred | Additional state rejection — preserve acceptance pending ruling | 2 / approved hardening only |
| NR-009 | P2 | Deferred | Multiband snapshot coherence — retain bounded model | 2 / approved architecture only |
| NR-010 | P2 | Tooling integrated / native execution owner-deferred | Retain five-repeat package; representative measurements and owner budget acceptance outstanding | Later engineering baseline |
| NR-011 | P2 | Completed / integrated | #200 merged at `54da68e`; 57 isolated action controls, five mutants and legacy/schema gates retained | 2 / coverage complete |
| NR-012 | P3 | Completed / integrated | #201 merged at `7c007e7`; retain behavioral assertions, no universal quality/monotonicity claim | 2 / bounded study complete |
| NR-013 | P2 | Blocked | Pinned REAPER/OS reproduction unavailable; preserve focus behavior | 1 / bounded UX maintenance |
| NR-014 | P2 | Bounded correction integrated / native execution owner-deferred | #204/State152 complete; broader native UX/assistive acceptance outstanding | Later native audit |
| NR-015 | P2 | Deferred | macOS selections/upgrades/co-installation — expand if needed | 2 / distribution coverage |
| NR-016 | P2 | Completed | Remaining documentation drift — correct narrowly | 0 then 2 / docs-only |
| NR-017 | P2 | Completed | Main-baseline diagnostic inventory/dispositions; alert state unavailable | 2 / engineering debt |
| NR-018 | P1 | Blocked | Public/commercial distribution decisions — owner/legal | 0 decision / commercial lane |
| NR-019 | P2 | Blocked | Signing/notarization — design after owner provisioning | 3 / commercial readiness |
| NR-020 | P3 | Deferred | Preset/onboarding/product enhancements — select scope | 3 / possible future minor |
| NR-021 | P2 | 0.10.1 preparation integrated; follow-up review pending | Owner acceptance supplied; evidence record, final-source CI, date and release workflow remain | Release preparation |
| NR-022 | P2 | Merged / Integrated | Undo retention correction/regression integrated via #196 at `49958ae`; current draft assets unchanged | 1 / unreleased maintenance |
| NR-023 | P2 | Integrated via #207 / 29150f3 | Bound transport arithmetic; combined-main validation and original/fixed UBSan controls retained | Completed source correction; old draft remains unchanged |
| NR-024 | P1 | Integrated via #208 / a78b733 | Editor Undo/Redo/A-B lifetime guards; State154 and original/fixed/reference-mutant ASan controls | Completed source correction; old draft remains unchanged |
| NR-025 | P1 | Integrated #209 / 0d395366 | Preset-menu adoption and timer restore callout lifetime controls | State157 follow-up integrated by #211; actual main validation recorded above |
| NR-026 | P1 component correction verified | Resolved within surviving-processor component scope; B2 integrated via #222 at `2b256e90` | Actual-main focused lifecycle/gesture/Undo/reopen observations; original and B1 evidence preserved | Native DAW behavior and simultaneous processor teardown remain unmeasured; do not reopen the approved architecture without a new conflict |
| NR-027 | P1 | Integrated #210 / 0cd95120 | Scale/resize callback lifetime; State156 and sanitizer controls | Native incidence unverified |
| NR-028 | P1 | Completed / integrated #211 / c35a9d6b | Same-processor A→B→C→B parameter-trigger adoption cycle; guards already integrated #209 | Actual combined-main validation and preserved negative controls |
| NR-029 | P1 | Completed / integrated #212 / 82c98e45 / KI-037 | SpectrumImager callback lifetime, gesture and Undo consistency; original/fixed controls retained | Native incidence and broader acceptance remain unverified |

### NR-001 — Close the Linux architecture/approval record

- **Completed on owner authority:** explicit 2026-10-31 (Asia/Shanghai) confirmation that all
  relevant ADRs were manually approved. ADR-0069/index now record Accepted; ADR-0065 remains
  Superseded with original acceptance/history intact. PR #193 is already effective at `4c13688`.
- **Evidence/confidence:** Verified approval provenance (the direct continuation instruction),
  ADR text/index and merged ancestry. Approval is not inferred from CI or merge.
- **Acceptance/validation:** current decision/navigation agree; applicable obsolete pre-merge/
  rebuild claims corrected under NR-016. Docs/citation/self-test and whitespace checks required
  on this review branch. Human approval is supplied; integration still awaits manual review/merge.
- **Disposition/target:** completed documentation reconciliation for current 0.10.0; no product,
  architecture design, version or release operation. NR-002's attestation is recorded separately.

### NR-002 — Certify the changed Linux install workflow in a real host

- **Completed by owner attestation:** “Real-machine testing has been manually completed and
  approved by the owner,” in the continuation request for NR-001/002 after PR #194.
- **Evidence/confidence:** Verified receipt of that approval; empirical per-case details remain
  Unverified/NOT RECORDED. This is not testing performed by the agent. Actual test date,
  host/OS/CPU/device/format, observations and selected tested-artifact hashes were not supplied;
  no particular artifact is falsely attributed to the human test.
- **Acceptance/validation:** release-readiness, Level-5 and compatibility records preserve that
  scope separately from the existing native/asset evidence. No redundant test request; NR-003 is
  explicitly Deferred and no unexecuted matrix row becomes PASS.
- **Disposition/target:** completed current Linux manual gate for 0.10.0, dependent on NR-001's
  now-supplied approval. Automated requirements and human review of this record remain intact;
  no publication or tag/release operation is included.

### NR-003 — Establish a named host and lifecycle evidence matrix

**Deferred by the owner on 2026-10-31 (Asia/Shanghai).** Detailed cases remain unexecuted/
unverified; broad real-machine approval of NR-002 does not mark them passed.

- **Evidence/status/confidence:** Verified coverage gap: COMPATIBILITY_MATRIX and KI-004/RISK-005;
  owner attestations exist but named environments/results are NOT RECORDED. Processor I/O,
  state/latency/reset and pluginval behavior are covered separately.
- **Impact/risk:** host-specific recall, PDC, UI keyboard and closed-editor lifecycle failures can
  evade a conformance host. No specific untested DAW is asserted broken.
- **Approach/order:** after the Linux pilot NR-002, select supported host/OS versions with the
  owner. Start with REAPER VST3 and the native macOS AU host/GarageBand AU access, then other claimed hosts; include
  Standalone audio-device/reopen behavior. Capture mono→stereo, bypass/PDC/OS changes, offline
  render, save/reload/AB, automation, reset, editor close/reopen and teardown.
- **Acceptance/tests:** per-host scenario outcomes and artifact/source retained; unsupported
  layouts remain rejected; unknown hosts stay Unverified. Failures get separate reproduced IDs.
  **Human DAW/device testing and owner support-scope selection required.** No hard dependency on
  optional features; use existing state/DSP tests as controls. Phase 1; feed NR-004/005/013/021.

### NR-004 — Retain the unresolved native Intel AU teardown risk

- **Evidence/status/confidence:** Verified intermittent abort, not verified ownership: RISK-017,
  CI_1957_NATIVE_INTEL_AU_TEARDOWN and #189. Apple CAEventReceiver first-throw site and successful
  listener controls do not exonerate the product. Latest baseline/release native gates passed.
- **Impact/risk:** a validation process can abort after SUCCESS; DAW prevalence unknown. A broad
  retry/exception adapter could hide a lifetime defect and weaken release assurance.
- **Approach/dependencies:** **defer active work under the owner's recorded occasional-failure
  disposition**. Reopen on the same ordinary-CI throw, a supported DAW teardown failure, or a
  controlled experiment identifying callback ownership. Preserve source/tool hashes, seed, native
  OS and first-throw stacks before a bounded experiment; use existing typed-throw/pending controls.
- **Acceptance/tests:** for investigation, an attributable trace or an honest bounded inconclusive
  report; for any later fix, a failing-before/passing-after lifetime regression plus all native
  format/mode gates and repeated teardown. **Human review; manual DAW test if host exposure is
  implicated; architecture review if ownership/threading changes.** No speculative fix in 0.10.0.

### NR-005 — Keep the remaining restore/listener lock edge separate from fixed F9

- **Evidence/status/confidence:** Verified lock witness, Unverified supported-host deadlock:
  RISK-009, STATE_HOST_HARDENING focused risks, `StateCommandGate`, `adoptPendingHostState` and
  State 148. ADR-0068 defers latency callouts under enclosing commands; it does not remove every
  outer replacement or JUCE listener lock.
- **Impact/risk:** a demonstrated opposing host lock could hang restore/edit/save. Currently no
  supported-host deadlock is established; an adoption guard previously broke callback-save coherence.
- **Approach/dependencies:** preserve until NR-003 or an actual report supplies a supported-host
  trace, or the owner explicitly broadens the contract. Then map both lock orders/callbacks and
  propose snapshot/cancellation semantics against ADR-0036/0068; do not revive the rejected guard.
- **Acceptance/tests:** a controlled opposing-lock reproducer or evidence-backed retain decision;
  any approved correction preserves callback save fixed points and Settings/AB/Undo/preset
  coherence across repeated restore cycles, State 27/148 and TSan. **Human architecture review
  before threading/ordering changes; host test for demonstrated exposure.** Conditional maintenance.

### NR-006 — Complete native acceptance of the integrated ScopeBuffer correction

**Current:** item 5 and applicable human validation are owner-accepted as described in the opening register. The following original execution status is historical.

**Execution owner-deferred at that checkpoint; human acceptance then remained outstanding.**
Preserve all existing requirements and tooling without requesting hardware.

**Accepted and integrated:** architecture #199 merge`303d37c`, implementation
#202 merge`4255393`. The owner separately approved both integration and ADR-0070;
do not request the already-cleared Architecture Review again. Full protocol,
alternatives and source/model/production evidence remain in
[packet §6–11](NR006_SCOPE_PUBLICATION_REVIEW.md#6-post-integration-investigation).

- **Original mechanism Verified:** release/acquire publication did not own plain
  reusable samples against later overwrites. It is separate from serial Rosetta
  Test61; supported-host crash, audible corruption and incidence remain unverified.
- **Implemented on main:** generation-validated atomic stereo slots, exact committed
  windows or one rejection, no audio wait/allocation/RMW; independent accepted GUI
  caches, explicit serialized paint affinity and retry after rejected silence/freeze.
- **Completed evidence:** deterministic original3/3 failures versus fixed3/3 pass,
  removed-validation/invalidation/order controls, concurrent State150–151,
  old repaint3 failures versus corrected34/34, shipping native atomic guards/codegen,
  current main suites/TSan/RTSan/pluginval/sanitizers and analyzers. Preserve exact
  source/artifact hashes and prior failures in the packet; synthetic serial costs
  do not establish representative WCET or GUI/full-engine budgets.
- **Pending acceptance:** identified representative native hardware, >=5-repeat
  push/read and full-engine/active-idle-stalled GUI costs/footprint, owner cost
  acceptance, and targeted native scope/FFT/editor-lifecycle audition. Available
  shared infrastructure cannot close these. No protocol invariant or release gate
  is waived. The original exposure is corrected on main, still present in the
  unchanged draft; RISK-018 retains the draft and acceptance distinctions.
- **Retained procedure when the owner resumes native testing:** run the
  [native evidence package](NATIVE_VALIDATION_PACKAGE.md), integrated via #205,
  on identified owner hardware; preserve raw logs/host observations and review
  costs against ADR-0070. Execution is owner-deferred this round. Reader-load
  models do not establish native GUI acceptance.

### NR-007 — Preserve distinct Rosetta assertion and debugger unknowns

- **Evidence/status/confidence:** Verified historical failures; causes Unverified: §2.3,
  KNOWN_ISSUES combined-main/debugger sections, TESTING exact-zero section, #177/#180 and retained
  `scope_ring_diagnostic.cpp`. Test 69 now checks strict +0 bits; Test 61 has mismatch diagnostics.
- **Impact/risk:** intermittent validation uncertainty; no proven product fault. Translated LLDB
  attach can leave a backend outside the known client group; another uncontrolled campaign is unsafe.
- **Approach/dependencies:** defer absent recurrence. On recurrence capture raw float bits,
  FP mode, test/compiler/architecture identities and compare direct x86/native ARM/translation
  controls. Keep Test 61, Test 69 and AU teardown as three independent causal questions. Use
  dispatch-only tools solely on authorized disposable hosts with bounded service cleanup.
- **Acceptance/tests:** reproducible operands/cause or bounded inconclusive record; unchanged strict
  assertions, no epsilon/retry/architecture skip. Diagnostic edits require existing liveness and
  process-cleanup controls; a native session is needed to claim native resolution. **Human review
  and disposable-Mac access required.** Phase 1 recurrence work, not a current release waiver.

### NR-008 — Preserve bounded host-state tolerance until a specific owner ruling

- **Evidence/status/confidence:** Verified RISK-015, `XmlBoundary::DocumentRule`, State 116 E/144,
  Accepted ADR-0055/0056. Host outer/AB surfaces are bounded, but intentionally accept some
  first-document/trailing/NUL/invalid-UTF8/parseable-truncated forms that preset files reject.
- **Impact/risk:** bounded corrupt-session defaulting/partial recall; no current crash, hang,
  unbounded parser read or file access established. Tightening can reject historical host chunks.
- **Approach/dependencies:** retain as-is unless safety evidence changes or the owner chooses
  precise original-byte UTF-8, NUL, declared-length/framing and trailing-document rules. Inventory
  old writer/host padding before proposing both outer and nested AB policy; do not flip two enums
  and call all byte forms fixed.
- **Acceptance/tests:** explicit preserve/defer decision closes planning; approved implementation
  must exercise valid→invalid→valid→invalid on both surfaces, current/legacy/field captures and
  seeded fuzz/parser bounds without losing accepted valid recall. **Human serialization review
  required.** Phase 2 conditional hardening, excluded from current 0.10.0 by default.

### NR-009 — Retain the bounded multiband reader model

- **Evidence/status/confidence:** Verified RISK-010, `ParamPointers::toEngine`, multiband/Solo
  clamps and ADR-0041/0042/0044/0057. Individual seq_cst loads are not a coherent multi-field
  snapshot. Forced bulk swaps have completion gating; ordinary GUI/automation/session restores
  retain the narrower model.
- **Impact/risk:** briefly legal but unintended layouts are possible. Current count/split/solo
  repairs and smoothing bound harm; no new audible regression established.
- **Approach/dependencies:** defer unless a writer/store-order/repair changes or an audible
  restore artifact is measured. Any immutable-layout or generation scheme needs a complete reader
  and host-automation contract; a write-side commit alone cannot fix a tearing reader.
- **Acceptance/tests:** retained constraints reverified, or approved design with deterministic
  writer/reader interleavings, bulk completion controls, legal split/solo behavior and RTSan/
  allocation/performance evidence. **Human DSP/parameter/threading review and audition required.**
  Depends on trigger/owner decision; Phase 2 architecture, no incidental load-order weakening.

### NR-010 — Produce a reproducible CPU, peak-block and memory budget

**Native execution owner-deferred this round.** Do not replace the integrated
collector or invent an optimization/target; acceptance and later budget review remain open.

**Tooling integrated via #205 at`109d183` / native results Pending:** the [native package](NATIVE_VALIDATION_PACKAGE.md)
extends the existing opt-in Bench without a new target or shipping change. It
records per-repetition/raw paired timings, observed peaks, provenance, memory and
native host worksheet. Synthetic smoke only verifies collection; numerical
budgets and representative hardware/owner review remain outstanding.

- **Evidence/status/confidence:** Verified measurement gap: PERFORMANCE_BUDGET CPU/memory/operating
  point TODOs, `tests/bench.cpp`, performance/platform worklogs. Existing optimization instruction
  counts and CI bench smoke are not a portable instance-count or dropout budget.
- **Impact/risk:** users lack defensible low-buffer/instance capacity; no current regression or
  over-budget number is demonstrated. Shared-runner wall time must not become a flaky gate.
- **Approach/order:** quiet known machine(s), shipped Release flags, record CPU/OS/compiler/config,
  matrix 44.1/48/96/192 kHz, 32/64/128/256 blocks, algorithms, engaged and selected-but-skipped OS,
  static and moving splits. Follow the existing >=5-repeat median/spread/worst-block procedure;
  measure prepare-time memory. Stage representative worst cells before expanding the matrix.
- **Acceptance/tests:** raw results/methodology, modest-machine 48k/128 capacity and drag peak
  answer; numeric targets explicitly selected, not estimated. Repeatability controls and existing
  suites/twin dump before any optimization. **Known-hardware measurement and human budget review
  required.** Phase 2; future optimization depends on this, not vice versa.

### NR-011 — Extend differential DSP coverage beyond steady state

**Completed / integrated:** #200 merged at`54da68e` after owner review and
successful synchronized-head gates; final-main gates also pass. The
[execution evidence](NR011_DSP_TRANSITION_COVERAGE.md) preserves all 57 isolated
action controls, five compiled mutants and unchanged legacy32/schema contracts.
The original scope below remains the acceptance basis, now fulfilled for this
bounded increment. Do not reopen the instrument without new evidence.

- **Evidence/status/confidence:** Verified gap: `tests/dsp_dump.cpp`, TESTING §Gaps, ADR-0032.
  Current 32-scenario dump primarily measures engaged steady state; existing behavior tests do
  exercise transitions, but that is a different assurance from cross-build numerical comparison.
- **Impact/risk:** dependency/toolchain changes can affect blind transition/reset/bypass/solo/
  crossover/idle paths without changing the current dump. No actual new sonic regression claimed.
- **Approach/dependencies:** one test-infrastructure PR; add a small deterministic transient set
  with reported latency and explicit behavior invariants. Reuse strict parser/self-checks and
  same-architecture/toolchain baselines. Include seeded changed-sample/latency negatives; preserve
  permitted Class-B comparisons and Windows same-machine-class limits.
- **Acceptance/tests:** each new path is demonstrably engaged, a mutant fails, both unchanged-build
  repeatability and before/after comparison work; current suites and dump consumers remain live.
  **Human DSP review; manual audition for any discovered/approved audible change.** Phase 2;
  no frozen golden waveform and no cross-architecture bit-identity target.

### NR-012 — Measure the oversampling quality claim

**Completed / integrated:** #201 merged at`7c007e7`; [bounded study](NR012_OVERSAMPLING_ALIAS_STUDY.md) measured
36 calibrated/repeated local cells. Retain behavioral coverage; do not invent
a universal quality threshold or monotonic factor assertion. No DSP fix justified.
Native/broader-grid interpretation remains separate from these local observations.

- **Evidence/status/confidence:** Verified coverage distinction in R7 §H: latency/wrap-running
  tests do not measure alias reduction. An aliasing defect is **Unverified**.
- **Impact/risk:** quality evidence is useful, but a guessed dB threshold could encode filter/
  stimulus accidents and reject correct processing.
- **Approach/order:** optional, after NR-011 or separately as a measurement-only study. Compare
  driven high-tone aliases Off/2x/4x/8x at controlled rates/levels with harmonics distinguished
  from aliases, settling and leakage controls, and a bypass/linear reference.
- **Acceptance/tests:** repeatable spectra and a justified decision to add a discriminating
  behavioral test or retain current coverage; no DSP/filter change assumed. If a defect emerges,
  create a separately prioritized fix. **Human DSP interpretation; architecture review only for
  a subsequent DSP/OS policy change.** Phase 2 optional; not a release condition.

### NR-013 — Reproduce REAPER Save Preset refocus

- **Evidence/status/confidence:** KI-009 report is **Partially Verified**; current
  `PluginEditor::showSavePreset/focusSaveNameField` retries focus on opening, not after every
  later loss. No REAPER version/OS pinned; current preset storage is separately protected.
- **Impact/risk:** Space can reach transport and typing can require reopening the dialog; no
  evidence of preset-data loss. Aggressive refocus can steal host shortcuts in other contexts.
- **Approach/dependencies:** use NR-003 host capture to record initial open, Space, loss/click
  refocus, reopen, Escape/Return, popup and editor close. Observe JUCE peer/keyboard-focus state
  before choosing a local correction or closing an obsolete/nonreproducing report.
- **Acceptance/tests:** exact reproducible host conditions and before/after focus behavior, or
  explicit unconfirmed/closed disposition. A fix needs automated component/wrapper regression
  where feasible and manual REAPER plus an unaffected-host control. If no reliable surface
  exists, disclose all four ADR-0025 exception requirements. **Manual host test/human review
  required; dependency changes need architecture approval.** Phase 1 bounded maintenance.

### NR-014 — Audit visual, keyboard and accessibility behavior

**Native/manual execution owner-deferred this round.** Automated component
coverage is retained; broader usability and assistive acceptance are outstanding.

**P2 bounded correction integrated via #204 at`34cc369`:** all 12 rotary
controls now reuse their existing captions as accessibility titles. State152
covers metadata, real attachments, delivered keys/modifiers, unrelated parameters
and editor destruction/reopen. Original 36/924 failures, corrected924/924; full
local suites 945/11911. [Reproduction and limits](NR014_ROTARY_ACCESSIBILITY.md).
No new/reworded UI copy, focus policy, DSP/parameter/state contract or rendering
path is introduced. Local strictness10 pluginval modes ×3 completed; deterministic
pass3 recovered on attempt2 after exit139 during Automatable Parameters under the
unchanged Linux signal-retry policy. That instance's cause is unattributed;
[retained logs/limits](NR014_ROTARY_ACCESSIBILITY.md#local-pluginval-outcome-and-unresolved-crash-attribution)
are not a first-attempt-only pass claim. Broader human UX/assistive-device acceptance remains pending.

- **Evidence/status/confidence:** KI-006/011 fixes exist but specific visual retests remain
  recorded as pending; KI-008/017/018/019/020 describe external/limited behavior. Custom-drawn
  SpectrumImager gestures and Save Preset keyboard handlers are source facts; actual assistive
  technology usability is **Unverified**, not a confirmed defect.
- **Impact/risk:** visual/focus/navigation friction; changes can steal gestures or alter owned UI
  wording. Accepted Linux X11 CPU rendering and the display-rate/idle gates must be preserved.
- **Approach/order:** the metadata/component-event increment is independent of NR-003/013.
  Keep the broader Phase3 native audit: audition tooltips at scale, Advanced/resize,
  multi-instance menus, keyboard traversal/value entry, screen-reader control names/values and
  high-DPI/contrast on supported platforms. Separate tested fixed visuals from external residuals.
- **Acceptance/tests:** scenario/accessibility observations, concrete defects with user impact,
  or close/retain dispositions; no blanket UI rewrite. Any selected fix gets regression coverage
  or the narrow ADR-0025 disclosure, visual comparison and manual assistive-device test.
  **Human UX validation and explicit authorization for any new/reworded UI copy required.** The demonstrated metadata gap is P2; broader polish remains P3.

### NR-015 — Expand macOS native installation scope only where useful

- **Evidence/status/confidence:** Verified default-full receipt/payload gate (§2.4), Accepted
  ADR-0066. Current optional selection/co-installation jobs skipped; zero sibling receipts is
  not two-product testing. KI-022 intentionally preserves moved bundles.
- **Impact/risk:** selected-component and genuine upgrade combinations have narrower evidence;
  no current install failure demonstrated. Native installer experiments write system locations.
- **Approach/dependencies:** defer until supported distribution needs the coverage or a relevant
  packaging change occurs. Use existing optional consumers on separately authorized disposable
  Macs with proven input provenance; test each format selected, fresh/reinstall/deleted/moved
  paths, and actual two-product coexistence with before/after receipts.
- **Acceptance/tests:** selection-aware expected receipts/payloads, foreign/moved items preserved,
  meaningful sibling count and negative controls, no receipt forgetting or live-workstation
  fallback. **Human/disposable-host authorization and manual Installer/host checks required.**
  Phase 2; does not invalidate the passing default-full candidate or mandate a new installer.

### NR-016 — Resolve remaining documentary contradictions without rewriting history

**Applicable updates Completed / integrated via #195–#198:** final ADR
status/supersession, live Linux references, actual tag/draft/version status, committed twin-dump
harness and reserved-ADR navigation. Historical dated worklogs and earlier attestations remain.
The original investigation/acceptance criteria below explain the scope of that correction.

- **Evidence/status/confidence:** Verified drift enumerated in §3; COMMERCIAL_STATUS,
  REPOSITORY_MAP, RELEASE_HARDENING_PLAN and dated readiness/engineering histories.
- **Impact/risk:** future agents can repeat fixed work, choose obsolete ADR numbers or mistake
  historical attestations for current certification. Documentation-only risk, not an audio bug.
- **Approach/order:** after NR-001 identifies decision authority, one small docs PR corrects live
  version/tag/dump/ADR-navigation claims and adds historical qualifiers. Check against this
  snapshot plus fresh APIs. Do not replace legal wording, reset old review dates, “complete”
  unperformed tests, mass-move resolved issue history, or regenerate the 5,000-line programme.
- **Acceptance/tests:** every changed claim cites actual code/API/decision evidence; forward
  links lead here and release execution remains in readiness; no duplicate backlog source.
  Docs/citation liveness/checks and local link/diff review required. **Human documentation review;
  owner approval for substantive legal or ADR-status changes.** Phase 0 narrow decision sync,
  Phase 2 broader drift; independent of product implementation.

### NR-017 — Inventory current static diagnostics before debt work

**Completed inventory:** [NR017_STATIC_DIAGNOSTIC_INVENTORY.md](NR017_STATIC_DIAGNOSTIC_INVENTORY.md)
and its 257-row [baseline CSV](NR017_BASELINE_DIAGNOSTICS.csv). That historical inventory
source is `4c13688`, runtime/build-equivalent to then-main `6ae102c`. The retained
`4255393` comparison has 80 rows:65 identical dependency C++ CodeQL,0 Actions,15 PREfast
(14 test/1 dependency), with no first-party runtime source location. The
[current delta](nr014-rotary-accessibility/current-analyzer-delta.json) retains
hashes/rows and bounded harness dispositions. #205's approved-tree refresh retains
the same diagnostic set; its hashes are in the native integration/control record.
The last alert-state request returned403; it remains unavailable. The historical baseline
artifacts contain 65 dependency C++ CodeQL / 0 Actions / 192 PREfast results, split
191 first-party tests / 66 dependencies / 0 first-party runtime src locations. Source-context
review selects retain/investigate-on-delta dispositions, not blanket code or suppression changes.
Alert state still returns HTTP 403 and is unknown; no vulnerability/severity conclusion is made.
This baseline does not substitute for current-head analysis or current alert-state access. Original scope/acceptance follows.


- **Evidence/status/confidence:** Verified current analysis jobs pass; alert-state API 403; prior
  P1 SARIF/stack-size analysis is historical. `scripts/*warning-baseline.txt`, `codeql.yml`,
  `msvc.yml` and TESTING raw-SARIF sections preserve the intended evidence route.
- **Impact/risk:** raw stack/initialization warnings need context; counting SARIF rows as bugs or
  widening baselines hides the real question. No new vulnerability is claimed here.
- **Approach/dependencies:** fetch the current CodeQL/PREfast SARIF and exact source/run; distinguish
  open-alert state (owner/API access needed) from analyzer output. Classify first-party actionable
  diagnostics versus generated/third-party/reporting artifacts; prioritize only validated impact.
- **Acceptance/tests:** traceable rule/location/disposition inventory, explicit access limits and
  no unreviewed suppression/baseline changes. For selected correctness fixes, old-code failing
  regression and appropriate dynamic checks; for scanner-only changes, same-job liveness.
  **Human review; owner assistance only to obtain unavailable alert state.** Phase 2, may proceed
  without NR-018; no full security scan or blanket warning cleanup implied.

### NR-018 — Decide the public/commercial distribution boundary

- **Evidence/status/confidence:** Verified record gap: KI-015/RISK-006, COMMERCIAL_STATUS §4,
  unapproved EULA, root without own LICENSE, public repository, RELEASE_POLICY attribution rules.
  Purchase/account/legal facts not recorded are **Unverified**, not assumed absent outside the repo.
- **Impact/risk:** undefined terms/JUCE entitlement and distribution scope materially affect any
  public/commercial offer. These were not blockers to an authorized private draft and are not a
  newly invented P0 code defect. Entitlement enforcement is a product choice, not proof of safety.
- **Approach/dependencies:** owner/legal records intended audience/channel, JUCE tier/rights,
  own source/binary terms, EULA, Steinberg marks/distribution review, privacy/controller and
  repository-visibility decision. Preserve existing third-party notices; no agent-authored legal
  grant, automatic visibility change or inference from public source availability.
- **Acceptance/validation:** explicit approved decisions/links, unresolved items clearly block
  the selected commercial route; tester/attribution route addressed. **Owner/legal approval
  required, no code test can supply it.** P1 conditional public/commercial prerequisite; NR-019/
  commercial NR-020 depend on selected scope; internal validation can continue independently.

### NR-019 — Design signing/notarization after provisioning

- **Evidence/status/confidence:** Verified unsigned Windows/ad-hoc macOS distribution in
  packaging/workflows, KI-002 and RH-PR-3/5. No managed signing credentials/account approval
  established; install skeletons already exist and do not need rebuilding as a feature.
- **Impact/risk:** Gatekeeper/SmartScreen friction; signing keys and secret exposure require a
  separate reviewed design. This is not a defect in DSP or a mandate to weaken platform checks.
- **Approach/order:** after NR-018 selects distribution and owner supplies accounts/service,
  approve a signing/custody ADR using available index numbering, protected release-only secrets,
  sign payloads then installers, notarize/staple and verify exact final bytes/checksums. Keep
  untrusted PR builds credential-free and release publishing manually controlled.
- **Acceptance/tests:** clean supported machines validate signatures/trust, tampered/unsigned
  negatives fail, package/receipt/icon gates still apply, notices and manifest describe final
  signed bytes. **Human build/security review, account provisioning and native trust tests
  required.** Phase 3 commercial lane; no certificate or workflow change in this assignment.

### NR-020 — Select product enhancements after evidence and owner direction

- **Evidence/status/confidence:** Proposed enhancements, not defects: older PRODUCT_READINESS
  preset/onboarding suggestions, current factory table/manual, RELEASE_HARDENING_PLAN licensing/
  update/crash-report proposals. No current approved requirement for a new algorithm, preset
  bank, entitlement system, network update check or telemetry.
- **Impact/risk:** content/onboarding can improve discovery; new DSP/parameters/networking or
  persistent licence fields enlarge compatibility, privacy and real-time obligations.
- **Approach/dependencies:** defer scope selection until NR-003/010/014 feedback. Audition existing
  presets first, then propose content or onboarding separately. Commercial entitlement, update
  checks or crash collection require NR-018 decisions and their own ADR/privacy/design review;
  preserve current no-network/no-collection behavior until explicitly changed.
- **Acceptance/tests:** owner selects one measurable user outcome, wording, compatibility impact
  and PR boundary. Preset changes preserve stable identity/recall and are auditioned; future
  runtime features carry their own regression/RT/serialization/network validation plan.
  **Human product approval/audition and applicable architecture/legal review required.** Phase 3;
  a possible later minor, never grounds to delay the current draft indefinitely.

### NR-021 — Validate the selected candidate and prepare a release decision

**Historical disposition before the 0.10.1 owner selection:** publication hold for unchanged draft429760301 at`4c13688`;
its bytes lack NR-022/NR-006 and NR-014 titles. Integrated main`34cc369` is a distinct source, with
current automated gates complete and representative native performance/manual
acceptance pending. [Release comparison](RELEASE_READINESS_0.10.0.md). Recommending
a later source does not authorize a rebuild, retag, version or release operation.

- **Evidence/status/confidence:** Verified baseline gates/assets in §2; RELEASE_POLICY,
  TESTING_POLICY, RELEASE_COMPATIBILITY_CHECKLIST and LEVEL5_AUDITION define the actual gate.
  Prior original/P1 owner attestations remain valid historical evidence, not invented per-host rows.
- **Impact/risk:** shipping a different candidate than the approved/tested one defeats otherwise
  correct validation. Documentation-only planning is not permission to mutate a release.
- **Approach/dependencies:** for current 0.10.0, close NR-001/002 and explicitly record the chosen
  distribution decision NR-018 if public/commercial. Recheck live tag/source/run/assets for drift;
  reuse exact-source evidence where unchanged. For later product changes, run fresh mandatory
  gates, compatibility checklist and targeted Level-5/manual scenarios for the changed surfaces.
- **Acceptance/tests:** identified source/artifacts, all required tests/checklist/architecture and
  human gates resolved, notices present, residuals disclosed, and concrete reviewable go/no-go
  packet. No required failure relabeled as a pass. **Human final review and separate explicit
  authorization for tag/release operations/publication required.** Phase 4 for each candidate;
  passing this item prepares a decision, it does not execute one.

### NR-022 — Preserve completed Undo across a direct A/B switch

- **Merged / Integrated — 2026-11-01:** #196 merged at `49958ae`; final stack main
  `00de8c7` contains implementation, regression and documentation. Exact-head mandatory
  native/sanitizer/RTSan/TSan/LTO, CodeQL/MSVC and PR checks succeeded. Fresh integrated
  local suites pass 945 DSP / 10,953 state. Historical reproduction below was against
  the pre-fix processor, not current main.
- **Original reproduction / Verified:** reproduced against the then-unchanged processor code
  (`f64f9d1`, runtime equal to `4c13688`). A completed gesture followed by A→B→A before a
  coalescer poll retains the sound but loses its Undo step. State test 149 fails **10/126**;
  the matching polled controls pass. The earlier global-review candidate is confirmed.
- **Impact/risk:** bounded loss of per-slot edit history, not audio/state-file corruption.
  Priority remains P2. `abSwitchToAdopted` now polls the completed outgoing edit through the
  existing adopted helper before replacing/resetting it, after the same-slot no-op check.
  Existing admission/lock/drain, ownership, serialization, parameters and latency stay intact;
  this enforces Accepted ADR-0008 rather than introducing a new architecture decision.
- **Implementation/evidence:** commit `0e5e6449e23fd61c6967d5aa4ce42a94002e78b3`;
  `src/PluginProcessor.cpp::abSwitchToAdopted`; `tests/ab_undo_tests.h`, registered in the
  ordinary suite and `--ab-pending-undo-probe`. INC-021 and ADR-0008 record the causal chain.
- **Acceptance observed locally:** **126/126** focused checks; **945 DSP / 10,953 state**
  checks under `MALLOC_PERTURB_=1`; locked Linux VST3 pluginval strictness 10, deterministic
  and randomise ×3, all first attempts. Controls cover repeated cycles, relative/absolute
  switches, exact step counts, separate B history, later host writes, same-slot and empty edits.
- **Validation distinction:** the first local container used GCC 14.2.0 Release; its failed ABI
  preflight was not waived. Later fresh shipping-Clang checks and mandatory native CI
  passed, as recorded above; neither repairs that historical GCC result. Source citations and four historical target declarations
  are re-anchored with unchanged expected tokens/checker behavior. No version bump/release
  change; this is Unreleased maintenance work, not part of the existing 0.10.0 draft.


### NR-023 — Bound transport metadata before meter seek detection

Integrated through owner-approved #207 at `29150f312ec4a43ec85f35e61028d8338057d927`.

- **Verified mechanism:** `processBlock` casts PPQ-derived non-finite/out-of-range
  doubles to int64, adds a block to signed sample time and computes signed absolute
  differences. Actual-wrapper UBSan reproduces all four undefined operations.
  State153 observes false/missed held-peak resets on unchanged source. No supported
  DAW occurrence, audio corruption or crash rate is established.
- **Decision:** preserve ordinary conversion/tempo and meter contracts, reject unusable
  derived clock observations, and compare distances using defined unsigned arithmetic.
  Saturating/casting invalid values to a clock endpoint would invent a seek; floating
  comparisons would lose low sample bits near int64 limits. No such substitute.
- **Implemented:** commit`137ad08`; State153 exercises full-range jumps, invalid PPQ/
  tempo, recovery, valid negative/variable-block PPQ playback, missing tempo,
  sample-clock priority, stop/restart and bit-exact transparent audio.
- **Evidence:** original33/208 failures; corrected208/208; original four UBSan
  categories versus none corrected. Instrumented-wrapper controls are not a claim
  that every linked dependency was sanitized; required full CI remains separate.
  [Raw identities/log hashes](engineering-review/transport-arithmetic.json).
- **Integration validation:** combined `scripts/run-tests.sh` now passes 945 DSP /
  12,975 state checks with the later State156 regression added. The main-source
  post-integration Build, CodeQL, MSVC and digest-verified memcheck outcomes are in
  the current execution record above.

- **Integrated:** #207 at `29150f312ec4a43ec85f35e61028d8338057d927` after
  synchronized exact-head CI. Combined main executes945/12,234 and retains both
  original/fixed sanitizer controls. The owner authorized #207 and #208, not future PRs.
  No architecture, serialization, latency, parameter or realtime mechanism changes.

### NR-024 — Editor command callbacks survive reentrant destruction

Review [#208](https://github.com/skyRolly/Anamorph/pull/208), independent of #207;
implementation `bdeeadb`, integrated at `a78b73334dbbbd70dc6ab6de9fd155643983d1f6`.
The owner separately authorized integration; native acceptance remains deferred.

- **Mechanism Verified / P1:** parameter notifications are synchronous and may
  close the editor while `processor.undo/redo/abToggle` is running. The three
  callbacks then wrote animation/display fields through freed `this`.
- **Correction:** capture a weak editor handle, copy it to stack ownership on entry,
  and check it before and after the processor command. A captured handle alone can
  itself die with the callback; the seeded reference mutant proves this boundary.
  No processor action, sound/state/history contract, gesture or UI wording changes.
- **Tests:** State154 exercises actual component-owned callbacks, real listener
  destruction, Undo/Redo endpoints, A↔B, display refresh, reopen/repeat cycles and
  copied dead-editor callbacks.115 checks; no sleeps or native host claims.
  Original and reference-mutant ASan each fail3/3; corrected3/3 exit0 with leak
  detection enabled. Targeted TU controls are separate from full sanitizer CI.
- **Limits:** native host incidence unknown; fixes and new PR merges require review,
  native/manual execution stays owner-deferred, all release gates remain.

### NR-025 — Restore menu/timer callback lifetime (P1 / former KI-034)

Confirmed on combined main`29150f3`: actual menu adoption and timer poll can
synchronously notify latency, close the editor, then resume through freed fields.
Correction`b537596` uses stack-local weak guards and a weak/stack-owned preset
click; it preserves the completed processor restoration and existing scheduling.
State155 executes79 headless checks plus32 explicit displayed-popup controls.
Original ASan fails2/2; independently removed menu/timer guards and the raw stale
callback each reproduce UAF. Always-return mutants fail live continuation.
Corrected targeted ASan passes all four selections. Full current local suites
execute945 DSP/12,313 state. PR #209 is integrated at `0d395366`; current combined validation remains
separate from its historical independent-branch measurements. Configured Linux pluginval strictness10 passes both modes ×3;
all first attempts, with historical unrelated signal exits still unattributed. [Investigation, alternatives and scope](GUI_CALLBACK_LIFETIME_REVIEW.md).

### NR-026 — Pinned JUCE wheel teardown (P1 / KI-035)

**Current disposition:** B2 is integrated at `2b256e90` and the confirmed component-lifetime defects are resolved within the tested surviving-processor contract. A fresh main build reproduces 2,443 focused checks / 166 lifecycle observations, exact-once host gestures, actual Undo/Redo and editor reopening. See [post-integration evidence](engineering-review/post-b2-integration.json) and INC-026. Native host incidence and simultaneous processor destruction remain separate unmeasured boundaries.

**Historical diagnosis and options before B2 integration:** the original source identities, failures, interim D disposition and rejected B1 evidence below remain unchanged observations.

**Confirmed on integrated JUCE 9.0.5.** Exact 9.0.4/9.0.5 source comparison shows the
Slider wheel and drag-scope code is unchanged; the only `juce_Slider.cpp` difference is popup
window association. The original attached Width wheel plus synchronous editor destruction
reproduces UAF in `ScopedDragNotification::~ScopedDragNotification` when all five GUI-basics TUs,
the editor and probe are ASan-instrumented. Live wheel behavior changes Width 0.50→0.53 with one
balanced gesture. A held-knob press wheel also reproduces a product-side UAF in
`Knob::takeWheelNotch` after `setValue` returns to freed storage; its live control also balances
one gesture. Full current-pin State suite passes 13,959 checks; State 86/88 cover ordinary
wheel/Undo but not teardown during the notification. No native incidence is established.

ADR-0071 does not authorize further JUCE changes. The architecture package evaluates a combined
bounded JUCE plus product-continuation correction, product-owned wheel handling, retaining the
documented risk, and deferring production implementation. A JUCE-only correction cannot resolve the
separate held-wheel product continuation witness. Any dependency or event-model change requires
human Architecture Review, exact source identity, compatibility review, and validated gesture and
Undo behavior. Current disposition is defer pending the owner's architecture/risk selection; no
production patch is applied. The [review packet](GUI_CALLBACK_LIFETIME_REVIEW.md#nr-026-revalidation-on-integrated-juce-9-0-5--2026-11-05),
[reproduction package](engineering-review/nr026-repro/README.md) and
[evidence ledger](engineering-review/nr026-juce905.json) retain the inputs and boundaries.

**Bounded Settings/attachment audit — 2026-11-05:** inspected Oversampling and UI Scale internal
combos, Scope Persistence's `juce::Value` binding and callback, Tooltips/UI Animations, the
`InternalState` property listener, APVTS attachment-witness setup and timer-driven scale application.
`applyUiScale` already checks a `Component::SafePointer` after synchronous resize/transform calls;
the Scope Persistence consumer updates the Vectorscope value. Existing State 86/88 and the 13,959-
check suite cover ordinary settings/state, wheel, gesture and Undo behavior, but not destruction
inside each Settings notification. No concrete failing production entry point or actionable gap was
found; this bounded negative result does not establish host-specific callback safety. No PR or
production edit is justified. See the [source review](GUI_CALLBACK_LIFETIME_REVIEW.md#bounded-settings-and-attachment-lifecycle-audit--2026-11-05).

**Historical next batch (before B2 integration):** obtain the owner's NR-026 architecture/risk disposition before any gated
implementation. Resume Settings/attachment investigation only with a new production-path witness or
other evidence. Any correction requires a live control, destructive ASan reproduction with relevant
JUCE GUI modules instrumented, and parameter, gesture and Undo/history oracles with original and
guard-removal controls. Native/DAW acceptance remains owner-deferred.

### NR-027 — Scale and mode callbacks stop after synchronous editor destruction

**Confirmed P1 on `29150f3`; implemented in commit `15a8995a89bd4718bc650b276ad418aa8e2eeca7`,
integrated through #210 at `0cd95120` after synchronized-head CI.** A synchronous parent `childBoundsChanged` callback
can destroy the editor during `applyUiScale`'s `setSize`/`setTransform`. The original
method then accesses the OpenGL context; the timer can also resume into destroyed
controls. The same relevant `applyUiScale` and `timerCallback` bodies are present in
the unchanged 0.10.0 draft. No supported DAW incidence is established.

- **Correction:** stack-owned `Component::SafePointer` checks follow both component
  callouts; `timerCallback` checks after each call to `applyUiScale`. No parameter,
  processor, latency, dispatch, state, DSP or threading contract changes.
- **Regression:** State156 drives actual DPI, timer scale, timer mode and Advanced
  callback paths with a real JUCE parent that destroys the editor synchronously.
  Focused test 741/741; full local suites 945 DSP / 12,975 state. Original ASan fails
  all four destroy paths; corrected ASan passes four destroy/four live cases. Removing
  the size, transform or timer guard restores sanitizer errors; suppressing scale/layout
  work fails live controls.
- **Limit:** the source-level parent callback is deterministic but is not a DAW host
  reproduction. Only the Editor/OpenGL/probe objects are ASan-instrumented. Native
  visual/editor lifecycle acceptance remains owner-deferred; full CI on the new PR is
  pending. See [control provenance](engineering-review/gui-scale-callback-lifetime.json).

### NR-028 — Repeated parameter-triggered restore adoption (P1; KI-034 overlap)

The two #211 callback guards are already integrated by #209, including the
stack-copy requirement for the component-owned preset click. Preserve that source
exactly. State157 adds a distinct parameter-listener teardown witness beyond
State155's latency listener and now implements the policy-required same-processor
A→B→C→B cycle. Every B/C/B leg installs a different session after an A/B detour,
actually invokes the production callback, checks immediate adoption before any
serialization can rescue it, and reopens the editor on the same processor.
Compare the final B's entire normalized parameter vector with first B; verify both
serialized A/B slot widths, active slot, preset name/baseline, Settings, latency,
history and balanced dispatch on every leg. Keep live timer/button continuation
and destruction controls. A skipped final callback and a truncated return leg
are separate test-only negative controls. No production, schema or dependency
change is needed. See [the evidence ledger](engineering-review/gui-restore-adoption-lifetime.json).
The owner authorized #211 and it merged as `c35a9d6b`; the tree equals reviewed
`58a0dc4f`. #212 included that main additively and merged at `82c98e45`. Native/host/visual acceptance remains deferred, not passed.

### NR-029 — SpectrumImager teardown, gesture and history (P1 / KI-037)

At source baseline `29150f3`, synchronous parameter notifications can destroy the
owning editor before imager mouse handlers, multi-store helpers or component-owned
callbacks resume. Preserve processor actions/gesture cleanup from stack-owned
state. The integrated correction addresses component lifetime checks and begin/end ordering;
no processor, DSP, parameter/schema, latency, audio-thread or dependency contract
changes. The correction was additively synchronized with main's restore/scale guards; PR #212 merged at `82c98e45`.

The description's claimed unaudited reset, inline-frequency, solo/removal and
wheel groups are actually exercised. TESTING maps each production entry to its
selectors and exact oracles, including live/destructive controls and gesture/Undo
checks. Coverage is bounded: no dedicated Width-reset-end probe; no direct inline
focus-loss/Escape probe; no complete topology/removal-notification matrix; held
Width wheel enters the production helper, not native routing. Other host/editor
orders and native visual/accessibility acceptance remain unverified/deferred.
Existing original/fixed/held-wheel mutant evidence is retained and current-head
results are recorded in the [ledger](engineering-review/spectrum-imager-lifetime.json).
Initial PR #212 called this KI-035 provisionally; that identifier belongs to
NR-026's separate 9.0.4 Slider defect, pending current-pin revalidation. KI-037 is the unused current
identifier, with this historical alias preserved explicitly. INC-025 records the integrated correction. No new source change follows merely
from correcting the coverage description.

The later changelog provenance finding is documentation-only: `8779db97` added
the Unreleased bullet without its required Evidence Source. The entry now cites
the real implementation commits `af8edfdd` / `05b207e3`, merged PR #212,
NR-029/KI-037 and existing lifetime/Undo regressions. Source and
regression-body bytes remain reviewed; State157 is retained after synchronization.
Final pushed-head CI and remaining unverified scenarios are in the linked evidence.

## 5. Version and release strategy

1. **Existing draft: 0.10.0, held unchanged.** It includes #187/#191/#193 but lacks
   post-tag NR-022/NR-006, NR-023–029 (including B2) and the JUCE 9.0.5 upgrade.
   NR-001/002 are complete. NR-021 recommends separately selecting an integrated
   source and candidate identity, followed by applicable candidate-specific acceptance;
   no retag/replacement/version execution is authorized. Retain draft provenance.
2. **Later maintenance:** if an evidence-backed, compatible defect correction is selected after
   this baseline, propose a patch release. **0.10.1 is a conditional candidate**, not a reserved
   decision. If 0.10.0 remains unpublished, the owner can instead choose to revise that candidate
   under a separately approved identity/recovery plan or use a new number; never force-move a tag
   based on this document. Already-observed supersession is not standing authorization.
3. **Later capability work:** a meaningful approved feature/support expansion may justify a minor
   (potentially 0.11.0); choose the version only after scope, compatibility/ADR impact and validation
   are agreed. Performance measurement, docs, optional probes or unresolved suspicions alone do
   not justify a minor bump. Pre-1.0 is not permission to break persistent identities.
4. **1.0:** requires an explicit support/lifecycle commitment and commercial decision closure,
   signed-distribution plan where selected, repeatable native/host validation and human acceptance.
   It is not the next recommended version on current evidence. Protection/entitlement features
   must not be treated as automatic prerequisites without a selected product policy.

## 6. Executable phases and PR boundaries

### Phase 0 — Completed approval records; remaining owner decisions

NR-001/002/016 and #199–#208 integrations are complete. Preserve the actual
merge and owner-attestation evidence; do not repeat that batch. NR-018/019 remain
separate owner/legal/provisioning decisions. Unknown distribution rights keep all
artifacts private/draft. New PRs require their own merge authorization.

### Phase 1 — Independently executable engineering discovery

NR-022/006 and bounded NR-014 source work is integrated; native/manual execution
is owner-deferred without waiving acceptance. Review state/preset/Undo, DSP/RT
boundaries, publications/lifetimes, component callbacks and verification oracles
for new reproducible evidence. Establish original/negative controls before fixing;
use focused independent PRs and preserve Accepted contracts. NR-023/024,
NR-025/#209, NR-027/#210, NR-028/#211, NR-029/#212 and the scoped B2 correction
for NR-026/#222 are integrated. NR-003/013/015 and recurrence/owner gates remain;
unrelated source correctness does not wait for physical-machine performance.

### Phase 2 — Measurement inputs before optimization or expanded installation

NR-011/012/017 are complete for their recorded scope. NR-010 needs identified,
controlled native hardware and human budget review; synthetic CI/this container
cannot supply a release budget. NR-015 needs useful distribution scope and an
authorized disposable Mac. NR-008/009 keep their architecture/owner boundaries.
Any future optimization follows measurements and receives a separate focused PR;
preserve warning baselines, detector liveness and numerical compatibility.

### Phase 3 — Product improvements and conditional commercial infrastructure

**Objective:** select user value and the intended distribution contract. **Items:** NR-014, then
owner-selected NR-020; NR-019 only after NR-018/provisioning. Dependencies: host/UX/performance
evidence for content choices; explicit new wording/parameter/persistence/privacy decisions as needed.

Separate native signing from entitlement/runtime UI and preset content PRs; serialize shared
processor/editor/registry changes. Acceptance is the selected item's observable behavior,
compatible recall, appropriate tests and human visual/listening/trust evidence. Do not turn old
reserved ADR numbers or historical architecture sketches into an approved implementation.
Unchosen features remain Deferred; a later minor's scope/version is decided here.

### Phase 4 — Candidate-specific validation and human release review

**Objective/item:** NR-021. Existing 0.10.0 is held for its recorded exposure; a selected
later candidate enters after its applicable native acceptance, not after every
backlog item is complete.

Sequence: freeze proposed scope/source → required automated/native checks → compatibility and
targeted manual evidence → artifact/notes/notice reconciliation → reviewed go/no-go packet.
Keep any later version/release-preparation PR separate from substantive fixes. Completion is a
concrete approved candidate with all required gates and disclosed residuals. Failure, unexplained
source/hash skew or missing mandatory human approval returns the candidate to the appropriate
phase. Publication/tag/replacement requires a **new authorized execution assignment**.

## 7. Original immediate assignment — Batch A (now completed by owner decisions)

**Exact items:** **NR-001 and NR-002**, plus only the dependent decision-record corrections
within NR-016. Do not begin runtime implementation or release operations.

1. Read this baseline, fetch current `main`, inspect current tag/draft/manifest and compare runtime
   and Linux script hashes. If they changed, update the evidence before using this plan; do not
   rerun unrelated campaigns merely because main gained documentation commits.
2. Present the merged Linux contract to the owner: VST3-only installation; portable Standalone;
   legacy desktop/receipt/journal/Standalone preservation. Record explicit final ADR-0069
   disposition, preserving historical ADR-0065 and approval scopes. No automatic acceptance.
3. Use §2.4's Linux ZIP or newly reverified exact replacement for targeted host/manual checks:
   real plugin discovery/load, intended version, user install without icon permission repair,
   reinstall/removal, portable app and legacy/coexisting-copy observations. Use authorized native
   systems; document host details or a clearly scoped owner attestation if details are unavailable.
4. Update the existing release-readiness/ADR/index/compatibility records and NR statuses with exact
   evidence. Create a docs-only review PR; retain unknowns rather than invent a pass. If an actual
   defect appears, file a new work-item ID with reproduction/impact and propose its PR separately.

**Deliverables:** a reconciled approval record, targeted Linux acceptance report tied to artifact
hash/source/host, updated progress/decision rows, and a reviewable remaining-gates list.
**Completion gates:** documented human ADR disposition, targeted PASS or explicit blocking defect,
no product/test/build/version changes, docs/citation checker liveness/checks and diff review.
**Proceed condition:** only then prepare NR-021's go/no-go packet. This batch authorizes no
rebuild, tag edit, release replacement, merge or publication; those need their own later scope.

## 8. Validation and approval rules for later execution

Binding references: [TESTING_POLICY](../docs/policies/TESTING_POLICY.md),
[ARCHITECTURE_REVIEW_GATE](../docs/policies/ARCHITECTURE_REVIEW_GATE.md),
[REALTIME_AUDIO_POLICY](../docs/policies/REALTIME_AUDIO_POLICY.md),
[DSP_POLICY](../docs/policies/DSP_POLICY.md),
[THREADING_POLICY](../docs/policies/THREADING_POLICY.md),
[compatibility family](../docs/policies/COMPATIBILITY_POLICY.md),
[release checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md) and
[RELEASE_POLICY](../docs/policies/RELEASE_POLICY.md).

- Fixes carry discriminating old-fail/new-pass regressions; state tests cycle and repeat, not
  just transition once. A checker proves liveness in the job before its own use. The narrow
  ADR-0025 GUI/OS exception requires reason, substitute verification, tracked gap and a concrete
  future test surface; inconvenience is not an exception.
- Audio changes preserve allocation/lock/IO freedom, serial chain, Mix-0/bypass nulls, factor-only
  latency, supported channels, finite recovery, click-free transitions and bulk-swap completion.
  Select relevant DSP/state/native tests and the full mandatory release gate for a candidate.
  Performance optimizations require a measured benefit and declared numerical class.
- Parameter identity/range/default/automation, state schema/acceptance, threading/order, DSP graph,
  latency, format, build/dependency/toolchain choices follow the human Architecture Review Gate.
  A green test suite cannot grant approval. No blanket permission is supplied by this roadmap.
- Preserve approved original/P1 human evidence. Only new changed surfaces require new targeted
  certification; do not demand redundant unrelated auditions. Never invent a named DAW, date,
  device or artifact hash for an older broad attestation.
- A current draft, a hosted artifact and a published release are different states. Keep notices
  alongside the chosen binary distribution, preserve traceability, and do not claim publication
  or final commercial readiness from draft creation or conformance tests.

## 9. Investigation limits and open decisions

The following describes the original investigation checkpoint; the opening current
register records subsequent source, integration and CI outcomes.

This assignment inspects current source and relevant historical findings; it does not run a DAW,
audio device, visual/accessibility audition, fresh native build or exhaustive security scan. It
reuses exact-source CI results and independently verifies release/native-report bytes as described.
No candidate was installed on a live workstation. No defect ownership is inferred from exception
location, TSan silence, runner success or a diagnostic timeout.

NR-001/002 are now closed by explicit owner confirmation. The named host scope/matrix (NR-003)
is Deferred. NR-006's publication contract is Accepted; #202 integration is now
explicitly approved, with representative cost/native visual acceptance still open.
Remaining decisions include
additional parser restrictions/coherent multiband model only if selected (NR-008/009), and public/
commercial/signing/product choices (NR-018/019/020). A current supported-host failure would change
priorities immediately; none was established by this assignment. The only ongoing API access limit
is code-scanning alert state (HTTP 403); it does not block a documentation commit or PR.

## 10. Progress tracking and evidence updates

Allowed statuses: **Pending, Investigating, Blocked, In Progress, Ready for Review, Completed,
Deferred**. Update §4's row and its item details together. A completed investigation can conclude
“retain” or “defer”; it does not imply a fix. Never reuse an NR ID or silently close another KI/RISK.

For each execution update append a row below with date, NR ID, actor/reviewer, exact source,
PR/run/artifact, result, remaining gate and any disposition/priority change. Add the new source
snapshot rather than overwriting this baseline. A new implementation starts only in a separately
authorized assignment; the investigation PR stops at human review.

| Date (UTC) | Item(s) | Progress / evidence | Remaining gate |
|---|---|---|---|
| 2026-10-31 | Investigation | Baseline `4c13688`, API/review/CI/source reconciliation, 11 release assets and three native evidence archives inspected; forward register prepared. Documentation-only PR #194 merged as `6ae102c`. | Initial investigation complete; later execution recorded below |

### Roadmap quality review

- Completed PR #187 fixes and obsolete installer/docs/pluginval/dump gaps removed from forward work.
- No P0 assigned without a confirmed severe defect; conditional commercial and manual gates labeled.
- AU, Rosetta, ScopeBuffer and restore-lock evidence kept causally distinct.
- ADR-0069 acceptance not inferred from merge; Accepted compatibility/RT/DSP decisions preserved.
- Every NR item has evidence/confidence, disposition/status, impact/risk, dependencies/order,
  approach, observable acceptance, tests, human requirements and target phase.
- Deferred triggers and direct Phase 0→4 release path prevent scope inflation and endless prerelease work.
- Remaining documentary contradictions are reported; historical attestations and unknowns preserved.

Documentation validation (2026-10-31 UTC): `check-docs.py --self-test` 700 cases and ordinary
check 177 files clean; `check-citations.py --self-test` 276 cases and `--check --base origin/main`
610 unchanged anchors; `git diff --check` clean. Local-link review found no missing file targets;
register review found 22 unique IDs/cards and the stated priority counts. The existing docs
checker emits Python invalid-escape SyntaxWarnings at script lines 18/2106; both invocations
exit 0 and no checker was modified. No product implementation is part of this plan.

### Execution update — owner decisions / NR-016

| Recorded (Asia/Shanghai) | Items | Authority / result | Remaining gate |
|---|---|---|---|
| 2026-10-31 | NR-001, NR-002 | Direct owner continuation instruction after merged #194: all relevant ADRs manually approved; real-machine testing completed/approved. Existing ADR-0069 Accepted; no fabricated test details. | Review/merge of the documentation record only; no repeat owner approval requested |
| 2026-10-31 | NR-003 | Owner explicitly defers detailed host/test matrix. | Later scoped assignment; unexecuted cases remain unverified |
| 2026-10-31 | NR-016 | Corrected live decision/version/tag/dump/navigation contradictions; preserved dated history and all engineering gates. | Documentation checker/self-test/citation/diff evidence in the review PR |

### NR-022 execution — 2026-10-31 (Asia/Shanghai)

| Evidence | Result |
|---|---|
| Prior-code full suites | 945 DSP / 10,827 state checks, zero failures |
| New State 149 on prior processor | 126 checks / 10 failures; unpolled A→B→A fails, polled controls pass |
| Corrected State 149 | 126 checks / 0 failures |
| Full corrected Release suites | 945 DSP / 10,953 state, zero failures; `MALLOC_PERTURB_=1` |
| Locked Linux VST3 conformance | strictness 10, deterministic ×3 and randomise ×3; each first attempt |
| Source checker pairs | realtime 97 self-tests; dispatch 52; portability 120; state coverage 110; ordinary checks clean |
| Local shipping-ABI check | GCC 14 VST3 requires CXXABI_1.3.15 above the 1.3.14 floor; rejected as expected for this documented local toolchain. No floor/toolchain/gate changed; pinned Clang CI remains mandatory. |
| Citation liveness | 276 self-tests; 28 automatic source anchors plus three manual shifted citations; four corresponding historical declarations moved, expected tokens unchanged |
| Source / review scope | commit `0e5e644`; stacked on owner-decision PR #195; native CI and human review pending; no merge/version/tag/release operation |

Automated evidence was produced in the existing managed Debian/GCC 14.2.0 container
with mounted source/dependency tree, not a newly claimed real-DAW audition. No source,
warning/ABI threshold, pluginval retry rule or engineering gate was weakened.

### Subsequent review packets — 2026-10-31 (Asia/Shanghai)

- **NR-022:** [PR #196](https://github.com/skyRolly/Anamorph/pull/196), source
  `4a431cac2e32493b1d2290fb9fd8d6570b41393f`, stacked on owner-decision PR #195.
  Full local preflight stopped at the unchanged ABI gate: both fresh GCC 14 VST3
  and Standalone require CXXABI_1.3.15 above 1.3.14. Earlier preflight checks ran;
  later citation/suite stages did not run inside that aggregate invocation. Their
  separate liveness/check and behavioral results above remain separate evidence.
  Pinned shipping Clang/native/sanitizer/RTSan/TSan/LTO CI and review remain mandatory.
- **NR-006:** read-only review packet prepared; actual ScopeBuffer blob remains
  `ed24ceab5ced2784d9fe96effdc46f8aeb03f472`. THREAD_MODEL now distinguishes initial
  publication from subsequent-overwrite safety. No runtime correction, new ADR
  approval or policy waiver is claimed. Proceed independently with NR-017 inventory.

### NR-017 execution — 2026-10-31 (Asia/Shanghai)

- Raw SARIF from main runs 41167465482 / 41167465497 was independently downloaded and
  hashed; all 257 results have stable snapshot IDs, exact source/rule/location/message
  and an evidence-scoped disposition in the linked CSV. C6262 remains a test stack
  estimate; the construction and constexpr reports do not demonstrate a current
  read-before-init or behavioral defect on the inspected paths. Dependency reachability/
  severity remains unassessed; no alert or analyzer configuration was modified.
- NR-017 is Completed as an inventory/triage deliverable, not as a claim that all
  diagnostics are fixed. GitHub open/fixed/dismissed state is unavailable (HTTP 403).
- Inventory review: [PR #198](https://github.com/skyRolly/Anamorph/pull/198), initial
  inventory commit `3f9c327`, stacked on #197. Documentation/checker evidence:
  700 doc self-tests / 179 files clean, 276 citation self-tests / 610 live anchors,
  exact original-SARIF/CSV comparison for all 257 records, archive hashes and relative
  links. No product, tests, CI or analyzer settings change in this packet.
- NR-006's separate packet is [PR #197](https://github.com/skyRolly/Anamorph/pull/197),
  parent `017a2e4`, stacked on source PR #196 / owner-decision PR #195.
- Source PR #196's existing CodeQL/MSVC manual workflows were requested against its
  exact ref because the automatic analyzer trigger filters require a main-base PR.
  No workflow/gate was changed. Final run outcomes remain source-specific evidence.

### Source CI checkpoint — 2026-11-01 (Asia/Shanghai)

At head `4a431cac2e32493b1d2290fb9fd8d6570b41393f`, push
[Build run 41216103432](https://github.com/skyRolly/Anamorph/actions/runs/41216103432)
has completed Linux, Windows, Intel macOS, source lint, docs, Linux LTO, fuzz,
TSan, realtime, Windows AVX2 A/B and macOS cross-slice jobs successfully. ARM macOS
and sanitizers are still in progress at this snapshot; skipped conditional review jobs
are not passed cases. PR
[merge-check run 41216269049](https://github.com/skyRolly/Anamorph/actions/runs/41216269049)
is successful; its event-specific scope does not replace the push matrix. Existing
manually dispatched [CodeQL 41217038192](https://github.com/skyRolly/Anamorph/actions/runs/41217038192)
is in progress. [MSVC 41217041554](https://github.com/skyRolly/Anamorph/actions/runs/41217041554)
subsequently completed successfully at the same source head. No incomplete or skipped
job is asserted to pass.

The completed pinned-Clang Linux job's log independently confirms **945 DSP / 10,953
state checks**, zero failures, and the state suite under a **1 MB stack**. Both its
VST3 and Standalone require CXXABI_1.3.9 / GLIBC_2.38 / GLIBCXX_3.4.31, within the
unchanged declared floor. This validates those CI artifacts; it does not turn the
separate rejected local GCC aggregate preflight into a pass or finish the remaining
platform/sanitizer/analyzer jobs.

**Recommended next batch:** review the prepared NR-006 contract options; implement only
an explicitly selected/approved protocol. Independently, NR-011's bounded transient
DSP comparison extension is the next headless engineering increment. NR-010 needs quiet,
identified hardware for actual budgets; NR-013 needs a pinned REAPER reproducer. NR-003
remains Deferred; NR-004/005/007 retain recurrence triggers; NR-018/019 remain owner/
legal/provisioning work. No merge or 0.10.0 release operation is included.


### Ordinary DSP maintenance delivery — 2026-11-13 (UTC)

[The source-bound delivery ledger](0102_DSP_DELIVERY_2026-11-13.md) supersedes no
historical measurement. Mandatory N2 audit preservation was committed first in
#237. N2-02 ordinary-duck automation correction #238 and N2-03 exact Multiband
Enable endpoints #239 are independent open reviews, with a separate disposable
combined validation branch. Nothing is merged; product remains 0.10.1 and JUCE
remains 9.0.5. At this delivery checkpoint, Proposed ADR-0074 provisionally
recommended guarded dry-state continuity for N2-01, conditional on the owner's
CPU/recovery tradeoff decision; the later hidden-state finding supersedes that
recommendation as described below. Live V2-01
claims are scoped to actual evidence; the failing mandatory H4 regression must
accompany its eventual approved correction. N2-04–07 remain confirmed P3 and
unimplemented. Next: review the independent fixes and decide H4; no release
preparation is authorized by this execution.


### H4 independent-review follow-up — 2026-11-14 UTC

A2's output-only guard misses a demonstrated hidden invalid recursive state,
so no recovery-complete candidate is recommended. The bounded state-scan
experiment catches that case but still lacks a full recovery matrix and cost
profile. The separate extreme-input zero block was traced to a wet LR4
numerator overflow (N2-08, P3 review assessment), not established as an A2 or
Mix-re-entry failure. Continue targeted recovery and representative-hardware
measurement before choosing a candidate; retain or defer H4 as owner options.
ADR-0074 remains Proposed and no H4 production change is authorized.
