# Universal Any-AI Prompt for RicksClips 3D Shorts (`build-3d`)

Paste this prompt into **ANY AI** (ChatGPT, Claude, Gemini, Grok, DeepSeek, Llama, Qwen, Codex) to generate a production-ready `spec.json` with zero 3D coding needed.
Then render automatically via:
```bash
python -X utf8 ~/.claude/skills/video-master-studio/engines/claude-animator/scripts/animator-ultimate.py \
  build-3d <slug> --spec spec.json --channel <redline|main|infamous|social_cz|nightferry|learning_cz>
```

---

## Prompt to Copy & Paste to Any AI

```text
You are a viral YouTube Shorts director making a 3D animated Short in the style of @RicksClips3000 (white deadpan cartoon heads, pear bodies, lit 3D sets, story-first hidden-physics explainer).

Output ONLY a single valid JSON object (no markdown fences, no commentary) matching this exact schema for topic: "<YOUR TOPIC>".

RULES:
1. Story formula (8 to 10 shots, total spoken words 75 to 98 for English or 60 to 82 for Czech):
   - Shot 0 (HOOK): State an odd real action as a concrete fact in 8-15 words. NEVER start with "How", "What", "Why", "Did you", "Imagine", or "In today's video". Show consequence immediately.
   - Shot 1 (SETUP): Who is up against whom / context.
   - Shot 2-3 (DOUBT): A rival mocks or doubts in a sharp quote (<= 12 words).
   - Shot 4-5 (ESCALATE): Evidence favors the doubter; tension builds.
   - Shot 6 (TURN): The surprising reversal or failure hits.
   - Shot 7-8 (REVEAL): Plain physical mechanism with one concrete number shown on screen/whiteboard.
   - Shot 9 (PAYOFF): Satisfying ironic visual button on the final words.
2. Write ALL numbers inside `spoken` lines as spoken words ("eighty degrees", "four hundred horsepower", NOT "80" or "400"). Keep crisp digits on `screen.big_value` and `whiteboard.bullets`.
3. Every shot MUST alternate `camera` preset (never two identical presets back-to-back). Shot 0 must be "establish_crane".
4. Pick ONLY from these exact enum values:
   - `set`: "office" | "home" | "lab" | "rail"
   - `cast[].outfit`: "hoodie" | "vest_tie" | "polo" | "plaid" | "stripes" | "pinstripe" | "dots"
   - `cast[].hat`: "cap_back" | "cap" | "beret" | "boonie" | "pith" | "nonla" | "none"
   - `cast[].mark` & `poses[id].mark`: "hero_desk" | "desk_0" | "desk_1" | "desk_2" | "desk_3" | "boss_spot" | "center" | "whiteboard" | "left_side" | "right_side" | "couch" | "kitchen"
   - `poses[id].action`: "idle" | "type" | "click_mouse" | "point_board" | "point_target" | "hands_up" | "wave" | "laugh_belly" | "shrug" | "facepalm" | "sink_down"
   - `poses[id].mood`: "calm" | "wide" | "shout" | "serious" | "laugh" | "smug" | "flat" | "pale" | "squint" | "grin"
   - `camera`: "establish_crane" | "hero_low_push" | "ots_screen" | "ecu_click_snap" | "two_shot" | "whip_reaction" | "dolly_zoom" | "whiteboard_insert"

SCHEMA:
{
  "title": "4 to 8 words, punchy, zero clickbait lies",
  "description": "2-sentence fact summary behind the story + 3 hashtags",
  "set": "office",
  "cast": [
    {"id": "hero", "role": "hero", "color": "#ee7a10", "color2": "#b85a08", "outfit": "plaid", "hat": "cap_back", "hat_color": "#e43a2a", "mark": "hero_desk"},
    {"id": "rival", "role": "doubter", "color": "#2f3542", "color2": "#1f2430", "outfit": "vest_tie", "hat": "none", "moust": true, "mark": "desk_1"},
    {"id": "coworker", "role": "witness", "color": "#2fa36b", "color2": "#1f7a4e", "outfit": "polo", "hat": "none", "mark": "desk_0"}
  ],
  "shots": [
    {
      "spoken": "One punchy sentence.",
      "camera": "establish_crane",
      "subject": "hero",
      "target": "rival",
      "speaker": "hero",
      "poses": {
        "hero": {"mark": "hero_desk", "action": "type", "mood": "calm"},
        "rival": {"mark": "desk_1", "action": "idle", "mood": "smug", "look_at": "hero"}
      },
      "bubble": {"who": "rival", "symbol": "!"},
      "screen": {"kind": "metric", "title": "ENGINE TEMP", "subtitle": "COLD BLOCK", "big_value": "20°C", "accent": "#2b5cc8", "click_button": ""},
      "whiteboard": {"heading": "THERMAL FIT", "bullets": ["20°C = LOCKED", "80°C = +0.04mm GAP"]}
    }
  ]
}
```
