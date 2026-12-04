# Owner-reviewed Chorus research design

**Status:** Owner-approved experimental scope only; implementation, engineering
validation and owner audition remain separate. The historical Phase IV proposal
with two filter states is preserved in `EXPERIMENT_DESIGN_PHASE_IV_HISTORY.txt`;
the owner expressly replaced that proposal with the single-state design below.
[Accepted ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
records the bounded research decision. It does not approve production use.

## Named configurations

All are derived from the immutable 8 ms reference
`4f1b15cd683561e8a76e58191abe8a46c080441e` with the same oscillator,
90° sine relationship, Rate mapping, smoothing and linear interpolation.

| Candidate | Centre | Excursion | Output |
|---|---:|---|---|
| REF8 | 8 ms | `1.0 + 5.0*Depth` ms | Existing conventional Chorus |
| SHORT4 | 4 ms | `0.3 + 1.7*Depth` ms | Existing conventional Chorus gain law |
| SIDE8-200 | 8 ms | `1.0 + 5.0*Depth` ms | Single-state Side high-pass |
| SIDE4-200 | 4 ms | `0.3 + 1.7*Depth` ms | Same Side high-pass as SIDE8 |

The 200 Hz cutoff and unity gain are research seeds. The changed SHORT4 Depth
and Side Amount semantics intentionally change sound of existing sessions; no
new parameter, state field, migration, plugin identity or latency is authorized.
The production Chorus remains 14 ms. Dimensional, Haas and Velvet are outside
scope. No dynamic-centre, waveform, LFO precision or interpolation fix is included.

## Single generated-Side filter

For conventional Chorus, at the existing Chorus working rate:

```text
dL = centre + excursion*sin(phase)
dR = centre + excursion*cos(phase)
midL = (readFrac(bufL, writeL, dL) + readFrac(bufR, writeR, dL))/2
midR = (readFrac(bufL, writeL, dR) + readFrac(bufR, writeR, dR))/2
generatedSide = (midL - midR)/2
filteredSide = singleFirstOrderHighpass200Hz(generatedSide)
effect = smoothedAmount * filteredSide
outL = inputL + effect
outR = inputR - effect
```

One causal high-pass state receives the generated Side; both channel
contributions use the **same computed effect sample**. No two independently
evolving filters are used. Input Side remains in the direct paths. Identical
algebra does not imply bit-exact Mid in finite precision; measure residuals,
especially on state transitions and non-finite input. Four interpolated reads
are needed versus two in conventional REF8; cost must be measured, including
the Amount-zero idle path.

## State and safety

- Keep delay history and phase advancing at Amount zero. The Side filter must
  stay warm or its re-entry must be otherwise explicitly demonstrated safe;
  the owner's authorized design permits extra zero-Amount work for Side only.
  When the existing exact parked/tiny-wet condition applies, return the input
  samples bit-exactly, including signed zeros, without altering REF8/SHORT4's
  zero-Amount fast path or Dimensional behavior.
- Prepare and reset the Side state deterministically, preserve snap-to-target
  behavior, and explicitly test algorithm switching and working-rate/OS
  transitions. Coefficients must be finite and stable at supported rates.
- Preserve existing non-finite self-healing and denormal handling. No new
  audio-thread allocation, locks, blocking or I/O. Keep the separate LFO
  precision and Mid-policy findings open.
- Before owner installation, each candidate must pass the owner's specified
  DSP/state, real-time allocation, numerical recovery, delay/read bounds,
  positive source-time, simultaneous automation, transitions, latency,
  unaffected-algorithm, sanitizers, pluginval and applicable platform gates.
  Record failures and unavailable checks; missing required checks block the
  artifact. Historical candidate CI is not a substitute.

## Known musical limitations

SHORT4 moves comb cancellation and reduces nominal excursion. The Side effect
cancels under ideal mono fold-down and can cancel existing stereo Side for a
constructed input. These limitations are approved *for research only*; they
do not waive engineering safety. The prior offline witness remains in
`mechanism-controls.json`. Compare perceived Chorus character, fusion,
stereo bass and mono alongside numerical proxies; no winner is selected.
