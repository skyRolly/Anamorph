# Chorus Phase IV — governance proposal and bass-preservation screening

**Status:** Human governance and DSP review required. The research below does
not implement a new Anamorph plugin, accept an ADR, select a production design
or complete Level 5. The [specific policy text for review](chorus-phase-iv/PROPOSED_POLICY_TEXT.md)
and [Proposed ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
are concrete proposals, not effective rules. Evidence and commands are in the
[Phase IV package](chorus-phase-iv/README.md). UTC record date: 2026-12-02.

## Decision boundary

The owner authorizes preparation of a research-governance decision, not its
acceptance. The current [Compatibility Policy](../docs/policies/COMPATIBILITY_POLICY.md#the-contract)
prohibits host-visible parameter-semantic and automation changes unless its
four stated conditions are met, and does not specify a nonshipping exception.
The [Architecture Review Gate](../docs/policies/ARCHITECTURE_REVIEW_GATE.md#rule)
requires human review for DSP-node/signal-flow changes and treats detection as
an AI Agent Hard Stop. At the owner's direction, the proposed internal filter
is treated as gated. Neither a private branch nor an unaccepted ADR clears it.
Production integration, migration, policy amendment and Level 5 have not been
authorized. Before relying on any research carve-out, an authorized DSP/audio
human must approve the exact governance text, experiment scope and placement;
necessary policy changes must then become effective in the reviewed research
worktree under repository governance. A production merge is not authorized.

The proposal keeps human review mandatory, contains research artifacts and
preserves the full production contract. It asks the reviewer to determine
whether a working-rate Chorus filter is consistent with Accepted
[ADR-0003](../docs/architecture/design-decisions/ADR-0003-oversampling-strategy.md)
or needs the proposed explicitly bounded nonshipping-only deviation. It does
not decide that question by silently interpreting the accepted ADR. The
[proposed exact wording](chorus-phase-iv/PROPOSED_POLICY_TEXT.md) keeps all four
production compatibility-exception conditions and supplies a reviewable
research carve-out; no binding policy file was changed.
The generated [governance review diff](chorus-phase-iv/proposed-governance-review.patch)
and [optional ADR-0003 deviation diff](chorus-phase-iv/proposed-optional-adr0003-review.patch)
both pass `git apply --check`; neither was applied.

## Baseline and preserved evidence

- Main 14 ms workspace remains at `07169286357dee133e6e313cc4af9278047341fd`;
  this investigation worktree is at common baseline
  `99c92de3795babfdca0af67d80b9a22343de35bb` plus pre-existing uncommitted
  Phase II/III work and these proposed Phase IV records.
- Existing 9 ms [PR #251](https://github.com/skyRolly/Anamorph/pull/251),
  `7a7780110d6277b1aee24b7105ce6a81ca4d215b`, and 8 ms
  [PR #252](https://github.com/skyRolly/Anamorph/pull/252),
  `4f1b15cd683561e8a76e58191abe8a46c080441e`, remain open drafts with
  auto-merge disabled. Neither branch or artifact was modified.
- [Phases I](CHORUS_TEMPORAL_FUSION_INVESTIGATION.md),
  [II](CHORUS_PHASE_II_INVESTIGATION.md) and
  [III](CHORUS_PHASE_III_INVESTIGATION.md) retain their historical evidence.
  All 52 Phase III evidence hashes, including its worklog, passed before Phase IV.
- The exact 8 ms actual VST3 and external-filter captures are Phase III
  controls. New Phase IV model code is standalone Python/SciPy only; no
  production or experimental plugin source, CMake, CI, parameter registry,
  identity, state or binding policy was modified.

## Independently decoded owner listening

The original [blind key](chorus-phase-iii/review-blind-key.csv), SHA-256
`61de3d8d9577cc7e2e6ba3d2c808a9f9dbbfb36c9ccda0107c12be3291c0a626`,
was decoded by [analyze_owner_evidence.py](chorus-phase-iv/analyze_owner_evidence.py).
The comparison labeled LF90 is the prior actual 8 ms full-wet plugin plus an
**external offline filter**; DYN90 and COMB are offline models. Responses
marked “both” or “or equal” are not counted as wins.

| Trial | Source | Response | Decoded preference |
|---:|---|---|---|
| 01 | Percussion | A | LF90 proxy |
| 02 | Percussion | B | 8 ms model reference |
| 03 | Percussion | B | COMB90 model |
| 04 | Voice-like | Both | Equivalent |
| 05 | Voice-like | Both or A | 8 ms model reference or equivalent |
| 06 | Voice-like | Both | Equivalent |
| 07 | Kick and bass | A | LF90 proxy |
| 08 | Kick and bass | Both or B | DYN90 model or equivalent |
| 09 | Kick and bass | Both or A | COMB180 model or equivalent |
| 10 | Piano-like | Both | Equivalent |
| 11 | Piano-like | Both or A | 8 ms model reference or equivalent |
| 12 | Piano-like | Both or A | COMB90 model or equivalent |

LF90 proxy versus the actual 8 ms reference: two clear LF90, two equivalent.
DYN90 versus model reference: one clear reference, two reference-or-equal and
one DYN-or-equal. COMB90 versus COMB180: one clear COMB90, one equal, one
COMB180-or-equal and one COMB90-or-equal. This is one listener, four trials
per comparison, with synthetic material and no actual new plugin. It motivates
bass-preservation research and deprioritizes phase-only or presumed dynamic
delay, but does not establish a statistical winner or Level 5 acceptance.

## Diagnostic WAV replication and HP100 mechanism

The input [diagnostic archive](chorus-phase-iii/PhaseIII-Full-Amount-Bass-Diagnostic.zip)
has SHA-256 `bf0b0174960c9b137c42124eb2adfadbce9f3e358335aa9a7d0297b9f063caec`.
The script reads its **original-level** 48 kHz, five-note WAVs directly. Each
row uses seconds 0.2–0.9 within the one-second note and compares the hybrid
actual 8 ms full-wet VST3 plus external HP100 against the actual full-wet VST3:

| Frequency | Stereo RMS change | Mono RMS change |
|---:|---:|---:|
| 30 Hz | +1.89 dB | +1.93 dB |
| 60 Hz | +0.00 dB | +0.13 dB |
| 100 Hz | −11.03 dB | −15.25 dB |
| 150 Hz | +2.49 dB | +3.18 dB |
| 200 Hz | −0.37 dB | −0.07 dB |

These finite-note windows differ from the Phase III continuous-sine, whole-
cycle measurement (−8.52 dB stereo at 100 Hz and +2.29 dB at 150 Hz).
Both expose the same risk; neither is an internal new-plugin result.

For frozen transfer `H`, `y = x + A·H(w−x) = (1−A·H)x + A·H·w`.
The complex phase of `H` changes the vector relationship of direct and
delayed components. At `A=1` the transition response is generally neither
`x` nor `w`. A first-order bilinear LP+HP pair satisfies `LP+HP=1` to
2.0e−14 on the 20–500 Hz grid; consequently `(1−A)x + A(LP·x + HP·w)`
is exactly the same structure as the difference high-pass in the tested
zero-state linear control (maximum sample error 1.9e−15). Merely renaming it
a complementary split does not remove the cancellation.

A separate LR4 illustration is also not a solution by itself: at its 100 Hz
crossover its summed LP+HP response has unit magnitude but approximately 180°
phase. A naive 50/50 crossfade between that recombined signal and undelayed dry
can cancel even when `w=x`; the retained counterexample reaches about 2.8e−13
relative magnitude. A phase-matched crossover or different endpoint strategy
needs its own proof for Amount-zero identity, delay, transitions and latency.
No such graph is installed here.

## Staged experimental design and limits

The [reproduction README](chorus-phase-iv/README.md) names source, toolchain,
settings, commands and raw data. These are idealized standalone controls:

- **Frozen transfer:** 24 architectures, 97 points from 20–500 Hz at 5 Hz
  spacing, 128 sinusoidal LFO phases, all Amount and Depth values 0/25/50/75/
  100%, and mono plus genuine stereo input. This gives 116,400 rows of
  per-channel, stereo, Mid, Side, worst-phase and peak-phase proxies. It is
  not a complete time-varying filter measurement. Rate is absent from frozen
  transfer; the 480-row separate slope table evaluates 0.05/0.5/2/5 Hz.
- **Complete-cycle control:** 14 selected architectures, Amount
  0/25/50/75/100%, Depth 0/25/50/75/100%, rates 0.05/0.5/2/5 Hz, eight tones from
  20–500 Hz, both input types and one complete LFO cycle per case after one
  second warmup: 22,400 rows. A further staged dense-frequency control uses
  97 tones across 20–500 Hz for five designs, Amount 50/100%, Depth 0/50/100%,
  Rate 0.5/5 Hz and both inputs: 11,640 full-cycle rows. Other dense parameter
  combinations remain frozen-phase screens, **not** actual-plugin runs.
  The 12 kHz model sample rate is a computational control, not Anamorph's
  supported rate. It uses ideal continuous delayed sines, not production
  interpolation, the product LFO clock, OS, or automation. Complex-envelope
  extremes are proxies and may be inaccurate when high-rate sidebands cross DC.
- **Cross-check:** 384 selected controls rerun at 48 kHz differed from the
  12 kHz model by at most 0.0051 dB for the retained meaningful RMS/Side-Mid
  metrics. Against Phase III's 48 kHz actual 8 ms host and host-plus-external
  filter, 56 matching stereo/mono metrics at seven frequencies and default
  engaged settings differed by at most 0.00461 dB. These comparisons do not
  validate the new architectures, other rates, interpolation or automation.
- **Attack control:** 2,560 ideal linearly read impulses at 48 kHz, 16 LFO
  phases and multiple Amount/Depth values measure arrival-energy spread and
  Side energy. The 16 phases begin at different offsets from the prior Phase
  III set; this model also uses an ideal oscillator and a longer filter-tail
  window. Its 8 ms median 4.201 ms is therefore not the earlier 4.149 ms
  clock-matched result. No spread proxy establishes auditory fusion.

The stereo input has a nonzero original Side: `L=1`, `R=0.75j` in frozen
phasor notation; its response is not a universal bound over stereo material.
Preserving Mid, average stereo power, or one measured Side/Mid ratio does not
by itself preserve every input's Side or establish natural musical width.

## Screening results

In the 12 kHz offline model (with selected 48 kHz cross-checks), Amount 50%, Depth 50%, Rate 0.5 Hz,
mono sine, one LFO cycle, figures below are **input-referenced model** RMS dB.
The actual 8 ms 60 Hz capture is −7.04 dB stereo / −9.58 dB mono. The model
is −7.05/−9.58. `HP` entries use the external-difference mathematical
structure, not a new plugin. `Side` entries preserve the original Mid in the
model while adding a filtered difference of two modulated Mid taps to Side.

| Model | 60 Hz stereo / mono | 150 Hz stereo / mono | 200 Hz stereo / mono |
|---|---:|---:|---:|
| Fixed 8 ms | −7.05 / −9.58 | −3.50 / −5.42 | −1.95 / −2.68 |
| Fixed 4 ms | −2.76 / −2.85 | −6.86 / −8.46 | −2.34 / −3.15 |
| Fixed 3 ms | −1.50 / −1.54 | −10.10 / −12.16 | −6.93 / −8.50 |
| Dynamic min3/max6 | −5.60 / −6.83 | −3.76 / −6.09 | −3.59 / −5.16 |
| 8 ms, first-order HP100 difference | −0.85 / −0.98 | −3.32 / −4.49 | −1.02 / −1.48 |
| 8 ms, second-order HP100 difference | +1.58 / +1.55 | −1.61 / −2.54 | −0.16 / −0.60 |
| 8 ms, Side-only HP100 | +0.10 / 0.00 | +0.46 / 0.00 | +0.33 / 0.00 |

The fixed-4 and fixed-3 seeds move the dip, they do not remove it. They also
weaken the modeled modulation: at Depth 50% the excursions are respectively
±1.15 and ±0.85 ms versus ±3.5 ms for fixed 8; at 0.5 Hz the 4 ms pitch
extrema are approximately −6.3/+6.2 cents versus −19.1/+18.9 cents for the
reference. The research Depth mappings are `0.3+1.7·Depth` and
`0.2+1.3·Depth` ms, respectively; their differing Depth-zero meanings require
compatibility review. They are not proposed constants.

In the denser complete-cycle mono screen at Amount 50%, Depth 50%, Rate
0.5 Hz, the fixed-8 model's worst sampled stereo power is −7.21 dB at 55 Hz;
the fixed-4 model's is −10.32 dB at 120 Hz. These are grid- and model-specific
cycle averages, not a bound over all frequencies or a listening result.

Matching physical excursion and Rate isolates another factor: fixed 8 at
Depth 3% and fixed 4 at Depth 50% both use ±1.15 ms at 0.5 Hz. In the
offline mono case, stereo power is −15.69 versus −2.76 dB at 60 Hz, but
−1.97 versus −8.34 dB at 100 Hz. Their 60 Hz Side/Mid values are −1.31 and
−16.55 dB. Thus even a pitch-matched comparison is not automatically
width-matched or a general bass improvement. At equal Rate, the fixed 4 ms
seed cannot reach the 8 ms reference's default ±3.5 ms excursion even at
its own full Depth. [Matched raw cases](chorus-phase-iv/pitch-matched-comparison.csv)
retain both 4 ms and 3 ms comparisons.

At Amount 100%, Depth 0%, Rate 0.5 Hz, the model's first-order HP100 at 8 ms
has −8.52 dB stereo at 100 Hz and +2.29 dB at 150 Hz. The second-order 8 ms
version is −2.96 dB at 100 Hz but +4.38 dB at 150 Hz; second-order at 4 ms
is +5.59 dB at 100 Hz. Increasing order changes the problem, not necessarily
for the better. The known-deficient first-order HP100 is retained as a
negative control, not a recommended LF design.

## Frequency-dependent M/S: promising proxy and a failure case

An independently isolated Side-only mathematical control uses

```text
M=(L+R)/2; S=(L−R)/2
S_out = S + Amount·g·HP((delayL(M)−delayR(M))/2)
M_out = M
```

It uses 90° sine trajectories and retains the input Side as an additive path;
it does **not** force the input bass to mono. For a mono input its output Mid
is exactly the input, so the mono RMS proxy is 0 dB and stereo power cannot
fall below the input in the ideal frozen model. This can behave more like a
spatial decorrelator than a conventional dry-plus-wet Chorus. Delayed Side
arrivals still exist, and neither mono preservation nor the lower modeled
impulse spread proves fusion or acceptable Chorus character.

For an arbitrary stereo input, additive processing cannot guarantee original
Side energy: if the frozen added Side is `αM`, a valid input with `S=−αM`
has zero output Side. The retained 8 ms / HP100 / Amount 100% / Depth 50% /
100 Hz / phase 0 counterexample starts with Side/Mid −4.01 dB and cancels
that Side in the ideal frozen calculation. It is a deliberately constructed
frequency-domain witness, not an observed whole-song collapse. The ordinary
quadrature stereo test also shows phase-dependent Side attenuation even when
its whole-cycle average looks improved.

Raising the Side filter to 200 Hz and halving its gain reduce some excursions
in the **sampled** stereo input but do not solve the general cancellation.
For Amount 100% / Depth 50%, the worst frozen Side change below 100 Hz is
−4.69 dB at full Side gain and −2.04 dB at half gain in this input; the
constructible counterexample still applies. At 1 kHz, mono-input modeled
Side/Mid at Amount 50% / Depth 50% is −9.5 dB at full gain and −15.5 dB at
half gain, compared with −4.4 dB for the 8 ms reference. These are
frequency-specific width proxies, not perceived-width matches. Stronger bass
protection and reduced gain can undermine useful width. A proof or accepted
bound for representative existing-stereo material and musical listening is
still needed.

The [single-tone width-match controls](chorus-phase-iv/width-match-screen.csv)
make this trade-off concrete. At 1 kHz, the full-gain Side8-HP200 model needs
about 90% Amount to match the fixed-8 reference's 50%-Amount Side/Mid proxy;
the half-gain version would need about 179%, outside the available range. At
500 Hz even the full-gain model needs about 103%. Required Amount varies by
frequency, so these isolated matches do not establish a single broadband or
perceptual width match. Best-effort unmatched cases remain recorded.

## Proposed post-review shortlist and tests

1. **REF8:** the unchanged 8 ms/90° actual reference.
2. **SHORT4 control:** a 4 ms fixed seed with bounded ±2 ms maximum excursion;
   its reduced excursion and moved bass notch must remain explicit. It is a
   diagnostic control, not evidence of a better sound.
3. **LF research:** Side-only HP200 at full or reviewed intermediate gain is
   a *testable at-risk topology*, not a validated bass-preserving design. It
   should enter an actual audition only if the human DSP reviewer explicitly
   accepts the described stereo-side failure mode for controlled investigation
   and specifies representative stereo/width checks. The half-gain seed is
   lower priority because the high-frequency width proxy falls substantially.
4. **SHORT-LF:** combine precisely the same reviewed LF operation with the
   SHORT4 mapping only after the isolated controls are safe to audition.
   Compare at identical settings and separately at physical pitch/width/loudness
   matches where achievable. Unmatched results must remain visible.
5. **DYN90:** retain only if a separate question remains; owner responses do
   not support presuming it superior. Do not adopt Phase III's 0.04/0.2 slope
   bounds as production limits.

The offline controls have **not** established an LF topology that satisfies
all bass, existing-stereo, transient and useful-chorus goals. The named Side
control has a [specific signal/state proposal](chorus-phase-iv/EXPERIMENT_DESIGN.md)
for review; it is not a final winner or evidence that these
requirements are met. All new candidates require the policy/reviewer route
in ADR-0078. The owner's request for actual DAW testing remains unmet until
that route is approved and the reviewed pre-install gates pass.

### Evidence-derived detectors, not owner acceptance limits

- At 100 Hz, Amount 100%, Depth 0%, compare against the unchanged 8 ms wet
  reference. The observed HP100 hybrid is −8.52 dB relative to an essentially
  0 dB reference; the retained negative-control detector rejects that witness
  and passes the reference. This is one regression witness, not a universal
  bass target. The 0.02 dB host/model comparison tolerance is a research
  reproduction check motivated by observed errors, not a product tolerance.
- For each approved plugin, measure all Amount/Depth settings and complete
  LFO cycles over a dense 20–500 Hz grid; include attack distribution, Side
  and Mid input preservation, sidebands, modulation, amplitude/phase,
  genuine stereo, sample rates and OS factors. Establish any numerical
  limits from candidate/baseline distributions and owner-confirmed musical
  expectations. No universal production tolerance is invented here.
- Assert current exact endpoint, latency, parameter, state and RT invariants;
  include reset/snap/re-entry and automation direction/continuity. Explicitly
  validate total source-time motion and pitch in a real implementation,
  including simultaneous parameter changes. Compare Haas, Velvet and four
  Dimensional modes with the same compiler and build. Existing plugin CI is
  not evidence for a future candidate.

## Evidence confidence and outstanding actions

**Verified within stated inputs:** the blind-key decode, diagnostic WAV sample
windows, current policy and ADR text, frozen-transfer identities, retained
model data and their controls. **Partially Verified:** musical implications
and robustness inferred from sampled signals or models. **Unverified:** new
plugin processing, CPU/memory and real-time behavior, all host/OS transitions,
production compatibility, audible superiority and Level 5. See the evidence
README for exact commands and hashes.

Research and documentation checks run in this worktree on 2026-12-02 UTC:

- `python3 worklogs/chorus-phase-iv/verify_phase4.py` passed the key and WAV
  checks, known-deficient HP100 negative control, the 116,400 frozen and
  22,400 complete-cycle and 11,640 dense-cycle row dimensions, 2,560 impulse controls, 384 selected
  48 kHz cross-checks, complementary and stereo counterexamples, and
  pitch/width matching records. This verifies the research artifacts, not
  any proposed plugin or perceptual acceptance.
- The two proposed policy patches both passed `git apply --check` against
  the unchanged current policies; they were not applied. Phase II and Phase
  III evidence manifests passed 69 and 52 checks respectively. `git diff
  --check` passed and no production source, tests, policy, build or CI path
  changed in this phase.
- `python3 scripts/check-docs.py --self-test` passed 700 cases and
  `python3 scripts/check-docs.py` reported 229 files clean. The script emitted
  existing invalid-escape `SyntaxWarning`s. `python3 scripts/check-citations.py
  --self-test` passed 485 cases and 1,158 integrity checks; `--check --base
  99c92de3795babfdca0af67d80b9a22343de35bb` retained 601 anchors.
- Candidate DSP/state tests, sanitizers, pluginval, audio-thread allocation
  checks, actual host/OS/automation/latency and CPU measurements have not
  been run for Phase IV because no new plugin was cleared for implementation
  under the required human-review boundary or built.
  Historical CI and builds establish nothing for those future candidates.

The [exact proposed policy additions](chorus-phase-iv/PROPOSED_POLICY_TEXT.md)
request two decisions: (1) accept or revise the bounded governance route;
(2) approve a named DSP scope and the ADR-0003 interpretation or a recorded
research-only deviation, with pre-install checks. No policy is amended and no
plugin candidate is built until those conditions are satisfied. After that,
perform the named experiments without repeatedly reapproving seeds already
inside the reviewed envelope. Production selection and acceptance remain
separate later decisions.
