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
//   * Chorus      : independent cubic delay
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

    // Reports a contained history fault even when Amount selects the input.
    bool processBlock (float* left, float* right, int numSamples) noexcept;

private:
    friend struct ChorusResearchTestAccess;
    inline float readFrac (std::vector<float>& line, int writeIdx, float delaySamps, bool& fault) const noexcept;
    float readCubic (std::vector<float>& line, int writeIdx,
                     int ahead, double delaySamps, bool& fault) const noexcept;
    bool processConventionalChorus (float* left, float* right, int numSamples, float wetTarget, bool fault) noexcept;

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

    double phase = 0.0;         // 0..1 carried Dimensional phase
    float  currentWet = 0.0f;   // smoothed wet blend (click-free)
    float  currentDepth = 0.0f; // smoothed modulation depth (samples)
    bool   snapDepthPending = false; // snapToTargets() asked for a depth snap (ER-DSP-09)

    // Conventional-Chorus control state is independent of
    // Dimensional's original phase/depth trajectory. All storage is bounded.
    struct ChorusControl
    {
        double phase = 0.0;
        double stateL = 0.0, stateR = 0.0;
        double readL = 0.0, readR = 0.0;
    } chorusControl;
    std::array<float, 8> chorusWetL {}, chorusWetR {};
    int chorusWetIndex = 0;
    int chorusFactor = 1;
    double chorusHostRate = 44100.0;
    double chorusBase = 102.0;
    double chorusExtent = 1000.0;
    double chorusAlpha = 0.001;
    double chorusPole = 0.999;

};

} // namespace anamorph
