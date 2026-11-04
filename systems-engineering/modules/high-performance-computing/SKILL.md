---
name: high-performance-computing
description: Ultra-low latency systems in C++20/Rust, SIMD vectorization, cache-coherent ECS, and lock-free concurrency.
---

# High-Performance Systems Computing & Ultra-Low Latency

This skill covers latency-critical architecture, CPU cache optimization, SIMD instruction sets, lock-free concurrency, and asynchronous I/O pipelines.

---

## 1. CPU Cache Coherence & Data-Oriented Design (DOD)

### Structure of Arrays (SoA) vs Array of Structures (AoS)
For SIMD processing and minimal cache misses, prefer SoA over AoS:

```cpp
// Poor cache efficiency (AoS): Strided memory access pulls unused fields into L1 cache lines
struct EntityAoS {
    float x, y, z;
    char name[32];
    int id;
    float health;
};

// Optimal cache efficiency (SoA): Contiguous memory vectors fit perfectly into 64-byte cache lines
struct EntitySoA {
    std::vector<float> posX;
    std::vector<float> posY;
    std::vector<float> posZ;
    std::vector<float> health;
};
```

---

## 2. Lock-Free Concurrency: SPSC Circular Buffer

### Cache-Aligned Atomic Ring Buffer
```cpp
#include <atomic>
#include <vector>
#include <cstddef>
#include <new>

template <typename T, size_t Capacity>
class LockFreeSPSCQueue {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity must be a power of two");

    alignas(64) std::atomic<size_t> head_{0};
    alignas(64) std::atomic<size_t> tail_{0};
    alignas(64) T buffer_[Capacity];

public:
    bool Push(const T& item) {
        const size_t current_tail = tail_.load(std::memory_order_relaxed);
        if ((current_tail - head_.load(std::memory_order_acquire)) == Capacity) {
            return false; // Buffer full
        }
        buffer_[current_tail & (Capacity - 1)] = item;
        tail_.store(current_tail + 1, std::memory_order_release);
        return true;
    }

    bool Pop(T& item) {
        const size_t current_head = head_.load(std::memory_order_relaxed);
        if (current_head == tail_.load(std::memory_order_acquire)) {
            return false; // Buffer empty
        }
        item = buffer_[current_head & (Capacity - 1)];
        head_.store(current_head + 1, std::memory_order_release);
        return true;
    }
};
```

---

## 3. SIMD Vectorization (AVX2 / AVX-512)

### Parallel 8-Float Dot Product with AVX2 FMA
```cpp
#include <immintrin.h>

float DotProductAVX2(const float* a, const float* b, size_t count) {
    __m256 sum = _mm256_setzero_ps();
    size_t i = 0;

    for (; i + 8 <= count; i += 8) {
        __m256 va = _mm256_loadu_ps(a + i);
        __m256 vb = _mm256_loadu_ps(b + i);
        sum = _mm256_fmadd_ps(va, vb, sum);
    }

    // Horizontal add of 8 floats
    alignas(32) float buffer[8];
    _mm256_store_ps(buffer, sum);
    float total = buffer[0] + buffer[1] + buffer[2] + buffer[3] + buffer[4] + buffer[5] + buffer[6] + buffer[7];

    // Scalar fallback for remaining elements
    for (; i < count; ++i) {
        total += a[i] * b[i];
    }

    return total;
}
```

---

## 4. Asynchronous I/O via Windows I/O Completion Ports (IOCP)

- Associate file or socket handles with IOCP via `CreateIoCompletionPort`.
- Launch a pool of worker threads matching `std::thread::hardware_concurrency()`.
- Worker threads block on `GetQueuedCompletionStatus` waiting for zero-overhead OS packet delivery.
