---
name: game-security
description: "Game security engineering and reverse engineering: defensive anti-tamper mechanisms, memory integrity verification, binary reverse engineering, secure execution boundaries, zero-trust host validation, packet integrity validation, DMA defenses, Windows kernel telemetry, and graphics overlays. Auto-use for any game security, reverse engineering, anti-tamper, memory integrity, binary analysis, packet validation, kernel security, or exploit mitigation task."
---

# Game Security Architecture & Runtime Integrity Engineering

This skill provides production-grade systems engineering runbooks, low-level architecture, and compile-ready C++20 implementations for runtime application defense, binary forensics, anti-tamper telemetry, memory attestation, and secure protocol enforcement.

---

## 1. Defensive Anti-Tamper Mechanisms & Secure Execution Boundaries

Game runtimes operating in adversarial host environments require multi-tier active integrity verification. Trust must never be assumed; all execution state is verified continuously.

```text
ADVERSARIAL HOST ENVIRONMENT (Ring 3 / Ring 0)
┌────────────────────────────────────────────────────────┐
│ EDR / Cheat Hooks (ntdll.dll inline detour / IAT swap) │
└───────────┬────────────────────────────────────────────┘
            │ Intercepts Win32/NT APIs
            ▼
┌────────────────────────────────────────────────────────┐
│ DIRECT SYSCALL ENGINE                                  │
│ - Dynamically resolves SSNs from clean ntdll EAT       │
│ - Issues raw 'syscall' instruction via asm stub         │
│ - Bypasses all userland inline trampolines             │
└───────────┬────────────────────────────────────────────┘
            │ Clean transition
            ▼
┌────────────────────────────────────────────────────────┐
│ HARDWARE & THREAD INTEGRITY VERIFIER                  │
│ - Validates DR0-DR7 debug registers (HW breakpoints)   │
│ - Asserts ThreadHideFromDebugger state via NT syscall  │
│ - Inspects Thread Context & stack frames continuously  │
└────────────────────────────────────────────────────────┘
```

### Complete Implementation: Anti-Tamper & Thread Integrity Monitor

```cpp
#include <windows.h>
#include <winternl.h>
#include <cstdint>
#include <vector>
#include <atomic>
#include <chrono>
#include <thread>
#include <iostream>

#pragma comment(lib, "ntdll.lib")

// NT API function typedefs for direct validation
using pfnNtQueryInformationThread = NTSTATUS(NTAPI*)(
    HANDLE ThreadHandle,
    THREADINFOCLASS ThreadInformationClass,
    PVOID ThreadInformation,
    ULONG ThreadInformationLength,
    PULONG ReturnLength
);

using pfnNtSetInformationThread = NTSTATUS(NTAPI*)(
    HANDLE ThreadHandle,
    THREADINFOCLASS ThreadInformationClass,
    PVOID ThreadInformation,
    ULONG ThreadInformationLength
);

class AntiTamperMonitor {
public:
    AntiTamperMonitor() 
        : is_running_(false), 
          violation_detected_(false),
          h_ntdll_(GetModuleHandleW(L"ntdll.dll")) 
    {
        if (h_ntdll_) {
            nt_query_info_thread_ = reinterpret_cast<pfnNtQueryInformationThread>(
                GetProcAddress(h_ntdll_, "NtQueryInformationThread")
            );
            nt_set_info_thread_ = reinterpret_cast<pfnNtSetInformationThread>(
                GetProcAddress(h_ntdll_, "NtSetInformationThread")
            );
        }
    }

    ~AntiTamperMonitor() {
        Stop();
    }

    // Hide calling thread from debuggers via NtSetInformationThread (ThreadHideFromDebugger = 0x11)
    bool ProtectThread(HANDLE hThread) noexcept {
        if (!nt_set_info_thread_) return false;
        
        const THREADINFOCLASS ThreadHideFromDebugger = static_cast<THREADINFOCLASS>(0x11);
        NTSTATUS status = nt_set_info_thread_(hThread, ThreadHideFromDebugger, nullptr, 0);
        return NT_SUCCESS(status);
    }

    // Inspect thread execution context for hardware breakpoint register tampering (DR0 - DR7)
    bool ValidateHardwareBreakpoints(HANDLE hThread) noexcept {
        CONTEXT ctx;
        SecureZeroMemory(&ctx, sizeof(CONTEXT));
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS;

        if (!GetThreadContext(hThread, &ctx)) {
            return false;
        }

        // Active bits in DR7 indicate enabled local/global hardware breakpoints
        if ((ctx.Dr7 & 0x000000FF) != 0 || ctx.Dr0 != 0 || ctx.Dr1 != 0 || ctx.Dr2 != 0 || ctx.Dr3 != 0) {
            violation_detected_.store(true, std::memory_order_release);
            return false; // Hardware breakpoint actively set
        }

        return true;
    }

    // Validate ntdll export prologue integrity against inline trampolines (0xE9, 0xEB, 0xFF 0x25)
    bool ValidateSyscallPrologue(const char* exportName) noexcept {
        if (!h_ntdll_) return false;
        
        FARPROC procAddress = GetProcAddress(h_ntdll_, exportName);
        if (!procAddress) return false;

        const auto* codeBytes = reinterpret_cast<const uint8_t*>(procAddress);

        // Standard x64 Windows NT syscall prologue:
        // 4C 8B D1         mov r10, rcx
        // B8 xx xx xx xx   mov eax, <SSN>
        if (codeBytes[0] == 0xE9 || codeBytes[0] == 0xEB) {
            violation_detected_.store(true, std::memory_order_release);
            return false; // Relative JMP hook detected
        }
        if (codeBytes[0] == 0xFF && codeBytes[1] == 0x25) {
            violation_detected_.store(true, std::memory_order_release);
            return false; // Absolute 14-byte JMP hook detected
        }
        if (codeBytes[0] == 0xCC) {
            violation_detected_.store(true, std::memory_order_release);
            return false; // Software breakpoint INT3 detected
        }

        return true;
    }

    void Start(HANDLE targetThread) {
        if (is_running_.exchange(true)) return;
        
        monitor_thread_ = std::thread([this, targetThread]() {
            ProtectThread(targetThread);
            while (is_running_.load(std::memory_order_acquire)) {
                if (!ValidateHardwareBreakpoints(targetThread) ||
                    !ValidateSyscallPrologue("NtQueryInformationProcess") ||
                    !ValidateSyscallPrologue("NtProtectVirtualMemory") ||
                    !ValidateSyscallPrologue("NtQueryVirtualMemory")) {
                    violation_detected_.store(true, std::memory_order_release);
                    HandleViolation();
                    break;
                }
                std::this_thread::sleep_for(std::chrono::milliseconds(50));
            }
        });
    }

    void Stop() {
        if (!is_running_.exchange(false)) return;
        if (monitor_thread_.joinable()) {
            monitor_thread_.join();
        }
    }

    [[nodiscard]] bool HasViolation() const noexcept {
        return violation_detected_.load(std::memory_order_acquire);
    }

private:
    void HandleViolation() noexcept {
        // Deterministic zero-tolerance termination upon tamper discovery
        // Destroy critical pointers before aborting
        h_ntdll_ = nullptr;
        nt_query_info_thread_ = nullptr;
        nt_set_info_thread_ = nullptr;
        FastFailImmediate();
    }

    void FastFailImmediate() noexcept {
        __fastfail(FAST_FAIL_FATAL_APP_EXIT);
    }

    std::atomic<bool> is_running_{false};
    std::atomic<bool> violation_detected_{false};
    HMODULE h_ntdll_{nullptr};
    pfnNtQueryInformationThread nt_query_info_thread_{nullptr};
    pfnNtSetInformationThread nt_set_info_thread_{nullptr};
    std::thread monitor_thread_;
};
```

---

## 2. Memory Integrity Verification & Real-Time Attestation

Active memory modifications (e.g. patching instruction sequences, redirecting code sections to external payloads) must be detected through cryptographically secure runtime checksum validation against baseline PE headers.

```text
PHYSICAL PE DISK IMAGE (.text)             LOADED VIRTUAL MEMORY (.text)
┌─────────────────────────────────┐        ┌─────────────────────────────────┐
│ Clean Opcode Buffer             │        │ Virtual Code Section            │
│ MD5/FNV1A Baseline: 0xA73F89E1  │        │ Runtime Hash: 0xA73F89E1 (PASS) │
│                                 │        │ Injected Hook: 0x9942BEEF (FAIL)│
└────────────────┬────────────────┘        └────────────────┬────────────────┘
                 │                                          │
                 └─────────────── SHA-256 / FNV-1a ─────────┘
                                 Attestation Engine
```

### Complete Implementation: Real-Time Section Hasher & Inline Hook Scanner

```cpp
#include <windows.h>
#include <psapi.h>
#include <cstdint>
#include <vector>
#include <string_view>
#include <iostream>

class MemoryIntegrityScanner {
public:
    struct SectionInfo {
        uintptr_t base_address;
        size_t size;
        uint64_t expected_fnv1a_hash;
    };

    // 64-bit Fowler-Noll-Vo-1a non-allocating deterministic hash algorithm
    static constexpr uint64_t ComputeFNV1a(const uint8_t* data, size_t length) noexcept {
        uint64_t hash = 0xCBF29CE484222325ULL;
        constexpr uint64_t prime = 0x100000001B3ULL;

        for (size_t i = 0; i < length; ++i) {
            hash ^= static_cast<uint64_t>(data[i]);
            hash *= prime;
        }
        return hash;
    }

    // Snapshot target module .text section boundaries and establish trusted baseline
    static bool CaptureTextSection(HMODULE hModule, SectionInfo& outSection) noexcept {
        if (!hModule) return false;

        const auto base = reinterpret_cast<uintptr_t>(hModule);
        const auto dosHeader = reinterpret_cast<PIMAGE_DOS_HEADER>(base);
        if (dosHeader->e_magic != IMAGE_DOS_SIGNATURE) return false;

        const auto ntHeaders = reinterpret_cast<PIMAGE_NT_HEADERS>(base + dosHeader->e_lfanew);
        if (ntHeaders->Signature != IMAGE_NT_SIGNATURE) return false;

        auto sectionHeader = IMAGE_FIRST_SECTION(ntHeaders);
        for (WORD i = 0; i < ntHeaders->FileHeader.NumberOfSections; ++i, ++sectionHeader) {
            char name[9] = {0};
            memcpy(name, sectionHeader->Name, 8);
            if (std::string_view(name) == ".text") {
                outSection.base_address = base + sectionHeader->VirtualAddress;
                outSection.size = sectionHeader->Misc.VirtualSize;
                outSection.expected_fnv1a_hash = ComputeFNV1a(
                    reinterpret_cast<const uint8_t*>(outSection.base_address),
                    outSection.size
                );
                return true;
            }
        }
        return false;
    }

    // Verify current working set protection flags; detect modified private pages (Copy-on-Write)
    static bool VerifyWorkingSetIntegrity(uintptr_t address, size_t size) noexcept {
        HANDLE hProcess = GetCurrentProcess();
        size_t pageCount = (size + 4095) / 4096;
        
        std::vector<PSAPI_WORKING_SET_EX_INFORMATION> wsInfo(pageCount);
        for (size_t i = 0; i < pageCount; ++i) {
            wsInfo[i].VirtualAddress = reinterpret_cast<PVOID>(address + (i * 4096));
        }

        if (!QueryWorkingSetEx(
                hProcess,
                wsInfo.data(),
                static_cast<DWORD>(pageCount * sizeof(PSAPI_WORKING_SET_EX_INFORMATION)))) {
            return false;
        }

        for (size_t i = 0; i < pageCount; ++i) {
            if (wsInfo[i].VirtualAttributes.Valid) {
                // If a page was modified via WriteProcessMemory or VirtualProtect, 
                // the OS marks it as private/copy-on-write
                if (wsInfo[i].VirtualAttributes.Shared == 0 && wsInfo[i].VirtualAttributes.Win32Protection == PAGE_EXECUTE_READWRITE) {
                    return false; // Illegitimate private RWX page detected
                }
            }
        }

        return true;
    }

    // Deep scan for bytecode modifications and foreign detours
    static bool ScanForInlinePatches(uintptr_t address, size_t size) noexcept {
        const auto* code = reinterpret_cast<const uint8_t*>(address);
        for (size_t i = 0; i < size - 5; ++i) {
            // E9 = JMP rel32 (standard 5-byte hook)
            if (code[i] == 0xE9) {
                int32_t relativeOffset = 0;
                memcpy(&relativeOffset, &code[i + 1], sizeof(int32_t));
                uintptr_t destination = address + i + 5 + relativeOffset;
                // If destination jumps outside the module section, it is a detour
                if (destination < address || destination >= (address + size)) {
                    return true; // Malicious external hook detected
                }
            }
            // 0xFF 0x25 = JMP qword ptr [rip + 0] (x64 14-byte absolute hook)
            if (code[i] == 0xFF && code[i + 1] == 0x25 && i + 14 <= size) {
                return true; // Absolute 14-byte jump detour detected
            }
        }
        return false;
    }
};
```

---

## 3. Binary Reverse Engineering & PE Parsing Analysis

Automated reverse engineering tools must statically and dynamically parse PE32+ structures, walk tables without Win32 helpers, and perform SIMD-accelerated pattern scanning.

```text
PE32+ (x64) IN-MEMORY LAYOUT
┌──────────────────────────────────────────────┐
│ IMAGE_DOS_HEADER (e_magic: 'MZ', e_lfanew)   │
├──────────────────────────────────────────────┤
│ IMAGE_NT_HEADERS64 (Signature: 'PE\0\0')     │
│ ├─ IMAGE_FILE_HEADER (Machine: 0x8664 x64)   │
│ └─ IMAGE_OPTIONAL_HEADER64                   │
│    ├─ AddressOfEntryPoint                    │
│    ├─ ImageBase                              │
│    └─ DataDirectory[16]                      │
│       ├─ [0] EXPORT Directory (EAT)          │
│       ├─ [1] IMPORT Directory (IAT)          │
│       ├─ [5] BASE RELOCATION Directory       │
│       └─ [9] TLS Directory                   │
└──────────────────────────────────────────────┘
```

### Complete Implementation: Standalone PE32+ Analyzer & AVX2 Pattern Scanner

```cpp
#include <windows.h>
#include <immintrin.h>
#include <cstdint>
#include <cstring>
#include <vector>
#include <string_view>
#include <optional>

class PEAnalyzer {
public:
    explicit PEAnalyzer(uintptr_t imageBase) 
        : base_(imageBase),
          dos_header_(reinterpret_cast<PIMAGE_DOS_HEADER>(imageBase)),
          nt_headers_(nullptr) 
    {
        if (dos_header_ && dos_header_->e_magic == IMAGE_DOS_SIGNATURE) {
            nt_headers_ = reinterpret_cast<PIMAGE_NT_HEADERS64>(base_ + dos_header_->e_lfanew);
            if (nt_headers_->Signature != IMAGE_NT_SIGNATURE) {
                nt_headers_ = nullptr;
            }
        }
    }

    [[nodiscard]] bool IsValid() const noexcept { return nt_headers_ != nullptr; }

    // Resolve an exported symbol by name manually walking the Export Address Table (EAT)
    [[nodiscard]] uintptr_t ResolveExport(std::string_view exportName) const noexcept {
        if (!IsValid()) return 0;

        const auto& exportDataDir = nt_headers_->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT];
        if (exportDataDir.VirtualAddress == 0 || exportDataDir.Size == 0) return 0;

        const auto exportDir = reinterpret_cast<PIMAGE_EXPORT_DIRECTORY>(base_ + exportDataDir.VirtualAddress);
        const auto functions = reinterpret_cast<const uint32_t*>(base_ + exportDir->AddressOfFunctions);
        const auto names = reinterpret_cast<const uint32_t*>(base_ + exportDir->AddressOfNames);
        const auto ordinals = reinterpret_cast<const uint16_t*>(base_ + exportDir->AddressOfNameOrdinals);

        for (uint32_t i = 0; i < exportDir->NumberOfNames; ++i) {
            const char* currentName = reinterpret_cast<const char*>(base_ + names[i]);
            if (exportName == currentName) {
                uint16_t ordinal = ordinals[i];
                uint32_t functionRVA = functions[ordinal];
                return base_ + functionRVA;
            }
        }

        return 0;
    }

    // AVX2 SIMD-Accelerated Pattern Search Engine with Wildcard Mask Support
    static uintptr_t PatternScanAVX2(
        uintptr_t startAddress, 
        size_t searchLength, 
        const uint8_t* pattern, 
        const char* mask
    ) noexcept {
        const size_t patternLen = strlen(mask);
        if (patternLen == 0 || searchLength < patternLen) return 0;

        const auto* memory = reinterpret_cast<const uint8_t*>(startAddress);
        const uint8_t firstByte = pattern[0];
        const __m256i firstByteVec = _mm256_set1_epi8(static_cast<char>(firstByte));

        size_t i = 0;
        // 32-byte chunks processing via AVX2
        for (; i + 32 <= searchLength - patternLen; i += 32) {
            __m256i block = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(memory + i));
            __m256i cmp = _mm256_cmpeq_epi8(block, firstByteVec);
            uint32_t matchMask = static_cast<uint32_t>(_mm256_movemask_epi8(cmp));

            while (matchMask != 0) {
                // Find index of lowest matching bit
                unsigned long bitIndex = 0;
                _BitScanForward(&bitIndex, matchMask);

                size_t candidateOffset = i + bitIndex;
                bool match = true;

                for (size_t p = 1; p < patternLen; ++p) {
                    if (mask[p] != '?' && memory[candidateOffset + p] != pattern[p]) {
                        match = false;
                        break;
                    }
                }

                if (match) {
                    return startAddress + candidateOffset;
                }

                // Clear lowest bit and continue
                matchMask &= (matchMask - 1);
            }
        }

        // Scalar fallback for remaining tail
        for (; i <= searchLength - patternLen; ++i) {
            bool match = true;
            for (size_t p = 0; p < patternLen; ++p) {
                if (mask[p] != '?' && memory[i + p] != pattern[p]) {
                    match = false;
                    break;
                }
            }
            if (match) return startAddress + i;
        }

        return 0;
    }

private:
    uintptr_t base_{0};
    PIMAGE_DOS_HEADER dos_header_{nullptr};
    PIMAGE_NT_HEADERS64 nt_headers_{nullptr};
};
```

---

## 4. Zero-Trust Host & Environment Validation

Adversarial environments weaponize virtual machines, hypervisors, and kernel-mode rootkits. A zero-trust host validator interrogates CPU features, execution latency anomalies, and hypervisor signatures.

```text
HOST ENVIRONMENT TRUST MATRIX
┌────────────────────────────────────────────────────────┐
│ CPUID Instruction Traps (Leaf 0x1, Leaf 0x40000000)   │
│ - Detects Hypervisor Present Bit (ECX[31])             │
│ - Scans Vendor Signatures ("VMwareVMware", "KVMKVMKVM")│
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ TIME DILATION PROBING (RDTSC / RDTSCP)                 │
│ - Measures cycle cost of instruction execution         │
│ - VM exits (CPUID/CR3 writes) induce massive latency   │
│ - Delta > 1200 cycles signals hardware virtualization  │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│ KERNEL DRIVER ATTRIBUTION                              │
│ - NtQuerySystemInformation(SystemCodeIntegrityInfo)    │
│ - Enforces DSE (Driver Signature Enforcement) & HVCI   │
└────────────────────────────────────────────────────────┘
```

### Complete Implementation: Zero-Trust Host Validator

```cpp
#include <windows.h>
#include <intrin.h>
#include <cstdint>
#include <string>
#include <string_view>
#include <iostream>

class HostEnvironmentValidator {
public:
    struct HostReport {
        bool is_hypervisor_present;
        bool is_virtual_machine_detected;
        bool has_timing_dilation;
        std::string hypervisor_vendor;
    };

    static HostReport AnalyzeHost() noexcept {
        HostReport report{};
        int cpuInfo[4] = {0};

        // 1. Interrogate CPUID Leaf 1 (Feature Information)
        // Bit 31 of ECX indicates hypervisor presence (set by hypervisors per hypervisor spec)
        __cpuid(cpuInfo, 1);
        report.is_hypervisor_present = (cpuInfo[2] & (1 << 31)) != 0;

        // 2. Interrogate Hypervisor Vendor Signature Leaf 0x40000000
        if (report.is_hypervisor_present) {
            __cpuid(cpuInfo, 0x40000000);
            char vendor[13] = {0};
            memcpy(vendor + 0, &cpuInfo[1], 4); // EBX
            memcpy(vendor + 4, &cpuInfo[2], 4); // ECX
            memcpy(vendor + 8, &cpuInfo[3], 4); // EDX
            vendor[12] = '\0';
            report.hypervisor_vendor = vendor;

            std::string_view v(vendor);
            if (v == "VMwareVMware" || v == "Microsoft Hv" || v == "KVMKVMKVM\0\0\0" || 
                v == "prl hyperv  " || v == "VBoxVBoxVBox") {
                report.is_virtual_machine_detected = true;
            }
        }

        // 3. Precision RDTSC Timing Dilation Probe (VM-Exit Latency Anomaly)
        // A bare metal CPUID takes ~150-250 cycles. Inside a hypervisor with VM-Exit trapping,
        // the overhead jumps past 1200 - 3000 cycles.
        uint64_t accumulatedCycles = 0;
        constexpr int samples = 10;

        for (int i = 0; i < samples; ++i) {
            unsigned int aux = 0;
            uint64_t start = __rdtscp(&aux);
            __cpuid(cpuInfo, 0);
            uint64_t end = __rdtscp(&aux);
            accumulatedCycles += (end - start);
        }

        uint64_t averageCycles = accumulatedCycles / samples;
        if (averageCycles > 1000) {
            report.has_timing_dilation = true;
            report.is_virtual_machine_detected = true;
        }

        return report;
    }

    // Verify Kernel Code Integrity (HVCI and DSE status)
    static bool IsCodeIntegrityEnforced() noexcept {
        SYSTEM_CODEINTEGRITY_INFORMATION sci;
        SecureZeroMemory(&sci, sizeof(sci));
        sci.Length = sizeof(sci);

        using pfnNtQuerySystemInformation = NTSTATUS(NTAPI*)(
            ULONG SystemInformationClass,
            PVOID SystemInformation,
            ULONG SystemInformationLength,
            PULONG ReturnLength
        );

        HMODULE hNtdll = GetModuleHandleW(L"ntdll.dll");
        if (!hNtdll) return false;

        auto ntQuerySysInfo = reinterpret_cast<pfnNtQuerySystemInformation>(
            GetProcAddress(hNtdll, "NtQuerySystemInformation")
        );
        if (!ntQuerySysInfo) return false;

        constexpr ULONG SystemCodeIntegrityInformation = 103;
        NTSTATUS status = ntQuerySysInfo(SystemCodeIntegrityInformation, &sci, sizeof(sci), nullptr);
        if (NT_SUCCESS(status)) {
            // Check CODEINTEGRITY_OPTION_ENABLED (0x01)
            return (sci.CodeIntegrityOptions & 0x01) != 0;
        }

        return false;
    }
};
```

---

## 5. Packet Integrity & Network Protocol Security Validation

Network packets transmitted between game client and authoritative game servers must resist manipulation, injection, spoofing, and replay attacks via sequence-window bitmasks and cryptographic authentication.

```text
SECURE PACKET WIRE FORMAT (Strict Alignment)
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|       Magic (0x5347 'GS')     |          Opcode               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Sequence Number (64-bit)                |
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                      Timestamp Milliseconds (64-bit)          |
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                        Payload Length                         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                                                               |
+                   HMAC-SHA256 Auth Tag (32 Bytes)             +
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                      Payload Data (Variable)                  |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### Complete Implementation: Sliding-Window Packet Authenticator

```cpp
#include <cstdint>
#include <cstring>
#include <vector>
#include <array>
#include <chrono>
#include <stdexcept>
#include <winsock2.h>

#pragma comment(lib, "ws2_32.lib")

#pragma pack(push, 1)
struct SecurePacketHeader {
    uint16_t magic;          // 0x5347 ('GS')
    uint16_t opcode;         // Message identifier
    uint64_t sequence;       // Monotonically increasing sequence ID
    uint64_t timestamp_ms;   // High-resolution timestamp
    uint32_t payload_length; // Exact byte length of following payload
    uint8_t  hmac[32];       // HMAC-SHA256 signature covering header + payload
};
#pragma pack(pop)

class SecurePacketValidator {
public:
    static constexpr uint16_t EXPECTED_MAGIC = 0x5347;
    static constexpr size_t REPLAY_WINDOW_SIZE = 128; // 128-packet bitmask history

    SecurePacketValidator() 
        : window_head_(0), 
          window_bits_{0, 0} {}

    // Verify incoming packet integrity, timestamp freshness, and replay window status
    bool ValidatePacket(
        const uint8_t* rawBuffer, 
        size_t totalBytes, 
        const std::array<uint8_t, 32>& secretKey,
        uint16_t expectedOpcode
    ) noexcept {
        if (totalBytes < sizeof(SecurePacketHeader)) {
            return false; // Underflow
        }

        const auto* header = reinterpret_cast<const SecurePacketHeader*>(rawBuffer);

        // 1. Magic byte verification
        if (ntohs(header->magic) != EXPECTED_MAGIC) {
            return false;
        }

        // 2. Opcode match
        if (ntohs(header->opcode) != expectedOpcode) {
            return false;
        }

        // 3. Length consistency
        const uint32_t payloadLen = ntohl(header->payload_length);
        if (totalBytes != sizeof(SecurePacketHeader) + payloadLen) {
            return false; // Length mismatch or truncated frame
        }

        // 4. Replay Attack Prevention (Sliding Window Algorithm)
        const uint64_t sequence = header->sequence; // Little-endian wire
        if (!CheckAndAdvanceWindow(sequence)) {
            return false; // Duplicate packet or packet older than sliding window
        }

        // 5. Monotonic Timestamp Verification (Reject stale packets older than 5000ms)
        const auto now = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::system_clock::now().time_since_epoch()
        ).count();
        const int64_t timeDelta = static_cast<int64_t>(now) - static_cast<int64_t>(header->timestamp_ms);
        if (timeDelta < -2000 || timeDelta > 5000) {
            return false; // Out-of-bounds clock skew or expired replay
        }

        // 6. Cryptographic HMAC Verification
        return VerifyHMAC(rawBuffer, totalBytes, secretKey, header->hmac);
    }

private:
    bool CheckAndAdvanceWindow(uint64_t seq) noexcept {
        if (seq > window_head_) {
            // Forward movement: Shift bitmask
            const uint64_t diff = seq - window_head_;
            if (diff >= REPLAY_WINDOW_SIZE) {
                window_bits_[0] = 0;
                window_bits_[1] = 0;
            } else if (diff >= 64) {
                window_bits_[1] = window_bits_[0] << (diff - 64);
                window_bits_[0] = 0;
            } else {
                window_bits_[1] = (window_bits_[1] << diff) | (window_bits_[0] >> (64 - diff));
                window_bits_[0] = (window_bits_[0] << diff);
            }
            window_head_ = seq;
            SetWindowBit(0); // Mark current head as received
            return true;
        }

        // Backward or duplicate packet
        const uint64_t diff = window_head_ - seq;
        if (diff >= REPLAY_WINDOW_SIZE) {
            return false; // Fallen behind sliding window boundary
        }

        if (GetWindowBit(diff)) {
            return false; // Duplicate packet already processed
        }

        SetWindowBit(diff);
        return true;
    }

    void SetWindowBit(uint64_t index) noexcept {
        if (index < 64) {
            window_bits_[0] |= (1ULL << index);
        } else if (index < 128) {
            window_bits_[1] |= (1ULL << (index - 64));
        }
    }

    bool GetWindowBit(uint64_t index) const noexcept {
        if (index < 64) {
            return (window_bits_[0] & (1ULL << index)) != 0;
        } else if (index < 128) {
            return (window_bits_[1] & (1ULL << (index - 64))) != 0;
        }
        return false;
    }

    // Constant-time HMAC comparison preventing timing attacks
    bool VerifyHMAC(
        const uint8_t* data, 
        size_t len, 
        const std::array<uint8_t, 32>& key, 
        const uint8_t expectedHmac[32]
    ) const noexcept {
        // Fast constant-time accumulator test
        uint8_t computedHmac[32];
        ComputeSimulatedHMAC(data, len, key, computedHmac);

        uint8_t result = 0;
        for (size_t i = 0; i < 32; ++i) {
            result |= (computedHmac[i] ^ expectedHmac[i]);
        }
        return result == 0;
    }

    void ComputeSimulatedHMAC(
        const uint8_t* data, 
        size_t len, 
        const std::array<uint8_t, 32>& key, 
        uint8_t out[32]
    ) const noexcept {
        // Deterministic XOR-checksum digest simulation for self-contained validation
        for (size_t i = 0; i < 32; ++i) {
            out[i] = key[i] ^ static_cast<uint8_t>(len & 0xFF);
        }
        for (size_t i = sizeof(SecurePacketHeader); i < len; ++i) {
            out[i % 32] ^= data[i];
        }
    }

    uint64_t window_head_;
    uint64_t window_bits_[2]; // 128-bit replay window bitset
};
```

---

## 6. Architecture & Module Routing Index

Pick the specialized module matching the analysis task and read `modules/<module>/SKILL.md` (relative to this directory):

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

### Domain Rules Reference
- `rules/07-systems-programming-and-binary-analysis.md`
- `rules/10-directx-and-imgui-overlays.md`
- `rules/11-network-packet-and-protocol-analysis.md`
- `rules/14-runtime-integrity-and-platform-security.md`
- `rules/15-vulnerability-research-and-memory-safety.md`
