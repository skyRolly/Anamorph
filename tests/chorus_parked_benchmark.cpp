// Compiled ChorusEngine leaf timing; this is not a hosted callback or DAW test.
// A driver builds the same file against three immutable/current source trees.
#include "ChorusEngine.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

struct Case { int sampleRate, factor, block, instances, amount; };

int main (int argc, char** argv)
{
    if (argc != 5) return 2;
    const int round = std::atoi (argv[1]);
    const int iterations = std::atoi (argv[2]);
    const unsigned seed = (unsigned) std::strtoul (argv[3], nullptr, 10);
    const char* label = argv[4];
    if (round < 0 || iterations < 1) return 2;
    std::vector<Case> cases;
    for (const auto pair : { std::array<int, 2> { 48000, 1 }, std::array<int, 2> { 192000, 8 } })
        for (int block : { 64, 128 })
            for (int instances : { 1, 2, 4, 8 })
                for (int amount : { 0, 50, 100 })
                    cases.push_back ({ pair[0], pair[1], block, instances, amount });
    std::mt19937 generator (seed + (unsigned) round);
    std::shuffle (cases.begin(), cases.end(), generator);
    volatile float sink = 0.0f;
    for (const Case c : cases)
    {
        const int workSamples = c.block * c.factor;
        std::vector<anamorph::ChorusEngine> engines ((std::size_t) c.instances);
        std::vector<std::vector<float>> left ((std::size_t) c.instances, std::vector<float> ((std::size_t) workSamples));
        std::vector<std::vector<float>> right = left;
        std::vector<float> input ((std::size_t) workSamples);
        for (int n = 0; n < workSamples; ++n)
            input[(std::size_t) n] = (float) ((n * 97 % 1009) - 504) / 2048.0f;
        for (auto& engine : engines)
        {
            engine.prepare ((double) c.sampleRate * 8.0);
#ifdef CHORUS_REF8
            engine.setWorkingRate ((double) c.sampleRate * c.factor);
#else
            engine.setWorkingRate ((double) c.sampleRate * c.factor, c.sampleRate);
#endif
            engine.setRate (0.5f); engine.setDepth (0.5f);
            engine.setAmount ((float) c.amount / 100.0f); engine.snapToTargets();
        }
        for (int iteration = -64; iteration < iterations; ++iteration)
        {
            for (int i = 0; i < c.instances; ++i)
            {
                std::copy (input.begin(), input.end(), left[(std::size_t) i].begin());
                std::copy (input.begin(), input.end(), right[(std::size_t) i].begin());
            }
            const auto start = std::chrono::steady_clock::now();
            for (int i = 0; i < c.instances; ++i)
                engines[(std::size_t) i].processBlock (left[(std::size_t) i].data(),
                                                       right[(std::size_t) i].data(), workSamples);
            const auto stop = std::chrono::steady_clock::now();
            sink += left[0][0];
            if (iteration >= 0)
            {
                const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds> (stop - start).count();
                std::printf ("%d,%s,%d,%d,%d,%d,%d,%d,%lld\n", round, label,
                             c.sampleRate, c.factor, c.block, c.instances, c.amount,
                             iteration, (long long) ns);
            }
        }
    }
    return std::isfinite (sink) ? 0 : 3;
}
