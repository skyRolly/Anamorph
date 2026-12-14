#pragma once

// Nonshipping diagnostic on codex/test61-phase2 only. The ordinary product
// test is unchanged on main. This records flags from the same comparison that
// supplies this diagnostic's ordered equality result.
#include <bit>
#include <cstdint>

namespace test61_phase2
{
struct Observation
{
    std::uint32_t lhs, rhs, mxcsrBefore, mxcsrAfter;
    unsigned char zf, pf, cf, branchEqual;
};

#if defined(__x86_64__) && (defined(__clang__) || defined(__GNUC__))
extern "C" __attribute__((noinline, used)) bool anamorph_test61_phase2_compare (
    float lhs, float rhs, Observation& s)
{
    __asm__ volatile (
        "stmxcsr %[before]\n\t"
        "vmovd %[a], %[abits]\n\t"
        "vmovd %[b], %[bbits]\n\t"
        "vucomiss %[b], %[a]\n\t"
        "setz %[zf]\n\t"
        "setp %[pf]\n\t"
        "setb %[cf]\n\t"
        "jne 1f\n\t"
        "jp 1f\n\t"
        "movb $1, %[branch]\n\t"
        "jmp 2f\n\t"
        "1: movb $0, %[branch]\n\t"
        "2:\n\t"
        "stmxcsr %[after]\n\t"
        : [before] "=m" (s.mxcsrBefore), [after] "=m" (s.mxcsrAfter),
          [abits] "=m" (s.lhs), [bbits] "=m" (s.rhs),
          [zf] "=m" (s.zf), [pf] "=m" (s.pf), [cf] "=m" (s.cf),
          [branch] "=m" (s.branchEqual)
        : [a] "x" (lhs), [b] "x" (rhs)
        : "cc", "memory");
    return s.branchEqual != 0;
}
#else
#error Test 61 Phase II comparison observer requires x86_64 Clang or GCC.
#endif
} // namespace test61_phase2
