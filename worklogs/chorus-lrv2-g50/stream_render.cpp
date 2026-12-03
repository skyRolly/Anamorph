// Nonshipping diagnostic. Renders the actual ChorusEngine streaming path.
// File I/O is in this executable's driver, never in the plugin audio thread.
#include "ChorusEngine.h"
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>

int main (int argc, char** argv)
{
    if (argc != 11)
    {
        std::cerr << "input.raw output.raw host_rate factor rate depth amount block reset_at voice\n";
        return 2;
    }
    const double fs = std::atof (argv[3]);
    const int factor = std::atoi (argv[4]);
    const float rate = (float) std::atof (argv[5]);
    const float depth = (float) std::atof (argv[6]);
    const float amount = (float) std::atof (argv[7]);
    const int block = std::atoi (argv[8]);
    const long resetAt = std::atol (argv[9]);
    const int voice = std::atoi (argv[10]); // 0=Chorus, 1..4=Dimensional
    if (fs <= 0 || (factor != 1 && factor != 2 && factor != 4 && factor != 8) || block < 1) return 2;
    std::ifstream in (argv[1], std::ios::binary | std::ios::ate);
    if (! in) return 3;
    const auto bytes = in.tellg();
    if (bytes < 0 || bytes % (2 * sizeof (float)) != 0) return 3;
    std::vector<float> interleaved ((size_t) bytes / sizeof (float));
    in.seekg (0); in.read (reinterpret_cast<char*> (interleaved.data()), bytes);
    if (! in) return 3;
    const size_t frames = interleaved.size() / 2;
    std::vector<float> l (frames), r (frames);
    for (size_t i = 0; i < frames; ++i) { l[i] = interleaved[2*i]; r[i] = interleaved[2*i+1]; }
    anamorph::ChorusEngine engine;
    engine.prepare (fs * 8);
#ifdef LRV2_REF8_BASELINE
    engine.setWorkingRate (fs * factor);
#else
    engine.setWorkingRate (fs * factor, fs);
#endif
    engine.setVoice (voice ? anamorph::ChorusEngine::Voice::Dimensional : anamorph::ChorusEngine::Voice::Chorus);
    if (voice) engine.setDimMode (voice);
    engine.setRate (rate); engine.setDepth (depth); engine.setAmount (amount); engine.snapToTargets();
    for (size_t i = 0; i < frames;)
    {
        if (resetAt >= 0 && i == (size_t) resetAt) { engine.reset(); engine.snapToTargets(); }
        size_t n = std::min ((size_t) block, frames - i);
        if (resetAt >= 0 && i < (size_t) resetAt) n = std::min (n, (size_t) resetAt - i);
        engine.processBlock (l.data() + i, r.data() + i, (int) n);
        i += n;
    }
    for (size_t i = 0; i < frames; ++i) { interleaved[2*i] = l[i]; interleaved[2*i+1] = r[i]; }
    std::ofstream out (argv[2], std::ios::binary);
    out.write (reinterpret_cast<const char*> (interleaved.data()), (std::streamsize) bytes);
    return out ? 0 : 4;
}
