---
name: swing-trading-stocks
description: Algorithmic swing trading systems, equity market data integration, technical analysis, and risk management.
---

# Swing Trading (Stocks/Equities)

Use this skill when developing algorithmic trading strategies, backtesting frameworks, or automated execution systems aimed at multi-day to multi-week holding periods (swing trading).

## Data & Broker Integration
- **Market Data APIs**: Leverage Polygon.io or Alpaca for historical OHLCV data, real-time websockets, and corporate actions (splits/dividends).
- **Execution**: Interactive Brokers (IBKR TWS API / ib_insync) or Alpaca for programmatic order routing.
- **Order Types**: Use trailing stops, bracket orders, and limit orders to define exact entry and exit criteria.

## Technical Analysis & Signal Generation
- **Indicators**: Implement momentum and trend-following indicators using `pandas-ta` or `TA-Lib` (e.g., SMA/EMA crossovers, RSI divergence, MACD, Bollinger Bands).
- **Pattern Recognition**: Automate detection of classical chart patterns (flags, pennants, head and shoulders, double bottoms).
- **Volume Analysis**: Incorporate Volume Weighted Average Price (VWAP) and On-Balance Volume (OBV) to confirm trend conviction.

## Backtesting & Risk Management
- **Frameworks**: Use `vectorbt` for lightning-fast vectorized backtesting across thousands of tickers, or `Backtrader` for event-driven simulation.
- **Position Sizing**: Implement the Kelly Criterion or fixed-fractional risk sizing (e.g., risk no more than 1-2% of total account equity per trade).
- **Metrics**: Optimize for Sharpe/Sortino ratios, maximum drawdown, and profit factor. Ensure proper train/test splits (Walk-Forward Optimization) to avoid curve fitting.
