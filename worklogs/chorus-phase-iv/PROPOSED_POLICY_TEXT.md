> **Historical proposal snapshot:** the owner later approved narrowed research-only amendments; see [the authorization record](../CHORUS_RESEARCH_AUTHORIZATION.md). The proposal text below is retained as it stood before that decision.

# Proposed policy text — not in force

This is review text for [Proposed ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md).
It is **not** an amendment, approval, experiment permit or an exception to the
current rules. No binding policy has been edited. The owner or an authorized
DSP/audio reviewer must explicitly approve or revise the changes and the
specific DSP experiment before any of this text is relied upon. Changes to
production compatibility, mandatory human review and release conditions are
not proposed.

The current Compatibility Policy states that prior shipped sessions must reload
to the same sound, that host-visible parameter semantics and automation changes
are absolutely prohibited absent the four-part exception, and provides no
explicit research carve-out. Therefore a separate policy decision is needed
before treating a nonshipping build with changed Depth/automation as permitted.
The separate filter is treated as a gated internal DSP-node and signal-flow
change at the owner's direction; human review remains mandatory. The text
below is the smallest proposed **specific** route, not a claim that the
current text already permits it.

## 1. Compatibility Policy: replace two introductory sentences

In `docs/policies/COMPATIBILITY_POLICY.md`, under `## The contract`, replace:

```text
A user's saved session — in any host, from any prior shipped version — must reload to the same
sound, with automation and presets intact. The following are **absolutely prohibited** unless an
exception (below) is satisfied:
```

with the following exact text:

```text
A user's saved session — in any host, from any prior shipped version — must reload in every
subsequent supported production build to the same sound, with automation and presets intact.
The following changes are **absolutely prohibited** in production unless the only production
exception below is satisfied. They are also prohibited in nonshipping research builds except
for the explicitly limited semantic and automation departures in the controlled-research rule
below; no research build is a supported production update.
```

Keep the existing prohibited-change table and **all four** conditions under
`## The only exception` unchanged. The proposed qualification must not be read
as grandfathering changed production renders or allowing a release without the
existing exception and checklist.

## 2. Compatibility Policy: insert the following section before `## The only exception`

```markdown
## Controlled nonshipping DSP research

An explicitly scoped research artifact may depart from the same-sound rule and
from host-visible parameter-semantic and automation behavior only when **all**
of the following are true:

1. An Accepted ADR or accepted, explicitly bounded amendment records the
   experimental topology, permitted parameter/automation differences,
   immutable baseline, audience, containment, validation and restoration plan.
   A human reviewer with DSP/audio context approves that scope and the
   applicable Architecture Review Gate before implementation. Owner intent,
   a draft ADR, branch isolation and passing tests are not that approval.
2. The build is isolated and unmistakably identified externally as nonshipping;
   source, dependency/toolchain and artifact fingerprints are retained. It is
   provided only to the explicitly authorized owner or reviewers through a
   controlled private route for audition, never as a supported update or release.
   No merge, release tag, release publication, auto-merge or alteration of a
   distributed production binary follows from this rule.
3. It preserves plugin identity, parameter IDs, serialized fields, preset
   schema and host-reported latency. It is never claimed to render existing
   sessions compatibly. Valuable original sessions are not opened or overwritten
   with it; audition uses disposable project copies. Before installation, the
   prior binary is backed up outside scan paths. Only one candidate per format
   is scanned at a time; the prior verified binary is restored and rescanned
   before ordinary sessions are opened.
4. The reviewer-approved pre-install safety and validation plan passes, including
   relevant real-time and numerical checks. Failures, missing checks and platform
   limitations remain explicit and prevent installation when a required gate
   is unsatisfied. Existing production tests and tolerances are not weakened.
5. The authorization covers only the reviewed research scope. An additional
   gated change or Accepted ADR conflict outside that scope requires the normal
   new human review. A research approval does not accept a production ADR,
   session-migration plan, Release Compatibility Checklist, owner Level 5
   listening, merge, release or any other production decision.

For production, the original same-sound contract and the four conditions in
`The only exception` remain fully binding. A successful research audition is
not a production compatibility exception and supplies no migration path.
```

## 3. Architecture Review Gate: add after `## Procedure` item 4

```markdown
For a reviewed nonshipping Chorus experiment, adding a frequency-selective
filter inside the Chorus algorithm is treated as a DSP Graph and internal
Signal Flow change for this gate, even if a descriptive top-level graph groups
Chorus as one entry. A human with DSP/audio context must review the actual
topology and scope before implementation. A recorded review may cover a
bounded family of explicitly described parameter seeds; work beyond the
reviewed topology, range, placement or other stated scope requires a new
review. This is not a general research exemption and grants no production,
compatibility, release or Level 5 approval.
```

## 4. AI Agent Policy: append to `## Hard Stop conditions`

```markdown
For controlled nonshipping research, the agent must first stop at any detected
gate or Accepted ADR conflict and obtain a human review covering the specific
proposed experiment. It may continue only after the approved ADR and any
necessary policy amendment are effective and only within the recorded scope.
An authorization limited to research does not clear a production gate; an
out-of-scope change or new conflict causes a new hard stop. A Proposed ADR,
isolated branch or automated validation alone does not clear the stop.
```

## 5. ADR-0003 / DSP Policy: choose an explicit disposition

The reviewer must decide whether an internal frequency-selective operation is
integral to the already-approved Chorus modulator under ADR-0003, or whether it
is a new linear stage that conflicts with the rule that linear stages stay
outside the oversampling wrap. The agent must not decide this by rewriting the
existing decision. If the reviewer finds a conflict and is willing to allow a
**research-only** deviation, the approved ADR and the following explicit
prospective additions are needed. If no deviation is approved, this text is not
applied and the internal working-rate variant remains blocked.

Proposed appendix to `ADR-0003-oversampling-strategy.md`, after human approval:

```markdown
## Bounded nonshipping research clarification — ADR-0078

An explicitly reviewed experiment under Accepted ADR-0078 may evaluate its
specified causal frequency-selective operation inside conventional Chorus at
the Chorus working rate, solely in the named nonshipping artifacts and within
the reviewed bounds. This is a research-only deviation from the linear-stage
placement rule; it does not amend the production oversampling topology, latency
ownership, engagement, filter choice, or any other ADR-0003 production rule.
An eventual production implementation requires its own Architecture Review
and any required ADR decision. The scope, test and restoration restrictions of
ADR-0078 apply.
```

Proposed addition immediately after item 5 in `docs/policies/DSP_POLICY.md`:

```markdown
   **Bounded research only:** a specifically reviewed, Accepted ADR may permit
   a named nonshipping Chorus filter experiment at the Chorus working rate
   under ADR-0078's containment and validation restrictions. This does not
   change the production linear-stage, oversampling or latency rule above.
```

This proposed text deliberately does not use an experimental ADR to silently
supersede Accepted ADR-0003. If the reviewer finds the operation already
consistent with ADR-0003, record the reasoning and omit the deviation text;
the gated internal filter still needs specific human review. A filter outside
the wrap is a separate reviewed placement with dry/wet reconstruction,
latency and transition evidence.

## Minimal decisions for the reviewer

1. Accept, amend or reject ADR-0078 and the Compatibility, Architecture and
   AI Agent policy wording above. Explicitly confirm that this is a limited
   owner/reviewer audition route and changes no production contract.
2. Approve a named, bounded DSP experiment under the envelope in ADR-0078,
   including the specific LF topology, safety checks and authorized audience.
   Decide whether its working-rate filter is consistent with ADR-0003 or needs
   the explicit nonshipping-only deviation above. If the latter, approve or
   revise the ADR-0003/DSP Policy additions.

Suggested response wording, **not an existing approval**:

> I approve ADR-0078 and the identified policy text as amended in my review,
> including the named nonshipping Chorus experiment, its artifact containment
> and pre-install checks. For the specified working-rate filter, I determine
> [consistent with ADR-0003 because … / a bounded research-only deviation is
> approved with the identified ADR-0003 and DSP Policy additions]. This does
> not approve production compatibility, merge, release or Level 5 acceptance.
