#include <juce_dsp/juce_dsp.h>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

int main()
{
    using Os = juce::dsp::Oversampling<float>;
    constexpr int block = 64;
    juce::ScopedNoDenormals noDenormals;
    const auto matches = [] (int bad, int sameBefore, int sameAfter, bool recovered) {
        return bad == block && sameBefore == block && sameAfter == 0 && recovered;
    };
    int failures = ! matches (block, block, 0, true)
                 || matches (block - 1, block, 0, true)
                 || matches (block, block - 1, 0, true)
                 || matches (block, block, 1, true)
                 || matches (block, block, 0, false);
    for (std::size_t log2Factor : { 1u, 2u, 3u })
    {
        Os fault (2, log2Factor, Os::filterHalfBandPolyphaseIIR, true, true);
        Os good (2, log2Factor, Os::filterHalfBandPolyphaseIIR, true, true);
        fault.initProcessing (block);
        good.initProcessing (block);
        juce::AudioBuffer<float> a (2, block), b (2, block);
        int frame = 0;
        const auto process = [&] (bool inject) {
            for (int i = 0; i < block; ++i, ++frame)
                for (int lane = 0; lane < 2; ++lane)
                {
                    const auto value = static_cast<float> (.41 * std::sin (.014 * frame + lane));
                    b.setSample (lane, i, value);
                    a.setSample (lane, i, inject && lane == 0 && i == 7
                        ? std::numeric_limits<float>::infinity() : value);
                }
            auto affected = juce::dsp::AudioBlock<float> (a);
            auto peer = juce::dsp::AudioBlock<float> (b);
            fault.processSamplesUp (affected);
            fault.processSamplesDown (affected);
            good.processSamplesUp (peer);
            good.processSamplesDown (peer);
        };
        for (int i = 0; i < 10; ++i) process (false);
        process (true);
        process (false);
        int bad = 0, sameBefore = 0, sameAfter = 0;
        for (int i = 0; i < block; ++i)
        {
            bad += ! std::isfinite (a.getSample (0, i));
            sameBefore += juce::exactlyEqual (a.getSample (1, i), b.getSample (1, i));
        }
        fault.reset();
        process (false);
        bool recovered = true;
        for (int i = 0; i < block; ++i)
        {
            recovered &= std::isfinite (a.getSample (0, i));
            sameAfter += juce::exactlyEqual (a.getSample (1, i), b.getSample (1, i));
        }
        std::printf ("OS=%zu invalid_left_next_block=%d exact_right_before_reset=%d exact_right_after_reset=%d left_recovered=%d\n",
                     std::size_t (1) << log2Factor, bad, sameBefore, sameAfter, recovered);
        failures += ! matches (bad, sameBefore, sameAfter, recovered);
    }
    return failures != 0;
}
