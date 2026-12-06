// Nonshipping diagnostic. The plugin target is not changed or linked here.
#include "dsp/ChorusEngine.h"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <complex>
#include <cstdint>
#include <cstdio>
#include <numbers>
#include <stdexcept>
#include <string_view>
#include <vector>
#include <xmmintrin.h>

namespace anamorph
{
struct ChorusResearchTestAccess
{
    static float phase (const ChorusEngine& c) { return c.phase; }
    static double conventionalPhase (const ChorusEngine& c) { return c.chorusControl.phase; }
    static float wet (const ChorusEngine& c) { return c.currentWet; }
    static void setWet (ChorusEngine& c, float amount) { c.currentWet = amount; }
};
}
using Engine = anamorph::ChorusEngine;
using Observe = anamorph::ChorusResearchTestAccess;
constexpr double tau = 2.0 * std::numbers::pi;
constexpr std::array hostRates { 44100, 48000, 88200, 96000, 176400, 192000 };
constexpr std::array factors { 1, 2, 4, 8 };
constexpr std::array modeRates { .40f, .50f, .62f, .75f };
constexpr std::array partitions { 7, 512, 33, 91, 1, 1024 };

static void verify (bool passed, const char* what)
{
    if (! passed) throw std::runtime_error (what);
}
static bool equal (float a, float b) { return std::bit_cast<uint32_t> (a) == std::bit_cast<uint32_t> (b); }
static void prepare (Engine& e, int host, int factor, bool dim, int mode = 2)
{
    e.prepare (double (host) * factor);
    e.setWorkingRate (double (host) * factor, host);
    e.setVoice (dim ? Engine::Voice::Dimensional : Engine::Voice::Chorus);
    e.setDimMode (mode);
    e.setRate (.5f);
    e.setDepth (.37f);
    e.setAmount (0.0f);
}
static void advance (Engine& e, int first, int count, bool variable, bool tone)
{
    std::array<float, 1024> l {}, r {};
    for (int k = 0, offset = 0; offset < count; ++k)
    {
        const int n = std::min (count - offset, variable ? partitions[(size_t) k % partitions.size()] : 128);
        for (int j = 0; j < n; ++j)
        {
            l[(size_t) j] = tone ? float (.43 * std::sin (.17 * (first + offset + j))) : 0.f;
            r[(size_t) j] = tone ? float (.31 * std::cos (.11 * (first + offset + j))) : 0.f;
        }
        e.processBlock (l.data(), r.data(), n);
        offset += n;
    }
}
static void clockRow (int host, int factor, int mode)
{
    Engine actual;
    const auto hz = modeRates[(size_t) mode - 1];
    const int fs = host * factor;
    prepare (actual, host, factor, true, mode);
    // Quantized clock predicts the exact observed wrap; double arithmetic defines the reference.
    const float inc = hz / float (fs);
    float phase = 0.f;
    int first = 0, total = 0;
    for (int wraps = 0; wraps < 8;)
    {
        phase += inc;
        ++total;
        if (phase >= 1.f)
        {
            phase -= 1.f;
            if (++wraps == 1) first = total;
        }
    }
    advance (actual, 0, first - 1, true, false);
    const float before = Observe::phase (actual);
    advance (actual, first - 1, 1, false, false);
    const float after = Observe::phase (actual);
    verify (before > .99f && after < .001f, "actual first clock crossing");
    advance (actual, first, total - first, true, false);
    verify (equal (phase, Observe::phase (actual)), "actual 8-period binary32 clock state");
    constexpr int block = 128;
    const int at = first * 3 / 4;
    actual.reset();
    advance (actual, 0, at, false, false);
    const double blockPhase = Observe::phase (actual);
    const double idealPhase = double (at) * hz / fs;
    advance (actual, at, block, false, false);
    const double returned = Observe::phase (actual);
    const double reseed = returned - (blockPhase + block * double (inc));
    actual.prepare (fs);
    verify (equal (Observe::phase (actual), 0.f), "re-prepare resets phase");
    advance (actual, 0, at, true, false);
    verify (equal (Observe::phase (actual), float (blockPhase)), "reset/re-prepare and partition preserve carried phase");
    Engine conventional;
    prepare (conventional, host, factor, false);
    advance (conventional, 0, at, false, false);
    const double chorusError = Observe::conventionalPhase (conventional) - std::fmod (.5 * at / fs, 1.0);
    std::printf ("clock,%d,%d,%d,%.9g,%d,%.9g,%.9g,%.9g,%.9g,%.9g\n", host, factor, mode,
                 double (hz), first, double (fs) / hz, 8.0 * fs / total,
                 100 * (8.0 * fs / (total * double (hz)) - 1.0), blockPhase - idealPhase, reseed);
    std::printf ("chorus_phase_control,%d,%d,%d,%.12g\n", host, factor, mode, chorusError);
}

static void partitionsAndSpectrum (int host, int factor, int mode)
{
    const int fs = host * factor;
    const double hz = modeRates[(size_t) mode - 1];
    Engine fixed, varied;
    for (auto* e : { &fixed, &varied })
    {
        prepare (*e, host, factor, true, mode);
        e->setAmount (1.f);
        e->snapToTargets();
    }
    const bool spectrum = mode == 2 && (host == 48000 || host == 192000) && (factor == 1 || factor == 8);
    const int length = (spectrum ? 22 : 1) * fs;
    std::vector<float> a ((size_t) length), b ((size_t) length), right ((size_t) length);
    for (int i = 0; i < length; ++i) a[(size_t) i] = b[(size_t) i] = right[(size_t) i] = float (.4 * std::sin (tau * 997.0 * i / fs));
    for (int path = 0; path < 2; ++path)
    {
        auto& e = path ? varied : fixed;
        auto& samples = path ? b : a;
        for (int k = 0, i = 0; i < length; ++k)
        {
            const int n = std::min (length - i, path ? partitions[(size_t) k % partitions.size()] : 128);
            e.processBlock (samples.data() + i, right.data() + i, n);
            i += n;
        }
        if (! path)
            for (int i = 0; i < length; ++i) right[(size_t) i] = float (.4 * std::sin (tau * 997.0 * i / fs));
    }
    verify (equal (Observe::phase (fixed), Observe::phase (varied)), "identical carried clock across active partitions");
    double ss = 0., peak = 0.;
    int unequal = 0;
    for (int i = 0; i < length; ++i)
    {
        const double d = double (a[(size_t) i]) - b[(size_t) i];
        ss += d * d;
        peak = std::max (peak, std::abs (d));
        unequal += ! equal (a[(size_t) i], b[(size_t) i]);
    }
    std::printf ("partition,%d,%d,%d,%d,%d,%.9g,%.9g\n", host, factor, mode, length, unequal, peak, std::sqrt (ss / length));
    if (! spectrum) return;
    // Hann-windowed projections after startup. Ideal comparison represents the same two taps with an exact clock.
    const int hop = std::max (1, fs / 5000);
    const double width = .0016 * fs, base = .012 * fs;
    for (int sideband = -4; sideband <= 4; ++sideband)
    {
        const double f = 997.0 + sideband * hz;
        std::complex<double> observed {}, ideal {};
        double weight = 0.;
        for (int i = 2 * fs; i < length; i += hop)
        {
            const double t = double (i) / fs;
            const double w = .5 - .5 * std::cos (tau * (t - 2.) / 20.);
            const double position = double (i) - base;
            const double d = width * std::sin (tau * hz * t);
            const auto sample = [&] (double p)
            {
                const double whole = std::floor (p), frac = p - whole;
                const double a0 = .4 * std::sin (tau * 997 * whole / fs), a1 = .4 * std::sin (tau * 997 * (whole + 1.) / fs);
                return a0 + frac * (a1 - a0);
            };
            const auto z = std::polar (w, -tau * f * t);
            observed += double (a[(size_t) i]) * z;
            ideal += .5 * (sample (position - d) + sample (position + d)) * z;
            weight += w;
        }
        std::printf ("sideband,%d,%d,%d,%d,%.9g,%.9g,%.9g\n", host, factor, mode, sideband, f,
                     20 * std::log10 (2 * std::abs (observed) / weight), 20 * std::log10 (2 * std::abs (ideal) / weight));
    }
}

static void wetRows (int host, int factor, bool dim, bool variable)
{
    Engine e;
    const int fs = host * factor;
    prepare (e, host, factor, dim);
    const float alpha = 1.f / float (.01 * fs);
    int time = 0;
    for (float target : { 1.f, .37f, .73f, 0.f, 1.f })
    {
        e.setAmount (target);
        float oracle = Observe::wet (e);
        int n = 0;
        for (;;)
        {
            const float next = oracle + alpha * (target - oracle);
            if (equal (next, oracle)) break;
            oracle = next;
            verify (++n <= 3 * fs, "bounded fixed-point witness");
        }
        advance (e, time, n, variable, true);
        time += n;
        verify (equal (Observe::wet (e), oracle), "ordinary update reaches independent binary32 fixed point");
        const float plateau = Observe::wet (e);
        Engine exact = e;
        Observe::setWet (exact, target);
        std::array<float, 128> l {}, r {}, refL {}, refR {};
        for (int i = 0; i < 128; ++i)
        {
            refL[(size_t) i] = l[(size_t) i] = float (.43 * std::sin (.17 * (time + i)));
            refR[(size_t) i] = r[(size_t) i] = float (.31 * std::cos (.11 * (time + i)));
        }
        e.processBlock (l.data(), r.data(), 128);
        exact.processBlock (refL.data(), refR.data(), 128);
        time += 128;
        double ss = 0., peak = 0., reference = 0.;
        for (int i = 0; i < 128; ++i)
        {
            const size_t j = (size_t) i;
            for (auto sample : { std::pair {l[j], refL[j]}, std::pair {r[j], refR[j]} })
            {
                const double delta = double (sample.first) - sample.second;
                ss += delta * delta;
                reference += double (sample.second) * sample.second;
                peak = std::max (peak, std::abs (delta));
            }
        }
        verify (equal (plateau, Observe::wet (e)), "coefficient stays at the fixed point");
        if (equal (target, 1.f))
            verify (! equal (plateau, target), "ordinary full-Amount plateau differs from the target");
        Engine unsnapped = e;
        verify (equal (Observe::wet (unsnapped), plateau), "snap witness starts at the ordinary plateau");
        unsnapped.snapToTargets();
        verify (equal (Observe::wet (unsnapped), target), "public snap changes the ordinary plateau to the target");
        std::printf ("amount,%d,%d,%s,%d,%.9g,%.9g,%.9g,%d,%.9g,%.9g,%.9g\n", host, factor, dim ? "dimensional" : "chorus",
                     variable, double (target), double (plateau), 1. - plateau, n, 1000. * n / fs,
                     peak, reference > 0 ? 10 * std::log10 (ss / reference) : 0.);
    }
    e.reset();
    verify (equal (Observe::wet (e), 0.f), "reset clears persistent amount");
    e.prepare (fs);
    verify (equal (Observe::wet (e), 0.f), "re-prepare clears persistent amount");
}

int main (int argc, char** argv)
{
    _mm_setcsr (_mm_getcsr() | 0x8040); // match product scoped FTZ/DAZ in this standalone x86 witness
    if (argc == 2)
    {
        const std::string_view voice (argv[1]);
        if (voice != "chorus" && voice != "dimensional")
            return 2;
        try { wetRows (44100, 1, voice == "dimensional", false); }
        catch (const std::exception& error)
        {
            std::fprintf (stderr, "%s snap control: %s\n", argv[1], error.what());
            return 1;
        }
        return 0;
    }
    if (argc != 1) return 2;
    for (int host : hostRates) for (int k : factors)
    {
        for (int mode = 1; mode <= 4; ++mode)
        {
            clockRow (host, k, mode);
            partitionsAndSpectrum (host, k, mode);
        }
        for (bool dim : { false, true })
            for (bool variable : { false, true }) wetRows (host, k, dim, variable);
        std::fflush (stdout);
    }
}
