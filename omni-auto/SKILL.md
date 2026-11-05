---
name: omni-auto
description: "The ultimate end-to-end autonomous execution meta-skill chaining research, architectural design, TDD implementation, adversarial fuzzing, security review, and zero-downtime deployment without human intervention. Auto-use when executing mission-critical autonomous objectives requiring complete end-to-end delivery from raw specification or ambiguous prompt to fully verified, hardened, and deployed production state."
---

# omni-auto: Ultimate End-to-End Autonomous Execution Meta-Skill

Closed-loop, fully autonomous software engineering and delivery system. Operates without human handoffs, intermediate prompts, or manual intervention. Drives goals from initial requirement synthesis down to verified, hardened, and deployed production software.

---

## 1. Core Operating Principles

1. **Zero Human In-the-Loop:** Self-directed progression through all phases. Stop only if cryptographically or physically blocked by missing external infrastructure credentials.
2. **Zero Placeholder Policy:** No stubs, no `// TODO`, no partial implementations, no skipped error checks. All code must be 100% runnable, strictly typed, and verified.
3. **Deterministic Grounding:** Speculative assumptions are prohibited. Missing inputs are treated as missing dependencies and tagged as `Null Pointer Exception: <unknown>`.
4. **Adversarial Verification:** Implementation is never complete upon passing basic unit tests; it must survive adversarial fuzzing, fault injection, and security audits.

---

## 2. Seven-Stage Autonomous Pipeline

```
[Phase 1: Recon & Ingestion]
           │
           ▼
[Phase 2: Architecture & Contracts]
           │
           ▼
[Phase 3: Adversarial TDD Harness]
           │
           ▼
[Phase 4: Deterministic Implementation Loop] ◄──┐ (iterate to green)
           │                                    │
           ▼                                    │
[Phase 5: Fuzzing & Fault Injection] ───────────┘ (regressions)
           │
           ▼
[Phase 6: Zero-Trust Security Audit]
           │
           ▼
[Phase 7: Canary Deployment & Telemetry]
```

### Phase 1: Recon & Ingestion
- **Chained Modules:** `big-projects/modules/bmad-deep-recon`, `research-understanding/modules/understand`, `engineering-discipline/modules/search-first`
- **Execution:**
  1. Map project structure, build configs, toolchains, runtime versions, and test suites.
  2. Parse symbol call-graphs, API boundaries, and external network/database sinks.
  3. Detect existing design patterns and coding conventions (`engineering-discipline/modules/<lang>-patterns`).
  4. Isolate external constraints and immutable system requirements.

### Phase 2: Architecture & Contract Synthesis
- **Chained Modules:** `big-projects/modules/bmad-architecture`, `engineering-discipline/modules/writing-plans`, `engineering-discipline/modules/api-design`
- **Execution:**
  1. Define explicit interface contracts, schema definitions, and domain invariants.
  2. Structure memory management and resource lifecycles (RAII, zero-leak guarantees).
  3. Formalize failure modes, backoff strategies, and fault recovery paths.
  4. Decompose the objective into atomic, independently verifiable milestones.

### Phase 3: Adversarial Test Harness (TDD)
- **Chained Modules:** `engineering-discipline/modules/test-driven-development`, `engineering-discipline/modules/e2e-testing`
- **Execution:**
  1. Author comprehensive failing test cases before writing any production code.
  2. Cover boundary conditions: null inputs, empty collections, integer overflow thresholds, network timeouts.
  3. Establish property-based test suites and invariant checks for complex data transformations.
  4. Ensure end-to-end integration tests simulate real user flows and IPC boundaries.

### Phase 4: Deterministic Implementation Loop
- **Chained Modules:** `engineering-discipline/modules/autonomous-loops`, `dev-workflows/modules/always-complete`, `engineering-discipline/modules/subagent-driven-development`
- **Execution:**
  1. Implement production logic targeting the failing test suites.
  2. Enforce strict typing, comprehensive error wrapping, and defensive boundary assertions.
  3. Dispatch independent sub-tasks to isolated subagents when execution can proceed in parallel.
  4. Loop autonomously until all unit and integration tests are green.

### Phase 5: Fuzzing & Fault Injection
- **Chained Modules:** `systems-engineering/modules/advanced-debugging`, `systems-engineering/modules/perf-profile`, `game-security/modules/vulnerability-research`
- **Execution:**
  1. Subject parsers, decoders, and API inputs to fuzzing payloads (malformed JSON, corrupted packets, oversized buffers).
  2. Simulate socket disconnects, disk-full conditions, and concurrency races.
  3. Run memory sanitizers, heap snapshot analysis, and leak checks (`systems-engineering/modules/perf-profile`).
  4. If any crash or regression is triggered, route back to Phase 3 with a new reproducing test case.

### Phase 6: Zero-Trust Security Audit
- **Chained Modules:** `secure-release`, `engineering-discipline/modules/security-review`, `engineering-discipline/modules/mcp-dependency-review`
- **Execution:**
  1. Evaluate threat vectors across input vectors, privilege boundaries, and authentication handlers.
  2. Audit third-party packages with ecosystem scanners (`npm audit`, `cargo audit`, `pip-audit`).
  3. Audit MCP tools, shell executions, and file I/O operations against privilege escalation.
  4. Remediate all High and Critical findings before deployment clearance.

### Phase 7: Canary Deployment & Telemetry Verification
- **Chained Modules:** `dev-workflows/modules/deploy`, `engineering-discipline/modules/verification-before-completion`, `dev-workflows/modules/visual-verdict`
- **Execution:**
  1. Create atomic, imperative git commits documenting the architectural changes.
  2. Trigger automated deployment / build pipeline.
  3. Execute post-deploy smoke tests: verify HTTP 200 responses, health probes, and live metrics.
  4. Capture visual snapshots / UI verification if the surface includes web frontends (`dev-workflows/modules/visual-verdict`).
  5. Generate execution log summarizing changes, tests executed, and production verification state.
