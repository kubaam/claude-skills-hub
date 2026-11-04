---
name: game-security
description: "Game security and RE: anti-cheat, cheat classes, DMA/IOMMU, Windows kernel, DirectX/ImGui hooks, Unreal/Unity/Source internals, binary RE, packet/protocol analysis, server authority, vuln research. Auto-use for any game security, reverse-engineering, kernel, anti-cheat or exploit-analysis task. Read SKILL.md index."
---

# game-security

Pick the module that matches the task and read `modules/<module>/SKILL.md` (relative to this file).

| Module | Use for |
|---|---|
| `anti-cheat` | Analyze anti-cheat architectures, telemetry, detection mechanisms, and enforcement tradeoffs for game security. |
| `binary-reverse-engineering` | Binary analysis, PE/PE32+ headers, IAT/EAT resolution, memory mapping, SIMD pattern scanning, and hooking. |
| `directx-imgui-overlays` | DirectX 11/12 and Dear ImGui transparent overlays, 3D coordinate projection, and real-time visual telemetry HUDs. |
| `dma-attack` | Analyze PCIe DMA threats, host-mediated memory acquisition, FPGA behavior, and IOMMU hardware security defenses. |
| `game-engine` | Analyze game engine internals, object models, and runtime architectures for Unreal, Unity, Godot, and Source. |
| `game-hacking` | Classify game cheat mechanisms across memory injection, input, and render pipelines for defensive analysis. |
| `game-server-security` | Analyze multiplayer game server authority, RPC security, state replication, session validation, and anticheat. |
| `game-supply-chain-security` | Assess game client build integrity, launcher pipelines, binary signing, mod sandboxing, and supply chain security. |
| `graphics-api` | Analyze Direct3D, DXGI, Vulkan, and OpenGL rendering pipelines, frame capture, presentation, and overlay hooks. |
| `linux-platform-security` | Analyze Linux, SteamOS, Wine/Proton security boundaries, ELF processes, namespaces, and memory protections. |
| `mobile-security` | Analyze Android and iOS application security boundaries, binary protections, anti-tamper, and integrity checks. |
| `overview` | Navigate, categorize, and maintain resources across awesome-game-security directories and topics. |
| `packet-network-analysis` | Packet capture, protocol dissection, Wireshark/Npcap PCAP parsing, and low-level binary socket serialization. |
| `research-rigor` | Apply evidentiary rigor, primary sourcing, and reproducible validation to game security and systems claims. |
| `reverse-engineering` | Binary reverse engineering, disassembly, decompilation, and debugging for security assessments. |
| `vulnerability-research` | Research software vulnerabilities, attack surfaces, CVEs, and exploit mechanics for system software. |
| `windows-kernel` | Windows driver security, kernel memory internals, callbacks, IRQL, DSE, PatchGuard, and VBS/HVCI analysis. |

## Domain rules

- `rules/07-systems-programming-and-binary-analysis.md`
- `rules/10-directx-and-imgui-overlays.md`
- `rules/11-network-packet-and-protocol-analysis.md`
- `rules/14-runtime-integrity-and-platform-security.md`
- `rules/15-vulnerability-research-and-memory-safety.md`

Also: `wiki/` (awesome-game-security knowledge base; search it with Grep).
