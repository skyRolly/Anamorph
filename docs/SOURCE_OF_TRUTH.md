# SOURCE_OF_TRUTH.md

Defines documentation authority and conflict resolution for the Anamorph repository.
When two sources disagree, the **higher** source in the list below wins, and the lower
source must be corrected to match.

[Accepted ADR-0073](architecture/design-decisions/ADR-0073-linux-ci-environments.md)
records the owner-approved CI decision and verified runner evidence.

## Authority order (highest → lowest)

1. **Source Code** (`src/**`) — the running behaviour. The ultimate ground truth.
2. **Verified Test Cases** (`tests/dsp_tests.cpp`, `tests/state_tests.cpp`) — executable
   assertions that pin behaviour the code must satisfy. A claim proven by code **and** a
   test is the strongest evidence available (`Verified`).
3. **ADR** (`docs/architecture/design-decisions/`) — the final, dated record of a
   design decision. An ADR records *why* a constraint exists and supersedes any
   descriptive document about the same topic. Measurement records in `worklogs/` (including
   `worklogs/JUCE904_UPGRADE_0.9.9.md`, `worklogs/STATE_HOST_HARDENING_0.9.10.md` and
   `worklogs/NATIVE_ICON_INTEGRATION_ROUND1.md`) support an ADR;
   they do not replace its decision or confer owner approval.
4. **Policies** (`docs/policies/`) — invariant constraints (what may not change). A
   Policy outranks descriptive Architecture: where Architecture *describes* and Policy
   *forbids*, the Policy is binding.
5. **Architecture** (`docs/architecture/`) — descriptive system reference.
6. **Procedures** (`docs/procedures/`) — how to build, test, release, troubleshoot.
7. **README.md** — project façade / entry point. Lowest authority for technical detail.

> Note: ADR is the final *decision* record; Policy is the *enforcement* of decisions.
> An ADR may change a Policy, but only by an explicit new/updated ADR (see
> `docs/policies/ADR_POLICY.md`). Policy weight is higher than general descriptive
> Architecture because a Policy is a hard rule, not a description.

[ADR-0085](architecture/design-decisions/ADR-0085-user-preset-replacement.md)
adds explicit replacement approval to the existing Save transaction. The
original field command and keyboard dispatch contracts still apply.

## Root-level contributor instructions

The [JUCE retention decision record](../worklogs/engineering-review/juce906-owner-decision.md)
preserves the owner's task authorization. ADR-0076 governs its review and
verification scope.

The [Reference Chorus V1/V2 investigation](../worklogs/CHORUS_REFERENCE_V1_V2_INVESTIGATION.md)
and `worklogs/chorus-reference-v2/` are supporting offline measurement and
review evidence. The recordings alone do not authorize implementation; the
owner-reviewed ADR-0079 and bounded ADR-0078 amendment supply that authority
for this nonshipping research worktree only. [ADR-0079](architecture/design-decisions/ADR-0079-reference-inspired-chorus-research.md)
is Accepted for the owner-reviewed LRV2-G50 research candidate only; its bounded policy amendments do not change production rules.
The owner later selected the sound and attested its audio quality in the native macOS DAW;
[Accepted ADR-0080](architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md)
records the owner's production Architecture Review, direct replacement and
bounded compatibility and DSP amendments. PR #256 is integrated on main at
`2e47cdc6`. Final binary manual validation and the release checklist were
open at that checkpoint. The later 0.11.0 owner attestation applies within its
[recorded scope](../worklogs/RELEASE_READINESS_0.11.0.md).

[ADR-0082](architecture/design-decisions/ADR-0082-dimensional-lfo-clock.md) is the developer decision record for the Dimensional clock correction.

Accepted [ADR-0081](architecture/design-decisions/ADR-0081-chorus-depth-default.md)
is the separate developer decision record for the Chorus Depth default and persisted fallback.

The [Reference Chorus system-identification record](../worklogs/CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md)
and `worklogs/chorus-reference-v0/` are supporting, nonshipping developer
evidence. They record owner-rejected Side candidates and an incomplete offline
model; they do not authorize a plugin implementation or change compatibility.

The [Multiband frequency input investigation](../worklogs/MULTIBAND_FREQUENCY_INPUT.md)
records source behavior, alternatives and regression evidence for the focused text-entry
correction. It is supporting developer evidence; Accepted ownership/lifetime ADRs remain binding.

The [Option B continuation](../worklogs/NR026_OPTION_B_REVIEW.md) and [independent experiment manifest](../worklogs/engineering-review/nr026-option-b/execution.json) are supporting developer records. They preserve rejected B1 outcomes and B2 implementation evidence; those measurements
do not confer architecture authority. ADR-0072 records explicit owner approval of
B2, while the roadmap owns current implementation/PR/validation status.

The [GUI callback review](../worklogs/GUI_CALLBACK_LIFETIME_REVIEW.md) explains
NR-025/026. The [historical JUCE 9.0.4 ledger](../worklogs/engineering-review/gui-restore-lifetime.json)
and [JUCE 9.0.5 NR-026 ledger](../worklogs/engineering-review/nr026-juce905.json)
are supporting engineering-review evidence; the [reproduction package](../worklogs/engineering-review/nr026-repro/README.md)
contains nonshipping diagnostic sources, procedure and observed outputs. These
records do not change Accepted latency/dependency contracts or authorize merges.
Accepted ADRs and binding policies govern architecture; the roadmap owns current
integration/approval status.
The [protected redirect review](../worklogs/engineering-review/state-isolation-symlink-review.json)
records disposable original/corrected snapshot evidence and the unsupported linked-profile boundary.
The [State isolation Linux record](../worklogs/engineering-review/state-isolation-linux-2026-11-05.json)
is supporting test evidence, not architectural authority or native acceptance.
The NR-026 [Accepted ADR-0072](architecture/design-decisions/ADR-0072-wheel-callback-lifetime-review.md)
records the owner's B2 architecture approval. Its implementation must preserve
Accepted ADR-0052/0053/0071 and obtain separate PR review/merge authorization.
`worklogs/engineering-review/nr026-b2/` is supporting execution evidence, not
implementation acceptance, integration or release authorization.

The 2026-10-31 Linux correction is governed by Accepted
[ADR-0069](architecture/design-decisions/ADR-0069-linux-plugin-only-installation.md):
VST3-only installation, portable Standalone and preservation of legacy desktop resources.
The owner authorized implementation/validation/PR preparation, with human review
and manual merge required. A later read-only snapshot verifies PR #193 merged at
`4c13688` and the rebuilt unpublished 0.10.0 draft from Release run 41173229942.
Final owner confirmation recorded 2026-10-31 (Asia/Shanghai) explicitly approves all
relevant ADRs and attests real-machine testing completed/approved. This is the authority
for ADR-0069 acceptance and NR-001/002 closure, not an inference from CI or merge.
Detailed host matrix NR-003 is Deferred; unsupplied individual cases remain unverified.
Current identities, remaining decisions and stable forward work-item IDs are in
[`worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md`](../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md),
a developer worklog, not a new authority class or architecture approval.
Historical ADR-0065 and prior release approval/evidence records remain dated history.
The NR-006 [ScopeBuffer review packet](../worklogs/NR006_SCOPE_PUBLICATION_REVIEW.md)
is supporting developer evidence, not an approved replacement for the threading policies.
[Accepted ADR-0070](architecture/design-decisions/ADR-0070-validated-atomic-scope-windows.md)
records the selected design, explicitly approved by the owner on 2026-11-01 for
implementation subject to native portability/performance/validation gates. Its
atomic-window implementation and live contracts are integrated on main via
#199 (`303d37c`) and #202 (`4255393`) under separate explicit owner merge approval.
Current native CI/compile guards and reviewed codegen are complete. The owner has
attested completed Level-5 and applicable manual validation and approved ADR-0070
item 5 for the supplied measured Intel Mac/workload scope; see the
[native evidence package](../worklogs/NATIVE_VALIDATION_PACKAGE.md). Other unmeasured
platforms and host behavior remain unverified. New PR merges remain separately gated. The unchanged tag/draft
retain the original plain-storage exposure.
The [NR-017 diagnostic inventory](../worklogs/NR017_STATIC_DIAGNOSTIC_INVENTORY.md) and
its CSV preserve analyzer observations/dispositions, not GitHub alert state or new approval.
The [NR-011 execution record](../worklogs/NR011_DSP_TRANSITION_COVERAGE.md) supports
the additive transition instrument; it does not expand cross-platform numerical
compatibility or authorize the separate NR-006 production architecture.

The [NR-012 alias study](../worklogs/NR012_OVERSAMPLING_ALIAS_STUDY.md) and raw
measurement data are bounded developer evidence, not new DSP quality requirements
or manual/architecture/release acceptance. NR-011/#200 and NR-012/#201 are integrated;
their original measured data, controls and numerical limitations retain their scope.
The [NR-014 component record](../worklogs/NR014_ROTARY_ACCESSIBILITY.md) and its
retained controls are supporting developer evidence for rotary metadata and directly
delivered component keys, not native screen-reader, global focus or host acceptance.
The bounded correction is integrated via #204 at`34cc369`. The
[native validation package](../worklogs/NATIVE_VALIDATION_PACKAGE.md) and
[manual worksheet](../worklogs/native-validation/manual-acceptance-template.json),
and [archive verifier](../worklogs/native-validation/verify-adr0070-archive.py)
are supporting developer procedures/data and integrity checks supporting NR-006/010/014, integrated
via owner-approved #205 at`109d183`. Their
scripts, smoke runs and reader-load models do not confer representative cost,
native visual/assistive-device, architecture, merge or release acceptance.
The owner defers native/hardware execution for the 2026-11-02 engineering round,
without waiving acceptance. New source findings/corrections are tracked in the
roadmap with their own branch/PR identities, never inferred to be integrated.

The dated release audit and execution evidence are in
[`worklogs/RELEASE_READINESS_0.10.0.md`](../worklogs/RELEASE_READINESS_0.10.0.md).
It records the original owner's manual approval and automated outcomes separately, plus the
P1 implementation/validation and original-candidate evidence archive. ADR-0067/0068 are
Accepted on the owner's explicit 2026-10-30 approval and effective on main via PR #187
(`b085c87`). Final-main and normal Release gates passed; targeted manual completion is
owner-attested separately. The new unpublished draft and archived original identities are recorded there. The worklog does not replace binding policies.

The [0.11.0 release-readiness record](../worklogs/RELEASE_READINESS_0.11.0.md)
is a supporting developer worklog for the verified unpublished Draft, source
and workflow provenance, and the scope of owner attestations. Release and
publication decisions remain governed by the owner's authorization, binding
policies and Accepted ADRs.

`AGENTS.md` is the primary root-level contributor/agent guide and belongs to the developer documentation class. It points readers to binding policies and does not override the authority order above. `CLAUDE.md` is retained as a Claude-compatible import of `AGENTS.md`; it is a compatibility pointer, not a separate source of rules.

The [memcheck budget follow-up](../worklogs/CI_MEMCHECK_BUDGET_FOLLOWUP.md)
is supporting developer evidence for CI orchestration and actual job outcomes.
Its parallel-process correction does not change the product thread model,
accept source-level races or confer merge/release approval.

The [0.11.0 Draft verification record](../worklogs/RELEASE_VERIFICATION_0.11.0.md)
is supporting developer evidence for the tag, workflow attempts, asset
identities and package verification. Publication remains an owner decision
under the release policy.

## Scope: the other three documentation classes

The numbered order above governs the **developer documentation** chain. The README's other
three classes sit alongside it, not inside it:

- **User documentation** (`docs/user/`) is *derived*: it must describe what the code and
  developer chain establish, and on any conflict it is the user document that gets corrected
  (per `DOCUMENTATION_LIFECYCLE_POLICY.md`). It never serves as evidence.
- **Internal / testing documentation** (`SUPPORT.md`, `.github/ISSUE_TEMPLATE/`) is derived in
  the same way, with one addition: its statements about what a tester may and may not do
  restate the legal class and must not diverge from it. Where it conflicts with `EULA.md`,
  `SUPPORT.md` is corrected.
- **Legal documents** are two different things and rank differently:
  - `NOTICE` and `THIRD_PARTY_LICENSES.md` are **authoritative for third-party attribution and
    licence facts** — each claim cites the licence file it was read from — and change only
    through the re-verification procedure they describe (`THIRD_PARTY_LICENSES.md` §"How this
    inventory was produced"). Where a developer doc disagrees with them on an attribution fact,
    the developer doc is corrected.
  - `EULA.md`, `PRIVACY.md` and `TRADEMARKS.md` concern **Anamorph's own terms**. `PRIVACY.md`
    is derived from the source and is corrected when the source disagrees. `EULA.md` contains the owner-approved
    Linux installer R2 text and a historical evaluation draft. The draft
    confers no rights. Only the owner can authorize changes to the terms.
    `TRADEMARKS.md` is factual except for the items it explicitly
    marks as open.
  - `docs/COMMERCIAL_STATUS.md` is a developer **index** of all of the above; on any conflict
    the record it cites wins.

No document in these three classes may be cited as evidence for a technical claim.

## Conflict-resolution rule

If documentation and source code disagree:

1. **Report the drift** (do not silently overwrite — see `AI_AGENT_POLICY.md` /
   constraint C6).
2. The source code wins **unless** the disagreement is itself a code defect contradicting
   an `Accepted` ADR or Policy — in which case the code change requires Architecture Review
   (`docs/policies/ARCHITECTURE_REVIEW_GATE.md`) and may be the actual bug.
3. Apply the **smallest** correction that re-syncs the document, with an evidence citation.

## Confidence levels (used throughout `docs/`)

| Level | Meaning |
|---|---|
| **Verified** | Provable from current source code, or code + a test case. |
| **Partially Verified** | Supported by README / commit / PR / code comment, but not fully provable from current code alone. |
| **Unverified** | No sufficient factual evidence; could be true but unproven (e.g. real-DAW host behaviour, performance numbers). |
| **Not Supported** | A deliberate, evidence-backed exclusion (e.g. AAX format, mono→mono I/O). Distinct from Unverified. |

## Evidence citation format

```
Evidence [Verified]:
- Source: src/dsp/AnamorphEngine.cpp:1932-1938
- Test:   tests/dsp_tests.cpp :: testNoClicksAcrossTransitions
- Commit: 6a24b82
```

At least one source is mandatory for any historical, design-decision, incident, risk, or
known-issue claim.

The namespace and Windows installer worklogs (`worklogs/2026-10-23-product-namespace.md`
and `worklogs/2026-10-23-windows-installer-icon.md`) support Accepted ADR-0063 and ADR-0064.
ADR-0062 remains Accepted. Final owner approval, cleared architecture blockers and verified
main ancestry are recorded in `architecture/design-decisions/ADR_INDEX.md` under the
2026-10-24 reconciliation. The earlier implementation permission and dated evidence remain
historical; unperformed runtime/manual validation is not converted into a pass.

Historically Accepted ADR-0065 records the separately authorized Linux desktop resource contract;
the owner's direct confirmation on 2026-10-25 completes human architecture/ADR
approval, including the delivered helper snapshot amendment. Worklogs remain evidence.
Implementation is effective through PR #175 merge `14bde706e2d121c9970cf00c757cb12d3178b9a5`.
It is now Superseded by Accepted ADR-0069, effective through PR #193 at `4c13688`.
Future Composer work and native visual certification remain separate.
The existing ADR directory/index and procedures remain the navigation/authority path.

Installed-receipt decision: [ADR-0066](architecture/design-decisions/ADR-0066-installed-receipt-validation-boundary.md) is Accepted by the owner's direct
confirmation on 2026-10-25. PR #174 merged as `04e6ed48acc3532a112ab8a6ea1fb969f4abc83b`;
its installed-receipt implementation is effective on main. ADR-0065 and its
helper amendment were implemented through PR #175 merge `14bde706e2d121c9970cf00c757cb12d3178b9a5`;
that historical Linux contract is superseded by ADR-0069/PR #193.
Native fixtures are in `scripts/fixtures/macos-receipts`;
`scripts/test-macos-receipt-gates.py` checks the production scheduling contract.


The [JUCE 9.0.5 investigation](../worklogs/JUCE905_UPGRADE_REVIEW.md) and
`worklogs/juce905-review/` ledgers are supporting evidence for **Accepted ADR-0071**.
The owner approved this ADR on 2026-11-04 (“approve ADR / dont merge PR”).
PR #213 pinned 9.0.5, whose native/Level-5 acceptance is owner-attested.
At the 9.0.6 baseline, HD-10 selected its retention. ADR-0076 preserves the outstanding
review record. The owner approved the 9.0.7 implementation scope under ADR-0084;
[PR #271](https://github.com/skyRolly/Anamorph/pull/271) integrated it into main. Remaining version-specific validation and release acceptance remain separate. The
9.0.5 attestation does not approve either newer pin.

The [post-B2 integration record](../worklogs/engineering-review/post-b2-integration.json) is supporting execution data for main `2b256e90`: compiler/source/binary identities, path witnesses and raw component outcomes. The owner's separate #222 authorization supplies merge authority; measurement does not. At that checkpoint #220 had merged only into the #219 parent, not main; the roadmap's opening register records subsequent integration.

The [0.10.2 second DSP audit archive](../worklogs/dsp-numerical-audit-0102/README.md) is supporting developer evidence: exact baseline SHA/pin, preserved reports, probes, controls and raw logs. It confers no architecture or merge approval.

The [H4 decision packet](../worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md) and `worklogs/h4-dry-state-0102/` are supporting measurements, optional failing oracles and diagnostic variants. ADR-0074 records HD-04; the historical probes keep their original nonshipping scope.

The [0.10.2 DSP delivery ledger](../worklogs/0102_DSP_DELIVERY_2026-11-13.md) records independent PR heads, combined-source checks and explicit H4 owner-decision limits. It is supporting execution evidence, not merge/release or architecture approval.

The [ordinary DSP correction record](../worklogs/ORDINARY_DSP_CORRECTIONS_0.10.2.md) and its replay scripts/logs are supporting implementation evidence, separate from H4 owner approval.

The [N2-03 endpoint worklog](../worklogs/MULTIBAND_ENDPOINTS_0.10.2.md) is supporting
implementation evidence for the existing ADR-0004/0005 contract; it supplies no
new H4, topology, numerical-interior or merge approval.

The [independent H4 recovery follow-up](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/H4_RECOVERY_POLICY_2026-11-15.md) is supporting nonshipping evidence; it neither accepts ADR-0074 nor approves a production recovery policy.

[ADR-0075](architecture/design-decisions/ADR-0075-mix-zero-recovery-ownership.md)
records HD-06's approved Mix-zero and Wet fault-observation boundaries.
Candidate recovery and integration remain open.

[ADR-0076](architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md) records the historical HD-10 decision and its version-specific qualified/native verification boundary.

The [Chorus temporal fusion investigation](../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md)
and its [replay evidence](../worklogs/chorus-temporal-fusion/README.md) and
[literature register](../worklogs/chorus-temporal-fusion/LITERATURE.md) are developer
worklog records. [ADR-0077](architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)
records the owner-authorized nonshipping auditions and is superseded for
production voicing by owner-Accepted ADR-0080. Use the measured branch results
only for their stated implementation and validation scope.

[ADR-0078](architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
is Accepted for the owner's named nonshipping Chorus experiments in the
research worktree. The [authorization record](../worklogs/CHORUS_RESEARCH_AUTHORIZATION.md)
does not approve production compatibility, integration or Level 5. The
[execution record](../worklogs/CHORUS_OWNER_EXPERIMENTS.md) is supporting
research evidence, not an accepted production design.

The [Chorus candidate comparison](../worklogs/chorus-centre-candidates/README.md)
retains developer measurements and audition provenance. It does not confer
owner listening acceptance or production compatibility approval.

The [N2-04 conditioned-history record](../worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md) is supporting implementation and regression evidence. N2-04 was integrated through PR #243; its earlier provisional results do not establish release acceptance.

## Chorus research evidence classification

The [Chorus selection and split record](../worklogs/CHORUS_SELECTION_AND_SPLIT.md)
and its linked Phase I–IV, external reference and execution materials are developer
research evidence. The owner's audio attestation alone does not change production
compatibility, architecture-review or release requirements. The later, explicit
production Architecture Review is recorded in Accepted ADR-0080. Its integration record
distinguishes passing automated checks from pending manual validation and the release checklist.

The [parked-path record](../worklogs/chorus-production-parked/README.md) and
its checksummed raw timing files are developer evidence, not native performance
acceptance or a policy decision. ADR-0080 owns the production architecture.
