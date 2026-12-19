#include "MonoMaker.h"
#include <cmath>

namespace anamorph
{

void MonoMaker::prepare (double sampleRate, int maxBlock)
{
    sr = sampleRate;
    juce::ignoreUnused (maxBlock); // LR4Xover state is flat, not block-sized
    xover.prepare (sampleRate);
    if (std::isfinite (targetFreq))
        setFrequency (targetFreq);
    snapToTargets();
    // Per-sample multiplicative slew cap (~8 octaves/sec): a fast Freq drag can no
    // longer sweep the IIR quickly enough to chirp / pitch-shift (feedback #9).
    glideCoeff = std::exp2 (8.0f / (float) sr);
    reset();
}

void MonoMaker::snapToTargets() noexcept
{
    // ADR-0009: a NaN target is ignored, as process()'s glide ignores it; the cutoff kept is re-clamped for this rate.
    currentFreq = std::isfinite (targetFreq) ? targetFreq : juce::jlimit (20.0f, juce::jmax (1000.0f, 0.45f * (float) sr), currentFreq);
    xover.setCutoffFrequency (currentFreq);
}

void MonoMaker::reset()
{
    xover.reset();
}

bool MonoMaker::process (float* left, float* right, int numSamples) noexcept
{
    if (! xover.coefficientsAreCurrent (sr)) [[unlikely]]
    {
        const float ceiling = juce::jmax (1000.0f, 0.45f * static_cast<float> (sr));
        const auto valid = [ceiling] (float value) { return value >= 20.0f && value <= ceiling; };
        if (! valid (currentFreq))
            currentFreq = valid (targetFreq) ? targetFreq : 120.0f;
        xover.restoreCoefficients (sr, currentFreq);
    }
    auto fault = LR4Xover::Fault::valid;
    for (int i = 0; i < numSamples; ++i)
    {
        // Glide the cutoff toward the target, capped at a fixed octaves/second
        // rate so the time-varying LR filter never modulates fast enough to
        // pitch-shift on a quick drag (feedback #9).
        if (std::abs (currentFreq - targetFreq) > 0.05f)
        {
            if (targetFreq > currentFreq) currentFreq = juce::jmin (targetFreq, currentFreq * glideCoeff);
            else                          currentFreq = juce::jmax (targetFreq, currentFreq / glideCoeff);
            xover.setCutoffFrequency (currentFreq);
        }

        float lowL, highL, lowR, highR;
        xover.processSample (0, left[i],  lowL, highL, &fault);
        xover.processSample (1, right[i], lowR, highR, &fault);

        const float monoLow = (lowL + lowR) * 0.5f; // collapse the low band to mono
        left[i]  = highL + monoLow;                 // highs untouched + mono lows
        right[i] = highR + monoLow;
    }
    return LR4Xover::invalidatesObservation (fault);
}

} // namespace anamorph
