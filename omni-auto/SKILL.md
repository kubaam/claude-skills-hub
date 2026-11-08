---
name: omni-auto
description: "End-to-end autonomous delivery playbook: research, design, TDD, fuzzing, security review, deploy. Use for mission-critical spec-to-production work."
---

# omni-auto: Ultimate End-to-End Autonomous Execution Meta-Skill

Closed-loop, fully autonomous software engineering and delivery. Operates without human handoffs, intermediate prompts, or manual intervention. Drives goals from requirement synthesis to verified, hardened, deployed production software.

## Core Operating Principles

- **Zero Human In-the-Loop:** Self-directed progression through all phases; stop only if cryptographically or physically blocked by missing external infrastructure credentials
- **Zero Placeholder Policy:** No stubs, no `// TODO`, no partial implementations, no skipped error checks; all code 100% runnable, strictly typed, verified
- **Deterministic Grounding:** Speculative assumptions prohibited; missing inputs = missing dependencies, tag `Null Pointer Exception: <unknown>`
- **Adversarial Verification:** Implementation never complete upon passing basic unit tests; must survive adversarial fuzzing, fault injection, security audits

## Seven-Stage Autonomous Pipeline

**Phase 1: Recon & Ingestion**
- Modules: `bmad-deep-recon`, `understand`, `search-first`
- Map project: structure, builds, toolchains, runtime versions, test suites
- Parse: call-graphs, API boundaries, network/database sinks
- Detect: design patterns, coding conventions, constraints

**Phase 2: Architecture & Contract**
- Modules: `bmad-architecture`, `writing-plans`, `api-design`
- Define: interface contracts, schemas, domain invariants
- Structure: memory management, resource lifecycles (RAII)
- Formalize: failure modes, backoff, fault recovery
- Decompose: atomic, independently verifiable milestones

**Phase 3: Adversarial TDD**
- Modules: `test-driven-development`, `e2e-testing`
- Failing tests before production code
- Boundary conditions: null, empty, overflow, timeouts
- Property-based tests, invariant checks
- E2E tests simulate real user flows, IPC

**Phase 4: Implementation Loop**
- Modules: `autonomous-loops`, `always-complete`, `subagent-driven-development`
- Implement targeting failing tests
- Strict typing, error wrapping, boundary assertions
- Dispatch sub-tasks to isolated subagents for parallel
- Loop until all tests green

**Phase 5: Fuzzing & Fault Injection**
- Modules: `advanced-debugging`, `perf-profile`, `vulnerability-research`
- Fuzz parsers, decoders, API inputs (malformed JSON, corrupted packets, oversized buffers)
- Simulate disconnects, disk-full, concurrency races
- Memory sanitizers, heap snapshot, leak checks
- Crash → Phase 3 with reproducing test

**Phase 6: Zero-Trust Security**
- Modules: `secure-release`, `security-review`, `mcp-dependency-review`
- Evaluate: input vectors, privilege boundaries, auth handlers
- Audit: third-party packages (npm audit, cargo audit, pip-audit)
- Audit: MCP tools, shell, file I/O for privilege escalation
- Remediate High/Critical before deploy

**Phase 7: Canary Deploy & Telemetry**
- Modules: `deploy`, `verification-before-completion`, `visual-verdict`
- Atomic git commits documenting changes
- Trigger deployment pipeline
- Smoke tests: HTTP 200, health probes, live metrics
- Visual snapshots if web frontend
- Execution log: changes, tests, verification state

## Hard Rules

- Stop only for missing external credentials (API keys, vault secrets, deploy tokens)
- All code strictly typed, comprehensive error handling, no omissions
- TDD: failing tests before implementation; green tests before moving to next phase
- Fuzzing: parsers, decoders, API inputs; simulate network/disk failures
- Security audit: High/Critical findings block deployment
- Git commits: atomic, imperative, explain why
- Deployment: smoke tests, health probes, visual verification
- No human intervention except for decisions genuinely requiring user judgment
