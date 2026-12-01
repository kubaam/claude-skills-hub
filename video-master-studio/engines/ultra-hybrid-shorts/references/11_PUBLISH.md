# Publish package (merged from WhatIf, WarExplained, RobbiSkill, make-short, Rick's Clips, claude-shorts)

Deliver in this order, one at a time, only when the user asks for it:
1. **Title**: 5 options, 4-8 words, patterns "Why [normal thing] [is secretly weird]" / "The [object] That [impossible
   thing]" / a verb-first statement. No emoji, no ALL CAPS, no clickbait the video does not pay off.
2. **Description**: 2-3 sentences with the true fact behind the story and its source, then 3 hashtags incl. #Shorts.
3. **Thumbnail / cover frame idea**: one frame from the video (the hook image) with at most 3 words; the hero's face
   and the key object large.
Export settings (claude-shorts): the finish.py file (H.264, AAC 192k, +faststart, -14 LUFS) uploads fine to YouTube
Shorts, TikTok and Reels. If a platform re-compresses badly, re-run finish.py with `--reencode` (CRF 17).
Never upload or post for the user. Never claim "made with one prompt" or "fully automatic".
Nothing from the user's computer or identity in anything published (paths, user names, emails).
