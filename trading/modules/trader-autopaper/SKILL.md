---
name: trader-autopaper
description: "Fully automatic ORB day trading on an Alpaca PAPER account: scans, checks entry, plans exit, replays in the Time Machine, sizes, risk-checks, approves the ticket and places bracket orders without asking; flattens bot positions at 15:55 ET. Paper only, live is refused."
---

# trader-autopaper

Standing approval (user, 2026-11-03): paper orders are placed without a per-order "yes". Live trading is never automated.

## Guards (hard, in code)
- Base URL is fixed to `https://paper-api.alpaca.markets`; `ALPACA_PAPER` must be `true`; the key must be a paper key (`PK…`); `trader/config.json` must say `"paper": true`.
- Long bracket orders only (stop + target attached), entries 09:45–15:30 ET, `max_trades_per_day` from config.
- A trade needs: entry `triggered`, Time Machine `avg_R > 0` in both the 10,000 replays and the history (≥ 10 triggered sessions), last price within 0.25R of the planned entry, trader-risk `PASS`, ticket.py approval.
- `flatten` touches only symbols the bot placed today (from `trader/state/autopaper.jsonl`).

## Run
State lives in `~/trading-paper/trader/` (config copied from the trader defaults). Keys come from env or `~/.claude/settings.json` env.

```bash
PY=~/.claude/skills/trading/.venv/Scripts/python.exe
$PY ${CLAUDE_SKILL_DIR}/modules/trader-autopaper/autopaper.py selftest
$PY ${CLAUDE_SKILL_DIR}/modules/trader-autopaper/autopaper.py status
$PY ${CLAUDE_SKILL_DIR}/modules/trader-autopaper/autopaper.py tick     # trade or flatten by the NY clock
```

Scheduled as Windows task `TraderAutopaper` (Mon–Fri, every 5 min 14:30–22:30 local) via `~/trading-paper/tick.cmd`; output in `~/trading-paper/tick.log`. Universe: `liquid.txt` (60 liquid US tickers), change with `--symbols FILE`.

## Daily research (task `TraderResearch`, Mon–Fri 14:00 local)
`daily_research.py` writes `~/trading-paper/reports/<date>/summary.md`. It covers breadth, uptrend, market-top, FTD, IBD, macro, the economic and earnings calendars, PEAD, earnings trades, momentum burst, VCP (liquid.txt), and the exposure coach.

Free fallbacks used when the FMP free key runs out:
- Yahoo: prices and quotes
- Nasdaq: the earnings calendar, plus market cap (used as the profile)
- ForexFactory: the macro calendar
- SEC EDGAR XBRL: income statements and profile (CANSLIM)
- Finviz: institutional ownership
- GitHub datasets CSV: S&P 500 constituents

Both tasks: WakeToRun, StartWhenAvailable, and they run on battery power.
