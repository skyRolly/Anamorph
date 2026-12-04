# ADR-0077 — Chorus temporal fusion voicing

**Status:** Superseded for production voicing by [Accepted ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md); historical research retained
**Date:** 2026-12-01 UTC
**Investigated baseline:** `07169286357dee133e6e313cc4af9278047341fd`

The owner approved the direct LRV2-G50 production direction in ADR-0080 on
2026-12-04. The fixed-delay proposals below remain historical; independent
findings and unresolved validation are not erased by that decision.

**Research continuation:** [ADR-0078](ADR-0078-nonshipping-dsp-experiment-governance.md)
records the owner's later approval of four bounded nonshipping experiments.
It does not accept this voicing decision, production compatibility or Level 5.

## Context

Conventional Chorus uses one 14 ms-centred modulated tap per channel, quadrature,
and a linear local Amount blend. At intermediate Amount a broadband direct
onset and one delayed onset per channel can retain comparable strength.
The layout is present in the first searchable Chorus source. The owner reports
that these arrivals can be heard as separate copies. [Investigation and data](../../../worklogs/CHORUS_TEMPORAL_FUSION_INVESTIGATION.md)

## Problem

Shorten the separation between direct and delayed attacks while preserving useful
movement and stereo width. Keep the current Amount-zero identity and history,
Mix-zero dry null, factor-only OS latency, transition and reset contracts.
Current documentation leaves a Mid preservation conflict between the DSP Policy
wording and the conventional Chorus signal. A voicing trial alone cannot resolve
that scope. [DSP Policy](../../policies/DSP_POLICY.md)

## Historical owner decision and implementation boundary — 2026-12-01 UTC

The owner selected **9 ms** for conventional Chorus. The selected source
change is `14.0f` to `9.0f` in the conventional arm of `baseMs`. With the
existing excursion, the nominal range would be 5.5–12.5 ms at default Depth and
3–15 ms at maximum Depth. The controlled comparison found earlier wet attacks
at the same gain and nominal modulation trajectory. The selection closes the
8/9/14 ms comparison. Level 5 listening for the selected retune is Pending.

**Production implementation is blocked on audible compatibility.** The
owner's implementation authorization is conditional on the existing policy.
With a global constant change, the same previously saved Chorus settings
would render different wet timing and coloration. The owner has reserved
authorization for any legacy behavior or migration. The current policy
requires a legacy-playback plan, human Architecture Review and a passing
release checklist for an exception, in addition to the ADR. The existing
Chorus Mid-preservation discrepancy remains open for separate review.
[Compatibility policy](../../policies/COMPATIBILITY_POLICY.md#the-only-exception) · [Current checklist disposition](../../procedures/RELEASE_COMPATIBILITY_CHECKLIST.md#adr-0077-pre-implementation-compatibility-review--2026-12-01-utc)

## Revised owner decision — parallel experimental audition

Build two independent, nonshipping candidates from the same 14 ms source.
The owner will audition both and choose a final voicing. This decision
supersedes the earlier 9 ms selection as the final choice. The historical
compatibility hard stop still applies to production integration.

| Candidate | Branch | Nominal centre | Nominal range at maximum Depth |
|---|---|---:|---:|
| A | `experiment/chorus-centre-9ms` | 9 ms | 3–15 ms |
| B | `experiment/chorus-centre-8ms` | 8 ms | 2–14 ms |

| Depth | 14 ms reference | 9 ms audition | 8 ms audition |
|---:|---:|---:|---:|
| 0% | 13–15 ms | 8–10 ms | 7–9 ms |
| 25% | 11.75–16.25 ms | 6.75–11.25 ms | 5.75–10.25 ms |
| 50% | 10.5–17.5 ms | 5.5–12.5 ms | 4.5–11.5 ms |
| 75% | 9.25–18.75 ms | 4.25–13.75 ms | 3.25–12.75 ms |
| 100% | 8–20 ms | 3–15 ms | 2–14 ms |

Both draft PRs target main and share the 14 ms investigation commit
`99c92de3795babfdca0af67d80b9a22343de35bb`. Validation, binary provenance and
listening materials are recorded in the PR evidence.
[9 ms Draft PR #251](https://github.com/skyRolly/Anamorph/pull/251) · [8 ms Draft PR #252](https://github.com/skyRolly/Anamorph/pull/252)

The branches share the investigation and use the same pinned JUCE source
and build settings. Their DSP difference is the conventional arm of
`baseMs` in `ChorusEngine.cpp`. The existing wet blend, LFO, excursion,
interpolation and oversampling behavior carry into both candidates.

Previously saved Chorus sessions, factory and user presets, automation and
A/B slots can render differently under either candidate. Production audible
compatibility, the human Architecture Review, the Release Compatibility
Checklist, final owner selection and Level 5 listening remain pending.
The Mid-preservation discrepancy and high-rate LFO clock issue remain tracked
separately. This uncommitted Chorus record previously used ADR-0076. The
current main already assigns that number to the JUCE upgrade, so the single
Chorus decision uses the next number.

## Options considered during the investigation

- Keep 14 ms and retain existing session sound. Gather owner material to
  establish product severity.
- Audition a shorter fixed conventional centre with original gains and excursion.
  Use 9 ms first and 8 ms as a challenger, with 14 ms as a blind control.
- Use a dynamic centre or Rate-dependent Depth map. Adds new target and pitch
  velocity requirements. The naive centre glide reverses read motion in one
  measured automation model.
- Shape only the delayed signal. Potential complement with audible tonal and
  width trade-offs, especially at full Amount.
- Consider an anchored Amount endpoint, more voices, Mid-preserving injection,
  White Chorus or relative-time alignment. Each asks a larger control, routing,
  feedback or latency question before addressing the measured onset gap.

## Original audition proposal

Use the fixed-centre comparison as the first owner audition and retain 9 ms as
the leading test candidate. Make the audition decision before selecting a
production constant. At 9 ms the documented excursion remains in the
3–15 ms range and the steady pitch modulation and nominal wet-channel
separation are unchanged. Compare 8 and 14 ms at the same settings and at
matched broadband level and Side/Mid, with additional listening checks on
transient clarity, perceived width, coloration and modulation strength.

If the owner selects a production change, constrain its first candidate to the
conventional centre expression and route it through the Architecture Review Gate
and Release Compatibility Checklist. Retain the existing Depth law, phase,
interpolation, wet smoothing, history, signal ordering and oversampling
ownership for that comparison. Confirm the applicable Mid policy with the owner
first. Compatibility requires a separate documented choice that preserves the
render of previously shipped sessions or meets a formally reviewed exception.
No new parameter, migration, legacy mode, implementation or merge is authorized
by this Proposed record. [Architecture gate](../../policies/ARCHITECTURE_REVIEW_GATE.md) · [Compatibility policy](../../policies/COMPATIBILITY_POLICY.md)

## Consequences

At partial Amount, delayed arrivals would move earlier with the same
feedforward gain. Spectral spacing changes, so musical fusion and a desirable
amount of flanger-like coloration still need Level 5. Existing Chorus
presets, A/B states and automation can sound different even when serialized
values are identical. Review scope includes the factory Vocal Air and Tape
Chorus voices. Keeping the 14 ms production voice is the compatible fallback
until the owner resolves those contracts. Subsequent revisions would separately
consider static wet shaping and a bounded Rate/Depth map only if the audition
supports them. The unaffected algorithms require direct, same-toolchain
bit-equivalence controls.

## Related code

- `src/dsp/ChorusEngine.cpp` — fixed conventional centre, fractional read, voice split and blend.
- `src/dsp/ChorusEngine.h` — parameter and snap contract, shared voice state.
- `src/dsp/AnamorphEngine.cpp` and `src/PluginProcessor.cpp` — oversampling, dry alignment, host entry and reset.
- `src/PluginParameters.cpp`, `src/PresetManager.cpp` — stored control interpretation and affected factory voicings.
- Accepted ADR-0003/0004/0005/0006 preserve the graph and dry path. ADR-0034/0035 govern reported latency and OS transitions. ADR-0057 and ADR-0067 govern completed transitions and finite snapshots.

## Experimental measurements and validation — 2026-12-02 UTC

Actual Linux VST3 outputs at default engaged Depth and Rate, Amount 50%, 48 kHz
and OS Off measured median impulse spreads of 7.05 / 4.47 / 4.15 ms for
14 / 9 / 8 ms. Mean energy at or after 12 ms was 27.62% / 8.55% / 0.00%,
with all three direct gains retained. The fixed late window is a timing proxy.
Default wet-channel delay difference peaked at 4.95 ms in each case. The
measured instantaneous pitch range was −19.18 to +18.97 cents in each case,
with up to 0.022 cents of finite-precision difference in sampled trajectories.

Same-toolchain engine fingerprints for Dimensional, Haas and Velvet were
identical across the three builds at every LR/M/S and oversampling setting.
The engine latency values and transition latency traces were identical. Both
updated test fixtures passed the local DSP suite. The 9 ms full CI matrix
passed on `21e5bfd631d31ab89687766ee5fe0d3ec9bf1a58`. Earlier 8 ms native
Linux, macOS and Windows jobs passed on `17ca090ef84e8a8fa7631fd4c306fd1d9d2441b9`.
The updated 8 ms fixture passed locally at `b4fbbbad3a81927156e363ea1e53ad5a21fb33fa`.
Current CI status and artifact provenance are recorded in the Draft PRs.
[Raw data, logs and method](../../../worklogs/chorus-centre-candidates/README.md)

## Evidence and confidence

- **Verified:** Immutable leaf, engine, processor and independently hosted VST3 captures show the steady intermediate-Amount onset groups. Historical leaf captures establish the original mechanism. [Baseline evidence](../../../worklogs/chorus-temporal-fusion/README.md)
- **Partially Verified:** At A=.5, default Depth and Rate, frozen candidate 9 ms reduces median energy spread from 7.04 to 4.68 ms and mean energy after 12 ms from 28.55% to 8.24%. On the five modeled stimuli default K-weighted Side/Mid changes by less than 1 dB. The data are controlled offline estimates of the production retune. [Candidate timing](../../../worklogs/chorus-temporal-fusion/candidate-pulses.csv) · [Level and width](../../../worklogs/chorus-temporal-fusion/candidate-audio.csv)
- **Unverified:** Consistent fusion, listening preference, native cost bounds and an approved legacy playback route. No listening or architecture acceptance follows from numerical results.

## Owner-authorized nonshipping research — 2026-12-03

The owner has subsequently authorized the four bounded experiments in
[ADR-0078](ADR-0078-nonshipping-dsp-experiment-governance.md), including its
research-only, single-state Side-filter deviation from ADR-0003. The earlier
statement above that this Proposed ADR authorizes no implementation remains
true of ADR-0077 itself; the separate, human-reviewed authorization governs
those isolated experiments. It is not a production compatibility exception or
approval of an implementation, release, or Level 5 result. The 8 ms candidate
continues as the research reference; production Chorus remains at 14 ms.

## Subsequent owner listening and reference direction — 2026-12-03

After DAW-hosted audition the owner rejected SIDE8-200 and SIDE4-200 because
neither was sufficiently representative of conventional Chorus. PRs #254 and
#255 were closed without merge; their results remain historical evidence. The
owner now requests black-box reference Chorus system identification, with D-Mode
Off for new captures. The [offline reconstruction and capture plan](../../../worklogs/CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md)
record current evidence and limitations. This is not a production selection or
authorization to implement a Reference-inspired plugin: ADR-0078's accepted scope
does not include that topology. This ADR remains Proposed; compatibility,
production Architecture Review and Level 5 acceptance remain pending.

## V1/V2 reference evidence — 2026-12-03

The [new cross-rate and continuous-signal investigation](../../../worklogs/CHORUS_REFERENCE_V1_V2_INVESTIGATION.md)
supports an independently implemented behavioral model and identifies a
startup read-trajectory risk. The [candidate review packet](../../../worklogs/chorus-reference-v2/CANDIDATE_REVIEW.md)
is Proposed only. ADR-0078 did not authorize this new topology; no production
decision, compatibility exception, implementation or Level 5 acceptance is
inferred from the measurements. This ADR remains Proposed.

## Owner research implementation decision — 2026-12-04

The owner subsequently reviewed and accepted the single nonshipping LRV2-G50
scope in [ADR-0079](ADR-0079-reference-inspired-chorus-research.md), including its
research-only ADR-0003 placement and Mid departures and controlled public
artifact route. This ADR remains Proposed; the original 14 ms production
algorithm, session compatibility, production Architecture Review, final
selection and Level 5 acceptance remain unchanged. The earlier paragraphs
retain their state at the time of those investigations.

## Final owner selection — 2026-12-04 (Asia/Shanghai)

The owner selected LRV2-G50 after extensive actual-plugin testing in the native macOS DAW
and attested that its audio quality in the native macOS DAW **PASS**es. The owner
reported complete polarity-inverted cancellation against the external reference
Chorus in multiple tested configurations, without supplying individual settings,
residual levels, reference-host or macOS versions, plugin format, OS factor, automation
cases, or tested artifact hashes. This is an owner observation, not a claim of
universal bit identity or knowledge of Apple's implementation. Further blind
A/B testing for this selected sound is waived. The audio component of Level 5
is **PASS — owner-attested**; separate GUI and other unattested platform
requirements are not thereby passed.

At the historical selection checkpoint, the fixed 9 ms and 8 ms proposals and SHORT4 (#251–#253) were superseded as
selection candidates. SIDE8-200 and SIDE4-200 (#254–#255) remain rejected and
closed unmerged. Their evidence and the historical conclusions above remain
unchanged. The owner later authorized a direct replacement and merge after the
applicable gates pass. The sound selection and that direction do not by
themselves complete the production compatibility exception or qualified human
Architecture Review, and do not authorize a release. [Proposed ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md)
recorded the owner-directed replacement and proposed production review.
[Owner selection and evidence](../../../worklogs/CHORUS_SELECTION_AND_SPLIT.md)

The later owner Architecture Review accepted ADR-0080. The owner's current
instruction prohibits agent-executed or automatic merging even after validation;
the owner retains the final merge decision.
