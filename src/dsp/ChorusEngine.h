#pragma once

#include <vector>

namespace anamorph
{

// ============================================================================
//  ChorusEngine  (Chorus  +  Dimensional anti-phase widening)
//
//  A modulated delay line. Two voicings share the implementation:
//
//   * Chorus      : nonshipping SIDE8-200 research: two Mid delay trajectories,
//                   90 degrees apart, feed one high-passed generated Side.
//
//   * Dimensional : the headline "no audible pitch wobble" mode. Each channel
//                   sums TWO taps whose delays are modulated in ANTI-PHASE.
//                   When one tap's delay rises (pitch falls) the other falls
//                   (pitch rises), so the Doppler pitch-shifts CANCEL to first
//                   order -> spaciousness and width with no seasick vibrato.
//                   L and R use offset LFO phases for the stereo image.
//
//  Modulation stage => MUST run inside oversampling. Buffers are sized for the
//  maximum oversampled rate so changing the OS factor never reallocates; the
//  per-sample increments are derived from the working rate set each block.
// ============================================================================
class ChorusEngine
{
public:
    enum class Voice { Chorus, Dimensional };

    void prepare (double maxWorkingRate);
    void reset();

    // See HaasProcessor::snapToTargets -- same contract, same reason (ER-DSP-09).
    // Two-part, because the two smoothed values are not both knowable here: the
    // wet blend's target IS `amount`, so it snaps immediately; the modulation
    // depth's target is expressed in SAMPLES at the working rate, and the working
    // rate is handed in per block (setWorkingRate) rather than at prepare, so the
    // snap is deferred one step and consumed by the next processBlock -- which is
    // the only place that expression exists, so it stays in one place.
    void snapToTargets() noexcept { currentWet = amount; snapDepthPending = true; }

    void setWorkingRate (double sr) noexcept { workingRate = sr; }
    void setVoice (Voice v) noexcept         { voice = v; }
    void setRate (float hz) noexcept          { rateHz = hz; }
    void setDepth (float d01) noexcept        { depth = d01; }
    void setAmount (float a01) noexcept       { amount = a01; }
    void setDimMode (int mode) noexcept;       // 1..4 voicings

    void processBlock (float* left, float* right, int numSamples) noexcept;

private:
    inline float readFrac (const std::vector<float>& line, int writeIdx, float delaySamps) const noexcept;

    double maxRate    = 352800.0;
    double workingRate = 44100.0;
    Voice  voice      = Voice::Chorus;

    float  rateHz = 0.6f;
    float  depth  = 0.5f;
    float  amount = 0.5f;

    // Dimensional mode voicing presets (base delay ms, depth ms, rate Hz).
    float  dimBaseMs = 12.0f, dimDepthMs = 1.6f, dimRateHz = 0.5f;

    std::vector<float> bufL, bufR;
    int    bufMask = 0;
    int    writeL = 0, writeR = 0;

    float  phase = 0.0f;        // 0..1 LFO phase
    float  currentWet = 0.0f;   // smoothed wet blend (click-free)
    float  currentDepth = 0.0f; // smoothed modulation depth (samples)
    bool   snapDepthPending = false; // snapToTargets() asked for a depth snap (ER-DSP-09)

    // Nonshipping SIDE8-200 research: one generated-Side high-pass state.
    // Both output contributions use the same sample; Dimensional does not use it.
    double sidePreviousInput = 0.0, sidePreviousOutput = 0.0;
    double sideHighpassFeed = 0.0, sideHighpassPole = 0.0, sideCoefficientRate = 0.0;
};

} // namespace anamorph
