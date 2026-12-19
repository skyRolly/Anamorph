# Anamorph 0.11.0 release-readiness record

## Current disposition for the verified unpublished Draft

[Draft Release 482511893](https://github.com/skyRolly/Anamorph/releases/tag/untagged-598cea7cdf8b5fa7c083)
targets the validated `0.11.0` commit. GitHub reports `draft=true` and
`published_at=null`. This record was updated after the tag.

| Area | Verified disposition |
| --- | --- |
| Owner requirements | Applicable Compatibility, Level-5 audio/visual acceptance and human Architecture Review passed on the owner's direct attestation of 2026-12-14 UTC. The attestation covers PRs #265, #261 and #268 within the release scope. Individual hosts, observations and tested artifact identities were not supplied. |
| PR #277 | Final reviewed head `ce6b18528666c542ae02375abb78245626d2c32b` has tree `9913d23500bb98056feb6799ed62839ff801dbaa`. [Build & Validate 49400789534](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/attempts/2) passed with three configured skips. The owner merged [PR #277](https://github.com/skyRolly/Anamorph/pull/277) at 22:28:36 UTC on 2026-12-14 while [macOS native evidence smoke](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/job/152077108006) and [macOS JUCE preparation](https://github.com/skyRolly/Anamorph/actions/runs/49400789534/job/152077107367) were still running. Both subsequently passed at 22:31:53 and 22:32:52 UTC. |
| Integrated release source | Merge commit `0b7ff30d2b1f1af4ca693e44622c50942b9dc7a1` has the same tree, declares version 0.11.0 and pins JUCE 9.0.7 at `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. [Build & Validate 49408978436](https://github.com/skyRolly/Anamorph/actions/runs/49408978436/attempts/2), [CodeQL 49408978312](https://github.com/skyRolly/Anamorph/actions/runs/49408978312) and [MSVC analysis 49408978305](https://github.com/skyRolly/Anamorph/actions/runs/49408978305) passed on that commit. |
| Tag and Release workflow | Annotated `0.11.0` tag object `f99e240e7085a929609589b45792cc705f52ed84` peels to the integrated release commit. It was pushed on 2026-12-14 UTC, matching the dated Changelog. [Tag-triggered Release 49424368397](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/2) finished with 19 successful jobs, including validate and draft creation, and three configured skips. [Attempt 1](https://github.com/skyRolly/Anamorph/actions/runs/49424368397/attempts/1) retained its pre-runner macOS JUCE preparation and reporting-only cross-slice cancellations. |
| Notes and assets | All eleven downloaded assets match their GitHub digests. The nine payload hashes match both `SHA256SUMS.txt` and `RELEASE_MANIFEST.txt`. The manifest identifies the release commit and Release run, and the notes match the tagged Changelog extraction. `NOTICE` and `THIRD_PARTY_LICENSES.md` accompany the Draft. The [JUCE attribution finalization](JUCE907_0110_ATTRIBUTION_FINALIZATION.md) records the LTO and unobserved-component limits. |
| Open risks | [RISK-021](../docs/FUTURE_RISKS.md#risk-021---recurrent-rosetta-test-61-failure-cause-unresolved) and [RISK-022](../docs/FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure) remain OPEN under their recorded owner dispositions and reopen triggers. The later passing runs qualify their own source only. The earlier PR #277 head `09c96912` retains its AppKit check 23 failure. |
| Later development source | Main advanced to `1a991539e95f2794d689eca2e8c5894956b119e9` via [PR #278](https://github.com/skyRolly/Anamorph/pull/278), which changed only the CodeQL and MSVC action pins. Its [Build & Validate 50423367812](https://github.com/skyRolly/Anamorph/actions/runs/50423367812) passed. The Draft remains bound to the tag and its own build. |
| Publication | Public publication awaits separate owner authorization and applicable [commercial and legal decisions](../docs/COMMERCIAL_STATUS.md#4-open-owner--legal-decisions). |

## Historical version-finalization decision - 2026-12-14 UTC

The repository owner explicitly attests **PASS** for all applicable 0.11.0
compatibility, Level-5 audio/visual acceptance and human Architecture Review,
including the release scope of PRs #265, #261 and #268. This is a direct human
owner attestation, not a GitHub approval, agent-performed testing or an inferred
per-host result. Individual host identities, dates, measurements, observations
and human-tested binary hashes were not supplied and are not recorded.
Earlier scoped approvals remain valid within their recorded boundaries.

The owner authorizes a narrowly scoped 0.11.0 version PR, its merge after its
required checks and repository protections, an annotated tag only after the
exact integrated versioned main passes all applicable gates, and creation of
an unpublished Draft by the existing tag-triggered Release workflow. Public
publication is not authorized. The changelog date is intended to be the actual
UTC tag date and must be corrected and revalidated if that date changes.

| Area | Disposition at this checkpoint |
| --- | --- |
| Integrated baseline | Main `e5a8853125af78ab33071d97aaccfc3335b19354`, tree `56e805184657676323a43b50a541c8870c9f76b9`, is version 0.10.1 with JUCE 9.0.7 at `ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. Its [Build & Validate 49227370196](https://github.com/skyRolly/Anamorph/actions/runs/49227370196) passed 19 jobs with three configured skips and its [CodeQL 49227370193](https://github.com/skyRolly/Anamorph/actions/runs/49227370193) passed. This does not validate a future 0.11.0 commit. |
| Human requirements | Compatibility, Level 5 and applicable human Architecture Review: **PASS, owner-attested** on 2026-12-14. [Owner checklist](RELEASE_0.11.0_OWNER_CHECKLIST.md), [Architecture Review](RELEASE_0.11.0_ARCH_REVIEW_PACKET.md), [compatibility record](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md) and [Level-5 record](../docs/procedures/LEVEL5_AUDITION.md) preserve scope and missing detail. |
| Open risks | [RISK-021](../docs/FUTURE_RISKS.md#risk-021---recurrent-rosetta-test-61-failure-cause-unresolved) remains OPEN and separate. [RISK-022](../docs/FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure) recurred on PR #277; three focused diagnostic replays did not reproduce it or establish a correction. On 2026-12-14 UTC the owner deferred active investigation and accepted the unresolved residual risk for continued 0.11.0 preparation conditional on all mandatory gates. This is not a causal repair or test waiver. |
| JUCE attribution | Selected pinned notice texts and matching Release binary/debug evidence have been verified within the [attribution finalization record](JUCE907_0110_ATTRIBUTION_FINALIZATION.md). LTO and unobserved-component limitations remain explicit; release assets must carry NOTICE and THIRD_PARTY_LICENSES. Legal/commercial decisions are separate and remain open. |
| Exact candidate and Draft | PR #277 head `09c96912eba0e28cc5235232ff6d2608b159b27e` failed [Build 49256800917, native Intel job 151540756816](https://github.com/skyRolly/Anamorph/actions/runs/49256800917/job/151540756816) at AppKit check 23 after 7,621 DSP and 17,207 State checks passed; that head remains failed. The owner permits this disposition and a revised candidate to proceed to normal exact-head validation. Unchanged PR, final-main and tag-triggered Release gates remain required; any mandatory failure stops progression and retains its evidence. |

## Historical preparation snapshot - 2026-12-14 03:52 UTC

The following snapshot predates the owner attestation, the `e5a88531` main
result and the version-finalization authorization above. It is retained for
its original evidence and is not the current disposition.

Status as of 2026-12-14 03:52 UTC: **preparation only; not release-ready**.
After the owner merged PRs #274 and #275, main is
`4c585246ba0812ba76e3c0d9692d40d7ab9733db`, tree
`42d64a3bbd494dc2644deced42b33405c535d397`. It still declares product version
0.10.1 and pins JUCE 9.0.7 at
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The existing
[Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/49202352620)
and [CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/49202352815)
runs are not complete. No 0.11.0 versioned candidate has been built. The owner
authorized a review-branch version change after the engineering and integrated
CI gates permit it, not a merge, tag, release or publication.

## Readiness matrix

**Historical matrix — 2026-12-14 03:52 UTC.** The pending gates and instructions
below predate the owner attestation and version-finalization authorization;
the Current disposition section above supersedes them.

| Area | Evidence and present disposition | Remaining gate |
| --- | --- | --- |
| Normal build and tests | **PENDING.** The current integrated [Build & Validate 49202352620](https://github.com/skyRolly/Anamorph/actions/runs/49202352620) has not completed; its macOS job did pass native and Rosetta DSP and State. Earlier main [run 49167681691](https://github.com/skyRolly/Anamorph/actions/runs/49167681691) failed Test 61 on translated x86_64; its subsequent translated State suite did not run. | Inspect the existing current-main runs. After authorized preparation merges and the version change, run one unchanged normal Build & Validate for the exact versioned candidate. Require all selected gates, both DSP and State, including Rosetta, to pass. Stop and retain evidence on any failure. A later pass does not establish a causal fix. |
| Open Test 61 risk | **OPEN; cause and product impact unknown.** The confirmed recurrence and four nonreproducing Phase II full-DSP executions have distinct identities in the [Phase II report](https://github.com/skyRolly/Anamorph/blob/dc67f1a242577882f2c2144ffd13177d73361b17/TEST61_PHASE2_REPORT.md). None ran State. | [Risk-disposition PR #274](https://github.com/skyRolly/Anamorph/pull/274) was integrated as `cdbfae37f8334e4442bfacdce8d2df6281a7bde8`; RISK-021 remains open. Reopen active investigation on the defined CI recurrence or supported real-host observation. Deferral is not a waiver or final risk acceptance. |
| JUCE integration and overlays | **INTEGRATED.** ADR-0084 and PR #271 document the approved 9.0.7 scope and its exact source, overlay and inventory identities. The [reviewed-head build](https://github.com/skyRolly/Anamorph/actions/runs/49156834747) passed 19 jobs with three configured skips at `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`; it is not validation of later main. The initial merged-main build was cancelled. | Normal exact-candidate platform checks and the distinct native acceptance below remain required. |
| Third-party attribution | **REVIEW REQUIRED.** `NOTICE` is reconciled against selected texts in the clean pinned JUCE tree using `scripts/verify_juce_attribution.py`; its self-test detects omissions. This is a bounded text check, not legal advice, a complete transitive-source audit, or proof of every final binary's linked contents. Matched Windows Release PDB/PE records establish selected linked code, including all three stb headers; matched Linux and macOS debug identities establish additional selected linked code. Evidence and limits are recorded in the [attribution inventory](juce907-release-attribution-20261214/README.md). | Complete remaining exact-candidate and unobserved-component assessment and review JUCE licensing tier, VST3 terms and distribution obligations. Publish the policy-required `NOTICE` and `THIRD_PARTY_LICENSES.md` assets with every authorized binary distribution. |
| Architecture and compatibility | **SCOPED APPROVALS RETAINED; release review evidence to be confirmed.** ADRs 0074, 0075, 0080, 0081, 0082, 0083 and 0084 record their respective decisions; integration does not itself extend their approval scope. Some #261 and #265 implementation decisions explicitly record owner-authorized AI technical review, which is not independent human review. HD-15/HD-37 still defer the wider production LR4 candidate. | The release policy requires human Architecture Review of gated changes. Confirm the recorded human review covers applicable final-source scope; do not infer it from AI review or reopen settled implementation approvals without new evidence. Review remaining compatibility acceptance conditions. |
| Changelog | **AUDITED FOR CURRENT SOURCE.** The Unreleased entries cover the integrated JUCE, Chorus, Dimensional, H4, Mix/Apply, Enable and keyboard work. PR #270's direct re-prepare safeguard has no independently demonstrated user-visible change in the normal engine path; PR #268's diagnostic-only LR4 work does not activate production code. The policy calls for user-visible entries. | Recheck the final integrated diff before the owner-authorized version/date step; do not make a release entry or version bump in this preparation. |
| Parameter, state and plugin compatibility | **MANUAL ACCEPTANCE OPEN for the applicable final candidate.** Existing exact-scope historical owner approvals remain valid as recorded; no new host or artifact is inferred. | Exercise IDs, ranges, defaults, AU/VST3 identity, sessions and prior presets, A/B, Undo/Redo and automation in the applicable named hosts and formats. |
| Native GUI and keyboard | **OPEN.** Xvfb, controlled native replay, hosted compilation and pluginval are not physical-keyboard or named-host acceptance. | Check Linux/X11, Windows and macOS Save Preset with both physical keys, repeat/overlap, focus, text ordering, multi-editor lifetime and accessibility; retain platform-specific limitations. |
| Audible behavior, PDC and performance | **OPEN for applicable final-candidate coverage.** The owner's LRV2-G50 audio attestation and earlier Level-5 approvals retain their documented scopes; they are not relabelled as 9.0.7 final-binary evidence. | Check H4 and Mix transitions, Apply/Match and retained state, Dimensional musical behavior, oversampling/Bypass/algorithm PDC, and callback deadlines, including 192 kHz/8x with 64/128-frame buffers and one, two, four and eight instances where supported. |
| Level 5, packaging and release | **OPEN.** Previous owner attestations remain historical evidence; a successful automated run is not a new listening sign-off. | Complete the applicable owner Level-5 and release checklist, check exact-binary assets and notices, and obtain separate authorization for merging the version PR, tag, draft release and publication. |

## Applicable decision and acceptance scopes

**Historical scope review.** The remaining-evidence column records the earlier
checkpoint, not additional approval requests after the current owner attestation.

| Decision | Retained disposition | Remaining release-specific evidence |
| --- | --- | --- |
| ADR-0070 ScopeBuffer | The owner accepted item 5's measured cost on the recorded physical Intel Mac and workloads, and separately attested the then-applicable manual gates. The accepted atomic-window contract is unchanged. | Keep Test 61 open and its normal gate blocking; the historical cost acceptance does not establish other machines, GUI/FFT cost or this anomaly's cause. |
| ADR-0074 H4 | HD-04 was accepted and PR #263 integrated the recovery. | Named-host reconstruction, Mix transitions, PDC and callback deadlines remain separate. |
| ADR-0075 and D265 | HD-06 and the bounded implementation decisions were accepted; PR #265 integrated recovery and Apply authority. The protocol record identifies owner-authorized AI technical review. | Confirm any required human Architecture Review coverage for release and exercise actual host recovery, Apply, Match and state behavior. |
| ADR-0080 and ADR-0081 Chorus | The owner explicitly reviewed the production Chorus compatibility exception and the Depth default; the LRV2-G50 audio attestation retains its documented scope. | Check the applicable final-binary state, preset, automation, host and performance matrix without inventing a new host attestation. |
| ADR-0082 Dimensional | HD-05 was accepted and PR #264 integrated the clock correction. | Check applicable named-host transitions, timing and musical acceptance. |
| ADR-0083 native confirmation | HD-12 and subsequent bounded amendments were accepted and PR #261 integrated them; the Darwin and Windows records identify owner-authorized AI technical review. | Confirm applicable human Architecture Review coverage for release and test physical input, focus, accessibility and the actual hosts. |
| ADR-0084 JUCE 9.0.7 | The owner approved the implementation scope and PR #271 integrated it. That approval is not native-host, Level-5 or release acceptance. | Complete the remaining attribution assessment and applicable final-source compatibility, host and release gates. |
| HD-15 / HD-37 | The existing instruction ceilings and deferral of the wider production LR4 candidate remain binding. | No production activation is proposed; any future activation requires its own specified correctness, cost and owner gates. |

## Owner-only validation handoff

**Historical handoff, not a current task list.** The owner has since attested
Compatibility, Level-5 and applicable human Architecture Review PASS and
authorized the version PR, guarded merge, annotated tag and unpublished Draft.
The exact-candidate CI, integrated-main and Release workflow gates applied
to creation of the Draft. See Current disposition for their results and the
remaining owner publication decision.

For each new native result record the final source commit and tree, effective
JUCE and overlay identity, loaded binary SHA-256 and format, build settings,
host and version, OS and CPU, audio device and driver, sample rate,
oversampling, buffer size, instance count, UTC time, procedure and result.
Keep injected extreme DSP stimuli in offline test-owned buffers, never on
physical audio monitoring hardware.

1. Confirm the final release scope and applicable existing Architecture Review
   decisions, legal/distribution review and native host matrix. Approve any
   new scope separately if required.
2. Execute the compatibility, physical keyboard, focus/accessibility, audible,
   PDC and performance checks in the matrix on the identified candidate.
   Record unavailable environments as unexecuted rather than inferred passes.
3. Complete applicable [Level-5 listening and visual acceptance](../docs/procedures/LEVEL5_AUDITION.md). Preserve the
   earlier attested results without inventing their missing host or artifact
   identities.
4. After separately authorized preparation merges and the owner-authorized
   review-branch version change, run the ordinary final-source validation
   described above on the eventual integrated versioned candidate. Verify individual
   jobs, configured skips, artifacts, source identities and all required PR,
   security and platform checks. A failed mandatory gate stops preparation and
   retains its logs and artifacts.
5. Separately authorize the tag, draft release and any later publication only
   after the existing release policy and compatibility checklist are satisfied.

No additional Rosetta diagnostic campaign, failure waiver, retry policy or
change to release-gate semantics is proposed by this record.

The consolidated [owner validation checklist](RELEASE_0.11.0_OWNER_CHECKLIST.md)
contains the platform, format, procedure and evidence fields. The focused
[Architecture Review coverage packet](RELEASE_0.11.0_ARCH_REVIEW_PACKET.md)
identifies only approval scopes that still need a human-review record or
limited review. The historical approvals described above remain intact.
