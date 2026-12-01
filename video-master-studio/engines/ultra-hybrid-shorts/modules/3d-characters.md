# Module: real 3D characters instead of 2D cards

Sources: `claude-3d-animated-shorts` (= `claude-3d-animated-shorts-main`, duplicate; MIT, thuann-vn), inkbeat-shorts
`templates/src/inkbeat/char/` (MIT; Character3D, family, faces, clothes, IK).

## When
The user wants the RicksClips-like look with round 3D bodies, or close-ups where flat cards read too flat. The core's
2D cards stay the default: they are cheaper to render, never break at side angles, and match the master prompt.

## The look (measured, from the 3D kit)
- White flat-shaded heads, all the same size (`headR 0.3`), slightly wide round shape; differences come from hats and
  clothes only. Outline 4.5 px on a 1000 px frame, dark brown `#2a1612`, never pure black.
- Face: small black oval eyes under a heavy flat lid, close together and high; tiny frown; no nose, no cheeks.
- Pear body, wider at the bottom (`bodyW 0.82`); flat clothes with one pattern; noodle limbs (one smooth tube through
  the joints), thin dark arms, white mittens with a thumb.
- Lighting: average luma ~112/255; exposure 0.42, saturation 1.2, contrast 1.22, warm sun `#ffd29a` through windows,
  cool hemisphere fill, ambient occlusion.
- Keep it to 2-4 people in one place around one object; avoid riding, fighting, precise grips, animals as leads.

## Running it
- Quick route (separate engine): `claude-3d-animated-shorts/` (three.js, `engine/render.cjs`, ElevenLabs tts). Follow
  its SKILL.md; our story rules (`references/02_STORY.md`) replace its section 1.
- In-engine route (same stack as the core, MIT): copy inkbeat's `char/` folder into `code/src/engine/chars3d/` and
  render `Character3D` instead of `Character` for the hero only. It needs React 19 / R3F 9 / three 0.186: upgrade the
  core's dependencies first and re-run `npx tsc` + `npm run gates` + a still on 01_example before using it.
  Decision: the core stays on React 18 / R3F 8 / three 0.170, because that is what animated-shorts-kit was built and
  tested on; the post chain was verified on it.
