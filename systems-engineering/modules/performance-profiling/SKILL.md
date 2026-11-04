---
name: performance-profiling
description: Expert system performance profiling using VTune, Perf, ETW, and Tracy.
---

# Performance Profiling & Optimization

Use this skill whenever optimizing execution speed, memory bandwidth, or latency in high-performance computing scenarios.

## Profiling Toolchain
1. **Intel VTune Profiler**: Use for microarchitectural analysis. Look for high CPI (Cycles Per Instruction), cache misses (L1/L2/LLC), and branch mispredictions.
2. **Linux Perf**: Use `perf record -g` and `perf report` for low-overhead CPU profiling. Generate flamegraphs for visual analysis.
3. **Windows ETW (Event Tracing for Windows)**: Use Windows Performance Analyzer (WPA) to analyze system-wide context switches, thread priorities, and IO latency.
4. **Tracy Profiler**: Integrate Tracy macros for real-time, frame-by-frame telemetry in game engines and trading systems.

## Optimization Strategies
- **Data-Oriented Design (DOD)**: Restructure structs from AoS (Array of Structures) to SoA (Structure of Arrays) for SIMD vectorization and cache locality.
- **Lock-Free Concurrency**: Avoid mutexes in hot paths. Use `std::atomic` with relaxed memory orderings for SPSC/MPSC queues.
- **Branchless Programming**: Eliminate unpredictable branches using `cmov` instructions and bitwise arithmetic.
- **Memory Allocation**: Pre-allocate memory pools and arenas. Avoid heap allocations (`malloc`/`new`) in the critical loop.
