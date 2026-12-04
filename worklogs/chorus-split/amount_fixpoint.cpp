// Reproduce the candidate's float Amount convergence and parked module identity.
#include "ChorusEngine.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace anamorph {
struct ChorusResearchTestAccess {
    static float wet (const ChorusEngine& c) noexcept { return c.currentWet; }
};
}

int main()
{
    anamorph::ChorusEngine c;
    c.prepare (48000.0);
    c.setWorkingRate (48000.0, 48000.0);
    c.setRate (0.5f);
    c.setDepth (0.5f);
    c.setAmount (1.0f);
    c.snapToTargets();
    c.setAmount (0.5f);
    std::array<float, 128> l {}, r {};
    for (int i = 0; i < 100; ++i)
        c.processBlock (l.data(), r.data(), (int) l.size());
    const float wet = anamorph::ChorusResearchTestAccess::wet (c);
    const float direct = 1.0f - wet;
    std::printf ("settled wet %.10f direct %.10f\n", wet, direct);
    if (std::abs (direct - 0.4999856948852539f) > 1.0e-7f) return 1;

    c.setAmount (0.0f);
    c.snapToTargets();
    for (size_t i = 0; i < l.size(); ++i) {
        l[i] = std::sin ((float) i * 0.173f) * 0.25f;
        r[i] = std::cos ((float) i * 0.137f) * 0.25f;
    }
    const auto originalL = l, originalR = r;
    c.processBlock (l.data(), r.data(), (int) l.size());
    if (std::memcmp (l.data(), originalL.data(), sizeof(l)) != 0
        || std::memcmp (r.data(), originalR.data(), sizeof(r)) != 0) return 2;
    std::puts ("parked module boundary: bit-identical for the finite test vectors");
    return 0;
}
