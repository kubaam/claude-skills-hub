// Render composition: light rig + set + characters + captions, then the PREMIUM post chain
// (ink outlines, depth of field, bloom, colour grade, vignette, grain; engine/post + engine/look/premium.ts).
// The look per time span comes from the story's look.ts (POST, POST_TWEAK). Props {premium: false} renders the basic look.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, Audio, staticFile} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {LOOK_LIGHT, LOOK_SKY} from '../look/look';
import {TOTAL, warp} from '../core/clock';
import {stage, velocities} from '../core/staging';
import {camAt, applyCam, flashAt, Cam} from '../camera/camera';
import {Character} from '../chars/rig';
import {WORDS, CAPS} from '@story/timeline';
import {AUDIO, SetBefore, SetAfter, useSetData} from '@story/set';
import {POST, POST_TWEAK, CAPTIONS} from '@story/look';
import {PostFX} from '../post/PostFX';
import {checkLookTrack, lookAt, postFor} from '../look/premium';
export {TOTAL};
const TRACK = checkLookTrack(POST);

const Rig: React.FC<{c: Cam}> = ({c}) => { const {camera} = useThree(); camera.layers.enableAll(); applyCam(camera as THREE.PerspectiveCamera, c); return null; };   // characters live on a separate layer (NOINK)

/** one warm key sun (casts shadows) + cool sky fill + a little ambient — see references/07_BASIC_LIGHT.md */
const Lights: React.FC<{at: THREE.Vector3}> = ({at}) => {
  const L = LOOK_LIGHT, target = React.useMemo(() => new THREE.Object3D(), []);
  target.position.set(at.x, 0, at.z);
  return (<>
    <primitive object={target} />
    <ambientLight intensity={L.ambI} color={L.amb} />
    <hemisphereLight args={[L.skyFill, L.groundFill, L.hemiI]} />
    <directionalLight position={[at.x + L.sunOff[0], L.sunOff[1], at.z + L.sunOff[2]]} target={target} intensity={L.sunI} color={L.sun} castShadow
      shadow-mapSize={[2048, 2048]} shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} shadow-bias={-0.0004} />
  </>);
};

/** captions, word-synced 1-3 word groups (CAPS from the timeline). Styles (story look.ts CAPTIONS):
 *  'rc'    : white heavy + thick black stroke, centred at 70 % height, hard swaps (story-short channels; default)
 *  'pop'   : same type, each group pops in (4-frame overshoot scale) for higher-energy cuts
 *  'clean' : plain one-colour subtitle at 82 %, no stroke, soft shadow (stick-figure / documentary routes)
 *  'off'   : none (cartoon-short-kit default: diegetic text only) */
export type CaptionStyle = 'rc' | 'pop' | 'clean' | 'off';
const CAPTION_STYLES: readonly CaptionStyle[] = ['rc', 'pop', 'clean', 'off'];
if (!CAPTION_STYLES.includes(CAPTIONS)) throw new Error(`look.ts CAPTIONS must be one of ${CAPTION_STYLES.join(', ')}, got "${String(CAPTIONS)}"`);
const Caption: React.FC<{f: number; width: number; height: number; style: CaptionStyle}> = ({f, width, height, style}) => {
  if (style === 'off') return null;
  const t = f / 30; let ci = -1;
  for (let i = 0; i < CAPS.length; i++) if (WORDS[CAPS[i][0]][1] <= t) ci = i;
  if (ci < 0) return null;
  const [a, b] = CAPS[ci], end = WORDS[b][2] + 0.6, next = CAPS[ci + 1] ? WORDS[CAPS[ci + 1][0]][1] : 1e9;
  if (t > Math.min(end, next)) return null;
  const words = WORDS.slice(a, b + 1).map((w) => w[0]).join(' '), k = width / 1080;
  if (style === 'clean') {
    return <div style={{position: 'absolute', left: 0, right: 0, top: height * 0.82, transform: 'translateY(-50%)', textAlign: 'center',
      fontFamily: '"Arial", "Helvetica Neue", sans-serif', fontWeight: 600, fontSize: 52 * k, color: '#fff', padding: `0 ${70 * k}px`,
      textShadow: `0 ${3 * k}px ${10 * k}px rgba(0,0,0,.65)`}}>{words}</div>;
  }
  // pop: frames since this group started -> 0.82 -> 1.08 -> 1.0 over 4 frames (eased overshoot)
  const d = (t - WORDS[a][1]) * 30, pop = style === 'pop' ? (d >= 4 ? 1 : d < 2 ? 0.82 + 0.13 * d : 1.08 - 0.04 * (d - 2)) : 1;
  return <div style={{position: 'absolute', left: 0, right: 0, top: height * 0.7, transform: `translateY(-50%) scale(${pop})`, textAlign: 'center',
    fontFamily: 'Impact, "Arial Black", sans-serif', fontSize: 74 * k, color: '#fff', WebkitTextStroke: `${11 * k}px #000`, paintOrder: 'stroke fill',
    padding: `0 ${50 * k}px`}}>{words.toLowerCase()}</div>;
};

/** premium=false renders the basic toon look without the post chain (fast drafts, A/B against the premium look) */
export type VideoProps = {premium?: boolean};
export const Video: React.FC<VideoProps> = ({premium = true}) => {
  const fr = useCurrentFrame(), {width, height} = useVideoConfig(), rt = fr / 30, f = warp(rt) * 30;
  const d = useSetData(), st = stage(f), cc = camAt(rt), cam = cc.p, vel = velocities(f, st), fl = flashAt(rt);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      {AUDIO.voice && <Audio src={staticFile(AUDIO.voice)} />}
      {AUDIO.bed && <Audio src={staticFile(AUDIO.bed)} />}
      <ThreeCanvas width={width} height={height} shadows camera={{fov: 38, near: 0.05, far: 450}}>
        <color attach="background" args={[LOOK_SKY.day.cap]} />
        <Rig c={cc} />
        <Lights at={cc.anchor} />
        <SetBefore d={d} f={f} st={st} cam={cam} vel={vel} tod="day" />
        {st.people.map((p, i) => <Character key={i} c={p} f={f} cam={cam} vel={vel[i]} />)}
        <SetAfter d={d} f={f} st={st} cam={cam} vel={vel} tod="day" />
        {premium && <PostFX settings={postFor(lookAt(TRACK, rt), cc.focus, cc.cInf, POST_TWEAK ?? undefined)} />}
      </ThreeCanvas>
      {fl > 0 && <AbsoluteFill style={{backgroundColor: '#fff', opacity: fl}} />}
      <Caption f={fr} width={width} height={height} style={CAPTIONS} />
    </AbsoluteFill>
  );
};
