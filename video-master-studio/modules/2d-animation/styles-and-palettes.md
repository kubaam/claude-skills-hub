# 2d-animation — Styles And Palettes

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `966` domain files across `81` repos).

## The workflow
*Source: `alexgreensh` | signal=35.8*

1. **Read the brief as numbers.** Write down:
   - the use case (launch film, explainer, loop for a site, game, ad);
   - the length in seconds, and whether it must loop;
   - 3-5 picture beats with their times (the reveal, the claim, the cut to the end card);
   - the words the person used for the feeling.
2. **Pick one style and one mood.** Styles:
   ```
   node tools/music.mjs vocab
   node tools/music.mjs vocab <style>
   ```
   For the details, see [styles/vocabularies.md](styles/vocabularies.md). The mood is a row in
   `tables.ts` (see the README's mood list). Then set the five **mood controls**, each 0..1, where
   0.5 = the calibrated palette:

   | Control | What it moves |
   |---|---|
   | `energy` | groove density, drum level, sidechain depth, dynamics |
   | `warmth` | filters darker, tape drive and wow, a little more bass |
   | `brightness` | filters and pluck brightness open, hats up |
   | `tension` | pad detune wider, string attacks shorter, lead decays shorter |
   | `space` | reverb sends, delay mix, pad release |

   Controls change the sound only. Harmonic tension is yours to write (step 4). To choose the tempo,
   mode, register and density that make a feeling read, see [theory/mood.md](theory/mood.md): tempo
   and mode are the strongest cues, and several cues pointing the same way make the mood unmistakable.
3. **Sketch the arc and the motif before any chord.** Write three things down:
   - **The tension curve.** One number 0..1 per section: it rises, dips just before the peak (a breath
     or breakdown), peaks on the picture's key frame, then releases. This becomes each section's
     `energy`, its layers and its harmony (leaning chords before home).
   - **The climax.** The bar, the highest note of the piece, and the chord under it (home, full layers).
   - **The motif.** Its rhythm (which beats it avoids, where the long note sits), its contour (one leap,
     then steps back), and how it will develop across the form: stated, sequenced, fragmented in the
     build, augmented at the climax, last word at the end ([theory/melody.md](theory/melody.md)).
4. **Compose the harmony.** Work inside the style's harmony language: its modes, chord qualities,
   tendencies and voicing rule. Decide the key and mode from the mood, not from habit.
   - Write a progression **for this brief**. Choose its length (2, 3, 4, 5, 6 or 8 bars) and its
     harmonic rhythm (one chord per bar, two per bar, or one per two bars) on purpose.
   - Voice each chord yourself. Move the voices by step and hold common tones. The bass owns the
     root.
   - Write each chord's bass line (one bar) in the style's bass idiom: held root, root and fifth,
     walking, offbeat 8ths, a syncopated 808 figure. Make the rhythm YOURS.
   - **Tension and release as a curve.** Stable (tonic), moving away (subdominant, relative,
     borrowed), leaning (dominant, suspension, pedal), home. Put home on the picture's key beat. End
     inner sections on half or deceptive cadences, and save the full close for the end
     ([theory/harmony.md](theory/harmony.md)).
   - **Spread low, close high.** No close intervals below about C3 ([theory/sound.md](theory/sound.md)).
5. **Compose the motif(s).** A motif is 2-5 notes with its own rhythm. Invent the rhythm first:
   - Which beats does it avoid?
   - Does it start on an upbeat?
   - Where is the long note?

   Then the pitches: the contour, one leap, then steps back.

   Develop the motif. Don't photocopy it:
   - **repeat**, then **vary**: change the last interval, displace it by an eighth, extend it;
   - **sequence**: the same shape a step or a third higher;
   - **call and response**: the question ends off the tonic, the answer lands on it, or another
     instrument answers;
   - **fragment** it in a build, **augment** it (slower, longer notes) at the climax;
   - put it in the bass for menace, or high and quiet at the close.

   The phrase's high point goes in its second half. A phrase is 2 or 4 bars; a period is two phrases
   (question, answer). The line must respect the style's range and density. Put chord tones on strong
   beats, and put the feeling in appoggiaturas and suspensions that resolve by step.
6. **Choose or write the groove.** Pick a family from the style's list (`bounce`, `trap`,
   `brushes`, `hand`, ...). Set `density` 0..1, `variation` 0..1 and `fill` (a fill on a section's
   last bar). The seed varies every bar, so no two pieces share a loop. You can also write the d

*(truncated for brevity)*

---


## 1. Stroke draw-on (SVG + CSS)
*Source: `playlikeboy` | signal=33.6*

```html
<svg viewBox="0 0 240 80" id="mark">
  <path class="ink" pathLength="1" fill="none" stroke="#0A84FF"
        stroke-width="7" stroke-linecap="round" stroke-linejoin="round"
        d="M12 64 L48 16 L84 64 M120 16 L120 64 M156 16 H204"/>
</svg>
<style>
  #mark .ink {
    stroke-dasharray: 1; stroke-dashoffset: 1;
    animation: draw 1.1s cubic-bezier(.65,0,.35,1) forwards;
  }
  @keyframes draw { to { stroke-dashoffset: 0; } }
  @media (prefers-reduced-motion: reduce){
    #mark .ink { animation: none; stroke-dashoffset: 0; }
  }
</style>
```

Draw-then-fill (line settles into a solid mark):

```css
#mark .ink { fill: transparent; }
@keyframes fill { to { fill: #0A84FF; stroke-width: 0; } }
#mark .ink { animation: draw 1.1s cubic-bezier(.65,0,.35,1) forwards,
                        fill .3s ease .9s forwards; }
```

GSAP equivalent with per-path stagger via DrawSVGPlugin:

```js
import gsap from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
gsap.registerPlugin(DrawSVGPlugin);
gsap.fromTo("#mark .ink",
  { drawSVG: "0%" },
  { drawSVG: "100%", duration: 1.0, ease: "power2.inOut", stagger: 0.15 });
```

---


## Neighborhood Pathways kit
*Source: `VUXXE` | signal=33.2*

<img src="../covers/neighborhood-pathways-kit-a992cf.jpg" width="480" alt="Neighborhood Pathways kit low-poly 3D kit">

61 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/neighborhood-pathways-kit-a992cf) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/above-ground-pool-95b23e"><img src="https://polyfork.dev/files/above-ground-pool-95b23e/renders/hero.png?v=1792438564" width="150" alt="Above-Ground Pool"></a><br><a href="https://polyfork.dev/asset/above-ground-pool-95b23e">Above-Ground Pool</a><br><sub><a href="https://polyfork.dev/cdn/above-ground-pool-95b23e.glb">GLB</a> · <a href="https://polyfork.dev/cdn/above-ground-pool-95b23e.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-barbecue-grill-84d4ef"><img src="https://polyfork.dev/files/backyard-barbecue-grill-84d4ef/renders/hero.png?v=1792438523" width="150" alt="Backyard Barbecue Grill"></a><br><a href="https://polyfork.dev/asset/backyard-barbecue-grill-84d4ef">Backyard Barbecue Grill</a><br><sub><a href="https://polyfork.dev/cdn/backyard-barbecue-grill-84d4ef.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-barbecue-grill-84d4ef.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-deck-module-17ae3a"><img src="https://polyfork.dev/files/backyard-deck-module-17ae3a/renders/hero.png?v=1792438575" width="150" alt="Backyard Deck Module"></a><br><a href="https://polyfork.dev/asset/backyard-deck-module-17ae3a">Backyard Deck Module</a><br><sub><a href="https://polyfork.dev/cdn/backyard-deck-module-17ae3a.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-deck-module-17ae3a.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-doghouse-50a492"><img src="https://polyfork.dev/files/backyard-doghouse-50a492/renders/hero.png?v=1792438608" width="150" alt="Backyard Doghouse"></a><br><a href="https://polyfork.dev/asset/backyard-doghouse-50a492">Backyard Doghouse</a><br><sub><a href="https://polyfork.dev/cdn/backyard-doghouse-50a492.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-doghouse-50a492.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-garden-shed-38d79f"><img src="https://polyfork.dev/files/backyard-garden-shed-38d79f/renders/hero.png?v=1792438623" width="150" alt="Backyard Garden Shed"></a><br><a href="https://polyfork.dev/asset/backyard-garden-shed-38d79f">Backyard Garden Shed</a><br><sub><a href="https://polyfork.dev/cdn/backyard-garden-shed-38d79f.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-garden-shed-38d79f.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-swing-set-38637e"><img src="https://polyfork.dev/files/backyard-swing-set-38637e/renders/hero.png?v=1792438666" width="150" alt="Backyard Swing Set"></a><br><a href="https://polyfork.dev/asset/backyard-swing-set-38637e">Backyard Swing Set</a><br><sub><a href="https://polyfork.dev/cdn/backyard-swing-set-38637e.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-swing-set-38637e.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/backyard-trampoline-2779ec"><img src="https://polyfork.dev/files/backyard-trampoline-2779ec/renders/hero.png?v=1792438675" width="150" alt="Backyard Trampoline"></a><br><a href="https://polyfork.dev/asset/backyard-trampoline-2779ec">Backyard Trampoline</a><br><sub><a href="https://polyfork.dev/cdn/backyard-trampoline-2779ec.glb">GLB</a> · <a href="https://polyfork.dev/cdn/backyard-trampoline-2779ec.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/board-privacy-fence-run-319bef"><img src="https://polyfork.dev/files/board-privacy-fence-run-319bef/renders/hero.png?v=1792438729" width="150" alt="Board Privacy Fence Run"></a><br><a href="https://polyfork.dev/asset/board-privacy-fence-run-319bef">Board Privacy Fence Run</a><br><sub><a href="https://polyfork.dev/cdn/board-privacy-fence-run-319bef.glb">GLB</a> · <a href="https://polyfork.dev/cdn/board-privacy-fence-run-319bef.mjs">module</a></sub></td>
</tr>
<tr>
<td align="c

*(truncated for brevity)*

---


## Halloween Night
*Source: `VUXXE` | signal=33.2*

<img src="../covers/halloween-night-46ade4.jpg" width="480" alt="Halloween Night low-poly 3D kit">

61 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/halloween-night-46ade4) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/apple-bobbing-tub-d1872e"><img src="https://polyfork.dev/files/apple-bobbing-tub-d1872e/renders/hero.png?v=1793118765" width="150" alt="Apple Bobbing Tub"></a><br><a href="https://polyfork.dev/asset/apple-bobbing-tub-d1872e">Apple Bobbing Tub</a><br><sub><a href="https://polyfork.dev/cdn/apple-bobbing-tub-d1872e.glb">GLB</a> · <a href="https://polyfork.dev/cdn/apple-bobbing-tub-d1872e.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/arched-cemetery-gate-bdca7c"><img src="https://polyfork.dev/files/arched-cemetery-gate-bdca7c/renders/hero.png?v=1793125270" width="150" alt="Arched Cemetery Gate"></a><br><a href="https://polyfork.dev/asset/arched-cemetery-gate-bdca7c">Arched Cemetery Gate</a><br><sub><a href="https://polyfork.dev/cdn/arched-cemetery-gate-bdca7c.glb">GLB</a> · <a href="https://polyfork.dev/cdn/arched-cemetery-gate-bdca7c.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/bare-thorn-bush-91a238"><img src="https://polyfork.dev/files/bare-thorn-bush-91a238/renders/hero.png?v=1793130094" width="150" alt="Bare Thorn Bush"></a><br><a href="https://polyfork.dev/asset/bare-thorn-bush-91a238">Bare Thorn Bush</a><br><sub><a href="https://polyfork.dev/cdn/bare-thorn-bush-91a238.glb">GLB</a> · <a href="https://polyfork.dev/cdn/bare-thorn-bush-91a238.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/arched-black-cat-407cf6"><img src="https://polyfork.dev/files/arched-black-cat-407cf6/renders/hero.png?v=1793373355" width="150" alt="Black Cat"></a><br><a href="https://polyfork.dev/asset/arched-black-cat-407cf6">Black Cat</a><br><sub><a href="https://polyfork.dev/cdn/arched-black-cat-407cf6.glb">GLB</a> · <a href="https://polyfork.dev/cdn/arched-black-cat-407cf6.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/bubbling-tripod-cauldron-124e15"><img src="https://polyfork.dev/files/bubbling-tripod-cauldron-124e15/renders/hero.png?v=1793207750" width="150" alt="Bubbling Tripod Cauldron"></a><br><a href="https://polyfork.dev/asset/bubbling-tripod-cauldron-124e15">Bubbling Tripod Cauldron</a><br><sub><a href="https://polyfork.dev/cdn/bubbling-tripod-cauldron-124e15.glb">GLB</a> · <a href="https://polyfork.dev/cdn/bubbling-tripod-cauldron-124e15.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/carved-headstone-09d9f8"><img src="https://polyfork.dev/files/carved-headstone-09d9f8/renders/hero.png?v=1793124030" width="150" alt="Carved Headstone"></a><br><a href="https://polyfork.dev/asset/carved-headstone-09d9f8">Carved Headstone</a><br><sub><a href="https://polyfork.dev/cdn/carved-headstone-09d9f8.glb">GLB</a> · <a href="https://polyfork.dev/cdn/carved-headstone-09d9f8.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cemetery-fieldstone-wall-run-ab9077"><img src="https://polyfork.dev/files/cemetery-fieldstone-wall-run-ab9077/renders/hero.png?v=1793128804" width="150" alt="Cemetery Fieldstone Wall Run"></a><br><a href="https://polyfork.dev/asset/cemetery-fieldstone-wall-run-ab9077">Cemetery Fieldstone Wall Run</a><br><sub><a href="https://polyfork.dev/cdn/cemetery-fieldstone-wall-run-ab9077.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cemetery-fieldstone-wall-run-ab9077.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cemetery-lantern-post-fed352"><img src="https://polyfork.dev/files/cemetery-lantern-post-fed352/renders/hero.png?v=1793130354" width="150" alt="Cemetery Lantern Post"></a><br><a href="https://polyfork.dev/asset/cemetery-lantern-post-fed352">Cemetery Lantern Post</a><br><sub><a href="https://polyfork.dev/cdn/cemetery-lantern-post-fed352.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cemetery-lantern-post-fed352.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="htt

*(truncated for brevity)*

---


## Spaceship Wars Kit
*Source: `VUXXE` | signal=33.2*

<img src="../covers/spaceship-wars-kit-234642.jpg" width="480" alt="Spaceship Wars Kit low-poly 3D kit">

29 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/spaceship-wars-kit-234642) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/agile-starfighter-89805f"><img src="https://polyfork.dev/files/agile-starfighter-89805f/renders/hero.png?v=1792624265" width="150" alt="Agile Starfighter"></a><br><a href="https://polyfork.dev/asset/agile-starfighter-89805f">Agile Starfighter</a><br><sub><a href="https://polyfork.dev/cdn/agile-starfighter-89805f.glb">GLB</a> · <a href="https://polyfork.dev/cdn/agile-starfighter-89805f.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/alien-raider-98249f"><img src="https://polyfork.dev/files/alien-raider-98249f/renders/hero.png?v=1792465970" width="150" alt="Alien Raider"></a><br><a href="https://polyfork.dev/asset/alien-raider-98249f">Alien Raider</a><br><sub><a href="https://polyfork.dev/cdn/alien-raider-98249f.glb">GLB</a> · <a href="https://polyfork.dev/cdn/alien-raider-98249f.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/capital-cruiser-482162"><img src="https://polyfork.dev/files/capital-cruiser-482162/renders/hero.png?v=1793064934" width="150" alt="Capital Cruiser"></a><br><a href="https://polyfork.dev/asset/capital-cruiser-482162">Capital Cruiser</a><br><sub><a href="https://polyfork.dev/cdn/capital-cruiser-482162.glb">GLB</a> · <a href="https://polyfork.dev/cdn/capital-cruiser-482162.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cargo-container-fd73bc"><img src="https://polyfork.dev/files/cargo-container-fd73bc/renders/hero.png?v=1792466030" width="150" alt="Cargo Container"></a><br><a href="https://polyfork.dev/asset/cargo-container-fd73bc">Cargo Container</a><br><sub><a href="https://polyfork.dev/cdn/cargo-container-fd73bc.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cargo-container-fd73bc.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cargo-freighter-d89fdc"><img src="https://polyfork.dev/files/cargo-freighter-d89fdc/renders/hero.png?v=1792466089" width="150" alt="Cargo Freighter"></a><br><a href="https://polyfork.dev/asset/cargo-freighter-d89fdc">Cargo Freighter</a><br><sub><a href="https://polyfork.dev/cdn/cargo-freighter-d89fdc.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cargo-freighter-d89fdc.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/comm-satellite-fdc2cd"><img src="https://polyfork.dev/files/comm-satellite-fdc2cd/renders/hero.png?v=1792466148" width="150" alt="Comm Satellite"></a><br><a href="https://polyfork.dev/asset/comm-satellite-fdc2cd">Comm Satellite</a><br><sub><a href="https://polyfork.dev/cdn/comm-satellite-fdc2cd.glb">GLB</a> · <a href="https://polyfork.dev/cdn/comm-satellite-fdc2cd.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/defense-turret-12ba8d"><img src="https://polyfork.dev/files/defense-turret-12ba8d/renders/hero.png?v=1792466159" width="150" alt="Defense Turret"></a><br><a href="https://polyfork.dev/asset/defense-turret-12ba8d">Defense Turret</a><br><sub><a href="https://polyfork.dev/cdn/defense-turret-12ba8d.glb">GLB</a> · <a href="https://polyfork.dev/cdn/defense-turret-12ba8d.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/docking-clamp-b749c6"><img src="https://polyfork.dev/files/docking-clamp-b749c6/renders/hero.png?v=1792466239" width="150" alt="Docking Clamp"></a><br><a href="https://polyfork.dev/asset/docking-clamp-b749c6">Docking Clamp</a><br><sub><a href="https://polyfork.dev/cdn/docking-clamp-b749c6.glb">GLB</a> · <a href="https://polyfork.dev/cdn/docking-clamp-b749c6.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/docking-ring-7b4286"><img src="https://polyfork.dev/files/docking-ring-7b4286/renders/hero.png?v=1792618400" width="150" alt="Docking Ring"></a><br><a href="https://polyfork.dev/asset/docking-ring-7b4286">Docking Ring</a><br><sub><a href="https://

*(truncated for brevity)*

---


## The pipeline
*Source: `alexgreensh` | signal=31.1*

```
MusicPlan + notes (you write)  ->  perform  ->  instruments (one stem per part)  ->  room  ->  master  ->  [L, R]
   plan.ts, pieces/*.ts           perform.ts    piano.ts, instruments.ts          dsp.ts     render.ts
```

1. **Plan** (`plan.ts`, `tables.ts`, `theory.ts`). A `Piece` = a `MusicPlan` + parts of notes + the
   harmony list.
   - The plan names:
     - one **style**;
     - a tempo and a meter (2/4, 3/4, 4/4, 5/4, 6/8, 7/8, 9/8, 12/8);
     - **sections**, each with a mood (or a blend `[a, b, w]`), a key and mode, the melody types,
       a dynamic level `[start, end]` 0..1, and an ending;
     - `repeatable` / `optional` / `pickup` / `variations` flags, which let it fit any length.
   - Notes are written in a bar-checked notation. A bar that doesn't add up to the meter throws:
     ```ts
     line(<start beat>, "<NOTE>:<beats> <NOTE>:<beats> | [<NOTE> <NOTE>]:<beats>@<vel> | r:<beats>", { role, bpb })
     ```
   - Roles: `melody`, `inner`, `bass`, `accomp`, `color`, `drum`.
   - Nothing generates notes. **You compose** (compose.md):
     - real harmony and voice-leading;
     - a memorable motif and phrases that ask and answer;
     - cadences.
2. **Perform** (`perform.ts`). Beats become seconds and written velocities become played ones. This
   is where "MIDI" stops. For piano:
   - voicing: the melody sits 6-10 dB over the rest;
   - a phrase arch in both dynamics and tempo;
   - the melody leads by 10-30 ms, and chords spread;
   - legato overlap on melody keys;
   - pedal changes just after each harmony change;
   - a kinematic final ritard and a breath before a sudden hush;
   - humanize from `rng(seed)`, smoothed so it correlates across a phrase.

   Parts with `opts.grid` (music box, chiptune, drive) stay mechanical on purpose.
3. **Perform the instruments.** Each part is an instrument:

   | Instrument | How it's made |
   |---|---|
   | `piano` | Modal, physics-shaped: inharmonic partials, 2-3 detuned strings with two-stage decay, velocity-dependent hammer brightness and strike comb, knock, soundboard modes, dampers, sustain pedal with sympathetic strings, stereo by pitch. See ADVISORY 4.1. |
   | `musicBox`, `bell` | The recipe's numbers |
   | `celesta`, `marimba`, `vibes` | Modal bars |
   | `harp`, `guitar` | Extended Karplus-Strong: pick position, two polarisations, a commuted body (harp fitted to CC0 recordings). `kind`: nylon (default), steel, electric (`pickup`: neck or bridge, `drive` into a clean amp) |
   | `strings` | A section of `players` (default 10, divided across chords), each with its own timing, tuning, drift, vibrato and bow noise, through measured violin, viola and cello bodies. `pizz: true` plucks |
   | `fmBell`, `ePiano` | 2-operator FM |
   | `pulse`, `triangle`, `noiseDrum` | NES-style chip voices |
   | `kick`, `snare`, `hat`, `vinyl` | Drums and texture |
   | `bass` | `kind`: finger (default, electric through an amp, `drive`), pick, upright (body, pitch settle, thump), synth (saw + sub into a 24 dB filter, glide) |
   | `warmPad`, `softPluck`, `sub` | The lo-fi electronic kit (`lofiKit.ts`): detuned-saw pad, filtered pluck with ping-pong delay, sine sub |
   | `organ` | Drawbar ranks (harmonics 1 2 3 4 6 8), chorus, tremulant |
   | `brass` | Section of `players` (default 3): harmonics that brighten with loudness, a lip scoop, breath, bell formants (`type`: trumpet, trombone or horn; `bright` < 0.75 = horn) |
   | `woodwind` | Flute (chiff, jet and breath noise, breath vibrato) or `reed: true` clarinet (odd harmonics, reed noise). Touching notes slur |
   | `choir` | Singers (`singers`, default 8) with a glottal source, jitter, shimmer and breath, through 5 formants per vowel. `vowel`: a e i o u, or a sequence (`"uoa"`) that morphs across each note |
   | `timpani` | Tuned membrane modes, a pitch settle, a mallet thump (`pitch` tunes it in a drum lane) |
   | `leadSynth` | Mono saw + square, portamento, a filter envelope, blooming vibrato |
   | `bowedSolo` | A bowed waveguide string (violin, or `cello: true`): touching notes are one bow with a finger slide, delayed vibrato, measured body |

   Eight of these play recordings of real instruments when the sound pack is installed. The table
   below is what the engine builds; [Recorded instruments](#recorded-instruments-the-optional-sound-pack)
   is what it plays instead.

   The modelled voices are approximations: cinematic and stylized, never "realistic". Every note
   varies (seeded), so repeats never clone. A

*(truncated for brevity)*

---


## Motion core
*Source: `howznguyen` | signal=26.3*

- Layout at half size, a 540x960 "web view", drawn into a 1080x1920 SVG at 2x. This keeps node density and speed
  the same as the web component on a phone.
- Nodes from the kit's own helpers: `makeNodes(nodeCount(540, 960, 1), 540, 960, seed 11)` = 58 nodes, each with a
  random direction and a speed of 6-16 px/s (half-size px), from a seeded `mulberry32`.
- One step per frame: `stepNodes(copy of previous, (1/30)·0.9, 540, 960)`: velocity times dt, soft bounce off
  the edges. Speed factor 0.9.
- States are cached in an array that grows from frame 0: `STATES[n] = step(STATES[n-1])`. Frame N is always the same
  picture, whatever order frames are rendered in.
- Links: every pair under `linkDistance(1) = 130` px (half size) is drawn; alpha `linkAlpha = (1 - d/130)²`, stroke
  the foreground `#fafafa` at `alpha·0.32·lift`, 2px. Nodes: radius 2.8, opacity `0.55·lift`.
- Mask: `radial-gradient(ellipse 70% 65% at 50% 45%, #000 35%, transparent 100%)`. The field fades out before the
  frame edges and the safe-zone UI.
- Lift: `lift = interpolate(f, [revealStart, revealStart + 60], [0.7, 1.25])`, clamped. Before the reveal the field
  runs at 70%; from the reveal on at 125%.
- Passed once as the template's `background`, so it is continuous across cuts.

---


## Materials
*Source: `buildwithhanif` | signal=25.8*

**Paper** (every frame): warm cream `#F3EEDD` + multiplied grain (`paper()`); for brush-ink looks,
fibres + faint blotches + vignette (`fibrePaper()`). In the editorial look add **diagonal light bands**
(`lightBands()`: 40°, 78 px wide every 250 px, `#EEDDB4` at 55 %, drifting 14 px/s). The bands are the
single most recognisable element of that style — never leave them out of a sky.

**Sun**: gradient `#F6C35A → #EFA43A`, then *fibre* strokes in two oranges and one pale yellow at −60°
(`sun()`), 1.5–3 px outline, 12 thin rays in `#D9A035`. A smooth disc reads as clip-art. In heat, rays go
red `#E4553A`, long and thick.

**Sky at night**: navy `#1C2458` + fine −20° hatch in `#2A3470` + dots + a few four-point stars (`nightSky()`).
A day/night band strip: day = cream with thin warm horizontal lines + small sun; night = lavender `#6E6FA8`
with dense hatch + moon (`moon()`) + dots.

**Soil cross-section** (`soil(kind)`): base brown, multiplied grain, −32° hatch at 7 px, three wavy
strata lines, then scatter: dark blotches (`day`), cream pebbles with dark outlines (`dig`), pale specks and
little outlined ovals (`night`). A horizon line 2.5–3 px and grass blades (`grass()`) on top.

**Fruit flesh**: packed juice cells (`fleshCells()`: 17 px cells, each a slightly different red, darker
outline, 40 % get a tiny highlight). Seeds: glossy teardrops with a white stroke highlight (`seed()`), one
pale unripe seed among the dark ones. **Rind**: outer dark green with vertical darker hatch, a light green
band with finer hatch, a pale pink band, then the flesh. The cut face on top: a thin parallelogram in a
lighter red with its own hatch and green rind ends. Every outline is separate: outer 4 px, bands 1.5 px.

**Chitin (insects)**: radial gradient `#A2653F → #5A301D → #26130B` from upper-left; form hatch at −60°
clipped to the lower half; segment bands (tergites) as darker arcs; a **specular streak** (white 70 %,
long thin ellipse, upper front) plus a small dot; a warm **rim light** arc along the bottom edge (bounce
light); **setae** — short hairs around the rear rim. All of these are in `rigs/ant.mjs`.

**Leaves**: never plain ellipses unless it's a cotyledon. Cotyledons: ellipse + midrib + 3 pairs of side
veins + hatch (`sprout()`). True leaves of cucurbits (melon, squash): five deep pointed lobes with
serrated edges, pale veins radiating from the petiole (`melonLeaf()`). Hatch at 40°. Outline 2.6 px.

**Vines and stems**: dark outline stroke, body stroke `#4E9E47`, a thin pale highlight offset up-left, and
tiny hairs every few samples (`vine()`). Tendrils end in a small closed curl-loop, never a plain spiral
(`tendril()`).

**Water**: drops are a teardrop with a white highlight (`drop()`); waves are a curling crest with a pale lip,
foam claws along the crest, darker body, lighter face, white foam arcs at the base.

**Light**: warm light = radial gradient drawn *over* a darkened scene (the candle in 1965, the door to
democracy): darken the whole plate with a multiply radial, then add the glow source-over. Colour grading
after the fact can't give you a light source.

---


## Palette (`PK` in kit.js)
*Source: `frapay` | signal=25.4*

Shared:

| name | hex | use |
|---|---|---|
| `paper` | `#f7efe6` | the empty studio; `STYLE.paper` (what a morph happens on) |
| `white` | `#ffffff` | highlights, sparkles, motes, the white pill, the callout dot |
| `cream` | `#fff8ee` | caps, lids, paper labels, print on dark bodies, the floating ball |
| `dark` | `#2a2233` | what a colour is mixed toward (74%) for its own shaded side; never drawn pure |
| `hero` | `#ffc23d` | the hero's reserved colour (a little sunny-yellow jar); `STYLE.heroColor` |

Scenes (`PK.scene.<name>`, picked with `pkStage('<name>')`):

| scene | wall | wall2 | floor | prop | prop2 | deep | ink | shade |
|---|---|---|---|---|---|---|---|---|
| `peach` | `#f9d6c2` | `#f2bea6` | `#fce4d6` | `#f3ac8e` | `#ea9274` | `#c65f3f` | `#55281b` | `#e09a7c` |
| `sage` | `#d2dfc9` | `#bccdb1` | `#e0ead8` | `#a6bd98` | `#8aa47c` | `#4f6d46` | `#22341e` | `#93b083` |
| `lilac` | `#dfd4f0` | `#cbbce5` | `#eae2f6` | `#bca7df` | `#a38bcf` | `#6a50a4` | `#2c204e` | `#a28dd2` |
| `butter` | `#f9e8b2` | `#f3da8e` | `#fcf1cb` | `#f1cf70` | `#e4ba4e` | `#a87a12` | `#483507` | `#e2bd5c` |
| `sky` | `#cbe2f3` | `#b1d1eb` | `#deedf8` | `#96c1e3` | `#77a9d5` | `#326c9d` | `#142f47` | `#86b1d9` |

- `wall` is the lit wall, `wall2` the wall away from the sun and in the cove, `floor` the sunlit floor; `prop` / `prop2` are the two mid tones for props; `deep` is the product's default body and the accent type; `ink` is all other type and the solid pills; `shade` is the colour cast shadows and the gobo are **multiplied** in (at 80% and about 30%).
- A scene object of your own (the same eight keys) can be passed to `pkStage` instead of a name.
- A product may leave the family once per frame (an amber dropper on lilac, a green can), or be cream with a `deep` cap. Props never leave it.
- **Colours for the renderer:** `ERA_BG` is the scene's `wall`; a bridge shape's `c` is the product's body colour (6-digit hex); `heroColor` is `PK.hero`. Mid-morph the blend arrives as `rgb()`; `STYLE.blob` pushes its saturation up 1.5× so a blue-to-terracotta blend does not go grey.
- The hero's yellow is reserved for the hero. On a `butter` scene give it another colour (`STYLE.heroColor = '#ff6f59'`).

---


## Mografy Stage (2026-11-08)
*Source: `mografy` | signal=25.1*

- `extras/stage/stage.ts`: `play()` compiles a step script over a flat state object into a timeline (cursor moves 0.3–0.95 s by distance, click dwell 0.1 s, change applied 0.06 s after the press, taps without a travelling cursor, `type` as per-character state changes, `focus` as `cameraPath` keys). Sampling is pure: presence (`on`/`is`) re-targets from the value at each change, so interrupted transitions never jump. `layout(state)` is the single source of named rects for cursor targets, camera focus and cursor shapes.
- Stages are laid out at a design size (1280 × 720 or 720 × 1280) and drawn through `withStage(..., scale)`; the camera math matches `withCamera` but is applied in design units.
- Shadows are stacked translucent rounded rects instead of `shadowBlur` for the two soft layers: on stage-invoices (CPU canvas, 1080p) the slowest frame went from 96 ms to 56 ms and the median from 47 ms to 26 ms.
- Validation: `loop: true` refuses a script whose state, cursor or camera does not return home; `ui.text({ max })` throws on overflow unless `fit: 'ellipsis'`. `meta.loop` (new, optional) makes `smoothness()` compare the last motion frame with the first.
- Reference films `stage-invoices`, `stage-phone`, `stage-dashboard` carry a copy of `stage.ts`; `packages/render/tests/stage.test.ts` checks the copies match and covers the compiler (timing by distance, presence, numbers, camera home, loop and layout errors).
- Ten reference films (2026-11-08, second pass): bento, calendar drag, blueprint diagram, keyboard palette, tabbed checkout, web + phone, feature card added. `stage-invoices` `variant` param renders the five failures from the same script (the `flat` variant uses a second compiled script without camera keys). All ten pass `check --motion` with "loop seam clean".
- Drag: `CursorFrame.dragging` spans press (move start − 0.1 s) to release (move end + 0.08 s); `lift` eases up over 0.18 s and down over 0.2 s, so a carried object never pops. Taps record their own point (`tx`, `ty`) instead of moving the cursor.
- Not yet: glass (frosted) windows, Stage templates on the website's template page.

---


## Countryside Railway
*Source: `VUXXE` | signal=24.8*

<img src="../covers/countryside-railway-9b4c57.jpg" width="480" alt="Countryside Railway low-poly 3D kit">

102 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/countryside-railway-9b4c57) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/ballast-heap-2fb138"><img src="https://polyfork.dev/files/ballast-heap-2fb138/renders/hero.png?v=1792791917" width="150" alt="Ballast Heap"></a><br><a href="https://polyfork.dev/asset/ballast-heap-2fb138">Ballast Heap</a><br><sub><a href="https://polyfork.dev/cdn/ballast-heap-2fb138.glb">GLB</a> · <a href="https://polyfork.dev/cdn/ballast-heap-2fb138.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/brake-coach-f83456"><img src="https://polyfork.dev/files/brake-coach-f83456/renders/hero.png?v=1792565905" width="150" alt="Brake Coach"></a><br><a href="https://polyfork.dev/asset/brake-coach-f83456">Brake Coach</a><br><sub><a href="https://polyfork.dev/cdn/brake-coach-f83456.glb">GLB</a> · <a href="https://polyfork.dev/cdn/brake-coach-f83456.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/breakdown-crane-6a67d9"><img src="https://polyfork.dev/files/breakdown-crane-6a67d9/renders/hero.png?v=1793364735" width="150" alt="Breakdown Crane"></a><br><a href="https://polyfork.dev/asset/breakdown-crane-6a67d9">Breakdown Crane</a><br><sub><a href="https://polyfork.dev/cdn/breakdown-crane-6a67d9.glb">GLB</a> · <a href="https://polyfork.dev/cdn/breakdown-crane-6a67d9.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/buffer-stop-4871fc"><img src="https://polyfork.dev/files/buffer-stop-4871fc/renders/hero.png?v=1792626521" width="150" alt="Buffer Stop"></a><br><a href="https://polyfork.dev/asset/buffer-stop-4871fc">Buffer Stop</a><br><sub><a href="https://polyfork.dev/cdn/buffer-stop-4871fc.glb">GLB</a> · <a href="https://polyfork.dev/cdn/buffer-stop-4871fc.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cattle-dock-6e41e4"><img src="https://polyfork.dev/files/cattle-dock-6e41e4/renders/hero.png?v=1792867365" width="150" alt="Cattle Dock"></a><br><a href="https://polyfork.dev/asset/cattle-dock-6e41e4">Cattle Dock</a><br><sub><a href="https://polyfork.dev/cdn/cattle-dock-6e41e4.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cattle-dock-6e41e4.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cattle-wagon-0d3070"><img src="https://polyfork.dev/files/cattle-wagon-0d3070/renders/hero.png?v=1792565972" width="150" alt="Cattle Wagon"></a><br><a href="https://polyfork.dev/asset/cattle-wagon-0d3070">Cattle Wagon</a><br><sub><a href="https://polyfork.dev/cdn/cattle-wagon-0d3070.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cattle-wagon-0d3070.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/coal-merchant-s-bin-c79aea"><img src="https://polyfork.dev/files/coal-merchant-s-bin-c79aea/renders/hero.png?v=1792869888" width="150" alt="Coal Merchant&#039;s Bin"></a><br><a href="https://polyfork.dev/asset/coal-merchant-s-bin-c79aea">Coal Merchant&#039;s Bin</a><br><sub><a href="https://polyfork.dev/cdn/coal-merchant-s-bin-c79aea.glb">GLB</a> · <a href="https://polyfork.dev/cdn/coal-merchant-s-bin-c79aea.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/coal-stage-2789f5"><img src="https://polyfork.dev/files/coal-stage-2789f5/renders/hero.png?v=1792622633" width="150" alt="Coal Stage"></a><br><a href="https://polyfork.dev/asset/coal-stage-2789f5">Coal Stage</a><br><sub><a href="https://polyfork.dev/cdn/coal-stage-2789f5.glb">GLB</a> · <a href="https://polyfork.dev/cdn/coal-stage-2789f5.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/coal-tender-0e3647"><img src="https://polyfork.dev/files/coal-tender-0e3647/renders/hero.png?v=1792566020" width="150" alt="Coal Tender"></a><br><a href="https://polyfork.dev/asset/coal-tender-0e3647">Coal Tender</a><br><sub><a href="https://polyfork.dev/cdn/coal-tender-0e3647.glb">GLB</a> · <a href="https://polyfork.dev/cdn/coal

*(truncated for brevity)*

---


## Chronos Hearth kit
*Source: `VUXXE` | signal=24.8*

<img src="../covers/chronos-hearth-kit-4827fd.jpg" width="480" alt="Chronos Hearth kit low-poly 3D kit">

61 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/chronos-hearth-kit-4827fd) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/adjustable-bay-stilt-426c90"><img src="https://polyfork.dev/files/adjustable-bay-stilt-426c90/renders/hero.png?v=1793882027" width="150" alt="Adjustable Bay Stilt"></a><br><a href="https://polyfork.dev/asset/adjustable-bay-stilt-426c90">Adjustable Bay Stilt</a><br><sub><a href="https://polyfork.dev/cdn/adjustable-bay-stilt-426c90.glb">GLB</a> · <a href="https://polyfork.dev/cdn/adjustable-bay-stilt-426c90.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/adjustable-hearth-cooking-lift-bc42d1"><img src="https://polyfork.dev/files/adjustable-hearth-cooking-lift-bc42d1/renders/hero.png?v=1793885115" width="150" alt="Adjustable Hearth Cooking Lift"></a><br><a href="https://polyfork.dev/asset/adjustable-hearth-cooking-lift-bc42d1">Adjustable Hearth Cooking Lift</a><br><sub><a href="https://polyfork.dev/cdn/adjustable-hearth-cooking-lift-bc42d1.glb">GLB</a> · <a href="https://polyfork.dev/cdn/adjustable-hearth-cooking-lift-bc42d1.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/bay-fitting-survival-stair-b08e0d"><img src="https://polyfork.dev/files/bay-fitting-survival-stair-b08e0d/renders/hero.png?v=1793919416" width="150" alt="Bay-Fitting Survival Stair"></a><br><a href="https://polyfork.dev/asset/bay-fitting-survival-stair-b08e0d">Bay-Fitting Survival Stair</a><br><sub><a href="https://polyfork.dev/cdn/bay-fitting-survival-stair-b08e0d.glb">GLB</a> · <a href="https://polyfork.dev/cdn/bay-fitting-survival-stair-b08e0d.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/beam-lashing-assembly-jig-813178"><img src="https://polyfork.dev/files/beam-lashing-assembly-jig-813178/renders/hero.png?v=1793894254" width="150" alt="Beam Lashing Assembly Jig"></a><br><a href="https://polyfork.dev/asset/beam-lashing-assembly-jig-813178">Beam Lashing Assembly Jig</a><br><sub><a href="https://polyfork.dev/cdn/beam-lashing-assembly-jig-813178.glb">GLB</a> · <a href="https://polyfork.dev/cdn/beam-lashing-assembly-jig-813178.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/charcoal-production-kiln-853efe"><img src="https://polyfork.dev/files/charcoal-production-kiln-853efe/renders/hero.png?v=1793818831" width="150" alt="Charcoal Production Kiln"></a><br><a href="https://polyfork.dev/asset/charcoal-production-kiln-853efe">Charcoal Production Kiln</a><br><sub><a href="https://polyfork.dev/cdn/charcoal-production-kiln-853efe.glb">GLB</a> · <a href="https://polyfork.dev/cdn/charcoal-production-kiln-853efe.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/chimney-roof-passage-90dedd"><img src="https://polyfork.dev/files/chimney-roof-passage-90dedd/renders/hero.png?v=1793913917" width="150" alt="Chimney Roof Passage"></a><br><a href="https://polyfork.dev/asset/chimney-roof-passage-90dedd">Chimney Roof Passage</a><br><sub><a href="https://polyfork.dev/cdn/chimney-roof-passage-90dedd.glb">GLB</a> · <a href="https://polyfork.dev/cdn/chimney-roof-passage-90dedd.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/chronos-hearth-terrain-764465"><img src="https://polyfork.dev/files/chronos-hearth-terrain-764465/renders/hero.png?v=1793932691" width="150" alt="Chronos Hearth Terrain"></a><br><a href="https://polyfork.dev/asset/chronos-hearth-terrain-764465">Chronos Hearth Terrain</a><br><sub><a href="https://polyfork.dev/cdn/chronos-hearth-terrain-764465.glb">GLB</a> · <a href="https://polyfork.dev/cdn/chronos-hearth-terrain-764465.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/controllable-food-smoker-aac206"><img src="https://polyfork.dev/files/controllable-food-smoker-aac206/renders/hero.png?v=1793755706" width="150" alt="Controllable Food Smoker"></a><br><a href="https://polyfork.dev/asset/controllable-food-smoker-aac206">Controllable Food

*(truncated for brevity)*

---
