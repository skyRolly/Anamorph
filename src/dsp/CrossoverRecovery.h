#pragma once

#include "LR4Xover.h"
#include <algorithm>

namespace anamorph
{

// The split filters and the last configuration latched for this bank are
// independent sources of cutoff metadata. Recover a whole vector from one
// source so a newer target cannot slip between two older cutoffs.
inline bool recoverCrossoverCutoffs (float (&live)[3], const LR4Xover (&split)[3],
                                     const float (&latched)[3], const float (&target)[3],
                                     int count, double rate) noexcept
{
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    const auto inRange = [ceiling] (float f) { return f >= 20.0f && f <= ceiling; };
    if (std::all_of (live, live + count, inRange))
        return false;

    const auto coherent = [count, inRange] (const float* values) {
        for (int i = 0; i < count; ++i)
            if (! inRange (values[i]) || (i > 0 && values[i - 1] > values[i] / 1.1f))
                return false;
        return true;
    };
    const float filterCutoffs[] { split[0].getCutoffFrequency(), split[1].getCutoffFrequency(),
                                 split[2].getCutoffFrequency() };
    const float lastDefault = std::min (3000.0f, ceiling);
    const float defaults[] { 180.0f, 800.0f, lastDefault };
    const auto* source = coherent (filterCutoffs) ? filterCutoffs
                       : coherent (latched) ? latched
                       : coherent (target) ? target : defaults;
    std::copy_n (source, count, live);
    return true;
}

} // namespace anamorph
