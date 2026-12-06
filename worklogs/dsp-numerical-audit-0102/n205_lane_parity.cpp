#include "LaneOversampling.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>

int main()
{
    using Old = juce::dsp::Oversampling<float>;
    using New = anamorph::LaneOversampling;
    juce::ScopedNoDenormals noDenormals;
    constexpr int maximum = 128;
    int comparisons = 0, failures = 0;
    const auto check = [&] (bool condition) { ++comparisons; failures += ! condition; };
    const auto equal = [] (const float* a, const float* b, size_t n) { return std::memcmp (a, b, n * sizeof (float)) == 0; };
    for (size_t log2Factor : { 1u, 2u, 3u })
    {
        Old original (2, log2Factor, Old::filterHalfBandPolyphaseIIR, true, true);
        New candidate (log2Factor);
        original.initProcessing (maximum);
        candidate.initProcessing (maximum);
        check (juce::exactlyEqual (candidate.getLatencyInSamples(), original.getLatencyInSamples()));
        juce::AudioBuffer<float> a (2, maximum), b (2, maximum);
        int t = 0;
        for (int j = 0; j < 100; ++j)
        {
            if (j == 42) { original.reset(); candidate.reset(); }
            const int n = 1 + (31 * j) % maximum;
            for (int i = 0; i < n; ++i, ++t)
                for (int channel : { 0, 1 })
                {
                    const auto x = static_cast<float> (.5 * std::sin (.033 * t + channel));
                    a.setSample (channel, i, x);
                    b.setSample (channel, i, x);
                }
            auto outA = New::Block (a).getSubBlock (0, size_t (n));
            auto outB = New::Block (b).getSubBlock (0, size_t (n));
            auto upA = original.processSamplesUp (outA);
            auto upB = candidate.processSamplesUp (outB);
            const auto samples = upA.getNumSamples();
            check (samples == upB[0].getNumSamples() && samples == upB[1].getNumSamples());
            if (j <= 85)
                check (equal (upA.getChannelPointer (0), upB[0].getChannelPointer (0), samples));
            check (equal (upA.getChannelPointer (1), upB[1].getChannelPointer (0), samples));
            for (size_t i = 0; i < samples; ++i)
            {
                const auto stereo = [i] (float* l, float* r) {
                    const float mid = (l[i] + r[i]) * .25f;
                    l[i] = std::tanh (l[i] + mid);
                    r[i] = std::tanh (r[i] + mid);
                };
                stereo (upA.getChannelPointer (0), upA.getChannelPointer (1));
                stereo (upB[0].getChannelPointer (0), upB[1].getChannelPointer (0));
            }
            if (j == 85)
            {
                // Inject a bad working sample into the Candidate only. Reset
                // the actual affected filter without touching its valid peer.
                upB[0].getChannelPointer (0)[0] = std::numeric_limits<float>::quiet_NaN();
            }
            if (j > 85)
                std::memcpy (upB[1].getChannelPointer (0), upA.getChannelPointer (1), samples * sizeof (float));
            original.processSamplesDown (outA);
            candidate.processSamplesDown (outB);
            check (equal (a.getReadPointer (1), b.getReadPointer (1), size_t (n)));
            if (j < 85)
                check (equal (a.getReadPointer (0), b.getReadPointer (0), size_t (n)));
            if (j == 85)
            {
                check (! std::isfinite (b.getSample (0, n - 1)));
                candidate.resetLane (0);
            }
            if (j > 85)
                for (int i = 0; i < n; ++i)
                    check (std::isfinite (b.getSample (0, i)));
        }
        std::printf ("factor=%zu latency=%g\n", size_t (1) << log2Factor, candidate.getLatencyInSamples());
    }
    std::printf ("%d comparisons, %d failures\n", comparisons, failures);
    return failures != 0;
}
