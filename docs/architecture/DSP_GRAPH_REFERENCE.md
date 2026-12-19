# DSP_GRAPH_REFERENCE.md

The Multiband Enable stage's shared blend uses wider exceptional
arithmetic for overflowing finite operands. Its location, exact endpoints
and transition curve are unchanged under ADR-0009 HD-08.

Production LR4 retains its existing graph position and float recurrence.
ADR-0009 HD-07 records the diagnostic exceptional retry and lane-local
recovery. HD-37 governs production deferral.

Node dependency topology of the serial DSP chain. Purpose: prevent unsafe reordering. A
node may only be moved if **Can Reorder? = Yes** and the move preserves every invariant in
`SIGNAL_FLOW.md`. Any "No" reorder requires an ADR + Architecture Review.

Evidence [Verified]: src/dsp/AnamorphEngine.cpp:1615-2740 (`process`).

The selected LRV2-G50 Chorus remains in the same engine node and oversampling
region, with its internal centered wet operation. [ADR-0079](design-decisions/ADR-0079-reference-inspired-chorus-research.md)
records the historical research authorization; the owner separately approved
the bounded production placement and compatibility decision in
[ADR-0080](design-decisions/ADR-0080-chorus-production-compatibility-proposal.md).
The production branch remains unmerged and requires final validation.
The branch-specific signal is recorded in
[DSP Algorithms](DSP_ALGORITHMS.md#chorusengine--srcdspchorusenginehcpp).

## Topology table

| # | Node | Input depends on | Output feeds | Can Reorder? | Rationale / ADR |
|---|---|---|---|---|---|
| 0 | Input level tap | raw input | meters | No | Must tap the *raw* plugin input (pre-conditioning). :775 |
| 0b | Bypass dry capture | raw input | Bypass crossfade (7) | No | Captures RAW input before conditioning; each raw-delay read substitutes zero only for non-finite samples (ADR-0009 / Test 59 extension). `AnamorphEngine::process`, `bypassDryScratch` |
| 1 | Input conditioning | raw input | effect engine, dry, Level-Match ref | No | Defines the conditioned signal everything downstream uses. :849 |
| 1b | M/S Solo | conditioned input | effect engine | No | Must isolate Mid/Side *before* the widener (else widening fights solo). :854-857 |
| 2a | Drive + Chorus/Dimensional (in OS) | conditioned input | linear algorithm | Partial | Drive must precede the linear algorithm; OS wrap must enclose only nonlinear/mod. :868-883 |
| 2b | Haas / Velvet (linear) | post-Drive | global Width | Partial | One algorithm active at a time; runs at base rate, outside OS. :885-887 |
| 2c | Global Width (MS) | post-algorithm | Multiband | No | Width is MS side-gain on the full band before band-splitting. :889-903 |
| 2d | Multiband Width | post-Width + dry (for A(dry)) | Mix | No | Produces Wet and phase-matched A(dry) while Multiband runs. When Mix is settled at full Wet, Match is off and neither an Enable, Bypass nor Match transition disqualifies the shortcut, H4 selects exact Wet and measures latency-aligned clean Dry while both Dry histories advance. ADR-0074 bounds fallback to the affected Dry lane. |
| 3 | Dry/Wet Mix | dry (delay+phase aligned) + wet | Mono Maker | No | Selects valid latency-aligned clean Dry at exact Mix zero. The preceding Wet boundary observes invalid samples and consumed Multiband ladder state independently (`src/dsp/AnamorphEngine.cpp:2261-2282`). At positive Mix, the Mix kernel emits zero for the entire sample if Wet remains invalid and Dry is finite (`src/dsp/AnamorphEngine.cpp:2299-2310`). Uncontained invalid output still reaches the final self-heal. See ADR-0075. |
| 4 | Mono Maker | mixed signal | Output stage | No | Post-Mix so lows are mono at any Mix amount (`src/dsp/AnamorphEngine.cpp:2408-2412`). Both source profiles bound a retained cutoff at the new rate before processing (ADR-0009). |
| 5 | Output stage (Gain/Match/Balance + duck) | post-Mono-Maker | Band Solo | No | Level Match measures here; gain/balance are final trims. :1110-1253 |
| 6 | Band Solo monitor | produced output | NaN heal / Bypass | No | POST-EVERYTHING audition; mask 0 = identity. :1254 |
| 6b | NaN/Inf self-heal | produced output | Bypass | No | Scrubs non-finite processed samples, resets wet/aligned state, retains finite conditioned history after scrubbing invalid slots, and retains validated raw bypass scratch/history (ADR-0009 / N2-04 / D-02). `AnamorphEngine::process`, `nonFinite` (SIGNAL_FLOW :2275-2327) |
| 7 | Bypass crossfade | produced output + raw dry (0b) | meters | No | Exact endpoints preserve raw/processed bits; valid interior float results remain unchanged and only overflow is recomputed in double (Test 76 / R-01). `AnamorphEngine::process`, `bypassBlend` |
| 8 | Metering tap | final output | GUI | No | Taps the monitored (post-everything) output. `scope.pushBlock` at :2383 |

"Partial" = limited internal freedom (e.g. Drive before the algorithm; which oversampler
factor) but the stage's position in the chain is fixed.

## Hard reorder prohibitions (regression-defining)

- **Mono Maker must stay post-Mix.** Pre-Mix Mono Maker was the 0.7.3–0.7.5 solo/low-cut bug
  class; 0.8.0 rebuilt the chain to fix it. (Partially Verified: CHANGELOG.md [0.8.0]; commit
  `018dcdd` "rebuild the signal flow as a strict serial chain".)
- **Band Solo must stay post-everything and monitoring-only.** Weaving solo into the
  Multiband DSP caused the same bug class. (Partially Verified: CHANGELOG.md [0.8.0]; commit `018dcdd`.)
- **Oversampling must wrap only Drive + Chorus/Dimensional.** Wrapping linear stages adds needless CPU
  and changes their sound. (Verified: src/dsp/AnamorphEngine.cpp, `osActiveFor`.) It no longer
  changes the reported PDC either way: since ADR-0034 that number follows the selected FACTOR, and
  where the wrap is skipped a 2-channel integer ring (`osCompDelayBuffer`) occupies the wrap's own
  place in the graph and supplies its group delay. The ring is not a processing node — it performs
  no arithmetic — but it IS a graph element, and moving it out of the wrap's position would
  mis-align the five `-lat` ring reads downstream. Since ADR-0035 it is written on EVERY block,
  whichever path is audible, and read back only when the base-rate path is: a cold or cleared ring
  hands back zeros at the handover, which is what used to reach the wideners' delay lines.
- **The two paths are crossfaded, not swapped** (ADR-0035). `osBlend` mixes them over 12 ms; both
  carry the same latency (ADR-0034), so they are sample-aligned and mixing them is well-defined.
  During a crossfade both run, and the wrapped one takes an `envStride` equal to the factor so the
  drive envelope advances at the same wall-clock rate on both sides; Drive blend 1
  selects the saturation result when both operands are finite in each path. The mod algorithms run only on
  the wrapped side, there being one `ChorusEngine`. The blend is a mechanism for a LIVE flip of
  `osActiveFor`; a duck bottom that changed the FACTOR lands it on the state it adopts instead,
  because a factor change moves the latency and the two paths are then not aligned. `Off` has no
  wrapped path at all, so the mix takes its existence from `currentOversampler()` rather than from
  the blend's weight — the blend can never reference a buffer that was not computed.
- **Global Width before Multiband.** Width is a full-band MS side-gain; the Multiband then
  splits and applies per-band width. (Verified: :889-905.)

## Shared crossover sub-bank

`MonoMaker`, `MultibandWidth`, and `SoloMonitor` all use the local flat-state `LR4Xover`
(src/dsp/lr4_production/LR4Xover.h:81-103, 119-130, Wave 2 / H6, bit-identical split arithmetic to the
`juce::dsp::LinkwitzRileyFilter` it replaced, LP/HP dual output). Cutoff-change smoothing
differs by stage (0.8.10): `MonoMaker` keeps the per-sample multiplicative glide
(`glideCoeff = exp2(8/sr)`, ~8 oct/s); `MultibandWidth` and `SoloMonitor` run a **slew-limited
smoother** — per sample each cutoff moves by its ~20 ms one-pole demand, clamped to the
frequency-proportional cap `R(f) = 4·max(1, f/300) oct/s` — a swept LR4 shifts every frequency
by `0.312·R` Hz, so the shift stays ~0.42 % of the crossing (~7 cents) above 300 Hz and
≤ 1.25 Hz below while normal drags track 1:1 (the controlled-FM-over-latency product trade,
ADR-0015 final + slow-drag fix) — plus a single ~12 ms
crossfade to a state-copied second bank for **discrete target steps** (> 1.5 oct between
consecutive blocks), so automation snaps land instantly (ADR-0015, CHANGELOG [0.8.10],
Test 29).
`MultibandWidth` and `SoloMonitor` share the identical
Nyquist-safe clamp `[20, max(1000, 0.45·sr)]` + 1.1× top-down ordering.

Evidence [Verified]: src/dsp/lr4_production/MonoMaker.h:43; MultibandWidth.cpp (fade trigger +
`setBankCutoffs`); SoloMonitor.cpp (same pattern).

N2-02 changes target adoption inside the existing control layer, not this graph: ordinary ducks retain live Bypass/Multiband Enable crossfades; forced bulk swaps retain whole-destination deferral. Tests 77/159.

Multiband Enable endpoint correction N2-03 selects exact stage endpoints on each
sample for both wet and A(dry); the graph and H4 gate remain unchanged.
[Test 23 extension evidence](../../worklogs/MULTIBAND_ENDPOINTS_0.10.2.md).

### Production and diagnostic recovery routing

Shipping targets select `src/dsp/lr4_production/`. Mix-zero recovery there
uses selective Wet repair and the existing production crossover arithmetic.
The diagnostic test profile selects the root crossover owners. A diagnostic
leaf can report lost history before a later state audit could observe it.
Multiband Wet and pre-Measure Mono Maker propagate that loss to the Measure
owner. A valid `widerRecovered` continuation leaves the observation eligible.
The Solo Monitor owner repairs downstream loss. A valid earlier Measure
tap remains valid unless the Measure inputs or result themselves are invalid.
Both profiles commit authority for a newly staged Apply visit after final
outer-buffer disposition. Later Match updates for an already committed visit
continue to publish their gain and recovery status for that visit. Recursive
Dry loss stays with H4 and leaves independently valid Wet and Match state
eligible. HD-15 and HD-37 still gate diagnostic arithmetic
activation in production.
