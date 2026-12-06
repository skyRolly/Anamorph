#pragma once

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

static void test()
{
    std::puts ("N2-08: LR4 intermediate arithmetic and affected-lane recovery");
    for (bool split : { false, true })
    {
        auto prepared = [] {
            Filter f;
            f.prepare (48000.);
            f.setCutoffFrequency (17851.238f);
            return f;
        };
        Filter filter = prepared();
        const auto process = [split] (Filter& f, int channel, float x)
        {
            std::array<float, 2> out {};
            if (split)
                f.processSample (channel, x, out[0], out[1]);
            else
                out[1] = f.processSampleAllpass (channel, x);
            return out;
        };
        process (filter, 1, .31f);
        const auto control = filter;
        const auto first = process (filter, 0, .475f * limit);
        const auto expected = calculate (filter, .15f, split);
        const auto finite = process (filter, 0, .15f);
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
        auto upstream = control;
        const auto before = state (upstream, 0);
        check (! std::isfinite (process (upstream, 0, std::numeric_limits<float>::infinity())[1])
                && before == state (upstream, 0) && state (upstream, 1) == state (control, 1),
               "N2-08: invalid upstream input remains observable without poisoning LR4 state");
    }
}
}
