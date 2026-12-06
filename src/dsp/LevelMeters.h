#pragma once

#include <atomic>
#include <cmath>
#include <algorithm>
#include <cstring>
#include <cstdint>

namespace anamorph
{

// ============================================================================
//  LevelMeters
//
//  Input/output L/R metering for the level meter. Per channel it tracks:
//    * a held PEAK number (max sample peak since the last reset, never falls
//      until you click it or playback restarts -- #15);
//    * a rate-limited, hold-then-fall RMS number (#20 / #21);
//    * two RMS bar envelopes -- a fast-rise/slow-fall dim one (#18) and a
//      faster-falling bright one (#19);
//    * a peak-hold bar tick (hold then fall -- #24);
//    * clip latches that flag when peak / rms crossed 0 dBFS (#14).
//  Everything is published via atomics for the GUI. Audio-thread safe.
// ============================================================================
class StereoLevel
{
public:
    void prepare (double sampleRate) noexcept
    {
        sr = sampleRate;
        auto envC = [sampleRate] (double tau) { return 1.0f - std::exp (-1.0f / (float) (tau * sampleRate)); };
        // DIM = a fast PEAK envelope (instant attack, ~300 ms release): it tracks
        // transients up to the held peak line and "pushes it up" (#13/#12). Release
        // eased further (190 -> 300 ms) so it no longer drops away too quickly (#15).
        dimRel   = std::exp (-1.0f / (float) (0.300 * sampleRate));
        // BRIGHT = the RMS body: a quick rise to catch the signal (unchanged, it
        // feels right). The fall is now much quicker so the body doesn't crawl the
        // last stretch down to the floor after the sound stops -- a constant-rate
        // exponential, so there's no jerk or sudden acceleration (#6).
        briRise  = envC (0.160);  briFall  = envC (0.130);
        // Numeric RMS source: a steady ~150 ms RMS; the display logic adds the
        // fast-rise / long-hold / slow-fall behaviour (#15).
        numRise  = envC (0.150);  numFall  = envC (0.150);
        reset();
    }

    // THE WHOLE METER -- a re-prepare's reset: the live display AND the user's latches.
    void reset() noexcept
    {
        clearLive();
        clearLatches();
        publishAll();
    }

    // THE LIVE DISPLAY ONLY -- a host reset's. Clears every value that describes audio
    // that has ENDED (the three envelopes, the bar tick and its hold, the RMS number and
    // its hold) and PUBLISHES the result; leaves the user's latches exactly as they are.
    //
    // WHY IT MUST PUBLISH, and why nothing else can do this. Every one of these values
    // decays only inside `process()` / `publish()`, on the audio thread, and the GUI
    // applies no ballistics of its own (gui/LevelMeter.h: "ballistics are all
    // audio-side") -- it draws the published atomics. A host that calls
    // `AudioProcessor::reset()` and then stops calling `processBlock` (VST3
    // `setProcessing(false)`) therefore froze the meter at its last active frame, for as
    // long as the host stayed stopped. MEASURED through the wrapper, -6 dBFS noise: dim
    // -6.13, bright -11.17, bar -0.92, RMS -10.87 dB, unchanged 2 s after the reset.
    // The frozen RMS NUMBER also reached the latches: `stepRmsNumber` latches the RMS clip
    // on the number, which `resetHold()` does not clear, so after +3.52 dB material the
    // first block following a click or a play edge re-latched the clip it had just cleared.
    //
    // WHAT IT MUST LEAVE. `peakHoldL/R` is "a held PEAK number ... never falls until you
    // click it or playback restarts" (the header above), and the two clip latches are
    // derived from / held beside it. Those are the user's, and a transport stop is
    // neither a click nor a restart. `resetReq` is a pending request, not state, and is
    // honoured by the next `process()` as always.
    void resetLive() noexcept
    {
        clearLive();
        publishAll();
    }

    // Reset the HELD readouts (numeric peak, clip colours, hold timers) on a
    // number click or a playback restart. Thread-safe: just flags the request,
    // which the audio thread consumes (#14/#15/#16).
    void resetHold() noexcept { resetReq.store (1, std::memory_order_relaxed); }

    // Branchless bit-select (H8): returns exactly `c ? a : b`, but through an
    // integer mask instead of a data-dependent branch. The envelope conditions
    // below flip with the audio itself, so the hardware predictor can't learn
    // them -- measured 0.8.9: these ternaries owned ~87 % of ALL branch
    // mispredicts in the transparent engine profile (the two msBri picks alone
    // ~76 %). `c ? ~0u : 0u` compiles to neg/sbb (x86) or csetm (ARM), never a
    // branch, and the memcpys fold to register moves -- bit-exact for every
    // input including NaN/Inf/-0.0 because the chosen value's bits pass
    // through untouched.
    static inline float sel (bool c, float a, float b) noexcept
    {
        std::uint32_t ua, ub;
        std::memcpy (&ua, &a, sizeof (ua));
        std::memcpy (&ub, &b, sizeof (ub));
        const std::uint32_t m = c ? ~std::uint32_t (0) : 0u;
        const std::uint32_t r = (ua & m) | (ub & ~m);
        float out;
        std::memcpy (&out, &r, sizeof (out));
        return out;
    }

    void process (const float* L, const float* R, int n) noexcept
    {
        if (resetReq.exchange (0, std::memory_order_relaxed) != 0)
        {
            peakHoldL = peakHoldR = 0.0f;
            rmsClipL = rmsClipR = false;
            rmsHoldL = rmsHoldR = 0.0;
        }

        // Self-heal (Issue 8): a single NaN/Inf sample used to latch an envelope at NaN
        // forever (NaN compares false, so the env never updated again -- the bright bar
        // vanished permanently after a DSP blow-up). Flush any non-finite envelope back
        // to its floor so the meter ALWAYS recovers once finite audio returns.
        sanitize (pkDimL);  sanitize (pkDimR);
        sanitize (msBriL);  sanitize (msBriR);
        sanitize (msNumL);  sanitize (msNumR);
        sanitize (peakHoldL); sanitize (peakHoldR);
        sanitize (barPeakL);  sanitize (barPeakR);

        float bpL = 0.0f, bpR = 0.0f, phL = peakHoldL, phR = peakHoldR;
        for (int i = 0; i < n; ++i)
        {
            // Clamp each sample finite BEFORE it enters any envelope, so abnormal DSP
            // values can never poison the meter state in the first place.
            // All data-dependent picks below go through the branchless sel()
            // (H8) -- identical values, no mispredict cost. The pure max lines
            // further down already compile to maxss/fmax and stay as they are.
            const float sL = sel (std::isfinite (L[i]), L[i], 0.0f);
            const float sR = sel (std::isfinite (R[i]), R[i], 0.0f);
            const float al = std::abs (sL), ar = std::abs (sR);
            const float l2 = sL * sL, r2 = sR * sR;

            pkDimL = sel (al > pkDimL, al, pkDimL * dimRel); // instant attack, slow release
            pkDimR = sel (ar > pkDimR, ar, pkDimR * dimRel);
            msBriL += sel (l2 > msBriL, briRise, briFall) * (l2 - msBriL);
            msBriR += sel (r2 > msBriR, briRise, briFall) * (r2 - msBriR);
            msNumL += sel (l2 > msNumL, numRise, numFall) * (l2 - msNumL);
            msNumR += sel (r2 > msNumR, numRise, numFall) * (r2 - msNumR);

            bpL = al > bpL ? al : bpL;
            bpR = ar > bpR ? ar : bpR;
            phL = al > phL ? al : phL;   // held max sample peak (#15)
            phR = ar > phR ? ar : phR;
        }
        peakHoldL = phL; peakHoldR = phR;
        blockPeakL = bpL; blockPeakR = bpR;
        blockDur = (double) n / sr;
    }

    void publish() noexcept
    {
        // ---- peak-hold bar tick: hold, then fall (#24) ----
        auto stepBar = [&] (float& bar, double& hold, float blockPeak)
        {
            if (blockPeak >= bar) { bar = blockPeak; hold = kBarHold; }
            else if ((hold -= blockDur) <= 0.0) bar *= barFall();
        };
        stepBar (barPeakL, holdL, blockPeakL);
        stepBar (barPeakR, holdR, blockPeakR);

        // A finite sample can overflow when squared. Clear invalid RMS envelopes
        // before an infinite target can latch the held number. Retain its clip event.
        rmsClipL |= std::isinf (msNumL) && msNumL > 0.0f;
        rmsClipR |= std::isinf (msNumR) && msNumR > 0.0f;
        sanitize (msBriL); sanitize (msBriR);
        sanitize (msNumL); sanitize (msNumR);

        // ---- numeric RMS: rate-limited, hold-then-fall (#20 / #21) ----
        stepRmsNumber (rmsNumL, rmsHoldL, db (std::sqrt (msNumL)), rmsClipL);
        stepRmsNumber (rmsNumR, rmsHoldR, db (std::sqrt (msNumR)), rmsClipR);

        publishAll();
    }

    // ---- getters (linear bar heights as dBFS where noted) ----
    float getDimL()  const noexcept { return load (dimLdb); }
    float getDimR()  const noexcept { return load (dimRdb); }
    float getBriL()  const noexcept { return load (briLdb); }
    float getBriR()  const noexcept { return load (briRdb); }
    float getBarL()  const noexcept { return load (barLdb); }
    float getBarR()  const noexcept { return load (barRdb); }
    float getPeakHoldL() const noexcept { return load (peakHoldLdb); }
    float getPeakHoldR() const noexcept { return load (peakHoldRdb); }
    float getRmsNumL()   const noexcept { return load (rmsNumLdb); }
    float getRmsNumR()   const noexcept { return load (rmsNumRdb); }
    bool  getPeakClipL() const noexcept { return clipL.load (std::memory_order_relaxed) != 0; }
    bool  getPeakClipR() const noexcept { return clipR.load (std::memory_order_relaxed) != 0; }
    bool  getRmsClipL()  const noexcept { return rclipL.load (std::memory_order_relaxed) != 0; }
    bool  getRmsClipR()  const noexcept { return rclipR.load (std::memory_order_relaxed) != 0; }

private:
    // Fast fall after hold. The expf is a pure function of blockDur, which only
    // changes when the host block size does -- cached per size (Wave 5), keyed
    // by the exact double (the S4 idiom; a changed size recomputes).
    float barFall() noexcept
    {
        if (std::abs (blockDur - barFallForDur) > 0.0)
        {
            barFallForDur = blockDur;
            barFallCached = std::exp (-(float) blockDur / 0.10f);
        }
        return barFallCached;
    }
    static void  sanitize (float& v) noexcept { if (! std::isfinite (v)) v = 0.0f; } // recover a NaN-latched envelope
    static float db (float lin) noexcept { return lin > 1.0e-6f ? 20.0f * std::log10 (lin) : -100.0f; }
    static void  store (std::atomic<float>& a, float v) noexcept { a.store (v, std::memory_order_relaxed); }
    static void  store (std::atomic<int>& a, int v) noexcept { a.store (v, std::memory_order_relaxed); }
    static float load (const std::atomic<float>& a) noexcept { return a.load (std::memory_order_relaxed); }

    // The partition `reset()` and `resetLive()` are built from. Between them they name
    // every field `process()` / `publish()` write, so a field added to one of those and
    // not to a clearer is a field NEITHER reset clears. `blockPeakL/R` is here although
    // `process()` rewrites it before `publish()` reads it, so clearing it is unobservable
    // today: it is live by definition, and the partition is only useful if it is total.
    void clearLive() noexcept
    {
        pkDimL = pkDimR = msBriL = msBriR = msNumL = msNumR = 0.0f;
        barPeakL = barPeakR = 0.0f; holdL = holdR = 0.0;
        blockPeakL = blockPeakR = 0.0f;
        rmsNumL = rmsNumR = -100.0f; rmsHoldL = rmsHoldR = 0.0;
    }
    void clearLatches() noexcept
    {
        peakHoldL = peakHoldR = 0.0f;
        rmsClipL = rmsClipR = false;
    }

    void stepRmsNumber (float& num, double& hold, float targetDb, bool& clip) noexcept
    {
        // Snap UP quickly, then hold and fall SLOWLY; a small dead-band keeps the
        // reading rock-steady once settled instead of jittering (#15).
        if (targetDb > num + 0.3f)
        {
            num = targetDb;       // fast rise straight to the target
            hold = kRmsHold;
        }
        else if (targetDb < num - 0.6f)
        {
            if ((hold -= blockDur) <= 0.0)
                num = std::max (targetDb, num - (float) (kRmsFall * blockDur)); // slow fall after the hold
        }
        else
        {
            hold = kRmsHold;      // within the dead-band: steady, re-arm the hold
        }
        if (num > 0.0f) clip = true; // latch orange once RMS crosses 0 dBFS (#14)
    }

    void publishAll() noexcept
    {
        store (dimLdb, db (pkDimL)); store (dimRdb, db (pkDimR));
        store (briLdb, db (std::sqrt (msBriL))); store (briRdb, db (std::sqrt (msBriR)));
        store (barLdb, db (barPeakL)); store (barRdb, db (barPeakR));
        // One conversion per channel (Wave 5): the clip compare consumes the
        // exact float just published instead of recomputing db(peakHold) --
        // two redundant log10 calls per meter per block removed.
        const float phLdb = db (peakHoldL), phRdb = db (peakHoldR);
        store (peakHoldLdb, phLdb); store (peakHoldRdb, phRdb);
        store (rmsNumLdb, rmsNumL); store (rmsNumRdb, rmsNumR);
        store (clipL, phLdb > 0.0f ? 1 : 0); store (clipR, phRdb > 0.0f ? 1 : 0);
        store (rclipL, rmsClipL ? 1 : 0); store (rclipR, rmsClipR ? 1 : 0);
    }

    static constexpr double kBarHold = 1.0;  // s, peak tick hold (Insight 2: 1 s, #9/#24)
    static constexpr double kRmsHold = 1.2;  // s, RMS number hold before falling (#15)
    static constexpr double kRmsFall = 8.0;  // dB/s slow RMS-number fall (#15)

    double sr = 48000.0, blockDur = 0.01;
    double barFallForDur = -1.0;   // blockDur the cached fall factor was built for (Wave 5)
    float  barFallCached = 0.0f;
    float dimRel = 0, briRise = 0, briFall = 0, numRise = 0, numFall = 0;

    float pkDimL = 0, pkDimR = 0, msBriL = 0, msBriR = 0, msNumL = 0, msNumR = 0;
    float barPeakL = 0, barPeakR = 0; double holdL = 0, holdR = 0;
    float blockPeakL = 0, blockPeakR = 0;
    float peakHoldL = 0, peakHoldR = 0;
    float rmsNumL = -100, rmsNumR = -100; double rmsHoldL = 0, rmsHoldR = 0;
    bool  rmsClipL = false, rmsClipR = false;

    std::atomic<float> dimLdb { -100 }, dimRdb { -100 }, briLdb { -100 }, briRdb { -100 };
    std::atomic<float> barLdb { -100 }, barRdb { -100 }, peakHoldLdb { -100 }, peakHoldRdb { -100 };
    std::atomic<float> rmsNumLdb { -100 }, rmsNumRdb { -100 };
    std::atomic<int>   clipL { 0 }, clipR { 0 }, rclipL { 0 }, rclipR { 0 };
    std::atomic<int>   resetReq { 0 };
};

struct LevelMeters
{
    StereoLevel input, output;
    void prepare (double sr) { input.prepare (sr); output.prepare (sr); }
    void reset()             { input.reset();      output.reset(); }
    void resetLive()         { input.resetLive();  output.resetLive(); } // host reset: live only
    void publish()           { input.publish();    output.publish(); }
    void resetHold()         { input.resetHold();  output.resetHold(); } // click / replay (#16)
};

} // namespace anamorph
