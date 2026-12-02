# Viral Mechanics Deep-Dive

> Full expansion of SKILL.md §16. Read this when optimizing for maximum reach, shares, and algorithm push.

## Contents
- Viral Score System (5 signals)
- Retention Curve Benchmarks by platform
- Pattern Interrupt Catalog
- Share Trigger Templates
- Re-Watch Loop Recipes
- Comment Engineering Playbook
- Thumbnail Psychology & A/B System
- Algorithm Signal Map
- Anti-Viral Failure Patterns (what kills reach)

---

## 1. Viral Score System (Detailed)

Score each of the 5 signals 0–4 before scripting. Gate: **>= 12 to proceed**.

### Signal 1: Paradox / Pattern Break (0–4)
**What it measures**: Does the opening violate the viewer's expectation in a way that demands resolution?

- **4 (Viral)**: Frame 1 shows something that is visually, logically, or emotionally impossible until explained. E.g., a person confidently doing the "wrong" thing. The viewer cannot not watch.
- **3 (Strong)**: A surprising fact or action that reframes the topic. Viewer is curious.
- **2 (OK)**: A mildly unexpected angle on a familiar topic.
- **1 (Weak)**: The topic is presented straightforwardly. No element of surprise.
- **0 (Skip)**: No hook. The video starts with context, background, or a greeting.

**Strengthening a weak Paradox signal**:
- Swap the first line for the most surprising line in the entire script.
- Ask: "What is the LEAST expected way to open this topic?" Lead with that.
- Find a real anomaly/number/event from your research that defies common sense. Lead with that.

### Signal 2: Emotional Intensity (0–4)
**What it measures**: Does the content trigger a genuine, specific emotion (not vague interest)?

- **4 (Viral)**: Causes audible laugh, visible surprise, genuine fear, or awe. Viewer's body responds.
- **3 (Strong)**: Viewer feels strongly curious, slightly uncomfortable, or impressed.
- **2 (OK)**: Viewer is mildly entertained or finds it interesting.
- **1 (Weak)**: Neutral emotional response. Informational only.
- **0 (Skip)**: Boring or irritating.

**Emotions that drive shares** (ranked):
1. Awe / amazement (`"I had no idea this was possible"`)
2. Laughter (surprise + joy)
3. Outrage / vindication
4. Fear / dread
5. Nostalgia / identity recognition
6. Learning satisfaction (`"I finally understand this"`)

### Signal 3: Identity / "That's Me" Mirror (0–4)
**What it measures**: Does the viewer feel personally seen or represented?

- **4 (Viral)**: So specific to a niche group that members feel it was made for them. They share to prove identity (`"as an engineer, THIS"`).
- **3 (Strong)**: Broad demographic recognition. People in their 20s, parents, gamers, etc.
- **2 (OK)**: General audience appeal with no specific identity hook.
- **1 (Weak)**: Aimed at too general an audience to trigger identity sharing.
- **0 (Skip)**: No discernible target audience.

**Identity triggers by niche**:
- Engineers/Scientists: "The physics actually doesn't work how you think"
- Parents: "Nobody tells you about this until it's too late"
- Developers: "The code I deleted that worked"
- Students: "What your teacher got wrong about X"
- Finance: "What wealthy people know that you don't"

### Signal 4: Shareable Punchline (0–4)
**What it measures**: Is there ONE moment a viewer would screenshot/clip and send to a friend?

- **4 (Viral)**: A single sentence, visual, or reveal so perfect it works completely out of context.
- **3 (Strong)**: A strong payoff moment that feels quotable or visually striking.
- **2 (OK)**: A satisfying but not exceptional conclusion.
- **1 (Weak)**: The ending trails off or is predictable.
- **0 (Skip)**: No discernible peak/button.

**Punchline formats that travel**:
- The number reveal: `"...which means every single one of us has [absurd statistic]"`
- The ironic reversal: `"The thing that was supposed to [X] was actually the reason [Y]"`
- The visual metaphor landing: a prop or character that visually embodies the entire story's thesis
- The callback payoff: a detail from the opening appears transformed at the end

### Signal 5: Re-Watch Loop (0–4)
**What it measures**: Does the viewer benefit from watching again?

- **4 (Viral)**: Frame 1 contains a hidden detail only visible after the reveal. Viewer rewinds immediately.
- **3 (Strong)**: End connects to beginning in a satisfying loop. Viewer watches again appreciating the journey.
- **2 (OK)**: Mild curiosity to rewatch a specific beat.
- **1 (Weak)**: Linear narrative with no rewatch value.
- **0 (Skip)**: The ending makes the beginning feel irrelevant.

---

## 2. Retention Curve Benchmarks

### By Format and Platform

**YouTube Shorts (< 60s)**:
```
0s   100% — Hook lands, no drop
3s    85% — Minimum acceptable (viewers who committed)
10s   75% — After first payoff; should RISE slightly here
20s   70% — Mid-point re-hook lands
40s   65% — Pre-end tease; uptick expected
55s   60% — Final frame; loop begins
```
- Acceptable minimum: 65% average view duration
- Strong: 80%+
- Viral signal: YouTube sees loop completion and pushes again

**TikTok (< 30s)**:
```
0s   100%
2s    80% — Brutal drop if hook doesn't land (2s gate)
8s    70% — After first beat
15s   65% — Mid-point
25s   60% — Final frames
```
- Strong: 90%+ average view through (TikTok's FYP algorithm is brutal at 2s)

**YouTube Long-Form (5–10 min)**:
```
0:00  100%
0:30   80% — After hook and promise
1:00   70% — After setup
2:00   65% — Viewer committed
4:00   55% — Mid-point dip (must have re-hook here)
6:00   50% — Acceptable retention floor
8:00   48% — Pre-resolution
Final  45% — Closing CTA watched by real fans only
```

### Diagnosing Retention Drops

| Drop location | Likely cause | Fix |
|---|---|---|
| `0–3s` | Hook failed | Rewrite opening 15 words; start in mid-action |
| `3–8s` | Setup too slow | Cut setup by 50%; weave context into action |
| `8–15s` | First beat underwhelming | Move the strongest payoff earlier |
| At one specific second | That line/visual is confusing or boring | Replace that exact beat; never the whole video |
| Gradual decline from 20s+ | No re-hooks; too predictable | Add pattern interrupt every 6–9s |
| Final 20% | Viewer got the answer; left before button | Move payoff earlier; make last 20% the most surprising |

---

## 3. Pattern Interrupt Catalog

### Catalog by Interrupt Type

**Audio Interrupts**:
- Sudden silence (1–3 frames) before an important word
- Unexpected SFX (impact, whoosh, pop) 1–3 frames before the visual
- Music genre switch (e.g., lo-fi → cinematic strings) on a beat change
- Voice pitch shift or speed increase on the punchline word

**Visual Interrupts**:
- Crash zoom: `1.0x → 1.3x` scale in `4–6 f` on the punchline word
- Color invert flash: `2–3 f` white/black flash on impact
- Text size explosion: caption jumps from `84 px → 144 px` on a key word
- Cut to black + silence for `1–2 f` before a major reveal
- Split-screen appear: second frame element pops in from off-screen

**Narrative Interrupts**:
- Raise new stakes mid-sentence: `"And then they realized the building wasn't even theirs."`
- Counter-claim: `"But here's the thing — the expert was completely wrong."`
- Specific number drop: replace vague claim with exact number mid-beat
- Character callback: mention a detail from earlier scene in new context

**Timing for interrupts by format**:
- Shorts (< 60s): Every `6–9 s` → `6–8` total interrupts
- TikTok (< 30s): Every `4–6 s` → `5–7` total interrupts
- Long-Form (5 min): Every `15–25 s` → `12–20` total interrupts

---

## 4. Share Trigger Templates

### Template 1: The Punchline That Works Out of Context

Build a single sentence that is:
- Complete in itself (no context required)
- Ironic, paradoxical, or deeply true
- Short enough to screenshot

Formula: `"The [ordinary thing] was [shocking quality] because [unexpected reason]."`

Example: `"The safety gap every railroad engineer carved into their tracks was actually the reason the train didn't explode."`

Test: Screenshot the sentence. Would a stranger share this with no other context?

### Template 2: The Identity Moment

Build a specific, hyper-niche moment where the target viewer feels personally called out.

Formula: `"[Specific role/group] [secretly/always/never] [specific behavior] because [specific true reason they'd recognize but non-members wouldn't]."`

The key: **Non-members should not fully "get" the joke**. If everyone understands it, it has no identity value.

### Template 3: The Shocking Reversal

The structure: Show what the viewer expects to be true → reveal the opposite is true → show why they believed the wrong thing.

Beat timing:
- `0–8s`: Let the viewer believe the false version (never state it explicitly — just visually imply it)
- `8–15s`: Begin the reversal
- `15–20s`: Full reveal of why the opposite is true
- `20–25s`: Moment of viewer self-realization (`"Wait, so I was wrong about [X]?"`)

**The realization moment is the share trigger**, not the reveal itself.

---

## 5. Re-Watch Loop Recipes

### Recipe 1: The Hidden Prop

1. In the opening 2 seconds, include a prop that is `2–3% of frame area` (small but present).
2. This prop is the solution/key to the mystery, but its relevance is unclear.
3. At the reveal, zoom or highlight the prop so the viewer realizes it was there all along.
4. End on a wide shot that includes the prop prominently.
5. **Re-watch trigger**: Viewer rewinds to `0:00` to verify the prop was there.

### Recipe 2: The Circular Composition

1. Open on a specific composition (e.g., the hero on the left, an obstacle on the right).
2. Use this same composition for the climax — but hero and obstacle positions are reversed.
3. Close on an exact match of the opening composition with the new context visible.
4. **Re-watch trigger**: Viewer realizes the ending IS the beginning with new meaning.

### Recipe 3: The Planted Contradiction

1. In the opening, the hero says or does something that seems clearly wrong.
2. The body of the video "proves" the conventional wisdom.
3. The reveal shows the hero was right all along — and the viewer retroactively re-interprets the opening.
4. **Re-watch trigger**: Viewer rewinds to hear the "wrong" opening line now that they know the truth.

### Recipe 4: The Silence Echo

1. The opening has a specific ambient sound (birds, train, wind, etc.) that is not remarked upon.
2. At the climax, that same sound returns — but now it carries emotional weight because of what happened.
3. The video ends on that sound.
4. **Re-watch trigger**: Viewer rewinds to notice the sound in the opening.

---

## 6. Comment Engineering Playbook

### The 5 Comment Triggers (ranked by comment rate)

**1. The Binary Split (highest comment rate)**
- End with a choice that the audience is split on.
- Both options must be defensible. If one is clearly correct, viewers don't argue.
- Example: `"The engineer sacrificed his career to save the bridge. Was he right, or was he a fool?"`
- Expected comment patterns: `"He was absolutely right because..."` vs `"No, the real answer is..."`

**2. The Blank Fill**
- Leave a sentence audibly incomplete. Viewers complete it.
- Script: Voice trails off mid-sentence or ends on `"...you tell me."`
- Caption: Final caption appears with `"___"` or `"???"`

**3. The Verifiable Hidden Detail**
- Plant a real, verifiable fact in the video that only experts know.
- End with: `"One type of person already knows exactly why this worked."`
- Target audience (engineers, historians, etc.) rushes to prove they knew.

**4. The Personal Experience Ask**
- End with: `"Has this ever happened to you?"`
- Works only for identity-specific topics where the target audience has personal experience.

**5. The Prediction Game**
- Pause the narrative at the tension peak with: `"What do you think happens next?"`
- Resume only after a beat (allow prediction window in comments before reveal).
- For long-form: add a card redirect (`"Did you guess right? Comment before continuing."`)

### Comment-Baiting vs. Comment-Earning (Do Not Confuse)

**Comment-baiting** (avoid): Empty CTAs (`"Comment if you liked this"`), fake controversy, misleading hooks.
**Comment-earning** (do this): Create a genuine moment of disagreement, discovery, or personal recognition that naturally inspires a comment.

The difference: comment-baiting gets comments that feel like compliance. Comment-earning gets comments that feel like participation.

---

## 7. Thumbnail Psychology & A/B System

### Psychological Triggers by Thumbnail Type

**The Fear Thumbnail**:
- Subject's expression: wide eyes, slight gape, looking off-screen at something we can't see
- Background: dark, high contrast
- Best for: Rules Horror, survival, conspiracy, warning videos
- Color: Red, dark blue, or black + single accent
- Text: 2–3 words, all caps, warning tone

**The Curiosity Thumbnail**:
- Shows an obviously wrong or impossible situation
- No text needed if the image creates the question itself
- Example: A train stopped at a gap in the tracks (creates question without text)
- Best for: Hidden physics, paradox, "how does this work" topics

**The Authority Thumbnail**:
- Subject facing camera directly, slight upward tilt to chin
- Background: clean, uncluttered
- Best for: Tutorial, finance, life advice
- Text: specific number + outcome (`"3 steps to..."`)

**The Character Thumbnail** (for animated/cartoon content):
- Character size: >= 40% of frame, centered or rule-of-thirds
- Expression: exaggerated — maximum expression, not neutral
- Background: 1–2 bold colors, high saturation, never photographic
- Text: 2–4 words, contrasting color from character, legible at 320px

### Thumbnail Build Spec

```
Resolution:   2560x1440 → downscale to 1280x720 (Lanczos)
Safe margin:  60px all sides (YouTube UI may crop)
Face size:    >= 40% frame height for lead character
Eye position: Upper third of frame
Text height:  150–170px cap height at 1280px (16–19% of frame height)
Text position: Left 50% or right 50% (not centered unless face-only)
Contrast ratio: >= 4.5:1 (text vs background)
Legibility test: readable at 120x68 (phone notification size)
```

### A/B System Protocol

1. Create Variant A (character-led) and Variant B (scene-led) during the stills pass
2. Upload with Variant A
3. After 24h, check Studio analytics:
   - If CTR < 4.0%: switch to Variant B immediately
   - If CTR 4–7%: keep Variant A, monitor another 24h
   - If CTR > 7%: keep Variant A, it's performing
4. Never A/B test thumbnails mid-viral (don't change a thumbnail while a video is actively being pushed)

---

## 8. Algorithm Signal Map

### YouTube Short Algorithm Signals (ranked by weight)

| Rank | Signal | How to engineer it |
|---|---|---|
| 1 | **Average View Duration (AVD) %** | Retention curve architecture (§16.2) |
| 2 | **Rewatch loops** | Re-watch loop engineering (§16.5) |
| 3 | **Comment rate** (comments/views) | Comment trigger at end (§16.7) |
| 4 | **Like rate** (likes/views) | Shareable punchline + identity mirror |
| 5 | **Share rate** | Share trigger moment (§16.4) |
| 6 | **CTR from suggested** | Thumbnail + Title system (§4, §16.8) |
| 7 | **Subscriber conversion** | Strong outro (long-form only) |

### TikTok FYP Algorithm Signals

| Priority | Signal | Threshold |
|---|---|---|
| 1 | **Watch through rate** (WTR) | > 90% in first 100 plays → FYP push |
| 2 | **Rewatch count** | 1+ rewatch in first 50 plays → strong signal |
| 3 | **Share within first 2h** | Any share → strong early viral signal |
| 4 | **Comment within first 1h** | Any comment → community signal |
| 5 | **Audio engagement** | Using trending audio boosts initial distribution |

### Instagram Reels Signals

| Signal | Engineering method |
|---|---|
| **Saves** | Long-term reach (bookmarking for later = quality signal) |
| **Shares to Stories** | Most powerful viral mechanism on Instagram |
| **DM shares** | Highest-quality engagement signal (private recommendation) |
| **Comments** | Algorithm weight lower than Saves/Shares on Reels |
| **Reach ratio** (reach/followers) | High reach ratio triggers Explore push |

---

## 9. Anti-Viral Failure Patterns

### The 10 Most Common Reasons Videos Don't Go Viral

1. **Hook starts with context, not action**: `"Today we're looking at..."` → viewer never commits. Fix: start mid-action.
2. **The paradox is explained in the first sentence**: The hook creates no question because it immediately answers itself. Fix: delay the answer by 10–15s minimum.
3. **Emotional peak is in the second half only**: Viewer already left. Fix: move the strongest beat to seconds 8–15.
4. **Thumbnail shows the resolution**: No curiosity gap. Fix: Thumbnail shows the PROBLEM, not the solution.
5. **Title and thumbnail say the same thing**: Redundant information, no curiosity multiplication. Fix: Title = question, Thumbnail = problem visual.
6. **No identity hook**: The video could be for anyone, so it's for no one. Fix: add one hyper-specific detail that signals "this is for [you specifically]."
7. **The punchline is in the voiceover but not visible**: Sound-off viewers miss the best moment. Fix: visualize every key beat.
8. **Captions block the subject's face**: Viewer discomfort, lower completion. Fix: caption zone locked to `y = 1320–1420 px`.
9. **The video ends with a CTA**: Formal outro kills the loop and signals "content over." Fix: end on the button, let the platform loop.
10. **Generic thumbnail with many colors / too much text**: Lost in the feed. Fix: 2 dominant colors, max 4 words, face >= 40% if used.

---

## 10. Authenticity Multiplier & Anti-Generic Patterns

Retention engineering without an authorial voice collapses into **generic AI-factory slop** (`@TheInfographicsShow`-style sameness, nonstop `3.9 wps` TTS, literal noun-for-noun illustrations). Across the **75-channel benchmark** (`CHANNEL_BENCHMARKS_75.md`), channels that sustain high share/rewatch velocity AND loyal subscriber return pair retention hooks with `AUTHENTICITY.md`:

- **Authorial Voice Persona**: Lock one of the 6 Personas (`Deadpan Absurdist`, `Sardonic Chronicler`, `Precision Systems Thinker`, `Calm Primary-Source Investigator`, `Atmospheric World-Builder`, `Unfiltered Conversationalist`) in `bible.md` before scripting.
- **Visual-Verbal Counterpoint**: Never illustrate every noun 1:1. Use deadpan visual irony (`@samonellaacademy`), spatial/map clarity (`@HistoriaCivilis`), or a bespoke episode metaphor (`@TEDEd`, `@Kurzgesagt`).
- **Rhythmic Contrast**: Alternate speech bursts with intentional `0.35–0.80 s` comedic beat pauses or `0.6–1.2 s` documentary holds (with subtle camera drift so frames never freeze).
- **5-Point Authenticity Gate (PASS >= 7/10)**: Voice Fingerprint (0–2) + Eccentric Specificity (0–2) + Visual-Verbal Counterpoint (0–2) + Rhythmic Contrast (0–2) + Bespoke Visual Signature (0–2). Full rules in `modules/viral/AUTHENTICITY.md`.

---

*This module is part of Video Master Studio. See SKILL.md §16 for the actionable summary.*
