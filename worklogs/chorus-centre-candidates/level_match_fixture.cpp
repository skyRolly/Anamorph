#include <juce_dsp/juce_dsp.h>
#include "dsp/AnamorphEngine.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <memory>
#include <vector>

int main()
{
    juce::ScopedNoDenormals noDenormals;
    constexpr double sr = 48000.0;
    constexpr int block = 256;
    constexpr int blocksPerSec = 188;
    constexpr int edit = 1034;
    juce::Random rng (6901);
    std::vector<float> noise ((edit + 1) * block * 2);
    for (size_t i = 0; i < noise.size(); i += 2)
    {
        const float v = rng.nextFloat() - 0.5f;
        const float w = rng.nextFloat() - 0.5f;
        noise[i] = 0.3f * v;
        noise[i + 1] = 0.3f * (0.6f * v + 0.2f * w);
    }

    for (const double hz : { 150.0, 165.0, 170.0, 175.0, 180.0, 185.0, 190.0, 210.0, 250.0, 375.0 })
    {
        const auto run = [&] (float depth, bool depthEdit)
        {
            using namespace anamorph;
            auto engine = std::make_unique<AnamorphEngine>();
            EngineParameters p;
            p.algorithm = Algorithm::Chorus;
            p.algoAmount = 0.5f;
            p.width = 1.0f;
            p.driveDb = 8.0f;
            p.autoGainMatch = true;
            p.chorusRate = 5.0f;
            p.chorusDepth = depth;
            engine->primeParameters (p);
            engine->prepare (sr, block);
            engine->setParameters (p);
            juce::AudioBuffer<float> audio (2, block);
            std::array<float, edit + 1> published {};
            for (int b = 0; b <= edit; ++b)
            {
                if (depthEdit && b == edit)
                    p.chorusDepth = 0.0f;
                engine->setParameters (p);
                for (int i = 0; i < block; ++i)
                {
                    const auto frame = (size_t) (b * block + i);
                    audio.setSample (0, i, noise[frame * 2]);
                    audio.setSample (1, i, noise[frame * 2 + 1]
                        + 0.5f * (float) std::sin (2.0 * juce::MathConstants<double>::pi * hz * (double) frame / sr));
                }
                engine->process (audio);
                published[(size_t) b] = engine->getMatchGainDb();
            }
            return published;
        };
        const auto live = run (0.5f, true);
        const auto fresh = run (0.0f, false);
        float move = 0.0f;
        for (int b = edit - blocksPerSec / 2; b < edit; ++b)
            move = std::max (move, std::abs (live[(size_t) b] - live[edit - 1]));
        std::printf ("%5.1f Hz, moved %.5f, behind %.5f dB\n", hz, (double) move,
                     (double) std::abs (live[edit] - fresh[edit]));
    }
}
