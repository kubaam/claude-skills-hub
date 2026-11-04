---
name: ig-reel
description: >-
  Write an Instagram Reel from a raw idea - hook options off 26 formulas, the
  spoken script, the on-screen text, a timed beat sheet and the linted caption -
  in the user's own voice, scored and shipped in one run with no questions.
  Use whenever the user wants a Reel, a short-form video script, a hook, a
  voiceover, "make a reel about X", "what should I say in this video", or is
  about to record and does not have the first line yet.
argument-hint: "<idea> [--len 30] [--kw \"search term,search term\"]"
allowed-tools: Bash(python:*), Bash(mkdir:*), Read, Write, Edit, Glob
---

# ig-reel

Turns one raw idea into a finished Reel package - hooks, script, on-screen
cards, beat sheet, caption - in **one command, fully automatic**.

## Autopilot contract

`/ig-reel <idea>` runs start to finish without stopping. These rules override
anything below that says "ask" or "show the user and wait".

- **Never ask a question. Never wait for "yes".** Make the call yourself, note
  it in one line in the receipt, keep going.
- **Thin idea:** do not ask what happened. Write the reel on what you were
  given and put `{{your number}}` / `{{client}}` wherever a true fact is
  missing. List every placeholder in the receipt.
- **No idea given** (`/ig-reel` alone): take the next unused position from
  `voice.md` "My positions", else the top formula row in `swipe.md` that is not
  in `log.md` yet. If none of those files exist, print the usage line from
  `argument-hint` and stop. That is the only stop.
- **No voice.md:** write in plain, fast, first-person spoken English and say
  "voice: default (no voice.md)" in the receipt. Do not request reels.
- **Length** defaults to 30s, **search terms** default to the two phrases a
  person would type to find this topic. Pick them yourself.
- **Logging is automatic.** Append to `log.md` at the end, no confirmation.
- **Never publish.** No posting tools, no browser, no Instagram API, even if a
  connector offers one. The output is files and a copy-ready block.
- **Never fabricate.** Placeholders, not invented metrics, clients or outcomes.

## The run

Paths: `IG = ~/.claude/instagram`, `TOOLS = ~/.claude/skills/instagram/modules/ig-reel`.
Everything below is one turn of work.

**1. Load context, silently.** Read whichever exist: `IG/voice.md`,
`IG/swipe.md` (from `/ig-viral`, beats the defaults here), `IG/log.md` (do not
repeat a hook formula used in the last 3 entries), and always
`TOOLS/hooks.json` (26 formulas: template, example, on-screen line, purpose,
how it gets ruined).

**2. Make the work folder.** `IG/reels/YYYY-MM-DD-<slug>/` where slug is 3-5
words of the idea, lowercase, hyphenated. If it exists, add `-2`, `-3`.

**3. Write three files there.**

- `hooks.txt` - three spoken hooks, one per line, on **three different
  formulas** that genuinely fit. 5-12 words each, a number or a name in each,
  no greeting, no "stop scrolling".
- `script.txt` - one beat per line, **line 1 is the strongest hook verbatim**.
  Rules the gate enforces, so write to them the first time:
  - Every line 10 words or fewer (a beat over 4s fails at 165 wpm).
  - **Vary hard:** about 60% of lines 3-4 words, the rest 9-10 words. The
    human-score panel splits on line breaks and ignores 1-2 word lines, so
    one sentence per line, never a sentence wrapped across lines, never a
    2-word line.
  - A digit, a mid-line capitalised name or a price in at least every third
    line. Spelled-out numbers ("one") and `{{placeholders}}` do not count, so
    write true numbers as digits ("1 change", "day 1").
  - At least 3 contractions (I'd, won't, that's) and talk as I / you. Without
    them the VOICE check fails even when everything else passes.
  - Plain spoken words. One idea for the whole reel.
  - The last line repeats a word from the hook (the loop) and carries the one
    ask: comment a keyword, save it, or follow.
- `caption.txt` - Job A (the reel carries the hook): line 1 is the ask or the
  context in under 125 characters, 2-4 short paragraphs carrying the search
  terms as plain phrases, one ask, 3-5 specific hashtags on the last line.
  No links. No `#viral #fyp #explorepage`.

**4. Run the gate.** One command checks all of it:

```bash
python -X utf8 ~/.claude/skills/instagram/modules/ig-reel/reel.py "<work folder>" --target <len> --keywords "<term>,<term>"
```

It runs hookscore, humanize, detect, beats and the caption linter, writes
`script.clean.txt` and `caption.clean.txt`, and prints `READY` (exit 0) or
`FIX` (exit 1) with every blocking problem listed.

**5. Loop until READY, max 4 rounds.** Fix every line under
`FIX BEFORE SHIPPING` by editing `hooks.txt` / `script.txt` / `caption.txt`
(never the `.clean` files), then re-run. Typical fixes:

| gate message | fix |
| --- | --- |
| hook under 50 / dealbreaker | three new hooks, different formulas |
| line 1 must be the top hook | make line 1 the top-ranked hook verbatim |
| BURSTINESS low | split a 6-7 word line into a 3-word and a 10-word line |
| Beat(s) N run past 4s | cut that line to 10 words or split it |
| Beats N-M nothing concrete | put a number, name or price in one of them |
| No loop | end on a word from the hook |
| over target | cut the words it names |
| structural tell | rewrite that sentence, keep the meaning |
| caption SEARCH TERMS | put the missing phrase in a body sentence |

After round 4, ship anyway and list what is still open under `open:` in the
receipt. Warnings are decided, not fixed: one line each in the receipt.

**6. Write `reel.md`** in the work folder: the hook ranking, the final script
(from `script.clean.txt`), the on-screen cards, the beat sheet with timecodes,
the final caption (from `caption.clean.txt`) and the receipt.

**7. Log it.** Append one line to `IG/log.md` (create with a `# reel log`
header if missing):
`- YYYY-MM-DD | <formula name> | <hook line> | <work folder name> | <READY or FIX>`

**8. Print the result** in this order and end the turn:

1. The script in a fenced block, exactly the `script.clean.txt` text.
2. On-screen cards with timings (see below).
3. The caption in a fenced block, exactly the `caption.clean.txt` text.
4. The receipt:

```
REEL READY
hook:       #5 Time Collapse, 86 STRONG (beat #3 The Steal 80, #1 Cost Confession 71)
length:     24.1s across 11 beats at 165 wpm (target 25s)
on-screen:  6 cards
humanizer:  script 79 PASS, 2 artefacts stripped
caption:    READY, 3 hashtags, ask: comment CONTRACT
voice:      voice.md
fill in:    {{your number}} x1
open:       none
rounds:     2
files:      ~/.claude/instagram/reels/2026-10-26-proposal-time-template/
```

Nothing is posted. The user shoots it and pastes the caption.

## The shape

A Reel is decided in the first two seconds and kept by the next five.

```
0:00 - 0:02   HOOK        the claim. Spoken line and on-screen line, written
                          separately. Motion in the first frame, not a static face.
0:02 - 0:07   THE STAKE   why this matters to the person watching. One line.
0:07 - ...    THE BODY    one idea per beat, and the frame changes every beat.
LAST 3s       THE PAYOFF  deliver what the hook promised, then the single ask.
LAST LINE     THE LOOP    echo one word from the hook so the replay lands clean.
```

Length: 15 to 45 seconds is the working range. Reels run to 3 minutes and
almost nobody should use it. Under 7 seconds the loop counts inflate and
nothing else does.

## On-screen text is a separate script

Write it separately, every time. It is read before it is heard.

- **Six words or fewer per card.** It is being read at arm's length by someone
  who is not listening yet.
- **The hook card is up at frame 1**, not after a beat of silence.
- **Keep it inside the safe zone.** On a 1080x1920 frame, nothing above y=230
  or below y=1440, and keep the right 230 pixels clear. The interface sits on
  top of everything outside that box: the caption, the action rail, the audio
  strip.
- **Never put the hook where the caption sits.** That is the bottom of the
  frame and it is covered.
- **Burn in captions for the body.** Most people watch muted first.

## Rules that make the difference

- **One idea per Reel.** If the idea has two, write the stronger one and name
  the second as the next reel in the receipt.
- **Numbers over adjectives.** "4,200 dollars" beats "a lot". Unknown number:
  `{{your number}}`, never an invented one.
- **Cut the intro.** No greeting, no "in this video", no name, no logo sting.
  The video starts at the sentence you would normally reach at second six.
- **Change the frame every beat.** A static shot for 8 seconds is where people
  leave, and the beat gate flags it.
- **One ask at the end.** Comment a keyword, save it, or follow. One.
- **Do not write a script around a trending audio the user cannot use.** If the
  idea needs the user's own voice, say so in the receipt.

## The individual tools

`reel.py` calls these. Run one directly only to debug a single stage.

```bash
python -X utf8 ~/.claude/skills/instagram/modules/ig-reel/hookscore.py hooks.txt         # rank hook options
python -X utf8 ~/.claude/skills/instagram/modules/ig-reel/hookscore.py --hook "one line" # score a single one
python -X utf8 ~/.claude/skills/instagram/modules/ig-reel/beats.py script.txt --target 30
```

## Example

```
/ig-reel we cut proposal time from 5 hours to 20 minutes with one template
```

```
HOOKS  (scored)
  86  STRONG  #5  Time Collapse   "Proposals used to take me five hours. Twenty minutes now."
                                  on screen: 5 HOURS -> 20 MIN
  71  STRONG  #1  Cost Confession "I billed four hours a week for formatting. For two years."
                                  on screen: 2 YEARS WASTED
  54  OK      #9  The Steal       "Steal the proposal template that did it."
                                  on screen: STEAL THIS

Shooting #5: the ratio is believable, it reads in one glance on screen,
and the number is yours.
```
