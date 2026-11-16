---
name: systems-engineering
description: "Native C/C++/Rust and Win32/NT: memory, pointers, SIMD, IOCP, lock-free, syscalls, WinDbg/GDB, profiling (VTune/ETW/Tracy). Use for low-level or performance work."
---

# Systems Architecture, Native Engineering & Bare-Metal Optimization

Low-level systems programming: manual memory, lock-free concurrency, SIMD vectorization, NT syscalls, high-throughput I/O. C++20, Rust, Win32/NT APIs, deterministic performance.

## Module Routing

Pick the module matching your task, read `modules/<module>/SKILL.md`:

| Module | Use for |
|---|---|
| `perf-profile` | Performance profiling and optimization — identify bottlenecks, measure impact, targeted optimizations |
| `advanced-debugging` | Advanced debugging with WinDbg, GDB, LLDB for systems programming |
| `automated-ci-cd` | Continuous integration and deployment pipelines for systems code |
| `high-performance-computing` | Ultra-low latency C++20/Rust, SIMD vectorization, cache-coherent ECS, lock-free concurrency |
| `performance-profiling` | Expert system performance profiling using VTune, Perf, ETW, Tracy |
| `windows-systems-programming` | Windows system programming, Win32/NT APIs, virtual memory, PEB/TEB inspection, IPC |

## Hard Rules

**Memory:**
- Arena: VirtualAlloc MEM_RESERVE + MEM_COMMIT + PAGE_GUARD sentinel
- Alignment: (ptr + (align - 1)) & ~(align - 1); align = power of two
- Guard pages trap overflows; Reset() for O(1) dealloc; RAII cleanup
- Page rounding: (bytes + 4095) & ~4095

**Cache:**
- Cache line = 64 bytes x86-64
- False-sharing: alignas(64) for frequently-written atomics
- Producer/consumer: separate head/tail into distinct cache lines
- Dr7 & 0xFF detects active breakpoints (DR0-DR3)

**Lock-Free:**
- SPSC: atomic head/tail, acquire-release ordering
- Capacity = power of two; index modulo via (Capacity - 1)
- Producer: load head acquire, store tail release
- Consumer: load tail acquire, store head release
- ElementStorage: aligned uint8_t[sizeof(T)], placement new, explicit ~T()
- Never mutex in real-time audio, physics, trading hotpaths

**SIMD:**
- AVX2: 8×float32 or 4×float64 per instruction
- FMA: A×B+C single cycle, zero intermediate rounding
- Horizontal sum: split 256→128, hadd twice, cvtss_f32
- Pattern scan: _mm256_cmpeq_epi8 + movemask + _BitScanForward
- Alignment: loadu_ps (unaligned), load_ps (aligned)

**NT Syscalls:**
- Hooks: 0xE9/0xFF 0x25/0xCC
- Clean: 4C 8B D1, B8 [SSN], 0F 05
- SSN from neighbor: scan ±32, adjust by offset/32
- Execute: R10=RCX, EAX=SSN, syscall
- ThreadHideFromDebugger = 0x11, nullptr data

**IOCP:**
- Workers = hardware_concurrency()
- CreateIoCompletionPort(INVALID_HANDLE_VALUE, null, 0, count)
- RegisterHandle: CreateIoCompletionPort(handle, iocp, key, 0)
- GetQueuedCompletionStatus(iocp, &bytes, &key, &overlapped, INFINITE)
- Shutdown: PostQueuedCompletionStatus(iocp, 0, 0, nullptr) per worker
- Multiplexed async I/O, no thread-per-client

**Fixed-Timestep:**
- QueryPerformanceFrequency/Counter
- frame_time = (current - last) / freq; clamp 0.25s max
- accumulator += frame_time; while (accumulator >= fixed_dt) { fixedUpdate(fixed_dt); accumulator -= fixed_dt; }
- alpha = accumulator / fixed_dt; renderState = lerp(prev, current, alpha)
- Fixed dt = 0.002s (500 Hz) typical

**Performance:**
- Cache miss ~200 cycles; L1 ~4 cycles
- Context switch ~5k-10k cycles
- Lock (uncontended) ~25-50 cycles
- Syscall ~100-300 cycles (bare), ~1200+ (VM)
- Arena <50 cycles; malloc ~500-2000 cycles

**Platform:**
- Windows: explicit UTF-8, path libs, case-insensitive, file locks
- Subprocess timeouts; taskkill /T or Job Objects
- Memory-mapped: CreateFileMapping + MapViewOfFile
- PEB/TEB for process/thread environment

**Domain Rules:**
- `rules/06-performance-and-automation.md`
- `rules/13-high-performance-computing-and-simd.md`

All modules (full list): `MODULES.md`.
