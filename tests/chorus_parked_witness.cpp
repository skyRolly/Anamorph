// Compile against both the immutable approved source and the current source.
// The output contains every rendered sample and field-by-field persistent state
// snapshots; byte comparison is the oracle, including delay and FIR history.
#include "ChorusEngine.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>
#if defined(__SSE__)
#include <xmmintrin.h>
#endif

namespace anamorph
{
struct ChorusResearchTestAccess
{
    template <typename T> static bool put (std::FILE* file, const T& value)
    {
        return std::fwrite (&value, sizeof value, 1, file) == 1;
    }

    static bool snapshot (std::FILE* f, const ChorusEngine& c)
    {
        const int voice = static_cast<int> (c.voice);
        const unsigned char pending = c.snapDepthPending ? 1 : 0;
        return put (f, c.maxRate) && put (f, c.workingRate) && put (f, voice)
            && put (f, c.rateHz) && put (f, c.depth) && put (f, c.amount)
            && put (f, c.dimBaseMs) && put (f, c.dimDepthMs) && put (f, c.dimRateHz)
            && put (f, c.bufMask) && put (f, c.writeL) && put (f, c.writeR)
            && put (f, c.phase) && put (f, c.currentWet) && put (f, c.currentDepth)
            && put (f, pending) && put (f, c.chorusControl.phase)
            && put (f, c.chorusControl.stateL) && put (f, c.chorusControl.stateR)
            && put (f, c.chorusControl.readL) && put (f, c.chorusControl.readR)
            && std::fwrite (c.chorusWetL.data(), sizeof (float), c.chorusWetL.size(), f) == c.chorusWetL.size()
            && std::fwrite (c.chorusWetR.data(), sizeof (float), c.chorusWetR.size(), f) == c.chorusWetR.size()
            && put (f, c.chorusWetIndex) && put (f, c.chorusFactor)
            && put (f, c.chorusHostRate) && put (f, c.chorusBase)
            && put (f, c.chorusExtent) && put (f, c.chorusAlpha) && put (f, c.chorusPole)
            && std::fwrite (c.bufL.data(), sizeof (float), c.bufL.size(), f) == c.bufL.size()
            && std::fwrite (c.bufR.data(), sizeof (float), c.bufR.size(), f) == c.bufR.size();
    }

    static bool parked (const ChorusEngine& c)
    {
        const float smooth = 1.0f / (float) std::max (1.0, 0.01 * c.workingRate);
        const float next = c.currentWet + smooth * (c.amount - c.currentWet);
        return ! (std::abs (c.amount) > 0.0f)
            && (next == c.currentWet || ! (std::abs (c.currentWet) > 0.0f));
    }
};
}

static std::uint32_t randomBits (std::uint32_t& state)
{
    state ^= state << 13; state ^= state >> 17; state ^= state << 5;
    return state;
}

static bool render (anamorph::ChorusEngine& engine, std::FILE* file, int samples,
                    std::uint32_t& seed, bool automate, bool nonfinite = false)
{
    constexpr std::array<int, 12> sizes { 1, 3, 7, 32, 64, 127, 128, 256, 512, 1024, 2048, 4096 };
    std::array<float, 4096> left {}, right {};
    int written = 0, block = 0;
    while (written < samples)
    {
        const int count = std::min (sizes[(std::size_t) block % sizes.size()], samples - written);
        if (automate && block % 13 == 0)
        {
            engine.setDepth ((float) ((block / 13) % 5) * 0.25f);
            engine.setRate (block % 26 == 0 ? 0.05f : 5.0f);
        }
        for (int n = 0; n < count; ++n)
        {
            left[(std::size_t) n] = ((float) (randomBits (seed) & 65535u) / 32768.0f - 1.0f) * 0.4f;
            right[(std::size_t) n] = ((float) (randomBits (seed) & 65535u) / 32768.0f - 1.0f) * 0.4f;
        }
        if (nonfinite && written == 0)
        {
            left[0] = std::numeric_limits<float>::quiet_NaN();
            right[0] = std::numeric_limits<float>::infinity();

#ifdef ANAMORPH_WITNESS_CONDITIONED_INGRESS
            // In production the engine rejects these malformed raw inputs
            // before they reach the delay. The unchecked historic leaf trace
            // still runs separately with both original implementations.
            left[0] = right[0] = 0.0f;
#endif
        }
        engine.processBlock (left.data(), right.data(), count);
        if (std::fwrite (left.data(), sizeof (float), (std::size_t) count, file) != (std::size_t) count
            || std::fwrite (right.data(), sizeof (float), (std::size_t) count, file) != (std::size_t) count)
            return false;
        written += count;
        ++block;
    }
    return anamorph::ChorusResearchTestAccess::snapshot (file, engine);
}

static bool scenario (std::FILE* out, int fs, int factor, bool fast, std::uint32_t& seed)
{
    using Engine = anamorph::ChorusEngine;
    using Access = anamorph::ChorusResearchTestAccess;
    Engine engine;
    engine.prepare ((double) fs * 8.0);
    engine.setWorkingRate ((double) fs * factor, (double) fs);
    engine.setRate (0.5f); engine.setDepth (0.5f); engine.setAmount (0.0f);
    engine.snapToTargets();
    // Consume the deferred depth snap before changing the parked target, so a
    // frozen shared-depth trajectory cannot masquerade as a successful snap.
    if (! render (engine, out, 4, seed, false)) return false;
    if (! Access::parked (engine) || ! render (engine, out, fast ? 1024 : 8192, seed, true)) return false;

    // Re-engage without a snap: this preserves the existing smoothing path.
    engine.setAmount (0.75f); engine.setDepth (1.0f); engine.setRate (5.0f);
    if (! render (engine, out, 2048, seed, false)) return false;
    engine.setAmount (0.0f);
    // At the production flush-to-zero setting, a true nonzero-to-zero glide
    // reaches the existing fixpoint. The fast mutation run uses a later snap.
    if (! render (engine, out, fast ? 1024 : fs * factor, seed, false)) return false;
    if (fast) engine.snapToTargets();
    if (! Access::parked (engine)) return false;
    if (! render (engine, out, fast ? 1024 : fs * factor / 5, seed, true)) return false;
    engine.setAmount (0.6f); engine.setDepth (0.25f); engine.setRate (2.0f);
    if (! render (engine, out, 1024, seed, false)) return false;

    // Dimensional shares historical phase/depth and delay-line state.
    for (int mode = 1; mode <= 4; ++mode)
    {
        engine.setVoice (Engine::Voice::Dimensional); engine.setDimMode (mode);
        if (! render (engine, out, 512, seed, false)) return false;
    }
    engine.setVoice (Engine::Voice::Chorus); engine.setAmount (0.0f); engine.snapToTargets();
    const int nextFactor = factor == 8 ? 1 : factor * 2;
    engine.setWorkingRate ((double) fs * nextFactor, (double) fs);
    if (! render (engine, out, 1024, seed, true)) return false;
    engine.setWorkingRate ((double) fs * factor, (double) fs);
    engine.setRate (std::numeric_limits<float>::quiet_NaN());
    engine.setDepth (std::numeric_limits<float>::infinity());
#ifdef ANAMORPH_WITNESS_CONDITIONED_INGRESS
    // The registered Amount resolver repairs an unusable value to its default.
    engine.setAmount (0.0f);
#else
    engine.setAmount (std::numeric_limits<float>::quiet_NaN());
#endif
    engine.snapToTargets();
    if (! render (engine, out, 1024, seed, false, true)) return false;
    engine.reset(); engine.setRate (0.5f); engine.setDepth (0.5f);
    engine.setAmount (1.0f); engine.snapToTargets();
    return render (engine, out, 2048, seed, false);
}

int main (int argc, char** argv)
{
    if (argc < 2 || argc > 3) return 2;
    const bool fast = argc == 3 && std::strcmp (argv[2], "--fast") == 0;
    if (argc == 3 && ! fast) return 2;
#if defined(__SSE__)
    _mm_setcsr (_mm_getcsr() | 0x8040u); // production FTZ/DAZ behavior on x86
#endif
    std::FILE* out = std::fopen (argv[1], "wb");
    if (out == nullptr) return 3;
    std::uint32_t seed = 0x71345a29u;
    bool ok = true;
    for (int fs : { 8000, 11025, 16000, 22050, 32000, 44100, 48000, 88200, 96000, 176400, 192000, 384000 })
        for (int k : { 1, 2, 4, 8 })
            if ((! fast || (fs == 48000 && k == 8)) && ! scenario (out, fs, k, fast, seed)) ok = false;
    if (std::fclose (out) != 0) ok = false;
    return ok ? 0 : 4;
}
