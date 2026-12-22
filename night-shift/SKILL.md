---
name: night-shift
description: "Hand over a big job, read the report in the morning. Long unattended feature-by-feature work."
disable-model-invocation: true
---

Fill each [BRACKET] from the conversation or the arguments. Ask me for any that are still missing before you start.

Work on this alone for as long as it takes: [THE JOB].
1. Make a new git branch. Write PROGRESS.md and features.json, where every feature starts as "passes": false, with a check you can run yourself.
2. Take one feature at a time: build it, run its check, flip it to true only if the check passed, commit, write one line in PROGRESS.md.
3. If something is unclear, take the safe default and write it under "Decisions for the morning". If you are stuck after 3 tries, write down why and move on.
4. Stay in this project folder. No deploys, no payments, no messages to people, no deleting what you did not make.
5. Stop when every feature passes or only blocked ones are left. Leave me: what works, what is blocked, how to run it, what to look at first.
