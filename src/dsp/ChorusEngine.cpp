#include "ChorusEngine.h"
#include <cmath>
#include <algorithm>
#include <functional>
#include <cstdint>
#include <cstring>

namespace anamorph
{

static int nextPow2 (int n) { int p = 1; while (p < n) p <<= 1; return p; }
static constexpr double kTwoPi = 6.283185307179586476925286766559;

void ChorusEngine::prepare (double maxWorkingRate)
{
    maxRate = maxWorkingRate;
    // Max delay = base + depth headroom (~30 ms) at the highest OS rate.
    const int maxDelaySamps = (int) std::ceil (0.030 * maxRate) + 8;
    const int size = nextPow2 (maxDelaySamps + 1);
    bufL.assign ((size_t) size, 0.0f);
    bufR.assign ((size_t) size, 0.0f);
    bufMask = size - 1;
    reset();
}

void ChorusEngine::reset()
{
    std::fill (bufL.begin(), bufL.end(), 0.0f);
    std::fill (bufR.begin(), bufR.end(), 0.0f);
    writeL = writeR = 0;
    phase = 0.0f;
    currentWet = 0.0f;
    currentDepth = 0.0f;
    chorusControl = {};
    chorusWetL.fill (0.0f);
    chorusWetR.fill (0.0f);
    chorusWetIndex = 0;
}

void ChorusEngine::setWorkingRate (double sr, double hostRate) noexcept
{
    // Normal callers supply the host clock explicitly. Direct module callers
    // that omit it are OS-Off. Invalid values cannot reach integer casts.
    if (! std::isfinite (sr) || sr <= 0.0)
        sr = 44100.0;
    if (! std::isfinite (hostRate) || hostRate <= 0.0)
        hostRate = sr;
    const double ratio = sr / hostRate;
    int factor = 1;
    if      (std::abs (ratio - 2.0) < 0.001) factor = 2;
    else if (std::abs (ratio - 4.0) < 0.001) factor = 4;
    else if (std::abs (ratio - 8.0) < 0.001) factor = 8;
    else if (std::abs (ratio - 1.0) >= 0.001) hostRate = sr;

    if (chorusFactor != factor || ! std::equal_to<double>{} (chorusHostRate, hostRate))
    {
        // Engine OS/rate transitions already reset Chorus at the duck bottom.
        // A direct module clock change also starts a fresh control/FIR segment;
        // the preceding output cannot anticipate this boundary.
        chorusControl = {};
        chorusWetL.fill (0.0f);
        chorusWetR.fill (0.0f);
        chorusWetIndex = 0;
        chorusFactor = factor;
        chorusHostRate = hostRate;
        chorusBase = factor * (std::floor (100.0 * hostRate / 44100.0) + 2.0);
        chorusExtent = factor * (1000.0 * hostRate / 44100.0);
        chorusPole = factor == 1 ? 0.999 : std::pow (0.999, 1.0 / (double) factor);
        chorusAlpha = factor == 1 ? 0.001 : 1.0 - chorusPole;
    }
    workingRate = sr;
}

void ChorusEngine::setDimMode (int mode) noexcept
{
    // Four voicings: progressively wider/deeper, all slow.
    switch (mode)
    {
        case 1: dimBaseMs = 10.0f; dimDepthMs = 1.0f; dimRateHz = 0.40f; break;
        case 2: dimBaseMs = 12.0f; dimDepthMs = 1.6f; dimRateHz = 0.50f; break;
        case 3: dimBaseMs = 14.0f; dimDepthMs = 2.2f; dimRateHz = 0.62f; break;
        default:dimBaseMs = 16.0f; dimDepthMs = 3.0f; dimRateHz = 0.75f; break;
    }
}

static float finiteHistorySample (float sample, bool& fault) noexcept
{
    if (std::isfinite (sample)) [[likely]]
        return sample;
    fault = true;
    return 0.0f;
}

template <typename... Taps>
static void repairConsumedHistory (bool& fault, Taps&... taps) noexcept
{
    const auto bits = [] (float value) {
        std::uint32_t word;
        std::memcpy (&word, &value, sizeof word);
        return word;
    };
    // An invalid tap has all exponent bits set. A group of finite taps may
    // also fill the mask, so check each value before replacing that tap.
    constexpr std::uint32_t exponent = 0x7f800000u;
    const auto combined = (bits (taps) | ...);
    if ((combined & exponent) == exponent) [[unlikely]]
        ((taps = finiteHistorySample (taps, fault)), ...);
}

float ChorusEngine::readFrac (std::vector<float>& line, int writeIdx, float delaySamps, bool& fault) const noexcept
{
    const float readPos = (float) writeIdx - delaySamps;
    const int i0 = (int) std::floor (readPos);
    const float frac = readPos - (float) i0;
    auto& lo = line[(size_t) (i0 & bufMask)];
    auto& hi = line[(size_t) ((i0 + 1) & bufMask)];
    repairConsumedHistory (fault, lo, hi);
    // Finite-operand overflow remains visible at the output boundary.
    return lo + frac * (hi - lo);
}

float ChorusEngine::readCubic (std::vector<float>& line, int writeIdx,
                               int ahead, double delaySamps, bool& fault) const noexcept
{
    // Cubic nodes are floor(position)+{-1,0,1,2}; for the supported host
    // rates base >= 3 host samples, hence even the k-sample forecast's latest
    // tap is already written. Ring capacity is fixed in prepare().
    const double position = (double) writeIdx + (double) ahead - delaySamps;
    const int i = (int) std::floor (position);
    const double u = position - (double) i;
    const double a = -u * (u - 1.0) * (u - 2.0) / 6.0;
    const double b = (u + 1.0) * (u - 1.0) * (u - 2.0) / 2.0;
    const double c = -(u + 1.0) * u * (u - 2.0) / 2.0;
    const double d = (u + 1.0) * u * (u - 1.0) / 6.0;
    auto& x0 = line[(size_t) ((i - 1) & bufMask)];
    auto& x1 = line[(size_t) ( i      & bufMask)];
    auto& x2 = line[(size_t) ((i + 1) & bufMask)];
    auto& x3 = line[(size_t) ((i + 2) & bufMask)];
    repairConsumedHistory (fault, x0, x1, x2, x3);
    // A cubic overshoot can exceed float range with valid taps. Keep those
    // taps and contain the invalid reconstruction before it enters FIR history.
    return finiteHistorySample ((float) (a * x0 + b * x1 + c * x2 + d * x3), fault);
}

bool ChorusEngine::processConventionalChorus (float* left, float* right, int numSamples,
                                              float wetTarget, bool fault) noexcept
{
    // One block-constant snapshot; the host cannot supply future automation.
    const double safeRate = std::isfinite (rateHz) ? std::max (0.0, std::min (5.0, (double) rateHz)) : 0.0;
    const double safeDepth = std::isfinite (depth) ? std::max (0.0, std::min (1.0, (double) depth)) : 0.0;
    const double extent = chorusExtent * safeDepth;
    const double phaseStep = safeRate / workingRate;
    const float phaseInc = (float) safeRate / (float) workingRate;
    const float oldDepthTarget = (1.0f + (float) safeDepth * 5.0f) * 0.001f * (float) workingRate;
    const float smooth = 1.0f / (float) std::max (1.0, 0.01 * workingRate);
    if (snapDepthPending)
    {
        currentDepth = oldDepthTarget;
        snapDepthPending = false;
    }
    const float nextWet = currentWet + smooth * (wetTarget - currentWet);
    const bool parked = ! (std::abs (wetTarget) > 0.0f)
                     && (std::equal_to<float>{} (nextWet, currentWet) || ! (std::abs (currentWet) > 0.0f));

    const auto tick = [this, extent, phaseStep, safeRate] (ChorusControl& ctl) noexcept
    {
        const double tri = 1.0 - std::abs (2.0 * ctl.phase - 1.0);
        // Static zero-Rate reference is outside the public parameter range.
        const double e = safeRate > 0.0 ? extent : 0.0;
        const double tl = e * tri, tr = e * (1.0 - tri);
        ctl.stateL = chorusPole * ctl.stateL + chorusAlpha * tl;
        ctl.stateR = chorusPole * ctl.stateR + chorusAlpha * tr;
        ctl.readL += std::max (-0.5, std::min (0.5, ctl.stateL - ctl.readL));
        ctl.readR += std::max (-0.5, std::min (0.5, ctl.stateR - ctl.readR));
        ctl.phase += phaseStep;
        if (ctl.phase >= 1.0) ctl.phase -= std::floor (ctl.phase);
    };

    for (int n = 0; n < numSamples; ++n)
    {
        if (! parked) currentWet += smooth * (wetTarget - currentWet);
        // Retain the historical shared trajectory for later Dimensional use.
        currentDepth += smooth * (oldDepthTarget - currentDepth);
        bufL[(size_t) writeL] = finiteHistorySample (left[n], fault);
        bufR[(size_t) writeR] = finiteHistorySample (right[n], fault);
        const float nowL = readCubic (bufL, writeL, 0, chorusBase + chorusControl.readL, fault);
        const float nowR = readCubic (bufR, writeR, 0, chorusBase + chorusControl.readR, fault);

        tick (chorusControl); // the authoritative timeline advances exactly once
        float wetL = 0.0f, wetR = 0.0f;
        if (! parked)
        {
            auto forecast = chorusControl;
            for (int j = 1; j < chorusFactor; ++j)
                tick (forecast); // bounded local prediction; never commits state
            const float nextL = readCubic (bufL, writeL, chorusFactor, chorusBase + forecast.readL, fault);
            const float nextR = readCubic (bufR, writeR, chorusFactor, chorusBase + forecast.readR, fault);
            auto& previousL = chorusWetL[(size_t) chorusWetIndex];
            previousL = finiteHistorySample (previousL, fault);
            wetL = 0.125f * previousL + 0.75f * nowL + 0.125f * nextL;
            auto& previousR = chorusWetR[(size_t) chorusWetIndex];
            previousR = finiteHistorySample (previousR, fault);
            wetR = 0.125f * previousR + 0.75f * nowR + 0.125f * nextR;
        }
        // Current wet samples remain warm for the first non-parked block.
        chorusWetL[(size_t) chorusWetIndex] = nowL;
        chorusWetR[(size_t) chorusWetIndex] = nowR;
        if (++chorusWetIndex >= chorusFactor) chorusWetIndex = 0;
        if (! parked)
        {
            left[n] = left[n] * (1.0f - currentWet) + wetL * currentWet;
            right[n] = right[n] * (1.0f - currentWet) + wetR * currentWet;
        }
        writeL = (writeL + 1) & bufMask;
        writeR = (writeR + 1) & bufMask;
        phase += phaseInc;
        if (phase >= 1.0f) phase -= 1.0f;
    }
    return fault;
}

bool ChorusEngine::processBlock (float* left, float* right, int numSamples) noexcept
{
    // Registered parameters are repaired upstream. A malformed direct target
    // still must not poison the retained smoother or a later valid block.
    bool fault = ! std::isfinite (amount);
    currentWet = finiteHistorySample (currentWet, fault);
    const float wetTarget = std::isfinite (amount) ? amount : currentWet;
    if (voice == Voice::Chorus)
        return processConventionalChorus (left, right, numSamples, wetTarget, fault);

    // Conventional Chorus has returned above; the remaining path is Dimensional.
    const float baseMs = dimBaseMs;
    const float depthMs = dimDepthMs;
    const float rate = dimRateHz;

    const float baseSamps      = baseMs  * 0.001f * (float) workingRate;
    const float depthSampsTarget = depthMs * 0.001f * (float) workingRate;
    const float phaseInc       = rate / (float) workingRate;
    // A settled zero Amount preserves input identity in both voices.

    // A prepare-time snap that could not be completed until the working rate was
    // known (ER-DSP-09): land the depth on its target before any smoothing runs,
    // so a restored session's modulation starts at its stored depth instead of
    // ramping up from zero. One-shot; ordinary blocks never take it.
    if (snapDepthPending)
    {
        currentDepth = depthSampsTarget;
        snapDepthPending = false;
    }

    // Smooth wet + depth per-sample so changing Amount/Depth/Mode never clicks.
    const float wSmooth = 1.0f / (float) std::max (1.0, 0.01 * workingRate); // ~10 ms

    // A7-9: WHY THIS IS A FIXPOINT TEST AND NOT A VALUE TEST. Turning Amount
    // down does NOT bring `currentWet` to zero. With a 0 target the update is
    // `a -= wSmooth * a`, and under the block's ScopedNoDenormals the DECREMENT
    // underflows before `a` does, so the glide stalls just below
    // FLT_MIN/wSmooth and every later decrement is exactly 0. That threshold
    // SCALES WITH THE SAMPLE RATE here, alone among the three modules, because
    // wSmooth is 1/(0.01*workingRate): 5.64e-36 at 48 kHz, 2.26e-35 at 192 kHz.
    // A test for `currentWet == 0` therefore stayed FALSE forever after a
    // ramp-down, and this path -- written for, and measured in, the fresh
    // prepare() state -- was unreachable from the one route a user takes.
    //
    // THE STALL VALUE ABOVE IS ONE CONFIGURATION'S, not a universal: it is the
    // x86-64 baseline's, where ADR-0031 pins contraction off and FTZ is on.
    // Measured elsewhere (platform-coverage audit, F-1): with FTZ OFF (valgrind;
    // any platform without a flush mode) the DECREMENT underflows to zero while
    // `a` is still a ~7e-43 SUBNORMAL, so the glide fixpoints there instead;
    // under FMA CONTRACTION (arm64-class builds -- FMLA is base ISA; measured
    // through an x86 FMA analogue) the fused decrement has no separately
    // rounded intermediate and the glide walks to an EXACT 0. The fixpoint test
    // parks correctly at all three terminal states -- the second disjunct
    // covers the exact-zero one. PERF_AUDIT_PLATFORM_COVERAGE.md F-1.
    //
    // The repair is to ask the question the path really depends on: not "is the
    // glide at zero" but "can the glide still move". `wNext == currentWet` is
    // that question, and it is decisive for a whole block rather than one
    // sample, because wetTarget and wSmooth are both fixed across the block and
    // the map is therefore idempotent -- the fixpoint is absorbing. It is the
    // same test VelvetNoise has always used for its density glide.
    //
    // CLASS B, and no Class-A variant exists. Parked, both voices are an exact
    // identity; stalled, each added `w*(d - x)` with a w just under
    // FLT_MIN/wSmooth, which the sum absorbs bit-exactly once
    // |x| clears ~2^24..2^25 * |w*(d - x)| (the boundary shifts within each
    // binade) -- NOT "for any normal x", as this comment once claimed. The residual therefore lands on the SILENCE-REGION sample
    // class: digital silence and near-silent samples under ~4e-28 of full
    // scale co-occurring with a louder delay history -- and THIS module sets
    // the programme-wide worst case for the rate-scaling reason above:
    // 1.563e-35 measured at 192 kHz on silence against the pre-fix sources
    // (~ -696 dBFS), 1.204e-35 on 1e-25..1e-37-amplitude tails, 0 of 102,400
    // samples different on real signal, re-verified bit-exact at every tail
    // amplitude down to 1e-20 (PERF_AUDIT_A7-9_NEARSILENT_SCOPE.md). After the
    // fix the silence output is an exact zero rather than a smaller residual.
    // Test 41 is the gate, at BOTH ends of the rate range, and is proven to fail
    // without this change; Test 42 pins the near-silent half the same way. Measured in
    // worklogs/performance/PERF_AUDIT_A7-2_A7-5_A7-9_INVESTIGATION.md,
    // re-verified in PERF_AUDIT_A7-2B_A7-5E_IMPLEMENTATION.md, implemented and
    // (bound corrected) in PERF_AUDIT_A7-9_AVX2_IMPLEMENTATION.md §4c.
    const float wNext = currentWet + wSmooth * (wetTarget - currentWet);

    // Amount-0 idle fast path (H12, 0.8.9; the VelvetNoise S5 pattern; gate
    // repaired by A7-9): with the target at 0 and the wet glide unable to move
    // off its current value, both voices contribute nothing this block -- out is
    // exactly in * 1 + wet * 0 when wet is 0, and nothing the output can hold
    // when wet is the stalled ~1e-35 -- so the LFO sins and the 2 (chorus) / 4
    // (Dimensional) interpolated reads are pure waste. The reduced loop keeps
    // every piece of state bit-identical for a later re-engage: the delay-line
    // writes and write indices, the per-sample iterated phase accumulation (NOT
    // closed-form, so the wrap sequence matches exactly) and the depth glide all
    // advance exactly as before; currentWet is left where it is, which is what
    // the full path's tick would have produced too (0 + w*(0-0) == 0 when parked,
    // and the fixpoint by definition when stalled). Only zero-contribution work
    // is skipped.
    //
    // Exact compares, no epsilon. The second disjunct is the PRE-A7-9 entry
    // condition kept verbatim, for the one input the fixpoint test does not
    // subsume: a NaN target with currentWet already 0, where the old gate parked
    // (identity, NaN never enters the state) and `wNext == currentWet` would
    // not. The gate can only ever admit MORE than it did before A7-9.
    if (! (std::abs (wetTarget) > 0.0f)
        && (wNext == currentWet || ! (std::abs (currentWet) > 0.0f)))
    {
        for (int n = 0; n < numSamples; ++n)
        {
            currentDepth += wSmooth * (depthSampsTarget - currentDepth);
            bufL[(size_t) writeL] = finiteHistorySample (left[n], fault);
            bufR[(size_t) writeR] = finiteHistorySample (right[n], fault);
            writeL = (writeL + 1) & bufMask;
            writeR = (writeR + 1) & bufMask;
            phase += phaseInc;
            if (phase >= 1.0f) phase -= 1.0f;
        }
        return fault;
    }

    // Quadrature LFO recurrence (H11, Wave 2): the two per-sample libm sines
    // are one rotated (sin, cos) pair -- the right channel's +0.25-turn offset
    // is exactly the quadrature identity sin(2pi(p + 0.25)) == cos(2pi p).
    // The pair is seeded from `phase` at every block start and advanced by the
    // fixed per-sample rotation R(2pi*phaseInc); state and coefficients are
    // double, so in-block drift is ~1e-13 and nothing carries across blocks.
    // `phase` itself keeps its iterated float accumulation below (identical
    // wrap sequence), so LFO continuity across blocks -- and re-engage from
    // the amount-0 fast path above, which advances the same `phase` -- are
    // bit-identical to the per-sample-sin version.
    double lfoS = std::sin (kTwoPi * (double) phase);
    double lfoC = std::cos (kTwoPi * (double) phase);
    const double rotC = std::cos (kTwoPi * (double) phaseInc);
    const double rotS = std::sin (kTwoPi * (double) phaseInc);

    for (int n = 0; n < numSamples; ++n)
    {
        currentWet   += wSmooth * (wetTarget        - currentWet);
        currentDepth += wSmooth * (depthSampsTarget - currentDepth);
        const float wet = currentWet;
        const float depthSamps = currentDepth;

        bufL[(size_t) writeL] = finiteHistorySample (left[n], fault);
        bufR[(size_t) writeR] = finiteHistorySample (right[n], fault);

        const float sinL = (float) lfoS;   // sin at the left LFO phase
        const float sinR = (float) lfoC;   // == sin at phase + 0.25 (right, 90 degrees for width)

        // Two anti-phase taps per channel -> pitch modulation cancels.
        const float dL1 = baseSamps + depthSamps * sinL;
        const float dL2 = baseSamps - depthSamps * sinL;
        const float dR1 = baseSamps + depthSamps * sinR;
        const float dR2 = baseSamps - depthSamps * sinR;

        const float wetL = 0.5f * (readFrac (bufL, writeL, dL1, fault) + readFrac (bufL, writeL, dL2, fault));
        const float wetR = 0.5f * (readFrac (bufR, writeR, dR1, fault) + readFrac (bufR, writeR, dR2, fault));

        const float outL = left[n]  + wet * (wetL - left[n]);
        const float outR = right[n] + wet * (wetR - right[n]);

        left[n]  = outL;
        right[n] = outR;

        writeL = (writeL + 1) & bufMask;
        writeR = (writeR + 1) & bufMask;

        const double lfoNext = lfoS * rotC + lfoC * rotS;
        lfoC = lfoC * rotC - lfoS * rotS;
        lfoS = lfoNext;

        phase += phaseInc;
        if (phase >= 1.0f) phase -= 1.0f;
    }
    return fault;
}

} // namespace anamorph
