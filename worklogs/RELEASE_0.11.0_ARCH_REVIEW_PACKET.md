# Anamorph 0.11.0 Architecture Review evidence packet

## Owner review disposition - 2026-12-14 UTC

The repository owner explicitly confirms **human Architecture Review: PASS**
for the applicable 0.11.0 release scope, including the integrated changes in
PRs #265, #261 and #268. This is a human owner attestation; the earlier
owner-authorized AI technical reviews remain accurately recorded as AI reviews
and are not relabelled as separate human review submissions. No GitHub
APPROVED review, named host or execution details are inferred. Existing ADR
scope, HD-15 and HD-37 remain unchanged.

## Historical coverage packet - earlier 2026-12-14 UTC

The questions and pending status below predate the owner's attestation above;
they are retained to document the coverage that was requested.

Status: **review coverage to be confirmed; no new decision asserted**.
This packet records the integrated source at
`4c585246ba0812ba76e3c0d9692d40d7ab9733db` (tree
`42d64a3bbd494dc2644deced42b33405c535d397`). It does not amend an Accepted ADR,
reopen a settled owner choice, establish native acceptance or authorize a release.
The Architecture Review Gate and release policy require a human reviewer with
DSP/audio context for applicable gated changes. Owner-authorized AI technical
review is recorded as AI review, not as independent human attestation.

## Existing decisions to retain

| Scope | Recorded authority and integrated identity | Do not request again merely because the source was integrated |
| --- | --- | --- |
| ADR-0070 atomic scope window | The owner accepted the measured item-5 cost for the specified physical Intel Mac and workloads; the earlier implementation approval and 0.10.1 manual attestation retain their original scopes. | RISK-021 remains open; no ScopeBuffer redesign or cost-waiver decision is proposed. |
| ADR-0074 H4 / HD-04 | Owner decision and the separately approved PR #263 were integrated at `48896891b82e3a32019b20d129943857991c391c`. | Keep the accepted warm Dry/recovery and its ordinary timing; native host verification remains separate. |
| ADR-0075 HD-06 and selective recovery | Owner decisions HD-06, HD-13, HD-21 through HD-23 and later scoped Match decisions are retained; PR #265 integrated at `20a50500e66a3d6bb1d60001dcaee5366cd4cdda`. | The selected recovery behavior and split-Forget exception do not need a new product-behavior decision. |
| ADR-0080/0081 Chorus | ADR-0080 records the owner's human Architecture Review and selected LRV2-G50 compatibility exception; ADR-0081 records explicit owner Architecture Review of the 10% Depth default. | Retain the owner's scoped audio attestation and blind-A/B waiver. Do not infer final 9.0.7 host or release acceptance. |
| ADR-0082 Dimensional | Owner decision HD-05 accepted the bounded clock correction; PR #264 was separately manually reviewed and integrated at `adeb79df5d4b01a3dbb36839804fe23fc2271d94`. | Do not reopen the selected clock or voicing scope absent new evidence. |
| ADR-0083 HD-12 X11 | The owner accepted the ordered X11 scope; PR #261 integrated at `77061b8bd63c1a658ae644bc991149db07ab3ba9`. | Keep the X11 dispatch, mapping fence and existing Save owner. Native and physical acceptance are separate. |
| ADR-0084 JUCE 9.0.7 | The owner explicitly approved the Architecture Review implementation scope; PR #271 integrated the immutable pin and overlay rebase at `801270bd955737a400b501e34f741b94ecf6b8ba`. | Do not request a repeat review of that approved upgrade scope merely because attribution or release evidence is being completed. |
| HD-15 and HD-37 | The original ceilings and production LR4 deferral remain binding. PR #268 integrated a diagnostic-only candidate. | No numerical candidate activation, ceiling change or new production LR4 approval is proposed. |

## Focused human-review coverage questions

1. **PR #265 cross-thread Apply authority.** The implemented D265 protocol
   adds a non-reused visit, host marker, pre-install fence and coherent
   audio-to-message publication; it also includes selected-slot and
   split-Forget custody, scoped gesture origin, settled-bulk requalification
   and nested-load retirement. These are the thread-model and ownership parts
   of the integrated implementation, not a request to redesign recovery. The
   [frozen proof clarification](https://github.com/skyRolly/Anamorph/pull/265#issuecomment-7535962477)
   identifies the 102,096-byte proof SHA-256
   `51f72674c2caeb4e3a943d53604aa2ac8fea898c436b362509c787d506f6cf59`;
   [ADR-0075](../docs/architecture/design-decisions/ADR-0075-mix-zero-recovery-ownership.md#adopted-destination-authority)
   describes the integrated contract. The implementation and addenda were
   recorded as owner-authorized AI technical review. Is there an existing
   human Architecture Review covering this exact gated protocol and addenda?
   If so, identify its reviewer, source and scope; otherwise a human review of
   those specific changes against the threading, realtime and compatibility
   policies remains required for release. No new behavior choice is implied.
2. **PR #261 platform overlay build and dispatch scope.** The integrated
   Darwin/X11/Windows additions include new prepared JUCE overlay selection and
   bounded original-dispatch/release custody; the Windows path uses the
   existing thread-local hook and known pump rather than a new thread.
   [ADR-0083](../docs/architecture/design-decisions/ADR-0083-x11-confirmation-dispatch.md)
   records owner-authorized AI technical review for the later amendments.
   Confirm whether existing human Architecture Review covers the applicable
   build-system and dispatch additions beyond the original HD-12 scope. If it
   does not, review that bounded delta; do not repeat ADR-0084's already
   approved 9.0.7 rebase. Native keyboard/host checks remain separate.
3. **PR #268 diagnostic target/build-graph separation.** The approved-leaf
   test reference and diagnostic Dry corrections were recorded as
   owner-authorized AI technical review; the production numerical candidate
   remains deferred. Confirm whether existing human review covers the gated
   CMake target/source-selection separation and its shipping isolation. If
   not, review that build-graph delta against HD-15/HD-37 and the production
   source selection. This is not a request to activate the candidate.

A reviewer may point to an already completed human review with matching scope
instead of performing it again. Merge approval for the documentation PRs is
not a substitute for that evidence. Record any decision with its reviewer,
identity, source, date, exact scope and conditions; do not infer a GitHub
approval or named-host result.
