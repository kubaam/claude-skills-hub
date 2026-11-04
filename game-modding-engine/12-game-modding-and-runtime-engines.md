# Rule 12: Game Modding & Runtime Engines

## 1. Engine Lua Lifecycle & Cross-Thread IPC
- **Game Engine (GE) vs Vehicle (VL) Lua:** Enforce clean separation of concerns:
  - GE Lua: UI, level orchestration, extensions, input listeners (`extensions.hook`).
  - VL Lua: Deterministic 2000 Hz physics loops, powertrain simulation, beam state (`electrics.values`, `v.data`).
- **Cross-Boundary Messaging:** Use `obj:queueGameEngineLua` and `be:queueObjectLua` for asynchronous inter-context message passing.

## 2. JBeam Schemas & Part Name Deduplication
- **Namespace Isolation:** Never leave generic part names in custom vehicle modifications. Always prefix part names (`modname_partname`) in both `slotType` and sub-parts to prevent engine clashing (`parts names are duplicate: X in folders: {A, B}`).
- **Schema Validation:** Ensure all nodes, beams, pressureGroups, and triangles have valid IDs and matched syntax.

## 3. Input Actions & Event Binding Sanitation
- **Action Clashing Resolution:** Scan `input_actions.json` across active vehicle mods. Eliminate duplicated action names (e.g. conflicting hydraulic bindings) by namespacing custom actions or stripping redundant declarations.

## 4. Real-Time Log Monitoring & Automated Repair
- **Log Engine Telemetry:** Implement automated log watchers parsing `beamng.log` in real-time for:
  - Error level `|E|` events (duplicate JBeam parts, duplicate input actions, Lua syntax errors).
  - Warning level `|W|` events (missing level entry points, Collada DAE shape loading failures).
  - Perform autonomous mod zip patching or unpacked directory remediation without manual intervention.
