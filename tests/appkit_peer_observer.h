#pragma once

// Nonshipping diagnostics for one AppKit fixture. This records observations;
// it does not grant confirmation authority or change a test's result.
#include <array>
#include <atomic>
#include <cstdint>

namespace appkit_observer
{
enum Mark : std::uint32_t
{
    heartbeatAttempted = 1u << 0,
    heartbeatAccepted = 1u << 1,
    heartbeatEntered = 1u << 2,
    heartbeatCompleted = 1u << 3,
    textAttempted = 1u << 4,
    textAccepted = 1u << 5,
    textEntered = 1u << 6,
    fieldValid = 1u << 7,
    fieldInvalid = 1u << 8,
    beforeInsert = 1u << 9,
    afterInsert = 1u << 10,
    published = 1u << 11,
    callbackTailReached = 1u << 12,
    pumpReturnedAfterTail = 1u << 13
};

struct Snapshot
{
    std::uint32_t marks = 0;
    std::array<unsigned, 5> runLoopResults {};
    unsigned polls = 0;
    unsigned events = 0;
    std::uintptr_t expectedWindow = 0;
    std::uintptr_t expectedReceiver = 0;
};

class Observer
{
public:
    void mark (Mark value) noexcept { marks.fetch_or (value, std::memory_order_relaxed); }

    void setTargets (std::uintptr_t window, std::uintptr_t receiver) noexcept
    {
        expectedWindow.store (window, std::memory_order_relaxed);
        expectedReceiver.store (receiver, std::memory_order_relaxed);
    }

    void pump (int result, bool hasEvent) noexcept
    {
        // Core Foundation uses 1..4 for finished, stopped, timed out, handled.
        const auto index = result >= 1 && result <= 4 ? static_cast<unsigned> (result) : 0u;
        results[index].fetch_add (1, std::memory_order_relaxed);
        polls.fetch_add (1, std::memory_order_relaxed);
        if (hasEvent) events.fetch_add (1, std::memory_order_relaxed);
    }

    Snapshot snapshot() const noexcept
    {
        Snapshot copy;
        copy.marks = marks.load (std::memory_order_relaxed);
        for (unsigned i = 0; i != copy.runLoopResults.size(); ++i)
            copy.runLoopResults[i] = results[i].load (std::memory_order_relaxed);
        copy.polls = polls.load (std::memory_order_relaxed);
        copy.events = events.load (std::memory_order_relaxed);
        copy.expectedWindow = expectedWindow.load (std::memory_order_relaxed);
        copy.expectedReceiver = expectedReceiver.load (std::memory_order_relaxed);
        return copy;
    }

private:
    std::atomic<std::uint32_t> marks { 0 };
    std::array<std::atomic<unsigned>, 5> results {};
    std::atomic<unsigned> polls { 0 }, events { 0 };
    std::atomic<std::uintptr_t> expectedWindow { 0 }, expectedReceiver { 0 };
};

inline bool has (const Snapshot& value, Mark mark) noexcept
{
    return (value.marks & mark) != 0;
}

inline const char* classification (const Snapshot& value, bool observed) noexcept
{
    if (! has (value, textAttempted)) return "text-not-attempted";
    if (! has (value, textAccepted)) return "text-not-accepted";
    if (! has (value, textEntered)) return "text-not-entered";
    if (has (value, fieldInvalid)) return "field-invalid-at-entry";
    if (! has (value, fieldValid) || ! has (value, beforeInsert)) return "entered-before-insert";
    if (! has (value, afterInsert)) return "insert-not-returned";
    if (! has (value, published)) return "after-insert-before-publication";
    if (! observed) return "publication-not-observed";
    if (! has (value, callbackTailReached)) return "observed-before-callback-tail";
    if (! has (value, pumpReturnedAfterTail)) return "tail-reached-return-not-observed";
    return "completed-and-observed";
}
}
