#pragma once

// Test-only, single-writer recorder. The launcher reads the committed prefix
// after the child exits, including when its watchdog interrupted an operation.
#include <CoreFoundation/CoreFoundation.h>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <ctime>
#include <fcntl.h>
#include <limits>
#include <new>
#include <stdexcept>
#include <sys/mman.h>
#include <unistd.h>

namespace appkit_pump_trace
{
constexpr std::uint64_t magic = 0x34504d5550544b41ULL; // AKTPUMP4, little endian
// Keep the original 16384 slots available even if phase recording fills up.
constexpr std::uint32_t phaseLimit = 16384;
constexpr std::uint32_t capacity = 16384 + phaseLimit;
constexpr auto missingCpu = std::numeric_limits<std::uint64_t>::max();

enum class Point : std::uint32_t
{
    capturedView = 1, caseBegin, postBegin, postResult, waitBegin,
    cfBegin, cfEnd, dequeueBegin, dequeueEnd, sendBegin, sendEnd,
    callbackEntry, callbackThread, receiverGuard, insertBegin, insertEnd,
    publishBegin, publishEnd, waitResult, cfActivity
};

struct Event
{
    std::uint64_t wallNs, cpuNs, value;
    std::uint32_t point, caseNumber;
};

struct Buffer
{
    std::uint64_t identifier = magic;
    std::uint32_t version = 4, slots = capacity;
    std::atomic<std::uint32_t> count { 0 }, dropped { 0 };
    std::uint64_t reserved = 0;
    Event events[capacity];
};

static_assert (sizeof (std::atomic<std::uint32_t>) == sizeof (std::uint32_t));
static_assert (std::atomic<std::uint32_t>::is_always_lock_free);
static_assert (offsetof (Buffer, events) == 32 && sizeof (Event) == 32);

class Trace
{
public:
    explicit Trace (const char* path)
    {
        const int fd = ::open (path, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
        if (fd < 0) throw std::runtime_error ("cannot create AppKit pump trace");
        // Allocate and check the backing file before mapping. A sparse file
        // can report success at ftruncate but later fault on its first store.
        const char zeros[4096] {};
        for (auto remaining = sizeof (Buffer); remaining != 0;)
        {
            const auto bytes = remaining < sizeof (zeros) ? remaining : sizeof (zeros);
            if (::write (fd, zeros, bytes) != static_cast<ssize_t> (bytes))
            {
                ::close (fd);
                throw std::runtime_error ("cannot allocate AppKit pump trace backing");
            }
            remaining -= bytes;
        }
        if (::fsync (fd) != 0)
        {
            ::close (fd);
            throw std::runtime_error ("cannot commit AppKit pump trace backing");
        }
        auto* mapped = ::mmap (nullptr, sizeof (Buffer), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        ::close (fd);
        if (mapped == MAP_FAILED) throw std::runtime_error ("cannot map AppKit pump trace");
        buffer = ::new (mapped) Buffer;
    }

    ~Trace() { ::munmap (buffer, sizeof (Buffer)); }
    Trace (const Trace&) = delete;
    Trace& operator= (const Trace&) = delete;

    void beginCase (std::uint64_t key) noexcept
    {
        ++caseNumber;
        mark (Point::caseBegin, key);
    }

    void mark (Point point, std::uint64_t value = 0) noexcept
    {
        const auto index = buffer->count.load (std::memory_order_relaxed);
        if (index >= capacity || (point == Point::cfActivity && phases >= phaseLimit))
        {
            buffer->dropped.fetch_add (1, std::memory_order_relaxed);
            return;
        }

        if (point == Point::cfActivity) ++phases;
        auto cpu = missingCpu;
        // V4 samples the same thread around the existing AppKit calls too.
        if (point == Point::cfBegin || point == Point::cfEnd || point == Point::cfActivity
            || point == Point::dequeueBegin || point == Point::dequeueEnd
            || point == Point::sendBegin || point == Point::sendEnd)
        {
            timespec stamp {};
            if (::clock_gettime (CLOCK_THREAD_CPUTIME_ID, &stamp) == 0)
                cpu = static_cast<std::uint64_t> (stamp.tv_sec) * 1000000000ULL
                      + static_cast<std::uint64_t> (stamp.tv_nsec);
        }
        // This clock records elapsed time only. Neither deadline uses it.
        const auto wall = ::clock_gettime_nsec_np (CLOCK_MONOTONIC_RAW);
        buffer->events[index] = { wall, cpu, value,
                                  static_cast<std::uint32_t> (point), caseNumber };
        buffer->count.store (index + 1, std::memory_order_release);
    }

private:
    Buffer* buffer = nullptr;
    std::uint32_t caseNumber = 0;
    std::uint32_t phases = 0;
};

// One current-loop observer for the traced text wait only. No source, event,
// timer or wakeup. Other modes need not be visible. An activity gives a
// phase boundary, never the identity of the source which actually fired.
class PumpObserver
{
public:
    explicit PumpObserver (Trace* destination) noexcept : trace (destination)
    {
        if (trace == nullptr) return;
        CFRunLoopObserverContext context { 0, this, nullptr, nullptr, nullptr };
        observer = CFRunLoopObserverCreate (nullptr, kCFRunLoopAllActivities, true, 0,
                                            observe, &context);
        if (observer == nullptr) return;
        auto* loop = CFRunLoopGetCurrent();
        CFRunLoopAddObserver (loop, observer, kCFRunLoopDefaultMode);
        installed = CFRunLoopContainsObserver (loop, observer, kCFRunLoopDefaultMode);
    }

    ~PumpObserver()
    {
        active = false;
        if (observer == nullptr) return;
        CFRunLoopObserverInvalidate (observer);
        CFRelease (observer);
    }

    PumpObserver (const PumpObserver&) = delete;
    PumpObserver& operator= (const PumpObserver&) = delete;

    void begin() noexcept
    {
        if (trace == nullptr) return;
        trace->mark (Point::cfBegin, installed ? 1u : 0u);
        depth = 0;
        active = installed;
    }

    void end (SInt32 status) noexcept
    {
        active = false;
        if (trace != nullptr) trace->mark (Point::cfEnd, static_cast<std::uint64_t> (status));
    }

private:
    static void observe (CFRunLoopObserverRef, CFRunLoopActivity activity, void* info) noexcept
    {
        auto& self = *static_cast<PumpObserver*> (info);
        if (! self.active) return;
        if (activity == kCFRunLoopEntry) ++self.depth;
        self.trace->mark (Point::cfActivity, (self.depth << 32) | static_cast<std::uint64_t> (activity));
        if (activity == kCFRunLoopExit && self.depth != 0) --self.depth;
    }

    Trace* const trace;
    CFRunLoopObserverRef observer = nullptr;
    std::uint64_t depth = 0;
    bool installed = false, active = false;
};
}
