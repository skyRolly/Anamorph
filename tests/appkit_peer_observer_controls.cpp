#include "appkit_peer_observer.h"
#include <cstdio>
#include <cstring>

using namespace appkit_observer;

static int failures = 0;

static void expect (bool ok, const char* label)
{
    if (! ok)
    {
        std::fprintf (stderr, "observer control failed: %s\n", label);
        ++failures;
    }
}

static bool is (const Observer& observer, bool ready, const char* expected)
{
    return std::strcmp (classification (observer.snapshot(), ready), expected) == 0;
}

int main()
{
    Observer observer;
    observer.setTargets (0x123u, 0x456u);
    expect (observer.snapshot().expectedWindow == 0x123u
            && observer.snapshot().expectedReceiver == 0x456u, "target identities");
    expect (is (observer, false, "text-not-attempted"), "not attempted");
    observer.mark (heartbeatAttempted);
    observer.mark (heartbeatAccepted);
    expect (! has (observer.snapshot(), heartbeatEntered), "missing heartbeat detected");
    observer.mark (heartbeatEntered);
    observer.mark (heartbeatCompleted);
    expect (has (observer.snapshot(), heartbeatCompleted), "heartbeat completion detected");
    observer.mark (textAttempted);
    expect (is (observer, false, "text-not-accepted"), "refused post");
    observer.mark (textAccepted);
    expect (is (observer, false, "text-not-entered"), "suppressed callback");
    observer.mark (textEntered);
    expect (is (observer, false, "entered-before-insert"), "entry without field");
    observer.mark (fieldValid);
    expect (is (observer, false, "entered-before-insert"), "omitted insert");
    observer.mark (beforeInsert);
    expect (is (observer, false, "insert-not-returned"), "insert did not return");
    observer.mark (afterInsert);
    expect (is (observer, false, "after-insert-before-publication"), "omitted publication");
    observer.mark (published);
    expect (is (observer, false, "publication-not-observed"), "unobserved publication");
    expect (is (observer, true, "observed-before-callback-tail"), "omitted callback tail");
    observer.mark (callbackTailReached);
    expect (is (observer, true, "tail-reached-return-not-observed"), "omitted pump return");
    observer.mark (pumpReturnedAfterTail);
    expect (is (observer, true, "completed-and-observed"), "complete positive path");
    Observer invalid;
    invalid.mark (textAttempted); invalid.mark (textAccepted);
    invalid.mark (textEntered); invalid.mark (fieldInvalid);
    expect (is (invalid, true, "field-invalid-at-entry"), "invalid SafePointer");
    for (int code = 0; code <= 4; ++code) observer.pump (code, code == 4);
    const auto copy = observer.snapshot();
    expect (copy.polls == 5 && copy.events == 1, "pump and event counts");
    for (auto count : copy.runLoopResults) expect (count == 1, "CF result count");
    if (failures != 0) return 1;
    std::puts ("AppKit observer controls: positive and omission cases passed");
    return 0;
}
