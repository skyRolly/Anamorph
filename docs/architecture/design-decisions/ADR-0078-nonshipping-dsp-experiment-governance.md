# ADR-0078 — Controlled nonshipping DSP experiments

**Status:** Accepted — owner-reviewed nonshipping research scope only; no production approval
**Date:** 2026-12-02 UTC
**Related:** [ADR-0077](ADR-0077-chorus-temporal-fusion-voicing.md),
[Accepted ADR-0003](ADR-0003-oversampling-strategy.md),
[owner-review evidence](../../../worklogs/CHORUS_RESEARCH_AUTHORIZATION.md),
[exact proposed policy text](../../../worklogs/chorus-phase-iv/PROPOSED_POLICY_TEXT.md)

## Context and problem

The owner requests actual-plugin Chorus experiments after listening to the
existing 8/9 ms candidates and Phase III proxies. The intended experiments can
change recalled Chorus sound, the meaning and automation of Depth, internal DSP
nodes, and potentially placement of a linear filter in the oversampled Chorus
region. They are not supported product updates and cannot establish production
compatibility. At this research decision ADR-0077 remained Proposed; its later
production-voicing disposition is recorded by ADR-0080.

At proposal time the [Compatibility Policy](../../policies/COMPATIBILITY_POLICY.md#the-contract)
requires prior shipped sessions to reload with the same sound and prohibits
host-visible parameter-semantic and automation changes unless its four-part
exception is satisfied. It did not specify a research-build carve-out. The
[Architecture Review Gate](../../policies/ARCHITECTURE_REVIEW_GATE.md#rule)
requires human review for a DSP graph or signal-flow change and makes a
detected gated change an AI Agent Hard Stop. The graph reference groups Chorus
as a top-level entry rather than enumerating each internal operation. The owner
now asks that the proposed new internal filter be **treated as gated**.
An isolated branch or an AI-authored ADR does not itself grant review or a
compatibility exception.

Accepted ADR-0003 places the Chorus/Dimensional modulator in the oversampling
wrap and linear stages outside. A new linear filter **inside** Chorus, at its
working rate, is the preferred experimental location but its relationship to
that accepted decision requires explicit human determination. This proposal
does not silently reinterpret or modify ADR-0003.

## Historical options considered

1. **Keep current rules unchanged.** Do not implement any conflicting plugin
   experiment; continue external models or satisfy every currently applicable
   condition for a production-compatible change. This is the current state.
2. **Adopt the bounded research route below.** A specifically authorized human
   reviews a scoped package of experimental work and a narrow policy amendment,
   preserving all production obligations. A later production change receives
   a separate review and must satisfy the unchanged production contract.
3. **General exemption for experiments.** Rejected for review: an isolated
   label alone cannot prevent accidentally loading a research binary into a
   valuable project, and it would undermine the hard stop.

## Historical proposal — superseded by the owner decision below

Propose option 2 and the exact prospective policy language in
[PROPOSED_POLICY_TEXT.md](../../../worklogs/chorus-phase-iv/PROPOSED_POLICY_TEXT.md).
At proposal time no wording changed a binding policy. The owner subsequently
approved the restricted amendments and named scope recorded below.

The proposed route is limited to research binaries built from identified,
isolated source and distributed only to the explicitly designated owner or
reviewers for controlled audition. It would permit a **specified** reviewed
DSP experiment to change internal processing, mapped values and automation
behavior for disposable research sessions. It would not permit an unsupported
build to be supplied as a production update or claim that old sessions render
identically under it. No source-tree separation, draft PR, green test or owner
request alone clears a gate.

### Required authorization record

Before implementation, an authorized human with DSP/audio context must review
and explicitly record all of the following in this ADR or a linked review:

1. Acceptance of the precise governance decision and policy wording, including
   the limited compatibility carve-out; enact the approved policy changes.
2. The reviewed experiment's scope, baseline, DSP topology, parameter and
   automation effects, bounds, install safety, validation plan and authorized
   audience. The proposed Phase IV envelope below is concrete enough to amend
   or approve; approving it does not select a production algorithm.
3. Whether a first/second-order difference or M/S filter operating at Chorus's
   working sample rate is consistent with ADR-0003 as written, **or** whether
   a specifically bounded nonshipping-only deviation is approved. If the
   reviewer approves a deviation, the accepted decision and ADR-0003 must be
   explicitly cross-referenced; ADR-0003's production rule remains in force.
   If neither determination is made, no filter is inserted inside the wrap.
4. The pre-install numerical, real-time and build evidence required for the
   named artifacts, and any platform-specific limitations. A failed required
   check prevents that artifact's owner installation.

Once this **specific** review is recorded and all prerequisites enacted,
ordinary experiments and parameter seeds within the approved envelope do not
need repeated individual approval. A new topology or scope outside that review,
an additional Accepted ADR conflict, latency/identity/schema change, or
unresolved contract requires the applicable fresh review. The reviewer may
narrow the envelope. This paragraph is a proposal, not present authorization.

### Proposed Phase IV experiment envelope

The reference is the immutable 8 ms/90° candidate
`4f1b15cd683561e8a76e58191abe8a46c080441e`; the production 14 ms source and
9 ms candidate stay unchanged. The owner-requested controls are:

| Research comparison | Proposed boundaries |
|---|---|
| REF8 | Existing 8 ms/90° source and unchanged signal path. |
| SHORT | 3–6 ms fixed centre and a coordinated bounded excursion, up to the centre minus a positive minimum delay; 90° sinusoid. Examples 3/1.5, 4/2, 5/2.5 and 6/3 ms are seeds, not production constants. |
| LF-REVISED | Existing 8 ms mapping plus independently reviewed causal first/second-order frequency-selective effect processing or a reviewed complementary/M-S design; cutoff seeds 60–200 Hz, independent channel states. |
| SHORT-LF | A SHORT seed plus exactly the same reviewed LF design and gain/state rules as LF-REVISED. |
| Optional DYN90 | Independent min3/max6 comparison only when screening warrants it; a coordinated bounded total-delay target must account for centre, excursion, LFO and simultaneous automation. No Phase III bound is preapproved. |

HP100 difference processing may be used only as an explicitly labeled negative
control, not as a preferred design. The [owner-review evidence](../../../worklogs/CHORUS_RESEARCH_AUTHORIZATION.md)
records screening limitations; the [SIDE8/4-200 topology and state proposal](../../../worklogs/chorus-phase-iv/EXPERIMENT_DESIGN.md)
is a reviewable but at-risk option, not a demonstrated solution. The reviewer
must approve the actual LF topology and location before plugin code; the
table's name alone is not a topology approval. No 180° phase-only campaign,
reference-processor emulation, public parameter, plugin identity change, serialization field,
reported latency change, independent oscillator fix, Dimensional change or
policy-Mid discrepancy resolution is included.

### Nonshipping containment and installation safeguards

- Use dedicated isolated worktrees/branches and immutable baseline commits;
  retain exact source diffs, candidate SHA, build/dependency/toolchain identity,
  format, artifact checksum, host and measurement settings.
- Experimental outputs must be unmistakably labeled in archive/manifest and
  distributed only to named owner/reviewers by an approved private route.
  They are not supported updates, release assets or production artifacts.
  Do not merge, enable auto-merge, tag, publish a release or alter distributed
  production binaries. A private CI artifact, if used, must be access-controlled.
  *The private-distribution requirement is superseded solely for the four named
  Chorus experiments by the owner-reviewed amendment recorded below; the other
  safeguards remain binding.*
- Keep the existing internal plugin identity unchanged. The identical identity
  increases host confusion: use a disposable session copy, back up the current
  plugin outside all scan paths, run one candidate per format at a time, verify
  the archive and installed bundle, and rescan in isolation where possible.
  Close the DAW before swapping. Restore the verified original and rescan before
  opening any valuable session. Never save over an original project.
- Exercise positive finite source-time motion, read bounds, Amount-zero identity
  and history, Mix-zero, default, latency, prepare/reset/snap/switching,
  simultaneous automation, finite/denormal recovery, and real-time absence of
  allocation, locking, blocking and I/O. Check relevant sample rates/OS factors
  and perform equivalent-toolchain comparisons for Haas, Velvet and four
  Dimensional modes. Do not weaken product tests. Record every failure or skip;
  owner installation requires the reviewed pre-install checks to pass.
- Retain the known LFO-clock issue and Mid-policy discrepancy independently.
  A/B state, preset, session recall, audible compatibility, full production
  CI/sanitizers/pluginval, Level 5 listening and release review are **not**
  certified by an experiment.

## Production and compatibility consequences

Production compatibility remains exactly as currently required: sessions,
presets, automation and A/B state from prior shipped releases must retain the
required behavior; a prohibited production change still needs the ADR, session-
preserving migration plan, passing Release Compatibility Checklist and human
Architecture Review. The proposed research route provides none of these by
itself. Any selected production candidate requires a separate decision,
compatibility strategy, completed release and validation gates, and owner
Level 5 acceptance. Experimental success does not authorize a merge or release.

## Related code and evidence

- `src/dsp/ChorusEngine.cpp` and `src/dsp/AnamorphEngine.cpp`: existing
  conventional/Dimensional processing and oversampling ownership.
- [prior research summary](../../../worklogs/CHORUS_RESEARCH_AUTHORIZATION.md):
  actual 8 ms VST3 and external filter; full-Amount endpoint failure and
  bounded-delay controls. These are not new plugin implementations.
- [retained research evidence](../../../worklogs/CHORUS_RESEARCH_AUTHORIZATION.md): independently
  decoded owner responses, diagnostic WAV windows, staged bass models and
  negative controls. Owner listening is evidence, not Level 5 acceptance.
- **Verified:** current policy text, original artifacts and bounded offline
  calculations within their documented scope. **Partially Verified:** design
  implications inferred from the sampled models. **Unverified:** any new
  plugin's real-time safety, DAW behavior, compatibility and musical result.

## Historical review questions — answered by the owner decision below

Approve, revise or reject (a) the exact proposed compatibility/governance text,
(b) the scoped experiment envelope and specific LF topology, and (c) the
ADR-0003 placement interpretation or a narrowly recorded research deviation.
Specify reviewers and pre-install gates. Until all applicable decisions are
effective, the existing policies and hard stops remain binding.


## Owner authorization — controlled research only

The project owner explicitly reviewed this ADR, the Phase IV evidence, policy
text and experimental design and approved the restricted nonshipping route.
The owner supplied a substantive DSP amendment: the generated Side uses one
shared first-order high-pass state, not two independent channel states, and
both channel contributions use the same effect sample. This is the owner's
human review and decision for this scope; it is not an assertion that a second
independent human reviewer participated. The owner approved the research-only
Compatibility, Architecture Review Gate and AI Agent policy amendments.

The owner's authorization is narrower than the historical proposed envelope:
**REF8, SHORT4, SIDE8-200 and SIDE4-200 only**, as specified in
[the amended design](../../../worklogs/chorus-phase-iv/EXPERIMENT_DESIGN.md).
For SIDE8-200 and SIDE4-200 only, the owner approved a bounded nonshipping
deviation to ADR-0003 and DSP Policy permitting the single 200 Hz Side filter
at the existing Chorus working rate. No dynamic-centre, additional phase,
interpolation, clock or unrelated filter experiment is authorized here.

Each candidate requires the owner's documented pre-install engineering gates,
including DSP/state, allocation and numerical checks, automation and transition
checks, latency, unaffected algorithms, sanitizers, pluginval and applicable
native AU/VST3 validation. Failure or unavailability of a mandatory gate blocks
that artifact from owner installation. Known musical trade-offs may be studied;
they are not production acceptance or a waiver of engineering safety.

This accepted decision and corresponding policy amendments are enacted in the
isolated research worktree only. It does not authorize merging governance or
experimental DSP into main, a production compatibility exception, migration,
release, final voicing, or Level 5 acceptance. Production ADR-0003 and all four
production compatibility-exception conditions remain binding. The owner review
clears only the named research gate, not future out-of-scope changes.

## Accepted amendment — public research hosting, 2026-12-03

The owner expressly superseded the earlier private-repository and private-artifact
requirements **only for REF8, SHORT4, SIDE8-200 and SIDE4-200**. Public research
source, independent Draft PRs and nonshipping, unsupported experimental CI
artifacts in `skyRolly/Anamorph` are authorized, including its macOS runners.
Technical documentation, measurements and reproducible evidence may be public
when they contain no private or unauthorized third-party material. Source,
artifact and build provenance must remain exact; experimental artifacts must be
unmistakably labeled. The existing 8 ms PR #252 remains the reference.

This amendment does not change the candidate DSP envelope, the required human
review, ADR-0003's production placement rule, compatibility, identity, state,
latency or installation safeguards. Failed or unavailable mandatory pre-install
checks still prohibit supplying that artifact for owner installation. Public
access does not establish production approval, final selection, Level 5, merge,
tag or release authorization. The four production compatibility exception
conditions remain binding. This owner decision is human approval of its stated
scope, not an assertion of additional independent review.

## Accepted LRV2-G50 scope amendment — 2026-12-04

The owner reviewed and approved the precise single LRV2-G50 research scope,
placement deviation, separate 0.5 read guard, working-rate substep option,
pre-install gates, Mid departure and public loose-file artifact route in
Accepted ADR-0079. The controlled-research semantic/automation departure is
limited to that candidate. This amendment does not authorize a production
compatibility exception, production Architecture Review, merger, release,
migration or Level 5 acceptance. No independent second human review is claimed.
