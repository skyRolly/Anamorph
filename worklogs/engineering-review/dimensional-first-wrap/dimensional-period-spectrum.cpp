#include "ChorusEngine.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>

namespace anamorph
{
struct ChorusResearchTestAccess
{
    static double phase (const ChorusEngine& engine) { return engine.phase; }
};
}

constexpr float rates[] { 0.40f, 0.50f, 0.62f, 0.75f };
constexpr double twoPi = 6.2831853071795864769;
using Chorus = anamorph::ChorusEngine;

std::unique_ptr<Chorus> makeEngine (int host, int factor, int mode, float amount)
{
    auto engine = std::make_unique<Chorus>();
    engine->prepare (host * factor);
    engine->setWorkingRate (host * factor, host);
    engine->setVoice (Chorus::Voice::Dimensional);
    engine->setDimMode (mode);
    engine->setAmount (amount);
    engine->snapToTargets();
    return engine;
}

int measurePeriods()
{
    std::puts ("host_hz,factor,working_hz,mode,target_hz,first_wrap_sample,oracle_sample,error_samples,measured_hz");
    bool passed = true;
    std::array<float, 4096> left {}, right {};
    for (int host : { 8000, 11025, 16000, 22050, 32000, 44100, 48000, 88200, 96000, 176400, 192000, 384000 })
        for (int factor : { 1, 2, 4, 8 })
            for (int mode = 1; mode <= 4; ++mode)
            {
                const int working = host * factor;
                const double rate = rates[mode - 1];
                const double period = working / rate;
                const int predicted = static_cast<int> (std::ceil (period));
                auto engine = makeEngine (host, factor, mode, 0.0f);
                double previous = 0.0;
                int position = 0;
                bool wrapped = false;
                while (position < 1.35 * period)
                {
                    const int count = std::clamp (static_cast<int> ((1.0 - previous) * period * 0.25), 1, 4096);
                    engine->processBlock (left.data(), right.data(), count);
                    position += count;
                    const double now = anamorph::ChorusResearchTestAccess::phase (*engine);
                    if (now < previous)
                    {
                        wrapped = count == 1;
                        break;
                    }
                    previous = now;
                }
                passed &= wrapped && std::abs (position - predicted) <= 1;
                std::printf ("%d,%d,%d,%d,%.9g,%d,%d,%d,%.9g\n", host, factor,
                    working, mode, rate, wrapped ? position : -1, predicted,
                    wrapped ? position - predicted : -1, wrapped ? double (working) / position : 0.0);
            }
    return passed ? 0 : 1;
}

int render (int host, int factor, int mode)
{
    const int working = host * factor;
    constexpr int block = 128, warmSeconds = 2, duration = 40, outputRate = 8000;
    if (mode < 1 || mode > 4 || working % outputRate != 0)
        return 2;
    const int stride = working / outputRate;
    auto engine = makeEngine (host, factor, mode, 0.75f);
    std::array<float, block> left {}, right {};
    for (int start = 0; start < (duration + warmSeconds) * working; start += block)
    {
        for (int i = 0; i < block; ++i)
        {
            const float sample = static_cast<float> (0.3 * std::sin (twoPi * 997.0 * (start + i) / working));
            left[i] = sample;
            right[i] = -0.5f * sample;
        }
        engine->processBlock (left.data(), right.data(), block);
        for (int i = 0; i < block; ++i)
        {
            const int position = start + i;
            if (position >= warmSeconds * working && position < (duration + warmSeconds) * working
                && position % stride == 0 && std::fwrite (&left[i], sizeof (float), 1, stdout) != 1)
                return 2;
        }
    }
    return 0;
}

int main (int argc, char** argv)
{
    if (argc == 2 && std::strcmp (argv[1], "periods") == 0)
        return measurePeriods();
    if (argc == 4)
        return render (std::atoi (argv[1]), std::atoi (argv[2]), std::atoi (argv[3]));
    return 2;
}
