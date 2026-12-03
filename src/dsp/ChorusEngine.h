#pragma once

#include <array>
#include <vector>

namespace anamorph
{

// ============================================================================
//  ChorusEngine  (Chorus  +  Dimensional anti-phase widening)
//
//  A modulated delay line. Two voicings share the implementation:
//
//   * Chorus      : LRV2-G50 nonshipping research; independent cubic delay
//                   reads, complementary triangle modulation and wet smoothing.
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

    void setWorkingRate (double sr, double hostRate = 0.0) noexcept;
    void setVoice (Voice v) noexcept         { voice = v; }
    void setRate (float hz) noexcept          { rateHz = hz; }
    void setDepth (float d01) noexcept        { depth = d01; }
    void setAmount (float a01) noexcept       { amount = a01; }
    void setDimMode (int mode) noexcept;       // 1..4 voicings

    void processBlock (float* left, float* right, int numSamples) noexcept;

private:
    friend struct ChorusResearchTestAccess;
    inline float readFrac (const std::vector<float>& line, int writeIdx, float delaySamps) const noexcept;
    float readCubic (const std::vector<float>& line, int writeIdx,
                     int ahead, double delaySamps) const noexcept;
    void processLogicResearch (float* left, float* right, int numSamples) noexcept;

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

    // ADR-0079: experimental conventional-Chorus state is independent of
    // Dimensional's original phase/depth trajectory. All storage is bounded.
    struct LogicControl
    {
        double phase = 0.0;
        double stateL = 0.0, stateR = 0.0;
        double readL = 0.0, readR = 0.0;
    } logic;
    std::array<float, 8> logicWetL {}, logicWetR {};
    int logicWetIndex = 0;
    int logicFactor = 1;
    double logicHostRate = 44100.0;
    double logicBase = 102.0;
    double logicExtent = 1000.0;
    double logicAlpha = 0.001;
    double logicPole = 0.999;

};

} // namespace anamorph
