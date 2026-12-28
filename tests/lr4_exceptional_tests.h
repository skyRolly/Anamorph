#pragma once

#include "dsp/CrossoverRecovery.h"
#include <bit>
#include <cfenv>
#include <cstring>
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

    static void damageFiniteCoefficients (LR4Xover& filter) { filter.g *= 1.5f; }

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
    static int fadePosition (const MultibandWidth& filter) { return filter.fadePos; }
    static int bands (const MultibandWidth& filter) { return filter.bands; }
    static int& dryRecovery (MultibandWidth& filter, int lane) { return filter.dryRecoveryRemaining[lane]; }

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
    static auto& requestedCutoffs (Monitor& owner) { return owner.targetF; }

    template <typename Monitor>
    static auto& previousBlockCutoffs (const Monitor& owner) { return owner.prevTargetF; }

    template <typename Monitor>
    static void loseCutoff (Monitor& owner, bool incoming, int split,
                            bool loseFilterMetadata, bool finiteWrongCutoff)
    {
        auto& selected = selectedBank (owner, incoming);
        const float wrongCutoff = split == 0 ? 3600.0f : 3000.0f;
        selected.f[split] = finiteWrongCutoff ? wrongCutoff : std::numeric_limits<float>::quiet_NaN();
        if (loseFilterMetadata && finiteWrongCutoff)
        {
            // Matching metadata still needs corroboration from the actual
            // response. All three coefficient values remain finite here.
            selected.x[split].setCutoffFrequency (wrongCutoff + 200.f);
            selected.x[split].cutoffFrequency = wrongCutoff;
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
    static void damageMono (MonoMaker& maker) { invalidateCoefficients (maker.xover); }
    static void damageFilterMetadata (LR4Xover& filter)
    {
        filter.cutoffFrequency = std::numeric_limits<float>::quiet_NaN();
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

template<bool retainLastOutput = false, bool retainWetSections = false>
static void checkOrdinaryPath (bool split, const char* description)
{
    Filter subject;
    juce::dsp::LinkwitzRileyFilter<float> reference;
    subject.prepare (48000.);
    reference.prepare ({ 48000., 128, 2 });
    reference.setType (juce::dsp::LinkwitzRileyFilterType::allpass);
    const auto sameBits = [] (float actual, float expected)
    {
        return std::bit_cast<std::uint32_t> (actual) == std::bit_cast<std::uint32_t> (expected);
    };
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
                    subject.processSample<retainLastOutput, retainWetSections> (lane, input, low, high, &fault);
                    reference.processSample (lane, input, expectedLow, expectedHigh);
                    exact &= sameBits (low, expectedLow) && sameBits (high, expectedHigh);
                }
                else
                    exact &= sameBits (subject.processSampleAllpass<retainLastOutput> (lane, input, &fault),
                                       reference.processSample (lane, input));
                exact &= fault == Filter::Fault::valid;
            }
    }
    check (exact, description);
}

static void checkCutoffFallbacks()
{
    using Recovery = anamorph::CrossoverRecovery;
    const float nan = std::numeric_limits<float>::quiet_NaN();
    float live[] { 240.f, 900.f, -1.f };
    float latched[] { 0.f, 0.f, -2.f };
    std::uint32_t saved[3] {};
    Filter split[3];
    split[0].restoreCoefficients (48000., live[0]);
    split[1].restoreCoefficients (48000., live[1]);
    split[2].setCutoffFrequency (nan);
    anamorph::rememberCrossoverCutoffs (live, latched, saved, 2);
    check (anamorph::recoverCrossoverCutoffs (live, split, latched, saved, 2, 48000.) == Recovery::unchanged,
           "N2-08: disagreement in an unused split cannot invalidate a healthy bank");
    live[1] = nan;
    check (anamorph::recoverCrossoverCutoffs (live, split, latched, saved, 2, 48000.) == Recovery::restored
           && std::array { live[0], live[1], live[2] } == std::array { 240.f, 900.f, -1.f }
           && std::array { latched[0], latched[1], latched[2] } == std::array { 240.f, 900.f, -2.f },
           "N2-08: restoring a three-band bank retains both inactive representations");

    latched[0] = 600.f;
    live[0] = nan;
    check (anamorph::recoverCrossoverCutoffs (live, split, latched, saved, 2, 48000.) == Recovery::restored
           && juce::exactlyEqual (live[0], 240.f),
           "N2-08: an intact split response can recover the whole bank when the saved record is damaged");
    latched[0] = live[0] = nan;
    Access::damageFilterMetadata (split[0]);
    Access::invalidateCoefficients (split[0]);
    check (anamorph::recoverCrossoverCutoffs (live, split, latched, saved, 2, 48000.) == Recovery::lost
           && std::isnan (live[0]),
           "N2-08: a lost bank requires the caller's explicit restart");
    const float validTarget[] { 500.f, 1500.f, 5000.f };
    const float badTarget[] { 500.f, 1600.f, 1500.f };
    check (anamorph::crossoverRestartTargets (validTarget, 48000.) == std::array { 500.f, 1500.f, 5000.f }
           && anamorph::crossoverRestartTargets (badTarget, 4000.) == std::array { 180.f, 800.f, 1800.f },
           "N2-08: the exceptional restart uses a complete target or bounded defaults");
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

static void checkDryFadeOverflow (int lane, float sign)
{
    using Owner = anamorph::MultibandWidth;
    Owner subject;
    subject.prepare (48000., 128);
    subject.setBandCount (2);
    subject.setCrossovers (1000.f, 5000.f, 9000.f);
    subject.reset();
    processBank (subject, 128);
    subject.setCrossovers (4000.f, 6500.f, 10000.f);
    processBank (subject, 32);
    auto healthy = subject;

    auto& outgoing = Access::selectedBank (subject, false).dx[0];
    auto& incoming = Access::selectedBank (subject, true).dx[0];
    Access::setState (outgoing, lane, { sign * .28f * limit, 0.f, 0.f, 0.f });
    Access::setState (incoming, lane, { -sign * .44f * limit, 0.f, 0.f, 0.f });
    auto expectedOutgoing = outgoing;
    auto expectedIncoming = incoming;
    const float clean = lane == 0 ? .125f : -.25f;
    const auto advance = [lane, clean] (Filter& filter) {
        auto fault = Filter::Fault::valid;
        float low = 0.f, high = 0.f;
        filter.processSample<true> (lane, clean, low, high, &fault);
        check (fault == Filter::Fault::valid, "H4: the Dry fade endpoint leaf consumes the sample without a fault");
        const auto integrators = state (filter, lane);
        check (std::all_of (integrators.begin(), integrators.end(), [] (float f) { return std::isfinite (f); }),
               "H4: the Dry fade endpoint leaf retains finite integrators");
        return low + high;
    };
    const float from = advance (expectedOutgoing);
    const float to = advance (expectedIncoming);
    constexpr float weight = 33.f / 576.f;
    const float difference = to - from;
    const float wider = static_cast<float> (double (from) + double (weight) * (double (to) - double (from)));
    check (Access::fading (subject) && std::isfinite (from) && std::isfinite (to)
               && ! std::isfinite (difference) && std::isfinite (wider),
           "H4 premise: healthy Dry fade endpoints overflow only the float difference");

    const auto audio = processBank (subject, 1);
    const auto reference = processBank (healthy, 1);
    const auto dryLane = static_cast<std::size_t> (2 + lane);
    const auto peerDryLane = static_cast<std::size_t> (3 - lane);
    check (juce::exactlyEqual (audio[dryLane][0], clean),
           "H4: the nonfinite Dry fade sample uses same-index clean Dry before aligned history");
    check (state (outgoing, lane) == state (expectedOutgoing, lane)
               && state (incoming, lane) == state (expectedIncoming, lane) && Access::fading (subject),
           "H4: output-only failure preserves both independently advanced Dry fade trajectories");
    check (audio[0] == reference[0] && audio[1] == reference[1] && audio[peerDryLane] == reference[peerDryLane],
           "H4: Dry fade recovery preserves Wet and opposite Dry output");
}

static void checkDryFiniteLastOutput (int lane, bool split)
{
    constexpr float cutoff = 48000.f * .45f / 1.21f;
    constexpr float input = .95f * limit;
    Filter candidate, peer;
    anamorph::H4OracleLR4Xover approved;
    for (auto* filter : { &candidate, &peer })
    {
        filter->prepare (48000.);
        filter->setCutoffFrequency (cutoff);
    }
    approved.prepare (48000.);
    approved.setCutoffFrequency (cutoff);

    const auto bits = [] (float value) { return std::bit_cast<std::uint32_t> (value); };
    const auto process = [split] (Filter& filter, int channel, float sample, Filter::Fault* fault = nullptr) {
        std::array<float, 2> out {};
        if (split)
            filter.processSample<true> (channel, sample, out[0], out[1], fault);
        else
            out[1] = filter.processSampleAllpass<true> (channel, sample, fault);
        return out;
    };
    for (auto* filter : { &candidate, &peer })
        (void) process (*filter, 1 - lane, .1f);
    const auto repaired = split ? std::array<float, 4> {} : std::array { 0.f, 0.f, .25f, -.125f };
    Access::setState (candidate, lane, repaired); // The allpass must leave the inactive second section alone.

    std::array<float, 2> expected {};
    if (split)
        approved.processSample (lane, input, expected[0], expected[1]);
    else
        expected[1] = approved.processSampleAllpass (lane, input);
    check (std::isfinite (expected[0]) && std::isfinite (expected[1]) && approved.resetInvalidDryState (lane, split),
           "H4 premise: the approved leaf has a finite output and invalid consumed next state");

    auto fault = Filter::Fault::valid;
    const auto actual = process (candidate, lane, input, &fault);
    check (bits (actual[0]) == bits (expected[0]) && bits (actual[1]) == bits (expected[1]),
           "H4: the diagnostic Dry leaf preserves the exact finite last output");
    check (fault == Filter::Fault::stateLostAfterOutput,
           "H4: finite-output next-state loss is reported before the next call");
    check (state (candidate, lane) == repaired,
           "H4: the affected consumed state has been repaired and the inactive allpass state is unchanged");
    check (process (candidate, 1 - lane, -.125f) == process (peer, 1 - lane, -.125f)
               && state (candidate, 1 - lane) == state (peer, 1 - lane),
           "H4: the unaffected channel retains its independent, nonzero history");
}

static void checkDryUpstreamPreservation (int lane, bool loseAllpass)
{
    using Owner = anamorph::MultibandWidth;
    constexpr int frames = 128;
    auto subject = std::make_unique<Owner>();
    auto peer = std::make_unique<Owner>();
    for (auto* owner : { subject.get(), peer.get() })
    {
        owner->prepare (48000., frames);
        owner->setBandCount (4);
        owner->setCrossovers (250.f, 1000.f, 4500.f);
        owner->reset();
    }
    const auto render = [] (Owner& owner, int block) {
        std::array<std::array<float, frames>, 2> clean {};
        for (std::size_t i = 0; i < frames; ++i)
        {
            const auto offset = static_cast<float> (block * frames) + static_cast<float> (i);
            clean[0][i] = .125f * std::cos (.065f * offset);
            clean[1][i] = -.25f * std::cos (.073f * offset);
        }
        auto wet = clean;
        auto aligned = clean;
        owner.processBlock (wet[0].data(), wet[1].data(), frames, clean[0].data(), clean[1].data(),
                            aligned[0].data(), aligned[1].data());
        return std::array { clean, wet, aligned };
    };
    for (int block = 0; block < 12; ++block)
    {
        render (*subject, block);
        render (*peer, block);
    }

    const auto dry = [] (Owner& owner, int split, bool allpass) -> Filter& {
        auto& bank = Access::selectedBank (owner, false);
        return allpass ? bank.dax[split] : bank.dx[split];
    };
    const bool premise = state (dry (*subject, 0, false), lane) == state (dry (*peer, 0, false), lane)
        && state (dry (*subject, 1, true), lane) == state (dry (*peer, 1, true), lane);
    auto& lost = dry (*subject, 1, loseAllpass);
    auto lostState = state (lost, lane);
    lostState[0] = std::numeric_limits<float>::infinity();
    Access::setState (lost, lane, lostState);

    const auto fault = render (*subject, 12);
    const auto healthy = render (*peer, 12);
    const auto dryLane = static_cast<std::size_t> (lane);
    const auto peerLane = static_cast<std::size_t> (1 - lane);
    const bool fallback = fault[2][dryLane] == fault[0][dryLane];
    const bool exactWetAndPeer = fault[1] == healthy[1] && fault[2][peerLane] == healthy[2][peerLane];
    const bool earlySplit = state (dry (*subject, 0, false), lane) == state (dry (*peer, 0, false), lane);
    const bool independent = loseAllpass
        ? state (dry (*subject, 2, false), lane) == state (dry (*peer, 2, false), lane)
        : state (dry (*subject, 1, true), lane) == state (dry (*peer, 1, true), lane);
    check (premise && fallback && exactWetAndPeer && earlySplit && independent,
           "H4: a split or allpass loss falls back to clean Dry and preserves both reachable Dry histories, Wet and the peer lane");
}

static void checkDryCrossAlias()
{
    using Owner = anamorph::MultibandWidth;
    Owner subject, disjoint, ordered;
    for (auto* owner : { &subject, &disjoint, &ordered })
    {
        owner->prepare (48000., 128);
        owner->setBandCount (4);
        owner->setCrossovers (250.f, 1000.f, 4500.f);
        owner->reset();
        for (int block = 0; block < 4; ++block)
            processBank (*owner, 128);
    }

    const auto render = [] (Owner& owner, float rightIn, bool alias) {
        float wetL = .125f, wetR = -.1875f;
        const float cleanL = wetL;
        float leftOut = 0.f, rightOut = 0.f;
        auto* const leftDestination = alias ? &rightIn : &leftOut;
        owner.processBlock (&wetL, &wetR, 1, &cleanL, &rightIn, leftDestination, &rightOut);
        return std::array { std::bit_cast<std::uint32_t> (*leftDestination),
                            std::bit_cast<std::uint32_t> (rightOut) };
    };
    constexpr float rightIn = -.1875f;
    const auto separate = render (disjoint, rightIn, false);
    const auto expected = render (ordered, std::bit_cast<float> (separate[0]), false);
    check (expected[0] == separate[0] && expected[1] != separate[1],
           "H4 premise: the written left Dry changes the aliased right input and its output bits");
    check (render (subject, rightIn, true) == expected,
           "H4: settled cross-alias preserves the left write before reading the right Dry input");
}

template <bool split>
static void checkPairedDryValidation()
{
    const auto bits = []<std::size_t n> (const std::array<float, n>& values) {
        return std::bit_cast<std::array<std::uint32_t, n>> (values);
    };
    const auto sameState = [&bits] (const Filter& a, const Filter& b) {
        return bits (state (a, 0)) == bits (state (b, 0)) && bits (state (a, 1)) == bits (state (b, 1));
    };
    Filter subject;
    subject.prepare (48000.);
    subject.setCutoffFrequency (2700.f);
    bool exact = true;
    int accepted = 0;
    for (int frame = 0; frame < 128; ++frame)
    {
        const std::array input { frame == 0 ? -0.f : .125f * std::sin (.063f * static_cast<float> (frame)),
                                 frame == 0 ? 0.f : -.25f * std::cos (.073f * static_cast<float> (frame)) };
        const auto before = subject;
        auto scalar = subject;
        std::array<float, 2> expectedLow {}, expectedHigh {}, low {}, high {};
        for (int lane = 0; lane < 2; ++lane)
        {
            const auto i = static_cast<std::size_t> (lane);
            if constexpr (split)
                scalar.processSample<true> (lane, input[i], expectedLow[i], expectedHigh[i]);
            else
                expectedHigh[i] = scalar.processSampleAllpass<true> (lane, input[i]);
        }
        if (subject.tryProcessStereo<split> (input, low, high))
        {
            ++accepted;
            exact &= bits (high) == bits (expectedHigh) && (! split || bits (low) == bits (expectedLow))
                && sameState (subject, scalar);
        }
        else
        {
            exact &= sameState (subject, before);
            subject = scalar;
        }
    }
    check (exact, "H4: paired Dry ordinary output and history retain the scalar words, including signed-zero input");
#if JUCE_USE_SIMD && (JUCE_INTEL || (JUCE_ARM && JUCE_64BIT && JUCE_USE_ARM_NEON && ! JUCE_WINDOWS))
    check (accepted > 0, "H4 premise: paired Dry accepts ordinary exact arithmetic");
    for (std::size_t lane : { 0u, 1u })
    {
        const auto before = subject;
        const volatile float infinity = std::numeric_limits<float>::infinity();
        std::array<float, 2> input { .125f, -.25f }, low { 1.f, 2.f }, high { 3.f, 4.f };
        input[lane] = infinity;
#if JUCE_INTEL
        const auto control = _mm_getcsr();
        _mm_setcsr (control & ~static_cast<unsigned> (_MM_EXCEPT_INVALID));
#else
        std::fenv_t environment;
        if (std::feholdexcept (&environment) != 0)
        {
            check (false, "H4 premise: the ARM floating-point environment can be held");
            continue;
        }
#endif
        const bool consumed = subject.tryProcessStereo<split, true> (input, low, high);
#if JUCE_INTEL
        const bool raisedInvalid = (_mm_getcsr() & _MM_EXCEPT_INVALID) != 0;
        _mm_setcsr (control);
#else
        const bool raisedInvalid = std::fetestexcept (FE_INVALID) != 0;
        check (std::fesetenv (&environment) == 0, "H4 premise: the ARM floating-point environment is restored");
#endif
        check (! consumed && sameState (subject, before) && low == std::array { 1.f, 2.f }
                   && high == std::array { 3.f, 4.f } && ! raisedInvalid,
               "H4: invalid paired Dry input is rejected before arithmetic or any commit");
    }
#else
    check (accepted == 0, "H4 premise: non-SIMD Dry leaves use the scalar path");
#endif

    for (int lane = 0; lane < 2; ++lane)
    {
        subject.setCutoffFrequency (48000.f * .45f / 1.21f);
        subject.reset();
        const auto before = subject;
        auto scalar = subject;
        auto fault = Filter::Fault::valid;
        std::array<float, 2> input { .125f, -.25f }, low {}, high {};
        const auto i = static_cast<std::size_t> (lane);
        input[i] = .95f * limit;
        if constexpr (split)
            scalar.processSample<true> (lane, input[i], low[i], high[i], &fault);
        else
            high[i] = scalar.processSampleAllpass<true> (lane, input[i], &fault);
        check (fault == Filter::Fault::stateLostAfterOutput && std::isfinite (low[i]) && std::isfinite (high[i]),
               "H4 premise: the scalar leaf retains finite output with an invalid continuation");
        check (! subject.tryProcessStereo<split> (input, low, high) && sameState (subject, before),
               "H4: a rejected Dry pair commits neither lane's tentative state");
    }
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
    subject->setCrossovers (800.f, -inf, 12000.f);
    reference->setCrossovers (800.f, 3200.f, 12000.f);
    subject->reset();
    reference->reset();
    check (processBank (*subject, 512, 4) == processBank (*reference, 512, 4)
           && juce::exactlyEqual (subject->getLiveCutoff (1), 3200.f),
           "N2-08: a nonfinite middle target retains its last value while both endpoints update");
}

template <typename BankOwner>
static void checkRequestBeforeProcessing()
{
    constexpr float nan = std::numeric_limits<float>::quiet_NaN();
    constexpr float inf = std::numeric_limits<float>::infinity();
    for (bool reduceRate : { false, true })
    {
        auto subject = std::make_unique<BankOwner>();
        auto reference = std::make_unique<BankOwner>();
        const auto originalRate = reduceRate ? 96000.0 : 48000.0;
        for (auto* owner : { subject.get(), reference.get() })
        {
            owner->prepare (originalRate, 512);
            owner->setBandCount (4);
        }

        subject->setCrossovers (215.f, 900.f, 3900.f);
        subject->setCrossovers (250.f, 1000.f, reduceRate ? 17000.f : 4500.f);
        auto& target = Access::requestedCutoffs (*subject);
        const auto& lastBlock = Access::previousBlockCutoffs (*subject);
        const auto before = std::array { lastBlock[0], lastBlock[1], lastBlock[2] };
        target[0] = nan;
        subject->setCrossovers (nan, inf, -inf);
        check (std::isnan (target[0]) && juce::exactlyEqual (target[1], 1000.f),
               "N2-08: an all-invalid update leaves a damaged target and its saved request alone");

        if (reduceRate)
            for (auto* owner : { subject.get(), reference.get() })
                owner->prepare (32000., 512);
        subject->setCrossovers (nan, 3200.f, -inf);
        reference->setCrossovers (250.f, 3200.f, reduceRate ? 17000.f : 4500.f);
        const auto& expected = Access::requestedCutoffs (*reference);
        check (std::equal (std::begin (target), std::end (target), std::begin (expected))
                   && juce::exactlyEqual (target[2], reduceRate ? 14400.f : 4500.f),
               "N2-08: a partial update uses the last accepted request before any processing and reclamps at a reduced rate");
        check (std::equal (before.begin(), before.end(), std::begin (lastBlock)),
               "N2-08: setter acceptance leaves the previous-block step detector unchanged");

        bool exact = true;
        for (int block = 0; block < 4; ++block)
            exact &= processBank (*subject, 512, 4) == processBank (*reference, 512, 4);
        check (exact && ! Access::fading (*subject),
               "N2-08: the restored request follows the same fade as the equivalent complete request");
    }
}

template <typename BankOwner>
static void checkCorroboratedBanks()
{
    const auto invalid = std::numeric_limits<float>::quiet_NaN();
    for (int bankCase : { 0, 1, 2 })
        for (int damage : { 0, 1, 2, 3, 4, 5 })
        {
            auto subject = std::make_unique<BankOwner>();
            auto control = std::make_unique<BankOwner>();
            const bool fading = bankCase != 0;
            const bool incoming = bankCase == 2;
            for (auto* owner : { subject.get(), control.get() })
            {
                owner->prepare (48000., 512);
                owner->setBandCount (3);
                owner->setCrossovers (1000.f, 1100.f, 8000.f);
                owner->reset();
                processBank (*owner, 64);
                if (fading)
                {
                    owner->setCrossovers (500.f, 550.f, 8000.f);
                    processBank (*owner, 1);
                    const auto& glide = Access::selectedBank (*owner, false);
                    check (! Access::fading (*owner) && glide.f[0] < glide.f[1]
                           && glide.f[0] > glide.f[1] / 1.1f,
                           "N2-08 premise: the ordinary downward glide narrows below target separation");
                    owner->setCrossovers (6000.f, 8000.f, 12000.f);
                    processBank (*owner, 1);
                    owner->setCrossovers (8000.f, 10000.f, 15000.f);
                }
            }
            auto& bad = Access::selectedBank (*subject, incoming);
            auto& good = Access::selectedBank (*control, incoming);
            const auto before = state (bad.x[0], 0);
            if (damage == 0)
            {
                bad.latched[0] = 400.f;
                bad.latched[1] = 1600.f;
            }
            if (damage == 1 || damage == 4) bad.f[0] = invalid;
            if (damage == 2 || damage == 4) Access::damageFilterMetadata (bad.x[0]);
            if (damage == 3 || damage == 4) Access::invalidateCoefficients (bad.x[0]);
            if (damage == 5)
            {
                Access::damageFiniteCoefficients (bad.x[0]);
                check (bad.x[0].coefficientsAreFinite() && juce::exactlyEqual (bad.f[0], good.f[0])
                       && juce::exactlyEqual (bad.x[0].getCutoffFrequency(), good.x[0].getCutoffFrequency())
                       && Access::coefficients (bad.x[0]) != Access::coefficients (good.x[0]),
                       "N2-08 premise: a finite coefficient changes while every cutoff copy still agrees");
            }
            processBank (*subject, 0);
            processBank (*control, 0);
            check (juce::exactlyEqual (bad.f[0], good.f[0]) && juce::exactlyEqual (bad.f[1], good.f[1])
                   && juce::exactlyEqual (bad.latched[0], good.f[0]) && juce::exactlyEqual (bad.latched[1], good.f[1])
                   && state (bad.x[0], 0) == before && Access::coefficients (bad.x[0]) == Access::coefficients (good.x[0]),
                   "N2-08: preserve the corroborated settled or frozen bank and its integrators");
            bool exact = true;
            for (int count : { 127, 512, 128, 512 })
                exact &= processBank (*subject, count) == processBank (*control, count);
            check (exact, "N2-08: later target changes and bank promotion preserve the independently rendered trajectory");
        }
}

static void checkMonoCoefficients()
{
    for (bool reset : { false, true })
    {
        anamorph::MonoMaker subject, control;
        for (auto* maker : { &subject, &control })
        {
            maker->prepare (48000., 128);
            maker->setFrequency (275.f);
            maker->snapToTargets();
        }
        const auto render = [] (anamorph::MonoMaker& maker) {
            std::array<float, 128> left {}, right {};
            left.fill (.37f);
            right.fill (-.19f);
            maker.process (left.data(), right.data(), 128);
            return std::array { left, right };
        };
        render (subject);
        render (control);
        Access::damageMono (subject);
        if (reset)
        {
            subject.reset();
            control.reset();
        }
        const auto a = render (subject);
        const auto b = render (control);
        check (a == b && std::abs (b[0].back()) > .01f,
               "N2-08: settled Mono Maker repairs coefficients in both lanes without a target change");
        check (render (subject) == render (control),
               "N2-08: Mono Maker retains a valid recursive trajectory after coefficient repair");
    }
}

template <typename BankOwner>
static void checkDirectReprepare()
{
    constexpr double originalRate = 96000.;
    constexpr double newRate = 44100.;
    for (const auto targets : { std::array { 250.f, 1000.f, 9000.f }, std::array { 250.f, 1000.f, 30000.f } })
    {
        auto subject = std::make_unique<BankOwner>();
        subject->prepare (originalRate, 512);
        subject->setBandCount (4);
        subject->setCrossovers (targets[0], targets[1], targets[2]);
        subject->reset();
        processBank (*subject, 64, 4);
        subject->prepare (newRate, 512);

        auto reference = std::make_unique<BankOwner>();
        reference->prepare (newRate, 512);
        reference->setBandCount (4);
        reference->setCrossovers (targets[0], targets[1], targets[2]);
        reference->reset();
        for (bool incoming : { false, true })
        {
            const auto& bank = Access::selectedBank (*subject, incoming);
            const auto& expected = Access::selectedBank (*reference, incoming);
            check (std::equal (std::begin (bank.f), std::end (bank.f), std::begin (expected.f))
                   && bank.x[0].hasCoefficientsFor (newRate, expected.f[0])
                   && bank.x[1].hasCoefficientsFor (newRate, expected.f[1])
                   && bank.x[2].hasCoefficientsFor (newRate, expected.f[2]),
                   "HD-43: direct re-prepare preserves legal splits and clamps the high split before admission");
        }
        check (processBank (*subject, 128, 4) == processBank (*reference, 128, 4),
               "HD-43: direct re-prepare matches the new-rate target route from the first sample");
    }
}

template <typename BankOwner>
static void checkBankRestartRate()
{
    constexpr double ownerRate = 48000.;
    const auto restartAtOwnerRate = [] (const auto& bank)
    {
        for (int i = 0; i < 2; ++i)
        {
            if (! bank.x[i].hasCoefficientsFor (ownerRate, bank.f[i]))
                return false;
            if constexpr (std::is_same_v<BankOwner, anamorph::MultibandWidth>)
            {
                if (! bank.dx[i].hasCoefficientsFor (ownerRate, bank.f[i]))
                    return false;
                if (i > 0 && (! bank.ax[i].hasCoefficientsFor (ownerRate, bank.f[i])
                              || ! bank.dax[i].hasCoefficientsFor (ownerRate, bank.f[i])))
                    return false;
            }
        }
        return true;
    };
    const auto makeOwner = []
    {
        auto owner = std::make_unique<BankOwner>();
        owner->prepare (ownerRate, 512);
        owner->setBandCount (3);
        owner->setCrossovers (250.f, 1000.f, 4000.f);
        owner->reset();
        processBank (*owner, 512);
        return owner;
    };

    // A bank-local cutoff record still exists. Repair the mismatched rate
    // without disturbing either lane's finite integrators.
    {
        auto owner = makeOwner();
        auto& active = Access::selectedBank (*owner, false);
        auto& filter = active.x[0];
        const auto left = state (filter, 0);
        const auto right = state (filter, 1);
        filter.restoreCoefficients (96000., active.f[0]);
        check (filter.coefficientsAreCurrent (96000.) && ! filter.coefficientsAreCurrent (ownerRate),
               "HD-43 premise: finite coefficients belong to a different sample rate");
        processBank (*owner, 0);
        check (restartAtOwnerRate (active) && state (filter, 0) == left && state (filter, 1) == right,
               "HD-43: recoverable rate metadata preserves the bank's integrators");
    }

    const auto loseBank = [] (auto& bank, double rate)
    {
        bank.x[0].restoreCoefficients (rate, bank.f[0]);
        bank.f[0] = bank.latched[0] = std::numeric_limits<float>::quiet_NaN();
        Access::damageFilterMetadata (bank.x[0]);
        Access::invalidateCoefficients (bank.x[0]);
    };
    for (bool duringFade : { false, true })
    {
        auto owner = makeOwner();
        auto reference = makeOwner();
        if (duringFade)
        {
            for (auto* instance : { owner.get(), reference.get() })
            {
                instance->setCrossovers (4000.f, 6400.f, 10000.f);
                processBank (*instance, 32);
            }
            check (Access::fading (*owner), "HD-43 premise: the incoming bank has consumed audio");
        }

        auto& active = Access::selectedBank (*owner, false);
        auto& peer = active.x[1];
        const auto peerState = state (peer, 1);
        loseBank (Access::selectedBank (*owner, duringFade), duringFade ? 96000. : std::numeric_limits<double>::quiet_NaN());
        loseBank (Access::selectedBank (*reference, duringFade), ownerRate);
        auto render = std::make_unique<BankOwner> (*owner);
        auto referenceRender = std::make_unique<BankOwner> (*reference);
        processBank (*owner, 0);
        check (&active == &Access::selectedBank (*owner, false) && state (peer, 1) == peerState,
               "HD-43: the active healthy integrators survive the rejected bank");
        check (restartAtOwnerRate (active) && (! duringFade || (Access::fading (*owner)
                    && restartAtOwnerRate (Access::selectedBank (*owner, true)))),
               "HD-43: a rebuilt bank has owner-rate splits and companion coefficients before audio");
        check (processBank (*render, 128) == processBank (*referenceRender, 128),
               "HD-43: the restarted bank follows the correctly rated trajectory from the first sample");
    }

    // Complete a fade and poison only the retired bank. Its next admission
    // must copy valid state from the survivor and restore its owner rate.
    auto owner = makeOwner();
    auto reference = makeOwner();
    for (auto* instance : { owner.get(), reference.get() })
    {
        instance->setCrossovers (4000.f, 6400.f, 10000.f);
        processBank (*instance, 512);
        processBank (*instance, 128);
    }
    auto& retired = Access::selectedBank (*owner, true);
    retired.x[1].restoreCoefficients (32000., retired.f[1]);
    check (! Access::fading (*owner) && retired.x[1].coefficientsAreCurrent (32000.),
           "HD-43 premise: a retired split carries a finite wrong-rate response");
    for (auto* instance : { owner.get(), reference.get() })
        instance->setCrossovers (250.f, 1000.f, 4000.f);
    auto render = std::make_unique<BankOwner> (*owner);
    processBank (*owner, 0);
    check (Access::fading (*owner) && restartAtOwnerRate (retired),
           "HD-43: a retired bank cannot re-enter the fade at its previous rate");
    check (processBank (*render, 128) == processBank (*reference, 128),
           "HD-43: reuse preserves the healthy survivor's fade trajectory");
}

template <typename BankOwner>
static void checkBankRestart()
{
    for (bool bothLost : { false, true })
    {
        auto subject = std::make_unique<BankOwner>();
        subject->prepare (48000., 512);
        subject->setBandCount (3);
        subject->setCrossovers (250.f, 1000.f, 4000.f);
        subject->reset();
        processBank (*subject, 64);
        subject->setCrossovers (4000.f, 6400.f, 10000.f);
        processBank (*subject, 32);
        check (Access::fading (*subject), "N2-08 premise: both cutoff banks contributed to the fade");
        auto& incoming = Access::selectedBank (*subject, true);
        const auto incomingState = state (incoming.x[0], 1);
        const auto damage = [] (auto& bank) {
            bank.f[0] = bank.latched[0] = std::numeric_limits<float>::quiet_NaN();
            Access::damageFilterMetadata (bank.x[0]);
            Access::invalidateCoefficients (bank.x[0]);
        };
        damage (Access::selectedBank (*subject, false));
        if (bothLost)
            damage (incoming);
        processBank (*subject, 0);
        auto& active = Access::selectedBank (*subject, false);
        check (! Access::fading (*subject) && juce::exactlyEqual (active.f[0], 4000.f)
               && (bothLost ? state (active.x[0], 1) == std::array<float, 4> {}
                            : &active == &incoming && state (active.x[0], 1) == incomingState),
               "N2-08: retire the lost fade endpoint and retain the survivor or rebuild a known bank");
        const auto later = processBank (*subject, 512);
        check (std::all_of (later[0].begin(), later[0].end(), [] (float value) { return std::isfinite (value); })
               && std::all_of (later[1].begin(), later[1].end(), [] (float value) { return std::isfinite (value); }),
               "N2-08: the explicit restart produces finite audio without a new target update");
    }
}

template <typename BankOwner>
static void checkRecoveryTargetAdmission()
{
    constexpr float invalid = std::numeric_limits<float>::quiet_NaN();
    constexpr std::array malformed { std::array { 7000.f, 3400.f, 8000.f },
                                    std::array { invalid, 3400.f, 8000.f },
                                    std::array { 2000.f, 3400.f, 40000.f } };
    const auto startFade = [] {
        auto owner = std::make_unique<BankOwner>();
        owner->prepare (48000., 512);
        owner->setBandCount (3);
        owner->setCrossovers (250.f, 1000.f, 4000.f);
        owner->reset();
        processBank (*owner, 64);
        owner->setCrossovers (4000.f, 6400.f, 10000.f);
        processBank (*owner, 32);
        return owner;
    };
    const auto lose = [] (auto& bank) {
        bank.f[0] = bank.latched[0] = invalid;
        Access::damageFilterMetadata (bank.x[0]);
        Access::invalidateCoefficients (bank.x[0]);
    };
    for (const auto& request : malformed)
        for (int survivor : { -1, 0, 1 })
        {
            auto owner = startFade();
            check (Access::fading (*owner), "N2-08 premise: both crossover endpoints are processing");
            auto& healthy = Access::selectedBank (*owner, survivor == 1);
            const auto integrators = state (healthy.x[1], 1);
            const auto cutoff = healthy.f[0];
            const auto inactive = healthy.f[2];
            const auto inactiveState = state (healthy.x[2], 0);
            const auto inactiveCoefficients = Access::coefficients (healthy.x[2]);
            for (int bank = 0; bank < 2; ++bank)
                if (bank != survivor)
                    lose (Access::selectedBank (*owner, bank == 1));

            owner->setCrossovers (4100.f, 6500.f, 10100.f);
            auto& requested = Access::requestedCutoffs (*owner);
            std::copy (request.begin(), request.end(), requested);
            processBank (*owner, 0);
            auto& active = Access::selectedBank (*owner, false);
            check (! Access::fading (*owner)
                        && (survivor < 0 ? juce::exactlyEqual (active.f[0], 180.f)
                             : &healthy == &active && juce::exactlyEqual (active.f[0], cutoff)
                                 && state (active.x[1], 1) == integrators),
                   "N2-08: malformed destinations leave a surviving bank intact or use a temporary restart");
            check (juce::exactlyEqual (active.f[2], inactive) && state (active.x[2], 0) == inactiveState
                       && Access::coefficients (active.x[2]) == inactiveCoefficients,
                   "N2-08: rejecting a destination preserves the inactive split");

            const auto frozen = active.f[0];
            auto reference = std::make_unique<BankOwner> (*owner);
            reference->setCrossovers (active.f[0], active.f[1], 10000.f);
            const auto rendered = processBank (*owner, 128);
            check (rendered == processBank (*reference, 128),
                   "N2-08: the fallback or survivor renders its own frozen configuration exactly");
            check (! Access::fading (*owner) && juce::exactlyEqual (active.f[0], frozen)
                       && std::equal (request.begin(), request.end(), requested, [] (float a, float b) {
                           return std::bit_cast<std::uint32_t> (a) == std::bit_cast<std::uint32_t> (b);
                       }) && std::all_of (rendered[0].begin(), rendered[0].end(), [] (float x) {
                           return std::isfinite (x);
                       }),
                   "N2-08: recovery neither glides to a malformed request nor replaces that request");

            owner->setCrossovers (invalid, 7000.f, invalid);
            check (juce::exactlyEqual (requested[0], 4100.f)
                       && juce::exactlyEqual (requested[1], 7000.f)
                       && juce::exactlyEqual (requested[2], 10100.f),
                   "N2-08: a partial request retains the last eligible caller cutoffs");
            for (int block = 0; block < 96; ++block)
                processBank (*owner, 512);
            check (! Access::fading (*owner) && juce::exactlyEqual (owner->getLiveCutoff (0), 4100.f)
                       && juce::exactlyEqual (owner->getLiveCutoff (1), 7000.f),
                   "N2-08: the eligible partial request reaches the reconstructed destination");
            owner->setCrossovers (700.f, 1400.f, 4900.f);
            processBank (*owner, 512);
            processBank (*owner, 128);
            check (! Access::fading (*owner) && juce::exactlyEqual (owner->getLiveCutoff (0), 700.f)
                       && juce::exactlyEqual (owner->getLiveCutoff (1), 1400.f),
                   "N2-08: a later eligible complete request resumes the existing fade");
        }
}

static void checkGlideAdmission()
{
    auto owner = std::make_unique<anamorph::MultibandWidth>();
    owner->prepare (48000., 512);
    owner->setBandCount (4);
    owner->setCrossovers (250.f, 1000.f, 4500.f);
    owner->reset();
    processBank (*owner, 128);
    check (! Access::fading (*owner) && juce::exactlyEqual (owner->getLiveCutoff (0), 250.f)
               && juce::exactlyEqual (owner->getLiveCutoff (1), 1000.f)
               && juce::exactlyEqual (owner->getLiveCutoff (2), 4500.f),
           "N2-08: a settled bank holds all three cutoffs across a block");

    owner->setCrossovers (250.f, 1000.f, 4700.f);
    processBank (*owner, 128);
    const float gliding = owner->getLiveCutoff (2);
    check (! Access::fading (*owner) && gliding > 4500.f && gliding < 4700.f,
           "N2-08: a change in only the highest split glides within the current block");

    owner->setCrossovers (250.f, 1000.f, 17000.f);
    processBank (*owner, 512);
    check (Access::fading (*owner)
               && juce::exactlyEqual (Access::selectedBank (*owner, true).f[2], 17000.f),
           "N2-08 premise: the large cutoff jump leaves an incoming bank after 512 samples");
    owner->setCrossovers (250.f, 1000.f, 17300.f);
    processBank (*owner, 128);
    const float landed = owner->getLiveCutoff (2);
    check (! Access::fading (*owner) && landed > 17000.f && landed < 17300.f,
           "N2-08: a retarget resumes gliding within the block where the fade lands");
}

static void checkCompanionCutoffAuthority()
{
    for (bool incoming : { false, true })
        for (int companion : { 0, 1, 2 })
        {
            auto subject = std::make_unique<anamorph::MultibandWidth>();
            subject->prepare (48000., 512);
            subject->setBandCount (3);
            subject->setCrossovers (250.f, 1000.f, 4500.f);
            subject->reset();
            processBank (*subject, 128);
            if (incoming)
            {
                subject->setCrossovers (1800.f, 2800.f, 6000.f);
                processBank (*subject, 32);
            }
            auto reference = std::make_unique<anamorph::MultibandWidth> (*subject);
            auto& bank = Access::selectedBank (*subject, incoming);
            const auto& intact = Access::selectedBank (*reference, incoming);
            auto& filter = companion == 0 ? bank.dx[1] : companion == 1 ? bank.ax[1] : bank.dax[1];
            const auto left = state (filter, 0);
            const auto right = state (filter, 1);
            filter.restoreCoefficients (48000., 1.6f * bank.f[1]);
            check (Access::fading (*subject) == incoming && filter.coefficientsAreCurrent (48000.)
                       && ! filter.hasCoefficientsFor (48000., bank.f[1]),
                   "N2-08 premise: only one consumed companion holds a coherent but wrong cutoff");
            processBank (*subject, 0);
            check (filter.hasCoefficientsFor (48000., bank.f[1]) && state (filter, 0) == left
                       && state (filter, 1) == right && state (bank.x[1], 0) == state (intact.x[1], 0)
                       && state (bank.x[1], 1) == state (intact.x[1], 1),
                   "N2-08: repair a companion cutoff without resetting either lane or altering its Wet split");
            check (processBank (*subject, 128) == processBank (*reference, 128),
                   "N2-08: companion repair reproduces the healthy bank's exact fade or settled output");
        }
}

template <typename BankOwner>
static void checkRestartRetainsHealthySplit()
{
    for (bool bothLost : { false, true })
    {
        auto subject = std::make_unique<BankOwner>();
        subject->prepare (48000., 512);
        subject->setBandCount (3);
        subject->setCrossovers (250.f, 1000.f, 4500.f);
        subject->reset();
        processBank (*subject, 128);
        const float target = bothLost ? 2800.f : 1200.f;
        subject->setCrossovers (bothLost ? 1800.f : 280.f, target, 4800.f);
        processBank (*subject, 32);
        auto& active = Access::selectedBank (*subject, false);
        const auto& healthy = active.x[1];
        const auto left = state (healthy, 0), right = state (healthy, 1);
        const auto inactiveLeft = state (active.x[2], 0);
        const auto oldCutoff = active.f[1];
        check (Access::fading (*subject) == bothLost && ! juce::exactlyEqual (oldCutoff, target)
                   && healthy.hasCoefficientsFor (48000., oldCutoff) && left != std::array<float, 4> {},
               "N2-08 premise: a live split has a healthy trajectory at an older cutoff");
        const auto makeBankUnavailable = [] (auto& bank) {
            bank.f[0] = bank.latched[0] = std::numeric_limits<float>::quiet_NaN();
            Access::damageFilterMetadata (bank.x[0]);
            Access::invalidateCoefficients (bank.x[0]);
        };
        makeBankUnavailable (active);
        if (bothLost)
            makeBankUnavailable (Access::selectedBank (*subject, true));

        auto expected = std::make_unique<BankOwner> (*subject);
        auto& targetBank = Access::selectedBank (*subject, false);
        processBank (*subject, 0);
        check (! Access::fading (*subject) && targetBank.x[1].hasCoefficientsFor (48000., target)
                   && state (targetBank.x[0], 0) == std::array<float, 4> {}
                   && state (targetBank.x[0], 1) == std::array<float, 4> {},
               "N2-08: loss restarts only the invalid split at the admitted finite configuration");
        check (state (targetBank.x[1], 0) == left && state (targetBank.x[1], 1) == right
                   && state (targetBank.x[2], 0) == inactiveLeft,
               "N2-08: restart preserves healthy old integrators across a different destination cutoff");
        processBank (*expected, 0);
        auto& repairedReference = Access::selectedBank (*expected, false);
        Access::setState (repairedReference.x[1], 0, left);
        Access::setState (repairedReference.x[1], 1, right);
        const auto audio = processBank (*subject, 128);
        const auto expectedAudio = processBank (*expected, 128);
        check (audio[0] == expectedAudio[0] && audio[1] == expectedAudio[1],
               "N2-08: restarted Wet or Solo follows the preserved integrators from the first sample");
    }
}

static void checkMatchingCutoffOrder()
{
    Filter split[3];
    float live[3] { 4000.f, 3200.f, 8000.f };
    float latched[3] {};
    std::uint32_t saved[3] {};
    const auto recover = [&] (int count) {
        for (int i = 0; i < count; ++i)
            split[i].restoreCoefficients (48000., live[i]);
        anamorph::rememberCrossoverCutoffs (live, latched, saved, count);
        return anamorph::recoverCrossoverCutoffs (live, split, latched, saved, count, 48000.);
    };
    check (recover (2) == anamorph::CrossoverRecovery::lost,
           "N2-08: equal in-range records and coefficients do not admit a misordered bank");
    live[0] = 1000.f;
    live[1] = 1099.f;
    check (recover (2) == anamorph::CrossoverRecovery::unchanged,
           "N2-08: ordered live glide does not need the target vector's full separation");
}

static void checkParkedDryRestart()
{
    constexpr int recoveryFrames = 576; // 12 ms at the fixture's 48 kHz.
    constexpr std::array clean { .125f, -.25f };
    const auto renderWetOnly = [] (anamorph::MultibandWidth& owner, const std::array<float, 2>& samples) {
        std::array<std::array<float, 32>, 2> wet;
        wet[0].fill (samples[0]);
        wet[1].fill (samples[1]);
        owner.processBlock (wet[0].data(), wet[1].data(), static_cast<int> (wet[0].size()));
        return wet;
    };
    for (bool damageParkedSplit : { false, true })
    {
        auto subject = std::make_unique<anamorph::MultibandWidth>();
        subject->prepare (48000., 512);
        subject->setBandCount (3);
        subject->setCrossovers (250.f, 1000.f, 4500.f);
        subject->reset();
        processBank (*subject, 128);
        auto& bank = Access::selectedBank (*subject, false);
        const auto savedDry = std::array { state (bank.dx[1], 0), state (bank.dx[1], 1) };
        const auto savedAllpass = std::array { state (bank.dax[1], 0), state (bank.dax[1], 1) };
        subject->setCrossovers (280.f, 1200.f, 4800.f);
        renderWetOnly (*subject, clean);
        const auto savedWet = std::array { state (bank.x[1], 0), state (bank.x[1], 1) };
        check (bank.f[1] > 1000.f && bank.dx[1].hasCoefficientsFor (48000., 1000.f)
                   && bank.dax[1].hasCoefficientsFor (48000., 1000.f)
                   && state (bank.dx[1], 0) == savedDry[0] && state (bank.dax[1], 1) == savedAllpass[1],
               "N2-08 premise: a wet-only glide parks both Dry companion trajectories at the old cutoff");
        if (damageParkedSplit)
            bank.dx[1].restoreCoefficients (48000., 1600.f);
        bank.f[0] = bank.latched[0] = std::numeric_limits<float>::quiet_NaN();
        Access::damageFilterMetadata (bank.x[0]);
        Access::invalidateCoefficients (bank.x[0]);

        auto reference = std::make_unique<anamorph::MultibandWidth> (*subject);
        processBank (*subject, 0);
        processBank (*reference, 0);
        auto& independent = Access::selectedBank (*reference, false);
        check (bank.x[1].hasCoefficientsFor (48000., 1200.f)
                   && bank.dx[1].hasCoefficientsFor (48000., 1200.f)
                   && bank.dax[1].hasCoefficientsFor (48000., 1200.f)
                   && state (bank.x[0], 0) == std::array<float, 4> {},
               "N2-08: the unavailable sibling forces a restart at the requested cutoff");
        for (int lane : { 0, 1 })
        {
            const auto index = static_cast<size_t> (lane);
            const auto expected = damageParkedSplit ? std::array<float, 4> {} : savedDry[index];
            check (state (bank.dx[1], lane) == expected
                       && state (bank.dax[1], lane) == savedAllpass[index]
                       && state (bank.x[1], lane) == savedWet[index],
                   "N2-08: restart keeps the known parked trajectory and resets a wrong recorded cutoff only");
            Access::setState (independent.dx[1], lane, expected);
            Access::setState (independent.dax[1], lane, savedAllpass[index]);
        }
        const int pending = damageParkedSplit ? recoveryFrames : 0;
        const auto timersMatch = [&subject] (int frames) {
            return Access::dryRecovery (*subject, 0) == frames && Access::dryRecovery (*subject, 1) == frames;
        };
        check (timersMatch (pending),
               "H4: a zero-frame restart arms both Dry lanes only when parked history was lost");
        const auto wetOnly = renderWetOnly (*subject, clean);
        const auto expectedWetOnly = renderWetOnly (*reference, clean);
        bool dryStillParked = true;
        for (int lane : { 0, 1 })
        {
            const auto index = static_cast<size_t> (lane);
            const auto expected = damageParkedSplit ? std::array<float, 4> {} : savedDry[index];
            dryStillParked &= state (bank.dx[1], lane) == expected && state (bank.dax[1], lane) == savedAllpass[index];
            // Keep the reconstructed trajectory available separately from the return ramp.
            Access::dryRecovery (*reference, lane) = 0;
        }
        check (timersMatch (pending) && dryStillParked && wetOnly == expectedWetOnly,
               "H4: Wet-only processing preserves pending Dry return, parked integrators and exact Wet output");

        bool exactDry = true, exactWet = true, exactTimers = true, rampObserved = false;
        int rendered = 0;
        for (int frames : { 128, 128, 128, 128, 64, 1 })
        {
            const auto actual = processBank (*subject, frames);
            const auto reconstructed = processBank (*reference, frames);
            exactWet &= actual[0] == reconstructed[0] && actual[1] == reconstructed[1];
            for (size_t lane = 0; lane < clean.size(); ++lane)
                for (int i = 0; i < frames; ++i)
                {
                    const auto position = static_cast<size_t> (i);
                    const float dry = reconstructed[2 + lane][position];
                    const int sample = rendered + i + 1;
                    float expected = dry;
                    if (sample <= pending)
                    {
                        const double cleanWeight = static_cast<double> (pending - sample) / recoveryFrames;
                        expected = static_cast<float> (cleanWeight * clean[lane] + (1.0 - cleanWeight) * dry);
                        rampObserved |= ! juce::exactlyEqual (expected, dry);
                    }
                    exactDry &= juce::exactlyEqual (actual[2 + lane][position], expected);
                }
            rendered += frames;
            exactTimers &= timersMatch (std::max (0, pending - rendered));
        }
        check (exactDry && (rampObserved == damageParkedSplit),
               "H4: resuming alignment follows the exact 12 ms clean-to-reconstructed return only after actual loss");
        check (exactWet && exactTimers,
               "H4: aligned frames consume the Dry return timer exactly and leave Wet output unchanged");
    }
}

static void checkFaultAggregation (bool split)
{
    const auto run = [split] (Filter& filter, int lane, float input, Filter::Fault* fault) {
        std::array<float, 2> out {};
        if (split)
            filter.processSample (lane, input, out[0], out[1], fault);
        else
            out[1] = filter.processSampleAllpass (lane, input, fault);
        return out;
    };
    Filter filter;
    filter.restoreCoefficients (48000., 17851.238f);
    auto fault = Filter::Fault::valid;
    run (filter, 0, .475f * limit, &fault);
    check (fault == Filter::Fault::valid, "N2-08: fault aggregation fixture priming is ordinary");
    auto reference = filter;
    auto fresh = Filter::Fault::valid;
    const auto expected = run (reference, 0, .15f, &fresh);
    check (fresh == Filter::Fault::widerRecovered,
           "N2-08 premise: the exact input and state in the aggregation test take the wider retry");
    const auto invalid = run (filter, 1, std::numeric_limits<float>::quiet_NaN(), &fault);
    check (fault == Filter::Fault::invalidInput && std::isnan (invalid[1]) && (! split || std::isnan (invalid[0])),
           "N2-08: NaN remains observable in all outputs of the affected lane");
    auto withoutStatus = filter;
    const auto actual = run (filter, 0, .15f, &fault);
    const auto unreported = run (withoutStatus, 0, .15f, nullptr);
    check (fault == Filter::Fault::invalidInput && actual == expected && unreported == expected
           && state (filter, 0) == state (reference, 0) && state (withoutStatus, 0) == state (reference, 0),
           "N2-08: optional fault reporting preserves both wider arithmetic and the previous fault");
    run (filter, 1, .25f, &fault);
    check (fault == Filter::Fault::invalidInput, "N2-08: a later ordinary sample leaves the previous fault visible");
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

static bool sameWetWords (const auto& a, const auto& b)
{
    return std::memcmp (a.data(), b.data(), a.size() * sizeof (float)) == 0;
}

template<bool split>
static void runScalarWetPair (Filter& filter, std::array<float, 2>& low,
                              std::array<float, 2>& high, Filter::Fault& fault)
{
    if constexpr (split)
    {
        filter.processSample<false, true> (0, high[0], low[0], high[0], &fault);
        filter.processSample<false, true> (1, high[1], low[1], high[1], &fault);
    }
    else
    {
        high[0] = filter.processSampleAllpass (0, high[0], &fault);
        high[1] = filter.processSampleAllpass (1, high[1], &fault);
    }
}

template<bool split>
static void checkPairedWetOrdinary()
{
    using Fault = Filter::Fault;
    const auto word = [] (float value) { return std::bit_cast<std::uint32_t> (value); };
    Filter paired, scalar;
    juce::dsp::LinkwitzRileyFilter<float> reference;
    paired.prepare (48000.);
    scalar.prepare (48000.);
    reference.prepare ({ 48000., 128, 2 });
    reference.setType (juce::dsp::LinkwitzRileyFilterType::allpass);
    bool ordinaryExact = true, sawMixedFiniteGroup = false, pairedDecisions = true;
    const auto compare = [&] (float left, float right, Fault prior)
    {
        const std::array inputs { left, right };
        const std::array<float, 2> lowBefore { -0.0f, .265625f };
        auto low = lowBefore, high = inputs;
        const auto firstBefore = state (paired, 0), secondBefore = state (paired, 1);
        auto observed = prior;
        const auto accepted = paired.tryProcessStereo<split> (high, low, high);
        if (! accepted)
        {
            pairedDecisions &= sameWetWords (low, lowBefore) && sameWetWords (high, inputs)
                && sameWetWords (state (paired, 0), firstBefore) && sameWetWords (state (paired, 1), secondBefore);
            runScalarWetPair<split> (paired, low, high, observed);
        }

        bool fullLaneExponent = false;
        auto scalarFault = Fault::valid;
        for (int lane : { 0, 1 })
        {
            std::uint32_t combined = 0;
            const auto index = static_cast<std::size_t> (lane);
            const float sample = inputs[index];
            float scalarLow {}, scalarHigh {}, expectedLow {}, expectedHigh {};
            if constexpr (split)
            {
                scalar.processSample<false, true> (lane, sample, scalarLow, scalarHigh, &scalarFault);
                reference.processSample (lane, sample, expectedLow, expectedHigh);
                ordinaryExact &= word (low[index]) == word (scalarLow) && word (scalarLow) == word (expectedLow);
                combined |= word (scalarLow);
            }
            else
            {
                scalarHigh = scalar.processSampleAllpass (lane, sample, &scalarFault);
                expectedHigh = reference.processSample (lane, sample);
            }
            ordinaryExact &= word (high[index]) == word (scalarHigh) && word (scalarHigh) == word (expectedHigh);
            const auto expectedState = state (scalar, lane);
            const auto actualState = state (paired, lane);
            for (std::size_t i = 0; i < expectedState.size(); ++i)
            {
                ordinaryExact &= word (actualState[i]) == word (expectedState[i]);
                if (split || i < 2)
                    combined |= word (expectedState[i]);
            }
            combined |= word (scalarHigh);
            fullLaneExponent |= (combined & 0x7f800000u) == 0x7f800000u;
        }
        ordinaryExact &= scalarFault == Fault::valid && observed == prior;
        sawMixedFiniteGroup |= scalarFault == Fault::valid && fullLaneExponent;
#if JUCE_USE_SIMD && (JUCE_INTEL || (JUCE_ARM && JUCE_64BIT && JUCE_USE_ARM_NEON && ! JUCE_WINDOWS))
        pairedDecisions &= accepted == ! fullLaneExponent;
#else
        pairedDecisions &= ! accepted;
#endif
        if constexpr (! split)
            pairedDecisions &= sameWetWords (low, lowBefore);
    };
    compare (-0.0f, 0.0f, Fault::valid);
    for (float cutoff : { 180.f, 2000.f, 21600.f })
    {
        paired.setCutoffFrequency (cutoff);
        scalar.setCutoffFrequency (cutoff);
        reference.setCutoffFrequency (cutoff);
        for (int frame = 0; frame < 128; ++frame)
            compare (.5f * std::sin (.17f * static_cast<float> (frame)),
                     -.25f * std::cos (.29f * static_cast<float> (frame)), Fault::valid);
        compare (.75f, 64.f, Fault::invalidInput);
    }
    check (sawMixedFiniteGroup, "N2-08 premise: a single finite Wet lane fills its combined exponent mask");
    check (pairedDecisions, "N2-08: the Wet pair rejects unsure lanes before changing either history or output");
    check (ordinaryExact, "N2-08: paired Wet preserves ordinary output bits, signed-zero inputs and prior faults");

    const auto retune = [&] (float cutoff) {
        paired.setCutoffFrequency (cutoff);
        scalar.setCutoffFrequency (cutoff);
        reference.setCutoffFrequency (cutoff);
    };
    std::uint32_t seed = 0x624e738du;
    const auto noise = [&] {
        seed = seed * 1664525u + 1013904223u;
        return static_cast<float> (static_cast<int> (seed >> 8) - 0x800000) * 0x1p-24f;
    };
    const auto compareAfterReprepare = [&] {
        ordinaryExact = pairedDecisions = true;
        for (double rate : { 44100., 96000., 192000. })
        {
            const auto highCutoff = static_cast<float> (rate * .45);
            retune (180.f); // Valid at both the old and the new sample rate.
            paired.prepare (rate);
            scalar.prepare (rate);
            reference.prepare ({ rate, 512, 2 });
            retune (highCutoff);

            compare (std::bit_cast<float> (0x00000001u), std::bit_cast<float> (0x807fffffu), Fault::valid);
            compare (-0.0f, 0.0f, Fault::valid);
            compare (.5f, -.25f, Fault::valid);
            for (int frames : { 1, 17, 64, 127, 257, 512 })
                for (int frame = 0; frame < frames; ++frame)
                {
                    if (frame % 17 == 0)
                        retune (highCutoff - .125f * static_cast<float> (frame));
                    const auto left = noise();
                    const auto right = noise();
                    compare (left, right, Fault::valid);
                }
        }
        return ordinaryExact && pairedDecisions;
    };
    check (compareAfterReprepare(),
           "N2-08: Wet re-prepare matches JUCE outputs and scalar histories with subnormal input");
    {
        juce::ScopedNoDenormals noDenormals;
        check (compareAfterReprepare(),
               "N2-08: Wet re-prepare matches JUCE outputs and scalar histories with denormals disabled");
    }
}

static void checkPairedWetFallback()
{
    using Fault = Filter::Fault;
    for (bool split : { false, true })
        for (int affected : { 0, 1 })
            for (auto expected : { Fault::widerRecovered, Fault::stateLost })
            {
                const auto scalar = [split] (Filter& filter, int lane, float sample, Fault& fault)
                {
                    std::array<float, 2> output {};
                    if (split)
                        filter.processSample<false, true> (lane, sample, output[0], output[1], &fault);
                    else
                        output[1] = filter.processSampleAllpass (lane, sample, &fault);
                    return output;
                };
                Filter reference;
                reference.restoreCoefficients (48000., 17851.238f);
                const int peer = 1 - affected;
                auto priming = Fault::valid;
                scalar (reference, peer, -.31f, priming);
                scalar (reference, affected, expected == Fault::widerRecovered ? .475f * limit : .17f, priming);
                if (expected == Fault::stateLost)
                {
                    auto broken = state (reference, affected);
                    broken[0] = std::numeric_limits<float>::infinity();
                    Access::setState (reference, affected, broken);
                }
                if (! split)
                    for (int lane : { 0, 1 })
                    {
                        auto unused = state (reference, lane);
                        unused[2] = -0.0f;
                        unused[3] = std::numeric_limits<float>::quiet_NaN();
                        Access::setState (reference, lane, unused);
                    }
                const auto peerBefore = state (reference, peer);
                auto paired = reference;
                std::array<float, 2> input { .15f, .15f };
                input[static_cast<std::size_t> (peer)] = -.021f;
                std::array faults { Fault::valid, Fault::valid };
                const auto left = scalar (reference, 0, input[0], faults[0]);
                const auto right = scalar (reference, 1, input[1], faults[1]);
                const auto scalarFault = std::max (faults[0], faults[1]);
                check (priming == Fault::valid
                           && faults[static_cast<std::size_t> (affected)] == expected
                           && faults[static_cast<std::size_t> (peer)] == Fault::valid
                           && ! sameWetWords (peerBefore, state (reference, peer)),
                       "N2-08 premise: only the targeted Wet lane takes the selected exceptional path");
                const std::array<float, 2> lowBefore { -0.0f, .265625f };
                auto low = lowBefore, high = input;
                const auto firstBefore = state (paired, 0), secondBefore = state (paired, 1);
                const auto accepted = split ? paired.tryProcessStereo<true> (high, low, high)
                                            : paired.tryProcessStereo<false> (high, low, high);
                check (! accepted && sameWetWords (low, lowBefore) && sameWetWords (high, input)
                           && sameWetWords (state (paired, 0), firstBefore)
                           && sameWetWords (state (paired, 1), secondBefore),
                       "N2-08: a lost or wider Wet continuation rejects the tentative stereo histories");
                auto pairedFault = Fault::valid;
                if (! accepted)
                {
                    if (split)
                        runScalarWetPair<true> (paired, low, high, pairedFault);
                    else
                        runScalarWetPair<false> (paired, low, high, pairedFault);
                }
                check (pairedFault == scalarFault
                           && sameWetWords (high, std::array { left[1], right[1] })
                           && sameWetWords (low, split ? std::array { left[0], right[0] } : lowBefore)
                           && sameWetWords (state (paired, 0), state (reference, 0))
                           && sameWetWords (state (paired, 1), state (reference, 1)),
                       "N2-08: paired Wet fallback preserves the scalar outputs, status and both lane histories");
            }
}

static void checkDryAllpassBlockBoundary (int lane)
{
    using Owner = anamorph::MultibandWidth;
    using Fault = Filter::Fault;
    constexpr int frames = 16, recoveryFrames = 576;
    constexpr double sampleRate = 48000.;
    constexpr float allpassCutoff = 8000.f;
    const auto index = static_cast<std::size_t> (lane);
    const auto peer = 1u - index;

    Owner subject;
    subject.prepare (sampleRate, frames);
    subject.setBandCount (3);
    subject.setCrossovers (4000.f, allpassCutoff, 16000.f);
    subject.reset();

    std::array<std::array<float, frames>, 2> clean {};
    for (std::size_t i = 0; i < frames; ++i)
    {
        clean[0][i] = .125f + static_cast<float> (i) / 256.f;
        clean[1][i] = -.25f + static_cast<float> (i) / 128.f;
    }
    const auto render = [&clean] (Owner& owner, int count) {
        auto wet = clean, aligned = clean;
        owner.processBlock (wet[0].data(), wet[1].data(), count,
                            clean[0].data(), clean[1].data(), aligned[0].data(), aligned[1].data());
        return std::array { wet, aligned };
    };
    for (int i = 0; i < 4; ++i)
        render (subject, frames);

    auto& bank = Access::selectedBank (subject, false);
    // A finite first split feeds the exceptional allpass. Wet and the
    // opposite Dry lane take their ordinary paths on moderate input.
    Access::setState (bank.dx[0], lane, { 0.f, 0.f, 0.f, .875f * limit });
    auto reference = subject;
    auto& referenceBank = Access::selectedBank (reference, false);
    const std::array seeded { .4375f * limit, .875f * limit, -0.f, .125f };
    const std::array repaired { 0.f, 0.f, seeded[2], seeded[3] };
    Access::setState (bank.dax[1], lane, seeded);

    auto first = bank.dx[0], second = bank.dx[1];
    auto splitFault = Fault::valid;
    float input {}, remainder {}, low {}, high {};
    first.processSample<true> (lane, clean[index][0], input, remainder, &splitFault);
    second.processSample<true> (lane, remainder, low, high, &splitFault);
    anamorph::H4OracleLR4Xover oracle;
    oracle.prepare (sampleRate);
    oracle.setCutoffFrequency (allpassCutoff);
    const auto oracleState = anamorph::WarmDryTestAccess::integrators (oracle, lane);
    for (std::size_t i = 0; i < seeded.size(); ++i)
        *oracleState[i] = seeded[i];
    const float last = (oracle.processSampleAllpass (lane, input) + low) + high;
    check (splitFault == Fault::valid && std::isfinite (last)
               && std::abs (last) > 1.f && ! std::isfinite (*oracleState[1]),
           "H4 premise: a finite frame-zero reconstruction loses only the allpass continuation");

    const auto faultBlock = render (subject, frames);
    const auto controlBlock = render (reference, frames);
    const auto& affected = faultBlock[1][index];
    check (juce::exactlyEqual (affected[0], last),
           "H4: the allpass loss preserves the block's last valid Dry frame");
    check (std::equal (affected.begin() + 1, affected.end(), clean[index].begin() + 1, juce::exactlyEqual<float>),
           "H4: after the last valid allpass frame, the fault block uses same-index clean Dry");
    check (sameWetWords (faultBlock[0][0], controlBlock[0][0])
               && sameWetWords (faultBlock[0][1], controlBlock[0][1])
               && sameWetWords (faultBlock[1][peer], controlBlock[1][peer])
               && sameWetWords (state (bank.dx[0], lane), state (referenceBank.dx[0], lane))
               && sameWetWords (state (bank.dx[1], lane), state (referenceBank.dx[1], lane)),
           "H4: an allpass loss leaves Wet, peer Dry and both reachable Dry splits intact");
    check (sameWetWords (state (bank.dax[1], lane), repaired)
               && Access::dryRecovery (subject, lane) == recoveryFrames
               && Access::dryRecovery (reference, lane) == 0,
           "H4: only the consumed allpass state is cleared before the repaired block");

    Access::setState (referenceBank.dax[1], lane, repaired);
    const auto next = render (subject, frames);
    const auto unblended = render (reference, frames);
    bool returned = true;
    for (std::size_t i = 0; i < frames; ++i)
    {
        const double weight = static_cast<double> (recoveryFrames - 1 - static_cast<int> (i)) / recoveryFrames;
        const auto expected = static_cast<float> (weight * clean[index][i] + (1. - weight) * unblended[1][index][i]);
        returned &= juce::exactlyEqual (next[1][index][i], expected);
    }
    check (returned && Access::dryRecovery (subject, lane) == recoveryFrames - frames
               && sameWetWords (next[1][peer], unblended[1][peer]),
           "H4: reconstruction returns from the repaired allpass at the next block boundary");

    // A second live loss occurs after 16 return frames. Its finite first
    // frame still uses the original ramp. Only then can clean Dry take over.
    constexpr int faultFrames = 7;
    for (auto* target : { &bank, &referenceBank })
        Access::setState (target->dx[0], lane, { 0.f, 0.f, 0.f, .875f * limit });
    Access::setState (bank.dax[1], lane, seeded);
    first = bank.dx[0];
    second = bank.dx[1];
    splitFault = Fault::valid;
    first.processSample<true> (lane, clean[index][0], input, remainder, &splitFault);
    second.processSample<true> (lane, remainder, low, high, &splitFault);
    for (std::size_t i = 0; i < seeded.size(); ++i)
        *oracleState[i] = seeded[i];
    const float lastAgain = (oracle.processSampleAllpass (lane, input) + low) + high;
    const double oldWeight = double (recoveryFrames - frames - 1) / recoveryFrames;
    const auto held = static_cast<float> (oldWeight * clean[index][0] + (1. - oldWeight) * lastAgain);
    const auto again = render (subject, faultFrames);
    const auto paired = render (reference, faultFrames);
    const auto sameWord = [] (float a, float b) {
        return std::bit_cast<std::uint32_t> (a) == std::bit_cast<std::uint32_t> (b);
    };
    check (splitFault == Fault::valid && std::isfinite (lastAgain) && ! std::isfinite (*oracleState[1])
               && std::abs (held) > 1.f && sameWord (again[1][index][0], held)
               && std::equal (again[1][index].begin() + 1, again[1][index].begin() + faultFrames,
                              clean[index].begin() + 1, sameWord),
           "H4: a second allpass loss retains the first ramp on its last good sample before clean fallback");
    check (sameWetWords (state (bank.dax[1], lane), repaired)
               && sameWetWords (state (bank.dx[0], lane), state (referenceBank.dx[0], lane))
               && sameWetWords (state (bank.dx[1], lane), state (referenceBank.dx[1], lane))
               && sameWetWords (again[0][0], paired[0][0]) && sameWetWords (again[0][1], paired[0][1])
               && sameWetWords (again[1][peer], paired[1][peer])
               && Access::dryRecovery (subject, lane) == recoveryFrames
               && Access::dryRecovery (subject, 1 - lane) == 0,
           "H4: a second loss rearms the full return for the repaired lane alone");

    Access::setState (referenceBank.dax[1], lane, repaired);
    bool exact = true;
    // Stop one frame before the return ends. Cross the endpoint and
    // inspect the following full-strength sample in the same short block.
    for (int done = 0; done <= recoveryFrames;)
    {
        const int count = done == recoveryFrames - 1 ? 2 : std::min (13, recoveryFrames - 1 - done);
        const auto actual = render (subject, count);
        const auto expected = render (reference, count);
        for (int i = 0; i < count; ++i)
        {
            const auto j = static_cast<std::size_t> (i);
            const double weight = double (std::max (0, recoveryFrames - 1 - done - i)) / recoveryFrames;
            const auto sample = static_cast<float> (weight * clean[index][j] + (1. - weight) * expected[1][index][j]);
            exact &= std::isfinite (sample) && sameWord (actual[1][index][j], sample);
        }
        done += count;
        exact &= sameWetWords (actual[0][0], expected[0][0]) && sameWetWords (actual[0][1], expected[0][1])
              && sameWetWords (actual[1][peer], expected[1][peer])
              && Access::dryRecovery (subject, lane) == std::max (0, recoveryFrames - done)
              && Access::dryRecovery (subject, 1 - lane) == 0;
    }
    check (exact, "H4: the second repaired return lasts 576 frames across short blocks and stays complete");
}

static void checkEngineDryAllpassBlockBoundary (int lane, anamorph::OversampleFactor factor, bool interrupt)
{
    using Engine = anamorph::AnamorphEngine;
    using History = anamorph::WarmDryTestAccess;
    using Factor = anamorph::OversampleFactor;
    using Fault = Filter::Fault;
    constexpr int frames = 16, recoveryFrames = 576;
    constexpr double sampleRate = 48000.;
    const int peer = 1 - lane;

    anamorph::EngineParameters p;
    p.mbEnable = true;
    p.mbBands = 3;
    p.mbFreqLow = 4000.f;
    p.mbFreqMid = 8000.f;
    p.mbFreqHigh = 16000.f;
    p.oversample = factor;
    p.driveDb = factor == Factor::Off ? 0.f : 12.f;
    auto subject = std::make_unique<Engine>();
    auto reference = std::make_unique<Engine>();
    juce::AudioBuffer<float> wet (2, frames), controlWet (2, frames);
    const auto input = [] (int ch, int frame) {
        return ch == 0 ? .125f + static_cast<float> (frame) / 256.f
                       : -.25f + static_cast<float> (frame) / 128.f;
    };
    const auto render = [&input] (Engine& engine, juce::AudioBuffer<float>& audio) {
        for (int ch = 0; ch < 2; ++ch)
            for (int i = 0; i < audio.getNumSamples(); ++i)
                audio.setSample (ch, i, input (ch, i));
        engine.process (audio);
    };
    subject->primeParameters (p);
    subject->prepare (sampleRate, frames);
    reference->primeParameters (p);
    reference->prepare (sampleRate, frames);
    for (int i = 0; i < 4; ++i)
    {
        render (*subject, wet);
        render (*reference, controlWet);
    }

    auto& owner = History::dryBank (*subject);
    auto& controlOwner = History::dryBank (*reference);
    auto& bank = Access::selectedBank (owner, false);
    auto& control = Access::selectedBank (controlOwner, false);
    const int active = History::activeBank (owner);
    const int latency = subject->getLatencySamples();
    const auto word = [] (float value) { return std::bit_cast<std::uint32_t> (value); };
    check (Access::bands (owner) == 3 && ! Access::fading (owner)
               && latency == reference->getLatencySamples()
               && (factor == Factor::Off ? latency == 0 : latency > 0 && latency < frames)
               && word (History::cutoff (bank.dx[0])) == word (p.mbFreqLow)
               && word (History::cutoff (bank.dax[1])) == word (p.mbFreqMid)
               && word (History::cutoff (bank.dx[1])) == word (p.mbFreqMid),
           "H4 engine allpass premise: the warm three-band bank has the expected cutoffs and delay");

    // Both Dry split trajectories stay valid. Seed only the subject's
    // consumed compensation allpass with the #299 finite-state witness.
    const std::array splitSeed { 0.f, 0.f, 0.f, .875f * limit };
    const std::array seeded { .4375f * limit, .875f * limit, -0.f, .125f };
    const std::array repaired { 0.f, 0.f, seeded[2], seeded[3] };
    Access::setState (bank.dx[0], lane, splitSeed);
    Access::setState (control.dx[0], lane, splitSeed);
    Access::setState (bank.dax[1], lane, seeded);

    auto first = bank.dx[0], second = bank.dx[1], allpass = bank.dax[1];
    auto splitFault = Fault::valid, allpassFault = Fault::valid;
    float allpassInput {}, remainder {}, low {}, high {};
    first.processSample<true> (lane, input (lane, 0), allpassInput, remainder, &splitFault);
    second.processSample<true> (lane, remainder, low, high, &splitFault);
    const float reportedAllpass = allpass.processSampleAllpass<true> (lane, allpassInput, &allpassFault);
    anamorph::H4OracleLR4Xover oracle;
    oracle.prepare (sampleRate);
    oracle.setCutoffFrequency (p.mbFreqMid);
    const auto oracleState = History::integrators (oracle, lane);
    for (std::size_t i = 0; i < seeded.size(); ++i)
        *oracleState[i] = seeded[i];
    const float expectedAllpass = oracle.processSampleAllpass (lane, allpassInput);
    const float last = (expectedAllpass + low) + high;
    check (splitFault == Fault::valid && allpassFault == Fault::stateLostAfterOutput
               && word (reportedAllpass) == word (expectedAllpass) && ! std::isfinite (*oracleState[1])
               && std::isfinite (last) && std::abs (last) > 1.f,
           "H4 engine allpass premise: finite frame-zero reconstruction with lost allpass continuation");

    const auto& raw = History::raw (*subject);
    const auto& clean = History::clean (*subject);
    const auto& aligned = History::aligned (*subject);
    const auto& measure = History::match (*subject);
    const auto& controlAligned = History::aligned (*reference);
    const auto& controlMeasure = History::match (*reference);
    const int ringSize = aligned.getNumSamples();
    const int start = History::writeIndex (*subject);
    render (*subject, wet);
    render (*reference, controlWet);
    bool fallback = true, independent = true, measureExact = true;
    for (int i = 0; i < frames; ++i)
    {
        const int pos = (start + i) % ringSize;
        const int read = (start + i + ringSize - latency) % ringSize;
        const float expected = i == 0 ? last : input (lane, i);
        fallback &= word (aligned.getSample (lane, pos)) == word (expected);
        independent &= word (aligned.getSample (peer, pos)) == word (controlAligned.getSample (peer, pos));
        for (int ch = 0; ch < 2; ++ch)
        {
            independent &= word (wet.getSample (ch, i)) == word (controlWet.getSample (ch, i));
            measureExact &= word (raw.getSample (ch, pos)) == word (input (ch, i))
                         && word (clean.getSample (ch, pos)) == word (input (ch, i))
                         && word (measure.getSample (ch, i)) == word (clean.getSample (ch, read))
                         && word (measure.getSample (ch, i)) == word (controlMeasure.getSample (ch, i));
        }
    }
    check (fallback && History::writeIndex (*subject) == (start + frames) % ringSize,
           "H4 engine allpass: aligned history keeps the last valid frame and then matching clean Dry");
    check (measureExact && word (subject->getMatchGainDb()) == word (reference->getMatchGainDb()),
           "H4 engine allpass: raw and conditioned history and the delayed full-Wet Measure stay bit exact");
    check (independent && sameWetWords (state (bank.dx[0], lane), state (control.dx[0], lane))
               && sameWetWords (state (bank.dx[1], lane), state (control.dx[1], lane)),
           "H4 engine allpass: Wet, the peer and the two independently valid splits stay bit exact");
    check (History::activeBank (owner) == active && ! Access::fading (owner)
               && sameWetWords (state (bank.dax[1], lane), repaired)
               && Access::dryRecovery (owner, lane) == recoveryFrames
               && Access::dryRecovery (owner, peer) == 0 && Access::dryRecovery (controlOwner, lane) == 0,
           "H4 engine allpass: the same live bank repairs the lost continuation for the next block");

    Access::setState (control.dax[1], lane, repaired);
    if (interrupt)
    {
        // The only sample in the second fault block is still usable.
        // No clean fallback frame can rearm a missed end-of-block restart.
        bool intact = true;
        const auto pairedBlock = [&] (int count) {
            const int next = History::writeIndex (*subject);
            juce::AudioBuffer<float> a (wet.getArrayOfWritePointers(), 2, count);
            juce::AudioBuffer<float> b (controlWet.getArrayOfWritePointers(), 2, count);
            render (*subject, a);
            render (*reference, b);
            for (int i = 0; i < count; ++i)
            {
                const int pos = (next + i) % ringSize;
                const int read = (pos + ringSize - latency) % ringSize;
                intact &= word (aligned.getSample (peer, pos)) == word (controlAligned.getSample (peer, pos));
                for (int ch = 0; ch < 2; ++ch)
                    intact &= word (a.getSample (ch, i)) == word (b.getSample (ch, i))
                           && word (raw.getSample (ch, pos)) == word (input (ch, i))
                           && word (clean.getSample (ch, pos)) == word (input (ch, i))
                           && word (measure.getSample (ch, i)) == word (clean.getSample (ch, read))
                           && word (measure.getSample (ch, i)) == word (controlMeasure.getSample (ch, i));
            }
            intact &= History::writeIndex (*subject) == (next + count) % ringSize
                   && History::writeIndex (*reference) == History::writeIndex (*subject)
                   && subject->getLatencySamples() == latency && History::activeBank (owner) == active
                   && ! Access::fading (owner) && Access::dryRecovery (owner, peer) == 0
                   && Access::dryRecovery (controlOwner, lane) == 0
                   && sameWetWords (state (bank.dx[0], lane), state (control.dx[0], lane))
                   && sameWetWords (state (bank.dx[1], lane), state (control.dx[1], lane))
                   && word (subject->getMatchGainDb()) == word (reference->getMatchGainDb());
            return next;
        };
        constexpr int prefix = 13;
        pairedBlock (prefix);
        check (Access::dryRecovery (owner, lane) == recoveryFrames - prefix,
               "H4 engine restart: the first return is in progress");
        Access::setState (bank.dx[0], lane, splitSeed);
        Access::setState (control.dx[0], lane, splitSeed);
        Access::setState (bank.dax[1], lane, seeded);
        first = bank.dx[0];
        second = bank.dx[1];
        allpass = bank.dax[1];
        splitFault = allpassFault = Fault::valid;
        first.processSample<true> (lane, input (lane, 0), allpassInput, remainder, &splitFault);
        second.processSample<true> (lane, remainder, low, high, &splitFault);
        const float repeated = allpass.processSampleAllpass<true> (lane, allpassInput, &allpassFault);
        for (std::size_t i = 0; i < seeded.size(); ++i)
            *oracleState[i] = seeded[i];
        const float expected = oracle.processSampleAllpass (lane, allpassInput);
        const double weight = double (recoveryFrames - 1 - prefix) / recoveryFrames;
        const float held = static_cast<float> (weight * input (lane, 0) + (1. - weight) * ((expected + low) + high));
        check (splitFault == Fault::valid && allpassFault == Fault::stateLostAfterOutput
                   && word (repeated) == word (expected) && ! std::isfinite (*oracleState[1])
                   && std::isfinite (held) && std::abs (held) > 1.f,
               "H4 engine restart: only the allpass continuation is lost again");
        const int lastPos = pairedBlock (1);
        check (word (aligned.getSample (lane, lastPos)) == word (held)
                   && sameWetWords (state (bank.dax[1], lane), repaired),
               "H4 engine restart: the final valid sample keeps the first ramp and repairs the allpass");
        check (Access::dryRecovery (owner, lane) == recoveryFrames,
               "H4 engine restart: a final-frame loss during recovery rearms all 576 frames");
        Access::setState (control.dax[1], lane, repaired);
        bool exact = true;
        for (int done = 0; done <= recoveryFrames;)
        {
            const int count = done == recoveryFrames - 1 ? 2 : std::min (13, recoveryFrames - 1 - done);
            const int next = pairedBlock (count);
            for (int i = 0; i < count; ++i)
            {
                const int pos = (next + i) % ringSize;
                const double w = double (std::max (0, recoveryFrames - 1 - done - i)) / recoveryFrames;
                const float sample = static_cast<float> (w * input (lane, i)
                                   + (1. - w) * controlAligned.getSample (lane, pos));
                exact &= std::isfinite (sample) && word (aligned.getSample (lane, pos)) == word (sample);
            }
            done += count;
            exact &= Access::dryRecovery (owner, lane) == std::max (0, recoveryFrames - done);
        }
        check (exact, "H4 engine restart: the full return and first frame beyond it are exact across short blocks");
        check (intact, "H4 engine restart: Wet, peer Dry, valid splits, latency and delayed Measure remain intact");
        std::printf ("  H4 engine restart lane %d, latency %d: held %.9g, recovery %d\n",
                     lane, latency, double (held), Access::dryRecovery (owner, lane));
        return;
    }
    bool returned = true;
    for (int recovered = 0; recovered < recoveryFrames; recovered += frames)
    {
        const int next = History::writeIndex (*subject);
        render (*subject, wet);
        render (*reference, controlWet);
        for (int i = 0; i < frames; ++i)
        {
            const int pos = (next + i) % ringSize;
            const double weight = static_cast<double> (recoveryFrames - 1 - recovered - i) / recoveryFrames;
            const auto expected = static_cast<float> (weight * input (lane, i)
                                + (1.0 - weight) * controlAligned.getSample (lane, pos));
            returned &= std::isfinite (expected) && word (aligned.getSample (lane, pos)) == word (expected)
                     && word (aligned.getSample (peer, pos)) == word (controlAligned.getSample (peer, pos));
        }
        returned &= Access::dryRecovery (owner, lane) == recoveryFrames - recovered - frames
                 && Access::dryRecovery (owner, peer) == 0 && subject->getLatencySamples() == latency;
    }
    check (returned, "H4 engine allpass: the next block starts the full 12 ms Dry return from the repaired allpass");
    std::printf ("  H4 engine allpass lane %d, latency %d: last %.9g, recovery %d\n",
                 lane, latency, double (last), Access::dryRecovery (owner, lane));
}

// A separate three-band ladder starts at sample zero. It never calls the
// diagnostic bank's fade, recovery or history code.
struct DryRetirementOracle
{
    anamorph::H4OracleLR4Xover first, second, allpass;

    struct Frame { float aligned, allpassInput, compensation; };

    Frame advance (int lane, float clean)
    {
        float input {}, remainder {}, low {}, high {};
        first.processSample (lane, clean, input, remainder);
        second.processSample (lane, remainder, low, high);
        const float compensation = allpass.processSampleAllpass (lane, input);
        return { (compensation + low) + high, input, compensation };
    }

    bool matches (const auto& bank, int lane)
    {
        const auto exact = [lane] (auto& expected, const Filter& actual) {
            const auto s = anamorph::WarmDryTestAccess::integrators (expected, lane);
            return std::all_of (s.begin(), s.end(), [] (const float* v) { return std::isfinite (*v); })
                && sameWetWords (state (actual, lane), std::array { *s[0], *s[1], *s[2], *s[3] });
        };
        return exact (first, bank.dx[0]) && exact (second, bank.dx[1]) && exact (allpass, bank.dax[1]);
    }
};

static void checkEngineDryRetirement (int lane, anamorph::OversampleFactor factor, bool incomingLoss)
{
    using Engine = anamorph::AnamorphEngine;
    using History = anamorph::WarmDryTestAccess;
    constexpr int frames = 16, length = 576;
    const int peer = 1 - lane;
    const auto word = [] (float value) { return std::bit_cast<std::uint32_t> (value); };
    const auto input = [] (int ch, int t) {
        const float phase = static_cast<float> (t % 31);
        return ch == 0 ? .125f + phase / 256.f : -.25f + phase / 512.f;
    };

    anamorph::EngineParameters p;
    p.mbEnable = true;
    p.mbBands = 3;
    p.mbFreqLow = 1000.f;
    p.mbFreqMid = 8000.f;
    p.mbFreqHigh = 16000.f;
    p.oversample = factor;
    p.driveDb = factor == anamorph::OversampleFactor::Off ? 0.f : 12.f;
    auto subject = std::make_unique<Engine>();
    auto reference = std::make_unique<Engine>();
    for (auto* engine : { subject.get(), reference.get() })
    {
        engine->primeParameters (p);
        engine->prepare (48000., frames);
    }

    auto& owner = History::dryBank (*subject);
    auto& control = History::dryBank (*reference);
    const auto& aligned = History::aligned (*subject);
    const int size = aligned.getNumSamples();
    const int latency = subject->getLatencySamples();
    const int initial = History::activeBank (owner);
    juce::AudioBuffer<float> audio (2, frames), controlAudio (2, frames);
    int elapsed = 0;
    bool independent = true;
    const auto render = [&] (int count) {
        const int start = History::writeIndex (*subject);
        juce::AudioBuffer<float> wet (audio.getArrayOfWritePointers(), 2, count);
        juce::AudioBuffer<float> twin (controlAudio.getArrayOfWritePointers(), 2, count);
        for (int ch = 0; ch < 2; ++ch)
            for (int i = 0; i < count; ++i)
                for (auto* buffer : { &wet, &twin })
                    buffer->setSample (ch, i, input (ch, elapsed + i));
        subject->process (wet);
        reference->process (twin);
        for (int i = 0; i < count; ++i)
        {
            const int pos = (start + i) % size;
            independent &= word (aligned.getSample (peer, pos)) == word (History::aligned (*reference).getSample (peer, pos));
            for (int ch = 0; ch < 2; ++ch)
            {
                const auto clean = word (input (ch, elapsed + i));
                independent &= word (History::raw (*subject).getSample (ch, pos)) == clean
                            && word (History::clean (*subject).getSample (ch, pos)) == clean
                            && std::isfinite (wet.getSample (ch, i))
                            && word (wet.getSample (ch, i)) == word (twin.getSample (ch, i));
                if (elapsed + i >= latency)
                    independent &= word (History::match (*subject).getSample (ch, i)) == word (input (ch, elapsed + i - latency));
            }
        }
        const auto& live = Access::selectedBank (owner, false);
        const auto& healthy = Access::selectedBank (control, false);
        for (int ch = 0; ch < 2; ++ch)
            independent &= sameWetWords (state (live.x[0], ch), state (healthy.x[0], ch))
                        && sameWetWords (state (live.x[1], ch), state (healthy.x[1], ch))
                        && sameWetWords (state (live.ax[1], ch), state (healthy.ax[1], ch));
        independent &= sameWetWords (state (live.dx[0], peer), state (healthy.dx[0], peer))
                    && sameWetWords (state (live.dx[1], peer), state (healthy.dx[1], peer))
                    && sameWetWords (state (live.dax[1], peer), state (healthy.dax[1], peer))
                    && History::writeIndex (*subject) == (start + count) % size
                    && History::writeIndex (*reference) == History::writeIndex (*subject)
                    && subject->getLatencySamples() == latency && reference->getLatencySamples() == latency
                    && word (subject->getMatchGainDb()) == word (reference->getMatchGainDb())
                    && Access::dryRecovery (owner, peer) == 0 && Access::dryRecovery (control, lane) == 0;
        elapsed += count;
        return start;
    };

    DryRetirementOracle from;
    for (auto* leaf : { &from.first, &from.second, &from.allpass })
        leaf->prepare (48000.);
    from.first.setCutoffFrequency (p.mbFreqLow);
    from.second.setCutoffFrequency (p.mbFreqMid);
    from.allpass.setCutoffFrequency (p.mbFreqMid);
    for (int i = 0; i < 4 * frames; ++i)
        from.advance (lane, input (lane, i));
    for (int i = 0; i < 4; ++i) render (frames);

    auto to = from;
    p.mbFreqLow = 4000.f;
    to.first.setCutoffFrequency (p.mbFreqLow);
    subject->setParameters (p);
    reference->setParameters (p);
    for (int done = 0; done < length - 1;)
    {
        const int count = std::min (frames, length - 1 - done);
        for (int i = 0; i < count; ++i)
        {
            from.advance (lane, input (lane, elapsed + i));
            to.advance (lane, input (lane, elapsed + i));
        }
        render (count);
        done += count;
    }
    auto& outgoing = Access::selectedBank (owner, false);
    auto& incoming = Access::selectedBank (owner, true);
    check (Access::bands (owner) == 3 && Access::fading (owner) && Access::fadePosition (owner) == length - 1
               && History::activeBank (owner) == initial && Access::dryRecovery (owner, lane) == 0
               && word (History::cutoff (outgoing.dx[0])) == word (1000.f)
               && word (History::cutoff (incoming.dx[0])) == word (p.mbFreqLow)
               && from.matches (outgoing, lane) && to.matches (incoming, lane) && independent
               && (factor == anamorph::OversampleFactor::Off ? latency == 0 : latency > 0 && latency < frames),
           "H4 retirement premise: both Dry ladders match one frame before the cutoff fade ends");

    auto& affected = incomingLoss ? incoming : outgoing;
    auto& expected = incomingLoss ? to : from;
    const auto seed = [lane] (Filter& filter, auto& oracle, const std::array<float, 4>& values) {
        Access::setState (filter, lane, values);
        const auto slots = History::integrators (oracle, lane);
        for (std::size_t i = 0; i < values.size(); ++i) *slots[i] = values[i];
    };
    seed (affected.dx[0], expected.first, { 0.f, 0.f, 0.f, .875f * limit });
    seed (affected.dax[1], expected.allpass, { .4375f * limit, .875f * limit, -0.f, .125f });
    const float clean = input (lane, elapsed);
    const auto a = from.advance (lane, clean), b = to.advance (lane, clean);
    const auto faultFrame = incomingLoss ? b : a;
    auto copy = affected.dax[1];
    auto fault = Filter::Fault::valid;
    const float compensation = copy.processSampleAllpass<true> (lane, faultFrame.allpassInput, &fault);
    // At unit weight a large outgoing endpoint can cancel the small incoming
    // sample. Substituting b.aligned would lose this rounding witness.
    const float last = a.aligned + 1.f * (b.aligned - a.aligned);
    const bool lost = ! std::isfinite (*History::integrators (expected.allpass, lane)[1]);
    const bool repaired = expected.allpass.resetInvalidDryState (lane, false);
    check (lost && repaired && fault == Filter::Fault::stateLostAfterOutput
               && word (compensation) == word (faultFrame.compensation)
               && std::isfinite (last) && word (last) != word (clean)
               && (incomingLoss || word (last) != word (b.aligned)),
           "H4 retirement premise: a consumed compensation allpass loses only its continuation");

    const int terminal = render (1);
    const int boundary = Access::dryRecovery (owner, lane);
    check (! Access::fading (owner) && History::activeBank (owner) == 1 - initial
               && word (aligned.getSample (lane, terminal)) == word (last)
               && from.matches (outgoing, lane) && to.matches (incoming, lane),
           "H4 retirement: the terminal blend remains valid and both split histories survive");
    check (boundary == (incomingLoss ? length : 0),
           incomingLoss ? "H4 retirement: the repaired promoted lane owns a full return"
                        : "H4 retirement: the outgoing loss cannot restart the healthy survivor");

    float next = 0.f;
    bool exact = true;
    for (int done = 0; done <= length;)
    {
        // Isolate the first, last and first unblended samples.
        const int count = done == 0 || done >= length - 1 ? 1
                                                          : std::min (done % 2 == 0 ? 13 : 15, length - 1 - done);
        const int begin = elapsed;
        const int start = render (count);
        for (int i = 0; i < count; ++i)
        {
            const float sample = input (lane, begin + i);
            const float dry = to.advance (lane, sample).aligned;
            const double weight = double (std::max (0, length - 1 - done - i)) / length;
            const float ramp = static_cast<float> (weight * sample + (1. - weight) * dry);
            const float actual = aligned.getSample (lane, (start + i) % size);
            exact &= std::isfinite (dry) && word (actual) == word (incomingLoss ? ramp : dry);
            if (done == 0)
            {
                next = actual;
                check (word (ramp) != word (dry) && exact
                           && Access::dryRecovery (owner, lane) == (incomingLoss ? length - 1 : 0),
                       "H4 retirement: the first following frame distinguishes repair from uninterrupted history");
            }
        }
        done += count;
        exact &= to.matches (incoming, lane) && ! Access::fading (owner) && History::activeBank (owner) == 1 - initial
              && Access::dryRecovery (owner, lane) == (incomingLoss ? std::max (0, length - done) : 0);
    }
    check (exact, "H4 retirement: the promoted Dry history and recovery stay exact through frame 577");
    check (independent, "H4 retirement: peer Dry, Wet, input history, delayed Measure and latency stay intact");
    std::printf ("  H4 retirement %s lane %d, latency %d: last %.9g, boundary %d, next %.9g\n",
                 incomingLoss ? "incoming" : "outgoing", lane, latency, double (last), boundary, double (next));
}

// The final split and allpass can have a representable wide retry while
// the large injected history decays. Use the approved float ladder first,
// then the independent extended-precision calculation only on that path.
struct FourBandDryOracle
{
    using Leaf = anamorph::H4OracleLR4Xover;
    using History = anamorph::WarmDryTestAccess;
    Leaf dx[3], dax[3];
    bool valid = true;

    static auto read (Leaf& leaf, int lane)
    {
        const auto s = History::integrators (leaf, lane);
        return std::array { *s[0], *s[1], *s[2], *s[3] };
    }

    static void write (Leaf& leaf, int lane, const std::array<float, 4>& values)
    {
        const auto s = History::integrators (leaf, lane);
        for (std::size_t i = 0; i < values.size(); ++i)
            *s[i] = values[i];
    }

    std::array<float, 2> upper (int lane, float input, bool split)
    {
        auto& leaf = split ? dx[2] : dax[2];
        const auto prior = read (leaf, lane);
        float low {}, high {};
        if (split)
            leaf.processSample (lane, input, low, high);
        else
            high = leaf.processSampleAllpass (lane, input);
        const auto next = read (leaf, lane);
        if (std::isfinite (low) && std::isfinite (high)
            && std::all_of (next.begin(), next.end(), [] (float x) { return std::isfinite (x); }))
            return { low, high };

        Filter snapshot;
        snapshot.restoreCoefficients (48000., 16000.f);
        Access::setState (snapshot, 0, prior); // calculate reads lane zero.
        const auto wide = calculate (snapshot, input, split);
        if (! fits (wide.low) || ! fits (wide.high) || ! std::all_of (wide.state.begin(), wide.state.end(), fits))
        {
            valid = false;
            return {};
        }
        std::array<float, 4> repaired {};
        std::transform (wide.state.begin(), wide.state.end(), repaired.begin(),
                        [] (long double x) { return static_cast<float> (x); });
        write (leaf, lane, repaired);
        return { static_cast<float> (wide.low), static_cast<float> (wide.high) };
    }

    struct Frame { float aligned, input, compensation; };

    Frame advance (int lane, float clean, bool reconstruct = true)
    {
        float first {}, rest {}, second {}, high {};
        dx[0].processSample (lane, clean, first, rest);
        dx[1].processSample (lane, rest, second, high);
        const auto top = upper (lane, high, true);
        if (! reconstruct)
            return { clean, 0.f, 0.f }; // All three splits still receive their high-path inputs.
        const float compensation = dax[1].processSampleAllpass (lane, first);
        const float sum = upper (lane, compensation + second, false)[1];
        return { (sum + top[0]) + top[1], first, compensation };
    }

    bool matches (const auto& bank, int lane)
    {
        const auto exact = [lane] (Leaf& leaf, const Filter& actual) {
            const auto expected = read (leaf, lane);
            return std::all_of (expected.begin(), expected.end(), [] (float x) { return std::isfinite (x); })
                && sameWetWords (expected, state (actual, lane));
        };
        for (int i = 0; i < 3; ++i)
            if (! exact (dx[i], bank.dx[i]) || ! exact (dax[i], bank.dax[i]))
                return false;
        return valid;
    }
};

static void checkDryDependentAllpass (int lane, int faultFrames)
{
    using History = anamorph::WarmDryTestAccess;
    using Oracle = FourBandDryOracle;
    constexpr int frames = 16, length = 576;
    constexpr float cutoffs[] { 4000.f, 8000.f, 16000.f };
    const int peer = 1 - lane;
    const auto index = static_cast<std::size_t> (lane);
    const auto word = [] (float value) { return std::bit_cast<std::uint32_t> (value); };
    const auto input = [] (int ch, int t) {
        const float phase = static_cast<float> (t % 31);
        return ch == 0 ? .125f + phase / 256.f : -.25f + phase / 512.f;
    };

    anamorph::MultibandWidth subject;
    subject.prepare (48000., frames);
    subject.setBandCount (4);
    subject.setCrossovers (cutoffs[0], cutoffs[1], cutoffs[2]);
    subject.reset();
    auto control = subject;
    auto& bank = Access::selectedBank (subject, false);
    const auto& twin = Access::selectedBank (control, false);
    Oracle oracle;
    for (int i = 0; i < 3; ++i)
        for (auto* leaf : { &oracle.dx[i], &oracle.dax[i] })
        {
            leaf->prepare (48000.);
            leaf->setCutoffFrequency (cutoffs[i]);
        }

    int elapsed = 0;
    bool independent = true;
    const auto render = [&] (int count) {
        std::array<std::array<float, frames>, 2> clean {}, wet {}, aligned {}, expected {};
        for (std::size_t ch = 0; ch < clean.size(); ++ch)
            for (int i = 0; i < count; ++i)
            {
                const auto j = static_cast<std::size_t> (i);
                clean[ch][j] = input (static_cast<int> (ch), elapsed + i);
                wet[ch][j] = -.5f * clean[ch][j];
            }
        auto healthy = wet;
        independent &= ! subject.processBlock (wet[0].data(), wet[1].data(), count,
                                               clean[0].data(), clean[1].data(), aligned[0].data(), aligned[1].data());
        independent &= ! control.processBlock (healthy[0].data(), healthy[1].data(), count,
                                               clean[0].data(), clean[1].data(), expected[0].data(), expected[1].data());
        independent &= sameWetWords (wet[0], healthy[0]) && sameWetWords (wet[1], healthy[1])
                    && sameWetWords (aligned[1u - index], expected[1u - index])
                    && Access::dryRecovery (subject, peer) == 0 && Access::dryRecovery (control, lane) == 0
                    && History::activeBank (subject) == 0 && ! Access::fading (subject);
        for (int i = 0; i < 3; ++i)
        {
            independent &= sameWetWords (state (bank.dx[i], peer), state (twin.dx[i], peer))
                        && sameWetWords (state (bank.dax[i], peer), state (twin.dax[i], peer));
            for (int ch : { 0, 1 })
                independent &= sameWetWords (state (bank.x[i], ch), state (twin.x[i], ch))
                            && sameWetWords (state (bank.ax[i], ch), state (twin.ax[i], ch));
        }
        elapsed += count;
        return aligned[index];
    };

    for (int i = 0; i < 4 * frames; ++i)
        oracle.advance (lane, input (lane, i));
    for (int block = 0; block < 4; ++block)
        render (frames);
    bool settled = Access::bands (subject) == 4 && Access::dryRecovery (subject, lane) == 0;
    for (int i = 0; i < 3; ++i)
    {
        const auto atCutoff = [&] (const Filter& leaf) {
            return word (leaf.getCutoffFrequency()) == word (cutoffs[i])
                && leaf.hasCoefficientsFor (48000., cutoffs[i]);
        };
        settled &= word (subject.getLiveCutoff (i)) == word (cutoffs[i])
                && atCutoff (bank.dx[i]) && (i == 0 || atCutoff (bank.dax[i]));
    }
    check (settled && independent && oracle.matches (bank, lane),
           "H4 dependent premise: the four-band bank matches the warm 4/8/16 kHz ladder");

    const auto seed = [lane] (Filter& filter, Oracle::Leaf& leaf, const std::array<float, 4>& values) {
        Access::setState (filter, lane, values);
        Oracle::write (leaf, lane, values);
    };
    seed (bank.dx[0], oracle.dx[0], { 0.f, 0.f, 0.f, .875f * limit });
    seed (bank.dax[1], oracle.dax[1], { .4375f * limit, .875f * limit, -0.f, .125f });
    // Distinguish clearing the consumed section from resetting a whole filter.
    seed (bank.dax[0], oracle.dax[0], { .125f, -.25f, -.5f, -0.f });
    const auto slots = History::integrators (bank.dax[2], lane);
    const auto expectedSlots = History::integrators (oracle.dax[2], lane);
    *slots[2] = *expectedSlots[2] = -.25f;
    *slots[3] = *expectedSlots[3] = -0.f;

    const float initial = input (lane, elapsed);
    const auto last = oracle.advance (lane, initial);
    const auto retained = Oracle::read (oracle.dax[2], lane);
    auto split = bank.dx[0], upstream = bank.dax[1];
    auto fault = Filter::Fault::valid;
    float low {}, high {};
    split.processSample<true> (lane, initial, low, high, &fault);
    check (fault == Filter::Fault::valid && std::isfinite (low) && std::isfinite (high)
               && word (low) == word (last.input),
           "H4 dependent premise: the seeded split supplies the expected finite allpass input");
    const float observed = upstream.processSampleAllpass<true> (lane, low, &fault);
    check (std::isfinite (last.compensation) && word (observed) == word (last.compensation)
               && fault == Filter::Fault::stateLostAfterOutput && ! std::isfinite (Oracle::read (oracle.dax[1], lane)[1])
               && std::isfinite (last.aligned) && std::abs (last.aligned) > 1.f
               && std::abs (retained[0]) > 1.f && std::abs (retained[1]) > 1.f && oracle.valid,
           "H4 dependent premise: the upstream allpass loses its continuation after a finite output");

    // The last valid sample feeds dax[2]. Only another frame in this block
    // deprives it of an input. Either way dax[1] needs a repaired continuation.
    Oracle::write (oracle.dax[1], lane, { 0.f, 0.f, -0.f, .125f });
    const int start = elapsed;
    const auto affected = render (faultFrames);
    bool fallback = true;
    for (int i = 1; i < faultFrames; ++i)
    {
        const float clean = input (lane, start + i);
        oracle.advance (lane, clean, false);
        fallback &= word (affected[static_cast<std::size_t> (i)]) == word (clean);
    }
    auto opposite = oracle;
    auto& missed = faultFrames == 1 ? opposite : oracle;
    Oracle::write (missed.dax[2], lane, { 0.f, 0.f, retained[2], retained[3] });
    const int boundary = Access::dryRecovery (subject, lane);
    check (word (affected[0]) == word (last.aligned) && fallback && boundary == length,
           "H4 dependent: keep frame zero, substitute same-index clean Dry thereafter and arm the full return");
    check (oracle.matches (bank, lane),
           faultFrames == 1 ? "H4 dependent: keep the downstream history when no input was missed"
                            : "H4 dependent: clear only the consumed downstream section after a missed input");

    float next {};
    bool exact = true;
    for (int done = 0; done <= length;)
    {
        const int count = done == 0 || done >= length - 1 ? 1 : std::min (13, length - 1 - done);
        const int begin = elapsed;
        const auto actual = render (count);
        for (int i = 0; i < count; ++i)
        {
            const float clean = input (lane, begin + i);
            const auto ramp = [clean, weight = double (std::max (0, length - 1 - done - i)) / length] (float dry) {
                return static_cast<float> (weight * clean + (1. - weight) * dry);
            };
            const float dry = oracle.advance (lane, clean).aligned;
            const float sample = actual[static_cast<std::size_t> (i)];
            exact &= std::isfinite (dry) && word (sample) == word (ramp (dry));
            if (done == 0)
            {
                next = sample;
                const float alternate = ramp (opposite.advance (lane, clean).aligned);
                check (opposite.valid && std::isfinite (alternate) && word (alternate) != word (ramp (dry))
                           && word (sample) != word (dry) && word (sample) != word (clean) && exact,
                       "H4 dependent: the first return sample distinguishes retained and cleared history");
            }
        }
        done += count;
        exact &= oracle.matches (bank, lane) && Access::dryRecovery (subject, lane) == std::max (0, length - done);
    }
    check (exact, "H4 dependent: Dry ladder and countdown agree through return frame 576 and the next frame");
    check (independent, "H4 dependent: Wet and peer Dry keep their output and state throughout recovery");
    std::printf ("  H4 dependent allpass lane %d, fault frames %d: last %.9g, boundary %d, next %.9g\n",
                 lane, faultFrames, double (affected[0]), boundary, double (next));
}

static void test()
{
    std::puts ("N2-08: LR4 intermediate arithmetic and affected-lane recovery");
    checkPairedWetFallback();
    checkPairedWetOrdinary<true>();
    checkPairedWetOrdinary<false>();
    checkOrdinaryPath<false, true> (true, "N2-08: ordinary Wet split matches JUCE output bits");
    for (bool split : { false, true })
    {
        checkFaultAggregation (split);
        checkOrdinaryPath (split, split ? "N2-08: ordinary split matches JUCE across cutoff changes and both lanes"
                                        : "N2-08: ordinary allpass matches JUCE across cutoff changes and both lanes");
        checkOrdinaryPath<true> (split, split ? "N2-08: ordinary Dry split matches JUCE output bits"
                                             : "N2-08: ordinary Dry allpass matches JUCE output bits");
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
    checkRequestBeforeProcessing<anamorph::MultibandWidth>();
    checkRequestBeforeProcessing<anamorph::SoloMonitor>();
    checkOrderedRecovery<anamorph::MultibandWidth>();
    checkOrderedRecovery<anamorph::SoloMonitor>();
    checkCorroboratedBanks<anamorph::MultibandWidth>();
    checkCorroboratedBanks<anamorph::SoloMonitor>();
    checkMonoCoefficients();
    checkBankRestart<anamorph::MultibandWidth>();
    checkBankRestart<anamorph::SoloMonitor>();
    checkRecoveryTargetAdmission<anamorph::MultibandWidth>();
    checkRecoveryTargetAdmission<anamorph::SoloMonitor>();
    checkGlideAdmission();
    checkCompanionCutoffAuthority();
    checkRestartRetainsHealthySplit<anamorph::MultibandWidth>();
    checkRestartRetainsHealthySplit<anamorph::SoloMonitor>();
    checkParkedDryRestart();
    checkDryCrossAlias();
    checkPairedDryValidation<false>();
    checkPairedDryValidation<true>();
    checkMatchingCutoffOrder();
    checkBankRestartRate<anamorph::MultibandWidth>();
    checkBankRestartRate<anamorph::SoloMonitor>();
    checkDirectReprepare<anamorph::MultibandWidth>();
    checkDirectReprepare<anamorph::SoloMonitor>();
    for (int lane : { 0, 1 })
    {
        for (float sign : { -1.f, 1.f })
            checkDryFadeOverflow (lane, sign);
        for (bool split : { false, true })
        {
            checkDryFiniteLastOutput (lane, split);
            checkDryUpstreamPreservation (lane, ! split);
        }
        checkDryAllpassBlockBoundary (lane);
        for (int count : { 1, 2, 7, 16 })
            checkDryDependentAllpass (lane, count);
        for (auto factor : { anamorph::OversampleFactor::Off, anamorph::OversampleFactor::x4 })
        {
            checkEngineDryAllpassBlockBoundary (lane, factor, false);
            checkEngineDryAllpassBlockBoundary (lane, factor, true);
            checkEngineDryRetirement (lane, factor, false);
            checkEngineDryRetirement (lane, factor, true);
        }
    }
}
}
