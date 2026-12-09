# ADR-0006 — Strict serial chain: Mono Maker post-Mix, Band Solo post-everything

**Status:** Accepted

## Context
Earlier versions placed Mono Maker *before* the widener and wove Band Solo into the Multiband
DSP. Both fought the Dry/Wet Mix, producing the 0.7.3–0.7.5 round of solo/low-cut bugs.

## Problem
Stages with feedback into routing decisions (solo-dependent paths, pre-widener low split) make
the Mix interaction ambiguous: "Solo leaks lows," "Mix=0 breaks Solo," low-cut under solo.

## Options
- **A. Keep solo/low-frequency special-casing inside the effect stages.** The bug source.
- **B. Rebuild as a strictly serial chain; make Mono Maker and Band Solo plain downstream
  stages.** Chosen (0.8.0).

## Decision
The chain is strictly serial: **Processing → Dry/Wet Mix → Mono Maker → Output → Band Solo
monitor**. Mono Maker collapses the lows of the **mixed** signal in place (post-Mix), so the low
end is mono at any Mix. Band Solo is a downstream, monitoring-only stage on the processed path:
it band-passes that signal and never changes an effect stage; with nothing soloed the processed
signal passes through. The later Bypass crossfade selects delay-aligned raw input when fully
engaged and blends raw with the processed monitor signal at intermediate values. Processing and
analysis continue during Bypass; output metering follows the crossfade. The effect engine is
**solo-agnostic** (always sums every band).

## Consequences
- The solo/low-cut bug class is structurally eliminated (no solo-dependent routing).
- Level Match measures the post-Mono-Maker output.
- See `DSP_GRAPH_REFERENCE.md` — Mono Maker post-Mix and Band Solo post-everything are hard
  reorder prohibitions.

## Related code
- `src/dsp/lr4_production/MultibandWidth.h:43-45` (solo-agnostic)

Evidence [Verified]:
- Source: `src/dsp/AnamorphEngine.cpp:2140` (`monoMaker.process`),
  `src/dsp/AnamorphEngine.cpp:2292` (`soloMonitor.process`),
  `src/dsp/AnamorphEngine.cpp:2358-2404`, `src/dsp/AnamorphEngine.cpp:2406-2415`
- Tests: testMonoMakerPostMix, testSoloMonitor, testLevelMatchAndSolo, testBypassExactEndpoints
- History [Partially Verified]: CHANGELOG.md [0.8.0]; commit 018dcdd
