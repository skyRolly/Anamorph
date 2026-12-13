#pragma once

#include <algorithm>
#include <bit>
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <span>
#include <string>

#if JUCE_INTEL
 #include <xmmintrin.h>
#endif

namespace match_reprepare_diagnostic
{
struct FloatingPointState
{
    int rounding = 0;
    unsigned exceptions = 0;
#if JUCE_INTEL
    unsigned mxcsr = 0;
 #if defined (__GNUC__) || defined (__clang__)
    unsigned short x87Control = 0, x87Status = 0;
 #endif
#elif defined (__aarch64__)
    std::uint64_t fpcr = 0, fpsr = 0;
#endif
};

inline FloatingPointState readFloatingPointState()
{
    FloatingPointState state;
    state.rounding = std::fegetround();
    state.exceptions = static_cast<unsigned> (std::fetestexcept (FE_ALL_EXCEPT));
#if JUCE_INTEL
    state.mxcsr = static_cast<unsigned> (_mm_getcsr());
 #if defined (__GNUC__) || defined (__clang__)
    __asm__ volatile ("fnstcw %0" : "=m" (state.x87Control));
    __asm__ volatile ("fnstsw %0" : "=m" (state.x87Status));
 #endif
#elif defined (__aarch64__)
    __asm__ volatile ("mrs %0, fpcr" : "=r" (state.fpcr));
    __asm__ volatile ("mrs %0, fpsr" : "=r" (state.fpsr));
#endif
    return state;
}

inline void printFloatingPointState (const char* stage, const FloatingPointState& state)
{
    std::printf ("  Test 69 FP %s: rounding=%d exceptions=0x%x", stage, state.rounding, state.exceptions);
#if JUCE_INTEL
    std::printf (" mxcsr=0x%08x", state.mxcsr);
 #if defined (__GNUC__) || defined (__clang__)
    std::printf (" x87_control=0x%04x x87_status=0x%04x",
                 static_cast<unsigned> (state.x87Control), static_cast<unsigned> (state.x87Status));
 #endif
#elif defined (__aarch64__)
    std::printf (" fpcr=0x%016llx fpsr=0x%016llx",
                 static_cast<unsigned long long> (state.fpcr), static_cast<unsigned long long> (state.fpsr));
#endif
    std::putchar ('\n');
}

inline std::uint32_t bits (float sample)
{
    return std::bit_cast<std::uint32_t> (sample);
}

inline void printDifferences (const char* name, std::span<const float> live, std::span<const float> restore,
                              std::size_t startBlock, std::size_t frames, std::size_t channels)
{
    std::size_t count = 0, first = 0, last = 0, signedZeros = 0, subnormalPairs = 0, nonFinitePairs = 0;
    double maxFiniteDifference = 0.0;
    const auto magnitude = [] (std::uint32_t word) { return word & 0x7fffffffu; };
    const auto isSubnormal = [magnitude] (std::uint32_t word)
    {
        const auto value = magnitude (word);
        return value != 0 && value < 0x00800000u;
    };
    const auto asDouble = [magnitude, isSubnormal] (float sample, std::uint32_t word)
    {
        // Floating-point conversion under DAZ can itself hide an input subnormal.
        if (isSubnormal (word))
            return std::ldexp (static_cast<double> (magnitude (word)), -149)
                         * ((word & 0x80000000u) == 0 ? 1.0 : -1.0);
        return static_cast<double> (sample);
    };

    for (std::size_t i = 0; i < live.size(); ++i)
    {
        const auto a = bits (live[i]), b = bits (restore[i]);
        if (a == b)
            continue;

        if (count++ == 0)
            first = i;
        last = i;
        signedZeros += (magnitude (a) == 0 && magnitude (b) == 0) ? 1u : 0u;
        subnormalPairs += (isSubnormal (a) || isSubnormal (b)) ? 1u : 0u;
        if (magnitude (a) < 0x7f800000u && magnitude (b) < 0x7f800000u)
            maxFiniteDifference = std::max (maxFiniteDifference, std::abs (asDouble (live[i], a)
                                                                         - asDouble (restore[i], b)));
        else
            ++nonFinitePairs;
    }

    std::printf ("  Test 69 %s: %zu/%zu differing words, %zu signed-zero pairs, %zu subnormal pairs, "
                 "%zu nonfinite pairs, max finite absolute difference %a\n",
                 name, count, live.size(), signedZeros, subnormalPairs, nonFinitePairs, maxFiniteDifference);
    if (count != 0)
    {
        const auto printSample = [&] (const char* label, std::size_t i)
        {
            const auto a = bits (live[i]), b = bits (restore[i]);
            std::printf ("    %s offset=%zu block=%zu frame=%zu channel=%zu live=%a (0x%08x) restore=%a (0x%08x)\n",
                         label, i, startBlock + i / (frames * channels), (i / channels) % frames, i % channels,
                         asDouble (live[i], a), static_cast<unsigned> (a),
                         asDouble (restore[i], b), static_cast<unsigned> (b));
        };
        printSample ("first", first);
        printSample ("last", last);
    }
}

inline void writeWord (std::ofstream& stream, float sample)
{
    const auto word = bits (sample);
    const unsigned char bytes[] {
        static_cast<unsigned char> (word), static_cast<unsigned char> (word >> 8),
        static_cast<unsigned char> (word >> 16), static_cast<unsigned char> (word >> 24)
    };
    stream.write (reinterpret_cast<const char*> (bytes), sizeof (bytes));
}

inline bool writeCapture (const char* path, std::span<const float> input,
                          std::span<const float> live, std::span<const float> restore,
                          std::span<const float> livePublished, std::span<const float> restorePublished)
{
    std::ofstream audio (path, std::ios::binary);
    std::ofstream stimulus (std::string (path) + ".input", std::ios::binary);
    if (! audio || ! stimulus)
        return false;

    for (const auto sample : input)
        writeWord (stimulus, sample);
    for (std::size_t i = 0; i < live.size(); ++i)
    {
        writeWord (audio, live[i]);
        writeWord (audio, restore[i]);
    }
    for (std::size_t i = 0; i < livePublished.size(); ++i)
    {
        writeWord (audio, livePublished[i]);
        writeWord (audio, restorePublished[i]);
    }

    audio.close();
    stimulus.close();
    std::printf ("  Test 69 capture: input_words=%zu output_words_per_lane=%zu published_words_per_lane=%zu\n",
                 input.size(), live.size(), livePublished.size());
    return audio.good() && stimulus.good();
}
} // namespace match_reprepare_diagnostic
