#pragma once

#include <juce_dsp/juce_dsp.h>
#include <atomic>
#include <memory>
#include <optional>

#include "EngineParameters.h"
#include "RealtimeAnnotations.h"
#include "HaasProcessor.h"
#include "VelvetNoise.h"
#include "ChorusEngine.h"
#include "MonoMaker.h"
#include "MultibandWidth.h"
#include "LaneOversampling.h"
#include "SoloMonitor.h"
#include "LoudnessMatch.h"
#include "Correlation.h"
#include "LevelMeters.h"
#include "ScopeBuffer.h"

namespace anamorph
{

// ============================================================================
//  AnamorphEngine
//
//  The complete, format-agnostic DSP chain (see AnamorphEngine::process). Rebuilt
//  in 0.8.0 as a strictly serial chain; Band Solo is the last stage (monitor-only):
//
//    1. Input conditioning   channel kill / Swap / Balance / polarity; plus M/S
//                            decode + M/S solo when M/S mode is on
//    2. Effect engine        Drive -> algorithm (Haas / Velvet / Chorus / Dimensional)
//                            -> global Width -> Multiband Width. Drive + Chorus/
//                            Dimensional run INSIDE oversampling; the rest are linear.
//    3. Mix (dry/wet)        dry is delay-compensated AND phase-matched (A(dry))
//    4. Mono Maker           lows -> mono, POST-Mix, in place
//    5. Output stage         Output Balance / Gain / Level Match + switch duck
//    6. Band Solo monitor    POST-EVERYTHING audition band-pass (monitor-only)
//    + Bypass crossfade (processed <-> raw) and the metering tap close the chain
//
//  Knows nothing about JUCE's plugin wrapper / APVTS -- it is driven purely by
//  an EngineParameters snapshot, so AU/AAX wrappers could reuse it unchanged.
// ============================================================================
class AnamorphEngine
{
public:
    AnamorphEngine() = default;

    void prepare (double sampleRate, int maxBlockSize);
    // WHAT A FLUSH IS ALLOWED TO THROW AWAY. `everything` is the flush `prepare()`
    // performs: every buffer and the Level-Match analysis go, and so does the published
    // Level-Match result -- unless prepare() found it still valid (the same sample rate and
    // the same measurement inputs; a block size is no input to the measurement), in which
    // case the matcher is re-armed rather than flushed (ADR-0007, Amendment of 2026-09-24,
    // F13(2)).
    //
    // `audioTailsOnly` is the HOST-RESET flush (R5/F2), and the difference is not a
    // refinement -- it is ADR-0007. A host's reset asks the plug-in to "stop any
    // tails or sounds that have been left running" (juce_AudioProcessor.h), and a
    // LOUDNESS MEASUREMENT is neither. ADR-0007's Decision is that on silence the
    // measure "holds the last trusted" value, and its Consequences are "no drift on
    // silence; no ratchet; no Mix=100% slam" -- the whole point being that the match
    // survives a quiet passage so the next entry does not slam. A transport stop is
    // the canonical silence, so clearing `loudness` there would re-create precisely
    // the "slammed loud on the next play" symptom ADR-0007's Context records, and
    // would contradict what Test 16 (`testLevelMatchSilenceFreeze`) asserts.
    enum class ResetScope
    {
        everything,       // prepare(): buffers AND the whole matcher, published gain included
                          // unless prepare() keeps it (same rate, same measurement inputs)
        audioTailsOnly    // a host reset: AUDIO and the LIVE DISPLAY -- buffers, filters,
                          // rings, the duck, the matcher's analysis state, and the meter
                          // envelopes / bars / RMS readouts that describe audio that has
                          // ended. Never the matcher's published gain, and never the
                          // user's meter LATCHES (held peak, clip latches -- cleared by
                          // the GUI click or a playback restart)
    };

    void reset (ResetScope resetScope = ResetScope::everything);

    // Adopt a snapshot WHOLESALE -- no duck, no ramp, nothing deferred -- for
    // the one case where that is the correct thing to do: before prepare(),
    // when the engine is not yet producing audio.
    //
    // prepare() settles the entire engine FROM `p`: it reads p.bypass and
    // p.mbEnable directly, then runs updateDerived() and (since the round-1
    // review) snapSmoothers() from it. So prepare()'s contract is "`p` is
    // already what the host wants" -- and prepareToPlay used to break that
    // contract by calling prepare() BEFORE pushing the current parameters in.
    // On a FIRST activation the engine therefore came up settled at
    // EngineParameters' defaults and then ramped ~20 ms to the values the host
    // had already restored: a Mix=0 session opened wet, an inverted polarity
    // ramped through +1. Priming first is what makes prepare() mean "come up
    // in the state the host has given us".
    //
    // NOT a substitute for setParameters once audio is flowing: adopting
    // discrete controls without the duck is exactly the click setParameters'
    // switch machine exists to prevent.
    // Clearing duckRequest is part of the adoption, not an extra: this function's
    // whole meaning is "no duck, no ramp, nothing deferred", and a pending request
    // is something deferred. It describes a swap (A/B, preset, undo) the user made
    // while nothing was audible -- which THIS call has just performed, silently and
    // in full (a COMPLETE swap: one still being written is not primed, below). Leaving it set means the post-prepare setParameters consumes it and
    // opens a forced duck whose swap already happened, so it masks nothing and
    // merely dry-fills over the first ~32 ms of audio (measured: the engaged
    // widener's side energy collapses to 0.003 of the settled level for 24 blocks
    // -- Test 48, the ER-DSP-06 activation residual). forceDuck short-circuits the
    // discreteDiffers test, so np == p does not save us.
    //
    // COUPLED TO prepare(), AND ONLY SAFE BECAUSE OF IT (ADR-0034). Writing `p`
    // writes `p.oversample`, which is what `getLatencySamples()` now reads -- so
    // this moves the read offset of every delay ring without clearing any of them
    // and without re-latching `osEngaged`. Its processor caller (`prepareFrom`) calls
    // `prepare()` on the very next line, which resizes and clears all four rings
    // and ends in `reset()`, which re-latches. A future mid-stream call would read
    // stale history at a new offset; if one is ever wanted, it has to clear too.
    //
    // It also records whether the snapshot it adopts changes anything the Level-Match
    // measurement reads, for prepare() to decide whether the published result still describes
    // the sound (ADR-0007, Amendment of 2026-09-24, F13(2) Q5). The requests it clears are taken
    // first, against the state being left: the duck itself is dropped, as always, but an A/B
    // switch still records the slot it leaves and restores its destination on the first block
    // (ADR-0007, Amendment of 2026-09-25, A/B provenance).
    //
    // A BULK SWAP STILL BEING WRITTEN IS NOT PRIMED (ADR-0057). The prime adopts only a snapshot the
    // handshake below trusts; while a swap's completion is awaited it keeps the state it has, and the
    // swap starts, ducked, at the first adoption that reads it complete (prepareFrom's trailing one, or a block).
    //
    // `primeParameters` takes a snapshot read BEFORE the call (the engine API); `primeParametersFrom`
    // reads it itself, between its two takes of the request word -- the form the processor uses.
    void primeParameters (const EngineParameters& np) noexcept   { primeSnapshot (np, acquireForEarlierSnapshot()); }
    template <typename ReadSnapshot>
    void primeParametersFrom (ReadSnapshot&& read) noexcept
    {
        const bool clear = acquireBeforeSnapshot();
        const auto installFence = matchInstallFence.load (std::memory_order_acquire);
        const EngineParameters np = read();
        primeSnapshot (np, acquireAfterSnapshot (clear, installFence));
    }

    // Adopts a new parameter snapshot. Smoothed controls and independently
    // crossfaded Bypass/Multiband Enable targets stay live during ordinary ducks.
    // Genuine discrete controls (algorithm, routing, band count, ...) wait for
    // the duck bottom; forced bulk destinations retain complete-state deferral.
    //
    // Nothing is adopted -- no live edit, no duck entry, no new target -- while a bulk swap's
    // completion is awaited, or from a snapshot that may have been read before it (ADR-0057): the
    // state already adopted plays on, and any duck in flight lands on its own (trusted) target.
    //
    // `setParameters` takes a snapshot read BEFORE the call: the engine API. It must have been read
    // after the engine's previous call returned -- a snapshot is never handed in twice (ADR-0057,
    // precondition 5). `setParametersFrom` takes the request word with ACQUIRE, calls `read` for the
    // snapshot, and takes the word again: the processor's per-block entry, which therefore can
    // neither read before the first take nor re-use a snapshot. `read` runs on the calling (audio)
    // thread and must be real-time safe; it returns an EngineParameters.
    void setParameters (const EngineParameters& params) noexcept;
    template <typename ReadSnapshot>
    void setParametersFrom (ReadSnapshot&& read) noexcept
    {
        const bool clear = acquireBeforeSnapshot();
        const auto installFence = matchInstallFence.load (std::memory_order_acquire);
        const EngineParameters np = read();
        adoptSnapshot (np, acquireAfterSnapshot (clear, installFence));
    }

    // The processor's activation, in its load-bearing order: prime from a fresh read, prepare, then
    // adopt a SECOND fresh read. The trailing call never re-uses the prime's snapshot: the prime may
    // have taken a bulk swap's completion after its snapshot was read, and the one-take path would
    // then trust a snapshot the completion's writes are missing from (ADR-0057, precondition 5).
    template <typename ReadSnapshot>
    void prepareFrom (double sampleRate, int maxBlockSize, ReadSnapshot&& read)
    {
        loudness.setPublicationVisit (0);
        primeParametersFrom (read);
        prepare (sampleRate, maxBlockSize);
        setParametersFrom (read);
    }

    // Host transport state, once per block from the wrapper (audio thread).
    // A play->stop edge triggers Velvet's noise-tail kill (#4).
    void setTransportPlaying (bool isPlaying) noexcept { velvet.setTransportPlaying (isPlaying); }

    // Processes a STEREO buffer in place (the wrapper up-mixes mono -> stereo).
    //
    // ANAMORPH_NONBLOCKING declares the REALTIME_AUDIO_POLICY contract -- no
    // allocation, no lock, no blocking call -- in the type system, and is what
    // the `realtime` CI job's RealtimeSanitizer build enforces at runtime from
    // here down (ADR-0029). It is inert in every other build and on every other
    // compiler; `RealtimeAnnotations.h` carries the guard and the reasoning.
    // This is the engine's audio-thread ENTRY POINT: the whole DSP chain below
    // it runs inside the enforced region, so one annotation covers all of it.
    void process (juce::AudioBuffer<float>& buffer) noexcept ANAMORPH_NONBLOCKING;

    // PDC: latency added by the chain (oversampling only). Integer samples.
    // A function of the OVERSAMPLING SELECTION ALONE -- see `osCompDelayBuffer`
    // and ADR-0034. Latched with `p.oversample`, so it can only move at a silent
    // duck bottom or a reset, never mid-block and never on a Drive/Algorithm move.
    int getLatencySamples() const noexcept;

    // Latency predicted for an arbitrary parameter snapshot (message thread can
    // call this to update host PDC without racing the audio thread's state).
    // Reads e.oversample and nothing else, so it agrees with getLatencySamples()
    // for any snapshot carrying the same factor.
    int predictLatency (const EngineParameters& e) const noexcept;

    // --- shared with the editor (GUI thread reads) -----------------------
    ScopeBuffer&      getScopeBuffer() noexcept   { return scope; }
    CorrelationMeter& getCorrelation() noexcept   { return correlation; }
    LevelMeters&      getLevels() noexcept         { return levels; }
    float getMatchGainDb() const noexcept         { return loudness.getMatchGainDb(); }
    LoudnessMatch::Publication getMatchPublication() const noexcept;

    // A/B SWITCH (feedback #1 and #23; ADR-0007, Amendment of 2026-09-25, A/B provenance). Call
    // BEFORE applying the destination slot's parameters, in place of requestDuck(): it requests
    // the same masking duck, and tells the engine which slot the live Level-Match result belongs
    // to and which slot's remembered result to restore at the duck's bottom. The engine keeps
    // each slot's memory -- the value published when the slot was left, whether that value was
    // MEASURED (the measure's confirmed answer for the inputs then being read), and the state and
    // rate it was measured for -- because all of it is audio-thread state, read where it is written;
    // only the two slot indices cross. At the bottom the value is restored, measured only if it was
    // measured when the slot was left, at the rate the engine now runs at, and the state now adopted
    // reads the same measurement inputs; otherwise not current. Message thread; lock-free. Slot
    // indices are clamped to [0, kAbSlots). With a `bulkSeq` the switch is a bulk swap: it is
    // stashed until the swap's completion and starts, with its slot bookkeeping, on the complete
    // destination (ADR-0057, below).
    static constexpr int kAbSlots = 2;   // the processor asserts it equals anamorph::kNumAbSlots
    void requestAbSwitch (int fromSlot, int toSlot, int bulkSeq = 0,
                          std::optional<std::uint32_t> visit = std::nullopt) noexcept;
    // A session restore replaced both slots: every remembered result belongs to the previous
    // project, so the next block forgets them (ER-STATE-20) and drops any restore still pending.
    // It keeps a pending duck and a bulk swap's sequence and completion (ADR-0057).
    void forgetAbMatchMemory() noexcept;

    // THE BULK-SWAP HANDSHAKE (ADR-0057). A forced bulk swap -- an A/B switch, undo, redo, a preset
    // load -- raises its request, then writes the new sound one parameter at a time. The audio thread
    // must adopt the destination only once EVERY write is visible to it, so the request carries a
    // sequence number `bulkSeq` (1..kBulkSeqCount, from the processor) and, after the swap's LAST
    // parameter store, the message thread publishes its completion here with RELEASE. The engine takes
    // the word with ACQUIRE before and after reading each snapshot (setParametersFrom), awaits the
    // newest sequence, adopts nothing while it waits, and starts the forced duck only on a snapshot read
    // between two takes after that completion -- so the bottom adopts the complete destination, never
    // a mixture. Sequence 0 is the engine API: complete by construction, because its caller hands the
    // whole state to setParameters; it behaves exactly as before. Message thread; lock-free (a CAS loop).
    static constexpr int kBulkSeqCount = 15;
    void completeBulkApply (int bulkSeq) noexcept;

    // READ-ONLY OBSERVERS, for tests and diagnostics. They read audio-thread state: call them on the
    // audio thread, or where the host contract keeps process() from running concurrently.
    const EngineParameters& getAdoptedParameters() const noexcept { return p; }
    bool isMatchResultMeasured() const noexcept                  { return loudness.isResultMeasured(); }
    // A bulk swap's completion is awaited, or has been taken and the swap not yet started.
    bool isBulkSwapPending() const noexcept                      { return awaitSeq != 0 || startPending; }

    // Engine API: restore `db` at the next forced bottom (or, with no duck, the next block) as a
    // MEASURED result -- the caller asserts it is a measurement of the state it is adopted with.
    // The processor's A/B switch does not use it (requestAbSwitch carries its provenance).
    void injectMatchGainDb (float db) noexcept { matchInject.store (db, std::memory_order_relaxed); }

    // Request a short raised-cosine output duck around the NEXT parameter swap,
    // even if it's continuous-only (#1, 0.6.4 feedback): an A/B or preset jump can
    // move many params at once and pop, so the wrapper asks for the same masking
    // duck the engine already uses for discrete switches. Call BEFORE changing the
    // parameters. With sequence 0 (the engine API) the duck starts at the next block, so it is
    // already running when the new values arrive. With a `bulkSeq` (the processor's bulk swaps)
    // the engine adopts nothing until the swap's completion, published after its last write
    // (completeBulkApply), and the duck starts then, on the complete destination (ADR-0057). It
    // only adds to the request word (one read-modify-write), so it never cancels an A/B switch
    // still pending.
    void requestDuck (int bulkSeq = 0, std::uint32_t visit = 0, int selectedSlot = -1) noexcept;
    void publishMatchAuthority (std::uint32_t visit, int selectedSlot) noexcept;

    // A valid restore revokes the previous Match authority before touching sound.
    // Only the tail for this exact install can reopen it. Neither step controls DSP adoption.
    std::uint32_t beginRestoreMatchInstall() noexcept;
    std::uint32_t unsettledRestoreMatchInstall() const noexcept;
    bool reserveIndependentBulkMatchAuthority (std::uint32_t installVersion, std::uint32_t visit) noexcept;
    bool finishIndependentBulkMatchAuthority (std::uint32_t installVersion, std::uint32_t visit,
                                              bool settled) noexcept;
    bool publishRestoreMatchAuthority (std::uint32_t installVersion, std::uint32_t visit,
                                       int selectedSlot) noexcept;

private:
    friend struct EnableBlendTestAccess;
    friend struct WarmDryTestAccess;
    void updateDerived();
    void applyInputConditioning (float* L, float* R, int n) noexcept;

    // ADR-0004: select exact Multiband Enable endpoints. ADR-0009 permits a
    // wider retry for a finite-operand interior overflow. The same kernel
    // serves the wet and phase-aligned dry contributions.
    static float blendMultibandEnableSample (float from, float to, float blend) noexcept
    {
        if (std::abs (blend) <= 0.0f) return from;
        if (std::abs (blend - 1.0f) <= 0.0f) return to;
        const float delta = to - from;
        if (! std::isfinite (delta) && std::isfinite (from) && std::isfinite (to)
            && blend > 0.0f && blend < 1.0f) [[unlikely]]
        {
            const double weight = blend;
            return static_cast<float> ((1.0 - weight) * from + weight * to);
        }
        return from + blend * delta;
    }

    // Keep ordinary float rounding. Finite opposing endpoints can overflow
    // the subtraction even when the selected or convex result is representable.
    static float blendDryWetSample (float from, float to, float weight) noexcept
    {
        const float difference = to - from;
        if (! std::isfinite (difference) && std::isfinite (from) && std::isfinite (to))
        {
            if (juce::exactlyEqual (weight, 0.f)) return from;
            if (juce::exactlyEqual (weight, 1.f)) return to;
            return static_cast<float> ((1.0 - double (weight)) * double (from) + double (weight) * double (to));
        }
        return from + weight * difference;
    }

    // A bad stored slot has no recursive state. Only repair that slot from
    // its matching conditioned Dry sample. MultibandWidth owns bank recovery.
    static float readAlignedDry (float& aligned, float clean) noexcept
    {
        if (! std::isfinite (aligned) && std::isfinite (clean))
            aligned = clean;
        return aligned;
    }

    // `runMod` is false only for the base-rate call while an OS-path crossfade is in
    // flight: the mod algorithms (Chorus / Dimensional) belong to the wrapped path
    // whenever a factor is selected, and running the ONE chorus instance from both
    // paths in the same block would advance its LFO and delay state twice.
    //
    // `envStride` > 1 advances the drive envelope once per THAT MANY samples,
    // holding it in between, and is passed the oversampling factor for the wrapped
    // path while a crossfade is in flight. The envelope is then advanced the same
    // number of times per BLOCK by either path, so the two carry the same drive ramp
    // at the same wall-clock instant and can be mixed. At 1 (every other caller) the
    // loop is the original one, unchanged and bit-identical.
    bool processNonlinearRegion (float* L, float* R, int n, double rate,
                                 bool runMod = true, int envStride = 1) noexcept;
    LaneOversampling* currentOversampler() noexcept;

    // True when two snapshots differ in a control that would click if applied
    // instantly (so the switch must be ducked rather than applied live).
    static bool discreteDiffers (const EngineParameters& a, const EngineParameters& b) noexcept;
    // True when two snapshots are BITWISE identical in every field (floats by
    // bit pattern, so NaN == NaN and +0 != -0) -- the Wave-5 steady-state gate.
    // Like discreteDiffers/copyContinuous, this list must cover every
    // EngineParameters field: a new field MUST be added here too, or an edit
    // to it would be ignored while nothing else changes.
    static bool sameParameters (const EngineParameters& a, const EngineParameters& b) noexcept;
    // True when the SIGNAL PATH differs in a discrete field (excludes Level-Match / Bypass):
    // the trigger for re-arming the loudness measurement at a duck bottom (#1). Continuous
    // changes are not compared (F13(2), KI-030).
    static bool processingDiffers (const EngineParameters& a, const EngineParameters& b) noexcept;
    // True when a switch from `a` to `b` can change anything the Level-Match measurement reads
    // -- the wet at the loudness tap, the dry reference, or the predict's inputs -- so the
    // published value no longer describes the sound that will play. A different question from
    // processingDiffers (the path re-arm): this one decides whether a Level-Match-engaging bottom
    // may land the applied gain on the published value (ADR-0007, Amendment 2026-09-24), whether
    // an A/B injection re-arms the analysis, and whether a same-rate re-prepare keeps the
    // published result (both ADR-0007, Amendment of 2026-09-24, F13(2)). Its callers hand it each state
    // with the Velvet Density that state plays (measurementChangeFrom, the A/B record): read raw, a
    // non-finite Density is a change the Velvet never makes (ADR-0007, Note of 2026-09-26).
    static bool measurementInputsDiffer (const EngineParameters& a, const EngineParameters& b) noexcept;
    // `s` with the Velvet Density it PLAYS: its own when finite, else `held`. VelvetNoise::setDensity ignores
    // a non-finite density (ADR-0009) and the module keeps the one it holds, so a non-finite Density is no
    // density, not a different one; the Level-Match comparisons read it this way (ADR-0007, Note of 2026-09-26,
    // the non-finite Velvet Density).
    static EngineParameters withPlayedVelvetDensity (EngineParameters s, float held) noexcept
    {
        if (! std::isfinite (s.velvetDensity)) s.velvetDensity = held;
        return s;
    }
    // measurementInputsDiffer for adopting `to` after the state being heard (p), each with the Velvet Density
    // it plays: a non-finite one in `to` leaves the Velvet on p's.
    bool measurementChangeFrom (const EngineParameters& to) const noexcept;
    // Copies only the continuous (smoothed) fields, leaving discrete ones intact.
    static void copyContinuous (EngineParameters& dst, const EngineParameters& src) noexcept;

    double sr = 44100.0;
    int    maxBlock = 512;

    EngineParameters p;

    // DSP modules
    HaasProcessor  haas;
    VelvetNoise    velvet;
    ChorusEngine   chorus;
    MultibandWidth multiband;
    MonoMaker      monoMaker;     // post-Mix low-frequency mono (in place)
    SoloMonitor    soloMonitor;   // POST-EVERYTHING Band Solo audition filter
    LoudnessMatch  loudness;
    CorrelationMeter correlation;
    LevelMeters    levels;
    ScopeBuffer    scope;

    // Oversamplers for 2x / 4x / 8x (orders 1 / 2 / 3). Off = bypass.
    std::unique_ptr<LaneOversampling> os2, os4, os8;
    // Written by prepare() on the host's thread, read by predictLatency() on the
    // message thread (the processor's D-1 latency timer) and by getLatencySamples()
    // on the audio thread. Relaxed atomics: they carry no ordering of their own --
    // the processor's release/acquire request flag orders a prepare's values before
    // the tick that reports them -- but a plain int read while prepare() rewrites
    // it is a data race, and a host that prepares off the message thread makes
    // that overlap reachable (round 15, ER-STATE-19). A relaxed load is a plain
    // load on every supported ISA, so the audio thread pays nothing.
    std::atomic<int> latency2 { 0 }, latency4 { 0 }, latency8 { 0 };

    // Smoothed continuous controls (avoid zipper noise / clicks -- #1).
    juce::SmoothedValue<float> widthSmooth, mixSmooth, outGainSmooth, matchGainSmooth;
    juce::SmoothedValue<float> balanceSmooth, outBalanceSmooth, driveSmooth, driveBlendSmooth;
    juce::SmoothedValue<float> polLSmooth, polRSmooth; // smoothed polarity sign (no click)

    // Click-free discrete switching (feedback #10 / #11). A change to a discrete
    // control is applied at the BOTTOM of a short raised-cosine "duck": fade the
    // output down with the OLD settings, swap in the new settings while silent,
    // fade back up. The cosine has zero slope at the bottom so the seam is
    // inaudible even on bypass / algorithm changes during playback.
    enum class SwitchState { Normal, FadeOut, FadeIn };
    SwitchState switchState = SwitchState::Normal;
    float switchPhase = 1.0f;   // 1 = full level, 0 = silent
    // Asymmetric duck: a quick fade-OUT pulls the old state to silence, then a
    // noticeably longer, gentle fade-IN eases the new state up. A short symmetric
    // duck removed the click but a big A/B / preset level jump still "swelled" on
    // the way back in (0.6.6 feedback #1); stretching only the fade-in turns that
    // jump into an inaudible ramp without adding any perceptible delay.
    float switchIncOut = 0.0f;  // per-sample phase step on the way down (~6 ms)
    float switchIncIn  = 0.0f;  // per-sample phase step on the way up   (~28 ms)
    EngineParameters pendingP;  // snapshot to adopt once the duck reaches silence
    bool  pendingAlgoReset = false;
    // A FORCED duck (A/B / preset / undo) keeps the OLD state live through the
    // fade-out and swaps EVERYTHING -- continuous included -- at the silent bottom,
    // snapping the smoothers there, so no parameter (smoothed or not) can pop
    // mid-fade. A normal discrete duck still applies continuous immediately (#1).
    // Forced-ness is never dropped by fade timing: a forced request landing while
    // an ORDINARY duck is still fading out upgrades that duck in place (same fade,
    // forced bottom, dry-fill stays off -- see the FadeOut upgrade branch in
    // setParameters); landing during FadeIn it re-ducks via beginForcedDuck.
    bool  pendingForced = false;
    // An ORDINARY duck makes its continuous controls live at once (copyContinuous), so by the
    // bottom `p` already holds them and cannot show what changed. Set when any snapshot made live
    // during this duck changed a Level-Match measurement input (measurementChangeFrom); retired by
    // the bottom that reports it, by reset() and at every fresh fade-out entry (ADR-0007, Note of
    // 2026-09-26). A forced duck makes nothing live: its bottom's (p, pendingP) test is complete.
    bool  duckMeasDirty = false;
    // Set by primeParameters() when the snapshot it adopts changes a Level-Match measurement
    // input; read and cleared by prepare(), which keeps the published result only if it did not.
    bool  primeMeasChanged = false;
    // True only while prepare() runs its reset() for a re-prepare that KEEPS the Level-Match
    // result (same sample rate, same measurement inputs): reset() then re-arms the matcher's
    // analysis (softReset) instead of flushing it (ADR-0007, Amendment of 2026-09-24, F13(2) Q5).
    bool  keepMatchResult = false;
    // Dry-fill for the FORCED duck: while a forced duck is in flight the output is
    // crossfaded against the delay-aligned RAW input (the true-bypass ring, whose
    // writes are always warm -- H9) instead of dipping to silence, so an undo /
    // redo / A/B / preset jump is heard as a short dip to the dry signal rather
    // than a brief dropout. The swap still happens at PROCESSED weight 0, so every
    // silent-bottom masking property (smoother snap, wholesale reset, OS latch) is
    // unchanged. Engaged only when the swap keeps the reported latency (otherwise
    // the ring read offset would jump at full dry weight -- those rare swaps keep
    // the original duck-to-silence).
    //
    // Rapid consecutive swaps (a second undo/redo/discrete change arriving while a
    // prior forced duck is still fading) are handled by two latch rules, applied in
    // setParameters (see beginForcedDuck):
    //   * dryDuckLat is (re)latched to the currently-heard latency ONLY at a fresh
    //     fade-out entry (the state heard through this duck's fade-out == its
    //     fade-in, so one offset is valid); it never moves mid-fade, so the dry
    //     read position can never jump.
    //   * dryDuck is recomputed at each fresh forced duck and only ANDed-down by a
    //     same-duck retarget (a later target that turns the swap latency-crossing
    //     disables dry-fill); it is never re-enabled mid-fade. So a second swap
    //     never reuses the first swap's stale decision or offset, and a
    //     latency-changing swap never reads from an incorrect delay position.
    // Ordinary discrete ducks set dryDuck=false (duck-to-silence, unchanged).
    //
    // The fill is presented at the OUTPUT-STAGE level heard when the duck began
    // (dryDuckGainL/R, latched at fade-out entry exactly like dryDuckLat): the
    // raw ring carries the unity-level input, but the processed path around the
    // swap is scaled by Output Gain (or the Match gain) x Output Balance -- at
    // an extreme setting (e.g. -24 dB) an unscaled fill would burst in up to
    // 24 dB louder than the surrounding audio (the 0.8.10 undo/redo Mix-toggle
    // spike). Latched, not live: the smoothers SNAP to the new state at the
    // silent bottom, where the fill is at FULL weight -- a live gain would step
    // audibly there, while the latched old-state gain keeps the fill continuous
    // and the new level simply fades in over it (the same masked level jump a
    // forced swap always had). At unity gain/balance the fill is bit-identical
    // to the pre-fix arithmetic. True bypass is unaffected (it presents the raw
    // ring at unity by design).
    bool  dryDuck    = false;
    int   dryDuckLat = 0;       // ring read offset, latched at fade-out entry (never moves mid-fade)
    float dryDuckGainL = 1.0f;  // fill presentation gain, latched with dryDuckLat
    float dryDuckGainR = 1.0f;
    void  snapSmoothers() noexcept;

    static constexpr float kNoInject = -1000.0f;
    std::atomic<float> matchInject { kNoInject }; // pending engine-API match restore (injectMatchGainDb)
    // The request word (message thread -> audio thread; lock-free): a forced duck around a bulk param
    // swap (#1, 0.6.4), an A/B switch with its two slot indices, a forget, and -- ADR-0057 -- the
    // swap's sequence and its completion. EVERY modification is a read-modify-write (CAS, fetch_or,
    // exchange), never a plain store, so every later modification continues the release sequence of a
    // completion. Taken whole by an ACQUIRE exchange, so the fields never tear:
    //   bits 0-2   duck, A/B switch, forget      bits 4-7 / 8-11   the switch's source / destination slot
    //   bit  12    the completion flag           bits 13-16        the request's sequence (0: engine API)
    //   bits 17-20 completion sequence; bits 21-51 non-reused Match visit
    //   bit 3 ready authority descriptor; bit 52 same-visit switch
    //   bits 53-54 selected slot (0 unknown, 1 A, 2 B)
    using RequestWord = std::uint64_t;
    static_assert (std::atomic<RequestWord>::is_always_lock_free);
    std::atomic<RequestWord> duckRequest { 0 };
    static constexpr int kReqDuck = 1, kReqAbSwitch = 2, kReqAbForget = 4;
    static constexpr int kReqFromShift = 4, kReqToShift = 8, kReqSlotMask = 0xF;
    static constexpr int kReqSlotBits = (kReqSlotMask << kReqFromShift) | (kReqSlotMask << kReqToShift);
    static constexpr int kReqDone = 1 << 12, kReqSeqShift = 13, kReqDoneShift = 17, kReqSeqMask = 0xF;
    static constexpr int kReqSeqBits  = kReqSeqMask << kReqSeqShift;
    static constexpr int kReqDoneBits = kReqDone | (kReqSeqMask << kReqDoneShift);
    static constexpr RequestWord kReqAuthority = RequestWord { 1 } << 3;
    static constexpr RequestWord kReqSameVisitSwitch = RequestWord { 1 } << 52;
    static constexpr int kReqVisitShift = 21, kReqSelectedSlotShift = 53;
    static constexpr RequestWord kReqVisitMask = 0x7fffffffu;
    static constexpr RequestWord kReqLowerMask = (RequestWord { 1 } << kReqVisitShift) - 1;
    static constexpr RequestWord kReqAuthorityBits = ~kReqLowerMask | kReqAuthority;

    // High 31 bits: a non-reused restore install version. Low 32: the visit floor.
    // The middle bit opens authority after the corresponding descriptor is published.
    static constexpr unsigned kRestoreVersionShift = 33;
    static constexpr RequestWord kRestoreReady = RequestWord { 1 } << 32;
    static constexpr RequestWord kRestoreVisitFloorMask = kRestoreReady - 1;
    static constexpr RequestWord kRestoreVersionLimit = ~RequestWord { 0 } >> kRestoreVersionShift;
    static constexpr RequestWord kRestoreExhausted = kRestoreVersionLimit << kRestoreVersionShift;
    std::atomic<RequestWord> matchInstallFence { kRestoreReady | 1 };
    static RequestWord matchDescriptor (std::uint32_t visit, int selectedSlot) noexcept;
    static_assert (kAbSlots <= kReqSlotMask + 1, "an A/B slot index fits its field of the request word");
    static_assert (kBulkSeqCount == kReqSeqMask, "a bulk swap's sequence fits its field of the request word");

    // THE HANDSHAKE'S AUDIO-THREAD STATE (ADR-0057). Written and read only by the takes below, on the
    // audio thread or the prepare path, which the host never runs concurrently with process().
    int  awaitSeq = 0;                   // the newest bulk swap whose request was taken and completion not (0: none)
    bool startPending = false;           // a swap's completion was taken; it starts at the first trusted snapshot
    bool stashAb = false;                // ...with this A/B switch: the first source slot, the newest destination
    bool stashNoRecord = false;          // ...whose request came with a forget: nothing recorded for the source
    int  stashFrom = 0, stashTo = 0;
    int  legacyReq = 0;                  // engine-API (sequence 0) requests, applied with the next trusted snapshot
    struct MatchVisit
    {
        std::uint32_t visit = 0;
        int slot = -1;
        RequestWord installFence = 0;
        bool operator== (const MatchVisit&) const noexcept = default;
    };
    struct AbRestoreOrigin
    {
        bool processor = false;
        std::uint32_t sameVisit = 0;
    };
    struct RequestTake { bool bulk = false; bool authority = false; };
    struct SnapshotTrust { bool dsp; bool authority; RequestWord installFence; };
    MatchVisit takenMatchVisit, readMatchVisit, pendingMatchVisit, playedMatchVisit;
    int matchVisitAwaitSeq = 0;
    bool matchVisitReady = false;
    AbRestoreOrigin stashOrigin, restoreOrigin;
    int matchRestrictionSlot = -1;
    // The first tagged install after boot or Forget can continue the live
    // matcher policy into its own slot; obsolete snapshots have no slot.
    bool matchNamespaceCut = true;
    void bindMatchSnapshot (SnapshotTrust) noexcept;
    bool installMatchVisit (MatchVisit visit) noexcept;
    void clearMatchNamespace() noexcept;
    void processSlice (juce::AudioBuffer<float>& buffer, bool& validVisitPass) noexcept;

    // Takes the whole word (ACQUIRE). Lower requests govern DSP trust; a new
    // authority-only descriptor in the second take disqualifies only its tag.
    RequestTake takeRequestWord() noexcept;
    // The first take, before the snapshot is read: true when no swap is awaited after it.
    bool acquireBeforeSnapshot() noexcept { (void) takeRequestWord(); return awaitSeq == 0; }
    // The second take, after the read. The snapshot is TRUSTED -- it holds every write of every swap
    // whose request was taken, and none of a newer one's -- only if no swap was awaited after the first
    // take (`clear`) and this take found no new request.
    SnapshotTrust acquireAfterSnapshot (bool clear, RequestWord installFence) noexcept
    {
        const auto taken = takeRequestWord();
        const bool dsp = clear && ! taken.bulk;
        // Opening authority after valid metadata does not change snapshot custody.
        const auto before = installFence & ~kRestoreReady;
        const auto after = matchInstallFence.load (std::memory_order_acquire) & ~kRestoreReady;
        const bool installStable = before == after
            && ((before & kRestoreVisitFloorMask) != 0 || before == kRestoreExhausted);
        return { dsp, dsp && ! taken.authority, installStable ? before : 0 };
    }
    // One take for a snapshot read before the call (and after the previous take): trusted only if no
    // swap was awaited before it and it finds no new request.
    SnapshotTrust acquireForEarlierSnapshot() noexcept
    {
        const bool wasAwaiting = awaitSeq != 0;
        const auto taken = takeRequestWord();
        const bool dsp = ! wasAwaiting && ! taken.bulk;
        // A read made by the engine API has no processor install fence before it.
        return { dsp, dsp && ! taken.authority, 0 };
    }
    // Applies what the takes left for a trusted snapshot: the engine-API requests, then a completed
    // swap's A/B bookkeeping (against the state playing, which only an in-flight duck can move). Returns
    // whether a forced duck was asked for.
    bool startTakenRequests() noexcept;
    void adoptSnapshot (const EngineParameters& np, SnapshotTrust trusted) noexcept;
    void primeSnapshot (const EngineParameters& np, SnapshotTrust trusted) noexcept;

    // THE A/B LEVEL-MATCH MEMORY (feedback #23; ADR-0007, Amendment of 2026-09-25, A/B provenance).
    // One record per slot: the value the matcher published when the slot was left, whether it was
    // MEASURED then (LoudnessMatch::isResultMeasured), the adopted state and sample rate it was
    // measured for, and -- only when it was not measured -- the post-change evidence the measure had
    // gathered for that state (LoudnessMatch::Evidence; empty for a measured record). One provenance:
    // `measured` says the value is the measure's answer; `evidence` is what the measure had toward one.
    // Written and read only by the request takes (takeRequestWord, takeRequests, switchAbSlots) and
    // restoreAbSlot(), on the audio thread or the prepare path, which JUCE never runs concurrently with
    // process(). Never serialized; a session restore forgets it (forgetAbMatchMemory).
    struct AbMatchMemory
    {
        float gainDb = 0.0f;           // 0 dB: a slot never left (the fresh-instance value)
        bool  measured = false;        // the value was the measure's confirmed answer for `measuredFor`
        bool  recoveryConfirmationPending = false;  // authority belongs to this slot
        EngineParameters measuredFor;  // the adopted state when the slot was left, with the Velvet Density it played
        double measuredAt = 0.0;       // ...and the sample rate it was measured at
        LoudnessMatch::Evidence evidence;   // not measured: the post-change evidence for `measuredFor`
    };
    AbMatchMemory abMemory[kAbSlots];
    int abRestoreSlot = -1;            // the slot the next forced bottom restores (-1: none)
    // Applies one engine-API request word: forgets, records the slot a switch leaves (unless the engine
    // never adopted it) and arms its destination's restore. Returns whether a forced duck was asked for.
    bool takeRequests (int req) noexcept;
    // The switch half of it: records the slot being left (when `record`) and arms `to`'s restore.
    void switchAbSlots (int from, int to, bool record, AbRestoreOrigin origin) noexcept;
    // Restores the armed slot's remembered value; `rearm` is the F13(2) re-arm (P1b). Returns
    // whether a value was adopted.
    bool restoreAbSlot (bool rearm) noexcept;
    void adoptRememberedMatch (float db, bool measured, bool rearm, LoudnessMatch::Evidence evidence = {},
                               bool recoveryConfirmationPending = false) noexcept;

    // Dry-path delay (integer) to align dry with wet latency in the mix.
    juce::AudioBuffer<float> dryDelayBuffer;
    int dryDelayWrite = 0;

    // Phase-matched dry for the Multiband dry/wet Mix (Known Issue #1): A(dry),
    // reconstructed through the same crossovers as the wet so a partial Mix never
    // combs (esp. the mono sum). Delayed alongside the clean dry to the OS latency.
    juce::AudioBuffer<float> dryAlignScratch;      // A(dry) for this block (from MultibandWidth)
    juce::AudioBuffer<float> dryAlignDelayBuffer;   // delay line, shares dryDelayWrite/size

    // True-bypass crossfade (Issue 2/3): the chain + analysis ALWAYS run; Bypass only
    // crossfades the OUTPUT between the processed signal and the delay-aligned RAW input.
    // bypassBlend = 0 -> processed, 1 -> bypassed; a short, sample-safe ramp (no mute).
    juce::AudioBuffer<float> bypassDelayBuffer; // raw-input delay line (latency align)
    juce::AudioBuffer<float> bypassDryScratch;  // delay-aligned raw input for this block
    int bypassDelayWrite = 0;
    juce::SmoothedValue<float> bypassBlend;

    // Oversampling latency STAND-IN (ADR-0034). The OS wrap is skipped whenever it
    // has no nonlinear/modulation work to do -- Drive at 0 with a linear algorithm --
    // and that CPU saving is deliberate and kept. What used to travel with it was the
    // wrap's LATENCY: the plug-in reported 0 in the skipped state and the factor's
    // latency in the engaged one, so Drive crossing 0.01 dB (or Algorithm crossing
    // into/out of a mod algorithm) changed the reported PDC underneath the host and
    // the host answered with a graph restart the user hears as a dropout. This ring
    // stands in for the wrap's delay in exactly the skipped state, so the delay
    // through the chain -- and therefore the number reported to the host -- depends
    // on the OVERSAMPLING SELECTION ALONE and moves only when that selection does.
    // It occupies the wrap's own place in the chain (same stage, same relative
    // alignment for everything downstream), and its read offset is the same
    // getLatencySamples() every other delay ring in this block reads.
    juce::AudioBuffer<float> osCompDelayBuffer;
    int osCompDelayWrite = 0;

    // Multiband Enable crossfade: toggling the multiband module is a short click-free
    // OUTPUT crossfade, NOT a duck-to-silence. The crossover bank stays WARM across the
    // toggle (it keeps running while the blend is non-zero, so there is no cold-start
    // settle) and its output is faded against the pre-multiband signal -- exactly the
    // bypassBlend model, localised to the multiband stage. 0 -> multiband NOT applied,
    // 1 -> fully applied; a settled toggle is bit-exact either way.
    juce::SmoothedValue<float> mbEnableBlend;
    juce::AudioBuffer<float>   preMbScratch; // pre-multiband signal: the dry side of the blend
    bool mbRunning = false;                  // is the crossover bank currently running (warm)?

    // Scratch
    juce::AudioBuffer<float> dryScratch;   // dry for the dry/wet mix (the full conditioned input)
    juce::AudioBuffer<float> loudnessRefScratch; // delay-aligned reconstruction A(dry): Level-Match dry ref (Issue 2)

    bool driveActive = false;

    // Silence->audio edge latch: on the first audible block after silence the applied
    // Level-Match gain is snapped to its pre-ducked target so it can't slam, even if the
    // host never ran the plugin while paused (click-free -- the prior block was silent).
    bool prevInputSilent = true;
    bool matchPresentationHeld = false; // invalid Measure result; keep only the audible gain

    // OS-PATH CROSSFADE (0.9.7, the ADR-0034 follow-up). Engaging or disengaging the
    // oversampling wrap swaps the whole nonlinear region between the resampled and
    // the base-rate path. That used to be LATCHED and routed through the switch
    // duck (#3) -- and the duck could not actually mask it, because the duck's gain
    // is applied at the OUTPUT stage, downstream of Haas and Velvet, whose delay
    // lines are 12-35 ms and 21 ms long. The handover's discontinuity was written
    // into those lines at full level and RE-EMERGED after the ~28 ms fade-in had
    // finished, unmasked. Measured at the Drive threshold with a 220 Hz tone: a
    // discontinuity 2.6x (Haas) and 5.8x (Velvet) the settled sample-to-sample step,
    // arriving at duck bottom + the widener's own delay, at 2x, 4x and 8x alike.
    //
    // So the swap is now a CLICK-FREE CROSSFADE at the point of the change, exactly
    // as Bypass and Multiband Enable already are -- 0 = base-rate path, 1 = wrapped
    // path -- and the Drive crossing no longer ducks at all. THIS IS ONLY POSSIBLE
    // BECAUSE OF ADR-0034: the two paths now carry the SAME latency (the wrap's
    // group delay on one side, `osCompDelayBuffer` on the other), so they are
    // sample-aligned and can be mixed. Before it they differed by 4-6 samples and
    // crossfading them would have combed.
    juce::SmoothedValue<float> osBlend;
    // Is the wrap being RUN this block? It stays running while the blend is
    // non-zero, so it goes cold only once the crossfade has fully left it -- which
    // is what preserves the CPU saving in the settled base-rate state. Going cold
    // -> warm resets it while the blend is still ~0, so its filters settle from
    // zero state under a ~0 gain: the mbRunning pattern, for the same reason.
    bool osRunning = false;
    // The wrapped path's working buffer while a crossfade is in flight (the
    // base-rate path is computed in place). Sized in prepare(), never on the audio
    // thread.
    juce::AudioBuffer<float> osPathScratch;
#if defined (ANAMORPH_DSP_TEST_SLICE_OBSERVER)
    // The DSP test target compiles its own Engine and records the boundary
    // between real slices without adding storage or a branch to the plugin.
    void (*testBetweenSlices) (const AnamorphEngine&, void*) noexcept = nullptr;
    void* testBetweenSlicesContext = nullptr;
#endif
};

} // namespace anamorph
