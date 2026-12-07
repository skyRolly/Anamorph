#pragma once

// Test-only witness for the reviewed LRV2-G50 topology. The historical
// chorus_centre_tests.h remains intact as the REF8 fixture and is not valid for
// this different, owner-approved topology.
#include "dsp/ChorusEngine.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

namespace anamorph
{
struct ChorusResearchTestAccess
{
    static double phase (const ChorusEngine& c) { return c.chorusControl.phase; }
    static double dimensionalClock (const ChorusEngine& c) { return c.phase; }
    static double s (const ChorusEngine& c, int ch) { return ch ? c.chorusControl.stateR : c.chorusControl.stateL; }
    static double q (const ChorusEngine& c, int ch) { return ch ? c.chorusControl.readR : c.chorusControl.readL; }
    static double base (const ChorusEngine& c) { return c.chorusBase; }
    static int size (const ChorusEngine& c) { return c.bufMask + 1; }
    template <typename T> static bool bitsEqual (const T& a, const T& b)
    {
        return std::memcmp (&a, &b, sizeof a) == 0;
    }
    static bool sameWarmHistory (const ChorusEngine& a, const ChorusEngine& b)
    {
        return a.bufL.size() == b.bufL.size() && a.bufR.size() == b.bufR.size()
            && std::memcmp (a.bufL.data(), b.bufL.data(), a.bufL.size() * sizeof (float)) == 0
            && std::memcmp (a.bufR.data(), b.bufR.data(), a.bufR.size() * sizeof (float)) == 0
            && a.bufMask == b.bufMask && a.writeL == b.writeL && a.writeR == b.writeR
            && bitsEqual (a.phase, b.phase) && bitsEqual (a.currentDepth, b.currentDepth)
            && a.snapDepthPending == b.snapDepthPending && a.voice == b.voice
            && bitsEqual (a.rateHz, b.rateHz) && bitsEqual (a.depth, b.depth)
            && bitsEqual (a.chorusControl.phase, b.chorusControl.phase)
            && bitsEqual (a.chorusControl.stateL, b.chorusControl.stateL)
            && bitsEqual (a.chorusControl.stateR, b.chorusControl.stateR)
            && bitsEqual (a.chorusControl.readL, b.chorusControl.readL)
            && bitsEqual (a.chorusControl.readR, b.chorusControl.readR)
            && std::memcmp (a.chorusWetL.data(), b.chorusWetL.data(), a.chorusWetL.size() * sizeof (float)) == 0
            && std::memcmp (a.chorusWetR.data(), b.chorusWetR.data(), a.chorusWetR.size() * sizeof (float)) == 0
            && a.chorusWetIndex == b.chorusWetIndex && a.chorusFactor == b.chorusFactor
            && bitsEqual (a.chorusHostRate, b.chorusHostRate)
            && bitsEqual (a.chorusBase, b.chorusBase) && bitsEqual (a.chorusExtent, b.chorusExtent)
            && bitsEqual (a.chorusAlpha, b.chorusAlpha) && bitsEqual (a.chorusPole, b.chorusPole);
    }
};
}

namespace lrv2_g50_tests
{
struct State { double phase = 0, s[2] = {}, q[2] = {}; };
inline bool sameFloat (float a, float b) { return std::memcmp (&a, &b, sizeof a) == 0; }

inline void tick (State& st, double depth, double rate, double fs, int k)
{
    const double tri = 1.0 - std::abs (2.0 * st.phase - 1.0);
    const double extent = k * 1000.0 * fs / 44100.0 * depth;
    const double alpha = 1.0 - std::pow (0.999, 1.0 / k);
    const double target[] = { extent * tri, extent * (1.0 - tri) };
    for (int ch = 0; ch < 2; ++ch)
    {
        st.s[ch] = st.s[ch] * (1.0 - alpha) + target[ch] * alpha;
        st.q[ch] += std::max (-0.5, std::min (0.5, st.s[ch] - st.q[ch]));
    }
    st.phase += rate / (fs * k);
    if (st.phase >= 1.0) st.phase -= std::floor (st.phase);
}

inline float sample (const std::vector<float>& source, double position, int available, bool& causal)
{
    const int base = (int) std::floor (position);
    const double x = position - base;
    double sum = 0;
    for (int node = -1; node <= 2; ++node)
    {
        const int index = base + node;
        causal = causal && index <= available;
        double weight = 1;
        for (int other = -1; other <= 2; ++other)
            if (other != node) weight *= (x - other) / (node - other);
        if (index >= 0 && index < (int) source.size()) sum += source[(size_t) index] * weight;
    }
    return (float) sum;
}

inline void test()
{
    std::printf ("ADR-0079: LRV2-G50 guarded streaming and causal wet FIR\n");
    bool trajectory = true, positive = true, bounds = true, causal = true, audio = true;
    bool guardEngaged = false, catchup = false;
    for (const double fs : { 44100.0, 48000.0, 96000.0, 192000.0 })
        for (const int k : { 1, 2, 4, 8 })
        {
            constexpr int count = 6000;
            anamorph::ChorusEngine engine;
            engine.prepare (fs * 8.0);
            engine.setWorkingRate (fs * k, fs);
            engine.setAmount (1.0f); engine.snapToTargets();
            std::vector<float> l ((size_t) count), r ((size_t) count);
            for (int n = 0; n < count; ++n)
            {
                l[(size_t) n] = 0.1f * std::sin ((float) n * 0.071f);
                r[(size_t) n] = 0.1f * std::cos ((float) n * 0.053f);
            }
            State expected;
            std::array<float, 8> historyL {}, historyR {};
            const double base = k * (std::floor (100.0 * fs / 44100.0) + 2.0);
            bounds = bounds && std::abs (anamorph::ChorusResearchTestAccess::base (engine) - base) < 1e-12
                && base + k * 1000.0 * fs / 44100.0 + 3 < anamorph::ChorusResearchTestAccess::size (engine);
            for (int n = 0; n < count; ++n)
            {
                const float rate = n < 2000 ? 0.05f : (n < 4000 ? 5.0f : 0.5f);
                const float depth = n < 2000 ? 1.0f : (n < 4000 ? 0.0f : 0.5f);
                engine.setRate (rate); engine.setDepth (depth);
                float left = l[(size_t) n], right = r[(size_t) n];
                const double oldL = expected.q[0], oldR = expected.q[1];
                const float wetL = sample (l, n - base - oldL, n, causal);
                const float wetR = sample (r, n - base - oldR, n, causal);
                tick (expected, depth, rate, fs, k);
                State forecast = expected;
                for (int j = 1; j < k; ++j) tick (forecast, depth, rate, fs, k);
                const float futureL = sample (l, n + k - base - forecast.q[0], n, causal);
                const float futureR = sample (r, n + k - base - forecast.q[1], n, causal);
                const int idx = n % k;
                const float wantL = 0.125f * historyL[(size_t) idx] + 0.75f * wetL + 0.125f * futureL;
                const float wantR = 0.125f * historyR[(size_t) idx] + 0.75f * wetR + 0.125f * futureR;
                historyL[(size_t) idx] = wetL; historyR[(size_t) idx] = wetR;
                engine.processBlock (&left, &right, 1);
                audio = audio && std::abs (left - wantL) < 1.0e-6f && std::abs (right - wantR) < 1.0e-6f;
                trajectory = trajectory && std::abs (anamorph::ChorusResearchTestAccess::phase (engine) - expected.phase) < 1e-11;
                for (int ch = 0; ch < 2; ++ch)
                {
                    const double q = anamorph::ChorusResearchTestAccess::q (engine, ch);
                    const double s = anamorph::ChorusResearchTestAccess::s (engine, ch);
                    const double old = ch ? oldR : oldL;
                    trajectory = trajectory && std::abs (q - expected.q[ch]) < 1e-8 && std::abs (s - expected.s[ch]) < 1e-8;
                    positive = positive && 1.0 - (q - old) >= 0.5 - 1e-10 && 1.0 - (q - old) <= 1.5 + 1e-10;
                    if (std::abs (s - q) > 1.0) guardEngaged = true;
                    if (n > 4000 && std::abs (s - q) < 1e-8) catchup = true;
                }
            }
        }
    check (trajectory, "LRV2-G50 control state and once-only advancement match an independent recurrence");
    check (positive && guardEngaged && catchup, "LRV2-G50 guard engages, catches up and keeps positive source-time movement");
    check (bounds && causal, "LRV2-G50 cubic and bounded future reads fit preallocated, already-written history");
    check (audio, "LRV2-G50 actual output matches independent centered-FIR streaming witness");

    // Park one engine and let a second render wet throughout. After snapping
    // the parked engine on, both must expose the same warm delay/FIR/control
    // history. Digital input remains bit-identical throughout the parked run.
    anamorph::ChorusEngine idle, warm;
    idle.prepare (48000.0 * 8); warm.prepare (48000.0 * 8);
    idle.setWorkingRate (48000.0); warm.setWorkingRate (48000.0);
    idle.setRate (0.5f); warm.setRate (0.5f);
    idle.setDepth (0.5f); warm.setDepth (0.5f);
    idle.setAmount (0.0f); warm.setAmount (1.0f);
    idle.snapToTargets(); warm.snapToTargets();
    bool parkedExact = true, warmExact = true;
    for (int n = 0; n < 8000; ++n)
    {
        if (n == 4000) { idle.setAmount (1.0f); idle.snapToTargets(); }
        const float x = 0.2f * std::sin ((float) n * 0.13f);
        float al = x, ar = -x, bl = x, br = -x;
        idle.processBlock (&al, &ar, 1); warm.processBlock (&bl, &br, 1);
        if (n < 4000) parkedExact = parkedExact && sameFloat (al, x) && sameFloat (ar, -x);
        else warmExact = warmExact && sameFloat (al, bl) && sameFloat (ar, br);
    }
    check (parkedExact && warmExact, "LRV2-G50 Amount-zero is exact and re-engagement retains warm history");

    // An always-wet twin is an independent warm-history oracle: both receive
    // identical input and control changes, but only the zero-Amount engine can
    // enter the parked branch. Compare the entire retained history before a
    // snapped re-engagement, then compare the actual subsequent output bits.
    bool historiesEqual = true, resumedEqual = true, zeroExact = true;
    for (const double fs : { 44100.0, 48000.0, 88200.0, 96000.0, 176400.0, 192000.0 })
        for (const int factor : { 1, 2, 4, 8 })
        {
            anamorph::ChorusEngine parkedEngine, wetEngine;
            parkedEngine.prepare (fs * 8); wetEngine.prepare (fs * 8);
            parkedEngine.setWorkingRate (fs * factor, fs); wetEngine.setWorkingRate (fs * factor, fs);
            parkedEngine.setAmount (0.0f); wetEngine.setAmount (1.0f);
            parkedEngine.snapToTargets(); wetEngine.snapToTargets();
            constexpr std::array<int, 9> sizes { 1, 7, 31, 64, 127, 256, 512, 1024, 2048 };
            // Test scratch belongs on the heap, not in a large stack frame.
            std::vector<float> al (2048), ar (2048), bl (2048), br (2048), sourceL (2048), sourceR (2048);
            for (int block = 0; block < 42; ++block)
            {
                const float rate = block % 4 < 2 ? 0.05f : 5.0f;
                const float depth = (float) (block % 5) * 0.25f;
                parkedEngine.setRate (rate); wetEngine.setRate (rate);
                parkedEngine.setDepth (depth); wetEngine.setDepth (depth);
                const int count = sizes[(size_t) block % sizes.size()];
                for (int n = 0; n < count; ++n)
                {
                    sourceL[(size_t) n] = al[(size_t) n] = bl[(size_t) n] = 0.17f * std::sin ((float) (block * 512 + n) * 0.11f);
                    sourceR[(size_t) n] = ar[(size_t) n] = br[(size_t) n] = 0.13f * std::cos ((float) (block * 512 + n) * 0.07f);
                }
                parkedEngine.processBlock (al.data(), ar.data(), count);
                wetEngine.processBlock (bl.data(), br.data(), count);
                for (int n = 0; n < count; ++n)
                    zeroExact = zeroExact && sameFloat (al[(size_t) n], sourceL[(size_t) n])
                                          && sameFloat (ar[(size_t) n], sourceR[(size_t) n]);
            }
            historiesEqual = historiesEqual && anamorph::ChorusResearchTestAccess::sameWarmHistory (parkedEngine, wetEngine);
            parkedEngine.setAmount (0.75f); wetEngine.setAmount (0.75f);
            parkedEngine.snapToTargets(); wetEngine.snapToTargets();
            for (int block = 0; block < 8; ++block)
            {
                const int count = sizes[(size_t) block % sizes.size()];
                for (int n = 0; n < count; ++n)
                {
                    al[(size_t) n] = bl[(size_t) n] = 0.1f * std::sin ((float) (block * 512 + n) * 0.09f);
                    ar[(size_t) n] = br[(size_t) n] = 0.1f * std::cos ((float) (block * 512 + n) * 0.13f);
                }
                parkedEngine.processBlock (al.data(), ar.data(), count);
                wetEngine.processBlock (bl.data(), br.data(), count);
                for (int n = 0; n < count; ++n)
                    resumedEqual = resumedEqual && sameFloat (al[(size_t) n], bl[(size_t) n])
                                                && sameFloat (ar[(size_t) n], br[(size_t) n]);
            }
            historiesEqual = historiesEqual && anamorph::ChorusResearchTestAccess::sameWarmHistory (parkedEngine, wetEngine);
        }
    check (zeroExact && historiesEqual, "parked Chorus preserves exact input and full warm state across rates and OS");
    check (resumedEqual, "parked Chorus re-engagement matches the continuously warm twin bit for bit");

    anamorph::ChorusEngine dirty, clean;
    auto arm = [] (anamorph::ChorusEngine& c)
    {
        c.prepare (48000.0 * 8); c.setWorkingRate (48000.0);
        c.setDepth (0.8f); c.setRate (2.0f); c.setAmount (1.0f); c.snapToTargets();
    };
    arm (dirty); arm (clean);
    for (int n = 0; n < 3000; ++n)
    {
        float a = 0.1f, b = -0.1f;
        dirty.processBlock (&a, &b, 1);
    }
    dirty.reset(); dirty.snapToTargets();
    bool resetExact = true;
    for (int n = 0; n < 3000; ++n)
    {
        const float x = 0.1f * std::sin ((float) n * 0.11f);
        float al = x, ar = -x, bl = x, br = -x;
        dirty.processBlock (&al, &ar, 1); clean.processBlock (&bl, &br, 1);
        resetExact = resetExact && sameFloat (al, bl) && sameFloat (ar, br);
    }
    check (resetExact, "LRV2-G50 reset clears control, delay and FIR histories");

    // The state-suite's pre-arrival witness must detect the original bug:
    // omitting the post-reset wet snap leaves the first sample near dry.
    anamorph::ChorusEngine snapProbe;
    snapProbe.prepare (48000.0 * 8); snapProbe.setWorkingRate (48000.0);
    snapProbe.setAmount (0.7f); snapProbe.reset();
    float noSnapL = 0.5f, noSnapR = 0.5f;
    snapProbe.processBlock (&noSnapL, &noSnapR, 1);
    snapProbe.reset(); snapProbe.snapToTargets();
    float snappedL = 0.5f, snappedR = 0.5f;
    snapProbe.processBlock (&snappedL, &snappedR, 1);
    check (std::abs (snappedL - 0.15f) < 1.0e-6f && std::abs (snappedR - 0.15f) < 1.0e-6f
            && std::abs (noSnapL - 0.15f) > 0.1f,
           "LRV2-G50 pre-arrival wet witness rejects a missing post-reset snap");

    bool blocksEqual = true;
    for (const double fs : { 44100.0, 48000.0, 96000.0, 192000.0 })
        for (const int k : { 1, 2, 4, 8 })
            for (const int block : { 32, 64, 128, 256, 512 })
            {
                anamorph::ChorusEngine one, many;
                one.prepare (fs * 8); many.prepare (fs * 8);
                one.setWorkingRate (fs * k, fs); many.setWorkingRate (fs * k, fs);
                one.setDepth (0.5f); many.setDepth (0.5f);
                one.setRate (5.0f); many.setRate (5.0f);
                one.setAmount (1.0f); many.setAmount (1.0f);
                one.snapToTargets(); many.snapToTargets();
                std::vector<float> al (5120), ar (5120), bl (5120), br (5120);
                for (size_t n = 0; n < al.size(); ++n)
                {
                    al[n] = bl[n] = 0.1f * std::sin ((float) n * 0.17f);
                    ar[n] = br[n] = 0.08f * std::cos ((float) n * 0.19f);
                }
                for (size_t n = 0; n < al.size(); ++n) one.processBlock (&al[n], &ar[n], 1);
                for (size_t n = 0; n < bl.size(); n += (size_t) block)
                    many.processBlock (&bl[n], &br[n], (int) std::min ((size_t) block, bl.size() - n));
                for (size_t n = 0; n < al.size(); ++n)
                    blocksEqual = blocksEqual && sameFloat (al[n], bl[n]) && sameFloat (ar[n], br[n]);
            }
    check (blocksEqual, "LRV2-G50 is block-invariant for 32–512 and the one-sample control across rates/OS");
}
}
