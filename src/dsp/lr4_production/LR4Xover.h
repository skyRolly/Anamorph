#pragma once

#include <juce_dsp/juce_dsp.h>
#include <cmath>

namespace anamorph
{

// ============================================================================
//  LR4Xover  (flat-state Linkwitz-Riley 4th-order crossover -- Wave 2 / H6)
//
//  Drop-in replacement for the subset of juce::dsp::LinkwitzRileyFilter<float>
//  this project uses: exactly two channels, lowpass/highpass DUAL-output
//  processSample, reset, and a per-sample-glidable cutoff. The coefficient
//  derivation in update() and the TPT ladder in processSample() reproduce the
//  JUCE implementation expression-for-expression -- including which products
//  round in float and which sums run in double -- so the output is
//  BIT-IDENTICAL to the JUCE filter for every input and cutoff sequence.
//  The only change is the state storage: four flat per-channel floats instead
//  of four heap-allocated std::vectors (whose per-sample indexing was measured
//  at 4.5-7 % of every multiband/solo row in the Round-2 attribution).
//
//  If this ladder or update() is ever edited, it must be re-proven against
//  juce::dsp::LinkwitzRileyFilter on the full-engine twin dump -- the
//  bit-exactness is the contract that let it replace the JUCE filter without
//  an audible-change review.
// ============================================================================
class LR4Xover
{
public:
    void prepare (double newSampleRate) noexcept
    {
        sampleRate = newSampleRate;
        update();
        reset();
    }

    void reset() noexcept
    {
        s1[0] = s1[1] = s2[0] = s2[1] = 0.0f;
        s3[0] = s3[1] = s4[0] = s4[1] = 0.0f;
    }

    void setCutoffFrequency (float newCutoffFrequencyHz) noexcept
    {
        cutoffFrequency = newCutoffFrequencyHz;
        update();
    }

    // Adopt another crossover's ladder state (coefficients untouched). Used by
    // the fixed-cutoff bank crossfade: the incoming bank continues the outgoing
    // bank's integrator history, so its first samples carry no charge-up
    // transient and the ~12 ms fade only has the coefficient difference to mask.
    void copyStateFrom (const LR4Xover& other) noexcept
    {
        for (int c = 0; c < 2; ++c)
        {
            s1[c] = other.s1[c];
            s2[c] = other.s2[c];
            s3[c] = other.s3[c];
            s4[c] = other.s4[c];
        }
    }

    // Adopt another crossover's COEFFICIENTS (state untouched) -- Wave 3. The
    // four filters of one Multiband split (x / dx / ax / dax) always share the
    // same cutoff, so one update() -- one double tan + divide -- can serve all
    // of them. Bit-exact by construction: the adopted g/h ARE the values this
    // filter's own update() would produce for the same cutoff and sample rate,
    // and the stored cutoff/rate stay coherent for any later
    // setCutoffFrequency call.
    void copyCoefficientsFrom (const LR4Xover& other) noexcept
    {
        g  = other.g;
        R2 = other.R2;
        h  = other.h;
        cutoffFrequency = other.cutoffFrequency;
        sampleRate      = other.sampleRate;
    }

    // Low/high split, one channel (0 or 1). Identical arithmetic to
    // juce::dsp::LinkwitzRileyFilter<float>::processSample (in, low, high).
    void processSample (int channel, float inputValue, float& outputLow, float& outputHigh) noexcept
    {
        auto yH = (inputValue - (R2 + g) * s1[channel] - s2[channel]) * h;

        auto yB = g * yH + s1[channel];
        s1[channel] = g * yH + yB;

        auto yL = g * yB + s2[channel];
        s2[channel] = g * yB + yL;

        auto yH2 = (yL - (R2 + g) * s3[channel] - s4[channel]) * h;

        auto yB2 = g * yH2 + s3[channel];
        s3[channel] = g * yH2 + yB2;

        auto yL2 = g * yB2 + s4[channel];
        s4[channel] = g * yB2 + yL2;

        outputLow  = yL2;
        outputHigh = yL - R2 * yB + yH - yL2;
    }

    // 2nd-order allpass at the crossover, one channel -- Wave 3 (the 0.8.10
    // "allpass-biquad" follow-up recorded in PERFORMANCE_BUDGET.md). The
    // Multiband's phase compensation only ever consumes the SUM lo + hi of the
    // ladder above, and that sum telescopes:
    //   lo + hi = yL2 + (((yL - R2*yB) + yH) - yL2)  ~=  (yL - R2*yB) + yH,
    // i.e. the whole second TPT section cancels except for one float
    // subtract/add rounding pair (measured <= 1.2e-7 on +-0.7 noise, fixed and
    // per-sample-gliding cutoffs alike). This method computes the surviving
    // first-section expression directly -- half the ladder's arithmetic and
    // state traffic. NOT bit-identical to summing processSample's outputs
    // (class B, ~1 ulp/sample); it uses only s1/s2, so s3/s4 stay untouched
    // and a bank that mixes processSample and processSampleAllpass on the SAME
    // instance would desync -- the Multiband uses dedicated ax/dax instances
    // that only ever call this.
    float processSampleAllpass (int channel, float inputValue) noexcept
    {
        auto yH = (inputValue - (R2 + g) * s1[channel] - s2[channel]) * h;

        auto yB = g * yH + s1[channel];
        s1[channel] = g * yH + yB;

        auto yL = g * yB + s2[channel];
        s2[channel] = g * yB + yL;

        return yL - R2 * yB + yH;
    }

    // At the dry-bank boundary only the consumed sections can invalidate a lane.
    bool resetInvalidDryState (int channel, bool split) noexcept
    {
        if (std::isfinite (s1[channel]) && std::isfinite (s2[channel])
            && (! split || (std::isfinite (s3[channel]) && std::isfinite (s4[channel]))))
            return false;

        s1[channel] = s2[channel] = 0.0f;
        if (split)
            s3[channel] = s4[channel] = 0.0f;
        return true;
    }

    // Keep an independently valid section when its companion loses state.
    // Dedicated allpasses consume only the first section.
    bool repairInvalidLadder (bool split) noexcept
    {
        bool repaired = false;
        const auto repairSection = [&repaired] (float& first, float& second)
        {
            if (std::isfinite (first) && std::isfinite (second))
                return;
            first = second = 0.0f;
            repaired = true;
        };
        for (int channel = 0; channel < 2; ++channel)
        {
            repairSection (s1[channel], s2[channel]);
            if (split)
                repairSection (s3[channel], s4[channel]);
        }
        return repaired;
    }

private:
    friend struct WarmDryTestAccess;
    friend struct WetRecoveryTestAccess;
    void update() noexcept
    {
        // Same mixed-precision expressions as the JUCE filter: tan argument and
        // the h reciprocal in double, R2*g / g*g products rounded in float.
        g  = (float) std::tan (juce::MathConstants<double>::pi * cutoffFrequency / sampleRate);
        R2 = (float) std::sqrt (2.0);
        h  = (float) (1.0 / (1.0 + R2 * g + g * g));
    }

    float g = 0.0f, R2 = 0.0f, h = 0.0f;
    float s1[2] {}, s2[2] {}, s3[2] {}, s4[2] {};

    double sampleRate      = 44100.0;
    float  cutoffFrequency = 2000.0f;
};

} // namespace anamorph
