// Linked only with a temporary instrumented ChorusEngine.cpp. Counters record
// actual cubic reads and control ticks; they do not enter production code.
#include "ChorusEngine.h"
#include <array>
#include <cstdio>
#include <limits>

namespace anamorph
{
int chorusWitnessCubicReads = 0;
int chorusWitnessTickCalls = 0;
struct ChorusResearchTestAccess
{
    static void tinyWet (ChorusEngine& c) { c.currentWet = std::numeric_limits<float>::denorm_min(); }
};
}

int main()
{
    using namespace anamorph;
    constexpr int samples = 128;
    for (int factor : { 1, 2, 4, 8 })
    {
        ChorusEngine engine;
        engine.prepare (48000.0 * 8); engine.setWorkingRate (48000.0 * factor, 48000.0);
        engine.setDepth (0.5f); engine.setRate (0.5f); engine.setAmount (0.0f); engine.snapToTargets();
        std::array<float, samples> l {}, r {};
        auto run = [&] (int reads, int ticks)
        {
            chorusWitnessCubicReads = chorusWitnessTickCalls = 0;
            engine.processBlock (l.data(), r.data(), samples);
            return chorusWitnessCubicReads == reads && chorusWitnessTickCalls == ticks;
        };
        if (! run (2 * samples, samples)) return 1;
        ChorusResearchTestAccess::tinyWet (engine);
        if (! run (2 * samples, samples)) return 2;
        engine.setAmount (1.0f); engine.snapToTargets();
        if (! run (4 * samples, factor * samples)) return 3;
        engine.setAmount (0.0f); // a nonzero wet glide is not parked yet
        if (! run (4 * samples, factor * samples)) return 4;
    }
    std::puts ("parked current reads and one tick only; active and gliding work retained");
    return 0;
}
