# Chorus Phase III — dynamic delay and bass-preservation investigation

**Status:** Research and concrete human-review packet; no new plugin candidate
implemented. Owner phase-only listening recorded; final Level 5 acceptance,
production selection, audible compatibility and Architecture Review remain
pending. Dates and generated artifacts here are UTC, 2026-12-02.

## Decision needed and scope

The owner requests DYN90, LF90, COMB90 and COMB180 nonshipping plugin auditions,
using the existing 8 ms, 90° candidate as the reference. The controls below
provide a reviewable proposal and reproducible evidence, but do **not** satisfy
the request for those actual-plugin builds. A human must review the new
difference-filter DSP node and determine a policy-compliant experimental path
for the changed Depth/automation semantics. See the
[specific design, gate citations and review questions](chorus-phase-iii/ARCHITECTURE_REVIEW_PACKET.md).
The original production Chorus is still 14 ms; no product source, DSP tests,
plugin identity, parameter registry, state format, policy, or CI was modified
for this phase. No winner is selected.

The [Architecture Review Gate](../docs/policies/ARCHITECTURE_REVIEW_GATE.md)
defines “adding/removing/reordering a DSP node” as a gated DSP Graph change
and says detecting one is an AI Agent Hard Stop. A difference high-pass adds
a signal-processing node inside Chorus. The graph reference groups Chorus at
the top level and does not separately classify its internal operations, so
whether that internal node falls under the gate needs human determination; this
investigation treats it as gated pending that determination. The
[AI Agent Policy](../docs/policies/AI_AGENT_POLICY.md) requires a stop and human
review; neither policy states an experimental exception. DYN90 changes
Depth-zero behavior and automation playback, while the
[Compatibility Policy](../docs/policies/COMPATIBILITY_POLICY.md) requires its
stated ADR, session-preserving plan, checklist, and human-review conditions for
parameter-semantic and automation changes. No compatibility exception or
migration has been authorized. The exact application to an isolated,
nonshipping build is a question for the reviewer, not an assumed exemption.
Accepted ADR-0003's placement of linear stages is a separate placement question.

## Baselines and preservation

- Shared investigation HEAD `99c92de3795babfdca0af67d80b9a22343de35bb`;
  original product baseline `07169286357dee133e6e313cc4af9278047341fd`.
- Existing 9 ms draft [PR #251](https://github.com/skyRolly/Anamorph/pull/251),
  `7a7780110d6277b1aee24b7105ce6a81ca4d215b`; 8 ms draft
  [PR #252](https://github.com/skyRolly/Anamorph/pull/252),
  `4f1b15cd683561e8a76e58191abe8a46c080441e`. Both remained open drafts with
  auto-merge disabled at the recorded check. Neither was altered or accepted.
- Phase II's actual 8 ms Linux VST3 module SHA-256 is
  `e0452b7571a84cfc154d035a43f14f7a578ca51aa9d8a3ccbe69e938ecbccdcc`.
  The unmodified 14/9/8 host binaries and Phase II phase-only builds are
  separately fingerprinted in [Phase II provenance](chorus-phase-ii/host-bass-provenance.json).
  The earlier Mac 8 ms artifact is an existing **control**, not a Phase III
  plugin candidate. Its prior exact-head evidence is not repurposed as a pass
  for any proposed new candidate.
- The [original investigation](CHORUS_TEMPORAL_FUSION_INVESTIGATION.md),
  [Phase II record](CHORUS_PHASE_II_INVESTIGATION.md), external reference recordings,
  literature and hashed Phase II raw measurements are preserved. Phase II
  first-order external-filter and dynamic models were never plugin changes.
  Phase II documented the review observations about matched Level Match
  stimuli and valid delay-ring headroom; neither is newly labeled a defect.

## Owner phase-only blind results

The original [blind key](chorus-phase-ii/phase-plugin-blind-key.csv) has
SHA-256 `6b3bb139552eca96f35b8f05a8b6081b7ec9c5388846e4ff66ce6addf5ebbd2e`.
[Decoder](chorus-phase-iii/decode_owner_phase.py),
[decoded rows](chorus-phase-iii/owner-phase-blind-decoded.csv), and
[summary](chorus-phase-iii/owner-phase-blind-summary.json) independently map
the owner's responses. One listener and twelve trials do not establish a
population preference. “Or equal” is not counted as a definitive win.

| Trial | Material | Owner response | Decoded preference |
|---:|---|---|---|
| 01 | Percussion | B | 90° |
| 02 | Percussion | B | 180° |
| 03 | Keys/pluck | A | 45° |
| 04 | Keys/pluck | Both or B | 90° or equal |
| 05 | Voice-like | A | 45° |
| 06 | Voice-like | A | 180° |
| 07 | Stereo pad | B | 90° |
| 08 | Stereo pad | A | 90° |
| 09 | Stereo ensemble | Both or A | 90° or equal |
| 10 | Stereo ensemble | B | 90° |
| 11 | Bass transients | A | 90° |
| 12 | Bass transients | A | 180° |

Against 90°, 45° has two clear preferences, 90° three and one 90°-or-equal;
180° has three clear preferences, 90° two and one 90°-or-equal. There was no
direct 45°/180° comparison. These are owner listening observations, separate
from final Level 5 acceptance. The 8 ms/90° sine remains the working control;
neither alternative phase is adopted.

## Experiments and reproducibility

[Evidence directory and commands](chorus-phase-iii/README.md) contain the
sources, raw CSV/NPZ, blind key, generated WAV archives, fingerprints and
verification script. `compile_probe.sh` builds standalone C++23 probes with
g++ 14.2.0, `-O3 -ffp-contract=off -fno-fast-math`; no JUCE, plugin binary or
product graph is modified. The existing VST3 references are hosted by
Pedalboard 0.9.22 at 48 kHz, block 128, OS Off for the bass sweep: one second
warmup and four seconds/two 0.5 Hz cycles. The ideal-delay filter sweep uses
the same rate and duration, mono duplicated and independently phased stereo
input, 17 frequencies from 20–300 Hz, plus staged Amount/Depth endpoints.
Columns retain L/R, stereo power, Mid/mono, Side, correlation, modulation
envelopes and fundamental/sideband estimates. These are not a substitute for
musical listening or all-host coverage.

The actual full-wet 8 ms VST3 plus **external offline** difference filter is a
hybrid measurement. It is neither an internal plugin filter nor an
implementation of internal parameter smoothing or state handling. A timing
model reproduces the existing block-seeded float oscillator rather than
silently correcting the independently tracked high-working-rate clock defect.
For percussion, its reference error against the actual hosted 8 ms signal is
−82.6 dB relative to signal RMS; the retained double-clock negative control was
−8.6 dB. This evidence checks one output comparison, not bit identity or
general correctness of proposed candidate models.

## Low-frequency measurements

At Amount 50%, Depth 50%, Rate 0.5 Hz, mono sine, 48 kHz / OS Off, two cycles:

| Path at 60 Hz | Mean stereo power | Mono RMS | Side/Mid |
|---|---:|---:|---:|
| Actual hosted 14 ms | −1.78 dB | −2.40 dB | −8.20 dB |
| Actual hosted 9 ms | −6.89 dB | −9.31 dB | −1.28 dB |
| Actual hosted 8 ms / 90° | −7.04 dB | −9.58 dB | −1.01 dB |
| Actual 8 ms wet + offline first-order difference HP 100 Hz | −0.85 dB | −0.98 dB | −15.38 dB |

The input-referenced dB figures compare steady RMS/power, not peaks or
perceived bass loudness. At this single note the hybrid improves bass level
but removes much effect-generated low-frequency Side. With a separate stereo
input the processing retains the original low-frequency Side path in the
limit, yet changes its phase and gain: at 30 Hz the measured hybrid Side was
about +0.82 dB relative to the input Side. Preservation must be evaluated for
existing stereo content, not by forcing mono.

At 60 Hz the ideal models predict DYN90 −5.60 dB stereo/−6.83 dB mono,
COMB90 +0.20/+0.13 and COMB180 +0.20/+0.07. These are not actual-plugin
results. The same default COMB90 model is about −5.36 dB mono at 200 Hz:
moving or lessening one cancellation does not remove comb interaction.
Across the sampled default 17-tone grid, the 100 Hz first-order LF model's
mono range is approximately −4.49 to +0.81 dB. First-order 80/100/120 Hz are
useful review seeds, not selected values. A 200 Hz cutoff more strongly reduces
new low-frequency Side, and a second-order 100 Hz model boosts 60 Hz by about
1.55 dB while having greater group delay near cutoff (~2.25 ms rather than
~0.80 ms for the first-order control). Filter order is not a quality ranking.

The full-Amount endpoint materially challenges the 100 Hz control: at
Amount 100%, Depth 0%, 100 Hz, the unchanged hosted full-wet 8 ms signal has
approximately 0 dB stereo power; the same actual wet capture followed by the
external HP-difference reconstruction has **−8.52 dB** stereo power and
−10.29 dB mono. At 150 Hz the same hybrid is **+2.29 dB** stereo. This is a
hybrid result, not a product regression or an internal-filter measurement.
The [endpoint CSV](chorus-phase-iii/host-filter-endpoints.csv) includes other
Amount, Depth, source and note controls; the
[diagnostic WAVs](chorus-phase-iii/PhaseIII-Full-Amount-Bass-Diagnostic.zip)
retain unmodified and hybrid outputs. A filter must satisfy a wider response
and endpoint review rather than optimize a single −2 dB / 60 Hz indicator.

## Dynamic mapping, timing and automation

The proposed research mapping `excursion = 6 ms × Depth`,
`centre = 3 ms + excursion` gives minimum 3 ms and maxima 3, 6, 9, 12 and
15 ms at Depth 0, 25, 50, 75 and 100%. Depth zero becomes stationary, unlike
the existing ±1 ms residual modulation. That is an audible semantic change,
not a neutral optimization. Existing Amount-zero remains a separate identity
contract. The prior Phase II min3/max6 offline model yielded about 3 ms median
spread under its conditions. With the Phase III float-clock reference and 16
sampled LFO phases at default engaged settings:

| Offline model | Median impulse energy spread | Mean energy after 4 ms |
|---|---:|---:|
| 8 ms / 90° control | 4.149 ms | 40.98% |
| DYN90 | 3.239 ms | 28.67% |
| LF90, HP100 | 4.138 ms | 40.30% |
| COMB90, HP100 | 3.227 ms | 28.18% |
| COMB180, HP100 | 3.121 ms | 28.08% |

Actual 8 ms Phase II median was about 4.149 ms, under the documented impulse
conditions. Updated 2/4/6/8/12 ms windows and direct/wet arrival and left/right
peak differences are in [raw rows](chorus-phase-iii/impulse-models.csv).
The model's spread reduction is a temporal proxy, not proof that attacks fuse,
that width is maintained, or that an actual plugin behaves identically.

For total delay `d[n]`, constrain its change to ±`s` samples per sample;
then `source_step = 1 − (d[n] − d[n−1]) >= 1 − s` for finite valid state.
The model explicitly includes changing centre, excursion and LFO together.
Across 960 sample-rate, OS-factor, block-size, LFO-phase, upward/downward and
simultaneous automation controls, tested caps 0.04 and 0.2 caused no reverse
steps; the unbounded negative control produced 85 reversed steps. A separate
variable-clock mathematical control also preserved its bound, but did not
implement actual resampling, crossfades or host latency.

The bound is not sufficient musical proof. At 5 Hz / full Depth, the stricter
0.04 cap tracked a target 3–15 ms trajectory only down to about 7.32 ms and
had 8.27 ms maximum tracking error. A 0.2 cap followed this steady target but
allowed roughly −386/+316 cents under the tested automation. Independent
channel clipping can also skew phase and introduce derivative corners. These
are experimental bounds, not accepted product values, nor does the model
exercise every automation path or verify real-time safety.

## Filter state, reset, and signal placement

An ideal first-order difference filter with identical state is linearly
equivalent to subtracting separately filtered dry and wet signals to within
3.11e−15 in the numerical control. Unequal histories, practical crossovers and
transition gain mean that identity does not guarantee a flat summed response.
Using an actual 8 ms full-wet capture, external `dry + Amount × HP(wet−dry)`
and `dry + HP(Amount × (wet−dry))` differ during Amount automation: first
100 ms RMS difference 0.00245, peak 0.01054 relative to full scale. A
warm-versus-cold state control differed by RMS 0.00098, peak 0.00753 over its
first 100 ms. These are model witnesses, not recorded Anamorph automation
defects. The current zero-Amount fast path preserves delay history but skips
wet reads; keeping a prospective filter warm may require extra work at zero.
Prepare, reset, snap, switch, NaN/Inf, denormals and re-engagement need actual
candidate tests. A generic NaN-poisoned IIR witness motivates finite-state
design without asserting a current product failure.

The prospective filter's relationship to the oversampling wrap and accepted
ADR-0003 is unresolved. Running a linear difference filter within the Chorus
working rate and placing one outside the wrap have different ownership,
reconstruction and transition consequences. No dry compensation, fixed
latency, graph relocation, policy reinterpretation or new public parameter is
authorized by these experiments. The existing Mid-preservation policy/code
discrepancy and oscillator precision finding remain separately tracked.

## Shortlist and trade-offs for review

| Control or proposal | What is established | Main unresolved issue | Suggested role |
|---|---|---|---|
| 8 ms / 90° actual | Existing plugin baseline; owner prefers 8 ms slightly over 9 ms but hears duplication and bass loss | Not accepted, existing audible compatibility unresolved | Fixed control |
| DYN90 offline | Shorter modeled spread at default | Depth-zero meaning and delay-slew/pitch trade-off | Isolated timing candidate after review |
| LF90 offline/hybrid | 60 Hz recovers at one setting | Severe full-Amount 100 Hz dip, transition boost, width/state | Isolated filter research; no chosen cutoff |
| COMB90 offline | Both selected proxies improve at one setting | Simultaneous changes, other-note loss and same automation/state issues | Combined comparison after controls are viable |
| COMB180 offline | Comparable default proxies; differs from COMB90 only in modeled phase | No owner preference established in this architecture | Controlled phase comparison, not default |

Do not compare these solely by mono level, Side/Mid, broad loudness, spectral
flatness, or one impulse statistic. Actual-plugin candidates should be screened
against the entire bass sweep, existing stereo bass, sub-bass, direct attacks,
modulation/pitch, mono fold-down, transitions, CPU and memory; only then can
the owner assess fusion, chorus character, width and flanger-like coloration.
The isolated model currently gives no evidence that any proposal meets all
objectives. Evaluate 80/100/120 Hz first-order seeds, alternatives and endpoint
behavior before choosing a filter for COMB. No automatic winner is recommended.

## Listening packages and limitations

The [evidence README](chorus-phase-iii/README.md#audition-proxies) links
labeled identical-setting, K-weighted-level-matched and width-matched proxy
archives covering percussion, keys/plucks, piano-like and voice-like signals,
stereo pads/ensemble, bass transients, sustained sub-bass and kick+bass.
The 14/9/8 ms files are hosted existing plugins; LF is actual full-wet 8 ms
plus external offline filtering; dynamic and combined files are offline
models. All are synthetic, legally generated test signals. Randomized blind
proxy pairs have a separate key. Width-matching failed for 10 of 36 candidate
cases within Amount 0–100%, including bass; unmatched candidates and their
reference remain in the package and are marked. Numerical width or K-weighted
level match is not a guarantee of perceived equality. These are review aids,
not the owner-requested actual-plugin DAW package and not Level 5 acceptance.

No new Mac AU/VST3, Windows, or Linux candidate exists; the gate, not a
successful or failed platform build, stops that work. After review, build
same-toolchain variants without changing internal plugin identity; document
checksums, sequential installation and isolated scanning, restore the prior
plugin, and audition disposable session copies. Do not publish a release.

## Evidence confidence, test status and follow-up

- **Verified within the cited experiment:** the key decoding, existing
  source/policy text, bounded finite-state model controls, host-reference
  captures and external-filter calculations, subject to their stated input,
  platform and methodology. The code and reproducible data are retained.
- **Partially Verified:** implications for practical musical utility, full
  trajectory behavior, real-source stereo preservation and host independence;
  controlled models and one Linux host support hypotheses, not broad proof.
- **Unverified:** new plugin implementations, their sonic quality, actual
  automation and reset behavior, OS transitions, latency, RT allocation and
  thread safety, NaN/Inf/denormal recovery, CPU/memory, compatibility with
  sessions/presets/A-B state, and unchanged Haas, Velvet and four Dimensional
  modes in hypothetical new builds. CI of #251/#252 cannot establish any of
  these for future variants. Level 5 and production selection remain pending.

Research checks run in this worktree on 2026-12-02 UTC:

- `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python3 worklogs/chorus-phase-iii/verify_phase3.py`
  passed the key and 960-case bounds, their negative controls, hybrid endpoint,
  17-frequency host/model comparison (largest checked difference 0.007928 dB),
  all six archive CRCs, blind-key content, 0.02 dB K-level matching and
  retention of matched and unmatched width examples. This is a research
  verifier, not a product test or a perceptual acceptance criterion.
- `python3 scripts/check-docs.py --self-test` passed 700 fixtures, and
  `python3 scripts/check-docs.py` found 224 files clean. The runner emitted
  existing Python invalid-escape `SyntaxWarning`s in that script.
- `python3 scripts/check-citations.py --self-test` passed 485 cases and 1,158
  integrity checks; `python3 scripts/check-citations.py --check --base
  99c92de3795babfdca0af67d80b9a22343de35bb` retained 601 source anchors.
  Its existing historical `DELIBERATE_REAIMS` notes were not changed.
- `sha256sum -c SHA256SUMS.txt` in the Phase II evidence directory passed
  all 69 retained checks; the Phase III manifest checks 52 items including
  this worklog. `git diff --check` passed. Existing 8 ms and 9 ms
  worktrees were clean at the check and both PRs were open drafts with
  `autoMergeRequest: null`.
- No new candidate exists to run the product DSP/state, sanitizer,
  pluginval, allocation, native-host or CPU gates against. Historical runs
  remain evidence only for their exact builds. Those gates are pending for
  any later implementation.

After an authorized, policy-compliant experimental route exists, verify each
variant separately: Amount-zero identity *and* warm history, global Mix-zero,
default transparency, state/parameter identity, latency and OS ownership,
prepare/reset/snap/switching, simultaneous Depth/Rate/Amount automation at
multiple rates/blocks/phases, finite/denormal handling, and no audio-thread
allocations or blocking. Compare same-toolchain output for Haas, Velvet and all
Dimensional modes. Run repository-required DSP/state tests, sanitizers,
pluginval and platform checks; report skips honestly. The earlier provisional
−2 dB 60 Hz detector remains only a research indicator; no new arbitrary
acceptance threshold or final sound-quality claim is established here.

**Owner/reviewer decisions:** review the concrete DSP-node proposal and
oversampling placement; identify a compliant nonshipping route for altered
Depth and automation semantics without silently waiving compatibility;
specify acceptable slew/pitch/endpoint behavior before real plugin work; then
authorize the next experiments. Production compatibility, final selection,
full validation and owner Level 5 listening are distinct later decisions.
