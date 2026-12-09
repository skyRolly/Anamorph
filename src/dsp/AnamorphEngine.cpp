#include "AnamorphEngine.h"
#include "MidSide.h"
#include <cstdint>
#include <cstring>

namespace anamorph
{

using juce::dsp::Oversampling;

// ---------------------------------------------------------------------------
//  Is oversampling actually doing WORK? Only when wrapping a nonlinear /
//  modulation stage (Drive, or Chorus / Dimensional). Linear-only chains skip
//  the whole resampling round trip -- the CPU saving this predicate exists for,
//  and the largest single one in the engine (spec section 2.2 / 9).
//
//  IT NO LONGER DECIDES THE LATENCY (ADR-0034). It used to answer both "does the
//  wrap run?" and "does the chain have delay?" with one bit, so an ordinary Drive
//  move changed the number reported to the host and the host restarted the graph
//  for it. The delay now belongs to the SELECTED FACTOR: when this predicate is
//  false but a factor is selected, `osCompDelayBuffer` stands in for the wrap's
//  group delay, so the chain carries the same latency either way.
//
//  AND IT NO LONGER FORCES A DUCK. It is now the TARGET of `osBlend`, a click-free
//  crossfade between the two paths, so this predicate may flip live and mid-block:
//  nothing is latched from it any more. The duck it used to force could not mask
//  the swap anyway -- the duck's gain is applied downstream of Haas and Velvet, so
//  the handover's discontinuity entered their 12-35 ms delay lines at full level
//  and re-emerged after the fade had finished. See `osBlend` in the header.
// ---------------------------------------------------------------------------
static bool isModAlgorithm (Algorithm a) noexcept
{
    return a == Algorithm::Chorus || a == Algorithm::Dimensional;
}

static bool osActiveFor (const EngineParameters& e) noexcept
{
    return e.oversample != OversampleFactor::Off
        && (e.driveDb > 0.01f || isModAlgorithm (e.algorithm));
}

// ---------------------------------------------------------------------------
void AnamorphEngine::prepare (double sampleRate, int maxBlockSize)
{
    loudness.setPublicationVisit (0);
    // THE LEVEL-MATCH RESULT ACROSS A RE-PREPARE (ADR-0007, Amendment of 2026-09-24, F13(2) Q5).
    // A re-prepare at the SAME sample rate, for a snapshot whose measurement inputs are the ones
    // the matcher was measuring (primeParameters() records any change), keeps the published result:
    // it still describes the sound, the K-weighting coefficients and the 0.4 s window are functions
    // of the rate alone, and a block size is no input to the measurement. The analysis still goes
    // (reset() below re-arms it: the audio it describes has stopped). Flushing a valid result
    // restarted the match from the predict floor and played it up to ~3 dB off for ~2 s. A NEW
    // rate still flushes, by decision rather than by necessity: the coefficients must be rebuilt
    // there, and carrying the result across a rate change, though measured close on Haas
    // programmes, is not adopted (ADR-0007, F13(2)). The first prepare (no oversampler yet)
    // always flushes: nothing is measured, and sr still reads its 44.1 kHz default (Test 67).
    // The result must also be CURRENT (ADR-0007, Amendment of 2026-09-25; Test 69): a measurement
    // input changed live or at a duck bottom is already in p, so the prime cannot see it, and until
    // the measure catches up the result still describes the previous sound. A duck before its bottom
    // reports its change only there, which reset() below replaces: an ordinary duck's live part
    // (duckMeasDirty, retired by that bottom) and, on the unprimed engine API, its pending snapshot.
    const bool adoptsMeasChange = switchState != SwitchState::Normal
                               && (duckMeasDirty || measurementChangeFrom (pendingP));
    const bool keepMatch = os2 != nullptr && juce::exactlyEqual (sampleRate, sr)
                        && ! primeMeasChanged && ! adoptsMeasChange
                        && std::isfinite (loudness.getMatchGainDb()) && loudness.isResultCurrent();
    primeMeasChanged = false;
    matchPresentationHeld = false;
    sr = sampleRate;
    maxBlock = juce::jmax (1, maxBlockSize);

    // --- sub-modules ---
    haas.prepare (sr, maxBlock);
    velvet.prepare (sr, maxBlock);
    chorus.prepare (sr * 8.0);          // sized for the highest OS rate (8x)
    multiband.prepare (sr, maxBlock);
    monoMaker.prepare (sr, maxBlock);
    soloMonitor.prepare (sr, maxBlock);
    if (! keepMatch) loudness.prepare (sr);   // same rate: the same coefficients (see above)
    correlation.prepare (sr);
    levels.prepare (sr);

    // --- oversamplers (2x / 4x / 8x). Minimum-phase polyphase IIR: low latency,
    //     and crucially NO linear-phase pre-ringing / waveform misalignment.
    //     Integer latency requested so PDC is exact. ---
    os2 = std::make_unique<LaneOversampling> (1);
    os4 = std::make_unique<LaneOversampling> (2);
    os8 = std::make_unique<LaneOversampling> (3);
    os2->initProcessing ((size_t) maxBlock);
    os4->initProcessing ((size_t) maxBlock);
    os8->initProcessing ((size_t) maxBlock);
    latency2.store ((int) std::round (os2->getLatencyInSamples()), std::memory_order_relaxed);
    latency4.store ((int) std::round (os4->getLatencyInSamples()), std::memory_order_relaxed);
    latency8.store ((int) std::round (os8->getLatencyInSamples()), std::memory_order_relaxed);

    // --- smoothers ---
    const double ramp = 0.02; // 20 ms
    widthSmooth     .reset (sr, ramp);
    mixSmooth       .reset (sr, ramp);
    outGainSmooth   .reset (sr, ramp);
    matchGainSmooth .reset (sr, 0.12); // gentle, so a live match change glides (#16); lands at an A/B injection (#23), a silence->audio edge, a gain-only Match-on bottom and a kept re-prepare (ADR-0007)
    balanceSmooth   .reset (sr, ramp);
    outBalanceSmooth.reset (sr, ramp);
    driveSmooth     .reset (sr, ramp);
    driveBlendSmooth.reset (sr, 0.015);
    polLSmooth      .reset (sr, 0.005);
    polRSmooth      .reset (sr, 0.005);
    polLSmooth      .setCurrentAndTargetValue (1.0f);
    polRSmooth      .setCurrentAndTargetValue (1.0f);
    switchIncOut = 1.0f / (float) std::max (1.0, 0.006 * sr); // ~6 ms fade-out
    switchIncIn  = 1.0f / (float) std::max (1.0, 0.028 * sr); // ~28 ms fade-in
    widthSmooth     .setCurrentAndTargetValue (1.0f);
    mixSmooth       .setCurrentAndTargetValue (1.0f);
    outGainSmooth   .setCurrentAndTargetValue (1.0f);
    matchGainSmooth .setCurrentAndTargetValue (1.0f);
    balanceSmooth   .setCurrentAndTargetValue (0.0f);
    outBalanceSmooth.setCurrentAndTargetValue (0.0f);
    driveSmooth     .setCurrentAndTargetValue (1.0f);
    driveBlendSmooth.setCurrentAndTargetValue (0.0f);

    // --- dry-path delay (aligns dry to the wet OS latency) ---
    const int maxLat = juce::jmax (latency2.load (std::memory_order_relaxed),
                                   latency4.load (std::memory_order_relaxed),
                                   latency8.load (std::memory_order_relaxed));
    dryDelayBuffer.setSize (2, maxLat + maxBlock + 1);
    dryDelayBuffer.clear();
    dryDelayWrite = 0;

    // Phase-matched dry: same-size delay line + per-block scratch (Known Issue #1).
    dryAlignDelayBuffer.setSize (2, maxLat + maxBlock + 1);
    dryAlignDelayBuffer.clear();
    dryAlignScratch.setSize (2, maxBlock);

    // True-bypass raw-input delay line + per-block scratch, same size as the dry delay.
    bypassDelayBuffer.setSize (2, maxLat + maxBlock + 1);
    bypassDelayBuffer.clear();
    bypassDryScratch.setSize (2, maxBlock);
    bypassDelayWrite = 0;

    // Oversampling latency stand-in, sized like the rest: the read offset is the
    // same `maxLat` at most, and a block may write up to `maxBlock` before the
    // oldest sample it needs is read back. Allocated HERE, on the host's prepare
    // thread -- the audio path only ever reads and writes it (REALTIME_AUDIO_POLICY).
    osCompDelayBuffer.setSize (2, maxLat + maxBlock + 1);
    osCompDelayBuffer.clear();
    osCompDelayWrite = 0;

    // OS-path crossfade: the wrapped path's working buffer, and the blend itself.
    // 12 ms, the same sample-safe ramp Multiband Enable uses -- long enough to be
    // inaudible on a path swap, short enough that the wrap goes cold promptly.
    osPathScratch.setSize (2, maxBlock);
    osBlend.reset (sr, 0.012);
    osBlend.setCurrentAndTargetValue (osActiveFor (p) ? 1.0f : 0.0f);
    osRunning = osActiveFor (p); // prepare() reset the oversamplers: warm iff engaged
    bypassBlend.reset (sr, 0.010); // ~10 ms sample-safe crossfade
    bypassBlend.setCurrentAndTargetValue (p.bypass ? 1.0f : 0.0f);

    // Multiband Enable crossfade: same short, click-free ramp as Bypass.
    preMbScratch.setSize (2, maxBlock);
    mbEnableBlend.reset (sr, 0.012); // ~12 ms sample-safe crossfade
    mbEnableBlend.setCurrentAndTargetValue (p.mbEnable ? 1.0f : 0.0f);
    mbRunning = p.mbEnable; // prepare() just reset the bank, so it is clean + warm if on

    dryScratch.setSize (2, maxBlock);
    loudnessRefScratch.setSize (2, maxBlock);

    updateDerived();
    keepMatchResult = keepMatch;
    reset();
    keepMatchResult = false;
    // A KEPT RESULT IS ALSO THE APPLIED GAIN. With Level Match on in the state reset() settled, the
    // kept value is already published (the re-armed measure holds it until its gate opens), so the
    // applied gain starts there, not at the unity above: process()'s silence->audio snap never fires
    // for audio under its ~-60 dBFS detector, and quiet resumed audio glided 120 ms from 0 dB (ADR-0007,
    // F13(2) Q5; Test 68). Level Match off rests at unity, so a later engage starts as it would have.
    if (keepMatch && p.autoGainMatch)
        matchGainSmooth.setCurrentAndTargetValue (juce::Decibels::decibelsToGain (loudness.getMatchGainDb()));

    // Settle every continuous smoother at the target updateDerived() just armed
    // from the live snapshot p. Without this, the neutral constants written
    // above are the smoothers' CURRENT values, so the first ~5-20 ms after
    // every prepareToPlay of a non-default session GLIDE from neutral (a Mix=0
    // session opened wet, Output Gain -24 dB opened hot, inverted polarity
    // ramped through +1) -- violating DSP_POLICY invariants 7/8 in the first
    // blocks. prepare() has just cleared all delay/filter state, so snapping
    // is inaudible; the two blend crossfades were already settled from p above
    // (the same treatment the continuous set was missing). matchGainSmooth is
    // deliberately excluded by snapSmoothers: ADR-0007 decides where it lands (an A/B injection,
    // a silence->audio edge, a gain-only Match-on duck bottom, a kept re-prepare just above).
    snapSmoothers();

    // ...and the same treatment for the MODULES' own internal smoothers, which
    // snapSmoothers does not reach (ER-DSP-09, round 20). Each of these modules
    // already snaps in its OWN prepare() -- but that necessarily ran further up
    // this function, BEFORE updateDerived() pushed the restored snapshot in, so it
    // snapped to whatever targets existed beforehand: a fresh instance's defaults,
    // or the previous session's on a reused one. reset() above then re-zeroed the
    // chorus blend outright. The result was that a restored non-default session
    // GLIDED into its own sound over the first ~10-100 ms instead of opening in
    // it. Measured before this line existed (--restore-fade-probe, first block vs
    // the twelfth): Haas 0.17, Velvet 0.09, Chorus 0.29, Dimensional 0.39 and the
    // Mono Maker crossover 0.35 of their settled values.
    //
    // Placed HERE, not inside the modules' reset() and not inside snapSmoothers():
    // the resets also run at a duck's silent bottom and on the NaN self-heal, and
    // snapSmoothers() at a forced duck's bottom, so folding this in would change how
    // live edits settle. Here all delay and filter state has just been cleared: no
    // glide to protect. A host reset is the one other such moment; it re-seeds the
    // one module whose reset() zeroes its sound -- the chorus (end of reset()).
    haas.snapToTargets();
    velvet.snapToTargets();
    chorus.snapToTargets();
    monoMaker.snapToTargets();
}

void AnamorphEngine::reset (ResetScope resetScope)
{
    loudness.setPublicationVisit (0);
    if (resetScope == ResetScope::everything)
        matchPresentationHeld = false;
    // RESOLVE AN IN-FLIGHT SWITCH DUCK FIRST, in the order its own silent bottom uses
    // (process(): adopt pendingP, updateDerived(), snapSmoothers() if FORCED, then clear
    // the nodes), so the node resets below snap onto the ADOPTED targets -- the Haas
    // delay, the crossovers, the band widths -- and not onto the outgoing ones.
    //  * A FORCED swap (A/B, preset load, undo, redo) completes here exactly as its bottom
    //    would have completed it: it holds its continuous controls back in pendingP to be
    //    applied SNAPPED (ADR-0004, decision 1), so they are snapped here too. Adopted
    //    after the node resets and unsnapped, as it used to be, a host reset inside the
    //    ~6 ms fade-out glided Mix / Width / Output / balance in over 20 ms (Drive 32 ms,
    //    polarity 5 ms), and the Haas delay and the crossovers from the OLD values -- the
    //    delay then stalling short of its target for good (Test 63, State test 127).
    //  * An ORDINARY duck adopts its discrete change only: its continuous controls went
    //    live when it opened (copyContinuous), so the reset treats them exactly as it
    //    treats a live edit with no duck at all.
    // So a host reset clears every audio tail, lands any duck on its target, and lands the
    // glides a node's own reset() snaps (the Haas delay, crossovers, band widths, Band Solo
    // split; on this scope the Chorus wet and depth, below). It snaps no other glide still
    // in flight -- the engine's smoothers after a live edit, the Haas / Velvet amount,
    // Velvet density, Mono Maker cutoff -- and it keeps the Level-Match gain (ADR-0007). It
    // equals a clean start only where none of those was moving.
    if (switchState != SwitchState::Normal)
    {
        const bool adoptsMeasChange = duckMeasDirty || measurementChangeFrom (pendingP);
        p = pendingP;
        installMatchVisit (pendingMatchVisit);
        updateDerived();
        if (pendingForced)
            snapSmoothers();
        if (adoptsMeasChange) loudness.inputsChanged();   // the result now trails the adopted state
    }

    haas.reset();
    velvet.reset();
    chorus.reset();
    multiband.reset();
    monoMaker.reset();
    soloMonitor.reset();
    // THE MEASUREMENT HALF, and the one place the two scopes genuinely differ.
    //
    // `everything` is prepare()'s flush: a new sample rate invalidates the K-weighting
    // coefficients and every integrator, so the whole matcher goes -- including the
    // PUBLISHED gain, because there is no longer a measurement behind it. A re-prepare at
    // the SAME rate whose measurement inputs did not change keeps that result
    // (`keepMatchResult`, set by prepare() only; ADR-0007, Amendment of 2026-09-24, F13(2)):
    // there the matcher takes the host-reset treatment below -- a block size is no input to
    // the measurement.
    //
    // `audioTailsOnly` is a host reset, and it takes `softReset()` instead. The
    // distinction is not cosmetic and neither half of it is optional:
    //
    //   * the K-weighting filter states and the energy integrators describe AUDIO THAT
    //     HAS STOPPED, so they must go. Leaving them is not merely untidy: the silence
    //     gate is judged FROM those integrators (`meanSqDry < 1e-6 && meanSqWet < 1e-6`)
    //     against a tau = 0.4 s window, so stale energy makes `silent` read FALSE for
    //     SECONDS of real silence and MEASURE keeps gliding the published gain toward a
    //     target computed from pre-reset audio. Measured through the wrapper before this
    //     line existed: the gain was still moving 4 s after the reset -- 0.024158 dB
    //     over the first 1.4 s at Drive 8 / Mix 1 / Width 0.3 / Amount 0.4, and
    //     0.04-0.09 dB over 4 s at higher Drive. Small, unbounded within the window,
    //     and exactly the "No drift on silence" ADR-0007 lists under Consequences.
    //
    //   * `displayedGainDb`, `prevPredictedGainDb` and the published `matchGainDb` must
    //     SURVIVE, which is why this is `softReset()` and not `reset()`. ADR-0007's
    //     Decision is that on silence the measure holds the last trusted value; R5's
    //     first attempt at the host-reset path used the wholesale flush and turned a
    //     converged -5.158 dB into 0.000 dB on every transport stop -- the "slammed loud
    //     on the next play" symptom in that ADR's Context. State test 118 holds both
    //     halves: the analysis state must clear AND the published gain must not. State
    //     test 118's last leg holds the published half on its own; State test 120 holds
    //     both, and measured 0.024158 dB of drift over 1.4 s of silence against the
    //     pre-fix engine and 0.000000 dB against this one.
    //
    // This is not a new semantic. It is the one the duck bottom already uses when the
    // processing changed (`if (procChanged) loudness.softReset()`), applied to the entry
    // point R5 added.
    if (resetScope == ResetScope::everything && ! keepMatchResult) loudness.reset();
    else                                                         loudness.softReset();

    // THE DISPLAY METERS. Two halves, and `audioTailsOnly` takes exactly one of them.
    //
    // THE USER'S LATCHES SURVIVE. `LevelMeters::reset()` clears `peakHoldL/R`, which
    // LevelMeters.h documents as "a held PEAK number (max sample peak since the last
    // reset, never falls)" and whose reset rule that header states outright: "on a
    // number click or a playback RESTART". There are exactly TWO such paths in the
    // product and a transport stop is neither -- `src/gui/LevelMeter.h:27` (mouseDown on
    // the readout) and `PluginProcessor.cpp:442` (a PLAY edge or a seek). Stopping to
    // LOOK at the number is what the latch is for. R5's host-reset override made the
    // whole-meter flush reachable from every transport stop, and measured through the
    // wrapper a held peak of -0.92 dB became -100.00 dB on the stop (State test 120).
    //
    // THE LIVE DISPLAY DOES NOT, and this corrects what R6 wrote here. The reasoning
    // was: "they do not need a reset to fall: the bar and numeric readouts have
    // hold-then-fall ballistics of their own and decay on silence, while `Correlation`
    // is running averages that do the same." True only while the host keeps calling
    // `processBlock` -- those ballistics run inside `process()` / `publish()`, and the
    // GUI applies none of its own (gui/LevelMeter.h: "ballistics are all audio-side").
    // A host that resets and then STOPS calling `processBlock` -- VST3
    // `setProcessing(false)` -- froze every readout at its last active frame for as long
    // as it stayed stopped. MEASURED through the wrapper, -6 dBFS noise: dim -6.13,
    // bright -11.17, bar -0.92, RMS -10.87 dB, unchanged 2 s later. With the right
    // channel at 0.4x the left, the correlation meter's `energy` stayed at 9.663e-02, so
    // the GUI never saw the silence that triggers its own glide to centre and held phase
    // +1.000 / balance -0.724. Resumed playback then inherited the pre-stop bar tick and
    // RMS hold, and the frozen RMS NUMBER re-latched the RMS clip on the first block after
    // a click or a play edge had cleared it (State test 122).
    //
    // So: `resetLive()` on a host reset (envelopes, bar tick, RMS number, their holds;
    // published) and the whole meter only on a re-prepare, which invalidates every
    // readout. `correlation` has no user latch, so it is reset on both scopes, and its
    // `reset()` publishes so the GUI's glide runs. Neither changes a sample: both meters
    // are DISPLAY ONLY, written by the audio path and never read back by it. The rule:
    // a host reset clears AUDIO and the LIVE DISPLAY describing audio that has ended,
    // and leaves the user's LATCHES and the Level-Match RESULT alone.
    correlation.reset();
    if (resetScope == ResetScope::everything)
        levels.reset();
    else
        levels.resetLive();
    if (os2) os2->reset();
    if (os4) os4->reset();
    if (os8) os8->reset();
    dryDelayBuffer.clear();
    dryAlignDelayBuffer.clear();
    dryDelayWrite = 0;
    bypassDelayBuffer.clear();
    bypassDelayWrite = 0;
    osCompDelayBuffer.clear();
    osCompDelayWrite = 0;
    prevInputSilent = true;

    // The duck was resolved at the top of this function; retire its bookkeeping.
    pendingP = p;
    pendingAlgoReset = false;
    switchState = SwitchState::Normal;
    switchPhase = 1.0f;
    dryDuck = false;
    dryDuckLat = 0;
    // ...and the forced-duck flag, which belongs to the same group and was the one
    // member this flush used to miss (ER-DSP-07). A FORCED duck still fading when the
    // host re-prepares would otherwise leave it latched true underneath a Normal
    // switchState -- and the Level-Match consumer at the end of process() runs only
    // `if (! pendingForced)`, so an injected trim was dropped for the rest of the
    // session rather than adopted (#23). Clearing it here is what makes the flushed
    // state actually steady: the duck it described has just been resolved above.
    pendingForced = false;
    duckMeasDirty = false;
    bypassBlend.setCurrentAndTargetValue (p.bypass ? 1.0f : 0.0f); // settle the crossfade
    mbEnableBlend.setCurrentAndTargetValue (p.mbEnable ? 1.0f : 0.0f); // settle the multiband crossfade
    mbRunning = p.mbEnable; // reset() above cleaned the bank: warm iff multiband is on
    // Settle the OS-path crossfade for the state we have just flushed to, exactly
    // as the Bypass and Multiband Enable crossfades are settled above.
    osBlend.setCurrentAndTargetValue (osActiveFor (p) ? 1.0f : 0.0f);
    osRunning = osActiveFor (p); // reset() cleared the oversamplers: warm iff engaged

    // ...AND THE USER'S MODULATION SOUND, on a host reset. `chorus.reset()` above zeroes the
    // Chorus / Dimensional wet blend and modulation depth along with the delay line. That is
    // right for its direct callers -- the duck bottoms, the OS-path restart and the NaN
    // self-heal, where a fade masks it or the glide must go -- and prepare() re-seeds both
    // (ER-DSP-09). The host reset had nothing that did, so every transport stop (and every AU
    // Reset(), which JUCE runs right after prepareToPlay()) faded the sound back in from dry
    // over ~50 ms and left the depth glide stalled short of its target. With this, a host reset of
    // a settled session is a clean start from the first sample, Level Match aside (State test
    // 126, Test 62).
    //  * LAST, after the duck flush: a forced swap in flight holds the Amount in pendingP.
    //  * audioTailsOnly only: `everything` is prepare()'s flush, and prepare() snaps itself.
    //  * Chorus / Dimensional only: an idle chorus is left exactly as it was, so a host reset
    //    changes nothing a later algorithm switch would hear.
    //  * finite Amount only: a NaN target stays parked at the 0 chorus.reset() gave it
    //    (ADR-0009 -- the rule R7 put in HaasProcessor / VelvetNoise::reset()).
    if (resetScope == ResetScope::audioTailsOnly
        && isModAlgorithm (p.algorithm)
        && std::isfinite (p.algoAmount))
        chorus.snapToTargets();
}

// ---------------------------------------------------------------------------
//  Discrete controls: changing any of these mid-stream would step the signal,
//  so they are swapped in only while the output is ducked to silence. Polarity
//  is excluded (it already ramps through zero via its own smoother).
// ---------------------------------------------------------------------------
// Bitwise whole-snapshot equality (Wave 5). Floats compare by BIT PATTERN
// (NaN == NaN, +0 != -0): the gate's question is "is this snapshot the very
// same bytes the engine already adopted?", so identical bits must gate and
// any bit difference must fall through to the normal adopt path. Like
// discreteDiffers/copyContinuous, this list must name EVERY EngineParameters
// field -- a field added there and forgotten here would have its edits
// ignored whenever nothing else moves.
bool AnamorphEngine::sameParameters (const EngineParameters& a, const EngineParameters& b) noexcept
{
    auto sameF = [] (float x, float y) noexcept
    {
        return std::memcmp (&x, &y, sizeof (float)) == 0;
    };
    return a.channelMode == b.channelMode
        && a.monoSum     == b.monoSum
        && a.swapLR      == b.swapLR
        && sameF (a.inputBalance, b.inputBalance)
        && a.polarityL   == b.polarityL
        && a.polarityR   == b.polarityR
        && a.msMode      == b.msMode
        && sameF (a.driveDb, b.driveDb)
        && a.algorithm   == b.algorithm
        && sameF (a.algoAmount, b.algoAmount)
        && sameF (a.haasDelayMs, b.haasDelayMs)
        && a.haasSide    == b.haasSide
        && sameF (a.velvetDensity, b.velvetDensity)
        && sameF (a.chorusRate, b.chorusRate)
        && sameF (a.chorusDepth, b.chorusDepth)
        && a.dimMode     == b.dimMode
        && sameF (a.width, b.width)
        && a.mbEnable    == b.mbEnable
        && a.mbBands     == b.mbBands
        && a.mbSolo      == b.mbSolo
        && sameF (a.mbFreqLow, b.mbFreqLow)
        && sameF (a.mbFreqMid, b.mbFreqMid)
        && sameF (a.mbFreqHigh, b.mbFreqHigh)
        && sameF (a.mbWidthLow, b.mbWidthLow)
        && sameF (a.mbWidthMid, b.mbWidthMid)
        && sameF (a.mbWidthHiMid, b.mbWidthHiMid)
        && sameF (a.mbWidthHigh, b.mbWidthHigh)
        && a.monoMakerEnable == b.monoMakerEnable
        && sameF (a.monoMakerFreq, b.monoMakerFreq)
        && sameF (a.mix, b.mix)
        && sameF (a.outputGainDb, b.outputGainDb)
        && sameF (a.outputBalance, b.outputBalance)
        && a.autoGainMatch == b.autoGainMatch
        && a.solo        == b.solo
        && a.oversample  == b.oversample
        && a.bypass      == b.bypass;
}

bool AnamorphEngine::discreteDiffers (const EngineParameters& a, const EngineParameters& b) noexcept
{
    return a.channelMode      != b.channelMode
        || a.monoSum          != b.monoSum
        || a.swapLR           != b.swapLR
        || a.msMode           != b.msMode
        || a.solo             != b.solo
        || a.algorithm        != b.algorithm
        || a.haasSide         != b.haasSide
        // dimMode is READ BY ONE LINE, and only under one algorithm:
        // src/dsp/AnamorphEngine.cpp:1364 (`chorus.setDimMode`), inside
        // `else if (p.algorithm == Algorithm::Dimensional)`.
        // With any other algorithm adopted the value reaches no module, so a duck for it
        // buys nothing and costs the whole fade -- measured, on the real wrapper path, at
        // -42.2 dB of steady output under a host lane toggling it once per 128-sample
        // block, identical to the attenuation an AUDIBLE discrete change produces. That
        // is the whole of this exclusion: not that the duck is wrong, but that this
        // change is not one of the changes it is for.
        //
        // The condition is symmetric and deliberately conservative. If EITHER side is
        // Dimensional the duck still fires -- and when only one side is, `algorithm`
        // already differs two lines up, so the guard changes nothing there. The one
        // behaviour it removes is a duck for a dimMode move between two non-Dimensional
        // states, which no module can observe.
        //
        // NOTHING IS LOST BY NOT DUCKING. `sameParameters` still compares dimMode
        // (src/dsp/AnamorphEngine.cpp:429 (`a.dimMode`)),
        // so the value is adopted the ordinary continuous way (`p = np; updateDerived()`),
        // and a later switch TO Dimensional is an `algorithm` difference that ducks, adopts
        // the whole snapshot at the bottom and runs `chorus.setDimMode` with the value
        // already in `p`. ADR-0004 §"Correction, 2026-09-21" records the measurement.
        //
        // haasSide is NOT given the same treatment, and the asymmetry is the point:
        // src/dsp/AnamorphEngine.cpp:1349 (`haas.setSide`) runs UNCONDITIONALLY, so that value reaches a module
        // whatever the algorithm is. The test for this exclusion is "does the field reach
        // a module", not "does the algorithm use it".
        || (a.dimMode != b.dimMode && (a.algorithm == Algorithm::Dimensional
                                    || b.algorithm == Algorithm::Dimensional))
        || a.mbBands          != b.mbBands
        // Multiband Enable is NOT listed: like Bypass it is now a click-free OUTPUT
        // crossfade (mbEnableBlend) with the crossover bank kept warm, NOT a duck-to-
        // silence -- so toggling it no longer mutes/drops the output. A BAND-COUNT
        // change (mbBands) still ducks: that is a true structural rewire of the bank.
        // Band Solo is NOT listed: it is a post-everything monitor with its own
        // click-free crossfade (SoloMonitor), so a solo change needs no output duck
        // -- ducking it was the source of the engage tick / pause-time ghost (0.8.1).
        || a.monoMakerEnable  != b.monoMakerEnable
        || a.autoGainMatch    != b.autoGainMatch
        || a.oversample       != b.oversample
        // Bypass is NOT listed: it is now a click-free OUTPUT crossfade (bypassBlend),
        // not a ducked switch -- the chain + analysis run regardless, so toggling it
        // never stops Level Match and never needs a duck (Issues 2/3).
        // Engaging / disengaging the OS WRAP (Drive crossing 0.01 dB, or Algorithm
        // crossing the mod boundary, with a factor selected) is NOT listed either,
        // for the same reason and since 0.9.7: it is a click-free crossfade between
        // the two paths (`osBlend`), which is a mechanism ADR-0034 made available by
        // giving both paths the same latency. Ducking it was worse than useless --
        // the duck's gain lands downstream of Haas and Velvet, so it masked the
        // output while letting the handover's discontinuity into their delay lines
        // at full level, to re-emerge 12-35 ms later with the fade already over.
        // An OS FACTOR change (`oversample`) IS listed above and still ducks: that
        // one moves the reported latency, so the two paths are not aligned.
        ;
}

bool AnamorphEngine::processingDiffers (const EngineParameters& a, const EngineParameters& b) noexcept
{
    return a.channelMode != b.channelMode || a.monoSum  != b.monoSum  || a.swapLR   != b.swapLR
        || a.msMode      != b.msMode      || a.solo     != b.solo     || a.algorithm != b.algorithm
        || a.haasSide    != b.haasSide    || a.mbEnable != b.mbEnable
        || a.mbBands     != b.mbBands
        // dimMode carries THE SAME Dimensional relevance guard `discreteDiffers` has, and
        // for the same one-line reason: `chorus.setDimMode (p.dimMode)` is the only reader
        // and it sits inside `else if (p.algorithm == Algorithm::Dimensional)`. With any
        // other algorithm adopted the value reaches no module, so the SIGNAL PATH did not
        // change and re-arming the Level-Match measurement for it throws away a converged
        // reading for nothing.
        //
        // WHY THIS WAS REACHABLE AT ALL, since R4's guard means an inert dimMode move opens
        // no duck of its own and this function is read only at the duck BOTTOM. Two routes,
        // both measured (Test 58, tests/dsp_tests.cpp):
        //   * a FORCED duck -- A/B, preset load, undo, redo (`requestAbSwitch` / `requestDuck`, PluginProcessor.cpp)
        //     -- ducks regardless of what differs, so a slot or preset whose only
        //     processing delta is dimMode reached this line and re-armed.
        //   * `autoGainMatch` is the ONE field in `discreteDiffers` but not here, so
        //     toggling Level Match itself opens a duck; an inert dimMode riding in the same
        //     snapshot made `procChanged` true. That defeats the rule the call site states
        //     three lines below -- "Toggling Level Match / Bypass must NOT re-measure".
        // Measured on the engine, Haas + Level Match, converged then silent: the analysis
        // survived (0.030 dB of ordinary drift) on the plain dimMode move, and was thrown
        // away (0.000 dB, frozen) on both of those routes. With the guard, both preserve.
        //
        // Symmetric and conservative, exactly as in `discreteDiffers`: if EITHER side is
        // Dimensional this still fires, and when only one side is, `algorithm` already
        // differs on the line above, so the guard changes nothing there.
        || (a.dimMode != b.dimMode && (a.algorithm == Algorithm::Dimensional
                                    || b.algorithm == Algorithm::Dimensional))
        || a.monoMakerEnable != b.monoMakerEnable || a.oversample != b.oversample;
}

// The Level-Match measurement reads three things (LoudnessMatch::process, called once per
// block right after Mono Maker): the WET at the tap, the DRY REFERENCE (loudnessRefScratch),
// and the predict's inputs (setDriveDb / setMix). A field belongs here when a change to it can
// reach one of them; its guard is the condition under which its module's OUTPUT reaches the
// tap (not merely the module -- haas.setSide runs unconditionally, yet under another algorithm
// no Haas sample reaches the tap). Each answer was derived from the code and measured bitwise
// on the matcher's state (worklog NONFINITE_PARAMETERS_AND_F13.md §J); scripts/check-state-
// coverage.py holds this list to a declaration for every EngineParameters field.
//
// NOT compared: outputGainDb, outputBalance, bypass and mbSolo act after the tap (bypass and
// the Level-Match switch itself also move the H4 dry reference, a documented 0.8.9 Class-B
// difference measured at <= 0.0064 dB at an engage); autoGainMatch is the switch being asked
// about. driveDb and mix are compared EXACTLY: they feed the predict, whose rise test fires on
// any rise, one ulp included. Every other float is compared to a relative 1e-5 -- 6x the
// largest representation drift a preset round trip produced (1.6e-6, the log-mapped crossovers
// and Mono Maker Freq), and under a tenth of any snapped parameter's half grid step -- so a
// round trip is not a change, and NaN reads as one -- right for every input a NaN disturbs (worklog §S).
// Not for the Velvet Density, which VelvetNoise ignores when non-finite: the callers hand it over as the
// Density the Velvet plays (withPlayedVelvetDensity; measurementChangeFrom below, the A/B record), so a
// non-finite Density held since before a switch, a re-prepare or an edit is no change (ADR-0007, Note of
// 2026-09-26, the non-finite Velvet Density).
bool AnamorphEngine::measurementInputsDiffer (const EngineParameters& a, const EngineParameters& b) noexcept
{
    const auto differs = [] (float x, float y) noexcept
    {
        return ! (std::abs (x - y) <= 1.0e-5f * juce::jmax (1.0f, std::abs (x), std::abs (y)));
    };
    const auto either = [&a, &b] (Algorithm al) noexcept { return a.algorithm == al || b.algorithm == al; };
    const bool mb    = a.mbEnable || b.mbEnable;
    const int  bands = juce::jmax (a.mbBands, b.mbBands);
    return a.channelMode != b.channelMode || a.monoSum  != b.monoSum  || a.swapLR    != b.swapLR
        || a.polarityL   != b.polarityL   || a.polarityR != b.polarityR || a.msMode  != b.msMode
        || a.solo        != b.solo        || a.algorithm != b.algorithm || a.mbEnable != b.mbEnable
        || a.monoMakerEnable != b.monoMakerEnable || a.oversample != b.oversample
        || ! juce::exactlyEqual (a.driveDb, b.driveDb) || ! juce::exactlyEqual (a.mix, b.mix)
        || differs (a.inputBalance, b.inputBalance) || differs (a.algoAmount, b.algoAmount)
        || differs (a.width, b.width)
        || (either (Algorithm::Haas)   && (differs (a.haasDelayMs, b.haasDelayMs) || a.haasSide != b.haasSide))
        || (either (Algorithm::Velvet) && differs (a.velvetDensity, b.velvetDensity))
        || (either (Algorithm::Chorus) && (differs (a.chorusRate, b.chorusRate) || differs (a.chorusDepth, b.chorusDepth)))
        || (a.dimMode != b.dimMode && (a.algorithm == Algorithm::Dimensional
                                    || b.algorithm == Algorithm::Dimensional))
        || (mb && (a.mbBands != b.mbBands || differs (a.mbWidthLow, b.mbWidthLow)))
        || (mb && bands >= 2 && (differs (a.mbFreqLow,  b.mbFreqLow)  || differs (a.mbWidthMid,   b.mbWidthMid)))
        || (mb && bands >= 3 && (differs (a.mbFreqMid,  b.mbFreqMid)  || differs (a.mbWidthHiMid, b.mbWidthHiMid)))
        || (mb && bands >= 4 && (differs (a.mbFreqHigh, b.mbFreqHigh) || differs (a.mbWidthHigh,  b.mbWidthHigh)))
        || ((a.monoMakerEnable || b.monoMakerEnable) && differs (a.monoMakerFreq, b.monoMakerFreq));
}

// A switch from the state being heard to `to`, as the Velvet plays each: p's Density is the one it holds when
// p's is non-finite, and a non-finite one in `to` leaves it there (VelvetNoise::setDensity). Exact whatever
// has reached the module yet: a finite p is what it will play, a non-finite p what it already does.
bool AnamorphEngine::measurementChangeFrom (const EngineParameters& to) const noexcept
{
    const EngineParameters from = withPlayedVelvetDensity (p, velvet.getTargetDensity());
    return measurementInputsDiffer (from, withPlayedVelvetDensity (to, from.velvetDensity));
}

// ---------------------------------------------------------------------------
//  THE A/B LEVEL-MATCH MEMORY (feedback #23; ADR-0007, Amendment of 2026-09-25, A/B provenance).
//  A slot's remembered value carries the validity of the result it was taken from: restoring the
//  value and restoring its currency are two answers, and the second is decided here, on the audio
//  thread, from state that lives here. The processor sends only the two slot indices.
// ---------------------------------------------------------------------------
AnamorphEngine::RequestWord AnamorphEngine::matchDescriptor (std::uint32_t visit, int selectedSlot) noexcept
{
    const auto slot = selectedSlot >= 0 && selectedSlot < kAbSlots ? selectedSlot + 1 : 0;
    return ((RequestWord { visit } & kReqVisitMask) << kReqVisitShift)
        | (static_cast<RequestWord> (slot) << kReqSelectedSlotShift);
}

void AnamorphEngine::requestAbSwitch (int fromSlot, int toSlot, int bulkSeq,
                                     std::optional<std::uint32_t> visit) noexcept
{
    const int from = juce::jlimit (0, kAbSlots - 1, fromSlot);
    const int to   = juce::jlimit (0, kAbSlots - 1, toSlot);
    const int seq  = bulkSeq & kReqSeqMask;
    const auto preserve = RequestWord { kReqAbForget | kReqDoneBits }
        | (seq == 0 ? kReqAuthorityBits | kReqSeqBits : 0);
    const auto descriptor = seq != 0 && visit.has_value()
        ? matchDescriptor (*visit, to) | kReqSameVisitSwitch : 0;
    auto cur = duckRequest.load (std::memory_order_relaxed);
    for (;;)
    {
        // A switch still in the mailbox retains the earliest source.
        const int source = (cur & kReqAbSwitch) != 0
            ? static_cast<int> ((cur >> kReqFromShift) & kReqSlotMask) : from;
        const auto lower = static_cast<RequestWord> (kReqDuck | kReqAbSwitch
                         | (source << kReqFromShift) | (to << kReqToShift) | (seq << kReqSeqShift));
        if (duckRequest.compare_exchange_weak (cur, (cur & preserve) | lower | descriptor,
                                               std::memory_order_relaxed))
            return;
    }
}

void AnamorphEngine::requestDuck (int bulkSeq, std::uint32_t visit, int selectedSlot) noexcept
{
    const int seq = bulkSeq & kReqSeqMask;
    if (seq == 0)
    {
        duckRequest.fetch_or (kReqDuck, std::memory_order_relaxed);
        return;
    }
    const auto descriptor = matchDescriptor (visit, selectedSlot);
    const auto lower = static_cast<RequestWord> (kReqDuck | (seq << kReqSeqShift));
    auto cur = duckRequest.load (std::memory_order_relaxed);
    for (;;)
    {
        const bool sameRequest = (cur & kReqAuthority) == 0
            && ((cur >> kReqSeqShift) & kReqSeqMask) == static_cast<RequestWord> (seq)
            && ((cur >> kReqVisitShift) & kReqVisitMask) == visit;
        const auto keep = ~(RequestWord { kReqSeqBits } | kReqAuthorityBits)
            | (sameRequest ? kReqSameVisitSwitch : 0);
        if (duckRequest.compare_exchange_weak (cur, (cur & keep) | lower | descriptor,
                                               std::memory_order_relaxed))
            return;
    }
}

// RELEASE after the swap's last parameter store. All intervening request
// writers are RMWs, so a later acquire take also reads its release sequence.
void AnamorphEngine::completeBulkApply (int bulkSeq) noexcept
{
    const auto done = static_cast<RequestWord> (kReqDone | ((bulkSeq & kReqSeqMask) << kReqDoneShift));
    auto cur = duckRequest.load (std::memory_order_relaxed);
    while (! duckRequest.compare_exchange_weak (cur, (cur & ~RequestWord { kReqDoneBits }) | done,
                                                std::memory_order_release, std::memory_order_relaxed)) {}
}

void AnamorphEngine::forgetAbMatchMemory() noexcept
{
    // Preserve the legacy duck/completion, drop obsolete slot bookkeeping,
    // and cancel its authority until the winning tail publishes a descriptor.
    auto cur = duckRequest.load (std::memory_order_relaxed);
    while (! duckRequest.compare_exchange_weak (cur, (cur & (kReqDuck | kReqSeqBits | kReqDoneBits))
                                                        | kReqAbForget | kReqAuthority,
                                                std::memory_order_release, std::memory_order_relaxed)) {}
}

void AnamorphEngine::publishMatchAuthority (std::uint32_t visit, int selectedSlot) noexcept
{
    const auto ready = kReqAuthority | matchDescriptor (visit, selectedSlot);
    auto cur = duckRequest.load (std::memory_order_relaxed);
    while (! duckRequest.compare_exchange_weak (cur, (cur & ~kReqAuthorityBits) | ready,
                                                std::memory_order_release, std::memory_order_relaxed)) {}
}

std::uint32_t AnamorphEngine::beginRestoreMatchInstall() noexcept
{
    auto current = matchInstallFence.load (std::memory_order_acquire);
    for (;;)
    {
        const auto version = current >> kRestoreVersionShift;
        if (version == kRestoreVersionLimit)
            return 0;
        const auto next = (version + 1) << kRestoreVersionShift;
        if (matchInstallFence.compare_exchange_weak (current, next, std::memory_order_acq_rel))
            return version + 1 < kRestoreVersionLimit ? static_cast<std::uint32_t> (version + 1) : 0;
    }
}

std::uint32_t AnamorphEngine::unsettledRestoreMatchInstall() const noexcept
{
    const auto current = matchInstallFence.load (std::memory_order_acquire);
    const auto version = current >> kRestoreVersionShift;
    const auto flags = current & (kRestoreReady | kRestoreVisitFloorMask);
    return flags == 0 && version < kRestoreVersionLimit ? static_cast<std::uint32_t> (version) : 0;
}

bool AnamorphEngine::reserveIndependentBulkMatchAuthority (std::uint32_t installVersion,
                                                          std::uint32_t visit) noexcept
{
    if (installVersion == 0)
        return false;
    auto revoked = RequestWord { installVersion } << kRestoreVersionShift;
    const auto floor = visit != 0 ? RequestWord { visit } : kReqVisitMask + 1;
    return matchInstallFence.compare_exchange_strong (revoked, revoked | floor,
                                                       std::memory_order_acq_rel);
}

bool AnamorphEngine::finishIndependentBulkMatchAuthority (std::uint32_t installVersion,
                                                         std::uint32_t visit, bool settled) noexcept
{
    if (installVersion == 0)
        return false;
    const auto revoked = RequestWord { installVersion } << kRestoreVersionShift;
    const auto floor = visit != 0 ? RequestWord { visit } : kReqVisitMask + 1;
    auto reserved = revoked | floor;
    const auto next = settled ? reserved | kRestoreReady : revoked;
    return matchInstallFence.compare_exchange_strong (reserved, next, std::memory_order_acq_rel);
}

bool AnamorphEngine::publishRestoreMatchAuthority (std::uint32_t installVersion, std::uint32_t visit,
                                                   int selectedSlot) noexcept
{
    if (installVersion == 0)
        return false;
    auto revoked = RequestWord { installVersion } << kRestoreVersionShift;
    // An exhausted visit still carries its slot, but no earlier visit can qualify.
    const auto reserved = revoked | (visit != 0 ? RequestWord { visit } : kReqVisitMask + 1);
    if (! matchInstallFence.compare_exchange_strong (revoked, reserved, std::memory_order_acq_rel))
        return false;
    publishMatchAuthority (visit, selectedSlot);
    auto expected = reserved;
    return matchInstallFence.compare_exchange_strong (expected, reserved | kRestoreReady,
                                                       std::memory_order_acq_rel);
}

void AnamorphEngine::clearMatchNamespace() noexcept
{
    for (auto& m : abMemory) m = AbMatchMemory {};
    abRestoreSlot = -1;
    restoreOrigin = {};
    stashAb = stashNoRecord = false;
    stashOrigin = {};
    legacyReq &= ~(kReqAbSwitch | kReqSlotBits);
    takenMatchVisit = readMatchVisit = pendingMatchVisit = playedMatchVisit = {};
    matchVisitAwaitSeq = 0;
    matchVisitReady = false;
    matchRestrictionSlot = -1;
    matchNamespaceCut = true;
    loudness.setPublicationVisit (0);
}

// A take orders the parameter stores behind its completion. Keep authority
// separate from the lower-bit timing, particularly for a ready host tail.
AnamorphEngine::RequestTake AnamorphEngine::takeRequestWord() noexcept
{
    const auto word = duckRequest.exchange (0, std::memory_order_acquire);
    if (word == 0)
        return {};
    const int w = static_cast<int> (word & kReqLowerMask);
    const bool forget = (w & kReqAbForget) != 0;
    if (forget)
        clearMatchNamespace();

    const int seq = (w >> kReqSeqShift) & kReqSeqMask;
    const bool request = (w & (kReqDuck | kReqAbSwitch)) != 0;
    const bool bulk = request && seq != 0;
    const bool ready = (word & kReqAuthority) != 0;
    const auto visit = static_cast<std::uint32_t> ((word >> kReqVisitShift) & kReqVisitMask);
    const auto slotCode = static_cast<int> ((word >> kReqSelectedSlotShift) & 3);
    const int slot = slotCode >= 1 && slotCode <= kAbSlots ? slotCode - 1 : -1;
    if (ready || bulk)
    {
        takenMatchVisit = { visit, slot };
        matchVisitReady = ready;
        matchVisitAwaitSeq = ready ? 0 : seq;
    }

    if (request)
    {
        const int from = (w >> kReqFromShift) & kReqSlotMask;
        const int to = (w >> kReqToShift) & kReqSlotMask;
        if (! bulk)
        {
            if ((w & kReqDuck) != 0) legacyReq |= kReqDuck;
            if ((w & kReqAbSwitch) != 0)
            {
                const int source = (legacyReq & kReqAbSwitch) != 0 ? ((legacyReq >> kReqFromShift) & kReqSlotMask) : from;
                legacyReq = (legacyReq & ~kReqSlotBits) | kReqAbSwitch | (source << kReqFromShift) | (to << kReqToShift);
                if (forget) legacyReq |= kReqAbForget;
            }
        }
        else
        {
            awaitSeq = seq;
            if ((w & kReqAbSwitch) != 0)
            {
                if (! stashAb) stashFrom = from;
                stashTo = to;
                stashAb = true;
                stashNoRecord = stashNoRecord || forget;
                stashOrigin = { ! ready && slot >= 0, (word & kReqSameVisitSwitch) != 0 ? visit : 0 };
            }
            else if (stashOrigin.sameVisit != visit)
                stashOrigin.sameVisit = 0;
        }
    }
    if ((w & kReqDone) != 0)
    {
        const int done = (w >> kReqDoneShift) & kReqSeqMask;
        if (awaitSeq != 0 && done == awaitSeq)
        {
            awaitSeq = 0;
            startPending = true;
        }
        if (matchVisitAwaitSeq != 0 && done == matchVisitAwaitSeq)
        {
            matchVisitAwaitSeq = 0;
            matchVisitReady = true;
        }
    }
    return { bulk, ready || bulk };
}

void AnamorphEngine::bindMatchSnapshot (SnapshotTrust trust) noexcept
{
    if (! trust.authority || trust.installFence == 0)
    {
        readMatchVisit = {};
        return;
    }
    if (matchVisitReady)
    {
        readMatchVisit = takenMatchVisit;
        matchVisitReady = false;
    }
    // Terminal authority exhaustion still allows a completed ordinary switch
    // to carry its selected slot. It cannot carry an Apply visit.
    if (trust.installFence == kRestoreExhausted)
    {
        readMatchVisit.visit = 0;
        readMatchVisit.installFence = 0;
        return;
    }
    // Visits rise across restore and ordinary destination changes. A delayed descriptor
    // or carried snapshot older than the settled restore cannot describe this read.
    if (readMatchVisit.visit != 0 && readMatchVisit.visit < (trust.installFence & kRestoreVisitFloorMask))
        readMatchVisit = {};
    readMatchVisit.installFence = readMatchVisit.visit != 0 ? trust.installFence : 0;
}

bool AnamorphEngine::installMatchVisit (MatchVisit visit) noexcept
{
    if (playedMatchVisit == visit)
        return false;
    playedMatchVisit = visit;
    loudness.setPublicationVisit (0);
    if (matchNamespaceCut && visit.slot >= 0)
    {
        // The first installed destination after boot/Forget can carry the
        // existing live matcher policy if there is no remembered action.
        // A slot restore below proves its own owner independently.
        if (abRestoreSlot < 0)
            matchRestrictionSlot = visit.slot;
        matchNamespaceCut = false;
    }
    return true;
}

bool AnamorphEngine::startTakenRequests() noexcept
{
    bool force = false;
    if (legacyReq != 0)
    {
        force = takeRequests (legacyReq);
        legacyReq = 0;
    }
    if (startPending)
    {
        // The swap starts NOW, on a snapshot that holds all of its writes. Its A/B bookkeeping runs first,
        // against the state being left -- `p`: nothing new is adopted while a swap is awaited, though a duck
        // in flight at its request may land its own trusted target meanwhile -- and the forced duck follows.
        startPending = false;
        if (stashAb)
            switchAbSlots (stashFrom, stashTo, ! stashNoRecord, stashOrigin);
        stashOrigin = {};
        stashAb = stashNoRecord = false;
        force = true;
    }
    return force;
}

bool AnamorphEngine::takeRequests (int req) noexcept
{
    if ((req & kReqAbForget) != 0)
    {
        for (auto& m : abMemory) m = AbMatchMemory {};
        abRestoreSlot = -1;
    }
    if ((req & kReqAbSwitch) != 0)
        switchAbSlots ((req >> kReqFromShift) & kReqSlotMask, (req >> kReqToShift) & kReqSlotMask,
                       (req & kReqAbForget) == 0, {});
    return (req & kReqDuck) != 0;
}

void AnamorphEngine::switchAbSlots (int fromSlot, int toSlot, bool record, AbRestoreOrigin origin) noexcept
{
    const int from = juce::jlimit (0, kAbSlots - 1, fromSlot);
    const int to   = juce::jlimit (0, kAbSlots - 1, toSlot);
    // Record the slot being left, every answer read here, before this call adopts anything: the
    // published value, whether it is MEASURED -- the measure's confirmed answer, not merely
    // current: a flush's value is current only in the flush's own context -- and the state and
    // rate it was measured for. Not while a restore is still armed -- the engine never adopted the slot
    // that switch was going to, and the live result is still its source's, already recorded --
    // and not in the word that forgets (`record` false): the live result is the previous project's. Not
    // measured either while a duck before its bottom has made a measurement-input change live that only
    // that bottom will report (duckMeasDirty, retired there) -- the same rule prepare() applies --
    // and then no evidence: what the measure gathered describes the inputs before that change. A
    // record not measured otherwise carries the matcher's post-change evidence, which describes
    // exactly `p` (every change to it reset that evidence).
    const bool ownsSource = playedMatchVisit.slot == from && matchRestrictionSlot == from;
    if (abRestoreSlot < 0 && record && (! origin.processor || ownsSource))
    {
        AbMatchMemory& m = abMemory[from];
        const bool changeInFlight = switchState != SwitchState::Normal && duckMeasDirty;
        const auto publication = loudness.getPublication();
        m.gainDb = publication.gainDb;
        m.recoveryConfirmationPending = publication.recoveryConfirmationPending;
        m.measured = loudness.isResultMeasured() && ! changeInFlight;
        m.evidence = changeInFlight ? LoudnessMatch::Evidence {} : loudness.getEvidence();
        m.measuredFor = withPlayedVelvetDensity (p, velvet.getTargetDensity());   // the Density it played
        m.measuredAt = sr;   // a prime runs before its prepare: still the rate the result was measured at
    }
    abRestoreSlot = to;
    restoreOrigin = origin;
}

bool AnamorphEngine::restoreAbSlot (bool rearm) noexcept
{
    const int slot = abRestoreSlot;
    const auto origin = restoreOrigin;
    const AbMatchMemory& m = abMemory[slot];
    abRestoreSlot = -1;
    restoreOrigin = {};
    // An inherited A/B action can still restore the actual selected slot.
    // Matching input/gain bits alone cannot establish restriction ownership.
    jassert (origin.sameVisit == 0 || origin.sameVisit != playedMatchVisit.visit || slot == playedMatchVisit.slot);
    matchRestrictionSlot = origin.processor && slot == playedMatchVisit.slot ? slot : -1;
    if (! (m.gainDb > kNoInject + 1.0f))   // a NaN reading is not restored, as the injection never was
    {
        matchRestrictionSlot = -1;
        return false;
    }
    // The record describes this state only at the rate the engine runs at now (the K-weighting is a
    // function of the rate: a record from another rate is no measurement here, and one from this rate
    // still is, whatever rates came between) AND if the state adopted now reads the same measurement
    // inputs: a Copy onto the slot, an Oversampling change made on the other slot, or an edit the
    // engine had not yet adopted when the slot was left each fail that test. Then a measured record is
    // restored measured, and one that was not brings its evidence back to the measure (which publishes
    // the evidence's mean, measured, once it is a measurement). A record that fails the test is
    // restored not current, and its evidence -- about other inputs -- is dropped. Both sides carry the
    // Velvet Density they play: a non-finite one held through the visit is the same density, and one
    // another slot moved in between is not (ADR-0007, Note of 2026-09-26, the non-finite Velvet Density).
    const bool valid = juce::exactlyEqual (m.measuredAt, sr)
                    && ! measurementInputsDiffer (m.measuredFor, withPlayedVelvetDensity (p, velvet.getTargetDensity()));
    adoptRememberedMatch (m.gainDb, m.measured && valid, rearm, valid ? m.evidence : LoudnessMatch::Evidence {},
                          m.recoveryConfirmationPending);
    return true;
}

void AnamorphEngine::adoptRememberedMatch (float db, bool measured, bool rearm, LoudnessMatch::Evidence evidence,
                                           bool recoveryConfirmationPending) noexcept
{
    // The restored value describes the DESTINATION slot; the analysis still holds the source slot's
    // audio. When the two slots differ in anything the measurement reads, that analysis would drag
    // the restored value back toward the source for seconds (KI-030), so re-arm it: the result is
    // the slot's, the analysis starts on the slot's sound. Identical slots, and slots that differ
    // only after the tap (Output Gain, Level Match itself), keep a converged analysis (ADR-0007,
    // Amendment of 2026-09-24, F13(2) Q1). The re-arm answers where the ANALYSIS came from;
    // `measured` answers where the VALUE came from -- two questions, never one flag. A value that is not
    // measured comes back with its evidence (empty from a record that does not describe this state), and
    // the matcher decides what it publishes: the applied gain snaps to that.
    if (rearm) loudness.softReset();
    loudness.restoreResult (db, measured, evidence, recoveryConfirmationPending);
    matchPresentationHeld = false;
    matchGainSmooth.setCurrentAndTargetValue (juce::Decibels::decibelsToGain (loudness.getMatchGainDb()));
}

void AnamorphEngine::copyContinuous (EngineParameters& dst, const EngineParameters& src) noexcept
{
    // Ordinary ducks defer only the controls adopted at their bottom. Bypass and
    // Multiband Enable own independent crossfades and remain live here, including
    // when a pulse returns before this duck finishes. Forced swaps never call
    // this merge: adoptSnapshot defers their entire destination until the bottom.
    // pendingP still records the latest whole snapshot. Its ordinary bottom
    // adopts those live targets without snapping or restarting their ramps.
    const auto cm = dst.channelMode; const auto ms = dst.monoSum; const auto sw = dst.swapLR;
    const auto md = dst.msMode;      const auto so = dst.solo;    const auto al = dst.algorithm;
    const auto hs = dst.haasSide;    const auto dm = dst.dimMode;
    const auto nb = dst.mbBands;
    const auto mm = dst.monoMakerEnable; const auto ov = dst.oversample;
    const auto ag = dst.autoGainMatch;

    dst = src;

    dst.channelMode = cm; dst.monoSum = ms; dst.swapLR = sw; dst.msMode = md; dst.solo = so;
    dst.algorithm = al;   dst.haasSide = hs; dst.dimMode = dm;
    dst.mbBands = nb;
    dst.monoMakerEnable = mm; dst.oversample = ov; dst.autoGainMatch = ag;
}

void AnamorphEngine::setParameters (const EngineParameters& np) noexcept
{
    adoptSnapshot (np, acquireForEarlierSnapshot());
}

void AnamorphEngine::primeSnapshot (const EngineParameters& np, SnapshotTrust trusted) noexcept
{
    // A bulk swap is being written, or this snapshot may predate its completion (ADR-0057): the prime
    // keeps the state it has, and the swap starts, ducked, at the first adoption that reads it complete.
    if (! trusted.dsp)
        return;
    bindMatchSnapshot (trusted);
    primeMeasChanged = primeMeasChanged || measurementChangeFrom (np);
    (void) startTakenRequests();   // a swap the prime takes: its A/B bookkeeping; its duck dropped, as always
    p = np;
    pendingP = np;
    pendingMatchVisit = readMatchVisit;
    installMatchVisit (pendingMatchVisit);
}

void AnamorphEngine::adoptSnapshot (const EngineParameters& np, SnapshotTrust trusted) noexcept
{
    // FROZEN (ADR-0057). A bulk swap is being written, or this snapshot may have been read before its
    // completion was taken: nothing read now is adopted -- no live edit, no duck entry, no new target.
    // The state already adopted plays on, and a duck already in flight lands on its own target, which a
    // trusted snapshot set. Real-time bound: two takes and a few branches; nothing waits.
    if (! trusted.dsp)
        return;
    bindMatchSnapshot (trusted);

    // A bulk swap (A/B, preset, undo) asks for a masking duck even when only
    // continuous controls move, and -- crucially -- is applied ENTIRELY at the
    // silent bottom (continuous included, smoothers snapped) so NOTHING can pop
    // mid-fade, not even an un-smoothed control or the Level-Match re-injection
    // (#1, 0.6.4/0.6.5 feedback). It starts here, on a snapshot that holds every one of
    // its writes (ADR-0057), so that bottom adopts the complete destination.
    // The same word carries the A/B switch (requestAbSwitch), applied first against the state being
    // left (ADR-0007, Amendment of 2026-09-25, A/B provenance).
    const bool forceDuck = startTakenRequests();

    // Begin (or re-begin) a forced duck: mark it forced and latch the dry-fill
    // decision against the state being heard RIGHT NOW (getLatencySamples() tracks
    // the latched p.oversample; since ADR-0034 that -- not the wrap's engagement --
    // is what the number follows, so a swap that merely crosses the Drive threshold
    // with a factor selected is latency-NEUTRAL and now KEEPS its dry fill where it
    // used to dip to silence). dryDuckLat is fixed for this duck -- the state heard
    // through its fade-out equals the one heard through its fade-in, so a single
    // read offset is valid and can never jump mid-fade. Dry-fill is engaged only
    // when the swap keeps the reported latency (else the offset would step by the
    // latency delta at full dry weight; the host is re-aligning its PDC anyway).
    // Called at every FRESH fade-out entry, so a second swap never inherits the
    // previous swap's stale dryDuck/dryDuckLat.
    auto beginForcedDuck = [this] (const EngineParameters& target)
    {
        pendingForced = true;
        dryDuckLat    = getLatencySamples();
        dryDuck       = (predictLatency (target) == dryDuckLat);
        // Present the fill at the output-stage level being heard RIGHT NOW
        // (Output Gain -- or the Match gain that replaces it -- and Output
        // Balance), latched for the duck's lifetime like dryDuckLat: the
        // smoothers snap at the silent bottom where the fill carries full
        // weight, so a live gain would step there. Without this the fill
        // played the raw ring at unity and burst in up to |Output Gain| dB
        // louder than the surrounding audio (undo/redo Mix toggle at -24 dB).
        const float fg = p.autoGainMatch ? matchGainSmooth.getCurrentValue()
                                         : outGainSmooth.getCurrentValue();
        const float fb = outBalanceSmooth.getCurrentValue();
        dryDuckGainL = fg * ((fb > 0.0f) ? (1.0f - fb) : 1.0f);
        dryDuckGainR = fg * ((fb < 0.0f) ? (1.0f + fb) : 1.0f);
    };

    if (switchState == SwitchState::Normal)
    {
        if (forceDuck)
        {
            // Keep the OLD state live through the fade-out; swap it all at the bottom.
            pendingP = np;
            pendingMatchVisit = readMatchVisit;
            pendingAlgoReset = (np.algorithm != p.algorithm);
            beginForcedDuck (np);
            duckMeasDirty = false;           // nothing goes live on a forced duck
            switchState = SwitchState::FadeOut;
        }
        else if (discreteDiffers (np, p))
        {
            // A Drive move across 0.01 dB no longer reaches here at all: the OS-path
            // swap it causes is a crossfade in process(), not a discrete change, so
            // an ordinary knob move opens no duck of any kind. What is left here is
            // the genuinely discrete set -- routing, algorithm, band count, the OS
            // FACTOR -- and it keeps its duck-to-silence behaviour unchanged.
            pendingP = np;
            pendingMatchVisit = readMatchVisit;
            pendingAlgoReset = (np.algorithm != p.algorithm);
            duckMeasDirty = measurementChangeFrom (np); // before the copy hides it (ADR-0007)
            copyContinuous (p, np);          // knobs respond immediately
            dryDuck = false;                 // ordinary discrete duck: duck-to-silence (unchanged)
            switchState = SwitchState::FadeOut;
            updateDerived();
        }
        else
        {
            // Steady-state no-change gate (Wave 5): during normal playback the
            // wrapper rebuilds and hands in a snapshot EVERY block; when it is
            // bit-identical to the adopted state, re-adopting it and re-running
            // updateDerived (2 decibelsToGain pow calls + ~25 module setters +
            // ~12 smoother-target stores, all producing the already-set values)
            // is pure per-block waste. updateDerived's one non-pure input --
            // loudness.getMatchGainDb() for the matchGainSmooth target -- is
            // re-applied FRESH by process() every block (the matchTarget
            // refresh), so skipping it here loses nothing. Bitwise field
            // compare: an unchanged snapshot (even a pathological NaN one)
            // behaves exactly as its previous block did.
            if (! sameParameters (np, p))
            {
                if (measurementChangeFrom (np)) loudness.inputsChanged(); // a live edit (ADR-0007)
                p = np;                      // continuous-only change
                updateDerived();
            }
            // Equal parameters can still be a different program visit.
            installMatchVisit (readMatchVisit);
        }
    }
    else
    {
        // Mid-duck: remember the latest target.
        pendingP = np;
        pendingMatchVisit = readMatchVisit;
        if (switchState == SwitchState::FadeIn && (forceDuck || discreteDiffers (np, p)))
        {
            // A new discrete change (or a forced bulk swap) arrived as we were
            // fading back in: duck again. pendingForced was cleared at the previous
            // bottom, so this duck's forced-ness is exactly the new forceDuck.
            pendingAlgoReset = (np.algorithm != p.algorithm);
            if (forceDuck) beginForcedDuck (np);      // re-latch against the state heard now
            else         { pendingForced = false; dryDuck = false; } // ordinary discrete re-duck
            duckMeasDirty = false;                    // a fresh fade-out; the copy below marks it
            switchState = SwitchState::FadeOut;
        }
        else if (pendingForced)
        {
            // Still fading on a forced duck and the target moved (a retarget during
            // fade-out, or a forced swap during fade-out). Only TIGHTEN dry-fill: a
            // new target that turns the swap latency-crossing disables it; never
            // re-enable mid-fade (that would jump the offset) and never move
            // dryDuckLat (its L_out is fixed for the duck).
            dryDuck = dryDuck && (predictLatency (pendingP) == dryDuckLat);
        }
        else if (forceDuck)
        {
            // A forced bulk swap arrived while an ORDINARY duck is still fading
            // OUT (the FadeIn case re-ducks above; a forced fade-out is the tighten
            // branch). The request was already consumed from duckRequest, so it
            // must be captured here or the swap would finish with normal-duck
            // semantics: no wholesale swap at the bottom, no smoother snap, no
            // clean-slate reset -- stale delay-line/oversampler contents would
            // replay as the fade lifts (the A/B "weird sound" this path exists to
            // prevent). Upgrade the in-flight duck in place: same fade, forced
            // bottom. Dry-fill stays OFF -- it was never on for this duck (ordinary
            // entries set dryDuck = false) and engaging it mid-fade would step the
            // fill in at the current dry weight, the same no-mid-fade-enable rule
            // as the tighten above; this narrow window keeps plain duck-to-silence.
            pendingForced = true;
            dryDuck       = false;
        }
        else
        {
            // ORDINARY DUCK, RETARGETED DURING THE FADE-OUT (R4, Part 6). This is
            // the fourth path into `pendingP` and the only one that used to leave
            // `pendingAlgoReset` alone. The other three -- the forced entry
            // (src/dsp/AnamorphEngine.cpp:1113), the discrete entry
            // (src/dsp/AnamorphEngine.cpp:1127) and the FadeIn re-arm
            // (src/dsp/AnamorphEngine.cpp:1167) -- all recompute
            // it; this one did not, because the re-arm guard above tests
            // `switchState == FadeIn` and a change arriving during FADE-OUT
            // therefore falls straight through to `pendingP = np` at the top.
            //
            // So a sequence that is entirely ordinary --
            //     block N    : change the band count   -> duck opens, flag = false
            //     block N+1  : change the algorithm    -> pendingP retargeted
            // -- reached the silent bottom, adopted the new algorithm with
            // `p = pendingP` (src/dsp/AnamorphEngine.cpp:1706) and skipped `haas/velvet/chorus.reset()`
            // because the flag still described the FIRST change. The incoming
            // algorithm then started on the outgoing one's delay-line and LFO
            // state. Measured, 400 Hz through an 18 ms Haas line at 48 kHz:
            // Haas -> Chorus produced a worst step of 0.1335 against 0.1026 for
            // the identical end state reached by the entry route (1.30x), and
            // Haas -> Dimensional 0.0525 against 0.0455 (1.15x). With this line
            // in place both routes are BIT-IDENTICAL, which is what identifies
            // the flag -- not the arrival timing -- as the whole of the
            // difference. Haas -> Velvet was already identical either way.
            //
            // The recompute is the same expression the other three use, against
            // the same reference (`p`, the state still being heard). This branch
            // is reached only with an ordinary duck in flight: a forced one takes
            // the `pendingForced` tighten above, a new forced request the upgrade
            // above it, and a FadeIn re-arm the branch above that -- each of which
            // sets the flag itself. It is also reached from FadeIn when nothing
            // discrete differs, where the bottom has already passed and the flag
            // is false; writing false again is a no-op there.
            pendingAlgoReset = (np.algorithm != p.algorithm);
        }

        // A forced swap defers everything to the silent bottom; otherwise keep
        // continuous controls live during the duck.
        if (! pendingForced)
        {
            const bool heard = measurementChangeFrom (np);
            duckMeasDirty = duckMeasDirty || heard;           // heard mid-duck (ADR-0007)
            if (heard) loudness.inputsChanged();   // live now; in a fade-IN no bottom follows to report it
            copyContinuous (p, np);
            updateDerived();
        }
    }
}

// Snap every continuous smoother except the Level-Match gain straight to its (new)
// target. Called where it is inaudible: the silent bottom of a forced duck -- so the
// post-fade-in state is already settled and a big change of any snapped control never
// swells (#1) -- prepare(), and a host reset() that completes a forced swap in flight in
// the bottom's place. The Level-Match gain is ADR-0007's (see the note at the end).
void AnamorphEngine::snapSmoothers() noexcept
{
    auto snap = [] (juce::SmoothedValue<float>& s) { s.setCurrentAndTargetValue (s.getTargetValue()); };
    snap (widthSmooth);   snap (mixSmooth);        snap (outGainSmooth);
    snap (balanceSmooth); snap (outBalanceSmooth); snap (driveSmooth); snap (driveBlendSmooth);
    snap (polLSmooth);    snap (polRSmooth);
    // Snap the Bypass crossfade too, so a forced swap that also flips Bypass lands bit-exact
    // (1 -> true bypass, 0 -> processed) at the silent duck bottom rather than ramping (#8).
    snap (bypassBlend);
    // Same for the Multiband Enable crossfade: a forced swap that flips it lands settled.
    snap (mbEnableBlend);
    // The OS-path crossfade is deliberately NOT snapped here. snapSmoothers() runs
    // from the duck bottom, which is BEFORE the OS stage sets `osBlend`'s target for
    // the adopted state -- so snapping would land it on the outgoing target and the
    // stage would immediately start a fresh blend anyway (measured: no change at
    // all). The forced-swap branch settles it explicitly instead, where the new `p`
    // is already in force.
    // matchGainSmooth is NOT snapped here: its target is fresh only after this block's
    // loudness.process, so a Match-on bottom that changes nothing the measurement reads lands
    // it there instead (measChangedAtBottom; ADR-0007, Amendment 2026-09-24). An A/B injection
    // lands it at the bottom, a silence->audio edge and a kept re-prepare (prepare()) too; else it glides.
}

// The oversampler for the SELECTED FACTOR, or nullptr when no factor is selected.
// It carries no engagement gate of its own since 0.9.7 -- whether the wrap RUNS
// this block is `osRunning`, decided by the crossfade in process(), and the caller
// applies it. `p.oversample` is discrete, so this can only change at a silent duck
// bottom or a reset.
LaneOversampling* AnamorphEngine::currentOversampler() noexcept
{
    switch (p.oversample)
    {
        case OversampleFactor::x2: return os2.get();
        case OversampleFactor::x4: return os4.get();
        case OversampleFactor::x8: return os8.get();
        default:                   return nullptr;
    }
}

// THE LATENCY OF A FACTOR, NOT OF A PARAMETER STATE (ADR-0034). Both accessors
// read the oversampling SELECTION and nothing else -- deliberately NOT
// `osEngaged` / `osActiveFor`, which say whether the wrap is RUNNING. Those two
// questions used to share one answer, and that is precisely the defect: with a
// factor selected, Drive crossing 0.01 dB or Algorithm crossing into a mod
// algorithm moved the reported PDC between 0 and the factor's latency, and hosts
// answer a latency change by restarting the graph -- heard as a dropout on an
// ordinary knob move. The wrap is still skipped in that state (the CPU saving is
// untouched); `osCompDelayBuffer` supplies its delay instead, so the chain really
// does carry this number whenever the factor is selected. Latched, because
// `oversample` is a discrete control: it changes only at a silent duck bottom or
// in reset(), never mid-block.
static int osLatencyFor (OversampleFactor f,
                         const std::atomic<int>& l2,
                         const std::atomic<int>& l4,
                         const std::atomic<int>& l8) noexcept
{
    switch (f)
    {
        case OversampleFactor::x2: return l2.load (std::memory_order_relaxed);
        case OversampleFactor::x4: return l4.load (std::memory_order_relaxed);
        case OversampleFactor::x8: return l8.load (std::memory_order_relaxed);
        case OversampleFactor::Off:
        default:                   return 0;
    }
}

int AnamorphEngine::getLatencySamples() const noexcept
{
    return osLatencyFor (p.oversample, latency2, latency4, latency8);
}

int AnamorphEngine::predictLatency (const EngineParameters& e) const noexcept
{
    return osLatencyFor (e.oversample, latency2, latency4, latency8);
}

void AnamorphEngine::updateDerived()
{
    driveActive = p.driveDb > 0.01f;
    // Pre-gain for the waveshaper, plus a separate 0..1 blend that crossfades
    // from the clean signal over the first ~2 dB. This makes Drive identity at
    // 0 dB and removes the step that used to click when Drive first engaged
    // (feedback #13) -- the peak-preserving makeup is only mixed in gradually.
    driveSmooth.setTargetValue (juce::Decibels::decibelsToGain (juce::jmax (0.0f, p.driveDb)));
    driveBlendSmooth.setTargetValue (juce::jlimit (0.0f, 1.0f, p.driveDb / 2.0f));

    // Unified widening intensity -> every algorithm is identity at amount 0.
    // Each algorithm smooths the amount internally (click-free, #1).
    haas.setAmount   (p.algoAmount);
    velvet.setAmount (p.algoAmount);
    chorus.setAmount (p.algoAmount);
    haas.setDelayMs (p.haasDelayMs);
    // Haas side now means the PERCEIVED side (precedence): the sound leans to the
    // chosen side, so we delay the OPPOSITE channel (feedback #25).
    haas.setSide (p.haasSide == HaasSide::Left);
    velvet.setDensity (p.velvetDensity);

    polLSmooth.setTargetValue (p.polarityL ? -1.0f : 1.0f);
    polRSmooth.setTargetValue (p.polarityR ? -1.0f : 1.0f);

    if (p.algorithm == Algorithm::Chorus)
    {
        chorus.setVoice (ChorusEngine::Voice::Chorus);
        chorus.setRate  (p.chorusRate);
        chorus.setDepth (p.chorusDepth);
    }
    else if (p.algorithm == Algorithm::Dimensional)
    {
        chorus.setVoice (ChorusEngine::Voice::Dimensional);
        chorus.setDimMode (p.dimMode);
    }

    multiband.setBandCount (p.mbBands);
    multiband.setCrossovers (p.mbFreqLow, p.mbFreqMid, p.mbFreqHigh);
    multiband.setWidths (p.mbWidthLow, p.mbWidthMid, p.mbWidthHiMid, p.mbWidthHigh);

    // Band Solo is a post-everything MONITOR: the SoloMonitor mirrors the Multiband's
    // band split (same count + crossovers) so soloing band b auditions exactly band b
    // of the FINAL output. The solo mask itself is read per block in process().
    soloMonitor.setBandCount (p.mbBands);
    soloMonitor.setCrossovers (p.mbFreqLow, p.mbFreqMid, p.mbFreqHigh);

    monoMaker.setFrequency (p.monoMakerFreq);

    widthSmooth     .setTargetValue (p.width);
    mixSmooth       .setTargetValue (p.mix);
    balanceSmooth   .setTargetValue (p.inputBalance);
    outBalanceSmooth.setTargetValue (p.outputBalance);
    outGainSmooth   .setTargetValue (juce::Decibels::decibelsToGain (p.outputGainDb));
    if (! p.autoGainMatch)
        matchPresentationHeld = false;
    if (! matchPresentationHeld)
        matchGainSmooth.setTargetValue (p.autoGainMatch
            ? juce::Decibels::decibelsToGain (loudness.getMatchGainDb())
            : 1.0f);
    bypassBlend     .setTargetValue (p.bypass ? 1.0f : 0.0f); // click-free Bypass crossfade
    mbEnableBlend   .setTargetValue (p.mbEnable ? 1.0f : 0.0f); // click-free Multiband Enable crossfade
}

// ---------------------------------------------------------------------------
void AnamorphEngine::applyInputConditioning (float* L, float* R, int n) noexcept
{
    // Settled identity fast path (H10, 0.8.9): in the default routing (Stereo,
    // no swap, no M/S, no mono-sum) with the balance smoother settled at
    // exactly 0 (-> gL = gR = 1) and both polarity smoothers settled at
    // exactly +1, every sample computes l = L[i] * 1 * 1 -- a bitwise
    // identity -- and a settled SmoothedValue::getNextValue() is
    // mutation-free, so skipping the loop is state-identical. Exact
    // compares, no epsilon (the S4 idiom); any smoothing or non-default
    // routing keeps the exact per-sample path.
    if (p.channelMode == ChannelMode::Stereo && ! p.swapLR && ! p.msMode && ! p.monoSum
        && ! balanceSmooth.isSmoothing() && ! (std::abs (balanceSmooth.getCurrentValue()) > 0.0f)
        && ! polLSmooth.isSmoothing() && ! (std::abs (polLSmooth.getCurrentValue() - 1.0f) > 0.0f)
        && ! polRSmooth.isSmoothing() && ! (std::abs (polRSmooth.getCurrentValue() - 1.0f) > 0.0f))
        return;

    for (int i = 0; i < n; ++i)
    {
        float l = L[i], r = R[i];

        switch (p.channelMode)
        {
            case ChannelMode::LeftOnly:  r = 0.0f; break;   // keep L, kill R
            case ChannelMode::RightOnly: l = 0.0f; break;   // keep R, kill L
            case ChannelMode::Stereo:    default: break;
        }

        // Swap acts on the raw input channels: L/R, or Mid<->Side when M/S is on.
        if (p.swapLR) { const float t = l; l = r; r = t; }

        // Advance the per-sample smoothers exactly once, whatever the routing.
        const float b  = balanceSmooth.getNextValue();   // centre = unity, turning attenuates the far side
        const float gL = (b > 0.0f) ? (1.0f - b) : 1.0f;
        const float gR = (b < 0.0f) ? (1.0f + b) : 1.0f;
        const float pL = polLSmooth.getNextValue();      // smoothed polarity sign, ramps +1<->-1 (no click)
        const float pR = polRSmooth.getNextValue();

        if (p.msMode)
        {
            // M/S DECODER (feedback #6): the input IS Mid/Side (Ch1 = Mid, Ch2 =
            // Side). Balance and Polarity act on Mid & Side IN the M/S domain
            // (#12/#13), then we decode to L/R, and only THEN does Mono sum the
            // decoded L/R (#14).
            l *= gL; r *= gR;                  // balance Mid vs Side
            l *= pL; r *= pR;                  // polarity of Mid / Side
            // Decode with the power-preserving 1/sqrt2 convention so the level is
            // balanced and clip-safe (reverted from the louder M+S form, #9).
            const float le = (l + r) * 0.70710678f, re = (l - r) * 0.70710678f;
            l = le; r = re;
            if (p.monoSum) { const float m = (l + r) * 0.5f; l = m; r = m; }
        }
        else
        {
            // L/R domain: Mono first so Balance still pans the summed signal (#14),
            // then Balance and Polarity on L/R.
            if (p.monoSum) { const float m = (l + r) * 0.5f; l = m; r = m; }
            l *= gL; r *= gR;                  // balance L vs R
            l *= pL; r *= pR;                  // polarity of L / R
        }

        L[i] = l; R[i] = r;
    }
}

// Rational tanh for the drive waveshaper (H3, Wave 2). Odd minimax rational
// x*P(x^2)/Q(x^2) (degree 9/8, coefficients fitted for RELATIVE error over
// [0, 9.2]) replacing the two per-sample libm tanh calls (~55 % of every
// oversampling delta; their internal range reduction owned 35.8 % of engine
// branch mispredicts). Call-free straight-line arithmetic; the two clamps
// compare against fixed thresholds that real audio essentially never crosses,
// so their branches stay predicted (GCC keeps the loop scalar without
// fast-math -- measured 15.2 -> 3.9 ns/sample, 3.9x, on the kernel bench;
// packed 4/8-wide would need intrinsics and is left for a future round).
// Properties the drive stage relies on, all verified against double std::tanh
// on a 4M-point sweep: exact 0 at 0 (identity-at-silence), hard saturation to
// exactly +/-1 beyond the clamp (never overshoots full scale), odd symmetry,
// max relative error 3.5e-7 (~3 ulp; class B per the Round-2 report), and
// peak preservation within 1 ulp when paired with the same-kernel makeup
// 1/driveTanh(g). Using the SAME kernel for the makeup keeps full-scale
// mapping exact by construction: driveTanh(g*1) * (1/driveTanh(g)) == 1.
static inline float driveTanh (float x) noexcept
{
    x = juce::jlimit (-9.2f, 9.2f, x);
    const float t = x * x;
    const float num = (((1.30678566e-08f * t + 2.04071515e-05f) * t
                        + 3.48355893e-03f) * t + 1.33709871e-01f) * t + 1.0f;
    const float den = (((7.66062875e-07f * t + 3.26578727e-04f) * t
                        + 2.58314903e-02f) * t + 4.67043060e-01f) * t + 1.0f;
    return juce::jlimit (-1.0f, 1.0f, x * (num / den));
}

bool AnamorphEngine::processNonlinearRegion (float* L, float* R, int n, double rate,
                                             bool runMod, int envStride) noexcept
{
    // Run the drive maths while Drive is engaged OR while the blend is still
    // gliding back to zero, so disengaging Drive fades out instead of stepping.
    if (driveActive || driveBlendSmooth.isSmoothing())
    {
        // At exact blend=1, retain finite saturation rather than subtracting
        // and re-adding the input. Invalid operands keep the original path
        // so the existing final-output self-heal can still observe them.
        const auto driveSample = [] (float input, float saturated, float blend) noexcept
        {
            if (juce::exactlyEqual (blend, 1.0f) && std::isfinite (input) && std::isfinite (saturated))
                return saturated;
            return input + blend * (saturated - input);
        };
        // Smoothed tanh drive with PEAK-preserving makeup (1/tanh(g)): a
        // full-scale input still maps to full scale, so driving harder adds
        // saturation/density without dropping the level (feedback #23). The blend
        // crossfades from the clean signal so 0 dB is identity (feedback #13).
        if (! driveSmooth.isSmoothing() && ! driveBlendSmooth.isSmoothing())
        {
            // Settled: g and blend are constants for the whole block (a settled
            // SmoothedValue returns its target without mutating), so the makeup
            // 1/tanh(g) is too -- computed once instead of per sample (S6a);
            // any glide takes the original per-sample path below untouched.
            const float g     = juce::jmax (1.0f, driveSmooth.getNextValue());
            const float blend = driveBlendSmooth.getNextValue();
            const float c = 1.0f / driveTanh (g);
            // One channel per pass: every sample is independent, so splitting
            // the interleaved loop is bit-identical -- and it removes the L/R
            // aliasing question that blocked auto-vectorizing the kernel.
            for (float* ch : { L, R })
                for (int i = 0; i < n; ++i)
                {
                    const float s = driveTanh (g * ch[i]) * c;
                    ch[i] = driveSample (ch[i], s, blend);
                }
        }
        else if (envStride <= 1)
        {
            for (int i = 0; i < n; ++i)
            {
                const float g     = juce::jmax (1.0f, driveSmooth.getNextValue());
                const float blend = driveBlendSmooth.getNextValue();
                const float c = 1.0f / driveTanh (g);
                const float sl = driveTanh (g * L[i]) * c;
                const float sr2 = driveTanh (g * R[i]) * c;
                L[i] = driveSample (L[i], sl, blend);
                R[i] = driveSample (R[i], sr2, blend);
            }
        }
        else
        {
            // OS-path crossfade only. One envelope step per BASE sample, held across
            // the oversampled group: the ramp then advances at the same wall-clock
            // rate as the base-rate path's, which is what makes the two paths
            // mixable. Ticking per OVERSAMPLED sample -- what the loop above does,
            // correctly, when it is the only path running -- would run the ramp
            // `factor` times faster here, and the two paths would diverge by however
            // far it had got. Measured before this branch, on an instantaneous
            // 0 -> 6 dB step, as a multiple of the settled sample-to-sample step:
            // 2.0x at 2x, 4.0x at 4x, 7.3x at 8x -- scaling with the factor.
            float g = 1.0f, blend = 0.0f, c = 1.0f;
            int hold = 0;
            for (int i = 0; i < n; ++i)
            {
                if (hold == 0)
                {
                    g     = juce::jmax (1.0f, driveSmooth.getNextValue());
                    blend = driveBlendSmooth.getNextValue();
                    c     = 1.0f / driveTanh (g);
                    hold  = envStride;
                }
                --hold;
                const float sl  = driveTanh (g * L[i]) * c;
                const float sr2 = driveTanh (g * R[i]) * c;
                L[i] = driveSample (L[i], sl, blend);
                R[i] = driveSample (R[i], sr2, blend);
            }
        }
    }

    if (runMod && isModAlgorithm (p.algorithm))
    {
        chorus.setWorkingRate (rate, sr);
        return chorus.processBlock (L, R, n);
    }
    return false;
}

// Scan the exponent without branching over ordinary audio. Scrubbing to zero
// is restricted to invalid samples that would otherwise enter recursive state.
static bool hasNonFiniteWet (const float* samples, int count) noexcept
{
    constexpr uint32_t exponent = 0x7f800000u;
    uint32_t worst = 0;
    for (int i = 0; i < count; ++i)
    {
        const auto field = std::bit_cast<uint32_t> (samples[i]) & exponent;
        worst = worst > field ? worst : field;
    }
    return worst == exponent;
}

static bool scrubWetOutput (float* samples, int count) noexcept
{
    if (! hasNonFiniteWet (samples, count))
        return false;
    for (int i = 0; i < count; ++i)
        if (! std::isfinite (samples[i]))
            samples[i] = 0.f;
    return true;
}

// ---------------------------------------------------------------------------
// ANAMORPH_NONBLOCKING IS REPEATED HERE, on the definition, and not only on the
// declaration in the header. Clang merges function effects across
// redeclarations, so the enforcement reached this body either way -- the
// seeded-allocation run that aborts at exit 43 from inside it proves that. Two
// things are wrong with relying on the merge. It is a compiler behaviour rather
// than a property of this code, and `-Wfunction-effect-redeclarations` exists
// precisely because Clang reserves the right to complain about the split; a
// future major tightening it would surface a new first-party diagnostic in the
// `linux-clang` warning gate, for a file that had not changed. And a reader of
// this translation unit, which is where the DSP chain actually lives, saw no
// sign that the body is under a realtime contract at all. The macro is inert on
// every compiler that lacks the attribute and changes no codegen on the one that
// has it (ADR-0029 Evidence), so saying it twice costs nothing.
void AnamorphEngine::process (juce::AudioBuffer<float>& buffer) noexcept ANAMORPH_NONBLOCKING
{
    const int n = buffer.getNumSamples();
    if (buffer.getNumChannels() < 2 || n <= 0) return;
    bool validVisitPass = false;

    // A host can exceed its prepared maximum block size (JUCE defines
    // samplesPerBlock as a hint). Split oversized buffers to stay within
    // the prepared scratch and oversampler capacity. Each slice uses the
    // same path as a conforming host block. AudioBuffer views use preallocated
    // pointers and stack storage only (two channels).
    if (n > maxBlock)
    {
        for (int start = 0; start < n; start += maxBlock)
        {
#if defined (ANAMORPH_DSP_TEST_SLICE_OBSERVER)
            if (start != 0 && testBetweenSlices != nullptr)
                testBetweenSlices (*this, testBetweenSlicesContext);
#endif
            float* slicePtrs[2] = { buffer.getWritePointer (0) + start,
                                    buffer.getWritePointer (1) + start };
            juce::AudioBuffer<float> slice (slicePtrs, 2, juce::jmin (maxBlock, n - start));
            processSlice (slice, validVisitPass);
        }
    }
    else
        processSlice (buffer, validVisitPass);

    // Commit only after the final output and observation disposition of the
    // entire host buffer. Earlier internal slices cannot expose a new visit.
    if (playedMatchVisit.visit != 0)
    {
        const auto installed = matchInstallFence.load (std::memory_order_acquire);
        if (installed != (playedMatchVisit.installFence | kRestoreReady))
            loudness.setPublicationVisit (0);
        else if (validVisitPass)
            loudness.setPublicationVisit (playedMatchVisit.visit);
    }
}

void AnamorphEngine::processSlice (juce::AudioBuffer<float>& buffer, bool& validVisitPass) noexcept
{
    const int n = buffer.getNumSamples();
    float* L = buffer.getWritePointer (0);
    float* R = buffer.getWritePointer (1);

    // Set at a duck bottom that turns Level Match on while changing nothing its measurement
    // reads (ADR-0007, Amendment 2026-09-24); consumed right after this block's loudness.process,
    // where the applied gain is landed on the value just published. Block-local: the bottom and
    // the level-match stage run in the same call with no return between them.
    bool landMatchAfterMeasure = false;
    // Set at a duck bottom when the switch changes anything the Level-Match measurement reads --
    // adopted there, or made live during an ordinary duck's fade-out (duckMeasDirty). One answer,
    // two consumers: the Case-A landing above needs it false, and an A/B injection consumed in the
    // same block re-arms the analysis when it is true (ADR-0007, Amendment of 2026-09-24, F13(2)).
    bool measChangedAtBottom = false;

    // ---- Click-free switch machine: once the duck has reached silence, adopt
    //      the deferred discrete change (clearing stale algorithm tails) and
    //      fade back in. Pure continuous edits never enter here (#10 / #11). ----
    if (switchState == SwitchState::FadeOut && switchPhase <= 0.0f)
    {
        const bool procChanged = processingDiffers (pendingP, p);
        measChangedAtBottom = duckMeasDirty || measurementChangeFrom (pendingP);
        if (measChangedAtBottom) loudness.inputsChanged();   // a restore below: current only if measured
        // The duck's live change is REPORTED here, so its flag retires here: this bottom reads it through
        // measChangedAtBottom, and from now on the result's currency -- or a restore's provenance -- carries it.
        // Left set, it outlived its report into the fade-in, where a same-rate re-prepare, a host reset and an
        // A/B record each read it as a change still in flight and discarded a measured restore (ADR-0007, Note
        // of 2026-09-26, the duckMeasDirty lifecycle). A live edit during the fade-in reports itself.
        duckMeasDirty = false;
        // An engage that changes only the gain STARTS at the published value, current or not: the matcher
        // runs with Level Match off too, so that value is what Level Match on throughout publishes here.
        // Currency governs what a result is carried into (a re-prepare, an A/B record), not this landing
        // (ADR-0007, Note of 2026-09-25, stale engage). Not when the measure re-arms here, or when what it
        // reads changes across the switch or went live in an ordinary duck (duckMeasDirty): Case B.
        landMatchAfterMeasure = ! p.autoGainMatch && pendingP.autoGainMatch && ! procChanged
                             && ! measChangedAtBottom;
        // A change to the Multiband topology (band added/removed, or the module
        // toggled) needs its crossover filters cleared, captured before p is moved.
        const bool mbStructuralChange = (pendingP.mbBands != p.mbBands)
                                     || (pendingP.mbEnable != p.mbEnable);
        // (Bypass is no longer handled here -- it is a continuous output crossfade with
        //  the chain always running, so there is never any stale bypass state to clear.)
        // Compare the incoming OS path against what was actually RUNNING (the
        // latch) -- p's driveDb was already overwritten by copyContinuous.
        // Only a FACTOR change now reaches this: engaging/disengaging the wrap is a
        // crossfade and never opens a duck. A factor change moves the reported
        // latency and swaps to a different filter, so both the oversamplers and the
        // stand-in ring are restarted here, at silence.
        const bool osPathChanged = pendingP.oversample != p.oversample;
        p = pendingP;
        if (installMatchVisit (pendingMatchVisit))
            validVisitPass = false;
        if (pendingAlgoReset) { haas.reset(); velvet.reset(); chorus.reset(); pendingAlgoReset = false; }
        if (osPathChanged)
        {
            // The incoming oversampler -- and the chorus, which runs at the OS
            // rate -- still hold audio from the last time that path ran. Left
            // alone it replays as a garbled burst right as the duck fades back
            // in, which is the "weird sound" on an Oversampling switch (#3).
            if (os2) os2->reset();
            if (os4) os4->reset();
            if (os8) os8->reset();
            chorus.reset();
            // The stand-in ring is the other half of this swap -- the delay moves
            // between the wrap and the ring here -- so it holds audio from the last
            // time IT ran for exactly the same reason, and would replay it as the
            // duck lifts. Clearing at the silent bottom is inaudible, and the ring
            // refills within `lat` samples (4-6), far inside the ~28 ms fade-in.
            osCompDelayBuffer.clear();
            osCompDelayWrite = 0;
            // AND LAND THE PATH CROSSFADE ON THE STATE JUST ADOPTED. `osBlend` is a
            // crossfade between two paths that ADR-0034 made sample-aligned; a FACTOR
            // change is the one OS transition that breaks that alignment (it moves the
            // reported latency), which is why it ducks instead. A blend left in flight
            // across this bottom therefore spans two states it was never valid for --
            // and in the ->Off direction it weights a wrapped path that no longer
            // exists at all, so the mix hands back the RAW input and Drive and the mod
            // algorithms vanish for the 12 ms of the ramp, at full level into Haas's
            // and Velvet's delay lines. Measured with a 1 kHz probe, third-harmonic
            // ratio H3/H1 (gain-invariant, so the duck cannot move it): 0.289 settled,
            // 0.103 at the bottom, 12 ms to recover -- against a flat 0.288 through
            // the identical duck on the 2x->4x control (Test 54). The duck already gives us
            // silence and every path was just reset two lines up, so the correct
            // handover here is the same one the forced swap below takes: land it.
            osBlend.setCurrentAndTargetValue (osActiveFor (p) ? 1.0f : 0.0f);
            osRunning = osActiveFor (p);
        }
        // Re-arm the loudness match ONLY when the processing actually changed: a DISCRETE field
        // (`processingDiffers`), so a swap moving only Drive / Mix / Width does not re-arm (F13). Toggling
        // Level Match / Bypass must NOT re-measure, or enabling Match with a big boost slams loud (#1).
        // (An A/B injection below adds one case: slots that differ in a measurement input.)
        if (procChanged) loudness.softReset();
        updateDerived();

        // A forced bulk swap (A/B / preset / undo) finishes HERE, while silent: snap
        // the continuous smoothers to their new targets so the fade-in plays the
        // settled new state with no swell, and adopt any remembered Level-Match gain
        // now (masked) instead of jumping it at full level -- the A/B pop (#1). The
        // Level-Match gain itself is not snapped here: see landMatchAfterMeasure.
        if (pendingForced)
        {
            snapSmoothers();
            // Clear EVERY stateful node so the fade-in plays the new state from a
            // clean slate. Even a SAME-algorithm A/B can move Haas delay / Chorus
            // rate / Drive far enough that the old delay-line + filter + oversampler
            // contents replay as a short glitch right as the duck lifts -- the
            // intermittent A/B "weird sound" (0.6.7 #22). At the silent bottom these
            // resets are inaudible.
            multiband.reset();
            mbRunning = p.mbEnable; // bank just cleaned; warm iff multiband is on
            monoMaker.reset();
            soloMonitor.reset();
            haas.reset();
            velvet.reset();
            chorus.reset();
            if (os2) os2->reset();
            if (os4) os4->reset();
            if (os8) os8->reset();
            // The stand-in ring belongs to this list for the same reason the three
            // oversamplers do -- it is stateful and holds pre-swap audio. Unlike the
            // osPathChanged clear above this one runs on EVERY forced duck, including
            // ones where the ring keeps running; that is deliberate and matches the
            // oversamplers beside it, and the resulting `lat` samples of zeros (4-6)
            // are emitted at switchPhase 0 with a ~28 ms fade-in ahead of them.
            osCompDelayBuffer.clear();
            osCompDelayWrite = 0;
            // Land the OS-path crossfade on the adopted state, like every other
            // control at this bottom. Without it the fade-in mixes IN from the
            // base-rate path -- which, with the drive smoothers snapped to a large
            // new value one line above, means ~12 ms of the nonlinear stage running
            // UNDERSAMPLED, the one thing the wrap exists to avoid. The blend is a
            // click-free mechanism for a LIVE flip; a forced swap already has
            // silence, so it does not need one, and taking it makes the fade-in play
            // a single settled path. Safe here for the usual reason: the wrap and
            // the ring were both cleared two lines up, and every delay line
            // downstream of them was emptied too.
            osBlend.setCurrentAndTargetValue (osActiveFor (p) ? 1.0f : 0.0f);
            osRunning = osActiveFor (p);
            pendingAlgoReset = false; // already handled by the wholesale reset above
            // The A/B slot's remembered value, with its own provenance (#23), then an engine-API
            // injection, which its caller asserts is measured. Either takes priority over the landing.
            if (abRestoreSlot >= 0 && restoreAbSlot (measChangedAtBottom))
                landMatchAfterMeasure = false;   // the slot's own gain takes priority (#23)
            const float inj = matchInject.exchange (kNoInject, std::memory_order_relaxed);
            if (inj > kNoInject + 1.0f)
            {
                adoptRememberedMatch (inj, true, measChangedAtBottom);
                landMatchAfterMeasure = false;
            }
            pendingForced = false;
        }
        else
        {
            // A non-forced structural Multiband edit (band added/removed, or the module
            // toggled) reached the silent bottom: clear the crossover state so the new
            // topology starts clean. The post-everything Band Solo monitor mirrors the
            // band split, so re-point + clear it on the same structural change. A pure
            // solo change is NOT ducked -- the SoloMonitor crossfades it click-free.
            if (mbStructuralChange) { multiband.reset(); mbRunning = p.mbEnable; soloMonitor.reset(); }
        }
        switchState = SwitchState::FadeIn;
    }
    else if (switchState == SwitchState::FadeIn && switchPhase >= 1.0f)
    {
        switchState = SwitchState::Normal;
        dryDuck = false; // the dry fill ends with the duck (weight already 0 at phase 1)
    }
    const bool fading = (switchState != SwitchState::Normal);
    // Dry-filled forced duck: while fading, stage 5 blends the output toward the
    // delay-aligned raw input (bypassDryScratch) instead of toward silence.
    const bool duckDry = fading && dryDuck;

    // A Level-Match restore that arrived WITHOUT a forced duck still gets applied so it isn't
    // lost. Every A/B switch forces one, so this is the switch a prime took (its duck dropped), a
    // host reset that completed the duck in the bottom's place, or an engine-API injection with
    // no duck. The re-arm is the same rule, false without a bottom: the prepare or reset that
    // replaced the bottom re-armed the analysis itself.
    if (! pendingForced)
    {
        if (abRestoreSlot >= 0 && restoreAbSlot (measChangedAtBottom))
            landMatchAfterMeasure = false;
        const float inj = matchInject.exchange (kNoInject, std::memory_order_relaxed);
        if (inj > kNoInject + 1.0f)
        {
            adoptRememberedMatch (inj, true, measChangedAtBottom);
            landMatchAfterMeasure = false;
        }
    }

    const int lat = getLatencySamples();
    const int ddSize = dryDelayBuffer.getNumSamples();
    float* ddL = dryDelayBuffer.getWritePointer (0);
    float* ddR = dryDelayBuffer.getWritePointer (1);

    levels.input.process (L, R, n); // tap the raw plugin input (#10)

    // ---- True-bypass dry source: the RAW input, delay-aligned to the wet latency.
    //      Captured HERE, before any conditioning, so Bypass can crossfade to the exact
    //      unprocessed signal at the very END of the chain (Issue 3). The processing AND
    //      the Level-Match analysis ALWAYS run below -- Bypass only changes the audio
    //      output path, never the analysis path, so Measure + Predict keep running while
    //      bypassed (Issue 2). Bypass is therefore a click-free crossfade, not a mute,
    //      and needs no duck (it is no longer a discrete switch).
    {
        float* bdL = bypassDelayBuffer.getWritePointer (0);
        float* bdR = bypassDelayBuffer.getWritePointer (1);
        const int bdSize = bypassDelayBuffer.getNumSamples();
        // H9 (0.8.9): the delay-aligned read-back feeds exactly TWO consumers --
        // the Bypass crossfade at the end of the chain (its own gate below) and
        // the dry-filled forced duck in stage 5 (gate: duckDry) -- so the fill
        // runs under the UNION of those two gates, and with Bypass fully off and
        // settled and no forced duck in flight (the normal state) nothing ever
        // reads bypassDryScratch this block. The ring WRITES always happen
        // (history must stay warm so a later Bypass engage / forced duck reads
        // valid delay-aligned input); only the dead read-back is skipped. The
        // conditions cannot change between here and the consumers: the blend
        // target is set once per block in setParameters, isSmoothing() only
        // advances inside the crossfade's own getNextValue calls, and duckDry is
        // latched above for the whole block.
        // Read offset: a dry-filled duck reads at the offset latched when the duck
        // began (dryDuckLat). Dry-fill is engaged ONLY when the swap keeps the
        // reported latency -- since ADR-0034 that test reduces to "the swap keeps
        // the oversampling FACTOR", which is the honest statement of it
        // (setParameters gates dryDuck on predictLatency(target)
        // == getLatencySamples(), and a same-duck retarget that turns the swap
        // latency-crossing ANDs dryDuck back to false -- it is never re-enabled
        // mid-fade). So whenever duckDry is true here, the heard latency has not
        // changed across the duck and dryDuckLat == lat: the dry read is always
        // aligned, and the shared-offset case with the Bypass crossfade (both
        // reading at the same offset) can never carry a latency mismatch. Outside a
        // dry duck the Bypass crossfade reads at the live latency as before.
        const bool bypassAudible = bypassBlend.isSmoothing()
                                || bypassBlend.getTargetValue() > 0.0f;
        float* bxL = bypassDryScratch.getWritePointer (0);
        float* bxR = bypassDryScratch.getWritePointer (1);
        if (bypassAudible || duckDry)
        {
            const int readLat = duckDry ? dryDuckLat : lat;
            for (int i = 0; i < n; ++i)
            {
                bdL[bypassDelayWrite] = L[i];
                bdR[bypassDelayWrite] = R[i];
                int rp = bypassDelayWrite - readLat; if (rp < 0) rp += bdSize;
                // ADR-0009 also covers raw samples discarded by input routing:
                // those never reach the processed-output guard. Validate every
                // read, including history recorded with bypass off. Finite raw
                // bits pass unchanged; no stateful node or reset order moves.
                const float rawL = bdL[rp], rawR = bdR[rp];
                bxL[i] = std::isfinite (rawL) ? rawL : 0.0f;
                bxR[i] = std::isfinite (rawR) ? rawR : 0.0f;
                // Wrap by branch, not %: the index advances by exactly 1 from
                // within [0, size), so this is integer-identical and avoids a
                // hardware division per sample (S6b; matches the read wrap above).
                if (++bypassDelayWrite >= bdSize) bypassDelayWrite = 0;
            }
        }
        else
        {
            // Write-only fill (the normal state, every block): identical ring
            // bytes as the per-sample loop, in at most two contiguous copies
            // (Wave 4). The read-back branch above is left per-sample: its
            // reads can overlap this block's own writes when readLat < n.
            int i = 0;
            while (i < n)
            {
                const int seg = juce::jmin (n - i, bdSize - bypassDelayWrite);
                juce::FloatVectorOperations::copy (bdL + bypassDelayWrite, L + i, seg);
                juce::FloatVectorOperations::copy (bdR + bypassDelayWrite, R + i, seg);
                bypassDelayWrite += seg;
                if (bypassDelayWrite >= bdSize) bypassDelayWrite = 0;
                i += seg;
            }
        }
    }

    // -------- Input conditioning --------------------------------------------
    applyInputConditioning (L, R, n);

    // M/S Solo lives in the INPUT module: it isolates Mid or Side BEFORE the
    // widening engine (feedback #15), so soloing Side on mono content stays
    // silent even as Amount is raised, and Output Balance still applies.
    if (p.solo == SoloMode::Mid)
        for (int i = 0; i < n; ++i) { const float m = (L[i] + R[i]) * 0.5f; L[i] = m; R[i] = m; }
    else if (p.solo == SoloMode::Side)
        for (int i = 0; i < n; ++i) { const float s = (L[i] - R[i]) * 0.5f; L[i] = s; R[i] = -s; }

    // DRY for the dry/wet Mix = the full conditioned input. Mono Maker now runs
    // POST-Mix, so nothing is peeled off here; the widener and Multiband see the
    // whole signal. This same buffer doubles as the silence-edge scan's view of
    // the conditioned input (#25): it is written once here and only READ
    // afterwards (the Mix loop and the scan), so the former separate
    // inputScratch copy was byte-identical dead weight (H9, 0.8.9).
    dryScratch.copyFrom (0, 0, L, n);
    dryScratch.copyFrom (1, 0, R, n);

    // -------- Oversampled nonlinear / modulation region ---------------------
    //
    // TWO PATHS, CROSSFADED, NOT SWAPPED (0.9.7). The wrap runs only when it has
    // nonlinear/modulation work to do -- the largest CPU saving in the engine, and
    // untouched here. What changed is the HANDOVER. It used to be a latched swap at
    // the silent bottom of the switch duck, and the duck could not mask it: the
    // duck's gain is applied at the output stage, DOWNSTREAM of Haas (12-35 ms) and
    // Velvet (~21 ms), so the discontinuity went into their delay lines at full
    // level and came back out after the ~28 ms fade-in was over. Measured at the
    // Drive threshold with a 220 Hz tone, as a multiple of the settled
    // sample-to-sample step: 2.6x (Haas) and 5.8x (Velvet), arriving at duck bottom
    // + the widener's own delay, identically at 2x, 4x and 8x.
    //
    // So the two paths are mixed instead. Both are `lat` samples long -- the wrap's
    // group delay on one side, `osCompDelayBuffer` on the other -- which is exactly
    // what ADR-0034 established, and is what makes them sample-aligned and safe to
    // mix. Before ADR-0034 they differed by 4-6 samples and this would have combed.
    //
    // THE POINTER IS THE AUTHORITY ON WHETHER A WRAPPED PATH EXISTS, NOT THE BLEND.
    // `currentOversampler()` is null for exactly one state -- Oversampling Off -- and
    // in that state there is no wrapped buffer to fade from, so a non-zero blend
    // weight would mix toward `osPathScratch` holding nothing but the raw input.
    // Forcing the blend to agree makes that unrepresentable rather than merely
    // unreached: below, `wrapAudible` implies `os != nullptr`, and if the weight were
    // ever stale the output degrades to the correctly-processed base-rate path, never
    // to unprocessed audio. `p.oversample` is discrete, so this can only ever fire at
    // a silent duck bottom -- the same instant the branch above lands it deliberately.
    auto* const os = currentOversampler();
    if (os == nullptr) osBlend.setCurrentAndTargetValue (0.0f);
    osBlend.setTargetValue (osActiveFor (p) ? 1.0f : 0.0f);
    const bool osBlending  = osBlend.isSmoothing();
    const bool wrapAudible = osBlending || osBlend.getCurrentValue() > 0.0f;
    const bool baseAudible = osBlending || osBlend.getCurrentValue() < 1.0f;

    // Cold -> warm, the mbRunning pattern: the wrap's polyphase IIR state is stale
    // (or zero) the instant it starts running again, and its settle is the OTHER
    // half of the defect above -- removing the reset does not help, because a wrap
    // that has not run is already at zero state and still ramps in over its group
    // delay. Starting it HERE, while the blend is still ~0, is what masks that: by
    // the time the blend has risen the filters are warm. The reset makes the start
    // defined rather than a replay of whatever it last held (#3).
    if (wrapAudible && ! osRunning)
    {
        if (os2) os2->reset();
        if (os4) os4->reset();
        if (os8) os8->reset();
        chorus.reset();                 // runs at the OS rate, so it restarts with it
    }
    osRunning = wrapAudible;

    // The wrapped path needs the UNDELAYED input, and the base-rate path overwrites
    // it in place, so snapshot it while a crossfade is in flight.
    if (osBlending)
    {
        osPathScratch.copyFrom (0, 0, L, n);
        osPathScratch.copyFrom (1, 0, R, n);
    }

    // ---- base-rate path: the stand-in delay, then the region ----------------
    // THE RING IS WRITTEN ON EVERY BLOCK, whichever path is audible, and read back
    // only when the base-rate path is. That is what makes the handover continuous
    // in this direction: a ring that were cleared (or left cold) at the swap would
    // hand back `lat` samples of ZEROS, which is precisely the hole that used to
    // reach Haas and Velvet. Write-only costs two vector copies, the same trade the
    // true-bypass ring already makes. DELAY THEN REGION, not the reverse: the ring
    // must carry the raw input so its history means the same thing whether or not
    // the region ran, and at the crossing the region is identity anyway.
    if (lat > 0)
    {
        float* cdL = osCompDelayBuffer.getWritePointer (0);
        float* cdR = osCompDelayBuffer.getWritePointer (1);
        const int cdSize = osCompDelayBuffer.getNumSamples();
        if (baseAudible)
        {
            for (int i = 0; i < n; ++i)
            {
                cdL[osCompDelayWrite] = L[i];
                cdR[osCompDelayWrite] = R[i];
                // lat >= 1 here, so the read index is never the one just written:
                // correct in place, no scratch copy. Wrap by branch, not % (S6b,
                // see the bypass ring): the index advances by exactly 1 from
                // within [0, size), so this is integer-identical and avoids a
                // hardware division per sample.
                int rp = osCompDelayWrite - lat; if (rp < 0) rp += cdSize;
                L[i] = cdL[rp]; R[i] = cdR[rp];
                if (++osCompDelayWrite >= cdSize) osCompDelayWrite = 0;
            }
        }
        else
        {
            // Write-only fill: identical ring bytes as the loop above, in at most
            // two contiguous copies (the Wave 4 trade the bypass ring documents).
            int i = 0;
            while (i < n)
            {
                const int seg = juce::jmin (n - i, cdSize - osCompDelayWrite);
                juce::FloatVectorOperations::copy (cdL + osCompDelayWrite, L + i, seg);
                juce::FloatVectorOperations::copy (cdR + osCompDelayWrite, R + i, seg);
                osCompDelayWrite += seg;
                if (osCompDelayWrite >= cdSize) osCompDelayWrite = 0;
                i += seg;
            }
        }
    }
    // BOTH PATHS MUST SEE THE SAME DRIVE ENVELOPE. `processNonlinearRegion` ADVANCES
    // `driveSmooth` and `driveBlendSmooth` -- once per sample, so the wrapped call
    // advances them `factor` times as far as the base-rate call over the same block.
    // With only ever one path running that was invisible; running both in one block
    // makes it a real desynchronisation, and the two paths then differ by however
    // far the drive ramp has diverged. Measured before this save/restore, as a
    // multiple of the settled sample-to-sample step at a 0 -> 6 dB Drive step:
    // 2.84x at 2x, 4.05x at 4x, 8.69x at 8x -- scaling with the factor, which is
    // the signature. Both paths therefore run from the SAME smoother state, and the
    // state that survives the block is the one belonging to the path the blend is
    // heading TO, since that is the path that will still be running when it settles.
    const auto driveEntry = driveSmooth;
    const auto blendEntry = driveBlendSmooth;

    bool invalidWetInterval = baseAudible && processNonlinearRegion (L, R, n, sr, ! osBlending);

    // ---- wrapped path -------------------------------------------------------
    if (wrapAudible)
    {
        // Rewind to the same entry state the base-rate path started from. With
        // `envStride` set to the factor below, the wrapped call then advances the
        // envelope exactly `n` times too, so the two paths end the block in the same
        // place and no end-state arbitration is needed.
        if (osBlending) { driveSmooth = driveEntry; driveBlendSmooth = blendEntry; }
        // Non-null whenever `wrapAudible` is -- the invariant established above.
        {
            const double factor = (p.oversample == OversampleFactor::x2) ? 2.0
                                : (p.oversample == OversampleFactor::x4) ? 4.0 : 8.0;
            float* wL = osBlending ? osPathScratch.getWritePointer (0) : L;
            float* wR = osBlending ? osPathScratch.getWritePointer (1) : R;
            float* wch[2] = { wL, wR };
            juce::dsp::AudioBlock<float> block (wch, 2, (size_t) n);
            auto osBlock = os->processSamplesUp (block);
            const auto workingSamples = (int) osBlock[0].getNumSamples();
            auto* upL = osBlock[0].getChannelPointer (0);
            auto* upR = osBlock[1].getChannelPointer (0);
            bool leftFilterFault = scrubWetOutput (upL, workingSamples);
            bool rightFilterFault = scrubWetOutput (upR, workingSamples);
            invalidWetInterval |= processNonlinearRegion (upL, upR, workingSamples, sr * factor,
                                    true, osBlending ? (int) factor : 1);
            const bool leftRegionFault = scrubWetOutput (upL, workingSamples);
            const bool rightRegionFault = scrubWetOutput (upR, workingSamples);
            os->processSamplesDown (block);
            leftFilterFault |= scrubWetOutput (wL, n);
            rightFilterFault |= scrubWetOutput (wR, n);
            if (leftFilterFault) [[unlikely]] os->resetLane (0);
            if (rightFilterFault) [[unlikely]] os->resetLane (1);
            invalidWetInterval |= leftFilterFault || rightFilterFault || leftRegionFault || rightRegionFault;
        }
    }

    // ---- mix them ----------------------------------------------------------
    if (osBlending)
    {
        const float* wL = osPathScratch.getReadPointer (0);
        const float* wR = osPathScratch.getReadPointer (1);
        for (int i = 0; i < n; ++i)
        {
            const float b = osBlend.getNextValue();
            L[i] += b * (wL[i] - L[i]);
            R[i] += b * (wR[i] - R[i]);
        }
    }

    // -------- Linear algorithm at base rate ---------------------------------
    if (p.algorithm == Algorithm::Haas)        haas.processBlock (L, R, n);
    else if (p.algorithm == Algorithm::Velvet) velvet.processBlock (L, R, n);

    // -------- Global Width (MS-domain) --------------------------------------
    // Settled hoist (Wave 5): a settled SmoothedValue's getNextValue() returns
    // `target` without mutating anything (the same library semantics H1/H10
    // already rely on), so hoisting the value feeds applyWidth the identical
    // float every sample and lets the ~9-flop kernel vectorize. A gliding
    // width keeps the original per-sample call verbatim.
    if (! widthSmooth.isSmoothing())
    {
        const float w = widthSmooth.getTargetValue();
        for (int i = 0; i < n; ++i)
            applyWidth (L[i], R[i], w);
    }
    else
        for (int i = 0; i < n; ++i)
            applyWidth (L[i], R[i], widthSmooth.getNextValue());

    // -------- Multiband Width (Advanced) ------------------------------------
    // Reconstruct the dry through the SAME crossover banks as the wet, at unit
    // width -- a phase-matched A(dry) -- so a partial Mix never combs the mono sum
    // (Known Issue #1). Solo-agnostic: the wet always sums every band.
    // Multiband Enable is a short click-free OUTPUT crossfade (the bypassBlend model),
    // NOT a duck: the crossover bank stays WARM across the toggle and its output is
    // faded against the pre-multiband signal, so enabling/disabling never mutes or
    // settles audibly. mbActive keeps the bank running while the blend is non-zero, so
    // a disable fades the multiband OUT over ~12 ms before the bank goes cold.
    bool dryAligned = false;
    // The Level Match snap gate below uses the same value. An imminent
    // engagement uses the aligned measurement reference through its duck,
    // even though the current snapshot can still report Match off.
    const bool matchEngaging = switchState != SwitchState::Normal && pendingP.autoGainMatch;
    bool fullWetIdle = false;
    const bool mbActive = p.mbEnable || mbEnableBlend.isSmoothing()
                       || mbEnableBlend.getCurrentValue() > 0.0f;
    if (mbActive)
    {
        // The instant the bank begins running again (after being fully disabled) it is
        // cold; clear it now, while the blend is still ~0, so its settle is masked and
        // an enable can never click (the old reset-at-silent-duck-bottom, made local).
        if (! mbRunning) { multiband.reset(); mbRunning = true; }

        // Only crossfade while the blend is actually mid-transition. Settled at 1 the
        // output IS the multiband result, so we skip the mix and stay BIT-EXACT with the
        // plain processed path (the common, fully-enabled case + every existing test).
        const bool blending = mbEnableBlend.isSmoothing()
                           || mbEnableBlend.getCurrentValue() < 1.0f;

        // Settled-full-wet shortcut (H4, Wave 2). A(dry) has two consumers:
        // the dry/wet blend and the Level Match reference. When Mix sits at 1,
        // Match is off and no enable or bypass crossfade is in flight, the
        // Wet sample is already the entire output. The shortcut still skips
        // the Mix arithmetic and measures the latency-aligned clean Dry.
        // ADR-0074 keeps A(dry) warm so a Mix dip starts from the same
        // trajectory the bank would have produced without the shortcut.
        //
        // Both dry delay rings stay populated. The aligned ring carries the
        // phase-matched trajectory even while its current value is unused.
        // Each fixed bank's coefficients remain synchronized with Wet at a
        // fade start, while its own recursive state follows conditioned Dry.
        // Exact compares, no epsilon.
        fullWetIdle = ! blending
                   && ! mixSmooth.isSmoothing()
                   && ! (std::abs (mixSmooth.getCurrentValue() - 1.0f) > 0.0f)
                   && ! p.autoGainMatch && ! matchEngaging
                   && ! bypassBlend.isSmoothing()
                   && ! (bypassBlend.getCurrentValue() > 0.0f);

        // Keep the pre-multiband signal -- the "off" side of the enable crossfade (the
        // chain output with the multiband NOT applied) -- before processBlock overwrites it.
        if (blending)
        {
            juce::FloatVectorOperations::copy (preMbScratch.getWritePointer (0), L, n);
            juce::FloatVectorOperations::copy (preMbScratch.getWritePointer (1), R, n);
        }

        // The bank also checks its output and live state before these dry
        // samples can enter the aligned history. This runs at full Mix too:
        // finite Wet alone cannot certify the separately processed Dry lane.
        // Affected-lane fallback arrives through the same buffer and delay
        // whose normal samples would have held A(dry).
        invalidWetInterval |= multiband.processBlock (L, R, n,
            dryScratch.getReadPointer (0), dryScratch.getReadPointer (1),
            dryAlignScratch.getWritePointer (0), dryAlignScratch.getWritePointer (1));
        dryAligned = true;

        // Fade the multiband contribution in/out. At blend 1 the output is exactly the
        // multiband result; at 0 it is exactly the pre-multiband signal -- so a settled
        // toggle is bit-exact either way and the transition is imperceptible.
        if (blending)
        {
            const float* pmL = preMbScratch.getReadPointer (0);
            const float* pmR = preMbScratch.getReadPointer (1);
            // The DRY reconstruction rides the SAME curve, and it has to. `dryAligned`
            // is a BLOCK constant -- it is set only inside this `if (mbActive)`, and
            // mbActive is evaluated once per block -- while the Mix stage picks its dry
            // source straight off it (`aL = dryAligned ? dryAlignScratch : dL`) and
            // blends with ts = 1 for any Mix >= kAlignMix. Without the line below the
            // dry term therefore JUMPED from A(dry) to the clean dry in one sample at
            // the block boundary where mbActive flipped: a step of (1-Mix)*|A(dry)-dry|,
            // uncrossfaded, in the middle of a control a user toggles from the UI.
            // Measured at 48 kHz, 4 bands, crossovers 200/900/3500: +3.9 dBFS and 18x
            // the signal's own slew (1 kHz, Mix 0.05), -13.4 dBFS and 24x (100 Hz,
            // Mix 0.25), up to 89x at block 64 -- and exactly zero at Mix 0 (ts = 0,
            // the aligned dry is never read), at Mix 1 (the H4 gate drops the dry term
            // altogether) and at one band (no crossover, so A(dry) == dry).
            //
            // Gliding A(dry) toward the clean dry on `b` moves the source switch to the
            // instant the two are already equal: on a DISABLE the blend reaches 0 while
            // mbActive is still true, so by the boundary where it flips the buffer holds
            // the clean dry and the switch is a no-op; on an ENABLE the blend starts at
            // 0, so the buffer starts AT the clean dry the previous block was using.
            // `blending` implies `! fullWetIdle` implies `dryAligned`, so the write is
            // always to a buffer the multiband just filled -- no guard is needed. At a
            // settled blend this loop does not run at all, so every fully-enabled and
            // fully-disabled state stays BIT-EXACT (ADR-0005's Mix=0 null included).
            //
            // ADR-0005 also makes A(dry) the Level-Match dry reference; for the ~12 ms
            // of the fade that reference now follows the dry actually being mixed,
            // which is the quantity Match is supposed to measure against.
            float* aLw = dryAlignScratch.getWritePointer (0);
            float* aRw = dryAlignScratch.getWritePointer (1);
            const float* cdL = dryScratch.getReadPointer (0);
            const float* cdR = dryScratch.getReadPointer (1);
            for (int i = 0; i < n; ++i)
            {
                const float b = mbEnableBlend.getNextValue();
                L[i] = blendMultibandEnableSample (pmL[i], L[i], b);
                R[i] = blendMultibandEnableSample (pmR[i], R[i], b);
                aLw[i] = blendMultibandEnableSample (cdL[i], aLw[i], b);
                aRw[i] = blendMultibandEnableSample (cdR[i], aRw[i], b);
            }
        }
    }
    else
    {
        mbRunning = false; // fully disabled: the bank is idle and may go cold
    }

    // Observe Wet before a Mix endpoint can make invalid state inaudible.
    // Only active source nodes are eligible for exceptional state repair.
    const bool invalidLeftWet = hasNonFiniteWet (L, n);
    const bool invalidRightWet = hasNonFiniteWet (R, n);
    if (mbActive)
        invalidWetInterval |= multiband.repairInvalidWetState (invalidLeftWet || invalidRightWet);
    if (invalidLeftWet || invalidRightWet) [[unlikely]]
    {
        switch (p.algorithm)
        {
            case Algorithm::Haas: haas.repairInvalidWetState(); break;
            case Algorithm::Velvet: velvet.repairInvalidWetState(); break;
            case Algorithm::Chorus:
            case Algorithm::Dimensional: break; // delay and FIR history are checked in Chorus
        }
        invalidWetInterval = true;
        if (fullWetIdle)
        {
            if (invalidLeftWet) scrubWetOutput (L, n);
            if (invalidRightWet) scrubWetOutput (R, n);
        }
    }

    // ======================== DRY / WET MIX =================================
    // Delay-compensated dry. The dry source crossfades from the CLEAN dry (bit-exact
    // at Mix=0 -> an exact null) to the phase-ALIGNED A(dry) as Mix leaves 0, so
    // 0<Mix<1 never combs yet Mix=0 stays sample-exact; the fade completes by
    // kAlignMix and smoothstep (zero slope at 0) keeps the departure click-free (KI #1).
    const float* dL = dryScratch.getReadPointer (0);
    const float* dR = dryScratch.getReadPointer (1);
    const float* aL = dryAligned ? dryAlignScratch.getReadPointer (0) : dL;
    const float* aR = dryAligned ? dryAlignScratch.getReadPointer (1) : dR;
    float* adL = dryAlignDelayBuffer.getWritePointer (0);
    float* adR = dryAlignDelayBuffer.getWritePointer (1);
    float* lrL = loudnessRefScratch.getWritePointer (0);
    float* lrR = loudnessRefScratch.getWritePointer (1);
    // At exact Mix zero select valid aligned clean Dry. Wet evidence has
    // already been handled above. Preserve ordinary interpolation arithmetic.
    const auto mixSample = [] (float dry, float wet, float m) noexcept
    {
        if (std::isfinite (dry))
        {
            if (juce::exactlyEqual (m, 0.f)) return dry;
            // Wet was observed at the boundary. Its invalid sample would
            // otherwise require final-output zeroing after entering Mono Maker.
            if (! std::isfinite (wet)) [[unlikely]] return 0.f;
            if (juce::exactlyEqual (m, 1.f)) return wet;
        }
        return blendDryWetSample (dry, wet, m);
    };
    constexpr float kAlignMix = 0.05f;

    if (fullWetIdle)
    {
        // H4 gated state: Mix parked at exactly 1, Match off, no crossfade in
        // flight. The output already IS the wet, so the m=1 blend below (one
        // LSB-level rounding pass) is skipped along with the smoothstep -- and a
        // settled mixSmooth tick is mutation-free, so not calling getNextValue()
        // is state-identical (the H1/H10 argument). Both dry delay rings carry
        // their independent histories and advance in lockstep.
        // The Level-Match reference uses the delay-aligned clean dry so the
        // Measure readout keeps tracking while gated.
        for (int i = 0; i < n; ++i)
        {
            ddL[dryDelayWrite] = dL[i];
            ddR[dryDelayWrite] = dR[i];
            adL[dryDelayWrite] = aL[i];
            adR[dryDelayWrite] = aR[i];
            int rp = dryDelayWrite - lat; if (rp < 0) rp += ddSize;
            lrL[i] = ddL[rp]; lrR[i] = ddR[rp];
            if (++dryDelayWrite >= ddSize) dryDelayWrite = 0;
        }
    }
    else if (! mixSmooth.isSmoothing())
    {
        // Settled Mix (Wave 3): m -- and therefore the dry-source smoothstep --
        // are block constants (a settled getCurrentValue equals the value every
        // settled getNextValue tick would return, and the tick is
        // mutation-free). The per-sample ring writes/reads and the blend are
        // the IDENTICAL expressions of the general loop below evaluated with
        // the same m/ts, so this path is bit-exact; only the per-sample
        // recomputation of those constants goes. This is the steady
        // partial-Mix listening state, where the dry bank also runs (H4
        // cannot gate it) -- the most expensive settled state on record.
        const float m  = mixSmooth.getCurrentValue();
        const float t  = juce::jlimit (0.0f, 1.0f, m * (1.0f / kAlignMix));
        const float ts = t * t * (3.0f - 2.0f * t); // smoothstep: clean -> A(dry)
        for (int i = 0; i < n; ++i)
        {
            ddL[dryDelayWrite] = dL[i];
            ddR[dryDelayWrite] = dR[i];
            adL[dryDelayWrite] = aL[i];
            adR[dryDelayWrite] = aR[i];
            int rp = dryDelayWrite - lat; if (rp < 0) rp += ddSize;
            const float cleanL = ddL[rp], cleanR = ddR[rp];
            const float alignL = readAlignedDry (adL[rp], cleanL), alignR = readAlignedDry (adR[rp], cleanR);
            if (++dryDelayWrite >= ddSize) dryDelayWrite = 0;

            lrL[i] = alignL; lrR[i] = alignR;

            float dryL = cleanL, dryR = cleanR;
            if (dryAligned && ! juce::exactlyEqual (m, 0.f))
            {
                dryL = blendDryWetSample (cleanL, alignL, ts);
                dryR = blendDryWetSample (cleanR, alignR, ts);
            }
            L[i] = mixSample (dryL, L[i], m);
            R[i] = mixSample (dryR, R[i], m);
        }
    }
    else
    for (int i = 0; i < n; ++i)
    {
        ddL[dryDelayWrite] = dL[i];
        ddR[dryDelayWrite] = dR[i];
        adL[dryDelayWrite] = aL[i];
        adR[dryDelayWrite] = aR[i];
        int rp = dryDelayWrite - lat; if (rp < 0) rp += ddSize;
        const float cleanL = ddL[rp], cleanR = ddR[rp];
        const float alignL = readAlignedDry (adL[rp], cleanL), alignR = readAlignedDry (adR[rp], cleanR);
        // Wrap by branch, not % (S6b, see the bypass ring): integer-identical
        // for an index in [0, size) advancing by 1. dryDelayBuffer and
        // dryAlignDelayBuffer keep sharing this ONE index, staying in lockstep.
        if (++dryDelayWrite >= ddSize) dryDelayWrite = 0;

        // Level-Match reference (#Issue2): the delay-aligned reconstruction A(dry) --
        // the dry pushed through the SAME crossovers at unit width. It carries the
        // Multiband's allpass-reconstruction magnitude ripple, so comparing the wet
        // against IT (not the raw input) cancels that ripple: Measure reads ~0 at unit
        // width whether Multiband is on or off, and still measures the real loudness
        // change once a band's width moves. When Multiband is off this is just the
        // delay-aligned input, which also fixes the old OS-latency misalignment.
        lrL[i] = alignL; lrR[i] = alignR;

        const float m = mixSmooth.getNextValue();
        float dryL = cleanL, dryR = cleanR;
        if (dryAligned && ! juce::exactlyEqual (m, 0.f))
        {
            const float t  = juce::jlimit (0.0f, 1.0f, m * (1.0f / kAlignMix));
            const float ts = t * t * (3.0f - 2.0f * t); // smoothstep: clean -> A(dry)
            dryL = blendDryWetSample (cleanL, alignL, ts);
            dryR = blendDryWetSample (cleanR, alignR, ts);
        }
        L[i] = mixSample (dryL, L[i], m);
        R[i] = mixSample (dryR, R[i], m);
    }

    // ======================== MONO MAKER (post-Mix) =========================
    // Collapse the low band of the MIXED signal to mono in place, so the final low
    // end is mono whatever the Mix amount. The Mid stays allpass-flat (LP + HP), so
    // the mono sum has no low-frequency cancellation.
    const bool monoMakerFault = p.monoMakerEnable && monoMaker.process (L, R, n);

    // ======================== OUTPUT STAGE ==================================
    // Level Match measures the post-Mono-Maker signal (the real processed output)
    // against the conditioned input, BEFORE Output gain / balance (feedback #25).
    // L/R are passed to the matcher directly: nothing modifies them between here
    // and the loudness call, so the former wetScratch copy-then-read-once was
    // byte-identical dead weight (H9, 0.8.9).
    // Feed the predict BOTH big-gain controls so it pre-ducks the instant Drive OR Mix
    // is raised (Drive maxed + Mix 0 -> no boost; Mix to 100% -> pre-duck) (#14/#19).
    loudness.setDriveDb (p.driveDb);
    loudness.setMix     (p.mix);
    // Dry reference = the delay-aligned reconstruction (loudnessRefScratch), NOT the raw
    // input, so the Multiband allpass-reconstruction ripple cancels -> Measure ~0 at
    // unit width with Multiband on (Issue 2). Falls back to the delay-aligned input when
    // Multiband is off.
    const auto* measureDryL = loudnessRefScratch.getReadPointer (0);
    const auto* measureDryR = loudnessRefScratch.getReadPointer (1);
    const bool invalidDryReference = hasNonFiniteWet (measureDryL, n) || hasNonFiniteWet (measureDryR, n);
    const bool invalidMeasureInput = monoMakerFault || invalidDryReference
        || hasNonFiniteWet (L, n) || hasNonFiniteWet (R, n);
    const bool measureValid = ! invalidWetInterval && ! invalidMeasureInput;
    const bool measureUpdated = measureValid && loudness.process (measureDryL, measureDryR, L, R, n);
    const float publishedMatch = loudness.getMatchGainDb();
    if (measureValid && std::isfinite (publishedMatch) && abRestoreSlot < 0
        && playedMatchVisit.slot >= 0 && playedMatchVisit.slot == matchRestrictionSlot)
        validVisitPass = true;
    const bool landingEligible = ! monoMakerFault && ! loudness.isRecoveryConfirmationPending();
    // A gain-only engage can land on its retained result when a Wet fault
    // rejects this measurement. No measurement value is published here.
    const bool landMatch = landMatchAfterMeasure && landingEligible && ! invalidMeasureInput
        && std::isfinite (publishedMatch);
    // Fresh Measure can resume smoothing before enough Dry evidence has been
    // collected to confirm the result. Preserve the prior hold for the edge check.
    const bool wasHoldingMatch = matchPresentationHeld;
    if (wasHoldingMatch && (landMatch || (measureUpdated && std::isfinite (publishedMatch))))
        matchPresentationHeld = false;
    const float matchTarget = ! p.autoGainMatch ? 1.0f
        : matchPresentationHeld || (! measureValid && ! landMatch) || std::isnan (publishedMatch) ? matchGainSmooth.getTargetValue()
        : juce::Decibels::decibelsToGain (publishedMatch); // ADR-0009, Test 65
    matchGainSmooth.setTargetValue (matchTarget);
    if (landMatch)
        matchGainSmooth.setCurrentAndTargetValue (matchTarget); // Level Match engages at the level it measured

    // Silence -> audio edge: SNAP the applied match gain to its (already pre-ducked)
    // target so the first audible block is compensated even if the host never ran the
    // plugin while paused. Click-free: the previous block's output was silent. This is
    // the safety net that makes the predict effective across Transport Stop->Play and
    // Silence->Audio, not just when the host keeps processing during a pause.
    // The energy scan below only feeds the Level-Match snap, so it is skipped
    // while Match is off (S7) -- EXCEPT while a duck that will turn Match ON is
    // in flight (Match is a discrete, always-ducked switch): running the scan
    // through the engage fade refreshes prevInputSilent one block before the
    // swapped-in p.autoGainMatch can first read it, so the snap decision sees
    // exactly the state the always-computed original would have seen -- the
    // silence->audio edge landing on the engage block included.
    //
    // INVARIANT this gate depends on: enabling Match is a discrete change that
    // ALWAYS routes through the switch-duck state machine (autoGainMatch is in
    // discreteDiffers(), so pendingP holds the new value while switchState !=
    // Normal). That is what lets `matchEngaging` warm prevInputSilent before the
    // swap. If Match is ever made to engage WITHOUT a duck (removed from
    // discreteDiffers, or applied live), this gate must be revisited -- the
    // scan would then miss the pre-engage block and the silence->audio snap
    // could be wrong on the first engaged block. The gain-only engage landing
    // (landMatchAfterMeasure, ADR-0007) depends on it too: no duck, no bottom.
    if (p.autoGainMatch || matchEngaging)
    {
        double inSq = 0.0;
        {
            const float* il = dryScratch.getReadPointer (0); // == the conditioned input (H9)
            const float* ir = dryScratch.getReadPointer (1);
            for (int i = 0; i < n; ++i) inSq += (double) il[i] * il[i] + (double) ir[i] * ir[i];
        }
        if (std::isfinite (inSq))
        {
            const bool inSilentNow = inSq < 1.0e-6 * (double) juce::jmax (1, n); // ~ -60 dBFS mean-square
            if (prevInputSilent && ! inSilentNow && p.autoGainMatch)
            {
                if (measureValid && landingEligible && ! wasHoldingMatch)
                    matchGainSmooth.setCurrentAndTargetValue (matchTarget);
                else if (! measureValid && landingEligible && ! invalidDryReference && loudness.isResultMeasured() && std::isfinite (publishedMatch)
                         && ! hasNonFiniteWet (L, n) && ! hasNonFiniteWet (R, n))
                {
                    const float retainedGain = juce::Decibels::decibelsToGain (publishedMatch);
                    if (std::isfinite (retainedGain) && retainedGain > 0.0f)
                        matchGainSmooth.setCurrentAndTargetValue (retainedGain);
                }
                // If neither result is trustworthy, abandon this landing. The
                // next valid measurement steers the existing smoother.
            }
            prevInputSilent = inSilentNow;
        }
    }

    // -------- Output Gain / Auto Gain / Output Balance ----------------------
    {
    // Dry fill for a FORCED duck: blend the ducked output toward the delay-
    // aligned raw input (same source and unity presentation as the true-bypass
    // crossfade) so an undo / redo / A/B / preset swap dips to the DRY signal,
    // never to silence. The processed weight still reaches exactly 0 at the
    // bottom, so the silent-bottom swap semantics above are untouched; with
    // duckDry false this adds exactly nothing (bit-exact original arithmetic).
    const float* bxL = bypassDryScratch.getReadPointer (0);
    const float* bxR = bypassDryScratch.getReadPointer (1);
    // Settled fast path (Wave 3): with no switch duck in flight and all three
    // output smoothers parked, g / gL / gR are block constants and sg == 1, so
    // the constant stereo gain (g * gL) -- the identical product the per-sample
    // path computes, since x * 1.0f is exact -- can be hoisted; the settled
    // getNextValue ticks are mutation-free, so skipping them is
    // state-identical (the H1/H10 argument). At exact unity gain the multiply
    // is skipped outright (x * 1.0f is bitwise x for every finite value; a
    // non-finite sample is zeroed by the scrub below in both variants).
    // duckDry is in the gate defensively: it implies a duck in flight, but if
    // it were ever latched without one the original loop still runs.
    if (! fading && ! duckDry
        && ! outGainSmooth.isSmoothing()
        && ! matchGainSmooth.isSmoothing()
        && ! outBalanceSmooth.isSmoothing())
    {
        const float g  = p.autoGainMatch ? matchGainSmooth.getCurrentValue()
                                         : outGainSmooth.getCurrentValue();
        const float b  = outBalanceSmooth.getCurrentValue();
        const float gL = (b > 0.0f) ? (1.0f - b) : 1.0f;
        const float gR = (b < 0.0f) ? (1.0f + b) : 1.0f;
        const float cL = g * gL;
        const float cR = g * gR;
        if (std::abs (cL - 1.0f) > 0.0f || std::abs (cR - 1.0f) > 0.0f)
            for (int i = 0; i < n; ++i) { L[i] *= cL; R[i] *= cR; }
    }
    else
    for (int i = 0; i < n; ++i)
    {
        // When Level Match is engaged the matched gain REPLACES Output Gain, so
        // the Output knob no longer shifts the matched level (feedback #1). Both
        // smoothers advance every sample. Turning Match on is a ducked switch: at its silent
        // bottom the match smoother takes an injected A/B slot gain, or the published value
        // when the switch changes only the gain, so the fade-in starts matched; otherwise it
        // starts from unity and glides (ADR-0007, Amendment 2026-09-24; KI-030).
        // Match's smoother is slow, so a live match change glides (feedback #16).
        const float og = outGainSmooth.getNextValue();
        const float mg = matchGainSmooth.getNextValue();
        const float g  = p.autoGainMatch ? mg : og;

        // Whole-plugin output balance (centre = unity, turns down one side).
        const float b  = outBalanceSmooth.getNextValue();
        const float gL = (b > 0.0f) ? (1.0f - b) : 1.0f;
        const float gR = (b < 0.0f) ? (1.0f + b) : 1.0f;

        // Click-free switch duck (raised cosine, zero slope at the seam, #10/#11).
        float sg = 1.0f;
        if (fading)
        {
            if (switchState == SwitchState::FadeOut) { switchPhase -= switchIncOut; if (switchPhase < 0.0f) switchPhase = 0.0f; }
            else                                     { switchPhase += switchIncIn;  if (switchPhase > 1.0f) switchPhase = 1.0f; }
            sg = 0.5f - 0.5f * std::cos (juce::MathConstants<float>::pi * switchPhase);
        }

        L[i] *= g * gL * sg; R[i] *= g * gR * sg;
        if (duckDry)
        {
            // Fill at the latched output-stage presentation gain (see the
            // dryDuckGain comment in the header): unity-latched this is the
            // original arithmetic; at extreme Output Gain it stops the fill
            // bursting in louder than the surrounding processed audio.
            const float dw = 1.0f - sg;
            L[i] += dw * dryDuckGainL * bxL[i]; R[i] += dw * dryDuckGainR * bxR[i];
        }
    }
    }

    // ======================== BAND SOLO MONITOR =============================
    // POST-EVERYTHING audition: band-pass the already-produced output to the soloed
    // band(s). No effect stage changed its behaviour for solo -- this only filters what
    // is heard. mask == 0 -> the monitor settles to passGain 1 == BIT-EXACT true output.
    //
    // It MUST be CALLED every block: the monitor is click-free only because its passGain/
    // bandGain crossfade advances on every block in which any gain is unsettled (SoloMonitor's
    // design invariant -- its internal H1 fast path may skip work ONLY in the fully-settled
    // passthrough state, where the output is provably the input). Hard-gating the CALL
    // on the instantaneous p.mbEnable -- which flips with NO duck on the continuous path --
    // bypassed that crossfade and inserted/removed the whole band-pass in a single sample
    // whenever Multiband Enable was toggled with a band soloed (an amplitude + phase step =
    // the click, on both edges). Driving the MASK from p.mbEnable instead (the solo applies
    // only while Multiband is on) lets the monitor MORPH solo<->passthrough over its own
    // ~12 ms ramp, so the toggle is click-free. The mbSolo parameter is untouched; only its
    // application is gated, and at mask 0 the settled monitor is a bit-exact passthrough.
    // This owner contains its own diagnostic loss after the Measure tap.
    // Its result must not revoke a valid pre-monitor observation.
    soloMonitor.process (L, R, p.mbEnable ? p.mbSolo : 0, n);

    // -------- Defensive NaN / Inf self-heal --------------------------------
    // This is NOT a level limiter: it touches ONLY non-finite samples, so valid audio
    // (however loud) is passed through untouched -- no 0 dBFS clipper, dynamics and
    // headroom fully preserved (Issue 1). The crossover Nyquist clamp already prevents
    // the multiband blow-up at the source; if anything ever still went non-finite it
    // would latch a dead channel / poison the meters, so any non-finite sample is
    // replaced with 0 and the stateful nodes are reset to stop the source (self-heal).
    // Detection first (Wave 4): a float is non-finite iff its exponent field is
    // all-ones, and that masked field's numeric MAX over the block reaches
    // 0x7f800000 iff at least one sample is non-finite -- so a branch-free,
    // auto-vectorizable max-reduction replaces the per-sample isfinite branches
    // on the (always-taken) clean path. No false positives, no false negatives;
    // the zeroing pass below is the unchanged original and runs only when the
    // detector fired, so healing behaviour is bit-identical.
    bool nonFinite = false;
    {
        uint32_t worst = 0;
        for (int i = 0; i < n; ++i)
        {
            uint32_t bl, br;
            std::memcpy (&bl, L + i, sizeof (bl));
            std::memcpy (&br, R + i, sizeof (br));
            bl &= 0x7f800000u;
            br &= 0x7f800000u;
            const uint32_t m = bl > br ? bl : br;
            worst = worst > m ? worst : m;
        }
        if (worst == 0x7f800000u)
            for (int i = 0; i < n; ++i)
            {
                if (! std::isfinite (L[i])) { L[i] = 0.0f; nonFinite = true; }
                if (! std::isfinite (R[i])) { R[i] = 0.0f; nonFinite = true; }
            }
    }
    if (nonFinite)
    {
        multiband.reset(); mbRunning = p.mbEnable; monoMaker.reset(); soloMonitor.reset();
        haas.reset(); velvet.reset(); chorus.reset();
        if (os2) os2->reset(); if (os4) os4->reset(); if (os8) os8->reset();
        // The conditioned dry ring is independent of a wet/output failure.
        // Keep finite history, including the unaffected channel; a bad input may
        // also have reached this ring, so scrub every non-finite slot before any
        // later Mix read. The ring is fixed-size and this work replaces the
        // existing bounded clear on the exceptional recovery path only.
        for (int i = 0; i < ddSize; ++i)
        {
            if (! std::isfinite (ddL[i])) ddL[i] = 0.0f;
            if (! std::isfinite (ddR[i])) ddR[i] = 0.0f;
        }
        dryAlignDelayBuffer.clear();
        // The oversampling latency stand-in is a delay line on the MAIN path and was
        // written further up this very block, so a non-finite sample is already
        // inside it and would be handed back `lat` samples later -- exactly the
        // re-entry the aligned dry clear and conditioned-ring scrub prevent. Contents only:
        // the write index may keep advancing, since every stand-in read now returns 0.
        osCompDelayBuffer.clear();
        // Raw bypass data is independent of this wet-path failure. A consuming
        // block already filled finite scratch, and every future ring read validates
        // again (ADR-0009 / T-01). Retain both scratch and raw history: clearing
        // either discards valid bypass audio in this block or after its latency.
        // An inactive scratch has no consumer and is refilled before later use.
    }

    // A diagnostic Mono Maker leaf can discard history before the final
    // scrub sees it. Revoke that pre-tap observation even with finite output.
    // A fault confined to the downstream output or Solo owner keeps Measure.
    if (monoMakerFault || (nonFinite && (invalidMeasureInput || ! std::isfinite (publishedMatch))))
    {
        validVisitPass = false;
        loudness.setPublicationVisit (0);
        loudness.resetAfterInvalidObservation();
        if (p.autoGainMatch)
        {
            const float currentGain = matchGainSmooth.getCurrentValue();
            matchGainSmooth.setCurrentAndTargetValue (std::isfinite (currentGain) ? currentGain : 1.0f);
            matchPresentationHeld = true;
        }
    }

    // ======================== BYPASS CROSSFADE ==============================
    // Click-free, sample-safe Bypass: a short crossfade between the fully processed
    // output and the delay-aligned RAW input -- no mute, no dropout, imperceptible
    // switch (Issue 3). bypassBlend settles to exactly 1 -> bit-exact true bypass; to
    // exactly 0 -> the untouched processed output. Because the chain + analysis already
    // ran above, toggling Bypass never stops Level Match and never re-engages stale DSP.
    //
    // INVARIANT (H9, 0.8.9): the ring fill above -- the only writer of
    // bypassDryScratch -- runs under the UNION of this gate and the dry-duck gate
    // (`bypassAudible || duckDry`), so every consumer's gate must stay a subset of
    // that union: outside it the scratch holds STALE samples. Widening a consumer
    // without the fill reads garbage into the output; widening the fill without a
    // consumer burns a dead per-sample read-back. The ring WRITES themselves are
    // unconditional in both branches, so history is always valid the moment Bypass
    // -- or a dry-filled forced duck -- engages.
    if (bypassBlend.isSmoothing() || bypassBlend.getTargetValue() > 0.0f)
    {
        const float* bxL = bypassDryScratch.getReadPointer (0);
        const float* bxR = bypassDryScratch.getReadPointer (1);
        for (int i = 0; i < n; ++i)
        {
            const float bb = bypassBlend.getNextValue();
            // ADR-0004: select exact endpoints even when a ramp ends inside
            // this block. wet + (raw - wet) can round away raw's low bits.
            if (juce::exactlyEqual (bb, 1.0f))
            {
                L[i] = bxL[i];
                R[i] = bxR[i];
            }
            else if (bb > 0.0f)
            {
                // Both endpoints are finite after raw validation and the wet
                // self-heal. Keep every valid float result, including its rounding;
                // only an overflowing interpolation is evaluated at wider precision.
                const float wetL = L[i];
                L[i] += bb * (bxL[i] - L[i]);
                if (! std::isfinite (L[i]))
                    L[i] = static_cast<float> (static_cast<double> (wetL)
                         + static_cast<double> (bb) * (static_cast<double> (bxL[i]) - static_cast<double> (wetL)));
                const float wetR = R[i];
                R[i] += bb * (bxR[i] - R[i]);
                if (! std::isfinite (R[i]))
                    R[i] = static_cast<float> (static_cast<double> (wetR)
                         + static_cast<double> (bb) * (static_cast<double> (bxR[i]) - static_cast<double> (wetR)));
            }
        }
    }

    // -------- Metering tap (the monitored output) ---------------------------
    // Correlation keeps its per-sample integration (ballistics unchanged); the
    // scope total is release-published once per block (S9). ADR-0070 also
    // release-stores each slot's invalidation, stereo payload and valid tag.
    for (int i = 0; i < n; ++i)
        correlation.process (L[i], R[i]);
    scope.pushBlock (L, R, n);
    levels.output.process (L, R, n);
    correlation.publish();
    levels.publish();
}

LoudnessMatch::Publication AnamorphEngine::getMatchPublication() const noexcept
{
    auto publication = loudness.getPublication();
    const auto fence = matchInstallFence.load (std::memory_order_acquire);
    // A restore can revoke the fence after the audio writer checked it. Mask
    // the stale visit on read while preserving the retained gain and evidence.
    if ((fence & kRestoreReady) == 0 || publication.visit < (fence & kRestoreVisitFloorMask))
        publication.visit = 0;
    return publication;
}

} // namespace anamorph
