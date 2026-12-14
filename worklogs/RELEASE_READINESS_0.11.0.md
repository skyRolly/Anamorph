# Anamorph 0.11.0 release-readiness record

Status as of 2026-12-14 UTC: **preparation only; not release-ready**. Main
`98232689b7dd689b61ff3c56a1842a3d79ed9d25`, tree
`65f37e55175e5fe797f40eb184bb96306afbb7e6`, still declares product version
0.10.1 and pins JUCE 9.0.7 at
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`. The final integrated source and
any separately authorized version change have not been selected. This record
creates no tag, draft, release, acceptance or permission to merge.

## Readiness matrix

| Area | Evidence and present disposition | Remaining gate |
| --- | --- | --- |
| Normal build and tests | **BLOCKED.** Main [Build & Validate 49167681691](https://github.com/skyRolly/Anamorph/actions/runs/49167681691) failed Test 61 on translated x86_64; its subsequent translated State suite did not run. | After separately authorized preparation merges and any separately authorized version change, run one unchanged normal Build & Validate for the exact integrated candidate. Require all selected gates, both DSP and State, including Rosetta, to pass. Stop and retain evidence on any failure. A later pass does not establish a causal fix. |
| Open Test 61 risk | **OPEN; cause and product impact unknown.** The confirmed recurrence and four nonreproducing Phase II full-DSP executions have distinct identities in the [Phase II report](https://github.com/skyRolly/Anamorph/blob/dc67f1a242577882f2c2144ffd13177d73361b17/TEST61_PHASE2_REPORT.md). None ran State. | Review the separate [risk-disposition PR #274](https://github.com/skyRolly/Anamorph/pull/274). Reopen active investigation on the defined CI recurrence or supported real-host observation. Deferral is not a waiver or final risk acceptance. |
| JUCE integration and overlays | **INTEGRATED.** ADR-0084 and PR #271 document the approved 9.0.7 scope and its exact source, overlay and inventory identities. The [reviewed-head build](https://github.com/skyRolly/Anamorph/actions/runs/49156834747) passed 19 jobs with three configured skips at `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`; it is not validation of later main. The initial merged-main build was cancelled. | Normal exact-candidate platform checks and the distinct native acceptance below remain required. |
| Third-party attribution | **REVIEW REQUIRED.** `NOTICE` is reconciled against selected texts in the clean pinned JUCE tree using `scripts/verify_juce_attribution.py`; its self-test detects omissions. This is a bounded text check, not legal advice, a complete transitive-source audit, or proof of every final binary's linked contents. Selected macOS bitcode definitions were verified on both slices; Windows archive-index evidence is partial and does not prove per-object or final-link contents. See the [JUCE upgrade review](JUCE907_UPGRADE_REVIEW.md). | Complete the remaining platform/final-link inventory assessment and review JUCE licensing tier, VST3 terms and distribution obligations. Publish the policy-required `NOTICE` and `THIRD_PARTY_LICENSES.md` assets with every authorized binary distribution. |
| Architecture and compatibility | **SCOPED APPROVALS RETAINED; release review evidence to be confirmed.** ADRs 0074, 0075, 0080, 0081, 0082, 0083 and 0084 record their respective decisions; integration does not itself extend their approval scope. Some #261 and #265 implementation decisions explicitly record owner-authorized AI technical review, which is not independent human review. HD-15/HD-37 still defer the wider production LR4 candidate. | The release policy requires human Architecture Review of gated changes. Confirm the recorded human review covers applicable final-source scope; do not infer it from AI review or reopen settled implementation approvals without new evidence. Review remaining compatibility acceptance conditions. |
| Changelog | **AUDITED FOR CURRENT SOURCE.** The Unreleased entries cover the integrated JUCE, Chorus, Dimensional, H4, Mix/Apply, Enable and keyboard work. PR #270's direct re-prepare safeguard has no independently demonstrated user-visible change in the normal engine path; PR #268's diagnostic-only LR4 work does not activate production code. The policy calls for user-visible entries. | Recheck the final integrated diff before the owner-authorized version/date step; do not make a release entry or version bump in this preparation. |
| Parameter, state and plugin compatibility | **MANUAL ACCEPTANCE OPEN for the applicable final candidate.** Existing exact-scope historical owner approvals remain valid as recorded; no new host or artifact is inferred. | Exercise IDs, ranges, defaults, AU/VST3 identity, sessions and prior presets, A/B, Undo/Redo and automation in the applicable named hosts and formats. |
| Native GUI and keyboard | **OPEN.** Xvfb, controlled native replay, hosted compilation and pluginval are not physical-keyboard or named-host acceptance. | Check Linux/X11, Windows and macOS Save Preset with both physical keys, repeat/overlap, focus, text ordering, multi-editor lifetime and accessibility; retain platform-specific limitations. |
| Audible behavior, PDC and performance | **OPEN for applicable final-candidate coverage.** The owner's LRV2-G50 audio attestation and earlier Level-5 approvals retain their documented scopes; they are not relabelled as 9.0.7 final-binary evidence. | Check H4 and Mix transitions, Apply/Match and retained state, Dimensional musical behavior, oversampling/Bypass/algorithm PDC, and callback deadlines, including 192 kHz/8x with 64/128-frame buffers and one, two, four and eight instances where supported. |
| Level 5, packaging and release | **OPEN.** Previous owner attestations remain historical evidence; a successful automated run is not a new listening sign-off. | Complete the applicable owner Level-5 and release checklist, check exact-binary assets and notices, and obtain separate authorization for versioning, tag, draft and publication. |

## Applicable decision and acceptance scopes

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
4. After separate authorization for any preparation merges and version change,
   run the ordinary final-source validation described above. Verify individual
   jobs, configured skips, artifacts, source identities and all required PR,
   security and platform checks. A failed mandatory gate stops preparation and
   retains its logs and artifacts.
5. Separately authorize the tag, draft release and any later publication only
   after the existing release policy and compatibility checklist are satisfied.

No additional Rosetta diagnostic campaign, failure waiver, retry policy or
change to release-gate semantics is proposed by this record.
