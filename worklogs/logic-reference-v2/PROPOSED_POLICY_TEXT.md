> **Owner decision, 2026-12-04:** The owner approved this bounded wording and
> the explicit research-only Mid departure recorded in Accepted ADR-0079.
> Approved amendments are enacted in the research worktree only; the original
> proposed wording below remains historical, not a current pending approval.

# Proposed wording for a bounded LRV2-G50 research authorization

**Draft for human review only. None of this text is enacted.** The owner
requested preparation of a candidate and review; no human has yet approved
this topology, guard, oversampling design or policy wording. An Accepted
ADR-0079 and the applicable approved amendments must be effective in the
isolated research worktree before implementation.

## Compatibility Policy, controlled-research rule item 2

Append after the existing four-candidate public-hosting amendment:

> **Specific bounded amendment:** for the single LRV2-G50 nonshipping
> experiment specified in Accepted ADR-0079, public experimental source,
> a Draft PR and distinctly labeled, unsupported loose-file GitHub Actions
> archives in `skyRolly/Anamorph` are permitted for owner/reviewer audition.
> No production-named installers may be distributed. All other controlled
> research, identity, provenance, pre-install, disposable-session and
> restoration requirements remain binding. This is not a production
> compatibility exception, merge, release or Level 5 approval.

## DSP Policy, invariant 5

Append after the existing bounded Side-filter research paragraph:

> **Bounded research only:** Accepted ADR-0079 permits the LRV2-G50
> conventional-Chorus experiment to evaluate its reviewed centered
> three-point wet operation at the existing Chorus working rate, within
> the ADR's source, state, guard, OS, validation and artifact restrictions.
> This is limited to that nonshipping artifact and does not change the
> production linear-stage, oversampling, latency or signal-order rules.

## ADR-0003, append a dated research-only amendment

> For the single LRV2-G50 nonshipping candidate, the qualified human review
> recorded in Accepted ADR-0079 permits the described three-point wet
> operation inside conventional Chorus at its existing working rate. This
> is a bounded research-only deviation, not a general interpretation or
> amendment of production linear-stage placement. Existing oversampling
> ownership, engagement, filters, dry reconstruction, reported latency and
> transition contracts remain binding. Production adoption requires its own
> decision and Architecture Review.

## ADR-0078 and review record

Append, do not replace, the decision history:

> A qualified human reviewed and approved the precise LRV2-G50 research
> scope, placement deviation, guard, OS option, pre-install gates and public
> loose-file artifact route in Accepted ADR-0079. Its controlled-research
> semantic/automation departure is limited to that candidate. This amendment
> does not authorize a production compatibility exception, production
> Architecture Review, merger, release, migration or Level 5 acceptance.

The last paragraph is future decision text to be entered **only if** an
actual qualified human review approves it. `AI_AGENT_POLICY.md` already
requires the agent to stop until the specific human review and any approved
amendments are effective. `ARCHITECTURE_REVIEW_GATE.md` already treats an
internal frequency-selective Chorus filter as gated; neither is proposed to
be weakened or given a blanket exception. Any reviewer-requested changes to
these texts need a new exact review before enactment.
