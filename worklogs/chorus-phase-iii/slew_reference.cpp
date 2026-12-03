// Standalone offline mathematical probe. This is not linked into Anamorph.
// It models independent per-channel target-delay velocity clipping, in ms.
#include <algorithm>
#include <cmath>
#include <cstddef>

extern "C" int phase3_slew(const double* depth, const double* rate,
                           std::size_t count, double fs, double maxSlope,
                           double phase0, int phase180, int dynamic,
                           double* left, double* right,
                           double* targetLeft, double* targetRight)
{
    if (!depth || !rate || !left || !right || !targetLeft || !targetRight ||
        count == 0 || !std::isfinite(fs) || fs <= 0 || maxSlope >= 1) return 0;
    constexpr double tau = 6.283185307179586476925286766559;
    const double alpha = 1.0 / std::max(1.0, 0.010 * fs);
    double p = phase0, smoothDepth = std::clamp(depth[0], 0.0, 1.0);
    double prevL = 0, prevR = 0;
    for (std::size_t n = 0; n < count; ++n)
    {
        if (!std::isfinite(depth[n]) || !std::isfinite(rate[n])) return 0;
        const double d = std::clamp(depth[n], 0.0, 1.0);
        smoothDepth += alpha * (d - smoothDepth);
        if (n) p = std::remainder(p + tau * std::clamp(rate[n], .05, 5.0) / fs, tau);
        const double excursion = dynamic ? 6.0 * smoothDepth : 1.0 + 5.0 * smoothDepth;
        const double centre = dynamic ? 3.0 + excursion : 8.0;
        const double tL = centre + excursion * std::sin(p);
        const double tR = centre + excursion * (phase180 ? -std::sin(p) : std::cos(p));
        targetLeft[n] = tL; targetRight[n] = tR;
        if (n == 0 || maxSlope < 0) { prevL = tL; prevR = tR; }
        else {
            const double boundMs = 1000.0 * maxSlope / fs;
            prevL += std::clamp(tL - prevL, -boundMs, boundMs);
            prevR += std::clamp(tR - prevR, -boundMs, boundMs);
        }
        left[n] = prevL; right[n] = prevR;
    }
    return 1;
}
