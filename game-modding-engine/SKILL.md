---
name: game-modding-engine
description: "BeamNG.drive modding: Lua runtime lifecycles (GE/vehicle VMs, extensions), JBeam structures (nodes, beams, slots, powertrain), Collada DAE meshes, materials.json diagnostics, mod packaging and log debugging. Auto-use for any BeamNG, JBeam or vehicle-mod task."
---

# Game Modding Engine & BeamNG Runtime Architecture

This skill provides deep systems knowledge and troubleshooting runbooks for game engine modding, specifically the BeamNG.drive simulation framework and Lua runtime subsystems.

---

## 1. BeamNG Lua Architecture & Separation of Concerns

### Execution Contexts
- **Game Engine (GE) Lua:** Runs on the main game thread. Manages UI, level loading, scene graphs, sound, input bindings, and camera control (`core_*`, `ui_*`, `extensions`).
- **Vehicle (VL) Lua:** Runs in a deterministic physics simulation loop per vehicle entity. Manages powertrain, physics signals, beam dynamics, electrics, and controllers (`controller.*`, `v.data`, `electrics.values`).
- **Cross-Context Communication:** Use `obj:queueGameEngineLua(string)` to pass events from vehicle physics back to GE, or `be:queueObjectLua(objId, string)` to dispatch instructions from GE to specific vehicle instances.

---

## 2. JBeam Parsing & Conflict Resolution

### Structure & Part Definitions
```json
{
  "part_unique_identifier": {
    "information": {
      "authors": "AuthorName",
      "name": "Component Display Name",
      "value": 250
    },
    "slotType": "vehicle_slot_name",
    "slots": [
      ["type", "default", "description"],
      ["sub_slot_name", "sub_part_default", "Sub Part Description"]
    ],
    "nodes": [
      ["id", "posX", "posY", "posZ"],
      {"nodeWeight": 4.5}
    ],
    "beams": [
      ["id1:", "id2:"],
      {"beamPrecompression": 1.0, "beamType": "|NORMAL"}
    ]
  }
}
```

### JBeam Collision Detection & Auto-Resolution
- **Duplicate Part Names:** When two separate mods define the exact same part identifier (`parts names are duplicate: X in folders: {A, B}`), the game engine nondeterministically selects one, causing corrupt vehicle configurations.
- **Resolution Strategy:** Namespace custom parts with a distinct prefix (`modprefix_partname`) in both `slotType` and child part declarations.

---

## 3. Input Actions & Event Binding Deduplication

### `input_actions.json` Conflict Resolution
When duplicate actions clash across vehicle mods (`Detected duplication of action: X, source A vs source B`):
1. Locate the conflicting `input_actions.json` file inside the mod zip or unpacked directory.
2. If the actions provide redundant duplicate bindings (e.g. shared hydraulic controls), rename the action identifier in the secondary mod or remove the duplicate definition.
3. Update vehicle Lua scripts listening to `input_actions` to bind to the newly namespaced action event.

---

## 4. Real-Time Log Monitoring & Auto-Diagnostics

### Parsing `beamng.log` Patterns
- Error lines: `[timestamp]|E|[source]|[message]`
- Warning lines: `[timestamp]|W|[source]|[message]`
- Automatically scan for:
  - Collada DAE loading failures (`Failed to load Collada shape`)
  - Missing entry points (`No entry point for level found`)
  - Duplicate JBeam parts and input actions
  - Lua syntax and runtime exceptions
