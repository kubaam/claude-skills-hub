---
name: systems-engineering
description: "Systems engineering and low-level architecture: manual memory management, raw pointer safety, cache line alignment, SIMD vectorization (AVX2/AVX-512), NT syscalls, I/O Completion Ports (IOCP), lock-free queues, WinDbg/GDB debugging, hardware profiling (VTune/ETW/Tracy), and deterministic systems. Auto-use for any native C/C++/Rust systems programming, high-performance computing, kernel/NT syscall interaction, memory allocator, concurrency, or performance bottleneck task."
---

# Systems Architecture, Native Engineering & Bare-Metal Optimization

This skill provides expert directives, memory layout contracts, and production-ready, strictly typed C++20 implementations for low-level systems programming, lock-free concurrency, SIMD vectorization, NT syscalls, and high-throughput I/O architectures.

---

## 1. Manual Memory Management & Raw Pointer Safety

High-performance native systems enforce strict manual memory lifetimes. Operating without garbage collection requires deterministic linear allocators, slab pools, memory-mapped virtual allocations, and hardware MMU guard-page boundaries.

```text
ARENA ALLOCATOR WITH HARDWARE GUARD PAGE SENTINEL
┌───────────────────────────────┬───────────────────────────────┬──────────────┐
│ Committed Usable Arena Memory │ Committed Usable Arena Memory │ GUARD PAGE   │
│ Offset: 0x0000 -> 0x0FFF      │ Offset: 0x1000 -> 0x1FFF      │ PAGE_GUARD   │
│ [Object A] [Object B] [Object C]                              │ MMU Fault Trap
└───────────────────────────────┴───────────────────────────────┴──────────────┘
 ◄────────────────────── Total Capacity ────────────────────────►
```

### Complete Implementation: Aligned Virtual Arena Allocator with Hardware Boundary Defense

```cpp
#include <windows.h>
#include <cstdint>
#include <cstddef>
#include <new>
#include <utility>
#include <stdexcept>
#include <iostream>

class LinearArenaAllocator {
public:
    explicit LinearArenaAllocator(size_t capacity_bytes) 
        : capacity_(RoundToPageSize(capacity_bytes)),
          offset_(0) 
    {
        // 1. Reserve virtual address range including an extra 4 KB guard page at the boundary
        const size_t total_reservation = capacity_ + 4096;
        base_address_ = static_cast<uint8_t*>(VirtualAlloc(
            nullptr, 
            total_reservation, 
            MEM_RESERVE, 
            PAGE_NOACCESS
        ));

        if (!base_address_) {
            throw std::bad_alloc();
        }

        // 2. Commit the usable memory region as READWRITE
        if (!VirtualAlloc(base_address_, capacity_, MEM_COMMIT, PAGE_READWRITE)) {
            VirtualFree(base_address_, 0, MEM_RELEASE);
            throw std::bad_alloc();
        }

        // 3. Commit the terminal 4 KB page with PAGE_GUARD to catch buffer overflows in hardware
        void* guard_page_addr = base_address_ + capacity_;
        if (!VirtualAlloc(guard_page_addr, 4096, MEM_COMMIT, PAGE_READWRITE | PAGE_GUARD)) {
            VirtualFree(base_address_, 0, MEM_RELEASE);
            throw std::bad_alloc();
        }
    }

    ~LinearArenaAllocator() noexcept {
        if (base_address_) {
            VirtualFree(base_address_, 0, MEM_RELEASE);
            base_address_ = nullptr;
        }
    }

    // Non-copyable, movable
    LinearArenaAllocator(const LinearArenaAllocator&) = delete;
    LinearArenaAllocator& operator=(const LinearArenaAllocator&) = delete;

    LinearArenaAllocator(LinearArenaAllocator&& other) noexcept 
        : capacity_(other.capacity_),
          offset_(other.offset_),
          base_address_(other.base_address_) 
    {
        other.base_address_ = nullptr;
        other.offset_ = 0;
        other.capacity_ = 0;
    }

    LinearArenaAllocator& operator=(LinearArenaAllocator&& other) noexcept {
        if (this != &other) {
            if (base_address_) {
                VirtualFree(base_address_, 0, MEM_RELEASE);
            }
            capacity_ = other.capacity_;
            offset_ = other.offset_;
            base_address_ = other.base_address_;
            other.base_address_ = nullptr;
            other.offset_ = 0;
            other.capacity_ = 0;
        }
        return *this;
    }

    // Allocate memory aligned to 'alignment' (must be a power of two)
    [[nodiscard]] void* Allocate(size_t size, size_t alignment = alignof(std::max_align_t)) {
        if ((alignment & (alignment - 1)) != 0) {
            throw std::invalid_argument("Alignment must be a power of two");
        }

        const uintptr_t current_ptr = reinterpret_cast<uintptr_t>(base_address_ + offset_);
        const uintptr_t aligned_ptr = (current_ptr + (alignment - 1)) & ~(alignment - 1);
        const size_t padding = aligned_ptr - current_ptr;

        if (offset_ + padding + size > capacity_) {
            throw std::bad_alloc(); // Arena exhausted
        }

        offset_ += (padding + size);
        return reinterpret_cast<void*>(aligned_ptr);
    }

    // Construct an object in-place using perfect forwarding
    template <typename T, typename... Args>
    [[nodiscard]] T* Create(Args&&... args) {
        void* mem = Allocate(sizeof(T), alignof(T));
        return ::new (mem) T(std::forward<Args>(args)...);
    }

    // Reset arena pointer for instantaneous O(1) bulk deallocation
    void Reset() noexcept {
        offset_ = 0;
    }

    [[nodiscard]] size_t GetAllocatedBytes() const noexcept { return offset_; }
    [[nodiscard]] size_t GetTotalCapacity() const noexcept { return capacity_; }

private:
    static size_t RoundToPageSize(size_t bytes) noexcept {
        constexpr size_t PAGE_SIZE = 4096;
        return (bytes + PAGE_SIZE - 1) & ~(PAGE_SIZE - 1);
    }

    size_t capacity_;
    size_t offset_;
    uint8_t* base_address_;
};
```

---

## 2. Cache Line Alignment & Hardware Coherence

Modern x86-64 microarchitectures service memory via 64-byte cache lines. Poorly aligned multi-threaded structs incur severe false-sharing penalties (cache invalidation loops between CPU cores).

```text
CPU CORE 0 CACHE (L1)                         CPU CORE 1 CACHE (L1)
┌──────────────────────────────────────┐      ┌──────────────────────────────────────┐
│ [Atomic Head (Core 0)] [Atomic Tail] │      │ [Atomic Head] [Atomic Tail (Core 1)] │
└──────────────────┬───────────────────┘      └──────────────────┬───────────────────┘
                   │                                             │
                   ▼                                             ▼
       CONFLICT: Writing Tail invalidates entire 64-byte line on Core 0!
──────────────────────────────────────────────────────────────────────────────────────
SOLUTION: alignas(64) separates variables into distinct independent cache lines:
┌──────────────────────────────┐              ┌──────────────────────────────┐
│ [Atomic Head] [56-byte pad]  │              │ [Atomic Tail] [56-byte pad]  │
└──────────────────────────────┘              └──────────────────────────────┘
 Cache Line 0 (Owned by Core 0)                Cache Line 1 (Owned by Core 1)
```

---

## 3. Lock-Free Concurrency & Atomic Ring Buffers

Real-time audio, telemetry, and low-latency trading pipelines require zero mutex contention. Circular ring buffers use bitwise index modulo and acquire-release memory order barriers.

### Complete Implementation: Cache-Aligned Lock-Free SPSC Ring Buffer

```cpp
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <new>
#include <utility>

template <typename T, size_t Capacity>
class LockFreeSPSCQueue {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity must be an exact power of two");
    static_assert(Capacity >= 2, "Capacity must be at least 2");

public:
    LockFreeSPSCQueue() : head_(0), tail_(0) {}

    ~LockFreeSPSCQueue() {
        T item;
        while (Pop(item)) {
            // Drain queue and invoke destructors
        }
    }

    LockFreeSPSCQueue(const LockFreeSPSCQueue&) = delete;
    LockFreeSPSCQueue& operator=(const LockFreeSPSCQueue&) = delete;

    // Enqueue an element (Producer thread only)
    bool Push(const T& item) {
        const size_t current_tail = tail_.load(std::memory_order_relaxed);
        const size_t current_head = head_.load(std::memory_order_acquire);

        if ((current_tail - current_head) >= Capacity) {
            return false; // Queue full
        }

        buffer_[current_tail & BUFFER_MASK].Construct(item);
        tail_.store(current_tail + 1, std::memory_order_release);
        return true;
    }

    bool Push(T&& item) {
        const size_t current_tail = tail_.load(std::memory_order_relaxed);
        const size_t current_head = head_.load(std::memory_order_acquire);

        if ((current_tail - current_head) >= Capacity) {
            return false; // Queue full
        }

        buffer_[current_tail & BUFFER_MASK].Construct(std::move(item));
        tail_.store(current_tail + 1, std::memory_order_release);
        return true;
    }

    // Dequeue an element (Consumer thread only)
    bool Pop(T& item) {
        const size_t current_head = head_.load(std::memory_order_relaxed);
        const size_t current_tail = tail_.load(std::memory_order_acquire);

        if (current_head == current_tail) {
            return false; // Queue empty
        }

        ElementStorage& storage = buffer_[current_head & BUFFER_MASK];
        item = std::move(*storage.Get());
        storage.Destroy();

        head_.store(current_head + 1, std::memory_order_release);
        return true;
    }

    [[nodiscard]] bool IsEmpty() const noexcept {
        return head_.load(std::memory_order_relaxed) == tail_.load(std::memory_order_relaxed);
    }

    [[nodiscard]] size_t Size() const noexcept {
        const size_t h = head_.load(std::memory_order_relaxed);
        const size_t t = tail_.load(std::memory_order_relaxed);
        return (t >= h) ? (t - h) : 0;
    }

private:
    static constexpr size_t BUFFER_MASK = Capacity - 1;

    struct ElementStorage {
        alignas(alignof(T)) uint8_t data[sizeof(T)];

        template <typename... Args>
        void Construct(Args&&... args) {
            ::new (static_cast<void*>(data)) T(std::forward<Args>(args)...);
        }

        void Destroy() noexcept {
            Get()->~T();
        }

        T* Get() noexcept {
            return reinterpret_cast<T*>(data);
        }
    };

    // Cache-line isolation (64 bytes) prevents false sharing between producer and consumer cores
    alignas(64) std::atomic<size_t> tail_{0};
    alignas(64) std::atomic<size_t> head_{0};
    alignas(64) ElementStorage buffer_[Capacity];
};
```

---

## 4. SIMD Vectorization (AVX2 & Fused Multiply-Add)

AVX2 vectors process 8 single-precision floating-point numbers per cycle. FMA (`_mm256_fmadd_ps`) computes $A \times B + C$ in a single clock cycle with zero intermediate rounding error.

### Complete Implementation: AVX2 High-Performance Vector Mathematics Engine

```cpp
#include <immintrin.h>
#include <cstdint>
#include <cstddef>
#include <stdexcept>
#include <iostream>

class SIMDMathEngine {
public:
    // Parallel Dot Product of two 32-byte aligned float arrays using AVX2 and FMA
    static float DotProductAVX2(const float* a, const float* b, size_t count) noexcept {
        __m256 accum = _mm256_setzero_ps();
        size_t i = 0;

        // Process 8 floats per SIMD iteration
        for (; i + 8 <= count; i += 8) {
            __m256 va = _mm256_loadu_ps(a + i);
            __m256 vb = _mm256_loadu_ps(b + i);
            accum = _mm256_fmadd_ps(va, vb, accum);
        }

        // In-register horizontal summation across 256-bit SIMD lane
        // 1. Split 256-bit accumulator into two 128-bit halves
        __m128 lo = _mm256_castps256_ps128(accum);
        __m128 hi = _mm256_extractf128_ps(accum, 1);
        __m128 sum128 = _mm_add_ps(lo, hi);

        // 2. Perform horizontal adds within 128-bit vector
        sum128 = _mm_hadd_ps(sum128, sum128);
        sum128 = _mm_hadd_ps(sum128, sum128);

        float result = _mm_cvtss_f32(sum128);

        // Scalar loop for remaining elements
        for (; i < count; ++i) {
            result += (a[i] * b[i]);
        }

        return result;
    }

    // 4x4 Matrix by 4D Vector Multiplication using AVX
    // Transforms coordinates in world-to-screen and physics projection pipelines
    static void TransformVector4D(const float matrix[16], const float inVec[4], float outVec[4]) noexcept {
        __m128 v = _mm_loadu_ps(inVec);

        __m128 row0 = _mm_loadu_ps(&matrix[0]);
        __m128 row1 = _mm_loadu_ps(&matrix[4]);
        __m128 row2 = _mm_loadu_ps(&matrix[8]);
        __m128 row3 = _mm_loadu_ps(&matrix[12]);

        __m128 x = _mm_shuffle_ps(v, v, _MM_SHUFFLE(0, 0, 0, 0));
        __m128 y = _mm_shuffle_ps(v, v, _MM_SHUFFLE(1, 1, 1, 1));
        __m128 z = _mm_shuffle_ps(v, v, _MM_SHUFFLE(2, 2, 2, 2));
        __m128 w = _mm_shuffle_ps(v, v, _MM_SHUFFLE(3, 3, 3, 3));

        __m128 res = _mm_mul_ps(x, row0);
        res = _mm_fmadd_ps(y, row1, res);
        res = _mm_fmadd_ps(z, row2, res);
        res = _mm_fmadd_ps(w, row3, res);

        _mm_storeu_ps(outVec, res);
    }
};
```

---

## 5. Direct Windows NT Syscalls & Kernel Dispatch

User-mode API hooks implemented by security monitors and debuggers alter function entry points in `ntdll.dll`. Low-level systems tools bypass user-mode redirection by dynamically calculating System Service Numbers (SSNs) and issuing direct system calls.

```text
USER-MODE API CALL
VirtualProtect -> ntdll!NtProtectVirtualMemory [0xE9 DETOUR HOOK] -> Redirected!

DIRECT NT SYSCALL
Read ntdll!NtProtectVirtualMemory prologue -> Extract SSN: 0x0050
Load R10 = RCX, EAX = SSN -> Issue 'syscall' -> Direct Kernel Transition!
```

### Complete Implementation: Dynamic SSN Resolver & NT Syscall Harness

```cpp
#include <windows.h>
#include <cstdint>
#include <string_view>
#include <vector>
#include <iostream>

class NTSyscallDispatcher {
public:
    struct SyscallEntry {
        uint32_t ssn;
        void* syscall_instruction_address;
    };

    // Extract SSN directly from ntdll export bytes
    // Standard x64 stub:
    // 4C 8B D1          mov r10, rcx
    // B8 [SSN (4B)]     mov eax, <SSN>
    // 0F 05             syscall
    // C3                ret
    static bool ResolveSyscall(const char* functionName, SyscallEntry& outEntry) noexcept {
        HMODULE hNtdll = GetModuleHandleW(L"ntdll.dll");
        if (!hNtdll) return false;

        auto procAddress = reinterpret_cast<const uint8_t*>(GetProcAddress(hNtdll, functionName));
        if (!procAddress) return false;

        // Check if prologue is clean
        if (procAddress[0] == 0x4C && procAddress[1] == 0x8B && procAddress[2] == 0xD1 && procAddress[3] == 0xB8) {
            outEntry.ssn = *reinterpret_cast<const uint32_t*>(&procAddress[4]);
            // Find the syscall instruction within the stub
            for (size_t i = 8; i < 32; ++i) {
                if (procAddress[i] == 0x0F && procAddress[i + 1] == 0x05) {
                    outEntry.syscall_instruction_address = const_cast<void*>(static_cast<const void*>(&procAddress[i]));
                    return true;
                }
            }
        }

        // If hooked at byte 0 (e.g. 0xE9 JMP), resolve SSN by analyzing neighboring syscall exports
        // Neighboring NT stubs are laid out consecutively with SSNs incrementing monotonically
        for (int offset = -32; offset <= 32; offset += 32) {
            if (offset == 0) continue;
            const uint8_t* neighbor = procAddress + offset;
            if (neighbor[0] == 0x4C && neighbor[1] == 0x8B && neighbor[2] == 0xD1 && neighbor[3] == 0xB8) {
                uint32_t neighborSSN = *reinterpret_cast<const uint32_t*>(&neighbor[4]);
                outEntry.ssn = neighborSSN - (offset / 32);
                outEntry.syscall_instruction_address = const_cast<void*>(static_cast<const void*>(&neighbor[8]));
                return true;
            }
        }

        return false;
    }
};
```

---

## 6. High-Throughput I/O Completion Ports (IOCP) Architecture

High-concurrency servers scale without thread-per-client overhead by multiplexing asynchronous I/O across worker threads via Windows I/O Completion Ports.

### Complete Implementation: Multi-Threaded IOCP Worker Engine

```cpp
#include <windows.h>
#include <cstdint>
#include <vector>
#include <thread>
#include <atomic>
#include <functional>
#include <iostream>

enum class IOOperationType {
    Read,
    Write,
    Shutdown
};

struct IOContext {
    OVERLAPPED overlapped;
    IOOperationType operation;
    uint8_t buffer[4096];
    DWORD bytes_transferred;
};

class IOCPEngine {
public:
    explicit IOCPEngine(size_t thread_count = 0) 
        : completion_port_(INVALID_HANDLE_VALUE),
          is_running_(false) 
    {
        if (thread_count == 0) {
            thread_count = std::thread::hardware_concurrency();
        }
        worker_count_ = thread_count;

        completion_port_ = CreateIoCompletionPort(
            INVALID_HANDLE_VALUE, 
            nullptr, 
            0, 
            static_cast<DWORD>(worker_count_)
        );

        if (!completion_port_) {
            throw std::runtime_error("Failed to create I/O Completion Port");
        }
    }

    ~IOCPEngine() {
        Stop();
        if (completion_port_ && completion_port_ != INVALID_HANDLE_VALUE) {
            CloseHandle(completion_port_);
            completion_port_ = INVALID_HANDLE_VALUE;
        }
    }

    // Associate a file or socket handle with the IOCP engine
    bool RegisterHandle(HANDLE handle, ULONG_PTR completionKey) noexcept {
        return CreateIoCompletionPort(handle, completion_port_, completionKey, 0) != nullptr;
    }

    void Start(std::function<void(ULONG_PTR key, IOContext* ctx)> packetHandler) {
        if (is_running_.exchange(true)) return;
        handler_ = std::move(packetHandler);

        workers_.reserve(worker_count_);
        for (size_t i = 0; i < worker_count_; ++i) {
            workers_.emplace_back(&IOCPEngine::WorkerLoop, this);
        }
    }

    void PostRequest(ULONG_PTR key, IOContext* ctx) noexcept {
        PostQueuedCompletionStatus(
            completion_port_, 
            ctx->bytes_transferred, 
            key, 
            &ctx->overlapped
        );
    }

    void Stop() {
        if (!is_running_.exchange(false)) return;

        // Post shutdown sentinel packages to all worker threads
        for (size_t i = 0; i < worker_count_; ++i) {
            PostQueuedCompletionStatus(completion_port_, 0, 0, nullptr);
        }

        for (auto& t : workers_) {
            if (t.joinable()) {
                t.join();
            }
        }
        workers_.clear();
    }

private:
    void WorkerLoop() noexcept {
        while (is_running_.load(std::memory_order_relaxed)) {
            DWORD bytesTransferred = 0;
            ULONG_PTR completionKey = 0;
            LPOVERLAPPED pOverlapped = nullptr;

            BOOL ok = GetQueuedCompletionStatus(
                completion_port_,
                &bytesTransferred,
                &completionKey,
                &pOverlapped,
                INFINITE
            );

            // Shutdown sentinel received
            if (!pOverlapped) {
                break;
            }

            auto* ctx = reinterpret_cast<IOContext*>(pOverlapped);
            ctx->bytes_transferred = bytesTransferred;

            if (ok && handler_) {
                handler_(completionKey, ctx);
            }
        }
    }

    HANDLE completion_port_;
    size_t worker_count_;
    std::atomic<bool> is_running_;
    std::vector<std::thread> workers_;
    std::function<void(ULONG_PTR, IOContext*)> handler_;
};
```

---

## 7. Deterministic Fixed-Timestep Simulation Loop

Physics engines and real-time simulators must produce mathematically identical state transitions across hardware architectures. Never tie state mutations directly to fluctuating frame render deltas.

```text
REAL-TIME ELAPSED FRAME (e.g. 18.2 ms)
┌────────────────────────────────────────────────────────┐
│ Total Frame Delta: 18.2 ms                             │
└──────────────────────────┬─────────────────────────────┘
                           │ Accumulate into pool
                           ▼
┌────────────────────────────────────────────────────────┐
│ ACCUMULATOR SIMULATION LOOP (Fixed dt = 2.0 ms)        │
│ ├─ Step 1: FixedUpdate(dt = 0.002s)                    │
│ ├─ Step 2: FixedUpdate(dt = 0.002s)                    │
│ ├─ ...                                                 │
│ └─ Step 9: FixedUpdate(dt = 0.002s)                    │
│ Remainder: 0.2 ms retained for subsequent frame        │
└──────────────────────────┬─────────────────────────────┘
                           │ Alpha = remainder / dt
                           ▼
┌────────────────────────────────────────────────────────┐
│ RenderState = lerp(PreviousState, CurrentState, Alpha) │
└────────────────────────────────────────────────────────┘
```

### Complete Implementation: High-Precision Fixed-Step Clock

```cpp
#include <windows.h>
#include <cstdint>
#include <functional>

class DeterministicSimulationEngine {
public:
    explicit DeterministicSimulationEngine(double fixed_dt_seconds = 0.002) // 500 Hz default
        : fixed_dt_(fixed_dt_seconds),
          accumulator_(0.0),
          simulated_time_(0.0) 
    {
        LARGE_INTEGER freq;
        QueryPerformanceFrequency(&freq);
        clock_frequency_ = static_cast<double>(freq.QuadPart);

        LARGE_INTEGER counter;
        QueryPerformanceCounter(&counter);
        last_counter_ = counter.QuadPart;
    }

    // Step physics accumulator forward; execute deterministic updates
    void Step(
        const std::function<void(double dt)>& fixedUpdate,
        const std::function<void(double alpha)>& renderInterpolation
    ) {
        LARGE_INTEGER current;
        QueryPerformanceCounter(&current);

        const double frame_time = static_cast<double>(current.QuadPart - last_counter_) / clock_frequency_;
        last_counter_ = current.QuadPart;

        // Spiral-of-death clamp (limit frame delta to maximum 0.25 seconds)
        const double clamped_frame_time = (frame_time > 0.25) ? 0.25 : frame_time;
        accumulator_ += clamped_frame_time;

        while (accumulator_ >= fixed_dt_) {
            fixedUpdate(fixed_dt_);
            simulated_time_ += fixed_dt_;
            accumulator_ -= fixed_dt_;
        }

        // Calculate interpolation alpha for smooth, jitter-free visual rendering
        const double alpha = accumulator_ / fixed_dt_;
        renderInterpolation(alpha);
    }

    [[nodiscard]] double GetSimulatedTime() const noexcept { return simulated_time_; }
    [[nodiscard]] double GetFixedDelta() const noexcept { return fixed_dt_; }

private:
    double fixed_dt_;
    double accumulator_;
    double simulated_time_;
    double clock_frequency_;
    int64_t last_counter_;
};
```

---

## 8. Architecture & Module Routing Index

Pick the specialized module matching the systems task and read `modules/<module>/SKILL.md` (relative to this directory):

| Module | Use for |
|---|---|
| `perf-profile` | Performance profiling and optimization — identify bottlenecks, measure impact, apply targeted optimizations |
| `advanced-debugging` | Advanced debugging techniques using WinDbg, GDB, and LLDB for systems programming. |
| `automated-ci-cd` | Advanced continuous integration and deployment pipelines for systems code. |
| `high-performance-computing` | Ultra-low latency systems in C++20/Rust, SIMD vectorization, cache-coherent ECS, and lock-free concurrency. |
| `performance-profiling` | Expert system performance profiling using VTune, Perf, ETW, and Tracy. |
| `windows-systems-programming` | Windows system programming, Win32/NT APIs, virtual memory internals, PEB/TEB inspection, and IPC. |

### Domain Rules Reference
- `rules/06-performance-and-automation.md`
- `rules/13-high-performance-computing-and-simd.md`
