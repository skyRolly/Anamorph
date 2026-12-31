# RELEASE_COMPATIBILITY_CHECKLIST.md

## 0.11.1 owner attestation - recorded 2026-12-30 UTC

The owner confirmed completion and PASS for applicable release compatibility
before tagging `7d6b7093`. This [release-scope record](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft)
supplies no individual host, device, execution date, measurement or loaded
binary hash. Earlier test records retain their own scope.

## 0.11.0 owner attestation - 2026-12-14 UTC

The repository owner explicitly confirms **compatibility: PASS**, **Level-5
audio/visual acceptance: PASS**, and **human Architecture Review: PASS** for
all applicable 0.11.0 release scope, including PRs #265, #261 and #268. This
is a human owner attestation, not an agent-executed test. Individual host,
format, device, test date, measurement, observation and tested binary hash
were not supplied; none is inferred. The versioned candidate and tag-triggered
workflow must still pass their own unchanged automated checks. Publication and
commercial/legal decisions remain separate. Earlier dated checkpoints below
are retained as historical records and do not override this attestation.

## Historical 0.11.0 preparation - 2026-12-14 03:52 UTC

The [release-readiness matrix](../../worklogs/RELEASE_READINESS_0.11.0.md)
separates historical approvals, the open Test 61 risk, final-source CI and the
remaining owner-only native, compatibility and Level-5 checks. No new release
acceptance or version, tag, draft or publication authorization is inferred.

## LRV2-G50 production disposition — 2026-12-04

The owner selected LRV2-G50, attests native DAW audio quality PASS and waives
further blind A/B. The owner now explicitly rejects the prior dual-revision
proposal and accepts the changed conventional Chorus sound for existing
internal-tester sessions, presets, A/B states and automation. Their stored
parameter values and readable state, public IDs, identity and host latency
must remain intact. No legacy mode, new revision property or old-sound
migration is authorized. [Accepted ADR-0080](../architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md)
records the owner's human review and exact bounded compatibility and DSP-policy amendments.

**At the 2026-12-04 checkpoint, release compatibility remained open.** The owner approved the Architecture Review
and the bounded decision. PR #256 is on main at `2e47cdc6`, with passing automated
Build & Validate, CodeQL and MSVC analysis. Named-host performance, native PDC,
session and preset recall, automation playback, GUI, and applicable manual
platform checks remain open. The audio attestation retains its original scope.

**JUCE 9.0.7 integration:** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) is merged on main under [ADR-0084](../architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md). The 2026-12-14 UTC owner attestation above covers the applicable 0.11.0 release scope. Individual native-host and tested-binary details remain unrecorded. Earlier results retain their original version scope.

## Chorus Depth default change (ADR-0081)

Human Architecture Review approved the unified 10% default and its narrowly scoped
effect on partial or damaged state. Check the final binary and target hosts before
closing this checklist. Load a prior session with explicit 50%, a readable state with
no usable Depth, a saved user preset, and both A/B slots. Verify the host default shows
10%, restored explicit values and automation remain addressable, and old payloads
reach 10% only when existing rules select the fallback. Check VST3/AU and any host that
suppresses or caches default parameter metadata. The owner later attested the
applicable 0.11.0 manual scope on 2026-12-14; individual results were not supplied.

## Historical ADR-0077 parallel nonshipping Chorus candidates

[Accepted ADR-0078](../architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
authorizes four owner-reviewed nonshipping research configurations only. It
does not pass this production checklist or waive any of its four compatibility
exception conditions. Owner installation still requires its pre-install gates.

**Production integration blocked.** Both 9 ms and 8 ms change the sound of
saved sessions with engaged Chorus. Both use the same parameter IDs, state
format and plugin identity. The owner authorized nonshipping builds for
listening and reserved the production compatibility decision. Final selection,
human Architecture Review, Level 5, and the release checklist remain pending.
[Proposed ADR-0077](../architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

## ADR-0077 pre-implementation compatibility review — 2026-12-01 UTC

**Historical hard stop.** The owner had selected the 9 ms conventional Chorus centre. A
constant-only retune would change the playback of previously saved Chorus
sessions, presets, automation and A/B slots. The prior release passes below
apply to their recorded builds. The [Chorus checklist disposition](../../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md#compatibility-checklist-disposition)
records each item for this proposal and the human review required by the
[compatibility policy](../policies/COMPATIBILITY_POLICY.md#the-only-exception).

## 0.10.1 tagged draft — 2026-11-07 UTC

Tagged source `8a0bdbc0e1beb48988fe73e0aca193c2d8d1d18c` passed final-main Build
42358123032 and tag-triggered Release 42361592620. The [roadmap](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md)
records independently inspected release metadata and assets. The applicable checklist is
complete within the scopes below; no specific human-tested artifact or named DAW result is
inferred from the owner's attestation.

| # | Item | Disposition |
|---|---|---|
| 1 | Parameter IDs and ranges | **PASS** — unchanged registry source, State tests and inspected plugin identities. |
| 2 | Serialization schema | **PASS** — registry and legacy/round-trip State regressions on the tagged build. |
| 3 | Presets | **PASS** — State/preset tests and the owner's completed applicable manual validation. |
| 4 | Pluginval | **PASS** — configured strictness and both modes in the tagged platform jobs. |
| 5 | Host matrix | **PASS — owner-attested** within the previously accepted scope; broader NR-003 cases remain deferred. |
| 6 | Latency/PDC | **PASS** — existing latency and restore regressions on the tagged source. |
| 7 | Automation playback | **PASS — owner-attested** within the recorded scope; individual hosts and lanes are NOT RECORDED. |
| 8 | Session reload | **PASS** — State/legacy restore regressions and completed applicable owner-attested manual validation. |

The pre-0.9.1 `Anmf` to `RTec` identity limitation remains documented under ADR-0023/KI-016.
This post-tag record is not part of the tagged source; publication remains unauthorized.

## 0.10.1 reader-consumption follow-up — 2026-11-07 UTC

After PR #228, main `82a0a54867dc6c237d5d7de1dafeff347afff3b6` passed Build
42325517624, CodeQL 42325776630 and PREfast 42325776544. A separately reviewable
evidence-tool correction now rejects an unchanged checksum for enabled readers; the
supplied archive passes the stronger control. This changes no product or compatibility
contract and does not reopen the owner's completed human acceptance or ADR-0070 item 5.
[PR #229](https://github.com/skyRolly/Anamorph/pull/229) requires owner review/merge and
the resulting final source requires CI before a tag. Existing named-host and artifact-specific
observations remain within the scopes below.

## 0.10.1 post-#227 source — 2026-11-07 UTC

Owner-reviewed #227 merged as `31cec040a7daf2d637e3e2f9e1ba33ca29de6102`, with the
same tree as reviewed head `4e98cd0ab8cca340dfb147f53478ec0020e08d0f`. Its exact-head
Build 42311608546, merge check 42311613211, CodeQL 42311613379, PREfast 42311613132
and Dependency Review 42311613204 passed. The post-#225 main Build 42309303938,
CodeQL 42309303932 and PREfast 42309303934 also passed. Post-#227 main Build
42316248559 passed 16 selected jobs with three conditional skips; CodeQL 42316248679
and PREfast 42316248708 passed. The separate UTC date-correction PR and eventual
final-main source require their own checks; tag-triggered release validation has not
run. No new product behavior is introduced by these records.

The candidate assessments below and completed owner-attested manual gates retain
their recorded scopes. ADR-0070 item 5 is owner-approved as recorded in the integrated
evidence. The date-correction branch does not add named-host observations or establish
the identity of a human-tested artifact.

## 0.10.1 owner continuation — 2026-11-07 (Asia/Shanghai)

PR #225 is merged as `1a4927636f7229ddb64748590f2bf295c6f865ec`, including PR #226's
workflow-only changes. The owner directly attests Level-5 PASS, all other applicable
manual validations complete, and applicable human acceptance of completed roadmap work.
The owner separately approves ADR-0070 item 5's measured cost in the documented scope.
No specific DAW, host configuration, tested artifact hash or individual observation is
inferred; these are **NOT RECORDED**. Existing detailed host-matrix expansion is not
invented. See the [native evidence](../../worklogs/NATIVE_VALIDATION_PACKAGE.md).

Items 1–8 retain the 0.10.1 candidate assessments below. Human portions are complete by
owner attestation within the stated scope; the prior exact-head CI passed. Post-merge
Build 42309303938, CodeQL 42309303932 and PREfast 42309303934 must complete on the
merged source, and the separately reviewed evidence-update PR needs its own final-head
checks. This record is not a claim about release artifacts that do not yet exist.

## 0.10.1 candidate — preparation in progress (2026-11-06 UTC)

Selected integrated baseline: `55bdbdea090152f635d442916f4f0547e4626600`, JUCE 9.0.5
`d60b7a78030661574a615b586d9325ba7a7fa7dd`. The version-preparation PR is not yet merged;
its final head and eventual main commit require their own CI. Neither this baseline nor CI is
claimed to be the particular artifact used for the owner's human testing. The owner's present
Level-5 PASS and acceptance of **completed** roadmap work apply to this baseline within their
recorded scopes; exact tested artifacts, dates, hosts and observations are **NOT RECORDED**.
Prior completed 0.10.0 host/automation/recall attestations remain valid for their recorded scope;
the broader named-host matrix NR-003 remains deferred and no unexecuted case is claimed.

| # | Item | Candidate disposition and evidence |
|---|---|---|
| 1 | Parameter IDs and ranges | **Baseline verified; final-head CI pending.** `src/PluginParameters.*` and `src/InternalState.h` are unchanged against tag 0.10.0; registry/State tests in baseline Build [42283851839](https://github.com/skyRolly/Anamorph/actions/runs/42283851839). |
| 2 | Serialization schema | **Baseline verified; final-head CI pending.** Registry diff is citation-line maintenance; legacy/round-trip/restore regressions ran in the baseline Build. ADR-0068 and existing migrations remain. |
| 3 | Presets | **Baseline verified; final-head CI pending.** Baseline State tests plus owner Level-5 PASS; no individual manual observations supplied. |
| 4 | Pluginval both modes | **Baseline CI passed; final-head CI pending.** Baseline Build ran the configured platform gates; tag-triggered builds remain independently required. |
| 5 | Host matrix | **Historical completed gate and owner acceptance retained within their scopes.** No new named DAW or detailed NR-003 cases are asserted. |
| 6 | Latency/PDC | **Baseline verified; final-head CI pending.** Existing latency and restore regressions ran in the baseline Build; the source diff does not intentionally change latency. |
| 7 | Automation playback | **Historical completed gate and owner acceptance retained within their scopes.** No specific host or lanes were supplied for the present attestation. |
| 8 | Session reload | **Baseline verified; final-head CI pending.** Legacy/field-capture and restore regressions plus historical owner acceptance; no new tested artifact is inferred. |

The boxes are not yet declared 8/8 for a final release commit. Final-source CI, the
ADR-0070 representative performance/cost condition and owner merge remain open. See
[the execution register](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md).


**JUCE 9.0.5 human acceptance: PASS — owner-attested**, recorded 2026-11-04
(Asia/Shanghai). Level-5 listening and native/manual acceptance are complete for this upgrade;
this is separate from the historical 9.0.4 approval. Architecture Review remains Accepted.
Exact tested payload/environment details were not supplied; see the [reconciliation worklog](../../worklogs/JUCE905_UPGRADE_REVIEW.md).
PR #213 is merged; no release publication is authorized.

This records broad acceptance for the integrated JUCE upgrade. It does not assert individual
named-host results or complete an artifact-specific release checklist. Exact tested source/payload,
execution date and environment fields remain NOT RECORDED; original release records are unchanged.

## Owner continuation decisions — 2026-10-31 (Asia/Shanghai)

The owner instructs continuation from merged PR #194 and states:

> All relevant ADRs have been manually approved.
>
> Real-machine testing has been manually completed and approved by the owner.

This explicit confirmation closes **NR-001** (ADR-0069 final acceptance and ADR-0065
supersession) and **NR-002** (targeted current Linux real-machine acceptance) without
requesting redundant testing. It is an **owner attestation**, not testing performed
by the agent. Actual test date, DAW/version, OS/CPU, format/device, individual scenario
outcomes and selected test-artifact hash were not supplied and are **NOT RECORDED**.
The instruction applies to the current roadmap/candidate; it does not assert a
particular asset hash was the owner's tested file.

The owner separately directs **NR-003 Deferred**: the detailed host compatibility/test
matrix belongs to a later phase. No unexecuted case is marked passed and no named DAW
is upgraded to Verified. Earlier broad original/P1 attestations remain historical.

Fresh inspection finds `main` at `6ae102ca72d83eb07c0a84d76465b26c457cdc16` (merged #194),
with product/test/packaging/build/workflow inputs unchanged from `4c13688`. Draft
429760301 remains unpublished at tag/source `4c13688`, normal Release 7 / run 41173229942,
with 11 assets. Existing automated evidence in the roadmap remains source-applicable;
this approval does not waive future checks or authorize merging or release operations.


Hard compatibility gate. **Every box must be checked before a release ships.** This enforces
`docs/policies/COMPATIBILITY_POLICY.md` and its subset policies. A failed item blocks the release
(or requires the COMPATIBILITY_POLICY exception: ADR + migration + Architecture Review).

## 0.10.0 P1 replacement — targeted validation complete

**COMPLETE — owner attestation recorded 2026-10-30 (Asia/Shanghai).** In direct response
to the request to validate the verified PR #187 candidate, the owner states:
“Human validation has been completed”. This clears the targeted manual gate for runtime
source `9f9a76ea9ea848f406362553ed29b51770ac375a`, CI Build 1952 / run 40988058477.

The requested scope was invalid host/text parameter recovery (including Output Gain returning
to 0 dB and Density to 0.5), subsequent finite automation, session/preset/A-B/Settings recall,
and latency/PDC after restore/re-prepare. Individual per-item results, actual audition date,
DAW/version, OS/CPU, format, device/session and selected artifact hash were not supplied and
remain **NOT RECORDED**. No measurements or environments are inferred from the completion
statement. Candidate identity follows the immediately preceding request and verified downloads.

All 13 running jobs in Build 1952 passed; PR checks, CodeQL, MSVC analysis and dependency
review also passed. Five candidate platform/installer archives were downloaded and checked
against their API digests, versions and source provenance. Architecture Review of ADR-0067/0068
was already approved separately. The original 2026-10-29 approval and unrelated manual checks
remain preserved below. Evidence: `worklogs/RELEASE_READINESS_0.10.0.md` and
`worklogs/release-0.10.0-p1/validation.json`.

The replacement is now built from `b085c87`, whose runtime matches this validated candidate.
Final-main Build 1956 and normal tag-triggered Release 5 passed every mandatory gate;
all 11 new draft assets were downloaded and verified. This completion record adds no manual
observations. Execution remains **draft only**; no public publication occurred or is authorized.
Final identities/hashes: `worklogs/release-0.10.0-p1/draft-replacement.json`.

| # | Replacement-candidate item | Evidence / result |
|---|---|---|
| 1 | Parameter IDs unchanged | **PASS** — all 36 registry entries/fixture unchanged; candidate state suite passes |
| 2 | Serialization schema verified | **PASS** — fields and valid finite encoding unchanged; approved invalid-value repair and legacy/round-trip regressions pass |
| 3 | Presets and A/B recall | **PASS** — candidate factory/user/A-B regressions plus targeted owner completion attestation |
| 4 | Pluginval, both modes | **PASS** — mandatory native VST3/AU matrix, strictness 10, each mode ×3 in Build 1952 |
| 5 | Host matrix | **PASS** — original unrelated owner validation retained; changed-behavior targeted validation now complete |
| 6 | Latency reporting | **PASS** — candidate impulse/priming/callback regressions and targeted restore/re-prepare PDC validation complete |
| 7 | Automation playback | **PASS** — finite/raw-readback and non-finite boundary regressions plus targeted owner completion |
| 8 | Session reload | **PASS** — legacy/field-capture and coherent callback-save regressions plus targeted owner completion |

## Original-candidate gate — 0.10.0 / JUCE 9.0.4 (completed 2026-10-30)

The owner states that Human Level-5 listening and all other required manual validations have
already been completed and approved for this release. This is a new 0.10.0 attestation, not a
carry-forward of the 0.9.9 approval and not a test performed by the agent. Actual test dates,
artifact hashes, DAWs/versions, OS/CPU, formats, devices, sessions and lanes were not supplied.
No redundant manual testing is requested. Automated gates must still pass on the release tree.

| # | Item | 0.10.0 on JUCE 9.0.4 |
|---|---|---|
| 1 | Parameter IDs unchanged | **PASS** — implementation/registry fixture unchanged from 0.9.9; fresh state suite 5942 checks, zero failures |
| 2 | Serialization schema verified | **PASS** — no field/reader change; fresh schema, round-trip, legacy and NaN-save regressions pass |
| 3 | Presets migrated | **PASS** — owner manual approval plus fresh factory/user, A/B and NaN-save state regressions |
| 4 | Pluginval passed (both modes) | **PASS** — fresh local Linux VST3, locked v1.0.4, strictness 10, deterministic ×3 and randomise ×3, every pass on its first attempt |
| 5 | Host matrix verified | **PASS — owner attestation**, 2026-10-29; individual environments not supplied |
| 6 | Latency reporting verified | **PASS** — DSP/parameter implementation unchanged from 0.9.9; fresh DSP 945 / 0 and state 5942 / 0, including latency regressions |
| 7 | Automation playback verified | **PASS — owner attestation**, 2026-10-29; individual environments/lanes not supplied |
| 8 | Session reload verified | **PASS — owner attestation** of required manual validations, including prior-version recall; automated legacy/field-capture tests independently required |

Source audit, architecture approvals, automated evidence and draft-only execution are recorded in
`worklogs/RELEASE_READINESS_0.10.0.md`. Existing Accepted ADR-0062 through ADR-0066 cover the native
resource/package changes; the version-only CMake edit introduces no architecture decision.
The local compatibility gate is **8/8 PASS**, combining measured headless results and the owner's
manual approval. The independent platform and packaging gates also **PASS** on the exact tagged commit in
[build 1940](https://github.com/skyRolly/Anamorph/actions/runs/40915335616). The original tag
workflow failed before jobs on caller permissions; validated payloads were recovered into the
draft, with metadata and all 11 uploaded assets independently verified. The corrected caller
also passes its full native Release rehearsal. See the readiness worklog and INC-018.

## Historical completion record — 0.9.9 / JUCE 9.0.4 (2026-10-21)

The planned release is **2026-10-22**, using ADR-0061's 9.0.4 pin. The checklist below is the
live checklist for that build. **8/8 PASS — COMPLETE**, explicitly confirmed by the owner
on **2026-10-21 UTC**, including host matrix (item 5), automation playback (item 7) and the
audible preset checks through Level-5 **PASS (A–G)**. Existing engineering evidence is retained;
this update records final owner approval, not a new test run. Actual human test dates, exact
artifact, DAW/version, OS/CPU, format, device, session, automation lanes and individual
measurements are **NOT RECORDED**. Earlier records remain historical.

| # | Item | 0.9.9 on JUCE 9.0.4 |
|---|---|---|
| 1 | Parameter IDs unchanged | **PASS** — registry snapshot, all 36 IDs unchanged |
| 2 | Serialization schema verified | **PASS** — state suite and byte-exact cross-framework session probe |
| 3 | Presets migrated | **PASS** — existing state/preset evidence plus owner Level-5 PASS (A–G), attested 2026-10-21 |
| 4 | Pluginval passed (both modes) | **PASS** — strictness 10, deterministic ×3 and randomise ×3, first attempts |
| 5 | Host matrix verified | **PASS** — owner attestation, 2026-10-21 UTC; hosts / environments NOT RECORDED |
| 6 | Latency reporting verified | **PASS** — 32-scenario twin dump identical, reported latency included |
| 7 | Automation playback verified | **PASS** — owner attestation, 2026-10-21 UTC; environments / lanes NOT RECORDED |
| 8 | Session reload verified | **PASS** — 9.0.3-written session re-saves byte-exactly; render and latency identical |

Engineering evidence: `worklogs/JUCE904_UPGRADE_0.9.9.md` and existing green CI. Human evidence:
the final owner instruction recorded in `worklogs/engineering-review/ENGINEERING_REVIEW_PROGRAMME.md`.
`RELEASE_POLICY.md` preconditions **2, 5 and 7 are COMPLETE**: checklist **8/8 PASS**,
Architecture Review **APPROVED**, Level-5 **PASS (A–G)**. No human result is inferred from a merge.

## Historical completion record — 0.9.9 / JUCE 9.0.3 (2026-09-29)


**As recorded for 9.0.3: six of eight boxes were checked; items 5 and 7 were open.** This
record is superseded by the current 9.0.4 gate above.
On 2026-09-29 the owner folded the JUCE 9.0.2 → 9.0.3 bump into 0.9.9 (ADR-0060, `Proposed`). A JUCE bump
changes the plug-in wrappers and framework code every host loads, so the record below — measured and
attested on the **9.0.2** build — does not carry to the 9.0.3 one, by the rule box 6 set: a touched box is
re-run, not carried. The six measured boxes were re-run on the 9.0.3 build the same day (§Re-verification on
JUCE 9.0.3, below) and pass. Items 5 (host matrix) and 7 (automation playback) are the owner's to
re-attest on the 9.0.3 build, alongside the Level-5 audition (`LEVEL5_AUDITION.md`). Those
attestations were not recorded and do not certify the now-current 9.0.4 build.

**As recorded 2026-09-28, on the 9.0.2 build: eight of eight boxes were checked for 0.9.9 — six re-run with
measured evidence, and two, items 5 and 7, on the owner's attestation.** The owner reported both verifications complete on 2026-09-28; the hosts,
operating systems, plug-in formats and automation lanes were not supplied and are NOT RECORDED. The
0.9.6 boxes did not carry forward, because 0.9.7–0.9.9 touched every area this checklist covers:
- 0.9.7 changed the reported latency (ADR-0034).
- 0.9.8 moved JUCE to 9.0.2 (ADR-0054) and changed how an edit, Undo and host automation meet.
- 0.9.9 renamed two host-visible names (Dimensional), bounded the preset and host-state parsers
  (ADR-0055/0056), and changed the adoption of bulk swaps (ADR-0057).

Box 6 set the precedent: a touched box is re-run, not carried. The 0.9.6 record below stays as written,
except that its note on scope now describes the first-tag plan it recorded as a plan, which was not carried
out (ADR-0058).

| # | Item | 0.9.9 on JUCE 9.0.2 (2026-09-28) | 0.9.9 on JUCE 9.0.3 (2026-09-29) |
|---|---|---|---|
| 1 | Parameter IDs unchanged | **PASS** — two display names changed, which is allowed; no ID renamed or removed | **PASS** — re-run |
| 2 | Serialization schema verified | **PASS** | **PASS** — re-run |
| 3 | Presets migrated | **PASS** — including a user preset written by 0.9.8. The audible half belongs to the 0.9.9 audition, which the owner completed (`LEVEL5_AUDITION.md` §Recorded auditions) | **PASS** (headless half) — re-run; the audible half belongs to the 9.0.3 audition, **open** |
| 4 | Pluginval passed (both modes) | **PASS** — run here, not inferred from CI | **PASS** — re-run here on the 9.0.3 VST3 |
| 5 | Host matrix verified | **PASS** — attested by the owner, 2026-09-28 (hosts NOT RECORDED) | **OPEN** — owner re-attestation on the 9.0.3 build |
| 6 | Latency reporting verified | **PASS** — re-run for 0.9.9 | **PASS** — re-run; the twin dump hashes the latency |
| 7 | Automation playback verified | **PASS** — attested by the owner, 2026-09-28 (host and lanes NOT RECORDED) | **OPEN** — owner re-attestation on the 9.0.3 build |
| 8 | Session reload verified | **PASS** — a real session written by a rebuilt 0.9.8 binary | **PASS** — the reader side re-verified (see below) |

## Completion record — 0.9.6 (2026-09-01)

**Eight of eight boxes are checked: six with measured evidence, two on the maintainer's
attestation.** Every measured tick cites what was run and what it produced. The two attested ones
are the items this checklist's own §Notes names as impossible to prove headlessly; they were
confirmed by the maintainer on 2026-09-01, and the fields that confirmation did not supply are
marked NOT RECORDED rather than inferred.

| # | Item | 0.9.6 |
|---|---|---|
| 1 | Parameter IDs unchanged | **PASS** |
| 2 | Serialization schema verified | **PASS** |
| 3 | Presets migrated | **PASS** (audible half via the Level-5 audition) |
| 4 | Pluginval passed (both modes) | **PASS** — run here, not inferred from CI |
| 5 | Host matrix verified | **PASS** — attested by the maintainer, 2026-09-01 (hosts not recorded) |
| 6 | Latency reporting verified | **PASS — re-verified for 0.9.7** (ADR-0034 changed the reported value; the box is re-run, not carried) |
| 7 | Automation playback verified | **PASS** — attested by the maintainer, 2026-09-01 (host / lanes not recorded) |
| 8 | Session reload verified | **PASS** — real 0.9.5 field capture |

**Items 5 and 7 are closed on the maintainer's attestation (2026-09-01), not on the Level-5
audition record.** Rounds 7–10 declined to tick them from that record, whose per-item outcomes are
NOT RECORDED, and said what would close them: the maintainer confirming the checks were performed.
The maintainer has now confirmed both as completed and verified. As with the audition record, only
what was supplied is recorded — the verdict, the date and the performer; the hosts, operating
systems, plug-in formats and automation lanes exercised were not supplied and are NOT RECORDED.
This satisfies `RELEASE_POLICY.md` precondition 2 the way precondition 7 was satisfied: by the
human sign-off the item is defined as.

## Checklist

These boxes describe the current **0.10.0 / JUCE 9.0.4** build; historical passes are recorded above.

- [x] **Parameter IDs unchanged** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29).** — diff the parameter set against the previous release; no `pid::`
      ID renamed or removed. (Display-name changes are allowed; record in CHANGELOG.)
      Ref: `docs/architecture/PARAMETER_REGISTRY.md`, `docs/policies/PARAMETER_COMPATIBILITY_POLICY.md`.
      *Automated since the 0.8.13 cycle:* the registry-snapshot test in `tests/state_tests.cpp`
      (`AnamorphStateTests`, CI-blocking on all three platforms) fails on any ID/name/order/
      range/automation-flag change vs `tests/fixtures/parameter_registry.snapshot`.
- [x] **Serialization schema verified** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29).** — no field removed or semantically changed in
      `AnamorphRoot` / `ANAMORPH` (APVTS) / `ANAMORPH_INTERNAL` / `AB`; additions tolerate absence.
      Ref: `docs/architecture/SERIALIZATION_REGISTRY.md`, `docs/policies/SESSION_COMPATIBILITY_POLICY.md`.
      *Automated since the 0.8.13 cycle:* schema-shape + raw-exact round-trip + the three
      legacy-format fixtures in `tests/state_tests.cpp`. The cross-version step below stays manual.
- [x] **Presets migrated** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29; existing headless evidence plus owner Level-5 PASS).** — factory presets and a representative user `.anamorph` still load and
      sound identical. Ref: `src/PresetManager.cpp`.
      *Partially automated:* `tests/state_tests.cpp` proves save→reload structural equality +
      exclusion rules + factory loadability; "sound identical" remains a Level-5 (audition) check.
- [x] **Pluginval passed (both modes)** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29).** — `scripts/run-pluginval.sh <n> deterministic` **and**
      `scripts/run-pluginval.sh <n> randomise` (`--randomise` ×3) pass on the Linux gate, where
      `<n>` is `ANAMORPH_PLUGINVAL_STRICTNESS` from `.github/workflows/build.yml` — read it there
      rather than from this line, so a raise cannot leave this checklist certifying the old bar.
      Ref: `docs/procedures/TESTING.md`.
- [x] **Host matrix verified** — **PASS (0.10.0 / JUCE 9.0.4; owner attestation, 2026-10-29, Asia/Shanghai).** Specific DAWs, OSes, formats, devices, sessions and actual test dates are **NOT RECORDED**. Separately qualified per-host evidence in `docs/architecture/COMPATIBILITY_MATRIX.md` does not reopen this completed release gate.
- [x] **Latency reporting verified** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29).** — reported PDC matches the actual chain
      delay across the oversampling settings; OS-off reports 0; and the number is now a function of
      the Oversampling setting alone, so no parameter move can change it. Ref:
      `docs/architecture/LATENCY_MODEL.md`; tests `testBypassNullAndLatency` (Test 3+4) and
      `testOversamplingLatencyIsFactorOnly` (Test 52). **This box's compatibility meaning changed and
      the change is deliberate**: a session saved in 0.9.6 with Oversampling selected and Drive at 0
      reopens in 0.9.7 with the host compensating a few samples where it previously compensated none.
      Nothing in the session file changed — the schema is untouched and item 2 is unaffected — and the
      audio is the same audio, arriving at the position the plug-in now correctly declares.
- [x] **Automation playback verified** — **PASS (0.10.0 / JUCE 9.0.4; owner attestation, 2026-10-29, Asia/Shanghai).** Host, lanes, session and actual test date are **NOT RECORDED**. Ref: `docs/policies/PARAMETER_COMPATIBILITY_POLICY.md`.
- [x] **Session reload verified** — **PASS (0.10.0 on JUCE 9.0.4, 2026-10-29).** — save a session in the previous version, load it in the new
      version: sound, preset name, dirty-star, and both A/B slots reproduce exactly.
      Ref: `docs/architecture/STATE_SERIALIZATION.md`.
      *Partially automated:* the round-trip + legacy-fixture tests prove the CURRENT binary reads
      the modelled 0.2 / pre-0.6.4 / pre-0.8.4 formats; the true N−1-binary → N load remains
      this manual step (the fixtures are reconstructions, not field captures —
      `worklogs/STATE_HARNESS_0.8.13.md` §5).

## If any box cannot be checked

Stop. Either fix the regression, or — if the change is intentional — satisfy the
`COMPATIBILITY_POLICY.md` exception: an **ADR** + a **migration plan** + **Architecture Review**
sign-off. Document the migration in `STATE_SERIALIZATION.md` / `PARAMETER_REGISTRY.md` and the
CHANGELOG.

## Notes

- The headless gate (DSP self-tests + pluginval) verifies several of these structurally
  (latency, bypass null, no-NaN), but **Host matrix**, **Automation playback**, and **Session
  reload** require manual validation — they cannot be fully proven headlessly.
- The reference precedent for a compatible surface change *with migration* is the 0.8.4 move of
  view params out of the APVTS (`InternalState::migrateFromLegacyApvts`, ADR-0010).

## Re-verification on JUCE 9.0.3 (2026-09-29)

Recorded against the working tree of `claude/anamorph-comprehensive-review-90tpty` on `main` @ `756a5c2` with the
JUCE pin moved to 9.0.3 (`be29c81`) and `JUCE_USE_OPUS=0` / `JUCE_USE_WEBP=0` pinned (ADR-0060). Everything
here was measured on the 9.0.3 build; nothing is carried from the 9.0.2 record below.

1. **Parameter IDs — PASS.** State test 2 (the registry snapshot) passes on the 9.0.3 build, unchanged from
   the 9.0.2 snapshot. `juce_audio_processors` differs between the tags only in its `version:` field.
2. **Serialization schema — PASS.** State tests 1, 3, 4/5/6, 25 and 114 pass on the 9.0.3 build. The whole
   state suite: **5600 checks, 0 failures**.
3. **Presets migrated — PASS (headless).** State tests 8, 10, 11 and 114 pass. JUCE's `xml/` sources are
   byte-identical between the tags, and `juce_File.cpp` changed only inside its `JUCE_UNIT_TESTS` block.
4. **Pluginval (both modes) — PASS.** pluginval 1.0.4, strictness 10, under `xvfb`, against the 9.0.3 VST3
   built from this tree: `scripts/run-pluginval.sh 10 deterministic vst3` — *ALL 3 deterministic pass(es)
   succeeded*, seed `0x1`; `scripts/run-pluginval.sh 10 randomise vst3` — *ALL 3 randomise pass(es)
   succeeded*. Both on the first attempt, both exit 0.
5. **Host matrix — OPEN.** The owner's 2026-09-28 attestation was of the 9.0.2 build. 9.0.3 changes the AU
   wrapper's `SetBusCount` (unreachable for Anamorph) and removes one compiled-out ARA line from the VST3
   wrapper, and it changes the Windows, X11 and macOS window peers every host embeds the editor in. The
   automated evidence (item 4, and the CI gates on all three platforms) is not a substitute for loading the
   plug-in in a host.
6. **Latency reporting — PASS.** DSP Test 3+4 and Test 52 and State tests 22 and 24 pass. The rule-2 twin
   dump is bit-identical between 9.0.2 and 9.0.3 **including the reported-latency column**, for all 32
   scenarios (ADR-0060).
7. **Automation playback — OPEN.** The owner's 2026-09-28 attestation was of the 9.0.2 build.
8. **Session reload — PASS (reader side).** The item-8 capture below was a scratch artefact and is not
   retained, so it was not replayed. What the bump can change is the **reader**, and on that side: the state
   suite's committed cross-version sessions — the three legacy fixtures (State tests 4/5/6) and the real 0.9.5
   field capture (State test 25) — load and reproduce on the 9.0.3 build; and every JUCE source on the
   session path is unchanged in function (`juce_AudioProcessor.cpp`'s `copyXmlToBinary` / `getXmlFromBinary`
   byte-identical, `xml/` byte-identical, `juce_data_structures` changed only in `version:`). The writer side
   is the 0.9.8 binary on JUCE 9.0.2 in both builds, so the 0.9.8 → 0.9.9 comparison below stands.

## Evidence for the 0.9.9 completion

Recorded 2026-09-28 against the working tree of `claude/anamorph-comprehensive-review-90tpty` (PR #159) on
`main` @ `b755cfb`. The previous version is **0.9.8**. Its last `main` commit is `661a90b`, which has the same JUCE
pin and the same build configuration apart from the version number. 0.9.9 is the first tag (ADR-0058). No
version before it was tagged, so "the previous version" means the previous *source* version, as it did for
0.9.6.

1. **Parameter IDs unchanged — PASS.** State test 2 (the registry snapshot) passes. Against `661a90b`, the
   snapshot differs in three places:
   - `stepText3` (the pre-0.9.9 label → `Dimensional`);
   - `dimMode`'s `name` (the pre-0.9.9 label → `Dimensional Style`);
   - the two header comment lines.

   `paramCount=36`. Every ID, the choice order, the ranges and the automation flags are unchanged. A display-name
   change is allowed (`PARAMETER_COMPATIBILITY_POLICY.md` rule 2, ADR-0002) and is recorded in `CHANGELOG.md`
   `[0.9.9]` Changed. The 0.9.8-written session in item 8 carries all 36 IDs, and 0.9.9 finds all 36.
2. **Serialization schema verified — PASS.**
   - State tests 1 (schema shape), 3 (raw-exact round-trip), 4/5/6 (the three legacy fixtures), 25 (the 0.9.5
     field capture) and 114 (the ADR-0055 preset-file boundary) pass.
   - What 0.9.8–0.9.9 changed in `SERIALIZATION_REGISTRY.md` is anchors, plus the ADR-0055/0056 parser
     boundaries. Those boundaries refuse malformed input and remove or re-mean no field.
   - Item 8 is the cross-version proof on a real 0.9.8 session.
3. **Presets migrated — PASS.**
   - State tests 8, 10, 11 and 114 pass.
   - A user preset written by the 0.9.8 binary (`saveUser`, then read back by that binary) loads in 0.9.9
     with all 36 parameters equal to nine digits. That includes `algorithm` 3 and `dimMode` 3, as well as the
     name and the clean modified-star.
   - The factory table is unchanged since `661a90b`.
   - "Sound identical" is the 0.9.9 Level-5 audition's to judge. The owner completed it (reported 2026-09-28;
     `LEVEL5_AUDITION.md` §Recorded auditions, 0.9.9); its per-item outcomes are NOT RECORDED.
     Item 8's render is the headless half.
4. **Pluginval passed (both modes) — PASS.** Run in this environment with pluginval 1.0.4 at strictness **10**, a figure read from
   `ANAMORPH_PLUGINVAL_STRICTNESS` in `build.yml`. It ran under `xvfb` against the VST3 built from this tree:
   - `scripts/run-pluginval.sh 10 deterministic vst3`: *ALL 3 deterministic pass(es) succeeded*, seed `0x1`;
   - `scripts/run-pluginval.sh 10 randomise vst3`: *ALL 3 randomise pass(es) succeeded*.

   Both exit 0. The macOS AU and Windows gates run in CI and are not restated here.
5. **Host matrix verified — PASS, attested by the owner (2026-09-28).** 0.9.8 moved JUCE to 9.0.2, which
   changed the plug-in wrappers every host loads, so the 2026-09-01 attestation did not cover this build, and
   this environment is headless with no DAW.
   - The owner reported the 0.9.9 host-matrix verification complete on 2026-09-28, and that report is the
     evidence, recorded the way the 0.9.6 one was.
   - Hosts, operating systems and plug-in formats exercised: NOT RECORDED. They were not supplied, and they
     are not inferred from the matrix.
   - The automated evidence stays separate: pluginval (item 4) and the CI gates on all three platforms. It is
     not a substitute for loading the plug-in in a host.
6. **Latency reporting verified — PASS, re-run for 0.9.9.**
   - DSP Test 3+4 and Test 52 pass, as do State tests 22 and 24.
   - Since `661a90b`, the reported value is computed by the same `engine.predictLatency` from the
     ADR-0057 engine snapshot, where it used to use a fresh `toEngine` read, so the number is unchanged.
   - 0.9.9 changed the reported **tail** (0.1 s → 0.5 s). That is not latency and is not a box here; the audition
     covers it (§Scope for 0.9.9, E).
7. **Automation playback verified — PASS, attested by the owner (2026-09-28).** 0.9.8 changed how a user's
   edit, Undo and a host's automation meet (`CHANGELOG.md` `[0.9.8]`), and 0.9.9 renamed the two names a host
   shows for the fourth algorithm and its voicing, so the 2026-09-01 attestation did not carry.
   - The owner reported the 0.9.9 automation-playback verification complete on 2026-09-28, and that report is
     the evidence.
   - Host and automation lanes exercised: NOT RECORDED. They were not supplied.
   - Automated, and separate: parameter *meaning* is pinned by item 1's registry snapshot and by item 8's
     engine mapping.
8. **Session reload verified — PASS, against a real 0.9.8 session.**
   - **How the capture was made.** `661a90b`'s `src/` and `tests/` were extracted with `git archive` and built
     as the `AnamorphStateTests` link, with a writer harness in place of the suite, against the same JUCE 9.0.2
     pin. That binary wrote a session and a manifest of what it believed the state was. A reader harness linked
     against this tree loaded the capture. Both harnesses are scratch; neither is committed.
   - **The session.** Slot A is active and holds factory preset *Synth Dimension* (`algorithm` 3), then
     the voicing → *Lush* (`dimMode` 3) and Amount 0.72, so it is dirty. Slot B holds *Tape Chorus* with
     Width and Chorus Depth edited, so the two slots differ.
   - **Result: 28 checks, 0 failures.**
     - Every parameter of both slots reproduces to nine digits (36 of 36 each).
     - The preset name *Synth Dimension*, the modified-star and the active slot reproduce.
     - `algorithm` is still raw 3 and reaches the engine as `Algorithm::Dimensional`. `dimMode` is still raw 3 and
       reaches it as mode 4.
     - 0.9.8 showed the pre-0.9.9 labels for the algorithm and its voicing control. 0.9.9 shows `Dimensional`
       and `Dimensional Style` for the same values, with the voicing still *Lush*.
     - 400 blocks of the same input through the restored session render **bit-identically** in the two builds.
   - **Controls.** A manifest with one slot-B value moved by 1e-4 fails the slot-B check. A reference render
     with one sample moved by 1e-7 fails the render check.
   - **SHA-256** of the capture, `capture_0_9_8.session` (10,592 bytes):
     `ef9f7442c40cdab56e56c44192d0e67593ab19e40e019af856ea4e7f3ea13b5e`. The writer is deterministic: two runs
     wrote the same bytes.

## Evidence for the 0.9.6 completion

Recorded 2026-09-01 against the working tree at the head of
`claude/anamorph-ci-workflow-8iu7yk`. Test counts are from that run.

1. **Parameter IDs unchanged — PASS.** `AnamorphStateTests` State test 2 (parameter registry
   snapshot) passes, and `tests/fixtures/parameter_registry.snapshot` is byte-identical to
   `origin/main` and unmodified since the 0.8.13 cycle (`git diff origin/main` empty; last touching
   commit `d6bdb13`). No ID renamed or removed.
2. **Serialization schema verified — PASS.** State tests 1 (schema shape vs
   `SERIALIZATION_REGISTRY.md`), 3 (raw-exact byte-stable round-trip) and the three legacy fixtures
   (4/5/6) pass. The cross-version half this item used to defer to is now item 8.
3. **Presets migrated — PASS.** State tests 8 (save→reload round-trip + exclusions), 10
   (factory/user identity with a shared name) and 11 (factory-preset id integrity) pass. The
   "sound identical" half is a Level-5 judgement and is covered by the 0.9.6 audition
   (`LEVEL5_AUDITION.md`, PASS).
4. **Pluginval passed (both modes) — PASS.** Run in this environment at strictness **10** — read
   from `ANAMORPH_PLUGINVAL_STRICTNESS` in `build.yml`, not from this file — against the built VST3
   under `xvfb`:
   `scripts/run-pluginval.sh 10 deterministic vst3` → *ALL 3 deterministic passes succeeded*;
   `scripts/run-pluginval.sh 10 randomise vst3` → *ALL 3 randomise passes succeeded*. Both exit 0.
   This is a local run of the same script the Linux gate uses; the macOS AU and Windows gates run in
   CI and are not restated here.
5. **Host matrix verified — PASS, attested.** Confirmed by the maintainer on 2026-09-01 as
   completed and verified. Not performed in this environment (headless; see
   `COMPATIBILITY_MATRIX.md`). Hosts, operating systems and plug-in formats exercised: NOT RECORDED
   — not supplied, and not inferred from the matrix.
6. **Latency reporting verified — PASS, re-run for 0.9.7.** `AnamorphTests` Test 3+4 (true-bypass
   null + latency reporting) passes, covering reported PDC against the actual chain delay with OS off
   reporting 0. **Test 52** (0.9.7, ADR-0034) adds the state the suite had never covered — a factor
   selected with the oversampling wrap skipped — and pins reported == actual there by impulse, the
   whole {factor}×{algorithm}×{drive} grid, a live Drive sweep through the engagement threshold, and
   the bit-exactness that proves the wrap is still genuinely skipped. Two 0.9.6 additions extend it:
   State test 22 (an off-message-thread change is deferred to the processor timer and delivers the
   CORRECT value) and State test 24 (a restore reports the RESTORED state's latency, not a rejected
   value's) — both re-instrumented in 0.9.7 onto the Oversampling Setting, since no parameter bears
   latency any more.
7. **Automation playback verified — PASS, attested.** Confirmed by the maintainer on 2026-09-01
   as completed and verified. Parameter *meaning* is pinned structurally by item 1's registry
   snapshot; playback in a host is the maintainer's attestation. Host and automation lanes
   exercised: NOT RECORDED — not supplied.
8. **Session reload verified — PASS, and no longer a reconstruction.** The previous version's
   binary was rebuilt from source (the tree at `2c5e760^`, i.e. 0.9.5, with its own JUCE pin) and
   used to WRITE a real session: `tests/fixtures/field_capture_0_9_5.session` (10,629 bytes) plus
   a `.manifest` recording what that binary believed the state was, including the B slot. State
   test 25 loads the capture into 0.9.6 and asserts against those numbers — so it asks "does
   0.9.6 reproduce what 0.9.5 had", not "does 0.9.6 agree with itself". All four things this
   item names reproduce exactly: sound (5 parameters, both slots), preset name (`Gentle Width`),
   dirty-star (set), and both A/B slots (which differ from each other, so the B leg is not vacuous).

   This closes the caveat the item carried: the pre-existing legacy fixtures are reconstructions
   built by current code, which can only contain what today's understanding says an old format held.
   This one was written by the old binary.

**Note on scope.** When this record was written, 0.9.6 was planned to be the first tagged release.
That plan was not carried out: 0.9.6, 0.9.7 and 0.9.8 each closed without a tag, and the first formal
tag is 0.9.9 (ADR-0058). None of 0.9.0–0.9.5 was ever tagged either, so "the previous version" means
the previous *source* version, reachable to anyone who built or took a CI artifact. That is the
transition item 8 covered.
