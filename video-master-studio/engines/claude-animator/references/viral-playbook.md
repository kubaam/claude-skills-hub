# Viral playbook: 2025-2026 evidence for narrated cartoon Shorts

Adds only what `look-research.md` and `retention-rules.md` do not already cover. Each rule: number first, then
`Implement as:` mapped to our pipeline (`lint.py`, `retention.py` score_hook/score_script/direct/pacing, `plan.py`,
`mix.py`/`sfx.py`/`music.py`, `captions.py`, `studio.py`). Rules marked CONFLICT revise an existing rule.
Measured 2026-11-25 with yt-dlp (flat lists + auto-captions) on @ricksclips3000 (154 videos) and @zackdfilms (last 60).

## 0. Measured: RicksClips3000 story era vs meme era
- Story era (newest 33 Shorts, Oct-Nov 2026): median 9.6M views. Meme era (older 122, emoji titles): median 0.48M.
  Same channel, same look: the 20x jump came from the narrated true-mechanism story, not the render.
- Top 8 by views, duration, words/s (from captions):
  | title | views | s | w/s |
  |---|---|---|---|
  | The Ancient Jar That Warned an Empire | 35.6M | 65 | 3.65 |
  | Why Perfect Railroads Don't Work | 31.5M | 65 | 3.32 |
  | The Job Nobody Wants in Japan | 19.1M | 61 | 3.72 |
  | Why Sailors Carried Storm Oil | 17.0M | 65 | 3.80 |
  | Your Brain's Secret Idea Zone | 16.7M | 39 | 4.05 |
  | The Window That Breaks Japan's Gambling Law | 16.3M | 45 | 3.58 |
  | This Shape Saved Roller Coasters | 13.6M | 63 | 3.81 |
  | The Instinct That Makes You Crash | 12.0M | 59 | 3.71 |
- Flops in the same era: "The Science Behind Slot Machines" 155k, "How Painkillers Actually Work" 332k,
  "Every Memory Has a Price" 602k (78 s, invented sci-fi world, abstract title).
- Like ratio 1.6-3.4 %; comments 0.004-0.008 % of views, except "The Job Nobody Wants in Japan" 0.058 % (14x):
  2nd-person premise ("Imagine your boss walks you...") + an unanswered mystery (the coworker vanishes).
- Cadence: 1.9 uploads/week. Zack D. Films (29M subs): last 60 Shorts median 5.8M, 30-55 s, 4-5 uploads/day.

## 1. Platform mechanics (what the Shorts feed rewards)
- Since 2025-03-31 a Shorts view = any start or loop, no minimum. "Engaged views" (stayed past the first seconds,
  loops excluded) drive YPP and revenue. 2026-08-24 the same first-frame rule spread to long-form.
  Implement as: QA report prints "judge by engaged views + viewed-vs-swiped, never raw views" (`studio.py qa` footer).
- 99.9 % of Shorts views come from the feed (YouTube blog, 2025-01-28): the viewer did not choose the video, so
  frame 0 and word 0 do all the selling; CTR is not a Shorts ranking input, viewed-vs-swiped is.
  Implement as: `pacing` hard-fails a first frame without a character + the hook object on screen (frame 0, not 0.5 s).
- Viewed-vs-swiped target >= 70 % viewed (Tubular-cited: < 30 % swipe got ~4x sustained distribution; unofficial).
  Avg % viewed < 100 % = ending never reached, fix hook; > 130 % = loop works, copy that ending to the next Shorts.
  Implement as: a `studio.py report --csv <studio export>` rule table; until it exists, note it in the run log.
- No magic length, no best posting hour, frequency alone does not raise reach; floods of weak Shorts hurt
  (Todd Sherman, Shorts lead). Delete-and-reupload can be read as spam.
  Implement as: planner never schedules re-uploads; one finished Short beats three drafts.
- 2026-10-01 TeamYouTube: Shorts recommendations "further prioritize original content"; re-uploads lose reach.
  2026-07 monetization text names "templated storylines" with little narrative as generic/repetitive (no ads).
  Implement as: `lint` duplicate check per channel: reject a spec whose topic noun, set, lead role AND first shot
  type all match one of the last 10 specs; require >= 2 of {set, palette/light, music key/tempo, cast} to change.
- Semantic IDs (Gemini-based recommender, RQ-VAE tokens from multimodal embeddings) cluster similar videos into
  shared tokens: near-identical topics compete for the same viewers. +4.96 % Shorts CTR in YouTube's A/B test.
  Implement as: planner keeps a topic ledger; no two Shorts within 14 days on the same mechanism (e.g. two "thermal
  expansion" stories), even with different titles.

## 2. Hook and story structure (counted on the 10 RicksClips transcripts)
- Hook classes that reached 11-35M (10/10 hooks fit one):
  A "He <odd past-tense act on an object> (+ stake)" 5/10: "He put a bronze ball in a dragon's mouth and told the
    emperor if this ever falls out, run." / "He bent the roller coaster's loop out of shape."
  B "If you <ordinary act>, <extreme consequence>." 3/10: "If you plant a tree beside an empty road, cars will steer
    right into it."
  C "<Rule>. Yet/but <contradiction>." 2/10: "Gambling is illegal in Japan. Yet, there's a gambling hall on almost
    every street."
  Implement as: `score_hook` CONFLICT: give the role points to "you" in class B and to the rule noun in class C;
  accept "If" as an opener (not generic). Hook length 8-17 words held in 9/10.
- Numbers: only 1/10 hooks has one ("every 39 feet"). Numbers live in the ESCALATION as a time/size ladder:
  "In May, you can fit a coin in them. By July, barely a sheet of paper." / "One ball... then another. Then all eight."
  Implement as: `score_hook` CONFLICT: number becomes +5 bonus, not 15 required; `score_script` adds 10 pts for a
  >= 3-step ladder (same object, rising number or month) in the middle third.
- "You see," is the BRIDGE in sentence 2 in 6/10 (hook -> world setup), and a second marker ("You see," /
  "Well," / "So how does this keep happening?") opens the reveal at 70-85 % of runtime.
  Implement as: `score_script` CONFLICT: allow "You see," at sentence 2 and require a reveal marker at 65-88 %.
- Doubter as a rule of three: laugh -> laughs harder -> mocking quote at the climax ("Hey, it's the toy guy. Did
  your frogs get hungry again?"). Doubter wins on screen first (rival finishes first, crowd switches to quiet trains).
  Implement as: `score_script` doubter: >= 3 escalating mockery beats, the 3rd within 20 % before the reveal.
- Karma ending 5/8: the doubter/rival suffers the failure the hero avoided, shown, never moralised.
  Implement as: planner beat BUTTON default = rival_fails (shot: rival + hook object), not hero_celebrates.
- Reveal = everyday analogy + mechanism in <= 3 sentences ("Ever blown on a bowl of soup?"; "a car can creep around a
  hairpin at five, but take it at 60 and it flips"). Railroad (31.5M) never explains at all: the picture does.
  Implement as: `lint` warn when the reveal span > 3 sentences or has no familiar-object comparison.
- Endings stop ON impact, often mid-clause, no aftermath: "...drops straight onto the pirates'" / "Just as the
  rival's cart hits the bottom of that perfect circle." 4/8 cut on the hit; 0/8 CTA, question or moral.
  Implement as: `direct()` payoff: last word = SFX hit frame, cut <= 6 frames after it; music does NOT end on a
  button (seam stays hidden on loop); `lint` CONFLICT with "last sentence <= 25 words": allow a fragment.
- Length CONFLICT: the 5 biggest are 59-65 s / 216-247 words; 39-45 s worked for one-mechanism stories (16M each);
  78 s flopped. Implement as: `plan.py` default 60 s (220-235 words), 40-45 s when the beat sheet has <= 1 escalation
  step; hard cap 70 s. Talk rate 3.3-3.85 w/s confirmed.
- True or plausible-true only: invented worlds underperform (602k vs 9.6M median); commenters catch fakes.
  Implement as: spec field `fact_source` required for story/explainer; `lint` fails when empty.
- Second-person premise ("you", "your boss") gave 14x comments. Implement as: planner offers a "you" variant of
  setup for relatable jobs/rules topics; `score_script` +5 when >= 4 "you" in setup.

## 3. Loop and rewatch
- Write the ending first; the last line should raise the question the first line answers, or feed into it
  grammatically (bridge loop). Last frame matches frame 0 (same set, angle, subject position).
  Implement as: `direct()` payoff hint `loop_to: shot1` -> renderer copies shot 1 camera + set for the last 0.5 s.
- Audio seam: narration may end mid-sentence, but music must keep playing under the cut; a dead music stop exposes
  the restart. Implement as: `mix.py` keeps the music bed to the last frame at full bed level, no fade-out > 4 f.

## 4. Sound design (cartoon timing)
- SFX lands on the frame the action becomes readable (contact/pose snap), not when it starts.
  Implement as: `sfx.py` anchors to `action.contact_frame`; `lint` warns when an SFX starts > 2 f before contact.
- Comedy SFX: fast attack, short tail; "if it feels lazy, shorten it before making it louder". Trim pre-transient
  silence to 0. Implement as: `sfx.py` trims leading silence < -45 dBFS, tail fade <= 8 f on pop/boing/impact.
- Anticipation riser 10-30 f BEFORE a gag (whistle, stretch, inhale) on the escalation peak only.
  Implement as: `direct()` adds one `riser` ending on the doubter's 3rd beat; counts against the interrupt budget.
- Silence sells the punchline: music duck to -inf for 0.3-0.8 s right after the mocking line or before the hit;
  awkward beats hold >= 1 s of room tone. Implement as: `music.py` `duck_gap` at doubter quote end and pre-reveal.
- Mickey-mousing (music hits on action) only on physical comedy beats; never under the reveal explanation, where the
  music must stay neutral. Implement as: `music.py` stingers allowed in escalation shots, banned in reveal span.

## 5. Captions
- Captions on vs off: 65 % vs 37 % completion (Zebracat 2025, Reels); 70-85 % of short-form watched muted (vendor).
  Word-by-word fade/pop: +6-11 % avg view duration in the one controlled test (Vidno, 60 videos x 3 styles);
  center-screen pop scored highest. Implement as: `captions.py` default 1-3 words per card, pop 3 f, keep our band.

## 6. Packaging
- Title is NOT the hook. Title names the object/mystery; hook names the act. Story-era titles 3-7 words, Title Case,
  no emoji, no hashtags. Winning templates:
  "The <Object> That <Verb>ed <Big Group>" (Jar/Empire 35.6M, Window/Gambling Law 16.3M);
  "Why <Group> <Did Odd Thing>" (Sailors/Storm Oil 17M, Cashiers/Lottery 10M; median of "Why" titles 9.8M);
  "How One <Small> Stopped <Big>" (Cart/Army 9.6M); "This <Shape/Thing> Saved <X>" (13.6M).
  Banned (flops): "How X Actually Works", "The Science Behind X", "Explained", abstract nouns ("Every Memory...").
  Implement as: new `studio.py package` writes title.txt from these templates + `lint` title rules
  (<= 50 chars, contains the hook's object noun, no word shared with the hook's first 5 words except the noun).
- Zack D. Films variant: literal visual description + 1 trailing emoji ("Cutting A Watermelon With Dental Floss",
  17M, 18k comments = 0.1 %); prediction titles ("Can A Fired Bullet Beat A Dropped Bullet" 13M, "Can You Solve This
  Matchstick Puzzle" 16M) pull debate comments. Implement as: `package --style zack` for explainer/what-if.
- Thumbnail: the feed shows an auto frame; search/channel/suggested show the chosen thumbnail (custom 1080x1920
  upload rolling out on desktop Studio 2026; else pick a frame). Implement as: `package` exports thumb.png = the
  hero frame (character + hook object, no caption) and logs its timestamp for frame selection.
- Hashtags: not needed for Shorts classification (vertical + <= 3 min decides); > 60 hashtags = all ignored.
  Implement as: `package` writes description: 1-line synopsis with one number + fact source + 2-3 topic hashtags,
  none in the title.
- Series: winners become "Levels of X" / part chains; link each Short's Related Video to the next Short or a long
  compilation (one link per Short; YouTube calls it the top Shorts -> long-form tool).
  Implement as: `package` writes related_video.txt (target id from the ledger) for the upload step.
- Cadence: 2-5 finished Shorts/week beats daily filler (RicksClips 1.9/week -> 11.8M avg/video).
  Implement as: planner caps the queue at 5/week per channel unless every spec passes hook >= 80.

## Sources
- https://support.google.com/youtube/answer/10059070 , https://support.google.com/youtube/answer/12942217
- https://samproof.tv/2025/03/28/youtube-is-changing-how-shorts-views-are-counted-heres-what-creators-need-to-know/
- https://www.relevantaudience.com/youtube/youtube-first-frame-view-count-24-august-2026/
- https://vidiq.com/blog/post/youtube-shorts-algorithm/ , https://unityfilms.net/youtube-shorts-analytics/
- https://growcreator.pro/blog/viewed-vs-swiped-away-youtube-shorts , https://monitoryt.com/blog/youtube-shorts-algorithm
- https://outlierkit.com/resources/youtube-shorts-algorithm/ , https://www.socialmediatoday.com/news/youtube-advice-for-shorts-creators-hashtags-algorithm/691835/
- https://www.fastcompany.com/91332000/how-youtube-shorts-is-taking-on-tiktok
- https://www.relevantaudience.com/youtube/youtube-shorts-original-content-reach-update/
- https://outlierkit.com/blog/youtube-updates-july-2026 , https://alternativeto.net/news/2025/7/youtube-updates-its-policy-to-demonetize-inauthentic-mass-produced-ai-generated-content
- https://tullie.ai/blog/youtube-semantic-ids-ctr-lift , https://arxiv.org/html/2306.08121v1
- https://quso.ai/research/youtube-shorts-length , https://piktochart.com/blog/how-long-youtube-shorts/
- https://falconvid.ai/blog/youtube-shorts-loop-ending , https://fliki.ai/blog/youtube-shorts-algorithm-explained
- https://sfxengine.com/blog/sound-effects-timing-in-comedy-videos , https://en.wikipedia.org/wiki/Mickey_Mousing
- https://vidno.ai/blog/animated-captions-youtube-videos , https://zellahq.com/blog/do-captions-get-more-views/
- https://vidiq.com/blog/post/youtube-shorts-custom-thumbnails/ , https://www.revid.ai/blog/youtube-shorts-hashtag
- https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide/
- https://www.creatorrecon.com/channel/ricksclips3000 , https://zackdfilms.fandom.com/wiki/Zack_D._Films
- yt-dlp captions/metadata: youtube.com/shorts/ VS1Z_Q-Klt8, 7xS87iActkU, 0m6G8pDtzNs, Mz72MuPgnGY, PL-Yro2meY4,
  eQR3pgMiUF0, QlDPMzGmYac, aD73kaL_PtY, NpRAk-5VKlo, t3OXkhlI6NQ; Zack: VOI9-Gx2EaY, bm6iRlDf1Rk, X4HlBBPM6l0.
