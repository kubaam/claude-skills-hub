---
name: trading
description: "Quant trading: crypto/equity execution, backtests, screeners (CANSLIM, VCP, PEAD, ORB), Monte Carlo, Kelly sizing, risk gates. Use for any market or strategy task."
---

# trading: Quant Execution & Risk Gates

Systematic trading, execution, risk management (US Equities, Futures, Crypto). Strict mathematical risk barriers, zero emotional drift.

Select module matching strategy/asset: read `modules/<module>/SKILL.md`.

## 1. Mandatory Risk Gates

### A. Fractional Kelly Position Sizing
$f^* = \frac{p \cdot b - q}{b}$ where $p$ = win prob, $q$ = loss prob, $b$ = payoff ratio.

**Hard constraints**:
1. Scale by $0.25\times$ to $0.50\times$ Kelly (never full).
2. Max risk per trade: **1.0-2.0%** of total liquid equity.
3. Correlated positions total risk: **≤5.0%** of equity.

### B. Monte Carlo Validation
10,000-session resampling before live:
- Ruin prob (≥25% DD): **<0.01%**.
- Path permutation: ±25% slippage, full taker fees.
- Metrics: Sharpe >1.5, Sortino >2.0, Calmar >2.0 (95% paths).

### C. Execution
- WebSocket hot paths, tick-to-order <5ms (crypto).
- Passive post-only limits (maker rebates); aggressive IOC/FOK only on validated triggers with slippage limits.

### D. Circuit Breakers
- Bracket orders atomic (OCO). No mental stops.
- Daily loss: **≥2.0%** NAV drop → halt, purge, flatten, lock 24h.
- 3 consecutive losses → cooldown + `drawdown-circuit-breaker`.
- Time-based invalidation: liquidate dead setups at market.

## 2. Modules

| Module | Use |
|---|---|
| `algo-trading-crypto` | Crypto HFT, exchange APIs, DEX, orderbook. |
| `backtest-expert` | Backtest dev, robustness, slippage, bias. |
| `breadth-chart-analyst` | Market breadth, A-D lines, participation. |
| `breakout-trade-planner` | Minervini VCP breakouts, risk, brackets. |
| contrarian-setup-gate | contratrian-trade-planner | cot-contrarian-detector | crypto-regime-analyzer | data-quality-checker | dividend-growth-pullback-screener | downtrend-duration-analyzer | drawdown-circuit-breaker | earnings-calendar | earnings-trade-analyzer | economic-calendar-fetcher | edge-* (pipeline: candidate, concept, hint, signal, strategy, reviewer) | exposure-coach | finviz-screener | ftd-detector | futures-position-sizer | fxmacrodata-calendar | ibd-distribution-day-monitor | institutional-flow-tracker | kanchi-dividend-* | macro-regime-detector | manifoldbt-backtester | market-breadth-analyzer | market-environment-analysis | market-news-analyst | market-top-detector | mt5-robot-tester | news-reaction-failure-analyzer | options-strategy-advisor | pair-trade-screener | parabolic-short-trade-planner | pead-screener | portfolio-manager | position-sizer | pre-trade-discipline-gate | residual-edge-analyzer | scenario-analyzer | sector-analyst | signal-postmortem | stanley-druckenmiller-investment | stockbee-* (20pct, episodic, exhaustion, momentum, fluency) | strategy-pivot-designer | swing-trading-stocks | technical-analyst | theme-detector | trade-hypothesis-ideator | trade-performance-coach | trader-* (alerts, analyst, autopaper, broker, budget, entry, exit, memory-core, news, pelosi, risk, scanner, timemachine) | trading-skills-navigator | tradingagents-astock | uptrend-analyzer | us-market-bubble-detector | us-stock-analysis | us-undervalued-growth-screener | value-dividend-screener | vcp-screener | weekly-performance-digest |

## 3. Environment

Python: `~/.claude/skills/trading/.venv/Scripts/python.exe` (`PYTHONUTF8=1`). Exception: `tradingagents-astock` uses own .venv. Root: uv (`pyproject.toml`), `skills/` junction to `modules/` (untracked; recreate after clone: `New-Item -ItemType Junction -Path skills -Target modules`). Trader state: `./trader/`. SEC: `SEC_USER_AGENT="Name email"`. FMP degrades to Yahoo on 402/403. Domain rules: `rules/09-algo-trading-and-crypto-execution.md`.

All modules (full list): `MODULES.md`.
