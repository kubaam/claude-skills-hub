---
name: advanced-debugging
description: Advanced debugging techniques using WinDbg, GDB, and LLDB for systems programming.
---

# Advanced Debugging & Diagnostics

Use this skill when diagnosing complex crashes, memory corruption, deadlocks, and system-level issues in C/C++, Rust, and Windows/Linux systems.

## WinDbg Strategies (Windows)
- **Time Travel Debugging (TTD)**: Use TTD traces for reverse execution to find the exact point of memory corruption.
- **Kernel Debugging**: Utilize KDNET for remote kernel debugging. Inspect IRQL, bugcheck codes, and driver states.
- **Commands**:
  - `!analyze -v`: Automated crash analysis.
  - `!peb`, `!teb`: Inspect process and thread environment blocks.
  - `!heap -s`: Heap corruption analysis.
  - `.reload /f`: Force symbol reloading.
  - `!locks`: Identify deadlocks.

## GDB / LLDB Strategies (Linux/macOS)
- **Core Dumps**: Analyze segmentation faults using `gdb <executable> <core>`.
- **Reverse Execution**: Use `record` in GDB for deterministic debugging.
- **Sanitizers**: Always compile with ASAN/UBSAN (`-fsanitize=address,undefined`) when reproducing issues.

## Automation
Write Python scripts using the WinDbg data model (`pykd` or native `dbgeng`) or GDB Python API to automate repetitive memory structure traversals.
