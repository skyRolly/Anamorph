#pragma once

#include "LR4Xover.h"
#include <algorithm>
#include <array>

namespace anamorph
{

enum class CrossoverRecovery { unchanged, restored, lost };

inline void rememberCrossoverCutoffs (const float (&live)[3], float (&latched)[3],
                                      std::uint32_t (&savedBits)[3], int count) noexcept
{
    for (int i = 0; i < count; ++i)
    {
        latched[i] = live[i];
        savedBits[i] = std::bit_cast<std::uint32_t> (live[i]);
    }
}

inline CrossoverRecovery recoverCrossoverCutoffs (float (&live)[3], const LR4Xover (&split)[3],
                                                   float (&latched)[3], std::uint32_t (&savedBits)[3],
                                                   int count, double rate) noexcept
{
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    const auto inRange = [ceiling] (float f) { return f >= 20.0f && f <= ceiling; };
    const auto same = [] (float a, float b) { return juce::exactlyEqual (a, b); };
    int matching = 0;
    while (matching < count && inRange (live[matching])
           && (matching == 0 || live[matching - 1] < live[matching])
           && same (live[matching], latched[matching])
           && std::bit_cast<std::uint32_t> (latched[matching]) == savedBits[matching]
           && same (live[matching], split[matching].getCutoffFrequency())
           && split[matching].coefficientsAreCurrent (rate))
        ++matching;
    if (matching == count)
        return CrossoverRecovery::unchanged;

    // The live glide can temporarily narrow the target's 1.1 separation.
    // Recover the whole vector from a single bank-local timepoint.
    const auto validLive = [count, inRange] (const float* values) {
        for (int i = 0; i < count; ++i)
            if (! inRange (values[i]) || (i > 0 && values[i - 1] >= values[i]))
                return false;
        return true;
    };
    const auto corroborated = [count, rate, &split, &validLive] (const float* values) {
        if (! validLive (values))
            return false;
        for (int i = 0; i < count; ++i)
            if (! split[i].hasCoefficientsFor (rate, values[i]))
                return false;
        return true;
    };
    const float filterCutoffs[] { split[0].getCutoffFrequency(), split[1].getCutoffFrequency(),
                                 split[2].getCutoffFrequency() };
    bool recordValid = validLive (latched);
    for (int i = 0; i < count && recordValid; ++i)
        recordValid = std::bit_cast<std::uint32_t> (latched[i]) == savedBits[i];

    const bool liveConfirmed = corroborated (live);
    const float* source = nullptr;
    if (liveConfirmed && std::equal (live, live + count, filterCutoffs, same))
        source = live;
    else if (recordValid)
        source = latched;
    else if (liveConfirmed)
        source = live;
    else if (corroborated (filterCutoffs))
        source = filterCutoffs;
    if (source == nullptr)
        return CrossoverRecovery::lost;

    if (source != live)
        std::copy_n (source, count, live);
    rememberCrossoverCutoffs (live, latched, savedBits, count);
    return CrossoverRecovery::restored;
}

inline bool eligibleCrossoverTargets (const float* target, double rate) noexcept
{
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    for (int i = 0; i < 3; ++i)
        if (! (target[i] >= 20.0f && target[i] <= ceiling) || (i > 0 && target[i - 1] > target[i] / 1.1f))
            return false;
    return true;
}

inline bool canRetainCrossoverState (const LR4Xover& filter, float confirmedCutoff, double rate) noexcept
{
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    return confirmedCutoff >= 20.0f && confirmedCutoff <= ceiling
        && juce::exactlyEqual (confirmedCutoff, filter.getCutoffFrequency())
        && filter.coefficientsAreCurrent (rate) && filter.hasCoefficientsFor (rate, confirmedCutoff);
}

inline bool canRetainCrossoverState (const LR4Xover& filter, float live, float latched,
                                     std::uint32_t savedBits, double rate) noexcept
{
    // Corroborate the old configuration before installing the restart cutoff.
    const float cutoff = filter.getCutoffFrequency();
    const bool confirmed = juce::exactlyEqual (cutoff, live)
        || (juce::exactlyEqual (cutoff, latched) && std::bit_cast<std::uint32_t> (latched) == savedBits);
    return confirmed && canRetainCrossoverState (filter, cutoff, rate);
}

inline std::array<float, 3> crossoverRestartTargets (const float (&target)[3], double rate) noexcept
{
    if (eligibleCrossoverTargets (target, rate))
        return { target[0], target[1], target[2] };
    const float ceiling = std::max (1000.0f, 0.45f * static_cast<float> (rate));
    return { 180.0f, 800.0f, std::min (3000.0f, ceiling) };
}

// Retire an irrecoverable endpoint before either bank consumes samples.
// A survivor can start the usual transition. With no survivor the caller
// explicitly restarts from a coherent configuration at this boundary.
inline bool crossoverNeedsRestart (bool activeValid, bool incomingValid, int& active,
                                   bool& fading, int& fadePos, bool& pendingJump) noexcept
{
    if (activeValid && (! fading || incomingValid))
        return false;
    if (fading && ! activeValid && incomingValid)
        active = 1 - active;
    fading = false;
    fadePos = 0;
    pendingJump = activeValid || incomingValid;
    return ! pendingJump;
}

} // namespace anamorph
