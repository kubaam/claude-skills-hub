---
name: kinetic-modding
description: "Physics-grounded automotive thermodynamics, EA211 powertrain modeling, and BeamNG JBeam simulation meta-skill. Integrates adiabatic expansion, thermal efficiency limits, turbocharger pressure mapping, 2000 Hz vehicle Lua dynamics, structural node-beam elasticity, and clash-free mod integration. Auto-use when modeling vehicle powertrain thermodynamics, authoring or tuning BeamNG JBeam physics, or diagnosing vehicle simulation dynamics."
---

# kinetic-modding: Automotive Thermodynamics & BeamNG Physics Simulation

Meta-skill for high-fidelity automotive powertrain physics, thermodynamic gas modeling, and BeamNG.drive simulation engineering. Combines first-principles thermodynamic calculations with deterministic JBeam node-beam finite element modeling and real-time vehicle Lua subsystems.

---

## 1. Thermodynamic & Powertrain Physics Modeling

### Kinetic Gas Expansion & Thermodynamic Cycle
- **Adiabatic Compression and Expansion:**
  - Governed by $P V^\gamma = \text{constant}$, where $\gamma = \frac{C_p}{C_v} \approx 1.35 - 1.40$ for air-fuel mixture.
  - Polytropic indicated work:
    $$W = \frac{P_1 V_1 - P_2 V_2}{\gamma - 1}$$
  - Thermal efficiency of Otto/Miller cycle: $\eta_{\text{th}} = 1 - \frac{1}{r^{\gamma - 1}}$, accounting for variable intake valve closing (Miller cycle) to lower pumping losses.
- **Thermal Heat Dissipation:**
  - In-cylinder convective heat transfer modeled via Woschni's equation.
  - Thermal flux to cylinder head and block: $Q_{\text{wall}} = h_c \cdot A \cdot (T_{\text{gas}} - T_{\text{wall}})$.
  - Energy partition: ~30-35% brake thermal efficiency, ~30% coolant jacket rejection, ~30% exhaust enthalpy, ~5-10% parasitic friction and radiation.

### EA211 Powertrain Architecture & Stage 1 Remap
- **Architecture:** 1.4 TSI EA211 (1,395 cm³, aluminum block/head, dual VVT, integrated exhaust manifold into cylinder head for rapid thermal stabilization).
- **Thermodynamic Remap Target:**
  - Factory baseline: 92 kW (125 hp) @ 5000–6000 RPM, 200 Nm @ 1400–4000 RPM.
  - Stage 1 Remap: 116 kW (158 hp) @ 5200–5800 RPM, 250–270 Nm peak torque @ 1750–3800 RPM.
  - Peak boost pressure ratio: $P_{\text{boost}} / P_{\text{amb}} \approx 1.95 - 2.15$ bar absolute.
  - Turbocharger thermodynamics: wastegate threshold modulation, turbine expansion ratio, compressor efficiency island ($>72\%$), charge air cooling delta ($T_{\text{manifold}} \le T_{\text{ambient}} + 15^\circ\text{C}$).
  - Knock limit mitigation: closed-loop ignition timing retard based on intake air temperature (IAT) and cylinder ionization sensors.

---

## 2. Kinematics, Dynamics & Cybernetics

### Chassis Mass Distribution & Kinematics
- **Vehicle Platform Matrix:** Optimized curb mass: 1,241 kg (Volkswagen Golf Variant Facelift matrix).
- **Center of Gravity & Dynamic Load Transfer:**
  - Static distribution: ~61% front / 39% rear.
  - Dynamic front axle normal force under longitudinal acceleration:
    $$F_{z,\text{front}} = F_{z,\text{stat}} - m \cdot a_x \cdot \frac{h_{\text{cg}}}{L_{\text{wheelbase}}}$$
  - Dynamic load under braking: high front normal force requiring calibrated brake bias (~68% front hydraulic split).

### Tire Friction Mechanics & Apex Kinematics
- **Tire Package:** 225/45 R17 performance compounds mounted on 17" alloy wheels (Dijon geometry).
- **Friction Ellipse Constraint:**
  $$\left(\frac{F_x}{F_{x,\max}}\right)^2 + \left(\frac{F_y}{F_{y,\max}}\right)^2 \le (\mu F_z)^2$$
- **Pacejka Magic Formula:** Lateral grip force $F_y$ computed from slip angle $\alpha$, peak friction coefficient $\mu \approx 1.05 - 1.15$ on dry asphalt.
- **Traction & Drivetrain:** FWD with 6-speed manual transmission, dual-mass flywheel rotational inertia ($I \approx 0.11\text{ kg}\cdot\text{m}^2$), organic clutch friction surface rated for 320 Nm clamp capacity.

### Active Cybernetics & Driver Assist Systems
- **Adaptive Cruise Control (ACC):** Radar sensor kinematics tracking leading vehicle velocity delta $\Delta v$ and range $d$, computing target throttle/brake demand:
  $$a_{\text{target}} = k_p (d - d_{\text{safe}}) + k_d \Delta v, \quad d_{\text{safe}} = v \cdot t_{\text{gap}} + d_0$$
- **Front Assist with City Emergency Braking:** Autonomous proximity collision threshold checking; triggers audio-visual warning at Time-to-Collision (TTC) $< 1.8\text{ s}$, pre-fills brake hydraulics at TTC $< 1.2\text{ s}$, and executes autonomous maximum deceleration at TTC $< 0.8\text{ s}$.

---

## 3. BeamNG JBeam Physics Implementation

### Structural Node-Beam Networks
- **Nodes Schema:**
  ```json
  "nodes": [
    ["id", "posX", "posY", "posZ"],
    {"nodeWeight": 4.8},
    {"group": "chassis_structure"},
    ["chassis_1l",  0.72, 1.35, 0.35],
    ["chassis_1r", -0.72, 1.35, 0.35]
  ]
  ```
- **Beams Schema & Material Properties:**
  ```json
  "beams": [
    ["id1:", "id2:"],
    {"beamPrecompression": 1.0, "beamType": "|NORMAL", "beamLongBound": 1.0, "beamShortBound": 1.0},
    {"beamSpring": 4501000, "beamDamp": 350},
    {"beamDeform": 38000, "beamStrength": "FLT_MAX"},
    ["chassis_1l", "chassis_1r"]
  ]
  ```
  - `beamSpring`: High elastic stiffness resisting deformation under suspension load.
  - `beamDamp`: Damps high-frequency oscillations and harmonic vibrations.
  - `beamDeform`: Plastic yield point (defines structural crumple zones).
  - `beamStrength`: Ultimate tensile fracture limit.

### Powertrain & Thermodynamics JBeam Configuration
- **EA211 Engine Node:**
  ```json
  "mainEngine": {
    "torque": [
      ["rpm", "torque"],
      [0, 0],
      [800, 140],
      [1500, 250],
      [2000, 270],
      [3500, 270],
      [4500, 255],
      [5500, 205],
      [6500, 160]
    ],
    "idleRPM": 780,
    "maxRPM": 6500,
    "revLimiterRPM": 6400,
    "inertia": 0.10,
    "burnEfficiency": [
      [0.0, 0.20],
      [0.2, 0.28],
      [0.5, 0.35],
      [1.0, 0.33]
    ],
    "coolantVolume": 6.5,
    "radiatorArea": 0.38,
    "radiatorEffectiveness": 16000,
    "thermostatTemperature": 87,
    "oilVolume": 4.0,
    "engineBlockMaterial": "aluminum"
  }
  ```
- **Turbocharger Device:**
  ```json
  "turbocharger": {
    "wastegateStart": 13.5,
    "wastegateLimit": 16.0,
    "maxExhaustPower": 14000,
    "backpressureAudio": true,
    "pressureRatePSI": 45,
    "friction": 1.25,
    "inertia": 0.0025,
    "damageThresholdTemperature": 680
  }
  ```

---

## 4. Vehicle Lua Architecture & 2000 Hz Subsystems

### Separation of Concerns
1. **Vehicle Lua (VL):** Runs inside the 2000 Hz deterministic physics simulation loop.
   - Powertrain device hierarchy: `powertrain.getDevice("mainEngine")`.
   - Electrics bus read/write: `electrics.values.rpm`, `electrics.values.turboBoost`, `electrics.values.throttle`.
   - Real-time thermal status: `v.data.engine.coolantTemperature`, `v.data.engine.oilTemperature`.
2. **Game Engine Lua (GE):** Runs at rendering frame-rate on the main thread.
   - UI gauges, scenario management, level entity triggers, input event mapping.
3. **Cross-Context IPC:**
   - Vehicle to Engine: `obj:queueGameEngineLua("uiEventCallback('engineOverheat')")`
   - Engine to Vehicle: `be:queueObjectLua(vehId, "controller.getController('acc'):setTargetSpeed(130)")`

---

## 5. Conflict Resolution & Diagnostics Runbook

### Namespace Isolation Rules
- **Part Names:** Always namespace part IDs (`golf75_ea211_stage1_engine`) to prevent cross-mod duplication crashes (`parts names are duplicate: X`).
- **Slot Types:** Never use generic slot definitions if the part requires specific node geometry.

### Input Action Deduplication
- Inspect `input_actions.json` across loaded mods.
- If duplicate actions are detected (`Detected duplication of action: X`), remove redundant bindings or scope with unique action prefixes (`modname_action`).

### Automated Diagnostics Protocol
- Real-time scan of `beamng.log`:
  - `|E|`: Missing powertrain device links, syntax errors in JBeam tables, duplicate part identifiers.
  - `|W|`: Unmapped flexbody nodes, DAE mesh transform issues, missing sounds.
- Verify vehicle dyno curve, thermal equilibrium at full load, and structural integrity under 30 G barrier impacts.
