# Rule 07: Systems Programming, Memory Architecture & Binary Analysis

## 1. Core Technical Subsystems & Architecture
When working on systems programming, process diagnostics, binary structure analysis, or high-performance graphics:
- **Full Implementation Standard:** Always deliver complete, compile-ready code in modern C++ (C++20/C++23), Rust, or C# without placeholders, omissions, or partial implementations.
- **Memory Inspection & Access Models:**
  - *User-Mode Windows API:* Handle acquisition (`OpenProcess` with precise access rights), virtual memory reading/writing (`ReadProcessMemory`, `WriteProcessMemory`, `VirtualAllocEx`, `VirtualProtectEx`, `VirtualQueryEx`), memory layout caching.
  - *Pattern / Signature Scanning:* Multi-threaded Boyer-Moore, AVX2/AVX-512 SIMD-accelerated byte-mask scanning across target module memory sections (`.text`, `.rdata`).
  - *Kernel-Mode / Driver Architectures:* Clean IOCTL dispatch routines, physical memory mapping (`MmMapIoSpace`), MDL handling, DKOM, and shared memory ring buffers.
  - *Hardware-Level Access:* Direct Memory Access (DMA) protocol parsing, VMM DLL bindings, FPGA configuration, and scatter-read optimizations.
  - *Runtime Instrumentation & Detours:* Inline trampoline interception, Virtual Method Table (VMT / VTable) redirection, IAT redirection, and exception-based hardware breakpoint handlers (`SetThreadContext`).
  - *Dynamic Module Loading:* Manual PE image mapping, base relocation resolution, import address table fixing, TLS callback execution, and in-memory module loaders.

## 2. 3D Mathematics & Projection Systems
- **Matrix & Vector Transformations:**
  - Implement full 4x4 ViewMatrix transformation pipelines to project 3D world coordinates $(X, Y, Z)$ into 2D viewport coordinates $(X, Y)$ with near-plane clipping and aspect ratio correction (`WorldToScreen`).
  - Implement 3D vector arithmetic (dot products, cross products, Euclidean distance, vector normalization).
  - Implement Euler angle math (pitch, yaw, roll conversions, delta smoothing, linear/exponential interpolation, bezier curves).

## 3. Rendering & Diagnostic Overlays
- **DirectX, Vulkan & Dear ImGui:** Setup standalone transparent, topmost, click-through overlay windows (`WS_EX_LAYERED`, `WS_EX_TRANSPARENT`) with DirectX 11/12 or Vulkan swapchain rendering.
- **Data Struct & Schema Parsing:** Clean memory structure mapping, pointer chain resolution, automated SDK generation, and offset reflection.
