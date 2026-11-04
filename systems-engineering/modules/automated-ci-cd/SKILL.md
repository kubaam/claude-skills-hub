---
name: automated-ci-cd
description: Advanced continuous integration and deployment pipelines for systems code.
---

# Automated CI/CD for Systems Engineering

Use this skill when designing or debugging automated build, test, and deployment pipelines.

## Principles
- **Reproducible Builds**: Always pin dependency versions, compiler versions, and base OS images (e.g., Docker containers for Linux, specific VM images for Windows).
- **Matrix Builds**: Compile and test across all target architectures (x86_64, aarch64) and operating systems (Windows, Linux, macOS).
- **Security Scanning**: Integrate static application security testing (SAST), dependency scanning, and binary signing.

## Pipeline Steps
1. **Linting & Formatting**: Enforce `clang-format`, `rustfmt`, and strict warning flags (`-Wall -Wextra -Werror` / `/WX`).
2. **Build**: Use CMake or Cargo. Leverage build caches (ccache, sccache) to reduce CI time.
3. **Unit Tests**: Run tests with sanitizers (ASAN/UBSAN/TSAN) enabled on Linux runners.
4. **Integration Tests**: Spin up ephemeral databases or containerized services for end-to-end tests.
5. **Artifact Publishing**: Strip debug symbols (store them separately for crash analysis) and sign binaries (Authenticode/GPG) before releasing to GitHub Releases or artifact registries.
