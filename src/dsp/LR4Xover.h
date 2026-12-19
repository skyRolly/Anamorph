#pragma once

#if !defined (ANAMORPH_LR4_DIAGNOSTIC)
#include "lr4_production/LR4Xover.h"
#else

#include <juce_dsp/juce_dsp.h>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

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
//  BIT-IDENTICAL to the JUCE filter while the float output and state are finite.
//  State storage uses four flat per-channel floats instead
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
    enum class Fault { valid, widerRecovered, invalidInput, invalidCoefficients, stateLostAfterOutput, stateLost };

    static bool invalidatesObservation (Fault fault) noexcept
    {
        return fault != Fault::valid && fault != Fault::widerRecovered;
    }

    float getCutoffFrequency() const noexcept { return cutoffFrequency; }

    bool coefficientsAreFinite() const noexcept
    {
        return allFinite (g, R2, h, cutoffFrequency) && std::isfinite (sampleRate);
    }

    // Bank owners check the coefficients last written together, before a block
    // consumes them. Cutoff metadata alone cannot verify the coefficient set.
    bool coefficientsAreCurrent (double rate) const noexcept
    {
        return coefficientsAreFinite() && juce::exactlyEqual (sampleRate, rate)
            && coefficientRecord == coefficientBits();
    }

    // Compare the actual coefficient set independently of its cutoff metadata.
    bool hasCoefficientsFor (double rate, float cutoff) const noexcept
    {
        LR4Xover expected;
        expected.restoreCoefficients (rate, cutoff);
        return juce::exactlyEqual (sampleRate, rate) && juce::exactlyEqual (g, expected.g)
            && juce::exactlyEqual (R2, expected.R2) && juce::exactlyEqual (h, expected.h);
    }

    void restoreCoefficients (double rate, float cutoff) noexcept
    {
        sampleRate = rate;
        setCutoffFrequency (cutoff);
    }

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
        coefficientRecord = other.coefficientRecord;
    }

    // Low/high split, one channel (0 or 1). Identical arithmetic to
    // juce::dsp::LinkwitzRileyFilter<float>::processSample (in, low, high).
    // The Dry owner opts into the last finite output and always consumes
    // its fault status before allowing the repaired state to run again.
    template<bool retainLastOutput = false, bool retainWetSections = false>
    void processSample (int channel, float inputValue, float& outputLow, float& outputHigh, Fault* fault = nullptr) noexcept
    {
        auto yH = (inputValue - (R2 + g) * s1[channel] - s2[channel]) * h;

        auto yB = g * yH + s1[channel];
        const auto next1 = g * yH + yB;

        auto yL = g * yB + s2[channel];
        const auto next2 = g * yB + yL;

        auto yH2 = (yL - (R2 + g) * s3[channel] - s4[channel]) * h;

        auto yB2 = g * yH2 + s3[channel];
        const auto next3 = g * yH2 + yB2;

        auto yL2 = g * yB2 + s4[channel];
        const auto next4 = g * yB2 + yL2;

        outputLow  = yL2;
        outputHigh = yL - R2 * yB + yH - yL2;
        if (! allFinite (next1, next2, next3, next4, outputLow, outputHigh)) [[unlikely]]
        {
            if constexpr (retainWetSections)
            {
                static_assert (! retainLastOutput);
                // A lost low section does not invalidate a lowpass ladder
                // that still has a representable state at this sample.
                const float previous3 = s3[channel], previous4 = s4[channel];
                auto observed = Fault::valid;
                recover<true, false> (channel, inputValue, outputLow, outputHigh, &observed);
                if (observed == Fault::stateLost)
                {
                    if (allFinite (next1, next2))
                    {
                        s1[channel] = next1;
                        s2[channel] = next2;
                    }
                    if (allFinite (next3, next4))
                    {
                        s3[channel] = next3;
                        s4[channel] = next4;
                    }
                    else if (! std::isfinite (yL) && allFinite (previous3, previous4))
                    {
                        // The second section cannot consume a lost input.
                        s3[channel] = previous3;
                        s4[channel] = previous4;
                    }
                }
                if (fault != nullptr && observed > *fault)
                    *fault = observed;
            }
            else
                recover<true, retainLastOutput> (channel, inputValue, outputLow, outputHigh, fault);
            return;
        }
        s1[channel] = next1;
        s2[channel] = next2;
        s3[channel] = next3;
        s4[channel] = next4;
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
    template<bool retainLastOutput = false>
    float processSampleAllpass (int channel, float inputValue, Fault* fault = nullptr) noexcept
    {
        auto yH = (inputValue - (R2 + g) * s1[channel] - s2[channel]) * h;

        auto yB = g * yH + s1[channel];
        const auto next1 = g * yH + yB;

        auto yL = g * yB + s2[channel];
        const auto next2 = g * yB + yL;

        auto output = yL - R2 * yB + yH;
        if (! allFinite (next1, next2, output)) [[unlikely]]
        {
            float unused {};
            recover<false, retainLastOutput> (channel, inputValue, unused, output, fault);
            return output;
        }
        s1[channel] = next1;
        s2[channel] = next2;
        return output;
    }

    // Keep paired ordinary arithmetic and validation in the same registers.
    // The scalar leaf handles rejected pairs and builds without this path.
    template<bool split, bool validateInput = false>
    bool tryProcessStereo (const std::array<float, 2>& input, std::array<float, 2>& low,
                           std::array<float, 2>& high) noexcept
    {
#if JUCE_INTEL && JUCE_USE_SIMD
        const auto load = [] (const float* lanes) noexcept
        {
            auto pair = _mm_setzero_ps();
            std::memcpy (&pair, lanes, sizeof (float) * 2);
            return pair;
        };
        const auto broadcast = [] (float value) noexcept
        {
            // Keep inactive lanes at zero through every arithmetic operation.
            const auto scalar = _mm_set_ss (value);
            return _mm_unpacklo_ps (scalar, scalar);
        };
        const auto store = [] (float* lanes, __m128 values) noexcept
        {
            std::memcpy (lanes, &values, sizeof (float) * 2);
        };
        const auto exponent = _mm_set1_epi32 (0x7f800000);
        const auto exponentFilled = [exponent] (__m128 values) noexcept
        {
            const auto found = _mm_and_si128 (_mm_castps_si128 (values), exponent);
            const auto uncertain = _mm_cmpeq_epi32 (found, exponent);
#if defined (__SSE4_1__) || defined (__AVX2__)
            return _mm_testz_si128 (uncertain, uncertain) == 0;
#else
            return _mm_movemask_ps (_mm_castsi128_ps (uncertain)) != 0;
#endif
        };
        const auto inputs = load (input.data());
        if constexpr (validateInput)
            if (exponentFilled (inputs)) [[unlikely]]
                return false;

        const auto vG = broadcast (g);
        const auto vR2 = broadcast (R2);
        const auto vH = broadcast (h);
        const auto vR2G = broadcast (R2 + g);
        const auto previous1 = load (s1);
        const auto previous2 = load (s2);
        const auto yH = _mm_mul_ps (_mm_sub_ps (_mm_sub_ps (inputs, _mm_mul_ps (vR2G, previous1)), previous2), vH);
        const auto gYH = _mm_mul_ps (vG, yH);
        const auto yB = _mm_add_ps (gYH, previous1);
        const auto next1 = _mm_add_ps (gYH, yB);
        const auto gYB = _mm_mul_ps (vG, yB);
        const auto yL = _mm_add_ps (gYB, previous2);
        const auto next2 = _mm_add_ps (gYB, yL);
        auto resultHigh = _mm_add_ps (_mm_sub_ps (yL, _mm_mul_ps (vR2, yB)), yH);
        auto words = _mm_or_ps (next1, next2);
        auto next3 = _mm_setzero_ps();
        auto next4 = _mm_setzero_ps();
        auto resultLow = _mm_setzero_ps();
        if constexpr (split)
        {
            const auto previous3 = load (s3);
            const auto previous4 = load (s4);
            const auto yH2 = _mm_mul_ps (_mm_sub_ps (_mm_sub_ps (yL, _mm_mul_ps (vR2G, previous3)), previous4), vH);
            const auto gYH2 = _mm_mul_ps (vG, yH2);
            const auto yB2 = _mm_add_ps (gYH2, previous3);
            next3 = _mm_add_ps (gYH2, yB2);
            const auto gYB2 = _mm_mul_ps (vG, yB2);
            resultLow = _mm_add_ps (gYB2, previous4);
            next4 = _mm_add_ps (gYB2, resultLow);
            resultHigh = _mm_sub_ps (resultHigh, resultLow);
            words = _mm_or_ps (words, _mm_or_ps (_mm_or_ps (next3, next4), resultLow));
        }
        words = _mm_or_ps (words, resultHigh);

        // Test each group's complete exponent inside its lane. Any invalid
        // word rejects both tentative histories before they are committed.
        if (exponentFilled (words)) [[unlikely]]
            return false;

        store (s1, next1);
        store (s2, next2);
        store (high.data(), resultHigh);
        if constexpr (split)
        {
            store (s3, next3);
            store (s4, next4);
            store (low.data(), resultLow);
        }
        return true;
#elif JUCE_ARM && JUCE_64BIT && JUCE_USE_ARM_NEON && JUCE_USE_SIMD && ! JUCE_WINDOWS
        const auto exponent = vdup_n_u32 (0x7f800000u);
        const auto exponentFilled = [exponent] (uint32x2_t words) noexcept
        {
            return vmaxv_u32 (vand_u32 (words, exponent)) == 0x7f800000u;
        };
        const auto wordsOf = [] (float32x2_t values) noexcept { return vreinterpret_u32_f32 (values); };
        const auto inputs = vld1_f32 (input.data());
        if constexpr (validateInput)
            if (exponentFilled (wordsOf (inputs))) [[unlikely]]
                return false;

        const auto vG = vdup_n_f32 (g);
        const auto vR2 = vdup_n_f32 (R2);
        const auto vH = vdup_n_f32 (h);
        const auto vR2G = vdup_n_f32 (R2 + g);
        const auto previous1 = vld1_f32 (s1);
        const auto previous2 = vld1_f32 (s2);

        // Match each scalar full expression. The compiler's existing Arm
        // contraction mode applies to both leaf forms.
        const auto yH = (inputs - vR2G * previous1 - previous2) * vH;
        const auto yB = vG * yH + previous1;
        const auto next1 = vG * yH + yB;
        const auto yL = vG * yB + previous2;
        const auto next2 = vG * yB + yL;
        auto resultHigh = yL - vR2 * yB + yH;
        auto words = vorr_u32 (wordsOf (next1), wordsOf (next2));
        auto next3 = vdup_n_f32 (0.0f);
        auto next4 = vdup_n_f32 (0.0f);
        auto resultLow = vdup_n_f32 (0.0f);
        if constexpr (split)
        {
            const auto previous3 = vld1_f32 (s3);
            const auto previous4 = vld1_f32 (s4);
            const auto yH2 = (yL - vR2G * previous3 - previous4) * vH;
            const auto yB2 = vG * yH2 + previous3;
            next3 = vG * yH2 + yB2;
            resultLow = vG * yB2 + previous4;
            next4 = vG * yB2 + resultLow;
            resultHigh = resultHigh - resultLow;
            words = vorr_u32 (words, vorr_u32 (vorr_u32 (wordsOf (next3), wordsOf (next4)), wordsOf (resultLow)));
        }
        if (exponentFilled (vorr_u32 (words, wordsOf (resultHigh)))) [[unlikely]]
            return false;

        vst1_f32 (s1, next1);
        vst1_f32 (s2, next2);
        vst1_f32 (high.data(), resultHigh);
        if constexpr (split)
        {
            vst1_f32 (s3, next3);
            vst1_f32 (s4, next4);
            vst1_f32 (low.data(), resultLow);
        }
        return true;
#else
        juce::ignoreUnused (input, low, high);
        return false;
#endif
    }

    // At the dry-bank boundary only the consumed sections can invalidate a lane.
    bool resetInvalidDryState (int channel, bool split) noexcept
    {
        if (std::isfinite (s1[channel]) && std::isfinite (s2[channel])
            && (! split || (std::isfinite (s3[channel]) && std::isfinite (s4[channel]))))
            return false;

        clearDryLane (channel, split);
        return true;
    }

    void clearDryLane (int channel, bool split) noexcept
    {
        s1[channel] = s2[channel] = 0.0f;
        if (split)
            s3[channel] = s4[channel] = 0.0f;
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
    friend struct LR4ExceptionalTestAccess;
    template<class... Values>
    static bool allFinite (Values... values) noexcept
    {
        // An Inf or NaN sets every exponent bit. If the OR sets them all,
        // mixed finite exponents can also be the cause. Check individually
        // in that case, including every tentative state before commitment.
        constexpr std::uint32_t exponent = 0x7f800000u;
        const auto combined = (std::bit_cast<std::uint32_t> (values) | ...);
        return (combined & exponent) != exponent || (std::isfinite (values) && ...);
    }

    template<bool split, bool retainLastOutput>
    void recover (int channel, float input, float& low, float& high, Fault* fault) noexcept
    {
        const auto report = [fault] (Fault observed) {
            if (fault != nullptr && observed > *fault)
                *fault = observed;
        };
        if (! std::isfinite (input))
        {
            report (Fault::invalidInput);
            // The fault arrived from outside this ladder. Keep it visible
            // to the existing upstream recovery owner.
            low = high = input;
            return;
        }
        if (! coefficientsAreFinite())
        {
            // A cutoff owner must replace the coefficients. Preserve the
            // integrators until that owner can establish whether they are valid.
            report (Fault::invalidCoefficients);
            low = high = 0.0f;
            return;
        }
        const bool previousStateValid = std::isfinite (s1[channel]) && std::isfinite (s2[channel])
            && (! split || (std::isfinite (s3[channel]) && std::isfinite (s4[channel])));
        if (previousStateValid)
        {
            const double gWide = g, rWide = R2, hWide = h;
            const auto fits = [] (double value) { return std::abs (value) <= std::numeric_limits<float>::max(); };
            const double yH = (input - (rWide + gWide) * s1[channel] - s2[channel]) * hWide;
            const double yB = gWide * yH + s1[channel];
            const double yL = gWide * yB + s2[channel];
            const double next1 = gWide * yH + yB;
            const double next2 = gWide * yB + yL;
            const double allpass = yL - rWide * yB + yH;
            double next3 = 0.0, next4 = 0.0, yL2 = 0.0;
            if constexpr (split)
            {
                const double yH2 = (yL - (rWide + gWide) * s3[channel] - s4[channel]) * hWide;
                const double yB2 = gWide * yH2 + s3[channel];
                yL2 = gWide * yB2 + s4[channel];
                next3 = gWide * yH2 + yB2;
                next4 = gWide * yB2 + yL2;
            }
            const double upper = allpass - yL2;
            if (fits (next1) && fits (next2) && fits (upper)
                && (! split || (fits (next3) && fits (next4) && fits (yL2))))
            {
                s1[channel] = static_cast<float> (next1);
                s2[channel] = static_cast<float> (next2);
                if constexpr (split)
                {
                    s3[channel] = static_cast<float> (next3);
                    s4[channel] = static_cast<float> (next4);
                }
                low = static_cast<float> (yL2);
                high = static_cast<float> (upper);
                report (Fault::widerRecovered);
                return;
            }
        }
        // There is no representable continuation. The peer lane keeps its state.
        const bool validLastOutput = retainLastOutput && previousStateValid
            && std::isfinite (high) && (! split || std::isfinite (low));
        report (validLastOutput ? Fault::stateLostAfterOutput : Fault::stateLost);
        s1[channel] = s2[channel] = 0.0f;
        if constexpr (split)
            s3[channel] = s4[channel] = 0.0f;
        if (! validLastOutput)
            low = high = 0.0f;
    }

    std::array<std::uint32_t, 4> coefficientBits() const noexcept
    {
        return { std::bit_cast<std::uint32_t> (g), std::bit_cast<std::uint32_t> (R2),
                 std::bit_cast<std::uint32_t> (h), std::bit_cast<std::uint32_t> (cutoffFrequency) };
    }

    void update() noexcept
    {
        // Same mixed-precision expressions as the JUCE filter: tan argument and
        // the h reciprocal in double, R2*g / g*g products rounded in float.
        g  = (float) std::tan (juce::MathConstants<double>::pi * cutoffFrequency / sampleRate);
        R2 = (float) std::sqrt (2.0);
        h  = (float) (1.0 / (1.0 + R2 * g + g * g));
        coefficientRecord = coefficientBits();
    }

    float g = 0.0f, R2 = 0.0f, h = 0.0f;
    float s1[2] {}, s2[2] {}, s3[2] {}, s4[2] {};

    double sampleRate      = 44100.0;
    float  cutoffFrequency = 2000.0f;
    std::array<std::uint32_t, 4> coefficientRecord {};
};

} // namespace anamorph

#endif
