---
name: bug-hunt
description: "The cause, not another patch on top. Use when something is broken and needs a reproduced root cause, minimal fix and test."
---

Fill each [BRACKET] from the conversation or the arguments. Ask me for any that are still missing before you start.

Something is broken: [WHAT I DID, WHAT I EXPECTED, WHAT HAPPENED].
1. Make it happen again first and show me the exact error. If you can't, tell me what you need.
2. List up to 3 possible causes and test each one with something I can see: a log line, a test, a smaller example.
3. Name the one real cause in plain words before you change any code.
4. Make the smallest fix, then write a test that fails without it.
5. Look for the same mistake in the rest of the project and list the places.
