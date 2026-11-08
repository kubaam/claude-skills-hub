---
name: delegate
description: "Offload bulk low-judgment reading or drafting (>300 lines: files, logs, diffs, pages, transcripts, boilerplate) to free models via cheap-llm, then verify. Never secrets or final judgment."
---

# Delegate to free worker models

Claude orchestrates, worker executes bulk, Claude verifies.

`cheap-llm "<brief>" [-f file]... [--stdin] [-s "<role>"] [-t smart|fast|reliable|balanced] [--json] [--max-tokens N] [-o out] [--feedback "<errors>" --previous prev.txt]`

Result → stdout (fence stripped), footer → stderr (model/tokens). Exit 2 = all failed → do yourself. Inputs >9k auto map-reduced. Worker code on Windows: short dir (`mktemp -d /c/Users/jakub/AppData/Local/Temp/dlgXXXX`).

## When

**Delegate**: High-volume, checkable: logs, >300-line files, summaries, extraction (`--json`), drafts (tests, docs, commits), second-opinion scans.

**Don't**: Short tasks, judgment (architecture, security, trading), secrets/private data.

## Privacy: hard rule

Free tiers may log or train on prompts. Never send: `.env` files, API keys, tokens, passwords, cookies, private keys, wallet/exchange data, personal data of the user or others, private chats/emails. Redact first (`sed`/grep out lines) or don't delegate. Public content, open-source code and the user's non-secret project code are fine.

## Writing the brief (advanced prompting)

The worker is a ~20-120B model with no context. Brief it like a contractor:
1. **Role** in `-s`: expertise + hard rules ("Senior Python 3.12 engineer. Strict typing, no `Any`. Never invent APIs; if unsure write NOT IN INPUT.").
2. **Goal**: one sentence of what the result is for.
3. **Exact deliverable + format**: schema, sections, max length, language. Prefer `--json` with an explicit schema for anything you will parse.
4. **Constraints**: what to ignore, what must be quoted verbatim (numbers, identifiers, line numbers), what to do when information is missing.
5. **One short example** of the output shape when the format is unusual.
6. **Decompose**: split big jobs into several narrow calls (per file / per question) instead of one vague mega-prompt; run independent calls in parallel (multiple Bash calls in one message).
7. Tier: `smart` (default) for reasoning/code; `fast` for summaries and extraction.

## Verify and fix (mandatory before using any output)

Treat output as an untrusted draft:
- **Facts/extraction**: spot-check at least 2-3 claims against the source with Grep/Read (numbers, names, line refs). Any mismatch → rerun with `--feedback`, or redo that part yourself.
- **Code**: run it - typecheck, lint, tests. Never paste unrun worker code into the user's project.
- **JSON**: the tool validates syntax; you validate the schema and values.
- **Summaries**: check it answers the actual question and flags "not in input" rather than filling gaps.

Fix loop (max 2 worker retries, then fix it yourself):
```bash
cheap-llm "<same brief>" -f src.py -o draft.py
# run tests → failure output
cheap-llm "<same brief>" -f src.py --previous draft.py --feedback "pytest: test_leap_year failed: expected 29 got 28 ..." -o draft.py
```
Small defects (a wrong import, a typo, one bad line): fix directly with Edit instead of re-prompting.

## Reporting

When delegation shaped the result, mention it in one line (e.g. "log triage by gpt-oss-120b via cheap-llm, verified against 3 stack traces"). If the worker output was wrong and you fixed or replaced it, say so. Never present unverified worker output as fact.

## Troubleshooting

- `all backends failed`: check the router `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3001/` (should be 200). It autostarts at logon via `Startup\FreeLLMAPI.lnk` → `~/freellmapi/start-hidden.vbs`; start it the same way with `wscript.exe C:\Users\jakub\freellmapi\start-hidden.vbs`. Log: `~/freellmapi/server.log`.
- More capacity/models: the user adds provider keys in the dashboard (http://localhost:3001 → Keys); `auto:*` uses them automatically.
- Junk answers (1B models, llama-guard, "syntax errors" that are not there): `auto:smart` walks every enabled model by intelligence, so when strong ones hit 429 it falls to tiny/guard/LoRA models. 2026-10-28: 70 such models (aihorde, guard/safety, LoRA, <=4B, ctx <16k) were switched off for auto routing via `fallback_config.enabled=0` in `~/freellmapi/server/data/freeapi.db` (backup `freeapi.db.before-junk-off-*`); new catalog rows default to on, so repeat if junk returns. Cloudflare free tier is 10k neurons/day and `routing_decision_model` is a Cloudflare model, so under strategy `decision` the router falls back to Balanced after it runs out. Groq is 8k TPM: keep at most ~4 parallel cheap-llm jobs and `--chunk-chars 9000`.
- Avoid model `fusion`: with few providers its judge leaks reasoning into the answer.
- Router config truth (2026-10-28): `~/freellmapi/freellmapi.config.json` is re-applied on every boot (keys, routing strategy, model enable flags, fallback rows) — edit it, not only the DB/dashboard, or a restart reverts you. Strategy `smartest` (the `decision` strategy burned Cloudflare's 10k daily neurons). Provider timeouts in `.env` (`PROVIDER_TIMEOUT_<PLATFORM>`): 120s NVIDIA/Kilo/OVH/OpenRouter, 60s Groq/Cloudflare; fallback budget setting 150s; cheap-llm waits 300s. Client cancels after ≥60s count as timeouts in scoring. LLM7 is keyless (minimax-m2.7, gpt-oss:20b, nemotron-3-nano); its answers may carry `<think>` blocks, which cheap-llm strips.
- Default chunk is 9000 chars: Groq's ITPM counts input + max_tokens, larger chunks hit 413.
- Router tests: `cd ~/freellmapi/server && npx vitest run --pool=forks src/__tests__`; the 2-3 `fallback-loop-hedge` timing tests flake under full-suite load and pass alone.
