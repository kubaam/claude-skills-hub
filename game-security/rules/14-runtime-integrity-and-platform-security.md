# Rule 14: Runtime Integrity Architecture & Platform Security Research

## 1. Domain Taxonomy & Architecture Alignment
When analyzing runtime integrity systems, enforcement mechanisms, or execution telemetry, leverage structured domain taxonomy:
- **Client-Side Integrity:** Memory scanners, integrity checks, code-signing verification, thread stack telemetry, and heuristic behavioral analysis.
- **Kernel-Mode Enforcement:** Driver architecture, system callbacks (ObRegisterCallbacks, PsSetCreateProcessNotifyRoutineEx, PsSetCreateThreadNotifyRoutine, CmRegisterCallbackEx), ETW Threat Intelligence (ETW-TI), DSE, and PatchGuard.
- **Hypervisor & Hardware Boundaries:** Virtualization-Based Security (VBS), Hypervisor-Protected Code Integrity (HVCI), Extended Page Tables (EPT), Second Level Address Translation (SLAT), and IOMMU protection domains.
- **Server Authority:** State authoritative models, deterministic simulation, server-side movement verification, lag compensation, replay analysis, and RPC payload validation.

## 2. Telemetry & Surface Analysis
- **Memory Acquisition & Transport:**
  - *Host-Mediated:* Virtual memory mapping, handle duplication, user/kernel translation (MmCopyVirtualMemory, CR3 directory base traversal).
  - *Direct Memory Access (DMA):* PCIe FPGA bus masters (e.g. PCILeech, FT601, PCIe Screamer), shadow TLP transaction parsing, scatter-gather DMA lists, memory caching, and IOMMU domain boundaries.
- **Input Provenance & Synthetics:**
  - Distinguish genuine hardware interrupt trajectories from synthetic inputs (SendInput, mouse hook injection, driver-level mouse injection via MouClassServiceCallback / MouFilter).
  - Implement heuristic trajectory analysis: jerk, curvature, micro-jitter, timing distribution, and polling frequency verification.
- **Graphics Pipeline Interception:**
  - Analyze Direct3D 9/11/12, Vulkan, and DXGI presentation mechanisms (IDXGISwapChain::Present, Present1, ResizeBuffers).
  - Overlay telemetry vs capture: OBS capture injection, Discord overlay interception, window capture, and GPU desktop duplication (DDA).
- **Engine Internals:**
  - *Unreal Engine:* GWorld, GNames, GUObjectArray, UObject reflection, AActor iteration, bones/skeletal mesh hierarchy traversal.
  - *Unity / IL2CPP:* metadata/global-metadata.dat parsing, il2cpp_domain_get, class/method resolution, MonoBehaviour traversal.
  - *Source / Source 2:* NetVars schema introspection, interface factories (CreateInterface), client/server entity lists, convar manipulation.

## 3. Evidence Rigor & Source Grounding
- **Primary Source Reconciliation:** Cross-examine claims against primary source artifacts, reproducible code, disassembly/decompilation ground truth, and platform specifications.
- **Explicit Trust Boundaries:** Always distinguish between user-mode assumptions, kernel-mode guarantees, hypervisor isolation, and authoritative server assertions.
