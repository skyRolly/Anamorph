#include "RealtimeAnnotations.h"
#include <cstdlib>

#if !__has_feature(realtime_sanitizer)
#error "This control requires RealtimeSanitizer"
#endif

static void* volatile allocation = nullptr;
static volatile int value = 11;

[[gnu::noinline]] static int realtimeCallback() noexcept ANAMORPH_NONBLOCKING
{
    return value;
}

int main()
{
    auto* p = std::malloc(64);
    if (p == nullptr)
        return 2;
    allocation = p;
    const int result = realtimeCallback();
    std::free(p);
    return result == 11 ? 0 : 1;
}
