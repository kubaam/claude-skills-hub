---
name: binary-reverse-engineering
description: Binary analysis, PE/PE32+ headers, IAT/EAT resolution, memory mapping, SIMD pattern scanning, and hooking.
---

# Binary Decompilation Analysis & Dynamic Instrumentation

This skill covers deep binary analysis, Portable Executable (PE) dissection, runtime memory inspection, and function interception pipelines.

---

## 1. Portable Executable (PE / PE32+) Architecture

### Header Hierarchy & Struct Resolution
```text
DOS Header (IMAGE_DOS_HEADER)
 └─ e_lfanew ──> NT Headers (IMAGE_NT_HEADERS64)
                  ├─ Signature (IMAGE_NT_SIGNATURE: 'PE\0\0')
                  ├─ FileHeader (IMAGE_FILE_HEADER: Machine, NumberOfSections)
                  └─ OptionalHeader (IMAGE_OPTIONAL_HEADER64)
                      ├─ AddressOfEntryPoint
                      ├─ ImageBase
                      └─ DataDirectory[IMAGE_NUMBEROF_DIRECTORY_ENTRIES]
                          ├─ [1] Import Directory -> IMAGE_IMPORT_DESCRIPTOR
                          ├─ [0] Export Directory -> IMAGE_EXPORT_DIRECTORY
                          ├─ [5] Base Relocation Directory -> IMAGE_BASE_RELOCATION
                          └─ [9] TLS Directory -> IMAGE_TLS_DIRECTORY64
```

---

## 2. SIMD-Accelerated Pattern & Signature Scanning

### Boyer-Moore & Byte-Mask Matching
```cpp
#include <windows.h>
#include <vector>
#include <string>

uintptr_t PatternScan(uintptr_t moduleBase, const char* signature, const char* mask) {
    auto dosHeader = reinterpret_cast<PIMAGE_DOS_HEADER>(moduleBase);
    auto ntHeaders = reinterpret_cast<PIMAGE_NT_HEADERS>(moduleBase + dosHeader->e_lfanew);
    
    size_t sizeOfImage = ntHeaders->OptionalHeader.SizeOfImage;
    size_t patternLen = strlen(mask);
    const auto* pScan = reinterpret_cast<const uint8_t*>(moduleBase);

    for (size_t i = 0; i < sizeOfImage - patternLen; ++i) {
        bool found = true;
        for (size_t j = 0; j < patternLen; ++j) {
            if (mask[j] != '?' && signature[j] != static_cast<char>(pScan[i + j])) {
                found = false;
                break;
            }
        }
        if (found) {
            return moduleBase + i;
        }
    }
    return 0;
}
```

---

## 3. Function Interception: Inline Trampoline Detours

### x64 14-Byte Absolute Detour
In 64-bit architectures, jump instructions using relative 32-bit offsets cannot reach beyond $\pm 2 \text{ GB}$. The standard 14-byte absolute detour uses an indirect jump:

```text
FF 25 00 00 00 00 [8-byte target 64-bit address]
(jmp qword ptr [rip + 0])
```

### Detour Implementation Sequence
1. Allocate executable memory within $\pm 2 \text{ GB}$ of the target function if using 5-byte relative jumps (`E9`), or use 14-byte absolute jumps directly.
2. Read and save the original stolen bytes (minimum 14 bytes, aligned to instruction boundaries).
3. Append an absolute jump back to `targetAddress + stolenBytesSize` at the end of the allocated trampoline.
4. Modify target function page protection using `VirtualProtect(PAGE_EXECUTE_READWRITE)`.
5. Write the 14-byte jump redirecting execution to the detour interceptor.
6. Restore original protection flags and flush instruction cache via `FlushInstructionCache(GetCurrentProcess(), ...)`.

---

## 4. Virtual Method Table (VMT / VTable) Redirection

### Shadow VMT Swapping
1. Locate target instance pointer `uintptr_t* pInstance`.
2. Extract the original VTable pointer: `uintptr_t* originalVTable = *reinterpret_cast<uintptr_t**>(pInstance)`.
3. Count virtual methods until an invalid memory pointer or null entry is reached.
4. Allocate a new shadow array: `std::vector<uintptr_t> shadowVTable(methodCount)`.
5. Copy all original function pointers into the shadow array: `memcpy(shadowVTable.data(), originalVTable, methodCount * sizeof(uintptr_t))`.
6. Replace the target function pointer: `shadowVTable[targetIndex] = reinterpret_cast<uintptr_t>(&DetourHandler)`.
7. Atomic pointer swap on the instance: `*reinterpret_cast<uintptr_t**>(pInstance) = shadowVTable.data()`.
