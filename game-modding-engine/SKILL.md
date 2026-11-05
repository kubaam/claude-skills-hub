---
name: game-modding-engine
description: "BeamNG.drive and vehicle physics engine modding: JBeam powertrain kinematics, EA211 1.4 TSI thermodynamic mapping (turbo boost limits, adiabatic expansion, 250-270Nm torque curves, thermal dissipation), node-beam structural integrity, Lua runtime hook lifecycles (GE and vehicle VMs), Collada DAE meshes, and log diagnostics. Auto-use for any BeamNG, JBeam, vehicle dynamics, powertrain modding, or runtime engine task."
---

# Game Modding Engine, BeamNG Runtime Architecture & Powertrain Physics

This skill provides deep systems engineering runbooks, physics continuum mechanics models, and production-grade implementations for vehicle physics simulation, JBeam structural mechanics, thermodynamic engine calibration, and Lua runtime VM extensions in BeamNG.drive.

---

## 1. BeamNG Lua Dual-VM Architecture & Hook Lifecycles

BeamNG.drive separates execution into two isolated LuaJIT virtual machines operating across different thread boundaries.

```text
┌────────────────────────────────────────────────────────────────────────┐
│ GAME ENGINE (GE) LUA VM (Main / UI Thread)                            │
│ - Scene graph, Level orchestration, Camera, Audio, ImGui / UI bindings │
│ - Lifecycle: onExtensionLoaded, onPreRender, onUpdate (variable Hz)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Asynchronous Message Passing
                                    │ be:queueObjectLua(objId, script)
                                    │ obj:queueGameEngineLua(script)
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ VEHICLE (VL) LUA VM (Deterministic Physics Worker Thread)              │
│ - 2000 Hz Sub-step Physics Loop, Powertrain, Electrics, Controllers    │
│ - Lifecycle: init, reset, update (2000 Hz), updateGFX (Graphics Frame) │
│ - Event Hooks: onBeamBroken, onNodeCollision, onCouplerAttached        │
└────────────────────────────────────────────────────────────────────────┘
```

### Complete Implementation: Strictly Typed Vehicle Controller (`powertrain_telemetry.lua`)

```lua
-- Strictly typed vehicle-context Lua extension
local M = {}

-- Module dependencies resolved via vehicle VM environment
local v = v
local obj = obj
local electrics = electrics
local powertrain = nil

-- State variables with explicit numeric initialization
local sampleTimer = 0.0
local sampleInterval = 0.05 -- 20 Hz telemetry dispatch to GE
local peakManifoldPressure = 0.0
local lastEngineRPM = 0.0
local engineThermalStress = 0.0

-- Initialization lifecycle hook (called when vehicle is spawned or configuration reloaded)
local function init()
    powertrain = v.data and v.data.powertrain
    sampleTimer = 0.0
    peakManifoldPressure = 0.0
    lastEngineRPM = 0.0
    engineThermalStress = 0.0
end

-- Reset lifecycle hook (called when vehicle is reset with 'I' or recovered)
local function reset()
    sampleTimer = 0.0
    peakManifoldPressure = 0.0
    lastEngineRPM = 0.0
    engineThermalStress = 0.0
end

-- High-frequency deterministic physics tick (executed at 2000 Hz in the physics simulation step)
local function update(dtSim)
    local currentRPM = electrics.values.rpm or 0.0
    local boostPressureBar = electrics.values.turboBoost or 0.0

    if boostPressureBar > peakManifoldPressure then
        peakManifoldPressure = boostPressureBar
    end

    -- High-frequency thermal stress accumulator
    if currentRPM > 5000.0 and boostPressureBar > 1.2 then
        engineThermalStress = engineThermalStress + (dtSim * 1.5)
    else
        engineThermalStress = math.max(0.0, engineThermalStress - (dtSim * 0.5))
    end
end

-- Visual frame update hook (executed once per graphic presentation frame, typically 60-144 Hz)
local function updateGFX(dtReal)
    sampleTimer = sampleTimer + dtReal
    if sampleTimer >= sampleInterval then
        sampleTimer = sampleTimer - sampleInterval

        local rpm = electrics.values.rpm or 0.0
        local speedKmh = (electrics.values.wheelspeed or 0.0) * 3.6
        local engineTemp = electrics.values.watertemp or 90.0
        local boostBar = electrics.values.turboBoost or 0.0

        -- Dispatch non-blocking telemetry event to Game Engine (GE) Lua VM
        local command = string.format(
            "extensions.hook('onVehicleTelemetryData', %d, %.1f, %.1f, %.2f, %.1f, %.2f)",
            obj:getId(),
            rpm,
            speedKmh,
            boostBar,
            engineTemp,
            engineThermalStress
        )
        obj:queueGameEngineLua(command)
    end
end

-- Event hook triggered when a structural beam exceeds its beamBreak yield force
local function onBeamBroken(beamId, energy)
    local command = string.format(
        "extensions.hook('onVehicleBeamBroken', %d, %d, %.2f)",
        obj:getId(),
        beamId,
        energy
    )
    obj:queueGameEngineLua(command)
end

-- Event hook triggered when a chassis node strikes another physics surface
local function onNodeCollision(nodeId, surfaceId, normalX, normalY, normalZ, force)
    if force > 15000.0 then -- Filter impacts above 15 kN
        local command = string.format(
            "extensions.hook('onVehicleHeavyImpact', %d, %d, %.1f)",
            obj:getId(),
            nodeId,
            force
        )
        obj:queueGameEngineLua(command)
    end
end

-- Public interface bindings for BeamNG VM loader
M.init = init
M.reset = reset
M.update = update
M.updateGFX = updateGFX
M.onBeamBroken = onBeamBroken
M.onNodeCollision = onNodeCollision

return M
```

---

## 2. EA211 1.4 TSI Thermodynamic Engine Mapping & Stage 1 Remap

The Volkswagen EA211 1.4 TSI engine (1395 cc, Bore 74.5 mm, Stroke 80.0 mm, Compression Ratio $\varepsilon = 10.5:1$) utilizes an exhaust manifold integrated directly into the cylinder head, a dual-circuit cooling loop, and an electronically actuated wastegate turbocharger.

```text
EA211 1.4 TSI THERMODYNAMIC POWER & TORQUE MAP (Stage 1 Remap)
Torque (Nm)                                                      Power (kW / hp)
 280 │      ┌─────────────────────────────┐                         │ 120 / 163
 260 │     /  Peak Torque Plateau: 250-270 Nm \                     │ 116 / 158 [PEAK POWER]
 240 │    /   (1500 - 3500 RPM)                \                    │ 100 / 136
 220 │   /                                      \                   │
 200 │  /                                        \                  │ 80 / 109
 180 │ /                                          \                 │
 160 │/                                            \                │ 60 / 82
  0  └──────────────────────────────────────────────────────────────┴─
     0   1000  1500  2000  2500  3000  3500  4000  5000  5500  6000  RPM
```

### Kinetic Gas Expansion & Adiabatic Thermodynamics
For ideal gas expansion during the power stroke:
$$P_2 = P_1 \left(\frac{V_1}{V_2}\right)^\gamma = P_1 \left(\frac{1}{\varepsilon}\right)^\gamma$$
$$T_2 = T_1 \left(\frac{V_1}{V_2}\right)^{\gamma - 1} = T_1 \left(\frac{1}{\varepsilon}\right)^{\gamma - 1}$$
Where $\gamma \approx 1.35$ for combusted hydrocarbon-air mixtures at elevated temperatures ($>1200\text{ K}$).

- **Stage 1 Manifold Absolute Pressure (MAP):** $2.35 - 2.45 \text{ bar}$ absolute ($1.35 - 1.45 \text{ bar}$ relative boost).
- **Integrated Cylinder Head Exhaust Cooling:** Reduces exhaust gas temperature before reaching the turbine, allowing sustained stoichiometric ($\lambda = 1.0$) operation without excessive fuel enrichment.
- **Intercooler Efficiency:** Liquid-cooled charge air cooler integrated into the intake manifold:
  $$T_{\text{manifold}} = T_{\text{ambient}} + (T_{\text{compressor\_out}} - T_{\text{ambient}}) \times (1 - \eta_{\text{ic}})$$
  Where $\eta_{\text{ic}} = 0.85$ (water-to-air charge cooler).

### Complete JBeam Specification: `ea211_14tsi_engine.jbeam`

```json
{
  "ea211_14tsi_engine": {
    "information": {
      "authors": "Ambry Systems",
      "name": "1.4L TSI EA211 I4 Engine (Stage 1 Remap 116kW/270Nm)",
      "value": 3400
    },
    "slotType": "golf_engine",
    "slots": [
      ["type", "default", "description"],
      ["golf_transmission", "golf_transmission_6M", "Transmission"],
      ["golf_intake_14tsi", "golf_turbo_stage1", "Turbocharger System"]
    ],
    "powertrain": [
      ["type", "name", "inputName", "inputIndex"],
      ["combustionEngine", "mainEngine", "dummy", 0]
    ],
    "mainEngine": {
      "torque": [
        ["rpm", "torque"],
        [0, 0],
        [500, 110],
        [1000, 190],
        [1500, 255],
        [1800, 268],
        [2200, 270],
        [2800, 270],
        [3500, 265],
        [4000, 252],
        [4500, 235],
        [5000, 222],
        [5500, 202],
        [6000, 185],
        [6500, 150]
      ],
      "idleRPM": 750,
      "maxRPM": 6500,
      "hasRevLimiter": true,
      "revLimiterType": "soft",
      "revLimiterRPM": 6400,
      "inertia": 0.115,
      "friction": 12.5,
      "dynamicFriction": 0.024,
      "engineBrakeTorque": 36,
      "burnEfficiency": [
        [0, 0.20],
        [0.2, 0.28],
        [0.5, 0.35],
        [0.8, 0.38],
        [1, 0.34]
      ],
      "energyStorage": "mainFuelTank",
      "requiredEnergyType": "gasoline",
      "thermodynamics": {
        "engineBlockMaterial": "aluminum",
        "cylinderWallThickness": 0.0055,
        "coolantVolume": 6.5,
        "radiatorArea": 0.38,
        "radiatorEffectiveness": 14500,
        "coolantThermostatOpeningTemp": 87,
        "oilVolume": 4.0,
        "oilThermostatOpeningTemp": 100
      }
    },
    "turbocharger": {
      "bovSoundFileName": "event:>Vehicle>Forced_Induction>Turbo_01>turbo_bov",
      "bovSoundVolume": 0.35,
      "hissSoundFileName": "event:>Vehicle>Forced_Induction>Turbo_01>turbo_hiss",
      "hissSoundVolume": 0.40,
      "whineSoundFileName": "event:>Vehicle>Forced_Induction>Turbo_01>turbo_spin",
      "whineSoundVolume": 0.45,
      "turboSize": 0.45,
      "targetBoost": 1.40,
      "wastegateStart": 1.30,
      "wastegateLimit": 1.42,
      "maxBoost": 1.55,
      "pressureRate": 18,
      "friction": 1.1,
      "inertia": 0.0018,
      "damageThresholdRPM": 195000,
      "pressurePSI": [
        ["rpm", "psi"],
        [0, 0.0],
        [1000, 2.2],
        [1400, 12.5],
        [1800, 20.0],
        [2500, 20.3],
        [3500, 20.3],
        [4500, 19.5],
        [5500, 18.2],
        [6500, 15.0]
      ],
      "engineDef": [
        ["type"],
        ["mainEngine"]
      ]
    }
  }
}
```

---

## 3. Powertrain Kinematics & 6-Speed Manual Transmission

The MQ200 / MQ250 transverse 6-speed manual transmission delivers engine torque to the front wheels (FWD) through an open differential supported by electronic transverse differential lock (XDS) braking torque vectoring.

### Physical Kinematic Specifications
- **Curb Weight:** 1241 kg (Volkswagen Golf Variant Facelift 7.5 Maraton Edition).
- **Wheels & Tires:** 225/45 R17 on 17" Dijon alloy wheels.
- **Gear Ratios:**
  - 1st: 3.615
  - 2nd: 1.947
  - 3rd: 1.281
  - 4th: 0.973
  - 5th: 0.778
  - 6th: 0.646
  - Reverse: 3.182
  - Final Drive Ratio: 3.933

### Complete JBeam Specification: `ea211_transmission_6m.jbeam`

```json
{
  "golf_transmission_6M": {
    "information": {
      "authors": "Ambry Systems",
      "name": "6-Speed Manual MQ250 Transmission",
      "value": 1850
    },
    "slotType": "golf_transmission",
    "slots": [
      ["type", "default", "description"],
      ["golf_differential_F", "golf_differential_F_open", "Front Differential"]
    ],
    "powertrain": [
      ["type", "name", "inputName", "inputIndex"],
      ["frictionClutch", "clutch", "mainEngine", 1],
      ["manualGearbox", "gearbox", "clutch", 1]
    ],
    "clutch": {
      "clutchMass": 4.8,
      "clutchDiameter": 0.228,
      "clutchFriction": 1.2,
      "torqueLimit": 420,
      "engagementTravel": 0.65,
      "springStiffness": 8500
    },
    "gearbox": {
      "gearRatios": [-3.182, 0, 3.615, 1.947, 1.281, 0.973, 0.778, 0.646],
      "parkLockTorque": 2500,
      "friction": 1.15,
      "dynamicFriction": 0.0012,
      "torqueLossCoef": 0.013
    },
    "differential": {
      "type": "open",
      "finalDrive": 3.933,
      "friction": 3.5,
      "dynamicFriction": 0.002
    }
  }
}
```

---

## 4. Node-Beam Structural Integrity & Continuum Mechanics

BeamNG simulates real-time structural dynamics using a mass-spring-damper lattice network.

```text
NODE-BEAM CONTINUUM DYNAMICS
  Node 1 (m1, x1, v1)               Node 2 (m2, x2, v2)
      ●─────────────────────────────────────●
       \                                   /
        \       Beam (k, c, L0)           /
         \  F = -k(L - L0) - c(v_rel)    /
          \                             /
           ●───────────────────────────●
      Node 3 (m3)                   Node 4 (m4)
```

### Continuum Mechanics Equations
1. **Elastic Spring Force:**
   $$\mathbf{F}_{\text{spring}} = -k_{\text{beam}} (L - L_0) \hat{\mathbf{u}}$$
2. **Viscous Damping Force:**
   $$\mathbf{F}_{\text{damping}} = -c_{\text{beam}} (\Delta \mathbf{v} \cdot \hat{\mathbf{u}}) \hat{\mathbf{u}}$$
3. **Plastic Deformation Limit (`beamDeform`):**
   When instantaneous tensile or compressive force $|\mathbf{F}| > F_{\text{deform}}$, the rest length $L_0$ undergoes irreversible plastic shift:
   $$\Delta L_0 = \text{sign}(\mathbf{F}) \times \frac{|\mathbf{F}| - F_{\text{deform}}}{k_{\text{beam}} \times 10}$$
4. **Rupture / Yield Threshold (`beamBreak`):**
   When $|\mathbf{F}| > F_{\text{break}}$, the beam fails completely and is removed from the physics solver matrix.

### Complete JBeam Chassis Section: `golf_chassis_subframe.jbeam`

```json
{
  "golf_chassis_subframe": {
    "information": {
      "authors": "Ambry Systems",
      "name": "Front Structural Subframe & Engine Mounts",
      "value": 1200
    },
    "slotType": "golf_subframe_F",
    "nodes": [
      ["id", "posX", "posY", "posZ"],
      {"frictionCoef": 0.5},
      {"nodeMaterial": "|NM_METAL"},
      {"collision": true},
      {"selfCollision": true},
      // Front subframe mounting nodes (mass in kg)
      {"nodeWeight": 6.8},
      ["sf_fl",  0.42, -1.25, 0.28],
      ["sf_fr", -0.42, -1.25, 0.28],
      ["sf_rl",  0.44, -0.65, 0.26],
      ["sf_rr", -0.44, -0.65, 0.26],
      // Engine cradle nodes
      {"nodeWeight": 8.5},
      ["eng_fl",  0.28, -1.15, 0.42],
      ["eng_fr", -0.28, -1.15, 0.42],
      ["eng_rl",  0.28, -0.85, 0.42],
      ["eng_rr", -0.28, -0.85, 0.42]
    ],
    "beams": [
      ["id1:", "id2:"],
      {"beamPrecompression": 1.0},
      {"beamType": "|NORMAL"},
      // High-strength subframe perimeter beams
      {"beamSpring": 8501000, "beamDamp": 650},
      {"beamDeform": 75000, "beamBreak": 185000},
      ["sf_fl", "sf_fr"],
      ["sf_rl", "sf_rr"],
      ["sf_fl", "sf_rl"],
      ["sf_fr", "sf_rr"],
      // Diagonal cross-bracing for torsional rigidity
      {"beamDeform": 85000, "beamBreak": 210000},
      ["sf_fl", "sf_rr"],
      ["sf_fr", "sf_rl"],
      // Hydro-mount simulated engine cradle beams
      {"beamSpring": 1850000, "beamDamp": 1200},
      {"beamDeform": 35000, "beamBreak": 95000},
      ["eng_fl", "sf_fl"],
      ["eng_fr", "sf_fr"],
      ["eng_rl", "sf_rl"],
      ["eng_rr", "sf_rr"],
      ["eng_fl", "eng_fr"],
      ["eng_rl", "eng_rr"],
      ["eng_fl", "eng_rl"],
      ["eng_fr", "eng_rr"]
    ],
    "triangles": [
      ["id1:", "id2:", "id3:"],
      {"groundModel": "metal"},
      {"dragCoef": 0.32},
      ["sf_fl", "sf_fr", "sf_rl"],
      ["sf_fr", "sf_rr", "sf_rl"]
    ]
  }
}
```

---

## 5. Automated Real-Time Diagnostics & Log Monitoring

Mod collisions, syntax errors, and missing assets in `beamng.log` cause nondeterministic physics crashes or silent mod failures.

### Complete Implementation: Python Mod Integrity & Log Parser (`beamng_diagnostics.py`)

```python
#!/usr/bin/env python3
"""
BeamNG.drive Real-Time Log Forensics & JBeam Conflict Resolver
Strictly typed, production-ready log analysis and deduplication tool.
"""

import re
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple


class LogEntry(NamedTuple):
    timestamp: str
    level: str
    source: str
    message: str


class BeamNGDiagnostics:
    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.entries: List[LogEntry] = []
        self.duplicate_parts: Dict[str, List[str]] = {}
        self.duplicate_actions: List[str] = []
        self.missing_shapes: List[str] = []
        self.lua_exceptions: List[str] = []

    def parse_log(self) -> None:
        if not self.log_path.exists():
            raise FileNotFoundError(f"BeamNG log not found: {self.log_path}")

        pattern = re.compile(r"^(\d+\.\d+)\|([A-Z])\|([^|]+)\|(.*)$")

        with open(self.log_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                match = pattern.match(line)
                if match:
                    entry = LogEntry(
                        timestamp=match.group(1),
                        level=match.group(2),
                        source=match.group(3).strip(),
                        message=match.group(4).strip()
                    )
                    self.entries.append(entry)
                    self._categorize_entry(entry)

    def _categorize_entry(self, entry: LogEntry) -> None:
        # Detect duplicate JBeam part identifiers
        if "parts names are duplicate:" in entry.message:
            part_match = re.search(r"parts names are duplicate:\s*([^\s]+)\s*in folders:\s*\{(.*)\}", entry.message)
            if part_match:
                part_name = part_match.group(1)
                folders = [f.strip() for f in part_match.group(2).split(",")]
                self.duplicate_parts[part_name] = folders

        # Detect duplicate input actions
        elif "Detected duplication of action:" in entry.message:
            action_match = re.search(r"Detected duplication of action:\s*([^\s,]+)", entry.message)
            if action_match:
                self.duplicate_actions.append(action_match.group(1))

        # Detect missing Collada DAE meshes
        elif "Failed to load Collada shape" in entry.message or "Unable to load DAE" in entry.message:
            self.missing_shapes.append(entry.message)

        # Detect Lua syntax or runtime errors
        elif entry.level == "E" and ("lua" in entry.source.lower() or "error in" in entry.message.lower()):
            self.lua_exceptions.append(f"[{entry.source}] {entry.message}")

    def generate_report(self) -> str:
        report = []
        report.append("=" * 70)
        report.append("BEAMNG.DRIVE MOD INTEGRITY & FORENSIC DIAGNOSTIC REPORT")
        report.append("=" * 70)

        report.append(f"\n1. DUPLICATE JBEAM PARTS: {len(self.duplicate_parts)}")
        for part, folders in self.duplicate_parts.items():
            report.append(f"   [!] Part '{part}' clashing across: {', '.join(folders)}")

        report.append(f"\n2. CONFLICTING INPUT ACTIONS: {len(self.duplicate_actions)}")
        for action in set(self.duplicate_actions):
            report.append(f"   [!] Action clashing: '{action}'")

        report.append(f"\n3. MISSING COLLADA DAE SHAPES: {len(self.missing_shapes)}")
        for shape in self.missing_shapes:
            report.append(f"   [!] {shape}")

        report.append(f"\n4. LUA RUNTIME EXCEPTIONS: {len(self.lua_exceptions)}")
        for exc in self.lua_exceptions:
            report.append(f"   [!] {exc}")

        report.append("\n" + "=" * 70)
        return "\n".join(report)


def main() -> int:
    default_log = Path.home() / "AppData" / "Local" / "BeamNG.drive" / "0.33" / "beamng.log"
    log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_log

    if not log_path.exists():
        print(f"Log file does not exist: {log_path}", file=sys.stderr)
        return 1

    diagnostics = BeamNGDiagnostics(log_path)
    diagnostics.parse_log()
    print(diagnostics.generate_report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

---

## 6. Reference Directives

- `12-game-modding-and-runtime-engines.md`
