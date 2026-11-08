---
name: delegate
description: "Use for offload bulk low-judgment reading or drafting (>300 lines: files, logs, diffs, pages, transcripts, boilerplate) to free models via cheap-llm, then verify. Never secrets or final judgment."
---

# Delegate to free worker models

Claude orchestrates, worker executes bulk, Claude verifies.

`cheap-llm "<brief>" [-f file]... [--stdin] [-s "<role>"] [-t smart|fast|reliable|balanced] [--json] [--max-tokens N] [-o out] [--feedback "<errors>" --previous prev.txt]`

Result → stdout (fence stripped), footer → stderr (model/tokens). Exit 2 = all failed → do yourself. Inputs >9k auto map-reduced. Worker code on Windows: short dir (`mktemp -d /c/Users/jakub/AppData/Local/Temp/dlgXXXX`).

## When

**Delegate**: High-volume, checkable: logs, >300-line files, summaries, extraction (`--json`), drafts (tests, docs, commits), second-opinion scans.

**Don't**: Short tasks, judgment (architecture, security, trading), secrets/private data.

## Privacy

Never send: `.env`, keys, tokens, passwords, cookies, wallet/exchange data, personal data. Redact or don't delegate. Public content, open-source, user's non-secret code OK.

## Brief

Worker = ~20-120B, no context. Brief like contractor:
1. Role `-s`: expertise + hard rules ("Python 3.12. Strict typing. Never invent APIs; if unsure NOT IN INPUT").
2. Goal (one sentence), deliverable + format (schema, `--json` for parsing), constraints (quote verbatim, handle missing).
3. Example if unusual format. Decompose big → narrow calls (parallel).
4. Tier: `smart` (code/reasoning), `fast` (summaries/extraction).

## Verify

Treat as untrusted:
- Facts: spot-check 2-3 claims (Grep/Read). Mismatch → `--feedback` or redo.
- Code: run (typecheck, lint, test). Never paste unrun.
- JSON: validate schema/values.
- Summaries: check answers question, flags "not in input".

Fix loop (max 2 retries, then you fix):
```bash
cheap-llm ... -o draft.py
# test fails
cheap-llm ... --previous draft.py --feedback "pytest: ..." -o draft.py
```
Small defects: Edit directly.

Report when used: "log triage by gpt-oss-120b, verified vs 3 traces". Never unverified output as fact.

## Troubleshoot

- All failed: `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3001/` (should be 200). Autostart: `Startup\FreeLLMAPI.lnk` or `wscript C:\Users\jakub\freellmapi\start-hidden.vbs`. Log: `~/freellmapi/server.log`.
- Junk answers (1B/guard/LoRA): 70 models disabled `fallback_config.enabled=0` in `~/freellmapi/server/data/freeapi.db`. Groq 8k TPM: max ~4 parallel, `--chunk-chars 9000`.
- Config: `~/freellmapi/freellmapi.config.json` re-applied on boot. Strategy `smartest`. Timeouts: 120s NVIDIA/Kilo/OVH, 60s Groq/Cloudflare, 300s client.
