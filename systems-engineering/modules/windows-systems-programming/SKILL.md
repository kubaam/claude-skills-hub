---
name: windows-systems-programming
description: Windows system programming, Win32/NT APIs, virtual memory internals, PEB/TEB inspection, and IPC.
---

# Windows Systems Programming & Memory Architecture

This skill provides expert guidance and production-ready implementations for low-level Windows systems programming, memory forensics, process orchestration, and kernel interactions.

---

## 1. Virtual Memory Management & Native APIs

### Memory Allocation & State Transitions
- **Granularity & Alignment:** Windows allocates memory at 64 KB allocation granularity and 4 KB page granularity (`GetSystemInfo` -> `dwAllocationGranularity`, `dwPageSize`).
- **State Progression:** Memory progresses from `MEM_RESERVE` (allocates virtual address range without physical backing) to `MEM_COMMIT` (binds physical memory or pagefile backing).
- **Protection Modifiers:** `PAGE_READONLY`, `PAGE_READWRITE`, `PAGE_EXECUTE_READ`, `PAGE_EXECUTE_READWRITE`. Always restore original page protection flags returned by `VirtualProtect` or `VirtualProtectEx`.

### Remote Virtual Memory Traversal
```cpp
// Production template: Query and read remote virtual memory region
#include <windows.h>
#include <tlhelp32.h>
#include <iostream>
#include <vector>

bool ReadRemoteMemorySafe(HANDLE hProcess, uintptr_t address, void* buffer, size_t size) {
    SIZE_T bytesRead = 0;
    MEMORY_BASIC_INFORMATION mbi;
    
    if (VirtualQueryEx(hProcess, reinterpret_cast<LPCVOID>(address), &mbi, sizeof(mbi)) == 0) {
        return false;
    }
    
    if (mbi.State != MEM_COMMIT || (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))) {
        return false;
    }
    
    if (!ReadProcessMemory(hProcess, reinterpret_cast<LPCVOID>(address), buffer, size, &bytesRead)) {
        return false;
    }
    
    return bytesRead == size;
}
```

---

## 2. Process & Thread Orchestration

### Precise Handle Acquisition
Acquire handles with least privilege or exact access rights:
- Read-only diagnostics: `PROCESS_VM_READ | PROCESS_QUERY_INFORMATION`
- Write / allocation: `PROCESS_VM_OPERATION | PROCESS_VM_WRITE | PROCESS_VM_READ | PROCESS_QUERY_INFORMATION`
- Thread manipulation: `THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_SET_CONTEXT | THREAD_QUERY_INFORMATION`

### PEB / TEB Traversal
- **Process Environment Block (PEB):** Located via `__readgsqword(0x60)` on x64, or `NtQueryInformationProcess(ProcessBasicInformation)`.
- **Loaded Modules List:** Traverse `PEB->Ldr->InMemoryOrderModuleList` to enumerate loaded DLLs without invoking `CreateToolhelp32Snapshot` or `EnumProcessModules`.

---

## 3. Hardware Breakpoints & Context Manipulation

### Hardware Breakpoints via Debug Registers
- **Debug Registers:** `DR0`-`DR3` hold linear addresses for hardware breakpoints.
- **Control Register (`DR7`):** Configures condition (execute `00`, write `01`, read/write `11`) and length (1, 2, 4, 8 bytes).
- **Thread Context Flow:**
  1. `SuspendThread(hThread)`
  2. `CONTEXT ctx; ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS;`
  3. `GetThreadContext(hThread, &ctx);`
  4. Assign `ctx.Dr0 = targetAddress;` and enable local breakpoint bits in `ctx.Dr7`.
  5. `SetThreadContext(hThread, &ctx);`
  6. `ResumeThread(hThread)`

---

## 4. Kernel Driver Communication (IOCTL)

### Device Handle Acquisition & IOCTL Dispatch
```cpp
HANDLE hDevice = CreateFileW(
    L"\\\\.\\MyTelemetryDriver",
    GENERIC_READ | GENERIC_WRITE,
    FILE_SHARE_READ | FILE_SHARE_WRITE,
    nullptr,
    OPEN_EXISTING,
    FILE_ATTRIBUTE_NORMAL,
    nullptr
);

if (hDevice != INVALID_HANDLE_VALUE) {
    DWORD bytesReturned = 0;
    DeviceIoControl(
        hDevice,
        IOCTL_SCAN_MEMORY_SCATTER,
        &inputData, sizeof(inputData),
        &outputData, sizeof(outputData),
        &bytesReturned,
        nullptr
    );
    CloseHandle(hDevice);
}
```
