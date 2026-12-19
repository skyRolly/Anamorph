#include "MultibandWidth.h"
#include "CrossoverRecovery.h"
#include "MidSide.h"
#include <cmath>

namespace anamorph
{

void MultibandWidth::prepare (double sampleRate, int maxBlock)
{
    const bool retainedRequestValid = eligibleCrossoverTargets (targetF, sr);
    sr = sampleRate;
    if (retainedRequestValid && targetF[2] > juce::jmax (1000.0f, 0.45f * static_cast<float> (sr)))
        setCrossovers (targetF[0], targetF[1], targetF[2]);
    juce::ignoreUnused (maxBlock); // LR4Xover state is flat, not block-sized
    for (auto* b : { &bank[0], &bank[1] })
        for (auto* x : { &b->x[0], &b->x[1], &b->x[2], &b->dx[0], &b->dx[1], &b->dx[2],
                         &b->ax[0], &b->ax[1], &b->ax[2], &b->dax[0], &b->dax[1], &b->dax[2] })
            x->prepare (sampleRate);
    // ~12 ms cutoff crossfade for DISCRETE target jumps only: the house
    // click-free fade length (SoloMonitor / Multiband Enable use the same).
    fadeLen = juce::jmax (1, (int) std::lround (0.012 * sampleRate));
    // BASE cutoff rate cap, ~4 oct/s: a swept LR4 shifts every frequency by
    // 0.312*R Hz at sweep rate R, so at this rate the shift is ~1.25 Hz. The
    // per-sample glide scales this cap with the CURRENT cutoff above
    // kRateRefHz (R(f) = 4 * max(1, f/300) oct/s), holding the shift at a
    // constant ~0.42% of the crossing frequency (~7 cents) instead of a
    // constant 1.25 Hz -- the flat cap's whole budget went to low crossings
    // and only added drag lag at high ones (see MultibandWidth.h).
    glideStep = std::exp2 (4.0f / (float) sr);
    // One-pole demand of the slew-limited smoother (~20 ms): de-staircases
    // the 60 Hz UI target cadence and tapers arrivals (see MultibandWidth.h).
    smoothCoeff = 1.0f - std::exp (-1.0f / (0.02f * (float) sr));
    // One-pole on the band widths at ~20 ms (the global Width smoother's ramp),
    // so a fast band-width drag glides instead of stepping per block (0.7.0 #1).
    wCoeff = std::exp (-1.0f / (0.02f * (float) sr));
    for (int i = 0; i < 4; ++i) { currentW[i] = targetW[i]; }
    reset();
}

bool MultibandWidth::repairInvalidWetState (bool repairWidths) noexcept
{
    if (repairWidths)
        for (int i = 0; i < bands; ++i)
            if (! std::isfinite (currentW[i]) && std::isfinite (targetW[i]))
                currentW[i] = targetW[i];

    // Inspect only ladders that can still be consumed. A retired bank is
    // overwritten from the active bank before it can become incoming again.
    // A finite final Wet sample does not establish the next state is valid.
    bool repaired = false;
    for (int b = 0; b < 2; ++b)
        if (b == active || fading)
            for (int i = 0; i < bands - 1; ++i)
            {
                repaired |= bank[b].x[i].repairInvalidLadder (true);
                if (i > 0) repaired |= bank[b].ax[i].repairInvalidLadder (false);
            }
    return repaired;
}

void MultibandWidth::reset()
{
    for (auto* b : { &bank[0], &bank[1] })
        for (auto* x : { &b->x[0], &b->x[1], &b->x[2], &b->dx[0], &b->dx[1], &b->dx[2],
                         &b->ax[0], &b->ax[1], &b->ax[2], &b->dax[0], &b->dax[1], &b->dax[2] })
            x->reset();
    // Snap both banks to the target cutoffs and drop any fade in flight. reset()
    // only runs while the engine is ducked to silence (or in prepare / while the
    // enable blend is ~0), so the coefficient jump can never click and the bank
    // starts at its true crossovers when audio resumes.
    const auto cutoffs = crossoverRestartTargets (targetF, sr);
    setBankCutoffs (bank[0], cutoffs.data());
    setBankCutoffs (bank[1], cutoffs.data());
    if (eligibleCrossoverTargets (targetF, sr))
        std::copy_n (targetF, 3, prevTargetF);
    active      = 0;
    fading      = false;
    fadePos     = 0;
    pendingJump = false;
    dryRecoveryRemaining[0] = dryRecoveryRemaining[1] = 0;
    // Settle the width glide to its target (same silent-reset argument).
    for (int i = 0; i < 4; ++i) { currentW[i] = targetW[i]; }
}

void MultibandWidth::setBankCutoffs (XoverBank& b, const float* cutoffs, int count) noexcept
{
    for (int i = 0; i < count; ++i)
    {
        b.f[i] = cutoffs[i];
        // One tan per split (Wave 3): x computes the coefficients, the twins
        // adopt them -- the four filters of a split always share one cutoff, so
        // the adopted g/h are bit-identical to what their own update() would
        // produce. ax[0]/dax[0] are skipped: the compensation loop runs
        // i = 1..crossovers-1, so split 0 has no allpass to keep in sync.
        b.x[i].restoreCoefficients (sr, cutoffs[i]);
        b.dx[i].copyCoefficientsFrom (b.x[i]);    // dry twins stay phase-locked (KI #1)
        b.dryCutoffBits[i] = std::bit_cast<std::uint32_t> (cutoffs[i]);
        if (i > 0)
        {
            b.ax[i] .copyCoefficientsFrom (b.x[i]); // compensation allpasses share the split cutoff
            b.dax[i].copyCoefficientsFrom (b.x[i]);
        }
    }
    rememberCrossoverCutoffs (b.f, b.latched, b.latchedBits, count);
}

bool MultibandWidth::repairBankCutoffs (XoverBank& b, int count) noexcept
{
    const auto result = recoverCrossoverCutoffs (b.f, b.x, b.latched, b.latchedBits, count, sr);
    if (result == CrossoverRecovery::lost) [[unlikely]]
        return false;
    for (int i = 0; i < count; ++i)
    {
        const auto needsCoefficients = [this, result, cutoff = b.f[i]] (const LR4Xover& filter) {
            return ! filter.coefficientsAreCurrent (sr)
                || ! juce::exactlyEqual (filter.getCutoffFrequency(), cutoff)
                || (result == CrossoverRecovery::restored && ! filter.hasCoefficientsFor (sr, cutoff));
        };
        if (needsCoefficients (b.x[i])) [[unlikely]]
            b.x[i].restoreCoefficients (sr, b.f[i]);
        if (needsCoefficients (b.dx[i])) [[unlikely]]
            b.dx[i].copyCoefficientsFrom (b.x[i]);
        b.dryCutoffBits[i] = std::bit_cast<std::uint32_t> (b.f[i]);
        if (i > 0)
        {
            if (needsCoefficients (b.ax[i])) [[unlikely]]
                b.ax[i].copyCoefficientsFrom (b.x[i]);
            if (needsCoefficients (b.dax[i])) [[unlikely]]
                b.dax[i].copyCoefficientsFrom (b.x[i]);
        }
    }
    return true;
}

void MultibandWidth::copyBankState (XoverBank& to, const XoverBank& from) noexcept
{
    for (int i = 0; i < 3; ++i)
    {
        to.x[i]  .copyStateFrom (from.x[i]);
        to.dx[i] .copyStateFrom (from.dx[i]);
        to.ax[i] .copyStateFrom (from.ax[i]);
        to.dax[i].copyStateFrom (from.dax[i]);
    }
}

void MultibandWidth::setCrossovers (float f1, float f2, float f3) noexcept
{
    // Keep the three crossovers strictly ordered with a little separation, so a
    // drag can't cross them over. These are TARGETS; processBlock eases the live
    // cutoffs toward them under a ~4 oct/s rate cap (or a single bank crossfade
    // for a discrete multi-octave step -- ADR-0015).
    //
    // CRITICAL (0.8.2): clamp every crossover to a Nyquist-safe band [20 Hz, 0.45*sr]
    // BEFORE ordering. Automating a split toward 20 kHz used to push the ordered
    // separation (f3 >= f2*1.1 >= f1*1.21) above Nyquist, where the Linkwitz-Riley
    // coefficients blow up to NaN/Inf -- the "+600 dB" burst that left one channel
    // stuck and the other dead. The ceiling is enforced from the TOP down so the
    // 1.1x separation can never lift a cutoff past it, whatever the automation does.
    const float fMax = juce::jmax (1000.0f, 0.45f * (float) sr); // safe below Nyquist
    const float fMin = 20.0f;
    if (! (std::isfinite (f1) && std::isfinite (f2) && std::isfinite (f3))) [[unlikely]]
    {
        if (! (std::isfinite (f1) || std::isfinite (f2) || std::isfinite (f3)))
            return;
        // Complete the last accepted request and apply the current rate's bounds below.
        if (! std::isfinite (f1)) f1 = lastRequestedF[0];
        if (! std::isfinite (f2)) f2 = lastRequestedF[1];
        if (! std::isfinite (f3)) f3 = lastRequestedF[2];
    }
    f1 = juce::jlimit (fMin, fMax, f1);
    f2 = juce::jlimit (fMin, fMax, f2);
    f3 = juce::jlimit (fMin, fMax, f3);
    f2 = juce::jmax (f2, f1 * 1.1f);
    f3 = juce::jmax (f3, f2 * 1.1f);
    // Re-clamp downward so the separation never pushes a cutoff above the ceiling.
    f3 = juce::jmin (f3, fMax);
    f2 = juce::jmin (f2, f3 / 1.1f);
    f1 = juce::jmin (f1, f2 / 1.1f);
    lastRequestedF[0] = targetF[0] = f1;
    lastRequestedF[1] = targetF[1] = f2;
    lastRequestedF[2] = targetF[2] = f3;
}

bool MultibandWidth::processBlock (float* left, float* right, int numSamples,
                                   const float* dryInL, const float* dryInR,
                                   float* dryOutL, float* dryOutR) noexcept
{
    const bool align = (dryOutL != nullptr && dryOutR != nullptr
                        && dryInL != nullptr && dryInR != nullptr);

    // One band: a plain MS width on the whole signal, no crossovers. With no
    // crossover the reconstruction is identity (A == 1), so the dry is already
    // phase-identical -- just pass it through unchanged.
    if (bands <= 1)
    {
        for (int n = 0; n < numSamples; ++n)
        {
            currentW[0] = targetW[0] + (currentW[0] - targetW[0]) * wCoeff;
            applyWidth (left[n], right[n], currentW[0]);
        }
        if (align)
            for (int n = 0; n < numSamples; ++n) { dryOutL[n] = dryInL[n]; dryOutR[n] = dryInR[n]; }
        return false;
    }

    const int crossovers = bands - 1; // 1..3

    // Repair each live bank before cutoff comparisons or integrator copying.
    const bool activeValid = repairBankCutoffs (bank[active], crossovers);
    const bool incomingValid = fading && repairBankCutoffs (bank[1 - active], crossovers);
    const bool lostWetBank = ! activeValid || (fading && ! incomingValid);
    const bool requestEligible = eligibleCrossoverTargets (targetF, sr);
    if (crossoverNeedsRestart (activeValid, incomingValid, active, fading, fadePos, pendingJump)) [[unlikely]]
    {
        const auto targets = crossoverRestartTargets (targetF, sr);
        auto& b = bank[active];
        for (int i = 0; i < crossovers; ++i)
        {
            const auto resetWetIfLost = [this, &b, i] (LR4Xover& filter) {
                if (! canRetainCrossoverState (filter, b.f[i], b.latched[i], b.latchedBits[i], sr))
                    filter.reset();
            };
            const auto resetDryIfLost = [this, cutoff = std::bit_cast<float> (b.dryCutoffBits[i])] (LR4Xover& filter) {
                if (! canRetainCrossoverState (filter, cutoff, sr))
                {
                    filter.reset();
                    // The restart discards both lanes before per-sample fault
                    // tracking starts. Preserve the return until Dry is read.
                    dryRecoveryRemaining[0] = dryRecoveryRemaining[1] = fadeLen;
                }
            };
            resetWetIfLost (b.x[i]);
            resetDryIfLost (b.dx[i]);
            if (i > 0)
            {
                resetWetIfLost (b.ax[i]);
                resetDryIfLost (b.dax[i]);
            }
        }
        setBankCutoffs (b, targets.data(), crossovers);
    }

    // DISCRETE-JUMP bank crossfade (0.8.10): only a TARGET that stepped more
    // than kFadeThresholdOct since the previous block (an automation step or
    // preset-style snap -- a mouse drag at UI cadence never steps that far in
    // one block) hands the newest cutoffs to the idle bank -- which adopts the
    // active bank's ladder state, so it starts transient-free -- and fades the
    // output over to it: one bounded transition event instead of a multi-second
    // crawl. Continuous movement of ANY speed never fades; it glides per sample
    // under the ~4 oct/s cap below. The fade's destination is LATCHED when the
    // fade starts (setBankCutoffs on the incoming bank): target movement during
    // the fade -- step or glide (the glide below is paused) -- WAITS. A step
    // arriving mid-fade only sets pendingJump; once the fade lands, the next
    // block re-runs this trigger against the targets as they stand THEN, and a
    // NEW fade starts only if they are still > 0.1 oct away (worthIt skips a
    // target that came back meanwhile); smaller residues drain via the glide.
    if (requestEligible)
    {
        bool step = pendingJump;
        for (int i = 0; i < crossovers && ! step; ++i)
            step = std::abs (std::log2 (targetF[i] / prevTargetF[i])) > kFadeThresholdOct;
        for (int i = 0; i < 3; ++i) prevTargetF[i] = targetF[i];

        if (step)
        {
            if (fading)
                pendingJump = true;             // remember; re-check once this fade lands
            else
            {
                bool worthIt = false;           // skip if the target came back meanwhile
                for (int i = 0; i < crossovers && ! worthIt; ++i)
                    worthIt = std::abs (std::log2 (bank[active].f[i] / targetF[i])) > 0.1f;
                pendingJump = false;
                if (worthIt)
                {
                    auto& to = bank[1 - active];
                    copyBankState (to, bank[active]);
                    setBankCutoffs (to, targetF);
                    fading  = true;
                    fadePos = 0;
                }
            }
        }
    }

    // Re-sync the dry bank's cutoffs to the live (possibly gliding) values at
    // block start, so a block that resumes aligning starts phase-matched -- the
    // per-sample glide below only updates dx/dax while align is on, exactly like
    // the pre-0.8.10 glide (Known Issue #1). The dry compensation allpasses
    // re-sync with it. (A fade needs none of this: setBankCutoffs assigns all
    // twelve filters of the incoming bank.)
    if (align && ! fading)
    {
        auto& bk = bank[active];
        for (int i = 0; i < crossovers; ++i)
        {
            // x[i] always holds the coefficients for bk.f[i] (every write of
            // f[i] pairs with an x[i] update), so the dry twins adopt them
            // instead of re-running the identical tan (Wave 3, bit-exact).
            // dax[0] is never processed (the compensation loop starts at 1).
            bk.dx[i].copyCoefficientsFrom (bk.x[i]);
            if (i > 0) bk.dax[i].copyCoefficientsFrom (bk.x[i]);
        }
    }

    // A vetted active bank at its finite targets holds for the whole block.
    // Keep glide checks through a fade, which can land partway through it.
    const bool glideCutoffs = requestEligible && (fading
        || ! std::equal (targetF, targetF + crossovers, bank[active].f,
                         [] (float target, float live) { return std::isfinite (live) && juce::exactlyEqual (target, live); }));

    // setBandCount bounds the active count. Select once before consuming samples.
    switch (crossovers)
    {
        case 1:
            return processPreparedBanks<1> (left, right, numSamples, dryInL, dryInR,
                                           dryOutL, dryOutR, align, glideCutoffs) || lostWetBank;
        case 2:
            return processPreparedBanks<2> (left, right, numSamples, dryInL, dryInR,
                                           dryOutL, dryOutR, align, glideCutoffs) || lostWetBank;
        default:
            return processPreparedBanks<3> (left, right, numSamples, dryInL, dryInR,
                                           dryOutL, dryOutR, align, glideCutoffs) || lostWetBank;
    }
}

template<int crossovers>
bool MultibandWidth::processPreparedBanks (float* left, float* right, int numSamples,
                                          const float* dryInL, const float* dryInR,
                                          float* dryOutL, float* dryOutR,
                                          bool align, bool glideCutoffs) noexcept
{
    // Full reconstruction of one sample through one bank. Identical arithmetic
    // (expression for expression) to the pre-0.8.10 single-bank loop, so the
    // settled output is bit-exact with it:
    //   band 0 peels off and seeds the running low-sum; each higher split first
    //   phase-aligns the low-sum through THAT split's allpass (LR4 lo+hi), then
    //   peels + adds the next band, telescoping the sum to A1.A2.A3 (flat); the
    //   final remainder is the top band (it already carries every split's
    //   high-side phase).
    auto wetFault = LR4Xover::Fault::valid;
    auto runWet = [this, &wetFault] (XoverBank& bk, float inL, float inR,
                                      float& outL, float& outR) noexcept
    {
        const auto splitStereo = [&wetFault] (LR4Xover& filter, std::array<float, 2>& high,
                                              std::array<float, 2>& low) noexcept
        {
            if (! filter.tryProcessStereo<true> (high, low, high))
            {
                filter.processSample<false, true> (0, high[0], low[0], high[0], &wetFault);
                filter.processSample<false, true> (1, high[1], low[1], high[1], &wetFault);
            }
        };
        std::array high { inL, inR };
        std::array<float, 2> low;
        splitStereo (bk.x[0], high, low);
        applyWidth (low[0], low[1], currentW[0]);
        auto sum = low;

        for (int i = 1; i < crossovers; ++i)
        {
            // Direct 2nd-order allpass (Wave 3): the lo+hi sum the compensation
            // consumes IS the ladder's first section -- see processSampleAllpass.
            if (! bk.ax[i].tryProcessStereo<false> (sum, low, sum))
            {
                sum[0] = bk.ax[i].processSampleAllpass (0, sum[0], &wetFault);
                sum[1] = bk.ax[i].processSampleAllpass (1, sum[1], &wetFault);
            }

            splitStereo (bk.x[i], high, low);
            applyWidth (low[0], low[1], currentW[i]);
            sum[0] += low[0]; sum[1] += low[1];
        }

        applyWidth (high[0], high[1], currentW[crossovers]);
        outL = sum[0] + high[0];
        outR = sum[1] + high[1];
    };

    // The dry twin: reconstruct the dry through the SAME fixed crossovers at unit
    // width -- the full A(dry) -- so it is phase-identical to the wet at every
    // instant, including mid-fade (both sides of the fade are blended with the
    // same weights), and the dry/wet Mix never combs (KI #1 + flat recombination).
    struct DryLoss
    {
        int firstUnusable;
        unsigned unavailableSplits = 0;
        unsigned unavailableAllpasses = 0;
        bool trajectoryLost = false;
    };
    DryLoss losses[2][2] { { { numSamples }, { numSamples } }, { { numSamples }, { numSamples } } };
    const int startingBank = active;
    int retiredEnd = 0;
    auto continueDry = [] <bool healthyAtEntry = false> (XoverBank& filters, int lane, float clean, int frame, DryLoss& loss,
                           int first, bool skipFirstAllpass, float acc, float current) noexcept
    {
        if (! std::isfinite (clean))
            return clean;

        using Fault = LR4Xover::Fault;
        const auto recordLeafFault = [&loss, frame] (Fault fault, unsigned& unavailable, unsigned bit) {
            if (fault == Fault::valid || fault == Fault::widerRecovered)
                return true;
            unavailable |= bit;
            loss.trajectoryLost = true;
            // Keep this sample if only the continuation was lost. The
            // cleared integrators must wait for the repaired block boundary.
            const bool lastIsValid = fault == Fault::stateLostAfterOutput;
            loss.firstUnusable = juce::jmin (loss.firstUnusable, frame + (lastIsValid ? 1 : 0));
            return lastIsValid;
        };
        bool accAvailable = true, highAvailable = true;
        unsigned bit = 1u << first;
        for (int i = first; i < crossovers; ++i, bit <<= 1)
        {
            // An unavailable accumulated low path cannot feed its next allpass.
            // The independently available high path can still advance its split.
            if (i > 0 && (i != first || ! skipFirstAllpass))
            {
                Fault fault = Fault::invalidInput;
                if (accAvailable && (healthyAtEntry || (loss.unavailableAllpasses & bit) == 0) && std::isfinite (acc))
                {
                    fault = Fault::valid;
                    acc = filters.dax[i].processSampleAllpass<true> (lane, acc, &fault);
                }
                accAvailable = recordLeafFault (fault, loss.unavailableAllpasses, bit);
            }
            Fault fault = Fault::invalidInput;
            float low = 0.0f, high = 0.0f;
            if (highAvailable && (healthyAtEntry || (loss.unavailableSplits & bit) == 0))
            {
                fault = Fault::valid;
                filters.dx[i].processSample<true> (lane, current, low, high, &fault);
            }
            highAvailable = recordLeafFault (fault, loss.unavailableSplits, bit);
            accAvailable = accAvailable && highAvailable;
            if (accAvailable)
                acc = i == 0 ? low : acc + low;
            current = high;
        }
        return frame < loss.firstUnusable ? acc + current : clean;
    };

    auto runDry = [&continueDry] (XoverBank& filters, float cleanL, float cleanR,
                                 int frame, DryLoss (&loss)[2]) noexcept
    {
        std::array<float, 2> acc {}, current { cleanL, cleanR };
        const auto scalar = [&] <bool healthyAtEntry = false> (int first, bool skipFirstAllpass) noexcept
        {
            return std::array {
                continueDry.template operator()<healthyAtEntry> (filters, 0, cleanL, frame, loss[0], first, skipFirstAllpass, acc[0], current[0]),
                continueDry.template operator()<healthyAtEntry> (filters, 1, cleanR, frame, loss[1], first, skipFirstAllpass, acc[1], current[1])
            };
        };

        if (loss[0].trajectoryLost || loss[1].trajectoryLost) [[unlikely]]
            return scalar (0, false);

        // No lane has recorded a lost leaf. A rejected pair leaves both
        // histories untouched, and scalar recovery visits each leaf only
        // once, so the prior-frame availability masks need no checks.
        // Guard both clean inputs before starting the first split. The
        // current high pair from a successful split is already validated.
        if (! filters.dx[0].tryProcessStereo<true, true> (current, acc, current)) [[unlikely]]
            return scalar.template operator()<true> (0, false);

        for (int i = 1; i < crossovers; ++i)
        {
            std::array<float, 2> low;
            if (! filters.dax[i].tryProcessStereo<false, true> (acc, low, acc)) [[unlikely]]
                return scalar.template operator()<true> (i, false);

            // Keep the validated prefix. A rejected pair has consumed no
            // state, so scalar recovery starts at this split.
            if (! filters.dx[i].tryProcessStereo<true> (current, low, current)) [[unlikely]]
                return scalar.template operator()<true> (i, true);
            for (std::size_t lane = 0; lane < acc.size(); ++lane)
                acc[lane] += low[lane];
        }
        return std::array { acc[0] + current[0], acc[1] + current[1] };
    };

    for (int n = 0; n < numSamples; ++n)
    {
        // SLEW-LIMITED cutoff smoother (0.8.10 + slow-drag fix): per sample
        // each active split moves by its ~20 ms one-pole demand toward the
        // target, clamped to the frequency-proportional cap
        // R(f) = 4 * max(1, f/kRateRefHz) oct/s -- the swept-allpass shift
        // stays <= ~7 cents of the crossing above 300 Hz (<= 1.25 Hz below),
        // the demand's one-pole leg de-staircases the UI cadence and tapers
        // arrivals, and drags track 1:1 up to the cap (see MultibandWidth.h)
        // -- while the reconstruction stays a true flat-magnitude LR4 allpass
        // at every instant. Paused while a discrete-jump fade is in flight
        // (its banks hold fixed coefficients); residues keep gliding the
        // block after the fade lands.
        if (glideCutoffs && ! fading)
        {
            auto& bk = bank[active];
            for (int i = 0; i < crossovers; ++i)
            {
                const float gap = targetF[i] - bk.f[i];
                // The snap eps scales with f: a float one-pole stalls once
                // gap*coeff < ulp(f)/2 (resting gap ulp(f)/(2*coeff)), and the
                // terminal snap is <= 0.35 cents -- inaudible (see
                // MultibandWidth.h).
                if (std::abs (gap) > 0.05f + 2.0e-4f * targetF[i])
                {
                    // Cap move per sample: f * (2^(R(f)/sr) - 1), with the
                    // linearised exponent (exact to ~3e-5 even at 20 kHz).
                    const float capMove = bk.f[i] * (glideStep - 1.0f)
                                        * juce::jmax (1.0f, bk.f[i] * (1.0f / kRateRefHz));
                    const float next = bk.f[i]
                                     + juce::jlimit (-capMove, capMove, gap * smoothCoeff);
                    // High-rate stall snap (0.8.10): above ~170 kHz the eps no
                    // longer covers the float stall -- at 192 kHz the one-pole
                    // add stops moving the float while |gap| is still ABOVE
                    // the eps (eps/stall margin 0.88-0.98x just past every
                    // binade edge >= 2048 Hz; resting gap ulp(f)/(2*coeff) =
                    // 3.75 Hz at a 16.4 kHz split, doubling per binade up to
                    // 15 Hz at the 86.4 kHz Nyquist-clamp ceiling), so the eps
                    // snap could never fire, the cutoff sat off-target
                    // forever, and the solo monitor's settled fast path never
                    // engaged. Snap exactly when the add can no longer move
                    // the float: at <= 96 kHz this never triggers (margin
                    // >= 1.76x -- the eps snap always fires first, sequence
                    // bit-identical), and at 192 kHz it lands within
                    // ~0.4 cents of the target at ANY cutoff, the same
                    // inaudibility bound as the eps snap. (Exact compare, house idiom: the
                    // difference of equal floats is exactly 0.)
                    bk.f[i] = ! (std::abs (next - bk.f[i]) > 0.0f) ? targetF[i] : next;
                }
                else if (! (std::abs (gap) > 0.0f))
                    continue;                       // settled exactly: filters hold
                else
                    bk.f[i] = targetF[i];           // terminal snap
                // One tan per moving split (Wave 3): x computes, the twins
                // adopt bit-identical coefficients -- 12 tan/sample worst case
                // (3 splits, dry aligned) becomes 3. ax[0]/dax[0] are never
                // processed (the compensation loop starts at split 1), so
                // split 0 skips them entirely.
                bk.x[i].setCutoffFrequency (bk.f[i]);
                if (i > 0) bk.ax[i].copyCoefficientsFrom (bk.x[i]); // compensation allpass glides with its split
                if (align)
                {
                    bk.dx[i].copyCoefficientsFrom (bk.x[i]);        // dry bank locked to the wet
                    if (i > 0) bk.dax[i].copyCoefficientsFrom (bk.x[i]);
                }
            }
        }

        // Glide each active band width toward its target (one-pole), so a fast
        // band-width drag never steps the side-gain between blocks (0.7.0 #1).
        // Shared by both banks: a fade never changes a band's width.
        for (int i = 0; i <= crossovers; ++i)
            currentW[i] = targetW[i] + (currentW[i] - targetW[i]) * wCoeff;

        if (fading)
        {
            auto& from = bank[active];
            auto& to   = bank[1 - active];

            float aL, aR, bL, bR;
            runWet (from, left[n], right[n], aL, aR);
            runWet (to,   left[n], right[n], bL, bR);
            ++fadePos;
            const float w = (float) fadePos / (float) fadeLen; // ends at exactly 1
            left[n]  = aL + w * (bL - aL);
            right[n] = aR + w * (bR - aR);

            if (align)
            {
                const auto da = runDry (from, dryInL[n], dryInR[n], n, losses[active]);
                const auto db = runDry (to,   dryInL[n], dryInR[n], n, losses[1 - active]);
                dryOutL[n] = da[0] + w * (db[0] - da[0]);
                dryOutR[n] = da[1] + w * (db[1] - da[1]);
            }

            if (fadePos >= fadeLen)
            {
                retiredEnd = n + 1;
                active = 1 - active; // the new-cutoff bank takes over
                fading = false;      // a further move retriggers next block
            }
        }
        else
        {
            runWet (bank[active], left[n], right[n], left[n], right[n]);
            if (align)
            {
                if (dryOutL == dryInR) [[unlikely]]
                {
                    // Such a destination aliases the right input. Preserve
                    // the existing left write before reading that input.
                    dryOutL[n] = continueDry (bank[active], 0, dryInL[n], n, losses[active][0], 0, false, 0.0f, dryInL[n]);
                    dryOutR[n] = continueDry (bank[active], 1, dryInR[n], n, losses[active][1], 0, false, 0.0f, dryInR[n]);
                }
                else
                {
                    const auto dry = runDry (bank[active], dryInL[n], dryInR[n], n, losses[active]);
                    dryOutL[n] = dry[0];
                    dryOutR[n] = dry[1];
                }
            }
        }
    }
    if (align)
        for (int lane = 0; lane < 2; ++lane)
        {
            // Clear only filters whose trajectory did not reach the block
            // boundary. A retired bank's state is overwritten before reuse.
            for (int b = 0; b < 2; ++b)
                if (b == active || fading)
                    for (int i = 0; i < crossovers; ++i)
                    {
                        const unsigned bit = 1u << i;
                        if ((losses[b][lane].unavailableSplits & bit) != 0)
                            bank[b].dx[i].clearDryLane (lane, true);
                        if ((losses[b][lane].unavailableAllpasses & bit) != 0)
                            bank[b].dax[i].clearDryLane (lane, false);
                    }
            const auto& live = losses[active][lane];
            const auto& other = losses[1 - active][lane];
            const int firstLiveLoss = fading ? juce::jmin (live.firstUnusable, other.firstUnusable) : live.firstUnusable;
            const int firstRetiredLoss = retiredEnd == 0 ? numSamples : losses[startingBank][lane].firstUnusable;
            recoverDryLane (lane, lane == 0 ? dryInL : dryInR, lane == 0 ? dryOutL : dryOutR, numSamples,
                            firstLiveLoss, firstRetiredLoss, retiredEnd,
                            live.trajectoryLost || (fading && other.trajectoryLost));
        }

    auto& completed = bank[active];
    rememberCrossoverCutoffs (completed.f, completed.latched, completed.latchedBits, crossovers);
    if (align)
        std::copy_n (completed.latchedBits, crossovers, completed.dryCutoffBits);
    return LR4Xover::invalidatesObservation (wetFault);
}

void MultibandWidth::recoverDryLane (int channel, const float* clean, float* aligned, int count,
                                       int firstLiveLoss, int firstRetiredLoss,
                                       int retiredEnd, bool liveTrajectoryLost) noexcept
{
    auto& remaining = dryRecoveryRemaining[channel];
    uint32_t worst = 0;
    for (int i = 0; i < count; ++i)
        worst = juce::jmax (worst, std::bit_cast<uint32_t> (aligned[i]) & 0x7f800000u);
    if (remaining != 0 || worst == 0x7f800000u || firstLiveLoss < count || firstRetiredLoss < retiredEnd)
        for (int i = 0; i < count; ++i)
        {
            const bool lost = i >= firstLiveLoss || (i >= firstRetiredLoss && i < retiredEnd);
            // A float blend can overflow with two healthy banks. The output
            // check still substitutes clean Dry even with no leaf fault.
            if (lost || ! std::isfinite (aligned[i]))
            {
                aligned[i] = clean[i];
                remaining = fadeLen;
            }
            else if (remaining > 0 && std::isfinite (clean[i]))
            {
                const double a = double (--remaining) / double (fadeLen);
                aligned[i] = static_cast<float> (a * clean[i] + (1.0 - a) * aligned[i]);
            }
        }

    if (liveTrajectoryLost)
        remaining = fadeLen;

    // Audit the state that can still be consumed. A retired bank is overwritten
    // from the live bank before use. A finite final sample does not prove state.
    for (int b = 0; b < 2; ++b)
        if (b == active || fading)
            for (int i = 0; i < bands - 1; ++i)
            {
                if (bank[b].dx[i].resetInvalidDryState (channel, true))
                    remaining = fadeLen;
                if (i > 0 && bank[b].dax[i].resetInvalidDryState (channel, false))
                    remaining = fadeLen;
            }
}

} // namespace anamorph
