#include "LoudnessMatch.h"
#include <cmath>
#include <algorithm>
#include <cstring>

namespace anamorph
{

static constexpr double kPi = 3.14159265358979323846;

static inline double clampd (double x, double lo, double hi) noexcept
{
    return x < lo ? lo : (x > hi ? hi : x);
}

void LoudnessMatch::KWeighting::setSampleRate (double sr)
{
    // ----- Stage 1: high-shelf "head" filter (BS.1770) -----
    {
        const double f0 = 1681.974450955533;
        const double G  = 3.999843853973347;
        const double Q  = 0.7071752369554196;
        const double K  = std::tan (kPi * f0 / sr);
        const double Vh = std::pow (10.0, G / 20.0);
        const double Vb = std::pow (Vh, 0.4996667741545416);
        const double a0 = 1.0 + K / Q + K * K;
        shelf.b0 = (Vh + Vb * K / Q + K * K) / a0;
        shelf.b1 = 2.0 * (K * K - Vh) / a0;
        shelf.b2 = (Vh - Vb * K / Q + K * K) / a0;
        shelf.a1 = 2.0 * (K * K - 1.0) / a0;
        shelf.a2 = (1.0 - K / Q + K * K) / a0;
    }
    // ----- Stage 2: RLB high-pass (BS.1770) -----
    {
        const double f0 = 38.13547087602444;
        const double Q  = 0.5003270373238773;
        const double K  = std::tan (kPi * f0 / sr);
        const double a0 = 1.0 + K / Q + K * K;
        hp.b0 = 1.0;
        hp.b1 = -2.0;
        hp.b2 = 1.0;
        hp.a1 = 2.0 * (K * K - 1.0) / a0;
        hp.a2 = (1.0 - K / Q + K * K) / a0;
    }
    reset();
}

void LoudnessMatch::prepare (double sr)
{
    sampleRate = sr;
    kDryL.setSampleRate (sr);
    kDryR.setSampleRate (sr);
    kWetL.setSampleRate (sr);
    kWetR.setSampleRate (sr);

    // ~400 ms integration (momentary-loudness style) single-pole window.
    const double tau = 0.4;
    smoothCoeff = 1.0 - std::exp (-1.0 / (tau * sr));
    coeffForN = -1;          // blockDur depends on sampleRate: re-key the coeff cache (Wave 5)
    decayForN = -1;          // and the currency decay, which smoothCoeff keys too
    memoBoostValid = false;
    reset();
}

void LoudnessMatch::reset()
{
    kDryL.reset(); kDryR.reset(); kWetL.reset(); kWetR.reset();
    meanSqDry = meanSqWet = 1.0e-9;
    displayedGainDb = 0.0;
    prevPredictedGainDb = 0.0; // default state = no boost
    // A flush is no measurement of a previous state -- the measure restarts on the current one --
    // and no measurement of this one either, until the measure confirms it (isResultMeasured).
    resultStale = false;
    resultMeasured = false;
    staleDry0 = staleWet0 = 0.0;
    stalePreWeight = 1.0;
    postShare = postSum = 0.0;
    evidence = {};
    publish (0.0f);
}

void LoudnessMatch::publish (float gainDb) noexcept
{
    const std::uint64_t bits = std::bit_cast<std::uint32_t> (gainDb);
    publishedMatch.store (bits | (recoveryConfirmationPending ? recoveryBit : 0)
                          | (std::uint64_t { publicationVisit } << visitShift), std::memory_order_release);
}

void LoudnessMatch::setPublicationVisit (std::uint32_t visit) noexcept
{
    if (publicationVisit == visit)
        return;
    publicationVisit = visit;
    constexpr auto resultMask = (std::uint64_t { 1 } << visitShift) - 1;
    const auto result = publishedMatch.load (std::memory_order_relaxed) & resultMask;
    publishedMatch.store (result | (std::uint64_t { visit } << visitShift), std::memory_order_release);
}

void LoudnessMatch::setDisplayedGainDb (float db, bool measured) noexcept
{
    restoreResult (db, measured, {}, recoveryConfirmationPending);
}

void LoudnessMatch::restoreUnmeasured (float db, Evidence e) noexcept
{
    restoreResult (db, false, e, recoveryConfirmationPending);
}

void LoudnessMatch::restoreResult (float db, bool measured, Evidence e, bool destinationPending) noexcept
{
    displayedGainDb = (double) db;
    if (measured)
    {
        resultStale    = false;
        resultMeasured = true;
    }
    else if (e.share >= kMeasuredShare && std::isfinite (e.share) && std::isfinite (e.sum / e.share))
    {
        displayedGainDb = e.sum / e.share;
        db = (float) displayedGainDb;
        resultStale    = false;
        resultMeasured = true;
        evidence = e;   // frozen with the rest of the bookkeeping while measured
    }
    else
    {
        inputsChanged();
        evidence = e;   // not current; the measure adds to the slot's evidence from here
    }

    // An ordinary unmeasured destination owns its eligibility. A measured restoration
    // can lift a restriction only after prediction has left its measurement intact.
    recoveryConfirmationPending = destinationPending || (recoveryConfirmationPending && resultMeasured);
    publish (db);
}

// Estimated K-weighted loudness boost (dB) the peak-preserving tanh Drive adds.
// The makeup gain 1/tanh(g) means small-signal content is lifted by ~g/tanh(g),
// so quiet/average material gets most of that boost; we anticipate a fraction of
// it (the rest is corrected by the real measurement on play). Feedback #19.
static double estDriveBoostDb (double driveDb) noexcept
{
    if (driveDb <= 0.0) return 0.0;
    const double g = std::pow (10.0, driveDb / 20.0);
    const double smallSig = 20.0 * std::log10 (g / std::tanh (g)); // small-signal makeup lift
    const double blend = std::min (1.0, driveDb / 2.0);            // Drive blend ramps in over 0..2 dB
    return std::min (14.0, 0.5 * blend * smallSig);
}

// ABSOLUTE predicted boost (dB) the wet adds over the dry, as a pure function of Drive
// and Mix. The dry/wet blend scales the Drive boost: at Mix=0 the wet is muted so the
// boost is 0; at Mix=1 it is the full Drive boost; in between it follows the linear
// blend. No internal state -> reversing Drive/Mix reverses this exactly (no ratchet).
static double estBoostDb (double driveDb, double mix) noexcept
{
    const double driveBoost = estDriveBoostDb (driveDb);
    if (driveBoost <= 0.0) return 0.0;
    const double m = clampd (mix, 0.0, 1.0);
    const double B = std::pow (10.0, driveBoost / 20.0);  // wet/dry linear loudness ratio
    const double ratio = (1.0 - m) + m * B;               // >= 1 (Drive only boosts)
    return 20.0 * std::log10 (ratio > 1.0e-6 ? ratio : 1.0e-6);
}

void LoudnessMatch::softReset() noexcept
{
    kDryL.reset(); kDryR.reset(); kWetL.reset(); kWetR.reset();
    meanSqDry = meanSqWet = 1.0e-9;
    // displayedGainDb / prevPredictedGainDb are intentionally preserved so the published
    // gain glides and a re-arm doesn't spuriously pre-duck. So are the result's currency and its
    // post-change share (the published value is untouched); only the pre-change energy is gone.
    staleDry0 = staleWet0 = 0.0;
    stalePreWeight = 1.0;
}

bool LoudnessMatch::process (const float* dryL, const float* dryR,
                             const float* wetL, const float* wetR, int numSamples) noexcept
{
    for (int n = 0; n < numSamples; ++n)
    {
        const double dl = kDryL.process (dryL[n]);
        const double dr = kDryR.process (dryR[n]);
        const double wl = kWetL.process (wetL[n]);
        const double wr = kWetR.process (wetR[n]);

        const double dPow = dl * dl + dr * dr; // BS.1770 channel weights = 1.0 (L,R)
        const double wPow = wl * wl + wr * wr;

        meanSqDry += smoothCoeff * (dPow - meanSqDry);
        meanSqWet += smoothCoeff * (wPow - meanSqWet);
    }

    // No valid measurement data while the input is silent: MEASURE waits (holds the
    // last trusted value) rather than deriving from near-zero energy. ~ -60 dBFS gate.
    const double kSilence = 1.0e-6;
    const bool silent = (meanSqDry < kSilence && meanSqWet < kSilence);
    const double blockDur = (double) numSamples / sampleRate;

    // ---- PREDICT: absolute, pure function of Drive + Mix (no accumulation) --------
    // Memoised on the BITWISE (Drive, Mix) pair (Wave 5): estBoostDb is
    // stateless and its inputs only move while a knob drags, so identical bits
    // reuse the identical result instead of re-running 2x pow + tanh + 2x log10
    // every block while Drive is engaged.
    {
        std::uint64_t kd, km;
        std::memcpy (&kd, &currentDriveDb, sizeof (kd));
        std::memcpy (&km, &currentMix,     sizeof (km));
        if (! memoBoostValid || kd != memoDriveBits || km != memoMixBits)
        {
            memoDriveBits = kd;
            memoMixBits   = km;
            memoBoostValid = true;
            memoBoostDb = estBoostDb (currentDriveDb, currentMix);
        }
    }
    const double predictedGainDb = clampd (-memoBoostDb, -24.0, 0.0);
    const double predictDelta = predictedGainDb - prevPredictedGainDb;
    prevPredictedGainDb = predictedGainDb;
    // The instant the expected boost RISES (Drive/Mix cranked) pre-duck so neither the
    // first played block nor a live crank can slam. A FALLING estimate never jumps the
    // gain up here -- the measurement eases it back on play, so there is no surge. This
    // floor-only, absolute rule is what kills the old ratchet-to-(-24) behaviour.
    if (predictDelta < 0.0 && predictedGainDb < displayedGainDb)
    {
        displayedGainDb = predictedGainDb;
        // A measured value the floor replaces is a prediction now, and the measure must confirm
        // what follows it -- from audio heard after this block (ADR-0007, Amendment of 2026-09-25,
        // A/B provenance). Reached only by a value restored as measured: every other rise the
        // floor reads was reported by inputsChanged() first, or follows a flush.
        if (resultMeasured)
        {
            resultMeasured = false;
            staleDry0 = meanSqDry;
            staleWet0 = meanSqWet;
            stalePreWeight = 1.0;
            postShare = postSum = 0.0;
            evidence = {};
        }
    }

    // ---- MEASURE: ground truth while there is audio; frozen on silence ------------
    double glideCoeff = 0.0;   // this block's glide step, for the currency bookkeeping below
    if (! silent)
    {
        // Convert to LUFS and take the difference -- computed HERE, its only
        // consumer (Wave 5): a silent block used to burn the two log10 calls
        // just to discard the result. Guard against silence.
        const double floorMs = 1.0e-7;
        const double dLufs = -0.691 + 10.0 * std::log10 (std::max (meanSqDry, floorMs));
        const double wLufs = -0.691 + 10.0 * std::log10 (std::max (meanSqWet, floorMs));
        const double target = clampd (dLufs - wLufs, -24.0, 24.0);

        const double diff = target - displayedGainDb;
        // The two smoothing coefficients are pure constants of the block size
        // (fast/slow tau); the exp re-ran every audible block (Wave 5). A
        // sampleRate change re-keys via prepare().
        if (numSamples != coeffForN)
        {
            coeffForN = numSamples;
            coeffFast = 1.0 - std::exp (-blockDur / 0.06);
            coeffSlow = 1.0 - std::exp (-blockDur / 0.9);
        }
        const double coeff = (std::abs (diff) > 2.0) ? coeffFast : coeffSlow; // fast vs. slow
        displayedGainDb += coeff * diff;
        glideCoeff = coeff;
    }
    // silent -> hold displayedGainDb (no drift); the predict floor above still guards.

    displayedGainDb = clampd (displayedGainDb, -24.0, 24.0);

    // ---- CURRENCY: has the published value caught up with the last input change? --------
    // (inputsChanged(); ADR-0007, Amendment of 2026-09-25.) An audible block glides the published
    // value by glideCoeff toward its target. Of each step, the part that the audio heard SINCE the
    // change asks for is summed in postShare / postSum: the integrators are linear, so that audio's
    // energy is exactly each integrator minus its value at the change, decayed as the integrator
    // decays it, and the measure's own target formula reads it. What else the published value holds
    // -- its value at the change, and targets the pre-change energy still coloured -- fades with the
    // same glide. Current again once the post-change measurements make up at least half of the
    // published value (so their mean is itself a measurement) and it is within kCurrentDb of that
    // mean: everything older moves it by no more than that. Silent blocks do not glide, so they
    // confirm nothing, and a block adds share only when the INPUT heard since the change is itself a
    // measurement: above the gate, and at least half of what the dry integrator holds. Pre-change audio
    // still in the pipeline -- the dry reference's alignment and filters, a delay line emptying into the
    // wet -- arrives after the change and counts as post-change audio; against no input, or a sliver of
    // it, those tails are the whole ratio (the silence floor against a tail). The gate is absolute
    // because the half is relative: a host reset's softReset() empties the snapshot, and then anything
    // dominates. (The predict floor moves the value only in the block that first reads a raised Drive
    // or Mix, a measurement input that inputsChanged() has already reported, or after a flush, or over
    // a value restored as measured, which it un-measures above; the check reads the value itself.)
    // The same confirmation makes the result MEASURED (isResultMeasured), so it also runs while a
    // result that is current without being measured -- a flush's, or one the floor lowered -- awaits
    // it; there it moves only resultMeasured (ADR-0007, Amendment of 2026-09-25, A/B provenance).
    if (! resultMeasured)
    {
        if (numSamples != decayForN)
        {
            decayForN     = numSamples;
            decayPerBlock = std::pow (1.0 - smoothCoeff, (double) numSamples);
        }
        stalePreWeight *= decayPerBlock;
        if (! silent)
        {
            postShare *= 1.0 - glideCoeff;
            postSum   *= 1.0 - glideCoeff;
            evidence.share *= 1.0 - coeffSlow;
            evidence.sum   *= 1.0 - coeffSlow;
            const double preDry  = stalePreWeight * staleDry0;
            const double postDry = meanSqDry - preDry;
            const double postWet = meanSqWet - stalePreWeight * staleWet0;
            if (postDry >= kSilence && postDry >= preDry)
            {
                constexpr double floorMs = 1.0e-7;
                const double postTarget = clampd (10.0 * std::log10 (std::max (postDry, floorMs))
                                                - 10.0 * std::log10 (std::max (postWet, floorMs)), -24.0, 24.0);
                postShare += glideCoeff;
                postSum   += glideCoeff * postTarget;
                evidence.share += coeffSlow;
                evidence.sum   += coeffSlow * postTarget;
            }
            constexpr double kCurrentDb = 0.1;   // the Level Match settle tolerance
            if (postShare >= kMeasuredShare && std::abs (displayedGainDb - postSum / postShare) <= kCurrentDb)
            {
                resultStale    = false;
                resultMeasured = true;
            }
        }
    }

    const auto gainDb = (float) displayedGainDb;
    if (recoveryConfirmationPending && resultMeasured && std::isfinite (gainDb))
        recoveryConfirmationPending = false;
    publish (gainDb);
    return ! silent;
}

} // namespace anamorph
