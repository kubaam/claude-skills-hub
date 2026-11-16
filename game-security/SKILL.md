---
name: game-security
description: "Use for game security and RE: anti-tamper, anti-cheat, memory integrity, binary analysis, packet validation, kernel telemetry, DMA defense, overlays. Defensive and authorized research only."
---

# Game Security Architecture & Runtime Integrity Engineering

Production-grade game security systems: runtime defense, binary forensics, anti-tamper, memory attestation, packet validation. Defensive analysis and authorized research only.

## Module Routing

Pick the module matching your task, read `modules/<module>/SKILL.md`:

| Module | Use for |
|---|---|
| `anti-cheat` | Anti-cheat architectures, telemetry, detection mechanisms, enforcement tradeoffs |
| `binary-reverse-engineering` | PE/PE32+ parsing, IAT/EAT resolution, memory mapping, SIMD pattern scanning, hooking |
| `directx-imgui-overlays` | DirectX 11/12 and Dear ImGui overlays, 3D coordinate projection, visual telemetry HUDs |
| `dma-attack` | PCIe DMA threats, host-mediated memory acquisition, FPGA behavior, IOMMU defenses |
| `game-engine` | Game engine internals, object models, runtime architectures (Unreal, Unity, Godot, Source) |
| `game-hacking` | Cheat mechanisms across memory injection, input, render pipelines for defensive analysis |
| `game-server-security` | Multiplayer server authority, RPC security, state replication, session validation, anticheat |
| `game-supply-chain-security` | Build integrity, launcher pipelines, binary signing, mod sandboxing, supply chain security |
| `graphics-api` | Direct3D, DXGI, Vulkan, OpenGL rendering pipelines, frame capture, presentation, overlay hooks |
| `linux-platform-security` | Linux, SteamOS, Wine/Proton security, ELF processes, namespaces, memory protections |
| `mobile-security` | Android and iOS security boundaries, binary protections, anti-tamper, integrity checks |
| `overview` | Navigate and categorize awesome-game-security resources and topics |
| `packet-network-analysis` | Packet capture, protocol dissection, Wireshark/Npcap PCAP parsing, binary socket serialization |
| `research-rigor` | Evidentiary rigor, primary sourcing, reproducible validation for game security claims |
| `reverse-engineering` | Binary reverse engineering, disassembly, decompilation, debugging for security assessments |
| `vulnerability-research` | Software vulnerabilities, attack surfaces, CVEs, exploit mechanics for system software |
| `windows-kernel` | Windows driver security, kernel memory, callbacks, IRQL, DSE, PatchGuard, VBS/HVCI |

## Hard Rules

**Adversarial Environment:**
- Trust nothing in Ring 3; verify continuously
- Direct syscalls bypass hooked APIs; resolve SSNs from clean ntdll EAT
- DR0-DR7 validation detects debugger; PAGE_GUARD traps overflows in MMU
- Constant-time HMAC prevents timing attacks; 128-packet sliding window for replay

**Anti-Tamper:**
- FNV-1a hash .text at init; rehash at 50ms
- Detect hooks: 0xE9/0xFF 0x25/0xCC
- QueryWorkingSetEx detects private RWX from WriteProcessMemory
- Violation → __fastfail(FAST_FAIL_FATAL_APP_EXIT)

**Packet Format:**
- Magic 0x5347, seq (64-bit), timestamp_ms (64-bit), HMAC-SHA256 (32-byte)
- Reject ±5000ms delta or duplicate seq or <128-window age

**Memory:**
- Arena allocators with PAGE_GUARD at boundary
- Lock-free SPSC: atomic acquire-release, power-of-two capacity
- Cache-line alignment (64-byte) prevents false-sharing

**Performance:**
- AVX2 SIMD: 8 floats/cycle, FMA A×B+C
- NT syscalls: SSN from clean prologue or neighbor offset
- IOCP: worker pool = hardware_concurrency()
- Fixed-timestep (2ms): accumulator, interpolate alpha

**VM Detection:**
- CPUID 0x1 ECX[31] = hypervisor; 0x40000000 = vendor
- RDTSC: bare <250 cycles, VM >1200
- NtQuerySystemInformation verifies HVCI/DSE

**Scope:**
- Defensive analysis, authorized research only
- Never distribute cheats, exploits, bypasses
- Requires explicit authorization and legal compliance

**Domain Rules:**
- `rules/07-systems-programming-and-binary-analysis.md`
- `rules/10-directx-and-imgui-overlays.md`
- `rules/11-network-packet-and-protocol-analysis.md`
- `rules/14-runtime-integrity-and-platform-security.md`
- `rules/15-vulnerability-research-and-memory-safety.md`

All modules (full list): `MODULES.md`.
