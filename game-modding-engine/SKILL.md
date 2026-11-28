---
name: game-modding-engine
description: "Use for any BeamNG.drive work (the one BeamNG skill): JBeam node-beam structure, powertrain and engine thermodynamics (EA211, turbo, torque curves), GE/vehicle Lua, DAE meshes, physics tuning, log diagnostics."
---

# Game Modding Engine: BeamNG Runtime Architecture & Powertrain Physics

Powertrain thermodynamics, turbo/torque-curve calibration and the thermo→JBeam→Lua→dedupe→diagnostics playbook: open `modules/kinetic-modding/SKILL.md`.

BeamNG.drive vehicle physics simulation, JBeam structural mechanics, thermodynamic engine calibration, Lua runtime VM extensions.

## Architecture

**Dual-VM Execution:**
- Game Engine (GE) Lua: Main/UI thread; scene graph, level, camera, audio, ImGui; lifecycle: onExtensionLoaded, onPreRender, onUpdate (variable Hz)
- Vehicle (VL) Lua: Physics worker thread; 2000 Hz sub-step; powertrain, electrics, controllers; lifecycle: init, reset, update (2000 Hz), updateGFX (graphics frame)
- Cross-VM IPC: obj:queueGameEngineLua(script) from VL→GE; be:queueObjectLua(objId, script) from GE→VL

**EA211 1.4 TSI Thermodynamics (Stage 1 Remap):**
- 1395 cc, bore 74.5mm, stroke 80.0mm, ε = 10.5:1
- Stage 1: 116 kW (158 hp) @ 5200-5800 RPM, 250-270 Nm @ 1750-3800 RPM
- MAP: 2.35-2.45 bar absolute (1.35-1.45 bar boost relative)
- Integrated cylinder head exhaust cooling; liquid-cooled charge air cooler (ηic = 0.85)
- Adiabatic: P2 = P1(1/ε)^γ, T2 = T1(1/ε)^(γ-1), γ ≈ 1.35 for combusted gas

**MQ200/MQ250 6-Speed Manual:**
- Ratios: 1st 3.615, 2nd 1.947, 3rd 1.281, 4th 0.973, 5th 0.778, 6th 0.646, R 3.182
- Final drive: 3.933
- Open differential, FWD, XDS braking torque vectoring
- Curb weight: 1241 kg (Golf Variant 7.5); 225/45 R17 tires on Dijon 17" alloy

**JBeam Node-Beam Physics:**
- Nodes: id, posX, posY, posZ, nodeWeight (kg), nodeMaterial, frictionCoef, collision, selfCollision
- Beams: id1, id2, beamSpring (N/m), beamDamp (N·s/m), beamDeform (N plastic yield), beamBreak (N rupture)
- Forces: F_spring = -k(L - L0), F_damp = -c(Δv·û)û
- Plastic deformation: ΔL0 = sign(F) × (|F| - F_deform) / (k × 10)
- Rupture: beam removed when |F| > F_break

**Powertrain JBeam:**
- combustionEngine: torque curves (rpm, torque), idleRPM, maxRPM, revLimiterRPM, inertia, friction, burnEfficiency curves, energyStorage, requiredEnergyType
- Thermodynamics: engineBlockMaterial, cylinderWallThickness, coolantVolume, radiatorArea, radiatorEffectiveness, coolantThermostatOpeningTemp, oilVolume
- Turbocharger: targetBoost, wastegateStart, wastegateLimit, maxBoost, pressureRate, friction, inertia, damageThresholdRPM, pressurePSI curves
- frictionClutch: clutchMass, clutchDiameter, clutchFriction, torqueLimit, engagementTravel
- manualGearbox: gearRatios array, parkLockTorque, friction, dynamicFriction, torqueLossCoef
- Differential: type, finalDrive, friction, dynamicFriction

**Vehicle Lua Lifecycle:**
- init(): powertrain = v.data.powertrain; initialize state
- reset(): clear accumulators, reset timers
- update(dtSim): 2000 Hz physics tick; electrics.values.rpm, .turboBoost, .watertemp, .wheelspeed
- updateGFX(dtReal): graphics frame hook; sample telemetry, dispatch to GE via obj:queueGameEngineLua
- Event hooks: onBeamBroken(beamId, energy), onNodeCollision(nodeId, surfaceId, normalX, normalY, normalZ, force), onCouplerAttached

**Diagnostics (beamng.log):**
- Duplicate JBeam parts: "parts names are duplicate: X in folders: {…}"
- Duplicate input actions: "Detected duplication of action: X"
- Missing DAE meshes: "Failed to load Collada shape" / "Unable to load DAE"
- Lua exceptions: level=E, source contains "lua"
- Parser: ^(\d+\.\d+)\|([A-Z])\|([^|]+)\|(.*)$
- Conflicts: namespace part IDs (modname_partname), unique input action prefixes

**Namespace Rules:**
- Always prefix part IDs: modname_partid
- Unique slot types for specific node geometry
- Scope input actions: modname_action
- File paths in log: absolute, never relative

**Domain Rules:**
- `12-game-modding-and-runtime-engines.md`
