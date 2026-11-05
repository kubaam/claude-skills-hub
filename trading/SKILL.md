---
name: trading
description: "Quantitative trading and execution engine: crypto/HFT execution, backtesting, swing trading, equity screeners (CANSLIM, VCP, PEAD), intraday ORB, Monte Carlo validation, Fractional Kelly risk gates, latency minimization, and zero-drift circuit breakers. Auto-use for any market, equity, crypto, strategy, or automated trading task."
---

# trading: Quantitative Execution, Edge Research & Strict Risk Gates

Systematic trading, market intelligence, algorithmic execution, and deterministic risk management across US Equities, Futures, and Crypto/HFT markets. Enforces strict mathematical risk barriers, latency minimization, and zero emotional drift.

Autonomous execution: select the module matching the strategy/asset class and read `modules/<module>/SKILL.md` (relative to this file). Never prompt for or wait on slash commands.

---

## 1. Strict Mathematical Risk Gates & Capital Preservation

Every strategy, automated bot, and discretionary setup MUST clear four mathematical risk gates before capital allocation:

### A. Fractional Kelly Criterion Position Sizing
Never risk capital without calculating mathematically optimal edge sizing:
$$f^* = \frac{p \cdot b - q}{b}$$
Where:
- $p = \text{Empirical Win Probability}$
- $q = 1 - p = \text{Loss Probability}$
- $b = \frac{\text{Average Win Size}}{\text{Average Loss Size}} = \text{Payoff Ratio}$

**Mandatory Hard Constraints**:
1. **Fractional Kelly**: Always scale by $0.25\times$ to $0.50\times$ (Quarter-to-Half Kelly) to mitigate parameter estimation error and fat-tailed distribution risk. Full Kelly leads to unacceptable geometric drawdown.
2. **Absolute Account Risk Ceiling**: Max risk per trade is hard-capped at **$1.0\%$ to $2.0\%$ of total liquid equity**, regardless of Kelly output.
3. **Correlation Cap**: Maximum total open risk across all correlated positions $\le 5.0\%$ of account equity.

### B. Monte Carlo Robustness Validation
Before live or paper execution, backtested strategies must undergo **10,000-session Monte Carlo resampling**:
- **Ruin Probability**: Probability of reaching account drawdown $\ge 25\%$ must be $< 0.01\%$.
- **Path Permutation**: Randomize trade order sequences, inject $\pm 25\%$ slippage variance, and deduct full exchange taker fees.
- **Out-of-Sample Metrics**: Must sustain $\text{Sharpe} > 1.5$, $\text{Sortino} > 2.0$, and $\text{Calmar} > 2.0$ across 95% of simulated distribution paths.

### C. Execution Latency Minimization & Orderbook Mechanics
- **Direct Streaming**: Hot paths must use persistent WebSockets (`aiohttp`, `websockets`) with sub-millisecond local parsing; poll-based REST is banned on execution loops.
- **Asynchronous Architecture**: Zero blocking calls in trade execution pipelines. Target tick-to-order turnaround ($t_{\text{recv}} \to t_{\text{submit}}$) $< 5\text{ms}$ on crypto exchanges.
- **Execution Venue Selection**: Match order type to urgency: passive post-only limit orders at top of book to capture maker rebates; aggressive IOC/FOK taker orders only on validated breakout triggers with strict slippage limits.

### D. Zero Emotional Drift & Automated Circuit Breakers
- **Atomic Bracket Orders**: Stop-loss and take-profit orders must be submitted **atomically** with the parent entry order (OCO/bracket). Mental stops are strictly prohibited.
- **Daily Loss Circuit Breaker**: If portfolio NAV drops by **$\ge 2.0\%$ in a single session**, all automated execution immediately halts, open orders are purged, intraday exposure is flattened, and trading is locked for 24 hours.
- **Losing Streak Lockout**: 3 consecutive losses on any single strategy triggers an automatic cooldown and invokes `drawdown-circuit-breaker` for structural review.
- **Time-Based Invalidation**: If price action fails to follow through within $N$ predefined bars (e.g., ORB setup stagnating past 60 minutes), the position is liquidated at market. Never hold a dead trade on hope.

---

## 2. Module Index

| Module | Use for |
|---|---|
| `algo-trading-crypto` | HFT crypto algorithmic trading, exchange APIs (Binance, Bybit, OKX), Solana DEX, orderbook microstructure, and execution loops. |
| `backtest-expert` | Systematic trading backtest development, robustness testing, slippage modeling, and bias prevention. |
| `breadth-chart-analyst` | Analyze market breadth charts, advance-decline lines, new highs/lows, and market participation metrics. |
| `breakout-trade-planner` | Generate Minervini-style breakout trade plans from VCP setups with risk management and bracket order sizing. |
| `canslim-screener` | Screen US growth stocks using William O'Neil's CANSLIM momentum, earnings, and volume methodology. |
| `contrarian-setup-gate` | Synthesize Jason Shapiro contrarian signals (COT crowding, news failure, price action) into trade setup status. |
| `cot-contrarian-detector` | Detect crowded speculative positioning in CFTC futures markets via COT reports for contrarian reversals. |
| `crypto-regime-analyzer` | Quantify crypto market regime (0-100 score) using public CoinGecko and Binance funding rate data. |
| `data-quality-checker` | Validate market analysis documents and data for instrument notation, price scale, and date consistency. |
| `dividend-growth-pullback-screener` | Screen high-quality dividend growth stocks experiencing temporary pullbacks with RSI oversold conditions. |
| `downtrend-duration-analyzer` | Analyze historical stock downtrend durations and generate interactive HTML correction histograms. |
| `drawdown-circuit-breaker` | Evaluate account drawdown circuit breakers and losing-streak cooldowns to manage daily risk limits. |
| `dual-axis-skill-reviewer` | Review and score skill files using deterministic structural tests and qualitative deep review standards. |
| `earnings-calendar` | Retrieve and summarize upcoming US stock earnings announcements using the Financial Modeling Prep (FMP) API. |
| `earnings-trade-analyzer` | Score post-earnings stocks (0-100) across gap size, trend, volume, and moving average alignments. |
| `economic-calendar-fetcher` | Fetch upcoming economic releases, central bank meetings, and macro indicators via FMP API. |
| `edge-candidate-agent` | Generate, prioritize, and export US equity long-side edge research tickets from market anomalies. |
| `edge-concept-synthesizer` | Synthesize detector tickets and hints into reusable edge concepts with invalidation rules. |
| `edge-hint-extractor` | Extract market observation edge hints and news reactions into structured hints.yaml files. |
| `edge-pipeline-orchestrator` | Orchestrate the end-to-end edge research pipeline from candidate detection to strategy export. |
| `edge-signal-aggregator` | Aggregate and rank multi-source edge signals into a weighted conviction dashboard with contradiction detection. |
| `edge-strategy-designer` | Convert edge concepts into parameterized strategy draft variants and candidate specifications. |
| `edge-strategy-reviewer` | Review trading strategy drafts for edge plausibility, sample size adequacy, execution realism, and overfitting. |
| `exposure-coach` | Synthesize breadth, regime, and institutional flow signals into net portfolio exposure and asset allocation bias. |
| `finviz-screener` | Convert natural language queries into FinViz stock screener filter URLs for technical and fundamental scans. |
| `ftd-detector` | Detect Follow-Through Day (FTD) signals to confirm market bottoms using William O'Neil's rule set. |
| `futures-position-sizer` | Calculate contract-based futures position sizes for index and commodity contracts with tick specs. |
| `fxmacrodata-calendar` | Fetch scheduled macroeconomic events and releases from FXMacroData for trade planning and event risk. |
| `ibd-distribution-day-monitor` | Track IBD-style distribution days for QQQ/SPY, 25-day cluster counts, and market risk levels. |
| `institutional-flow-tracker` | Track institutional ownership accumulation and distribution trends from SEC 13F filing data. |
| `kanchi-dividend-review-monitor` | Monitor dividend portfolios using Kanchi forced-review triggers (T1-T5) to flag dividend safety risks. |
| `kanchi-dividend-sop` | Apply Kanchi-style dividend investing SOP: PERxPBR valuation, dividend growth quality, and pullback entry levels. |
| `kanchi-dividend-us-tax-accounting` | US dividend taxation workflow: qualified vs ordinary dividends, 1099-DIV parsing, and tax-efficient asset location. |
| `macro-regime-detector` | Detect structural macro regimes (1-2 yr horizon) via cross-asset ratios, yield curves, and sector rotation. |
| `manifoldbt-backtester` | Execute declarative strategy specifications on OHLCV bars using the manifoldbt Rust backtesting engine. |
| `market-breadth-analyzer` | Calculate 0-100 market breadth health scores across advance-decline, participation, and momentum metrics. |
| `market-environment-analysis` | Comprehensive multi-asset market regime and environment analysis across global equities, bonds, and macro data. |
| `market-news-analyst` | Analyze market-moving news events, headlines, macroeconomic releases, and sector-level sentiment impacts. |
| `market-top-detector` | Evaluate market top probabilities using distribution days, leading stock deterioration, and defensive rotation. |
| `mt5-robot-tester` | Evaluate, test, and select MetaTrader 5 Expert Advisors (EAs) with robustness checks and forward validation. |
| `news-reaction-failure-analyzer` | Test whether a crowded market failed to react to favorable news (Jason Shapiro contrarian step 2). |
| `options-strategy-advisor` | Evaluate options strategies, Greeks, implied volatility surfaces, and multi-leg risk/reward profiles. |
| `pair-trade-screener` | Identify and analyze statistical arbitrage and pairs trading opportunities using cointegration and z-scores. |
| `parabolic-short-trade-planner` | Screen US stocks for parabolic exhaustion surges and generate short-trade plans with risk limits. |
| `pead-screener` | Screen post-earnings gap-up stocks for Post-Earnings Announcement Drift (PEAD) and pullback continuation setups. |
| `portfolio-manager` | Analyze brokerage holdings, asset allocation, concentration risk, and rebalancing recommendations via Alpaca. |
| `position-sizer` | Calculate risk-adjusted position sizes for equities based on portfolio risk tolerance, stop loss, and ATR. |
| `pre-trade-discipline-gate` | Pre-trade discipline checklist to block impulse, oversized, or regime-inconsistent trade executions. |
| `residual-edge-analyzer` | Decompose strategy returns into baseline factor beta versus true residual edge alpha. |
| `scenario-analyzer` | Evaluate multi-order 18-month economic scenarios from macro news headlines with bull/bear strategy reviews. |
| `sector-analyst` | Analyze US equity sector rotation, cyclical vs defensive positioning, and sector momentum cycles. |
| `signal-postmortem` | Log and evaluate post-trade outcomes for edge signals to detect false positives and optimize strategy weights. |
| `skill-designer` | Design new trading skills from structured idea specs (SKILL.md, references, scripts, tests). |
| `skill-idea-miner` | Mine Claude Code session logs for new trading skill ideas, score and backlog them. |
| `skill-integration-tester` | Validate multi-skill workflows: skill existence, inter-skill JSON contracts, handoff integrity. |
| `stanley-druckenmiller-investment` | Synthesize Druckenmiller top-down macro analysis: liquidity, central bank policy, and high-conviction asymmetry. |
| `stockbee-20pct-study` | Scan, catalog, and track outcomes of 20%+ daily momentum movers to build pattern model books. |
| `stockbee-episodic-pivot-analyzer` | Identify and analyze Stockbee Day 1 Episodic Pivot catalysts from surprise earnings and guidance changes. |
| `stockbee-exhaustion-hammer-screener` | Screen US stocks for Stockbee-style selling-exhaustion hammer reversal setups in downtrends. |
| `stockbee-momentum-burst-screener` | Screen US stocks for Stockbee-style 3-5 day momentum bursts, range contractions, and volume expansions. |
| `stockbee-setup-fluency-trainer` | Track forward MFE/MAE outcomes of momentum burst setups to build trade execution fluency. |
| `strategy-pivot-designer` | Diagnose backtesting parameter stagnation and propose structural strategy design pivots. |
| `swing-trading-stocks` | Algorithmic swing trading systems, equity market data integration, technical analysis, and risk management. |
| `technical-analyst` | Analyze price action charts, multi-timeframe trends, support/resistance levels, and chart patterns. |
| `theme-detector` | Detect and track emerging market themes, narrative lifecycles, and thematic stock baskets across sectors. |
| `trade-hypothesis-ideator` | Formulate testable, falsifiable quantitative trading hypotheses with clear invalidation criteria. |
| `trade-performance-coach` | Review trade journals, closed positions, win/loss metrics, and psychological discipline patterns. |
| `trader-alerts` | Day trading: price/stop/target/opening-bell alerts and NYSE clock from free Yahoo/Stooq quotes. |
| `trader-analyst` | Day trading: summarize what changed in a company's latest earnings from SEC EDGAR XBRL facts. |
| `trader-autopaper` | Day trading: fully automatic ORB paper trading on Alpaca (scan → entry → exit → Time Machine → size → risk → bracket order, 15:55 flatten); paper-only guard. |
| `trader-broker` | Day trading: render approved order tickets for the user's yes; never places orders itself (paper by default). |
| `trader-budget` | Day trading: size positions to account budget and max loss per trade; writes bracket orders. |
| `trader-entry` | Day trading: watch a setup bar by bar (5m) and say waiting/triggered for the entry. |
| `trader-exit` | Day trading: set stop, target and flat-by-close plan before entry. |
| `trader-memory-core` | Lifecycle management and trade journal tracking for investment theses from idea to postmortem. |
| `trader-news` | Day trading: track Yahoo RSS headlines and SEC 8-K filings for a watchlist, tagged by catalyst. |
| `trader-pelosi` | Track US House members' periodic transaction reports (PTR) from the House Clerk. |
| `trader-risk` | Day trading: PASS/BLOCK each order against max loss, daily loss, trade count, R:R, entry window, cash. |
| `trader-scanner` | Day trading: scan thousands of US charts for opening-range breakouts, flags, oversold bounces. |
| `trader-timemachine` | Day trading: Monte Carlo replay (10k sessions) plus historical re-runs of a setup before risking money. |
| `trading-skills-navigator` | Recommend the appropriate trading skills, workflows, and tools based on strategy and asset class. |
| `tradingagents-astock` | Multi-agent equity research engine for China A-shares with fundamental, sentiment, and dragon-tiger analysis. |
| `uptrend-analyzer` | Diagnose market health and equity exposure readiness using TraderMonty uptrend ratio indicators. |
| `us-market-bubble-detector` | Quantify equity bubble and valuation risk using historical sentiment, leverage, and valuation models. |
| `us-stock-analysis` | Fundamental and financial statement analysis for US stocks including valuation multiples and growth metrics. |
| `us-undervalued-growth-screener` | Screen profitable, growing US stocks trading at reasonable valuations using PEG and cash-flow screens. |
| `value-dividend-screener` | Screen undervalued US dividend-paying stocks with sustainable payout ratios and financial health scores. |
| `vcp-screener` | Screen US equities for Mark Minervini Volatility Contraction Patterns (VCP) with volume dry-ups. |
| `weekly-performance-digest` | Generate weekly trading performance reports summarizing win rates, R-multiples, and expectancy metrics. |

---

## 3. Environment & Execution Infrastructure

- **Python Runtime**: Execute module scripts exclusively using the dedicated virtual environment:
  `~/.claude/skills/trading/.venv/Scripts/python.exe`
  (Do not invoke system `python3` or Windows Store stubs. `PYTHONUTF8=1` is active).
  *Exception*: `tradingagents-astock` uses its own runtime at `modules/tradingagents-astock/.venv`.
- **Package Architecture**: Root is managed via uv (`pyproject.toml`, `uv.lock`); `skills/` is a junction to `modules/`. Execute commands like `python skills/<m>/scripts/x.py` from the bundle root.
- **Trader State Directory**: `trader-*` modules persist runtime state into `./trader/` in the active project directory.
- **SEC Filing Compliance**: SEC tools require compliant user agent format: `SEC_USER_AGENT="Name email"`.
- **Data Fallbacks**: FMP client automatically degrades to Yahoo Finance (`_yahoo_fallback.py`) upon 402/403 errors or quota limits. Disable via `FMP_YAHOO_FALLBACK=0`.
- **Domain Directives**: Refer to `rules/09-algo-trading-and-crypto-execution.md` for low-level socket protocol and safety constraints.
