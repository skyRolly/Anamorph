#pragma once

#include "LR4Xover.h"
#include <algorithm>

namespace anamorph
{

// Live metadata, split metadata and the last completed bank are independent.
// Recover one whole vector when they disagree, even if a bad value is in range.
inline bool recoverCrossoverCutoffs (float (&live)[3], const LR4Xover (&split)[3],
                                     float (&latched)[3], const float (&target)[3],
                                     int count, double rate) noexcept
{
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    const auto inRange = [ceiling] (float f) { return f >= 20.0f && f <= ceiling; };
    int matching = 0;
    while (matching < count && inRange (live[matching])
           && juce::exactlyEqual (live[matching], latched[matching])
           && juce::exactlyEqual (live[matching], split[matching].getCutoffFrequency()))
        ++matching;
    if (matching == count)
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
    const auto* source = coherent (latched) ? latched
                       : coherent (filterCutoffs) ? filterCutoffs
                       : coherent (target) ? target : defaults;
    std::copy_n (source, count, live);
    std::copy_n (live, count, latched);
    return true;
}

} // namespace anamorph
