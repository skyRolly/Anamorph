#pragma once

#include "dsp/CrossoverRecovery.h"
#include <iterator>
#include <type_traits>

namespace anamorph
{
struct LR4ExceptionalTestAccess
{
    static std::array<float, 4> state (const LR4Xover& filter, int lane)
    {
        return { filter.s1[lane], filter.s2[lane], filter.s3[lane], filter.s4[lane] };
    }

    static void setState (LR4Xover& filter, int lane, const std::array<float, 4>& state)
    {
        filter.s1[lane] = state[0];
        filter.s2[lane] = state[1];
        filter.s3[lane] = state[2];
        filter.s4[lane] = state[3];
    }

    static void invalidateCoefficients (LR4Xover& filter)
    {
        filter.g = std::numeric_limits<float>::quiet_NaN();
        filter.h = std::numeric_limits<float>::infinity();
    }

    static void invalidateBank (MultibandWidth& filter, bool incoming)
    {
        auto& bad = filter.bank[incoming ? 1 - filter.active : filter.active];
        bad.f[0] = std::numeric_limits<float>::quiet_NaN();
        invalidateCoefficients (bad.x[0]);
        invalidateCoefficients (bad.dx[0]);
        invalidateCoefficients (bad.ax[1]);
        invalidateCoefficients (bad.dax[1]);
    }

    static bool fading (const MultibandWidth& filter) { return filter.fading; }

    static void invalidateMonitorBank (SoloMonitor& monitor, bool incoming, bool invalidCutoff)
    {
        auto& bad = monitor.bank[incoming ? 1 - monitor.active : monitor.active];
        if (invalidCutoff)
            bad.f[0] = std::numeric_limits<float>::quiet_NaN();
        invalidateCoefficients (bad.x[0]);
    }

    static bool fading (const SoloMonitor& monitor) { return monitor.fading; }

    template <typename Monitor>
    static auto& selectedBank (Monitor& owner, bool incoming)
    {
        return owner.bank[incoming ? 1 - owner.active : owner.active];
    }

    template <typename Monitor>
    static void loseCutoff (Monitor& owner, bool incoming, int split,
                            bool loseFilterMetadata, bool finiteWrongCutoff)
    {
        auto& selected = selectedBank (owner, incoming);
        const float wrongCutoff = split == 0 ? 3600.0f : 3000.0f;
        selected.f[split] = finiteWrongCutoff ? wrongCutoff : std::numeric_limits<float>::quiet_NaN();
        if (loseFilterMetadata && finiteWrongCutoff)
        {
            // A real, finite coefficient set at the wrong cutoff cannot be
            // detected by checking coefficient finiteness alone.
            selected.x[split].setCutoffFrequency (wrongCutoff);
        }
        else if (loseFilterMetadata)
        {
            selected.x[split].cutoffFrequency = std::numeric_limits<float>::infinity();
            invalidateCoefficients (selected.x[split]);
        }
    }

    static std::array<float, 3> coefficients (const LR4Xover& filter)
    {
        return { filter.g, filter.R2, filter.h };
    }
};
}

namespace lr4_exceptional_tests
{
using Filter = anamorph::LR4Xover;
using Access = anamorph::LR4ExceptionalTestAccess;

constexpr float limit = std::numeric_limits<float>::max();
static std::array<float, 4> state (const Filter& f, int ch)
{
    return Access::state (f, ch);
}

static bool fits (long double x) { return std::abs (x) <= limit; }

struct Reference
{
    std::array<long double, 4> state;
    long double low, high;
};

static Reference calculate (const Filter& f, float input, bool split)
{
    const auto coefficients = Access::coefficients (f);
    const long double g = coefficients[0], r = coefficients[1], h = coefficients[2];
    const auto s = state (f, 0);
    const auto runSection = [g, r, h] (long double x, long double b0, long double l0)
    {
        const long double high = h * (x - ((r + g) * b0 + l0));
        const long double band = b0 + g * high;
        const long double low = l0 + g * band;
        return std::array<long double, 4> { low, low + high - r * band, 2 * band - b0, 2 * low - l0 };
    };
    const auto first = runSection (input, s[0], s[1]);
    if (! split)
        return { { first[2], first[3], s[2], s[3] }, 0, first[1] };
    const auto second = runSection (first[0], s[2], s[3]);
    return { { first[2], first[3], second[2], second[3] }, second[0], first[1] - second[0] };
}

static void checkOrdinaryPath (bool split)
{
    Filter subject;
    juce::dsp::LinkwitzRileyFilter<float> reference;
    subject.prepare (48000.);
    reference.prepare ({ 48000., 128, 2 });
    reference.setType (juce::dsp::LinkwitzRileyFilterType::allpass);
    bool exact = true;
    for (float cutoff : { 180.f, 2000.f, 21600.f })
    {
        subject.setCutoffFrequency (cutoff);
        reference.setCutoffFrequency (cutoff);
        for (int frame = 0; frame < 128; ++frame)
            for (int lane = 0; lane < 2; ++lane)
            {
                const float input = lane == 0 ? .5f * std::sin (.17f * static_cast<float> (frame))
                                              : -.25f * std::cos (.29f * static_cast<float> (frame));
                auto fault = Filter::Fault::valid;
                if (split)
                {
                    float low, high, expectedLow, expectedHigh;
                    subject.processSample (lane, input, low, high, &fault);
                    reference.processSample (lane, input, expectedLow, expectedHigh);
                    exact &= juce::exactlyEqual (low, expectedLow) && juce::exactlyEqual (high, expectedHigh);
                }
                else
                    exact &= juce::exactlyEqual (subject.processSampleAllpass (lane, input, &fault),
                                                reference.processSample (lane, input));
                exact &= fault == Filter::Fault::valid;
            }
    }
    check (exact, split ? "N2-08: ordinary split matches JUCE across cutoff changes and both lanes"
                        : "N2-08: ordinary allpass matches JUCE across cutoff changes and both lanes");
}

static void checkCutoffFallbacks()
{
    constexpr float nan = std::numeric_limits<float>::quiet_NaN();
    constexpr float inf = std::numeric_limits<float>::infinity();
    struct Case
    {
        const char* name;
        double rate;
        int count;
        float live[3], split[3], latched[3], target[3];
        bool repaired;
        std::array<float, 3> expectedLive, expectedLatched;
    };
    const Case cases[] {
        { "N2-08: agreeing cutoffs at the inclusive range limits need no repair",
          48000., 3, { 20.f, 1000.f, 21600.f }, { 20.f, 1000.f, 21600.f },
          { 20.f, 1000.f, 21600.f }, { 200.f, 2000.f, 8000.f }, false,
          { 20.f, 1000.f, 21600.f }, { 20.f, 1000.f, 21600.f } },
        { "N2-08: an inactive split cannot invalidate the active cutoff",
          48000., 1, { 200.f, -1.f, -2.f }, { 200.f, nan, inf },
          { 200.f, -3.f, -4.f }, { 300.f, 2000.f, 8000.f }, false,
          { 200.f, -1.f, -2.f }, { 200.f, -3.f, -4.f } },
        { "N2-08: prefer the whole completed bank over coherent but conflicting metadata",
          48000., 3, { 180.f, 900.f, 3000.f }, { 190.f, 950.f, 3200.f },
          { 210.f, 1050.f, 4000.f }, { 300.f, 2000.f, 8000.f }, true,
          { 210.f, 1050.f, 4000.f }, { 210.f, 1050.f, 4000.f } },
        { "N2-08: reject a completed bank with insufficient separation and use the split pair",
          48000., 2, { nan, 600.f, -1.f }, { 440.f, 484.f, inf },
          { 500.f, 530.f, -2.f }, { 300.f, 2000.f, 8000.f }, true,
          { 440.f, 484.f, -1.f }, { 440.f, 484.f, -2.f } },
        { "N2-08: reject a non-finite completed bank and unordered splits, then use the whole target",
          48000., 3, { 170.f, nan, 3000.f }, { 500.f, 400.f, 4400.f },
          { 240.f, 800.f, inf }, { 300.f, 2000.f, 8000.f }, true,
          { 300.f, 2000.f, 8000.f }, { 300.f, 2000.f, 8000.f } },
        { "N2-08: reject out-of-range candidates and cap the default top split at the rate ceiling",
          4000., 3, { 180.f, 790.f, nan }, { 180.f, 800.f, 1801.f },
          { 19.f, 800.f, 1600.f }, { 200.f, 800.f, 2000.f }, true,
          { 180.f, 800.f, 1800.f }, { 180.f, 800.f, 1800.f } },
    };

    for (auto c : cases)
    {
        Filter split[3];
        for (int i = 0; i < 3; ++i)
        {
            split[i].prepare (c.rate);
            split[i].setCutoffFrequency (c.split[i]);
        }
        const bool repaired = anamorph::recoverCrossoverCutoffs (c.live, split, c.latched, c.target,
                                                                c.count, c.rate);
        check (repaired == c.repaired
               && std::equal (std::begin (c.live), std::end (c.live), c.expectedLive.begin())
               && std::equal (std::begin (c.latched), std::end (c.latched), c.expectedLatched.begin()),
               c.name);
    }
}

template <typename BankOwner>
static auto processBank (BankOwner& owner, int frames, int soloMask = 1)
{
    std::array<float, 512> left {}, right {}, dryLeft {}, dryRight {};
    left.fill (.125f);
    right.fill (-.25f);
    if constexpr (std::is_same_v<BankOwner, anamorph::MultibandWidth>)
    {
        const auto inLeft = left;
        const auto inRight = right;
        owner.processBlock (left.data(), right.data(), frames, inLeft.data(), inRight.data(),
                            dryLeft.data(), dryRight.data());
    }
    else
        owner.process (left.data(), right.data(), soloMask, frames);
    return std::array { left, right, dryLeft, dryRight };
}

template <typename BankOwner>
static void checkMixedCutoffUpdates()
{
    constexpr float nan = std::numeric_limits<float>::quiet_NaN();
    constexpr float inf = std::numeric_limits<float>::infinity();
    auto subject = std::make_unique<BankOwner>();
    auto reference = std::make_unique<BankOwner>();
    for (auto* owner : { subject.get(), reference.get() })
    {
        owner->prepare (48000., 512);
        owner->setBandCount (4);
        owner->setCrossovers (180.f, 800.f, 3000.f);
        owner->reset();
        processBank (*owner, 512, 4);
    }

    // The second request arrives before any samples: a bad value keeps the
    // latest target, even though the audible bank has not reached it yet.
    for (auto* owner : { subject.get(), reference.get() })
        owner->setCrossovers (250.f, 1000.f, 4500.f);
    subject->setCrossovers (nan, 3200.f, -inf);
    reference->setCrossovers (250.f, 3200.f, 4500.f);

    bool exact = true;
    for (int block = 0; block < 4; ++block)
        exact &= processBank (*subject, 512, 4) == processBank (*reference, 512, 4);
    check (exact, "N2-08: a mixed target update matches the equivalent finite request through the fade");
    check (! Access::fading (*subject)
           && juce::exactlyEqual (subject->getLiveCutoff (0), 250.f)
           && juce::exactlyEqual (subject->getLiveCutoff (1), 3200.f)
           && juce::exactlyEqual (subject->getLiveCutoff (2), 4500.f),
           "N2-08: mixed target update applies the finite cutoff and retains both latest targets");
}

template <typename BankOwner>
static void checkOrderedRecovery()
{
    enum class MetadataFault { missingBank, missingBoth, wrongBank, wrongBoth };
    for (int scenario : { 0, 1, 2, 3 })
        for (int damage : { 0, 1 })
            for (auto fault : { MetadataFault::missingBank, MetadataFault::missingBoth,
                                MetadataFault::wrongBank, MetadataFault::wrongBoth })
            {
                auto subject = std::make_unique<BankOwner>();
                auto reference = std::make_unique<BankOwner>();
                const bool fading = scenario != 0;
                const bool incoming = scenario == 2;
                const bool withGlide = scenario == 3;
                for (auto* owner : { subject.get(), reference.get() })
                {
                    owner->prepare (48000., 512);
                    owner->setBandCount (3);
                    owner->setCrossovers (fading ? 250.f : 3200.f, 4000.f, 8000.f);
                    owner->reset();
                    processBank (*owner, 64);
                    if (fading)
                    {
                        if (withGlide)
                        {
                            owner->setCrossovers (300.f, 4200.f, 8100.f);
                            processBank (*owner, 127);
                        }
                        owner->setCrossovers (3200.f, 4000.f, 8000.f);
                        processBank (*owner, 64);
                    }
                    owner->setCrossovers (6000.f, 8000.f, 12000.f);
                }

                check (Access::fading (*subject) == fading, "N2-08 premise: expected active and incoming bank identities");
                auto& bad = Access::selectedBank (*subject, incoming);
                auto& good = Access::selectedBank (*reference, incoming);
                if (withGlide)
                    check (good.f[0] > 250.f && good.f[1] > 4000.f,
                           "N2-08 premise: the outgoing bank holds its last gliding cutoff vector");
                const auto before = Access::state (bad.x[damage], 0);
                const bool finiteWrongCutoff = fault == MetadataFault::wrongBank || fault == MetadataFault::wrongBoth;
                const bool loseFilterMetadata = fault == MetadataFault::missingBoth || fault == MetadataFault::wrongBoth;
                Access::loseCutoff (*subject, incoming, damage, loseFilterMetadata, finiteWrongCutoff);
                processBank (*subject, 0);
                processBank (*reference, 0);
                check (juce::exactlyEqual (bad.f[0], good.f[0]) && juce::exactlyEqual (bad.f[1], good.f[1])
                        && bad.f[0] >= 20.f && bad.f[1] <= 21600.f && bad.f[0] <= bad.f[1] / 1.1f,
                       "N2-08: recover the bank's complete ordered cutoff pair despite newer targets");
                check (Access::state (bad.x[damage], 0) == before
                       && Access::coefficients (bad.x[damage]) == Access::coefficients (good.x[damage]),
                       "N2-08: coherent repair retains integrators and matching split coefficients");
                if constexpr (std::is_same_v<BankOwner, anamorph::MultibandWidth>)
                {
                    for (int i : { 0, 1 })
                        check (Access::coefficients (bad.x[i]) == Access::coefficients (bad.dx[i])
                               && Access::state (bad.dx[i], 0) == Access::state (good.dx[i], 0),
                               "N2-08: Dry twins share the repaired split cutoff and retain valid state");
                    check (Access::coefficients (bad.x[1]) == Access::coefficients (bad.ax[1])
                           && Access::coefficients (bad.ax[1]) == Access::coefficients (bad.dax[1])
                           && Access::state (bad.ax[1], 1) == Access::state (good.ax[1], 1)
                           && Access::state (bad.dax[1], 1) == Access::state (good.dax[1], 1),
                           "N2-08: both compensation twins share the authoritative cutoff and retain valid state");
                }
                bool exact = true;
                for (int size : { 127, 512, 63, 512 })
                    exact &= processBank (*subject, size) == processBank (*reference, size)
                        && Access::fading (*subject) == Access::fading (*reference);
                check (exact, "N2-08: both lanes match through fade completion and bank promotion");
            }
}

static void test()
{
    std::puts ("N2-08: LR4 intermediate arithmetic and affected-lane recovery");
    for (bool split : { false, true })
    {
        checkOrdinaryPath (split);
        auto prepared = [] {
            Filter f;
            f.prepare (48000.);
            f.setCutoffFrequency (17851.238f);
            return f;
        };
        Filter filter = prepared();
        auto observation = Filter::Fault::valid;
        const auto process = [split, &observation] (Filter& f, int channel, float x)
        {
            std::array<float, 2> out {};
            observation = Filter::Fault::valid;
            if (split)
                f.processSample (channel, x, out[0], out[1], &observation);
            else
                out[1] = f.processSampleAllpass (channel, x, &observation);
            return out;
        };
        process (filter, 1, .31f);
        const auto control = filter;
        const auto first = process (filter, 0, .475f * limit);
        const auto expected = calculate (filter, .15f, split);
        const auto finite = process (filter, 0, .15f);
        check (observation == Filter::Fault::widerRecovered, "N2-08: recoverable overflow is explicit");
        const auto near = [] (float actual, long double expectedValue)
        {
            return std::abs (static_cast<long double> (actual) / limit - expectedValue / limit) < 2e-7L;
        };
        check (std::isfinite (first[0]) && std::isfinite (first[1]), "N2-08: witness priming outputs are finite");
        check (near (finite[0], expected.low) && near (finite[1], expected.high),
               "N2-08: finite state and input recover representable output");
        const auto after = state (filter, 0);
        check (std::equal (after.begin(), after.end(), expected.state.begin(), near),
               "N2-08: wider reference verifies all committed next state");
        check (state (filter, 1) == state (control, 1), "N2-08: wider retry leaves other state intact");

        for (bool outputOverflow : { false, true })
        {
            filter = control;
            const std::array<float, 4> scaled = outputOverflow
                    ? (split ? std::array<float, 4> { -.85f, .85f, 0.f, -.85f } : std::array<float, 4> { -.85f, .99f, 0.f, 0.f })
                    : std::array<float, 4> { .99f, .99f, split ? .99f : 0.f, split ? -.85f : 0.f };
            Access::setState (filter, 0,
                              { scaled[0] * limit, scaled[1] * limit, scaled[2] * limit, scaled[3] * limit });
            const auto wide = calculate (filter, .99f * limit, split);
            check ((fits (wide.low) && fits (wide.high)) != outputOverflow
                    && std::all_of (wide.state.begin(), wide.state.end(), fits) == outputOverflow,
                   "N2-08: distinguish output-only overflow from next-state-only overflow");
            const auto invalid = process (filter, 0, .99f * limit);
            check (observation == Filter::Fault::stateLost, "N2-08: zero output identifies the lost trajectory");
            check (invalid == std::array<float, 2> {} && state (filter, 0) == std::array<float, 4> {},
                   "N2-08: unrepresentable result or state recovers only the affected lane");
            check (state (filter, 1) == state (control, 1), "N2-08: unrepresentable path preserves peer state");
            auto clean = prepared();
            check (process (filter, 0, .0625f) == process (clean, 0, .0625f), "N2-08: next finite sample uses reset lane");
        }
        auto invalid = control;
        auto poisoned = state (invalid, 0);
        poisoned[1] = std::numeric_limits<float>::infinity();
        Access::setState (invalid, 0, poisoned);
        check (process (invalid, 0, .25f) == std::array<float, 2> {} && state (invalid, 1) == state (control, 1),
               "N2-08: poisoned state is not a finite-overflow retry");
        auto badSecondSection = control;
        process (badSecondSection, 0, .31f);
        auto cleanSecondSection = badSecondSection;
        auto secondSectionState = state (badSecondSection, 0);
        secondSectionState[3] = std::numeric_limits<float>::infinity();
        Access::setState (badSecondSection, 0, secondSectionState);
        const auto secondSectionOutput = process (badSecondSection, 0, .25f);
        if (split)
            check (observation == Filter::Fault::stateLost
                   && secondSectionOutput == std::array<float, 2> {}
                   && state (badSecondSection, 0) == std::array<float, 4> {}
                   && state (badSecondSection, 1) == state (control, 1),
                   "N2-08: a poisoned second split section clears the affected lane only");
        else
        {
            const bool ordinary = observation == Filter::Fault::valid;
            check (ordinary && secondSectionOutput == process (cleanSecondSection, 0, .25f)
                   && juce::exactlyEqual (state (badSecondSection, 0)[3], secondSectionState[3]),
                   "N2-08: allpass ignores and preserves unused second-section state");
        }

        auto upstream = control;
        const auto before = state (upstream, 0);
        check (! std::isfinite (process (upstream, 0, std::numeric_limits<float>::infinity())[1])
                && before == state (upstream, 0) && state (upstream, 1) == state (control, 1),
               "N2-08: invalid upstream input remains observable without poisoning LR4 state");
        check (observation == Filter::Fault::invalidInput, "N2-08: upstream invalidity remains distinguishable");
        auto badCoefficients = control;
        Access::invalidateCoefficients (badCoefficients);
        check (process (badCoefficients, 0, .5f) == std::array<float, 2> {}
               && observation == Filter::Fault::invalidCoefficients,
               "N2-08: invalid coefficients report their owner");
        check (state (badCoefficients, 0) == state (control, 0) && state (badCoefficients, 1) == state (control, 1),
               "N2-08: coefficient failure leaves finite integrators intact");
        const auto negativeInfinity = -std::numeric_limits<float>::infinity();
        const auto propagated = process (badCoefficients, 0, negativeInfinity);
        check (observation == Filter::Fault::invalidInput && juce::exactlyEqual (propagated[1], negativeInfinity)
               && (! split || juce::exactlyEqual (propagated[0], negativeInfinity))
               && state (badCoefficients, 0) == state (control, 0),
               "N2-08: invalid input remains visible when coefficients are also invalid");
        badCoefficients.restoreCoefficients (48000., 17851.238f);
        auto same = control;
        check (process (badCoefficients, 0, .5f) == process (same, 0, .5f),
               "N2-08: restoring coefficients preserves the ordinary continuation");
    }

    for (const bool duringFade : { false, true })
    {
        anamorph::MultibandWidth a, b;
        for (auto* bank : { &a, &b })
        {
            bank->prepare (48000., 128);
            bank->setBandCount (3);
            bank->setCrossovers (1000.f, 4000.f, 8000.f);
            bank->reset();
        }
        const auto processBank = [] (anamorph::MultibandWidth& bank) {
            std::array<float, 128> cleanL {}, cleanR {}, wetL {}, wetR {}, dryL {}, dryR {};
            cleanL.fill (.125f);
            cleanR.fill (-.25f);
            wetL = cleanL;
            wetR = cleanR;
            bank.processBlock (wetL.data(), wetR.data(), int (wetL.size()),
                               cleanL.data(), cleanR.data(), dryL.data(), dryR.data());
            return std::array { wetL, wetR, dryL, dryR };
        };
        for (int i = 0; i < 8; ++i) { processBank (a); processBank (b); }
        if (duringFade)
        {
            for (auto* bank : { &a, &b })
            {
                bank->setCrossovers (3200.f, 4000.f, 8000.f);
                processBank (*bank);
            }
            check (Access::fading (a) && Access::fading (b), "N2-08: injected coefficient fault reaches the incoming bank");
            a.setCrossovers (std::numeric_limits<float>::infinity(), 4000.f, 8000.f);
        }
        else
            a.setCrossovers (std::numeric_limits<float>::quiet_NaN(), 4000.f, 8000.f);
        Access::invalidateBank (a, duringFade);
        for (int i = 0; i < 8; ++i)
            check (processBank (a) == processBank (b), "N2-08: valid target restores split and allpass coefficients in both lanes");
    }

    for (const bool duringFade : { false, true })
    {
        anamorph::SoloMonitor a, b;
        for (auto* monitor : { &a, &b })
        {
            monitor->prepare (48000., 128);
            monitor->setBandCount (3);
            monitor->setCrossovers (1000.f, 4000.f, 8000.f);
            monitor->reset();
        }
        const auto listen = [] (anamorph::SoloMonitor& monitor, int block) {
            std::array<float, 128> left {}, right {};
            for (int n = 0; n < 128; ++n)
            {
                const auto sample = static_cast<float> (128 * block + n);
                left[static_cast<size_t> (n)] = .125f * std::sin (.12f * sample);
                right[static_cast<size_t> (n)] = .25f * std::cos (.17f * sample);
            }
            monitor.process (left.data(), right.data(), 1, int (left.size()));
            return std::array { left, right };
        };
        for (int i = 0; i < 8; ++i) { listen (a, i); listen (b, i); }
        if (duringFade)
        {
            for (auto* monitor : { &a, &b })
            {
                monitor->setCrossovers (3200.f, 4000.f, 8000.f);
                listen (*monitor, 8);
            }
            check (Access::fading (a) && Access::fading (b), "N2-08: Solo Monitor has an incoming bank to corrupt");
        }
        Access::invalidateMonitorBank (a, false, ! duringFade);
        if (duringFade)
            Access::invalidateMonitorBank (a, true, false);
        for (int i = 9; i < 17; ++i)
            check (listen (a, i) == listen (b, i), "N2-08: Solo Monitor restores coefficients without changing either integrator history or the fade");
    }
    checkCutoffFallbacks();
    checkMixedCutoffUpdates<anamorph::MultibandWidth>();
    checkMixedCutoffUpdates<anamorph::SoloMonitor>();
    checkOrderedRecovery<anamorph::MultibandWidth>();
    checkOrderedRecovery<anamorph::SoloMonitor>();
}
}
