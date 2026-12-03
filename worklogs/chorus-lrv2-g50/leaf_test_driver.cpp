// Standalone driver for the same regression used by AnamorphTests.
#include <cstdio>
static int failures = 0;
static void check (bool ok, const char* message)
{
    if (! ok) { ++failures; std::printf ("FAIL: %s\n", message); }
}
#include "tests/lrv2_g50_tests.h"
int main()
{
    lrv2_g50_tests::test();
    std::printf ("failures=%d\n", failures);
    return failures ? 1 : 0;
}
