// Danger series (D1-D5) shared kit: the new camera language and the overlays.
// Camera study 2026-11-22 (HeyHistorically "60s before NUKE", Nolas "Stone Wall" / "Boiling Water"):
//   frame 0 = extreme face close-up or the danger already happening; shots 1.5-3 s; every shot moves
//   (pull-out reveal, push-in, lateral truck, crane); over-the-shoulder foregrounds; POV inserts;
//   punch-in jump cuts on key words; whip pans with motion blur between places; impact shakes.
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame } from "remotion";
import { Key, Shot, V3, camOf } from "../lf2/engine";
import { LightName } from "../bridge/lights";
import { FACE, PAL } from "../longform/overlays";

export type P = { pos: V3; look: V3; fov?: number; roll?: number };
export type MoveOpts = {
  light?: LightName; arg?: number;
  /** jump cuts inside the shot: [absolute frame, zoom factor] (0.7 = 30 % tighter) */
  punch?: [number, number][];
  /** whip pan out of this shot in its last frames (+1 right / -1 left) */
  whipOut?: 1 | -1;
  /** whip pan into this shot from the side */
  whipIn?: 1 | -1;
  /** impact shakes (absolute frames, strength ~1) */
  kicks?: number[]; shake?: number;
  /** continuous handheld tension: small kicks every n frames over the shot */
  tremble?: number;
  dof?: number;
};
const add3 = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const right = (p: P): V3 => { const d = [p.look[0] - p.pos[0], p.look[2] - p.pos[2]]; const L = Math.hypot(d[0], d[1]) || 1; return [-d[1] / L, 0, d[0] / L]; };
const dist = (p: P) => Math.hypot(p.look[0] - p.pos[0], p.look[1] - p.pos[1], p.look[2] - p.pos[2]);

/** A shot that glides from A to B over its whole length (B omitted = slow creep in), with punch-ins, whips and shakes. */
export const move = (set: string, tag: string, a: number, b: number, A: P, B: P | null, o: MoveOpts = {}): Shot => {
  const keys: Key[] = [];
  const WH = 6;
  const s0 = o.whipIn ? a + WH : a;
  if (o.whipIn) keys.push({ f: a, pos: A.pos, look: add3(A.look, right(A), o.whipIn * dist(A) * 1.2), fov: A.fov ?? 44, roll: (A.roll ?? 0) + o.whipIn * 0.06, rate: 0 });
  keys.push(o.whipIn ? { f: a, dur: WH, pos: A.pos, look: A.look, fov: A.fov ?? 44, roll: A.roll ?? 0, rate: 0 } : { f: a, pos: A.pos, look: A.look, fov: A.fov ?? 44, roll: A.roll ?? 0, rate: B ? 0 : 0.0035 });
  const end = o.whipOut ? b - WH : b;
  if (B) keys.push({ f: s0, dur: Math.max(8, end - s0), pos: B.pos, look: B.look, fov: B.fov ?? A.fov ?? 44, roll: B.roll ?? A.roll ?? 0, rate: 0 });
  const shot: Shot = { set, tag, arg: o.arg, light: o.light ?? "golden", a, b, keys, dof: o.dof };
  // punch-ins: cut to the current framing but tighter, then keep drifting towards a tighter B
  for (const [pf, z] of (o.punch ?? []).sort((x, y) => x[0] - y[0])) {
    const c = camOf({ ...shot, kicks: [] }, pf);
    keys.push({ f: pf, cut: true, pos: c.pos, look: c.look, fov: c.fov * z, roll: c.roll, rate: 0.004 });
    if (B && pf < end - 10) keys.push({ f: pf, dur: Math.max(8, end - pf), pos: B.pos, look: B.look, fov: (B.fov ?? A.fov ?? 44) * z, roll: B.roll ?? 0, rate: 0 });
  }
  if (o.whipOut) { const c = camOf({ ...shot, kicks: [] }, end); keys.push({ f: end, dur: WH, pos: c.pos, look: add3(c.look, right(c), o.whipOut * dist(c) * 1.2), fov: c.fov, roll: c.roll + o.whipOut * 0.06, rate: 0 }); }
  const kicks: [number, number][] = (o.kicks ?? []).map((k) => [k, o.shake ?? 1.2]);
  if (o.tremble) for (let f = a + 3; f < b - 3; f += o.tremble) kicks.push([f, 0.22]);
  shot.kicks = kicks;
  return shot;
};

/** horizontal motion blur strength for whip pans (frames where a whip happens) */
export const whipBlur = (f: number, whips: number[]) => {
  let k = 0; for (const w of whips) k = Math.max(k, 1 - Math.abs(f - w) / 6);
  return k;
};
export const HBlur: React.FC<{ k: number; children: React.ReactNode }> = ({ k, children }) => (
  <AbsoluteFill>
    <svg width={0} height={0} style={{ position: "absolute" }}><filter id="dangerHB" x="-10%" y="0" width="120%" height="100%"><feGaussianBlur stdDeviation={`${(k * 60).toFixed(1)} 0`} /></filter></svg>
    <AbsoluteFill style={k > 0.02 ? { filter: "url(#dangerHB)" } : {}}>{children}</AbsoluteFill>
  </AbsoluteFill>
);

export const Flash: React.FC<{ at: number[]; col?: string }> = ({ at, col = "#fff" }) => {
  const f = useCurrentFrame(); let a = 0; for (const x of at) if (f >= x && f < x + 5) a = Math.max(a, [0.85, 0.6, 0.35, 0.15, 0.05][f - x]);
  return a ? <AbsoluteFill style={{ background: col, opacity: a }} /> : null;
};
/** danger vignette: darker edges, pulses on beats */
export const Vignette: React.FC<{ k?: number }> = ({ k = 0.45 }) => <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 42%, rgba(0,0,0,0) 48%, rgba(10,0,0,${k}) 100%)` }} />;

const stroke = (w: number, c = PAL.ink): React.CSSProperties => ({ WebkitTextStroke: `${w}px ${c}`, paintOrder: "stroke fill" });
/** hook title over the big face: smaller top lines, one huge highlighted line, slam-in */
export const HookTitle: React.FC<{ lines: string[]; hl: number }> = ({ lines, hl }) => {
  const f = useCurrentFrame();
  return (
    <>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,0,0,0.7) 0%, rgba(5,0,0,0) 30%)" }} />
      {lines.map((l, i) => { const k = interpolate(f - i * 4, [0, 4, 8], [1.35, 0.95, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }); if (f - i * 4 < 0) return null;
        const big = i === hl;
        return <div key={i} style={{ position: "absolute", left: 0, right: 0, top: 70 + i * 120 + (i > hl ? 40 : 0), textAlign: "center", fontFamily: FACE, fontSize: big ? 128 : 92, lineHeight: 1, color: big ? "#ff3b2f" : "#fff", transform: `scale(${k}) rotate(${big ? -3 : 0}deg)`, ...stroke(big ? 22 : 15, "#000") }}>{l}</div>; })}
    </>
  );
};
/** a punch-in text slam (big number / rule), dark backing so it reads over any shot */
export const Slam: React.FC<{ top: string; big: string; col?: string; y?: number }> = ({ top, big, col = "#ffd23a", y = 520 }) => {
  const f = useCurrentFrame(); const k = spring({ frame: f, fps: 30, config: { damping: 9, mass: 0.5 } });
  const sh = f < 8 ? (f % 2 ? -1 : 1) * (8 - f) * 1.5 : 0;
  return (
    <AbsoluteFill style={{ transform: `translate(${sh}px, 0)` }}>
      <AbsoluteFill style={{ background: `rgba(10,4,4,${0.42 * Math.min(1, f / 4)})` }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: y, textAlign: "center", fontFamily: FACE, fontSize: 84, color: "#fff", transform: `scale(${k})`, ...stroke(13, "#000") }}>{top}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: y + 110, textAlign: "center", fontFamily: FACE, fontSize: Math.min(210, 980 / (big.length * 0.74)), lineHeight: 1, whiteSpace: "nowrap", color: col, transform: `scale(${interpolate(f, [0, 5, 9], [2.6, 0.92, 1], { extrapolateRight: "clamp" })}) rotate(-4deg)`, ...stroke(24, "#000") }}>{big}</div>
    </AbsoluteFill>
  );
};
export const Tag: React.FC<{ s: string; at?: number }> = ({ s, at = 0 }) => {
  const f = useCurrentFrame() - at; if (f < 0) return null; const k = interpolate(f, [0, 6], [0, 1], { extrapolateRight: "clamp" });
  return <div style={{ position: "absolute", left: 60, top: 300, transform: `rotate(-3deg) scale(${k})`, transformOrigin: "left center", background: "#111", color: "#ffd23a", fontFamily: FACE, fontSize: 56, padding: "12px 26px", borderRadius: 10, border: "6px solid #ffd23a" }}>{s}</div>;
};
/** end choice: two pills that pulse alternately */
export const Choice: React.FC<{ a: string; b: string }> = ({ a, b }) => {
  const f = useCurrentFrame(); const k = spring({ frame: f, fps: 30, config: { damping: 10 } });
  const pill = (s: string, col: string, i: number) => { const p = 1 + 0.06 * Math.max(0, Math.sin((f / 30) * Math.PI * 2 + i * Math.PI)); return (
    <div style={{ transform: `scale(${k * p}) rotate(${i ? 3 : -3}deg)`, background: col, color: "#fff", fontFamily: FACE, fontSize: 70, padding: "18px 30px", borderRadius: 36, border: "8px solid #000", ...stroke(6, "#000") }}>{s}</div>); };
  return <div style={{ position: "absolute", left: 0, right: 0, top: 300, display: "flex", justifyContent: "center", alignItems: "center", gap: 24 }}>{pill(a, "#d6352e", 0)}<div style={{ fontFamily: FACE, fontSize: 54, color: "#fff", ...stroke(9, "#000") }}>OR</div>{pill(b, "#2f4f9a", 1)}</div>;
};
/** overlays (beards, sweat, props) are drawn for a standing pose; a seated adult's head sits (1.4 - 0.2) head-heights lower */
export const sitOv = (fn: (p: import("../bridge/toon").Pen) => void) => (p: import("../bridge/toon").Pen) => { const g = p.g; g.save(); g.translate(0, 267); fn(p); g.restore(); };
