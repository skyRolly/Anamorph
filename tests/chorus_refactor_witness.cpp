// Offline same-toolchain output witness for the supported Chorus/Dimensional voices.
// Compile once with each source tree; compare the resulting binary output files.
#include "ChorusEngine.h"
#include <array>
#include <cstdint>
#include <cstdio>
#include <vector>

static std::uint32_t randomBits (std::uint32_t& state)
{
    state ^= state << 13; state ^= state >> 17; state ^= state << 5;
    return state;
}

int main (int argc, char** argv)
{
    if (argc != 2) return 2;
    std::FILE* out = std::fopen (argv[1], "wb");
    if (out == nullptr) return 3;
    const std::array<int, 4> rates { 44100, 48000, 96000, 192000 };
    const std::array<int, 4> factors { 1, 2, 4, 8 };
    const std::array<int, 5> blocks { 32, 64, 128, 256, 512 };
    std::uint32_t seed = 0x71345a29u;
    for (int fs : rates)
        for (int k : factors)
            for (int scenario = 0; scenario < 7; ++scenario)
            {
                anamorph::ChorusEngine engine;
                engine.prepare ((double) fs * 8.0);
                engine.setWorkingRate ((double) fs * k, (double) fs);
                engine.setVoice (scenario >= 1 && scenario <= 4
                    ? anamorph::ChorusEngine::Voice::Dimensional : anamorph::ChorusEngine::Voice::Chorus);
                engine.setDimMode (scenario >= 1 && scenario <= 4 ? scenario : 2);
                engine.setAmount (scenario == 5 ? 0.0f : 0.5f);
                engine.setDepth (0.5f);
                engine.setRate (0.5f);
                engine.snapToTargets();
                for (int block = 0; block < 30; ++block)
                {
                    const int n = blocks[(std::size_t) block % blocks.size()];
                    if (scenario != 5 && block % 5 == 0)
                    {
                        engine.setAmount ((float) ((block / 5) % 5) * 0.25f);
                        engine.setDepth ((float) ((block / 5 + 2) % 5) * 0.25f);
                        engine.setRate (block % 10 == 0 ? 0.05f : 5.0f);
                    }
                    if (scenario == 6 && block % 7 == 0)
                    {
                        engine.setVoice (block % 14 == 0 ? anamorph::ChorusEngine::Voice::Dimensional
                                                        : anamorph::ChorusEngine::Voice::Chorus);
                        engine.setDimMode (1 + (block / 7) % 4);
                    }
                    if (block == 13) { engine.reset(); engine.snapToTargets(); }
                    std::vector<float> l ((std::size_t) n), r ((std::size_t) n);
                    for (int i = 0; i < n; ++i)
                    {
                        l[(std::size_t) i] = ((float) (randomBits (seed) & 65535u) / 32768.0f - 1.0f) * 0.4f;
                        r[(std::size_t) i] = ((float) (randomBits (seed) & 65535u) / 32768.0f - 1.0f) * 0.4f;
                    }
                    engine.processBlock (l.data(), r.data(), n);
                    if (std::fwrite (l.data(), sizeof(float), l.size(), out) != l.size()
                        || std::fwrite (r.data(), sizeof(float), r.size(), out) != r.size()) return 4;
                }
            }
    return std::fclose (out) == 0 ? 0 : 5;
}
