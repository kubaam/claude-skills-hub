// PREMIUM look layer (ULTRA-HYBRID): per-time-of-day post looks on top of the basic toon materials.
// Ink outlines (depth + normal edges), depth of field, bloom, colour grade, vignette and paper grain come from the
// post pipeline in engine/post (MIT, from inkbeat-shorts). Character cards keep their own drawn outline: the pipeline
// renders them as alpha-tested depth masks, so DOF respects their distance and only their silhouette gets ink.
import {postLooks, withPost, type PostSettings, type DeepPartial} from '../post/PostFX';

export type PostLook = 'day' | 'golden' | 'night' | 'storm' | 'interior' | 'dawn';
export const POST_LOOK_NAMES: readonly PostLook[] = ['day', 'golden', 'night', 'storm', 'interior', 'dawn'];

/** Tuned for this kit: thinner world ink than the 3D-character template (the cards already carry a 3-4 px outline),
 * no distance wobble on the hard-edged 1930s architecture, slightly less saturation (the kit's palette is already rich). */
// Only line and grain settings are kit-wide; grade and vignette stay per look.
const KIT: DeepPartial<PostSettings> = {
  outline: {widthPx: 3.2, depthThreshold: 0.045, normalThreshold: 0.3, strength: 0.9, wobble: 0.25, jumpEdges: 0.6, minPx: 1.5},
  // inkbeat's own measured rule: grain reads as cheap on Shorts. Off by default; add it per story via POST_TWEAK.
  grain: 0,
};
const kit = (base: PostSettings): PostSettings => withPost(KIT, base);

export const POST_LOOKS: Record<PostLook, PostSettings> = {
  // day: cleaner blacks and whiter faces than the template's plum day (the kit's RC-style faces must read pure white)
  day: kit(withPost({grade: {saturation: 1.16, contrast: 1.14, lift: '#0a070e', gain: '#fffdf8'},
    vignette: {amount: 0.22, softness: 0.85, color: '#3a2a40'}}, postLooks.day)),
  golden: kit(withPost({
    bloom: {threshold: 0.92, strength: 1.35, radiusPx: 120, tint: '#ffd2a0'},
    grade: {exposure: 0.06, contrast: 1.16, saturation: 1.18, lift: '#160c12', gamma: '#848080', gain: '#fff0dc',
      shadowTint: '#6a3a7e', highlightTint: '#ffbe78', splitAmount: 0.16},
    vignette: {amount: 0.34, softness: 0.82, color: '#4a2a3a'},
  })),
  night: kit(postLooks.night),
  storm: kit(postLooks.storm),
  interior: kit(postLooks.interior),
  dawn: kit(postLooks.dawn),
};

/** Story timeline of looks: [start seconds, look]. Sorted ascending; the first entry should start at 0. */
export type LookTrack = readonly (readonly [number, PostLook])[];

const isLook = (x: unknown): x is PostLook => typeof x === 'string' && (POST_LOOK_NAMES as readonly string[]).includes(x);

/** Validates a story's look track once at module load; throws with a precise message on bad data. */
export function checkLookTrack(track: LookTrack): LookTrack {
  if (!Array.isArray(track) || track.length === 0) throw new Error('POST look track must be a non-empty array of [seconds, look]');
  let prev = -Infinity;
  track.forEach(([t, l], i) => {
    if (!Number.isFinite(t) || t < 0) throw new Error(`POST[${i}]: start ${t} must be a finite number >= 0`);
    if (t < prev) throw new Error(`POST[${i}]: starts must be ascending (${t} < ${prev})`);
    if (!isLook(l)) throw new Error(`POST[${i}]: unknown look "${String(l)}" (use ${POST_LOOK_NAMES.join(', ')})`);
    prev = t;
  });
  return track;
}

export const lookAt = (track: LookTrack, t: number): PostLook => {
  let cur: PostLook = track[0][1];
  for (const [s, l] of track) { if (s <= t) cur = l; else break; }
  return cur;
};

/** Shot-size blur at infinity (camera.ts DOF table, 3..30) -> max DOF blur in px at 1080 wide.
 * 0.12 maps ECU 30 -> 3.6 px, MCU 22 -> 2.6, MS 17 -> 2.0, FS 12 -> 1.4, WS 7 -> 0.8, EWS 3 -> 0.4
 * (inkbeat's measured band: wides 0.6, mediums 1.4, close-ups 2.4, macro 3.0). */
export const DOF_PX_PER_CINF = 0.12;
export const MAX_DOF_PX = 4;

/** Final per-frame settings: the look, focused on the camera's subject. All px values stay authored at 1080 wide;
 * the pipeline scales them to the real output width (so the 540 px preview and the 1080 px master match). */
export function postFor(look: PostLook, focusDist: number, cInf: number, override?: DeepPartial<PostSettings>): PostSettings {
  if (!Number.isFinite(focusDist) || !Number.isFinite(cInf)) throw new Error(`postFor: focus ${focusDist} / cInf ${cInf} must be finite`);
  const P = override ? withPost(override, POST_LOOKS[look]) : POST_LOOKS[look];
  const fd = Math.max(0.3, focusDist), blur = Math.min(MAX_DOF_PX, Math.max(0, cInf) * DOF_PX_PER_CINF);
  return {...P, dof: {enabled: blur > 0.05, focusDistance: fd, focusRange: fd * 2.2, maxBlurPx: blur}};
}
