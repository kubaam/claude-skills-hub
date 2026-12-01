// TEMPLATE light story: [start seconds, 'day' | 'golden' | 'workshop'] and an optional practical-lit interior.
import type {Tod} from '../../engine/look/look';
export const TOD: [number, Tod][] = [[0, 'day']];
export const INTERIOR = {shots: [] as string[], centre: [0, 0] as [number, number], pool: [0, 0, 0] as [number, number, number],
  lamp: [0, 2.3, 0] as [number, number, number], lampPt: [0, 2.25, 0] as [number, number, number], cool: [0, 2.2, 0] as [number, number, number], warm: [0, 2.7, 0] as [number, number, number]};
/** night mood 0..1 (0 = none) */
export const MOOD = (_f: number) => 0;
/** PREMIUM post look per time span: [start seconds, 'day' | 'golden' | 'night' | 'storm' | 'interior' | 'dawn'].
 * Change looks on cuts or time jumps (with a FLASH), never mid-take. */
export const POST: readonly (readonly [number, import('../../engine/look/premium').PostLook])[] = [[0, 'day']];
/** optional global tweak merged over every look, e.g. {grade: {saturation: 1.2}}; null = none */
export const POST_TWEAK: import('../../engine/post/PostFX').DeepPartial<import('../../engine/post/PostFX').PostSettings> | null = null;
/** captions: 'rc' (white + black stroke, 70 % height, default) | 'pop' | 'clean' (plain subtitle) | 'off' */
export const CAPTIONS: import('../../engine/render/Video').CaptionStyle = 'rc';
