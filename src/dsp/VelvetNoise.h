#pragma once

#include <vector>
#include <array>
#include <cmath>
#include <random>

namespace anamorph
{

// ============================================================================
//  VelvetNoise decorrelation
//
//  Turns mono into stereo (and widens stereo) by synthesising a DECORRELATED
//  SIDE signal from the Mid via a sparse "velvet noise" FIR. The Mid is left
//  untouched, so L + R = 2*Mid always holds -> mono compatible.
//
//      S' = S + amount * (velvetFIR * M)
//      L  = M + S' ,  R = M - S'
//
//  Click-free design (spec feedback #1): the random tap set is generated ONCE
//  in prepare(); both `density` (how many taps are active) and `amount` (wet
//  level) are continuous and smoothed, so dragging a knob fades taps in/out
//  smoothly instead of regenerating a brand-new random sequence every block
//  (the old behaviour, which produced crackle). amount 0 == identity.
// ============================================================================
class VelvetNoise
{
public:
    void prepare (double sampleRate, int maxBlockSize, unsigned seed = 0x1234abcdU);
    void reset();
    void repairInvalidWetState() noexcept;

    // See HaasProcessor::snapToTargets -- same contract, same reason. prepare()
    // below calls this at its end, so the two can never disagree about what
    // "settled" means (ER-DSP-09).
    void snapToTargets() noexcept { currentDensity = targetDensity; currentAmount = targetAmount; }

    // ADR-0009: a non-finite density is ignored. The glide cannot leave NaN, reset() does not
    // reseed it, and the output stays finite, so the self-heal never fires (Test 64).
    void setDensity (float d) noexcept { if (std::isfinite (d)) targetDensity = d; }
    void setAmount  (float a) noexcept { targetAmount  = a; } // 0 = identity
    // The density the module holds: the last finite one setDensity was given, so the one a non-finite
    // Density plays with. The engine's Level-Match comparisons read it (ADR-0007, Note of 2026-09-26, the
    // non-finite Velvet Density).
    float getTargetDensity() const noexcept { return targetDensity; }

    // Host transport state, fed once per block by the wrapper. The pause burst
    // (#4) is the sparse FIR replaying its last ~45 ms of Mid history at program
    // level the instant the dry signal stops masking it -- and a LEVEL detector
    // fundamentally cannot catch that in time: the presence envelope needs
    // hundreds of ms to fall below its threshold, while making it faster
    // flutters on ordinary musical decays (tried, made it worse). The transport
    // edge is the one signal that distinguishes "paused" from "quiet passage",
    // so a play->stop transition triggers a fast tail fade instead.
    void setTransportPlaying (bool isPlaying) noexcept
    {
        if (transportPlaying && ! isPlaying)
            stopping = true; // pause: fade the ringing tail out, then flush
        transportPlaying = isPlaying;
    }

    void processBlock (float* left, float* right, int numSamples) noexcept;

private:
    void updateWeights() noexcept;

    static constexpr int maxTaps = 64;

    double sr = 44100.0;

    std::vector<float> midHist;      // circular history of Mid
    int    histMask = 0;
    int    writePos = 0;
    int    decorrSamps = 0;          // tap window length (samples), fixed at prepare

    // H5 (Wave 2) tap-outer gather scratch, sized once in prepare (no RT alloc).
    // `midBlk` holds this block's Mids; `accum` holds the per-sample tap sums in
    // the ORIGINAL t-ascending accumulation order (bit-exact).
    //
    // A7-2B DELETED THE LINEAR IMAGE. H5 built `linHist` = [last decorrSamps of
    // midHist | this block's mids] so each tap could read one unit-stride run,
    // and A7-1 then slid it forward instead of rebuilding it. But the ring is
    // ALREADY unit-stride in `i`; it merely wraps. So `processBlock` now reads
    // it in place as 1-3 runs per tap, which keeps H5's streaming property and
    // removes both the image and the cross-block state that came with it.
    std::vector<float> accum, midBlk;

    std::array<int,   maxTaps> pos {};   // tap delay (samples), fixed
    std::array<float, maxTaps> sign {};  // tap sign +/-1, fixed
    std::array<float, maxTaps> weight {};// continuous active weight per tap, tap sign pre-folded (ALG-4)
    int    activeTaps = 0;
    float  norm = 1.0f;
    // Density the current weight[]/activeTaps/norm were computed from, recorded
    // by updateWeights(). updateWeights is a pure function of currentDensity, so
    // a bit-identical density makes a rebuild a provable no-op (S4). Sentinel
    // init: no valid density (0..1) matches before the first build.
    float  weightsDensity = -1.0f;

    float  targetDensity = 0.5f, currentDensity = 0.5f;
    float  targetAmount  = 0.0f, currentAmount  = 0.0f;

    // Presence-driven gate (feedback #10): `env` follows the input level; `gate`
    // ramps 0<->1 at FIXED times (not level-dependent), so on play it fades the
    // decorrelation in slowly enough to mask the sparse-FIR burst, and on pause
    // it fades the tail out. Decoupling the ramp from level is the fix.
    float  env = 0.0f, envAtk = 0.0f, envRel = 0.0f;
    float  gate = 0.0f, gateAtk = 0.0f, gateRel = 0.0f;

    // Transport-stop tail kill (#4): a ~4 ms smoothstep fade on the wet tap sum,
    // after which the history is flushed and the presence gate re-armed -- so
    // live input through a STOPPED transport still fades back in normally.
    bool   transportPlaying = false, stopping = false;
    float  stopGain = 1.0f, stopStep = 0.0f;
};

} // namespace anamorph
