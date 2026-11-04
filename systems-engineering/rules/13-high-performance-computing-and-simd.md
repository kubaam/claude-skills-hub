# Rule 13: High-Performance Computing & SIMD Architecture

## 1. Data-Oriented Design (DOD) & Cache Coherence
- **Structure of Arrays (SoA):** Prefer contiguous array vectors (SoA) over Array of Structures (AoS) for performance-critical data. Keep hot member fields packed sequentially in memory to maximize L1/L2 cache line hits (64 bytes).
- **False Sharing Prevention:** Cache-align multi-threaded data structures to 64-byte boundaries using `alignas(64)` to eliminate CPU cache invalidation bouncing.

## 2. Lock-Free Atomic Ring Buffers
- **SPSC / MPSC Queues:** Implement circular ring buffers with power-of-two capacity for fast bitwise indexing (`index & (Capacity - 1)`).
- **Memory Ordering:** Use explicit C++ atomic memory orders (`memory_order_relaxed`, `memory_order_acquire`, `memory_order_release`) instead of heavy sequentially-consistent fences (`memory_order_seq_cst`).

## 3. SIMD Vectorization (AVX2 / AVX-512)
- **Vector Intrinsics:** Implement 8-float (AVX2) and 16-float (AVX-512) parallel compute loops using fused multiply-add (`_mm256_fmadd_ps`).
- **Memory Alignment:** Use aligned load/store intrinsics (`_mm256_load_ps` / `_mm256_store_ps`) with `alignas(32)` buffers for maximum memory bus throughput.

## 4. Asynchronous I/O & Completion Ports (IOCP)
- **Kernel-Level Concurrency:** Use Windows I/O Completion Ports (`CreateIoCompletionPort`, `GetQueuedCompletionStatus`) for zero-overhead, multi-threaded socket and file streaming.
