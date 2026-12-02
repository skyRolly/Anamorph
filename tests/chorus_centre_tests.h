#pragma once

#include "dsp/ChorusEngine.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

namespace chorus_centre_tests
{
constexpr double centreMs = 4.0;

inline void test()
{
    std::printf ("ADR-0077: conventional Chorus centre, excursion and Amount blend\n");
    const struct
    {
        double hostRate;
        int oversampling;
        int hostBlock;
        float rate;
    } cases[] = {
        { 44100.0, 1, 64, 0.5f },
        { 48000.0, 2, 32, 1.0f },
        { 48000.0, 1, 128, 5.0f },
        { 96000.0, 4, 256, 2.0f },
        { 192000.0, 8, 512, 5.0f },
    };

    for (const auto& c : cases)
    {
        const double workingRate = c.hostRate * c.oversampling;
        const double samplesPerMs = workingRate / 1000.0;
        const int block = c.hostBlock * c.oversampling;
        const int warmup = (int) (0.025 * workingRate);
        const int frames = warmup + (int) (1.12 * workingRate / c.rate);
        std::vector<float> left ((size_t) block), right ((size_t) block);
        anamorph::ChorusEngine chorus;
        chorus.prepare (c.hostRate * 8.0);
        chorus.setWorkingRate (workingRate);
        chorus.setRate (c.rate);
        chorus.setAmount (1.0f);

        for (float depth : { 0.0f, 0.25f, 0.5f, 0.75f, 1.0f })
        {
            chorus.reset();
            chorus.setDepth (depth);
            chorus.snapToTargets();
            const double centre = centreMs * samplesPerMs;
            const double excursion = (0.3 + 1.7 * depth) * samplesPerMs;
            double lowL = std::numeric_limits<double>::infinity(), lowR = lowL;
            double highL = -lowL, highR = -lowR;
            double spread = 0.0, radiusError = 0.0;
            bool finite = true;
            for (int offset = 0; offset < frames; offset += block)
            {
                const int count = std::min (block, frames - offset);
                // Affine input survives linear interpolation. The difference from
                // the current frame recovers each tap's fractional read delay.
                constexpr float rampScale = 0x1p-22f;
                for (int i = 0; i < count; ++i)
                    left[(size_t) i] = right[(size_t) i] = (float) (offset + i) * rampScale;
                chorus.processBlock (left.data(), right.data(), count);
                for (int i = std::max (0, warmup - offset); i < count; i += 16)
                {
                    const double dL = offset + i - (double) left[(size_t) i] / rampScale;
                    const double dR = offset + i - (double) right[(size_t) i] / rampScale;
                    finite = finite && std::isfinite (dL) && std::isfinite (dR);
                    lowL = std::min (lowL, dL);
                    lowR = std::min (lowR, dR);
                    highL = std::max (highL, dL);
                    highR = std::max (highR, dR);
                    spread = std::max (spread, std::abs (dL - dR));
                    const double radius = std::hypot (dL - centre, dR - centre);
                    radiusError = std::max (radiusError, std::abs (radius - excursion));
                }
            }

            // One working sample allows float read-position rounding and the
            // finite phase sampling grid. The 14 ms voice misses by many samples.
            const auto near = [] (double actual, double expected) { return std::abs (actual - expected) <= 1.0; };
            const bool bounds = finite
                && near (lowL, centre - excursion) && near (lowR, centre - excursion)
                && near (highL, centre + excursion) && near (highR, centre + excursion)
                && std::min (lowL, lowR) > 1.0 && std::max (highL, highR) < 30.0 * samplesPerMs - 1.0;
            const bool quadrature = radiusError <= 1.0 && near (spread, std::sqrt (2.0) * excursion);
            if (! (bounds && quadrature))
                std::printf ("  %.0f Hz %dx, Rate %.2f, Depth %.2f, tap bounds %.4f..%.4f / %.4f..%.4f ms\n",
                             c.hostRate, c.oversampling, (double) c.rate, (double) depth,
                             lowL / samplesPerMs, highL / samplesPerMs, lowR / samplesPerMs, highR / samplesPerMs);
            check (bounds, "Chorus tap envelope fits both the requested centre and interpolation bounds");
            check (quadrature, "Chorus keeps the 90-degree trajectory and maximum L/R delay difference");
        }
    }

    // Rotation disabled at the leaf only to isolate the partly wet gain law.
    // The sine/cosine starts at 0/1. 48 kHz puts both taps on integer samples.
    anamorph::ChorusEngine frozen;
    frozen.prepare (48000.0 * 8.0);
    frozen.setWorkingRate (48000.0);
    frozen.setRate (0.0f);
    frozen.setDepth (0.5f);
    for (float amount : { 0.25f, 0.5f, 0.75f })
    {
        frozen.reset();
        frozen.setAmount (amount);
        frozen.snapToTargets();
        std::vector<float> left (960, 0.0f), right (960, 0.0f);
        left[0] = right[0] = 0.25f;
        frozen.processBlock (left.data(), right.data(), (int) left.size());
        const auto matches = [amount] (const std::vector<float>& signal, double wetFrame)
        {
            const float direct = 0.25f * (1.0f - amount);
            if (std::memcmp (signal.data(), &direct, sizeof direct) != 0)
                return false;

            const int first = (int) std::floor (wetFrame);
            const double frac = wetFrame - (double) first;
            double error = 0.0;
            for (int frame = 1; frame < (int) signal.size(); ++frame)
            {
                const double expected = frame == first ? 0.25 * amount * (1.0 - frac)
                                      : frame == first + 1 ? 0.25 * amount * frac : 0.0;
                error += std::abs (signal[(size_t) frame] - expected);
            }
            // Position derives from float ms-to-sample scaling even at integer taps.
            return error < 0.00005;
        };
        check (matches (left, 48.0 * centreMs)
                   && matches (right, 48.0 * (centreMs + 1.15)),
               "Chorus retains the direct and delayed gains and places the wet arrivals at the selected centre");
    }
}
}
