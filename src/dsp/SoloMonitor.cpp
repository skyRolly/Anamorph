#include "SoloMonitor.h"
#include "CrossoverRecovery.h"
#include <cmath>

namespace anamorph
{

void SoloMonitor::prepare (double sampleRate, int maxBlock)
{
    const bool retainedRequestValid = eligibleCrossoverTargets (targetF, sr);
    sr = sampleRate;
    if (retainedRequestValid && targetF[2] > juce::jmax (1000.0f, 0.45f * static_cast<float> (sr)))
        setCrossovers (targetF[0], targetF[1], targetF[2]);
    juce::ignoreUnused (maxBlock); // LR4Xover state is flat, not block-sized
    for (auto* b : { &bank[0], &bank[1] })
        for (int i = 0; i < 3; ++i)
            b->x[i].prepare (sampleRate);
    // ~12 ms cutoff crossfade for DISCRETE target jumps only, matching the
    // Multiband (0.8.10) and the gain crossfade below.
    fadeLen = juce::jmax (1, (int) std::lround (0.012 * sampleRate));
    // BASE cutoff rate cap, ~4 oct/s; the per-sample glide scales it with the
    // CURRENT cutoff above kRateRefHz (R(f) = 4 * max(1, f/300) oct/s), so the
    // swept-allpass shift stays ~0.42% of the crossing (~7 cents) instead of
    // a constant 1.25 Hz that only added drag lag at high crossings (see
    // MultibandWidth.h).
    glideStep = std::exp2 (4.0f / (float) sr);
    // One-pole demand of the slew-limited smoother (~20 ms), mirroring
    // MultibandWidth: de-staircases the UI cadence and tapers arrivals.
    smoothCoeff = 1.0f - std::exp (-1.0f / (0.02f * (float) sr));

    // ~12 ms crossfade: long enough to be click-free, short enough to feel instant.
    const double xfade = 0.012;
    passGain.reset (sampleRate, xfade);
    for (auto& g : bandGain) g.reset (sampleRate, xfade);

    reset();
}

void SoloMonitor::reset()
{
    for (auto* b : { &bank[0], &bank[1] })
        for (int i = 0; i < 3; ++i)
            b->x[i].reset();
    // Snap both banks to the target cutoffs and drop any fade in flight (reset
    // runs under the engine duck / at prepare, so the jump is inaudible).
    const auto cutoffs = crossoverRestartTargets (targetF, sr);
    setBankCutoffs (bank[0], cutoffs.data());
    setBankCutoffs (bank[1], cutoffs.data());
    if (eligibleCrossoverTargets (targetF, sr))
        std::copy_n (targetF, 3, prevTargetF);
    active      = 0;
    fading      = false;
    fadePos     = 0;
    pendingJump = false;
    passGain.setCurrentAndTargetValue (1.0f);     // settle to the true passthrough
    for (auto& g : bandGain) g.setCurrentAndTargetValue (0.0f);
    running = true; // bank just cleaned: warm by definition (no stale state to flush)
}

void SoloMonitor::setBankCutoffs (XoverBank& b, const float* cutoffs, int count) noexcept
{
    for (int i = 0; i < count; ++i)
    {
        b.f[i] = cutoffs[i];
        b.x[i].restoreCoefficients (sr, cutoffs[i]);
    }
    rememberCrossoverCutoffs (b.f, b.latched, b.latchedBits, count);
}

void SoloMonitor::setCrossovers (float f1, float f2, float f3) noexcept
{
    // Nyquist-safe clamp + ordering, identical to MultibandWidth (0.8.2): the monitor
    // mirrors the same band split, so it must reject the same out-of-range automation
    // that would otherwise blow up the Linkwitz-Riley coefficients.
    const float fMax = juce::jmax (1000.0f, 0.45f * (float) sr);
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
    f3 = juce::jmin (f3, fMax);
    f2 = juce::jmin (f2, f3 / 1.1f);
    f1 = juce::jmin (f1, f2 / 1.1f);
    lastRequestedF[0] = targetF[0] = f1;
    lastRequestedF[1] = targetF[1] = f2;
    lastRequestedF[2] = targetF[2] = f3;
}

bool SoloMonitor::process (float* left, float* right, int mask, int numSamples) noexcept
{
    const int active_ = mask & ((1 << bands) - 1);
    const bool anySolo = active_ != 0;

    const int crossovers = bands - 1; // 0..3
    auto heard = [active_] (int b) noexcept { return (active_ & (1 << b)) != 0; };

    // Targets for the click-free crossfade. The passthrough is heard when nothing is
    // soloed; each active band's gain is 1 only while that band is soloed. The bands
    // ABOVE the active count stay at 0 so a band-count change settles cleanly.
    passGain.setTargetValue (anySolo ? 0.0f : 1.0f);
    for (int b = 0; b < 4; ++b)
        bandGain[b].setTargetValue ((b <= crossovers && heard (b)) ? 1.0f : 0.0f);

    // ---- Settled fast path (H1, 0.8.9; cutoff-decoupled Wave 3) -------------
    // With nothing soloed and every smoother fully settled, each sample computes
    // exactly 1*in + 0*band0 + ... : the passthrough the header already documents
    // as the bit-exact true output. Skipping the whole loop reproduces it without
    // running 6 LR4 filters + 5 settled smoother ticks per sample (~half of the
    // transparent engine floor, measured 0.8.8). Exact compares, no epsilon: a
    // settled JUCE SmoothedValue holds its target exactly, and getNextValue() on
    // a settled smoother is mutation-free, so skipping it is state-identical.
    // The gate sits AFTER the setTargetValue calls above: any target change this
    // block arms the ramp -> isSmoothing() -> the crossfade advances as always.
    //
    // The GAINS alone prove the output -- the cutoffs do not appear in the
    // settled passthrough arithmetic. The original H1 gate also required every
    // cutoff within 0.05 Hz of its target, so a split DRAG with nothing soloed
    // woke the whole bank (6 LR4 + 5 smoother ticks + up to 3 tan updates per
    // sample, ~22 % of the engine's drag profile) just to compute that provable
    // passthrough for the entire drag + catch-up. Wave 3 drops the cutoff term:
    // the monitor stays cold through no-solo target movement. Nothing else
    // changes -- while cold the targets simply accumulate, and the existing
    // cold re-entry below already resets the filters and SNAPS the cutoffs to
    // the then-current targets under the engage crossfade (which is also why
    // gliding while inaudible was pure waste: re-entry discards that progress).
    // A >1.5-oct step landing while cold cannot mis-fire the jump-fade either:
    // re-entry runs BEFORE the fade trigger, so the snapped bank is already
    // within 0.1 oct of the targets and worthIt stays false.
    if (! anySolo && ! fading && ! passGain.isSmoothing()
        && ! (std::abs (passGain.getCurrentValue() - 1.0f) > 0.0f))
    {
        bool settled = true;
        for (int b = 0; b < 4 && settled; ++b)
            settled = ! bandGain[b].isSmoothing()
                   && ! (std::abs (bandGain[b].getCurrentValue()) > 0.0f);
        if (settled)
        {
            running = false; // filters go cold; the re-entry below re-warms them
            return false;
        }
    }

    // Cold re-entry (the engine's mbRunning warm/cold pattern): the filters were
    // skipped while the monitor sat at settled passthrough, so their state is
    // stale. Clear them and snap the cutoffs to their targets NOW, while every
    // band gain is still ~0 and the passthrough still carries the output -- the
    // ~12 ms crossfade below masks the fresh filters' charge-up exactly as it
    // masks a Multiband cold enable. The gain smoothers are NOT touched: their
    // just-set targets ARE the click-free crossfade.
    if (! running)
    {
        for (auto* b : { &bank[0], &bank[1] })
            for (int i = 0; i < 3; ++i)
                b->x[i].reset();
        const auto cutoffs = crossoverRestartTargets (targetF, sr);
        setBankCutoffs (bank[active], cutoffs.data());
        fading  = false;
        fadePos = 0;
        running = true;
    }

    // A lost coefficient set can otherwise return finite zeros at a settled
    // cutoff. Repair each bank before processing or copying its integrators.
    const auto repairCutoffs = [this, crossovers] (XoverBank& b)
    {
        const auto result = recoverCrossoverCutoffs (b.f, b.x, b.latched, b.latchedBits, crossovers, sr);
        if (result == CrossoverRecovery::lost) [[unlikely]]
            return false;
        for (int i = 0; i < crossovers; ++i)
            if (! b.x[i].coefficientsAreCurrent (sr)
                || (result == CrossoverRecovery::restored
                    && (! juce::exactlyEqual (b.x[i].getCutoffFrequency(), b.f[i])
                        || ! b.x[i].hasCoefficientsFor (sr, b.f[i])))) [[unlikely]]
                b.x[i].restoreCoefficients (sr, b.f[i]);
        return true;
    };
    const bool activeValid = repairCutoffs (bank[active]);
    const bool incomingValid = fading && repairCutoffs (bank[1 - active]);
    const bool lostBank = ! activeValid || (fading && ! incomingValid);
    const bool requestEligible = eligibleCrossoverTargets (targetF, sr);
    if (crossoverNeedsRestart (activeValid, incomingValid, active, fading, fadePos, pendingJump)) [[unlikely]]
    {
        const auto targets = crossoverRestartTargets (targetF, sr);
        auto& b = bank[active];
        for (int i = 0; i < crossovers; ++i)
            if (! canRetainCrossoverState (b.x[i], b.f[i], b.latched[i], b.latchedBits[i], sr))
                b.x[i].reset();
        setBankCutoffs (b, targets.data(), crossovers);
    }

    // DISCRETE-JUMP bank crossfade (0.8.10, mirrors MultibandWidth): only a
    // TARGET that stepped > kFadeThresholdOct since the previous block fades to
    // the state-copied idle bank -- one bounded event, its destination LATCHED
    // at fade start (movement during the fade waits; the glide below is paused).
    // Continuous movement of any speed glides per sample below under the
    // ~4 oct/s rate cap. A step mid-fade only sets pendingJump: after the fade
    // lands the trigger re-runs against the then-current targets, and a NEW
    // fade starts only if they are still > 0.1 oct away.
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
                    for (int i = 0; i < 3; ++i)
                        to.x[i].copyStateFrom (bank[active].x[i]);
                    setBankCutoffs (to, targetF);
                    fading  = true;
                    fadePos = 0;
                }
            }
        }
    }

    // One bank, one sample: the passthrough plus every band's gain-blended sum.
    // Identical arithmetic to the pre-0.8.10 single-bank loop (the gains are
    // hoisted -- each smoother still advances exactly once per sample).
    auto fault = LR4Xover::Fault::valid;
    auto runBank = [crossovers, &fault] (XoverBank& bk, float inL, float inR,
                                 float pg, const float* g,
                                 float& outL, float& outR) noexcept
    {
        float accL = pg * inL, accR = pg * inR;
        float curL = inL, curR = inR;
        for (int i = 0; i < crossovers; ++i)
        {
            float loL, hiL, loR, hiR;
            bk.x[i].processSample (0, curL, loL, hiL, &fault);
            bk.x[i].processSample (1, curR, loR, hiR, &fault);
            accL += g[i] * loL; accR += g[i] * loR;
            curL = hiL; curR = hiR;
        }
        accL += g[crossovers] * curL; accR += g[crossovers] * curR;
        outL = accL; outR = accR;
    };

    for (int n = 0; n < numSamples; ++n)
    {
        // SLEW-LIMITED cutoff smoother (0.8.10 + slow-drag fix): per sample
        // each active split moves by its ~20 ms one-pole demand toward the
        // target, clamped to the frequency-proportional cap
        // R(f) = 4 * max(1, f/kRateRefHz) oct/s (mirrors MultibandWidth;
        // rationale there); paused while a discrete-jump fade is in flight.
        if (! fading && requestEligible)
        {
            auto& bk = bank[active];
            for (int i = 0; i < crossovers; ++i)
            {
                const float gap = targetF[i] - bk.f[i];
                if (std::abs (gap) > 0.05f + 2.0e-4f * targetF[i])
                {
                    const float capMove = bk.f[i] * (glideStep - 1.0f)
                                        * juce::jmax (1.0f, bk.f[i] * (1.0f / kRateRefHz));
                    const float next = bk.f[i]
                                     + juce::jlimit (-capMove, capMove, gap * smoothCoeff);
                    // High-rate stall snap (0.8.10): above ~170 kHz the
                    // one-pole add can stop moving the float while |gap| is
                    // still ABOVE the eps (eps/stall margin 0.88-0.98x at
                    // 192 kHz), which would leave the settled fast path above
                    // unreachable forever. Never triggers at <= 96 kHz (the
                    // eps snap always fires first) -- full rationale in
                    // MultibandWidth.cpp.
                    bk.f[i] = ! (std::abs (next - bk.f[i]) > 0.0f) ? targetF[i] : next;
                }
                else if (! (std::abs (gap) > 0.0f))
                    continue;                       // settled exactly: filters hold
                else
                    bk.f[i] = targetF[i];           // terminal snap (float one-pole stall)
                bk.x[i].setCutoffFrequency (bk.f[i]);
            }
        }

        // Advance every smoother exactly once per sample (bank-independent).
        const float pg = passGain.getNextValue();
        float g[4];
        for (int b = 0; b <= crossovers; ++b) g[b] = bandGain[b].getNextValue();
        for (int b = crossovers + 1; b < 4; ++b) { g[b] = 0.0f; bandGain[b].getNextValue(); }

        const float inL = left[n], inR = right[n];

        if (fading)
        {
            float aL, aR, bL, bR;
            runBank (bank[active],     inL, inR, pg, g, aL, aR);
            runBank (bank[1 - active], inL, inR, pg, g, bL, bR);
            ++fadePos;
            const float w = (float) fadePos / (float) fadeLen; // ends at exactly 1
            left[n]  = aL + w * (bL - aL);
            right[n] = aR + w * (bR - aR);
            if (fadePos >= fadeLen)
            {
                active = 1 - active; // the new-cutoff bank takes over
                fading = false;      // a further move retriggers next block
            }
        }
        else
        {
            runBank (bank[active], inL, inR, pg, g, left[n], right[n]);
        }
    }
    auto& completed = bank[active];
    rememberCrossoverCutoffs (completed.f, completed.latched, completed.latchedBits, crossovers);
    return lostBank || LR4Xover::invalidatesObservation (fault);
}

} // namespace anamorph
