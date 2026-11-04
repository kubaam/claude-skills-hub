---
name: tradingagents-astock
description: Multi-agent equity research engine for China A-shares with fundamental, sentiment, and dragon-tiger analysis.
---

# TradingAgents-Astock: China A-Share Multi-Agent Research System

Deep multi-agent investment research framework specialized for China A-share equity markets (forked and enhanced from TauricResearch/TradingAgents).

## Key Architecture & Capabilities

### 1. 7 Specialized Analyst Roles
- **Market Analyst** (`tradingagents/agents/analysts/market_analyst.py`): Technical indicators, K-line patterns, volume-price divergence, trend channels.
- **Sentiment Analyst** (`tradingagents/agents/analysts/social_media_analyst.py`): Retail and social sentiment, retail momentum.
- **News Analyst** (`tradingagents/agents/analysts/news_analyst.py`): Financial news, corporate filings, regulatory disclosures.
- **Fundamentals Analyst** (`tradingagents/agents/analysts/fundamentals_analyst.py`): Balance sheets, income statements, cash flows, PE/PB, valuation metrics.
- **Policy Analyst** (`tradingagents/agents/analysts/policy_analyst.py`): Macroeconomic policies, national industry directives, CSRC regulatory actions.
- **Hot Money Tracker** (`tradingagents/agents/analysts/hot_money_tracker.py`): Longhu Bang (Dragon & Tiger list), institutional vs hot money seat attribution.
- **Lockup Watcher** (`tradingagents/agents/analysts/lockup_watcher.py`): Restricted share lockup expiry dates, selling pressure modeling.

### 2. Multi-Round Debate & Synthesis
- **Bull vs Bear Researcher Debate**: Autonomous iterative adversarial debate comparing upside opportunities against downside threats.
- **Risk Management Debate**: Neutral, conservative, and aggressive risk management perspectives.
- **Final Portfolio & Trade Decision**: Synthesizes reports into an actionable trading decision with position sizing and rationale.

### 3. Direct Zero-Dependency Data Layer
All data is pulled via direct HTTP/TCP protocols with no external database dependencies:
- **mootdx** (TCP port 7709): Real-time & historical OHLCV K-lines, F10 financial snapshots.
- **EastMoney (datacenter-web & push2)**: Dragon & tiger lists, lockup expiries, real-time Level-1 quotes, minute/daily fund flows.
- **Tencent Finance**: PE/PB, total market capitalization, float capitalization, turnover rates.
- **Sina Finance & 10jqka**: Financial statements, analyst consensus EPS, hot stock sector concepts.
- **Caixin / cls.cn**: Live macroeconomic and market flashes.

## Quick Start & Usage

### Running Analysis via Python API
```python
from tradingagents.graph.trading_graph import TradingAgentsGraph

config = {
    "llm_provider": "openai", # or "anthropic", "google", "deepseek", "minimax"
    "deep_think_llm": "gpt-4o", # or claude-3-7-sonnet, deepseek-chat
    "quick_think_llm": "gpt-4o-mini",
    "output_language": "Chinese", # or "English"
}

ta = TradingAgentsGraph(debug=True, config=config)
# Provide 6-digit A-share ticker (or Chinese company name) and analysis date
final_state, decision = ta.propagate("688017", "2026-05-12")
print(decision)
```

### Running Analysis via CLI
```bash
# In the skill directory or project:
python -m cli.main analyze 688017 --date 2026-05-12
```

### Launching Streamlit Interactive UI
```bash
streamlit run web/app.py
```
