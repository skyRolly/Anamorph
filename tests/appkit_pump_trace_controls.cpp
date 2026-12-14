#include "appkit_pump_trace.h"
#include <csignal>
#include <time.h>

int main (int argc, char** argv)
{
    using namespace appkit_pump_trace;
    if (argc != 2) return 2;
    timespec cpu {};
    if (clock_gettime (CLOCK_THREAD_CPUTIME_ID, &cpu) != 0) return 4;
    Trace trace (argv[1]);
    trace.mark (setupStart);
    trace.nextCase (0x24);
    trace.mark (postStart);
    trace.mark (postResult, 1);
    trace.mark (waitStart);
    trace.mark (cfStart);
    // Mimic an external watchdog killing the process before cfEnd or cleanup.
    ::kill (::getpid(), SIGKILL);
    return 3;
}
