#pragma once

// Nonshipping, single-writer observer. The shared file retains committed
// records if the native test is killed while inside an AppKit operation.
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <fcntl.h>
#include <new>
#include <stdexcept>
#include <sys/mman.h>
#include <unistd.h>

namespace appkit_pump_trace
{
constexpr std::uint64_t magic = 0x31504d5550544b41ULL; // AKTPUMP1, little endian
constexpr std::uint32_t capacity = 16384;

enum Point : std::uint32_t
{
    setupStart = 1, caseStart, setupComplete, postStart, postResult,
    waitStart, cfStart, cfEnd, nextStart, nextEnd, sendStart, sendEnd,
    callbackStart, insertStart, insertEnd, publishStart, publishEnd,
    callbackEnd, observed, waitEnd, testEnd, cfCpuStart, cfCpuEnd, cfActivity
};

struct Event
{
    std::uint64_t nanoseconds, value;
    std::uint32_t point, caseNumber;
};

struct Buffer
{
    std::uint64_t identifier = magic;
    std::uint32_t version = 1, slots = capacity;
    std::atomic<std::uint32_t> count { 0 }, dropped { 0 };
    std::uint64_t reserved = 0;
    Event events[capacity] {};
};

static_assert (sizeof (std::atomic<std::uint32_t>) == sizeof (std::uint32_t));
static_assert (std::atomic<std::uint32_t>::is_always_lock_free);
static_assert (offsetof (Buffer, events) == 32 && sizeof (Event) == 24);

class Trace
{
public:
    explicit Trace (const char* path)
    {
        if (path == nullptr || *path == 0)
            throw std::runtime_error ("missing AppKit pump trace destination");
        const int fd = ::open (path, O_RDWR | O_CREAT | O_EXCL, 0600);
        if (fd < 0) throw std::runtime_error ("cannot create AppKit pump trace");
        if (::ftruncate (fd, static_cast<off_t> (sizeof (Buffer))) != 0)
        {
            ::close (fd);
            throw std::runtime_error ("cannot size AppKit pump trace");
        }
        void* mapped = ::mmap (nullptr, sizeof (Buffer), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        ::close (fd);
        if (mapped == MAP_FAILED) throw std::runtime_error ("cannot map AppKit pump trace");
        buffer = ::new (mapped) Buffer {};
    }

    ~Trace() { if (buffer != nullptr) ::munmap (buffer, sizeof (Buffer)); }
    Trace (const Trace&) = delete;
    Trace& operator= (const Trace&) = delete;

    void nextCase (std::uint64_t key)
    {
        ++currentCase;
        mark (caseStart, key);
    }

    void mark (Point point, std::uint64_t value = 0) noexcept
    {
        const auto index = buffer->count.load (std::memory_order_relaxed);
        if (index >= capacity)
        {
            buffer->dropped.fetch_add (1, std::memory_order_relaxed);
            return;
        }
        const auto now = std::chrono::steady_clock::now().time_since_epoch();
        const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds> (now).count();
        buffer->events[index] = { static_cast<std::uint64_t> (ns), value,
                                  static_cast<std::uint32_t> (point), currentCase };
        buffer->count.store (index + 1, std::memory_order_release);
    }

private:
    Buffer* buffer = nullptr;
    std::uint32_t currentCase = 0;
};
}
