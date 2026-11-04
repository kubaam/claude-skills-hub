---
name: trading
description: "Trading toolkit: crypto/HFT execution, backtesting, swing trading, screeners (CANSLIM, VCP, PEAD, value), intraday day trading (ORB scan, entry/exit, Monte Carlo replay, order tickets), breadth/regime, earnings and macro calendars, position sizing, risk gates, journaling, edge research. Auto-use for any market, stock, crypto, strategy or trading-bot task. Read SKILL.md index."
---

# trading

Pick the module that matches the task and read `modules/<module>/SKILL.md` (relative to this file).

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

Python: run module scripts with `~/.claude/skills/trading/.venv/Scripts/python.exe` (all module deps installed; never `python3`, it is the Windows Store stub). `PYTHONUTF8=1` is set in Claude settings. Exception: `tradingagents-astock` has its own `modules/tradingagents-astock/.venv`. The bundle root is a uv project (`pyproject.toml`, `uv.lock`) and `skills/` is a junction to `modules/`, so upstream commands like `python skills/<m>/scripts/x.py` work with cwd = bundle root. `trader-*` modules write state into `./trader/` of the current project; SEC tools need `SEC_USER_AGENT="Name email"`.

- FMP free keys: 402 on many symbols (QQQ, indexes), 403 on legacy /api/v3, 250 calls/day. The 21 `fmp_client.py` copies fall back to Yahoo (`_yahoo_fallback.py`) for quote/historical once every FMP endpoint fails; `FMP_YAHOO_FALLBACK=0` disables. Screener universes, calendars and fundamentals still need FMP quota or a paid tier.

## Domain rules

- `rules/09-algo-trading-and-crypto-execution.md`

Also: `skillsets/` (YAML definitions used by the modules above).

Also: `workflows/` (YAML definitions used by the modules above).
