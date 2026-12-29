# SIGNAL_FLOW.md

The absolute processing order inside `AnamorphEngine::process` and the invariants that
order guarantees. Reorder constraints are formalised in `DSP_GRAPH_REFERENCE.md`; the
order itself is a binding invariant (`docs/policies/DSP_POLICY.md`).

The owner-approved conventional Chorus performs its centered wet reconstruction
inside the existing Chorus oversampling region under ADR-0080. This does not
move the surrounding nodes or alter oversampling ownership or latency.

Evidence [Verified] for the entire chain:
- Source: src/dsp/AnamorphEngine.cpp:1615-2740 (`process`)
- Source: src/dsp/AnamorphEngine.h:25-44 (chain header comment)
- Tests: tests/dsp_tests.cpp :: testMonoMakerPostMix, testSoloMonitor, testMultibandMonoCompat,
  testLevelMatchAndSolo, testNoClicksAcrossTransitions

## Block-level order

```
Raw stereo input (mono upmixed to stereo by the wrapper)
  │
  0. Input level tap                          levels.input.process
  │
  0b. True-bypass dry capture (RAW input,     bypassDelayBuffer
      delay-aligned to wet latency)
  │
  1. Input conditioning                        applyInputConditioning
       channel kill / Swap / Balance / polarity / (M/S decode if msMode) / Mono
  │
  1b. M/S Solo (isolate Mid or Side)
  │
  -- capture the conditioned input ONCE (dryScratch): the dry source for the
     dry/wet Mix, and the same buffer the silence-edge scan reads
  │
  2. Effect engine
       2a. Oversampled nonlinear region:        Drive (tanh) -> Chorus/Dimensional
           (only Drive>0 or mod algorithm engages OS; else base rate)
       2b. Linear algorithm at base rate:       Haas OR Velvet
       2c. Global Width (MS-domain)             applyWidth
       2d. Multiband Width (1-4 bands)          multiband.processBlock
           (click-free mbEnableBlend output crossfade; bank kept warm)
       2e. Wet validity check and selective recovery
  │
  3. Dry/Wet Mix (delay-compensated,
     phase-matched A(dry))
  │
  4. Mono Maker (post-Mix, in place)           monoMaker.process
  │
  5. Output stage
       Level Match measure (post-Mono-Maker) -> Output Gain / Auto Gain / Output Balance
       + click-free switch duck (raised cosine)
  │
  6. Band Solo monitor (POST-EVERYTHING)       soloMonitor.process
       band-passes the produced output to the soloed band(s); monitoring only
  │
  6b. NaN/Inf self-heal (per-sample)
  │
  7. Bypass crossfade (processed <-> raw)      bypassBlend
  │
  8. Metering tap (scope + correlation + out)
```

Every line number above lives **here instead of in the diagram**, once, path-qualified — so the
citation gate can see it and `--fix` can maintain it. The diagram carries the order and the symbol,
which is what it is for and what does not rot.

| Stage | Source |
|---|---|
| 0 · Input level tap | src/dsp/AnamorphEngine.cpp:1851 (`levels.input.process`) |
| 0b · True-bypass dry capture | src/dsp/AnamorphEngine.cpp:1853-1930 (`bypassDelayBuffer`) |
| 1 · Input conditioning | src/dsp/AnamorphEngine.cpp:1933 (`applyInputConditioning`) |
| 1b · M/S Solo | src/dsp/AnamorphEngine.cpp:1938-1941 |
| — conditioned-input capture | src/dsp/AnamorphEngine.cpp:1949-1950 (`dryScratch`) |
| 2a · Oversampled nonlinear region | src/dsp/AnamorphEngine.cpp:1952-2118 |
| 2b · Linear algorithm at base rate | src/dsp/AnamorphEngine.cpp:2120-2122 |
| 2c · Global Width (MS-domain) | src/dsp/AnamorphEngine.cpp:2124-2138 (`applyWidth`) |
| 2d · Multiband Width | src/dsp/AnamorphEngine.cpp:2153-2206 (`multiband.processBlock`) |
| 2e - Wet validity observation | src/dsp/AnamorphEngine.cpp:2261-2282 (Wet samples and consumed Multiband ladder state before Mix) |
| 3 - Dry/Wet Mix | src/dsp/AnamorphEngine.cpp:2284-2406 (`dryAlignDelayBuffer`) |
| 4 - Mono Maker (post-Mix) | src/dsp/AnamorphEngine.cpp:2412 (`monoMaker.process`) |
| 5 - Output stage | src/dsp/AnamorphEngine.cpp:2415-2581 |
| 6 - Band Solo monitor | src/dsp/AnamorphEngine.cpp:2601 (`soloMonitor.process`) |
| 6b - NaN/Inf self-heal | src/dsp/AnamorphEngine.cpp:2603-2680 |
| 7 - Bypass crossfade | src/dsp/AnamorphEngine.cpp:2682-2728 (`bypassBlend`) |
| 8 - Metering tap | src/dsp/AnamorphEngine.cpp:2730-2739 (`scope.pushBlock`) |
## Invariants (must hold; each is testable)

| Invariant | Where enforced | Test |
|---|---|---|
| **Mono Maker runs POST-Mix**, on the mixed signal, in place. | src/dsp/AnamorphEngine.cpp:2412 (`monoMaker.process`) | testMonoMakerPostMix |
| **Band Solo is the very last audio stage and is monitoring-only** -- it never changes any effect stage; `mask==0` -> bit-exact true output. | src/dsp/AnamorphEngine.cpp:2601 (`soloMonitor.process`); src/dsp/lr4_production/SoloMonitor.h:12-16, 33 | testSoloMonitor, testSoloNoGhostInSilence |
| **Effect engine is solo-agnostic** — the Multiband always sums every band; solo is a downstream monitor. | src/dsp/lr4_production/MultibandWidth.h:43-45 | testSoloMonitor (energy-transparent) |
| **Dry path is delay-compensated** to the wet (oversampling) latency. | src/dsp/AnamorphEngine.cpp:2325-2406 (`dryDelayWrite`), getLatencySamples | testBypassNullAndLatency |
| **Dry path requires phase-matched reconstruction** through the same crossovers as Wet for partial Mix. The H4 shortcut retains the warm bank while selecting exact Wet and the clean measurement reference under its settled full-Mix, Match-off and transition conditions. | src/dsp/AnamorphEngine.cpp:2140-2259, 2284-2406 (`dryAlignScratch`); ADR-0074 | `testDryAlignGateRecomb`, `h4_warm_dry_tests::test` |
| **At Mix = 0 the blend returns the valid, delay-aligned clean dry sample exactly** (ADR-0005). Input conditioning precedes this point. Mono Maker and output processing follow it. The clean-to-aligned crossfade spans the first 5% of Mix. | src/dsp/AnamorphEngine.cpp:2311, 2345-2365 (`kAlignMix`) | testPrepareSettlesSmoothers / testMonoMakerPostMix |
| **Oversampling wraps only Drive + Chorus/Dimensional**; linear stages stay outside; OS off ⇒ 0 latency. | src/dsp/AnamorphEngine.cpp (`osActiveFor`, the wrap and its `else` arm) | testBypassNullAndLatency |
| **Engaging / disengaging the oversampling wrap is a CROSSFADE, not a ducked switch** (ADR-0035). `osBlend` (12 ms) mixes the base-rate and the wrapped path, which is only possible because ADR-0034 gave them the same latency and so made them sample-aligned. A duck cannot mask this swap: the duck's gain is applied at the output stage, downstream of Haas (12–35 ms) and Velvet (~21 ms), so the handover's discontinuity entered their delay lines at full level and re-emerged after the fade. An oversampling **factor** change still ducks — that one moves the latency, so the paths are not aligned and must not be mixed; that duck therefore **settles** the blend on the state it adopts rather than carrying it across, and the mix reads its wrapped path from the live oversampler pointer, so it can never weight a path that does not exist. | src/dsp/AnamorphEngine.cpp (`osBlend`, the two paths and their mix) | testDriveCrossingIsSeamlessWithOversampling, testOversamplingOffHandoffKeepsProcessing |
| **Reported latency follows the SELECTED FACTOR, not the wrap's engagement** (ADR-0034). Where the wrap is skipped for want of nonlinear work, a 2-channel integer ring stands in for its group delay **in the wrap's own place in the chain**, so the five `-lat` ring reads below measure from an unchanged point and no parameter can move the host's PDC. | src/dsp/AnamorphEngine.cpp (`osCompDelayBuffer`, `osLatencyFor`) | testOversamplingLatencyIsFactorOnly |
| **Bypass is a click-free crossfade to the delay-aligned RAW input**, not a mute; exact endpoints preserve finite raw/processed float bits, non-finite raw-delay reads become zero before either scratch consumer, wet self-heal retains that validated raw scratch/history, interior finite float results are preserved with double recomputation only on overflow, and running chain/analysis plus ramp timing are unchanged. | src/dsp/AnamorphEngine.cpp:1853-1930, 2682-2728 (`bypassBlend`) | testBypassCrossfadeClickFree, testLevelMatchRunsInBypass, testBypassExactEndpoints, testNonFiniteBypassBoundary, testSelfHealRetainsRawBypass, testD02WrappedModulationSelfHeal, testBypassFiniteEndpointOverflow |
| **Level Match measures valid intervals** against the delay-aligned reconstruction A(dry) after the Mono Maker stage. An invalid Wet interval or invalid Measure input skips measurement. An eligible audible edge can use a confirmed retained result. Match recovery resets the matcher on `monoMakerFault` or on `nonFinite && (invalidMeasureInput \|\| !std::isfinite(publishedMatch))`. The Mono Maker report can trigger recovery even with finite final samples. | src/dsp/AnamorphEngine.cpp:2428-2435 (`loudness.process`); src/dsp/AnamorphEngine.cpp:2669-2680 (final-output recovery) | testLevelMatchUnity, testMultibandUnityMatch |

## Notes

- **M/S domain.** When `msMode` is on, Input conditioning decodes Mid/Side→L/R inside
  `applyInputConditioning`; Balance/polarity act in the M/S domain before decode.
  Source: src/dsp/AnamorphEngine.cpp:1395-1457 (`applyInputConditioning`); the M/S
  decode branch is src/dsp/AnamorphEngine.cpp:1432-1445.
- **Discrete switches** (algorithm/routing/band-count/oversampling-path) are applied at the
  silent bottom of a raised-cosine duck (fade-out ~6 ms, fade-in ~28 ms). Bypass, Multiband
  Enable, and Band Solo are **not** ducked — they use their own click-free crossfades. Nor is a
  **`dimMode` move while neither side is Dimensional**: that value is read by one line inside the
  Dimensional branch, so under any other algorithm it reaches no module and there is nothing to
  swap at silence (it is still adopted, by the ordinary continuous path). ADR-0004's Correction
  of 2026-09-21 carries the measurement.
  Source: src/dsp/AnamorphEngine.cpp:452-515 (`discreteDiffers`); the duck fade
  times at src/dsp/AnamorphEngine.cpp:110-111 (`switchIncOut`); the Multiband Enable
  crossfade at src/dsp/AnamorphEngine.cpp:2246-2252 (`mbEnableBlend`), which since ADR-0005's
  Correction of 2026-09-21 also glides the reconstructed dry `A(dry)` toward the clean dry on the
  same curve, so the Mix stage's dry source is never switched in one sample; Band Solo at
  src/dsp/AnamorphEngine.cpp:2601 (`soloMonitor.process`); the Bypass crossfade at
src/dsp/AnamorphEngine.cpp:2682-2728 (`bypassBlend`).
- **Forced bulk swaps** (undo / redo / A/B / preset — `requestDuck()` / `requestAbSwitch()`) run the same duck, but
  its output is **dry-filled**: stage 5 crossfades toward the delay-aligned raw input (the
  true-bypass ring) instead of dipping to silence, so the swap is heard as a short dip to the
  dry signal, never a dropout. The fill is presented at the **output-stage gain heard when the
  duck began** (`dryDuckGainL/R`, latched at fade-out entry like `dryDuckLat`): the ring holds
  the unity-level input, and at an extreme Output Gain (e.g. −24 dB) an unscaled fill burst in
  up to 24 dB louder than the surrounding audio (fixed 0.8.10; unity gain/balance is
  bit-identical to the original arithmetic — `testDryFillRespectsOutputGain`, Test 30). The
  swap still lands at processed weight 0 (smoother snap + wholesale node reset unchanged). A
  latency-crossing forced swap keeps the original duck-to-silence (the ring read offset would
  jump at full dry weight). Ordinary discrete ducks are unchanged (bit-exact). True bypass
  still presents the ring at unity — bypass semantics untouched. Source:
  src/dsp/AnamorphEngine.cpp (`dryDuck`/`dryDuckGain`; gate at the ring fill, blend in the
  stage-5 output loop); guarded by `testForcedSwapNoDropout` (Test 26) and Test 30.
- **Who raises a forced duck, and when** (2026-09-03, ER-GUI-06). A forced duck belongs to a swap
  that is actually happening, so `requestDuck()` for a preset load is raised by the LOAD PATH —
  the processor's `PresetManager::onAboutToLoad` hook — and not by the UI that asked for the load.
  That hook is the only point that is both **after every check that can refuse** (a missing factory
  id, an unparsable file, and since ER-STATE-24 a foreign root) and **before the first parameter
  moves**, which is what the mask depends on. Until this was moved the editor raised it at the call
  site, so a load the manager then REFUSED still dry-filled the next ~32 ms to mask a swap that had
  not occurred — measured as an engaged widener's side energy at **0.4549 of the un-clicked
  control's** (State test 35), the same "duck whose swap already happened" fault
  `AnamorphEngine::primeParameters` documents for the activation route. Keeping the request in one
  place also keeps the three call sites — the preset menu, `Load Preset…`, and the prev/next
  buttons via `step()` — from drifting apart. **A successful load ducks exactly as before.**
- **When a forced duck STARTS** (2026-09-27, ADR-0057, Accepted). The request still comes before the
  first parameter moves, but it no longer opens the duck: it freezes adoption — from the block that
  takes it the engine adopts nothing, and the source plays on at full level, unducked, while the
  destination is written. The swap's completion (a release publication after its last parameter
  store) starts the forced duck on the first snapshot read between two acquire takes of the request
  word after it, so the silent bottom adopts the complete destination. In real time without a
  message-thread stall the request and the completion are taken in the same block and nothing moves;
  under burst processing or a stall the swap lands later by the application's wall time, and whole.
  The signal ORDER and every stage above are unchanged; an A/B switch raises the same duck through
  `requestAbSwitch` with the swap's sequence.

Any change to this order or these invariants requires an ADR and Architecture Review
(`docs/policies/ADR_POLICY.md`, `docs/policies/ARCHITECTURE_REVIEW_GATE.md`).
