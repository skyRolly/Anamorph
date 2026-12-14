// Standalone test-only observer controls. Not a full DSP suite.
#include "test61_phase2_observer.h"
#include <cstdio>

int main()
{
    struct Case { std::uint32_t a, b; bool equal, unordered; };
    constexpr Case cases[] = {
        {0x4637d000u, 0x4637d000u, true, false},
        {0x4637cfffu, 0x4637d000u, false, false},
        {0xc637d000u, 0xc637d000u, true, false},
        {0xc637d001u, 0xc637d000u, false, false},
        {0x00000000u, 0x80000000u, true, false},
        {0x7f800000u, 0x7f800000u, true, false},
        {0xff800000u, 0x7f800000u, false, false},
        {0x7fc00001u, 0x4637d000u, false, true},
        {0x4637d000u, 0x7fc00001u, false, true},
    };
    for (const auto& c : cases)
    {
        const float a = std::bit_cast<float> (c.a), b = std::bit_cast<float> (c.b);
        test61_phase2::Observation s {};
        const bool branch = test61_phase2::anamorph_test61_phase2_compare (a, b, s);
        if (s.lhs != c.a || s.rhs != c.b || branch != c.equal
            || (s.zf != 0) != (c.equal || c.unordered)
            || (s.pf != 0) != c.unordered
            || (s.cf != 0) != (c.unordered || a < b)
            || branch != (a == b))
        {
            std::printf ("OBSERVER_CONTROL_FAIL lhs=%08x rhs=%08x zf=%u pf=%u cf=%u branch=%u\n",
                         s.lhs, s.rhs, s.zf, s.pf, s.cf, s.branchEqual);
            return 1;
        }
    }
    std::printf ("OBSERVER_CONTROL_PASS 9 exact-comparison cases\n");
    return 0;
}
