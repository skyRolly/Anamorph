#include "ChorusEngine.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <string_view>
#include <vector>

namespace
{
void clock (int fs, int block, float rate)
{
    // An independent numerical projection of the stored phase versus the
    // double-rotation step. Input/output ramp captures check the actual module.
    const float fstep = rate / static_cast<float> (fs);
    float phase = 0;
    int firstWrap = 0;
    double worstDelayUs = 0;
    double peakErrorTurns = 0;
    for (int start = 0; firstWrap == 0; start += block)
    {
        const double exact = static_cast<double> (phase) + block * static_cast<double> (fstep);
        for (int n = 0; n < block; ++n)
        {
            phase += fstep;
            if (phase >= 1)
            {
                phase -= 1;
                if (firstWrap == 0)
                    firstWrap = start + n + 1;
            }
        }
        const double delta = std::remainder (phase - exact, 1.);
        peakErrorTurns = std::max (peakErrorTurns, std::abs (delta));
        for (double phi : { 0., .25 })
        {
            const auto a = 2*std::numbers::pi_v<double> * (phase + phi);
            const auto b = 2*std::numbers::pi_v<double> * (exact + phi);
            worstDelayUs = std::max (worstDelayUs, 3500 * std::abs (std::sin (a) - std::sin (b)));
        }
    }
    std::cout << fs << ',' << block << ',' << rate << ',' << static_cast<double> (fs)/firstWrap
              << ',' << peakErrorTurns << ',' << worstDelayUs << '\n';
}

void cost (int factor, int hostBlock, float amount, bool dim)
{
    using steady_clock = std::chrono::steady_clock;
    constexpr int baseRate = 48000;
    constexpr int repetitions = 7;
    constexpr int blocks = 5120;
    const int frames = hostBlock * factor;
    std::vector<float> inL (frames), inR (frames), l (frames), r (frames);
    for (int i = 0; i < frames; ++i)
    {
        inL[i] = .2f * std::sin (.17f * static_cast<float> (i));
        inR[i] = .2f * std::cos (.17f * static_cast<float> (i));
    }
    std::array<double, repetitions> ns {};
    double witness = 0;
    for (int run = 0; run < repetitions; ++run)
    {
        anamorph::ChorusEngine chorus;
        chorus.prepare (baseRate * 8);
        chorus.setWorkingRate (baseRate * factor);
        chorus.setRate (.5f);
        chorus.setDepth (.5f);
        chorus.setAmount (amount);
        if (dim)
            chorus.setVoice (anamorph::ChorusEngine::Voice::Dimensional);
        chorus.snapToTargets();
        auto duration = steady_clock::duration::zero();
        for (int b = -128; b < blocks; ++b)
        {
            std::copy (inL.begin(), inL.end(), l.begin());
            std::copy (inR.begin(), inR.end(), r.begin());
            const auto start = steady_clock::now();
            chorus.processBlock (l.data(), r.data(), frames);
            const auto elapsed = steady_clock::now() - start;
            if (b >= 0)
                duration += elapsed;
            witness += l[static_cast<std::size_t> (b + 128) % l.size()];
        }
        ns[static_cast<std::size_t> (run)] =
            std::chrono::duration<double, std::nano> (duration).count()/ (blocks*frames);
    }
    std::sort (ns.begin(), ns.end());
    std::cout << (dim ? "Dimensional" : "Chorus") << ',' << factor << ',' << hostBlock << ',' << amount
              << ',' << ns.front() << ',' << ns[repetitions/2] << ',' << ns.back() << ',' << witness;
    for (auto value : ns)
        std::cout << ',' << value;
    std::cout << '\n';
}
}

int main (int argc, char** argv)
{
    std::cout << std::setprecision (10);
    if (argc == 2 && std::string_view (argv[1]) == "cost")
    {
        std::cout << "voice,factor,host_block,amount,min,median,max,witness,rep1,rep2,rep3,rep4,rep5,rep6,rep7\n";
        for (int factor : { 1, 8 })
        {
            cost (factor, 128, 0., false);
            cost (factor, 128, .5, false);
            cost (factor, 128, .5, true);
        }
    }
    else
    {
        std::cout << "working_sr,working_block,set_rate,first_cycle_hz,worst_reseed_turns,worst_reseed_delay_us_d3p5\n";
        for (const auto& rig : { std::array { 48000, 32 }, { 48000, 512 }, { 384000, 1024 }, { 1536000, 4096 } })
            for (float rate : { .05f, .5f, 5.f })
                clock (rig[0], rig[1], rate);
    }
}
