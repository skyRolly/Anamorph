#pragma once

namespace dimensional_clock_tests
{
using Engine = anamorph::ChorusEngine;
using Access = anamorph::ChorusResearchTestAccess;
constexpr float nominal[] { .40f, .50f, .62f, .75f };

static void test()
{
    std::puts ("Dimensional: rate, partition, reset and parked clock");
    constexpr double twoPi = 6.2831853071795864769;
    constexpr std::array<int, 8> lengths { 1, 7, 32, 63, 128, 257, 1024, 4096 };
    std::array<float, 4096> left {}, right {}, splitLeft {}, splitRight {};
    for (int host : { 8000, 11025, 16000, 22050, 32000, 44100, 48000, 88200, 96000, 176400, 192000, 384000 })
        for (int factor : { 1, 2, 4, 8 })
            for (int mode = 1; mode <= 4; ++mode)
            {
                const int rate = host * factor;
                const long double nominalRate = nominal[mode - 1];
                const long double firstPeriod = rate / nominalRate;
                Engine fixed;
                const auto initialise = [&] (Engine& engine, float amount)
                {
                    engine.prepare (rate);
                    engine.setWorkingRate (rate, host);
                    engine.setVoice (Engine::Voice::Dimensional);
                    engine.setDimMode (mode);
                    engine.setAmount (amount);
                    engine.snapToTargets();
                };
                initialise (fixed, 0.f);
                // The high-rate stress cells cross the wrap eight times. The
                // remaining cells sample the early section of the first cycle.
                const int periods = host == 192000 && factor == 8 ? 8 : 0;
                const int ticks = periods != 0 ? static_cast<int> (firstPeriod * periods) + 1
                                               : std::min (rate / 4, 8192);
                for (int n = 0; n < ticks;)
                {
                    const int count = std::min (4096, ticks - n);
                    fixed.processBlock (left.data(), right.data(), count);
                    n += count;
                }
                const long double turns = ticks * nominalRate / rate;
                const long double phase = turns - std::floor (turns);
                const double error = std::abs (Access::dimensionalClock (fixed) - static_cast<double> (phase));
                check (error < 2.0e-8, "Dimensional: carried clock against the independent time formula");
                if (periods != 0)
                    std::printf ("  %.2f Hz, %d working Hz, %d periods: %.10g turns error\n",
                                 double (nominalRate), rate, periods, error);

                Engine varied;
                initialise (fixed, .85f);
                initialise (varied, .85f);
                double peak = 0.;
                for (int n = 0; n < 4096 * 7; n += 4096)
                {
                    for (std::size_t j = 0; j < left.size(); ++j)
                    {
                        left[j] = static_cast<float> (.47 * std::sin (twoPi * 997. * (n + static_cast<double> (j)) / rate));
                        right[j] = -.31f * left[j];
                    }
                    splitLeft = left;
                    splitRight = right;
                    fixed.processBlock (left.data(), right.data(), 4096);
                    for (std::size_t b = 0, j = 0; j < left.size(); ++b)
                    {
                        const auto count = std::min (std::size_t (lengths[b % lengths.size()]), left.size() - j);
                        varied.processBlock (splitLeft.data() + j, splitRight.data() + j, static_cast<int> (count));
                        j += count;
                    }
                    for (std::size_t j = 0; j < left.size(); ++j)
                        peak = std::max ({ peak, std::abs (double (splitLeft[j]) - left[j]),
                                          std::abs (double (splitRight[j]) - right[j]) });
                }
                check (peak < 2.0e-5, "Dimensional: oscillator and carried phase stay consistent across partitions");
                check (Access::bitsEqual (Access::dimensionalClock (fixed), Access::dimensionalClock (varied)),
                       "Dimensional: equal sample counts leave the same carried phase");
                fixed.reset();
                check (Access::dimensionalClock (fixed) == 0, "Dimensional: reset clears the carried phase");
                varied.prepare (rate);
                check (Access::dimensionalClock (varied) == 0, "Dimensional: re-prepare clears the carried phase");
            }
}
}
