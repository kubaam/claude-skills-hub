---
name: kinetic-modding
description: "Use for vehicle powertrain thermodynamics (EA211, turbo, torque curves) and BeamNG JBeam physics tuning/diagnostics."
---

# kinetic-modding: Automotive Thermodynamics & BeamNG Physics Simulation

High-fidelity automotive powertrain physics, thermodynamic gas modeling, BeamNG.drive simulation engineering. Combines first-principles thermodynamics with deterministic JBeam node-beam finite element modeling and real-time vehicle Lua subsystems.

This is a thin wrapper around `game-modding-engine`. For full JBeam, Lua VM, and BeamNG diagnostics, read `game-modding-engine/SKILL.md`.

## Routing

**Thermodynamics & Powertrain:**
- Refer to `game-modding-engine/SKILL.md` for EA211 1.4 TSI remap, turbo boost curves, torque maps
- Adiabatic thermodynamics: P V^γ = const, W = (P1 V1 - P2 V2)/(γ - 1), η_th = 1 - 1/r^(γ-1)
- Thermal efficiency ~30-35%; ~30% coolant, ~30% exhaust, ~5-10% friction
- Woschni convective heat transfer: Q_wall = h_c × A × (T_gas - T_wall)

**Kinematics & Dynamics:**
- Refer to `game-modding-engine/SKILL.md` for chassis mass, CG, dynamic load transfer
- Static distribution: ~61% front / 39% rear
- F_z,front = F_z,stat - m × a_x × (h_cg / L_wheelbase)
- Tire friction ellipse: (F_x/F_x,max)² + (F_y/F_y,max)² ≤ (μ F_z)²
- Pacejka Magic Formula for lateral grip; μ ≈ 1.05-1.15 dry asphalt

**BeamNG JBeam & Lua:**
- Node-beam physics, powertrain JBeam, vehicle Lua lifecycle → `game-modding-engine/SKILL.md`
- Diagnostics, log parsing, conflict resolution → `game-modding-engine/SKILL.md`

**Active Systems:**
- ACC: a_target = k_p (d - d_safe) + k_d Δv, d_safe = v × t_gap + d_0
- Front Assist: TTC < 1.8s warning, TTC < 1.2s pre-fill brakes, TTC < 0.8s autonomous max decel

**Hard Rules:**
- Always namespace part IDs: modname_partname
- Unique slot types for specific node geometry
- Scope input actions: modname_action
- beamng.log: level E for errors, regex ^(\d+\.\d+)\|([A-Z])\|([^|]+)\|(.*)$
- Verify vehicle dyno curve, thermal equilibrium at full load, structural integrity under 30 G impacts

For full details, read `game-modding-engine/SKILL.md`.
