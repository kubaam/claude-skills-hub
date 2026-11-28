---
name: backtesting-frameworks
description: Build robust backtesting systems for trading strategies with proper handling of look-ahead bias, survivorship bias, and transaction costs. Use when developing trading algorithms, validating strategies, or building backtesting infrastructure.
---

# Backtesting Frameworks

Build robust, production-grade backtesting systems that avoid common pitfalls and produce reliable strategy performance estimates.

## When to Use This Skill

- Developing trading strategy backtests
- Building backtesting infrastructure
- Validating strategy performance
- Avoiding common backtesting biases
- Implementing walk-forward analysis
- Comparing strategy alternatives

## Core Concepts

### 1. Backtesting Biases

| Bias             | Description               | Mitigation              |
| ---------------- | ------------------------- | ----------------------- |
| **Look-ahead**   | Using future information  | Point-in-time data      |
| **Survivorship** | Only testing on survivors | Use delisted securities |
| **Overfitting**  | Curve-fitting to history  | Out-of-sample testing   |
| **Selection**    | Cherry-picking strategies | Pre-registration        |
| **Transaction**  | Ignoring trading costs    | Realistic cost models   |

### 2. Proper Backtest Structure

```
Historical Data
      │
      ▼
┌─────────────────────────────────────────┐
│              Training Set               │
│  (Strategy Development & Optimization)  │
└─────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────┐
│             Validation Set              │
│  (Parameter Selection, No Peeking)      │
└─────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────┐
│               Test Set                  │
│  (Final Performance Evaluation)         │
└─────────────────────────────────────────┘
```

### 3. Walk-Forward Analysis

```
Window 1: [Train──────][Test]
Window 2:     [Train──────][Test]
Window 3:         [Train──────][Test]
Window 4:             [Train──────][Test]
                                     ─────▶ Time
```

## Pick an open-source engine before writing one

| Need | Engine | Install | License (check before shipping code) |
|---|---|---|---|
| Test one idea in a few lines of Python | backtesting.py (kernc/backtesting.py) | `uv pip install backtesting` | AGPL-3.0 |
| Sweep thousands of parameter variations at once (NumPy/Numba) | vectorbt (polakowo/vectorbt) | `uv pip install vectorbt` | Apache-2.0 + Commons Clause |
| Ready-made crypto bot: strategies, hyperopt, dry-run, exchanges via ccxt | freqtrade (freqtrade/freqtrade) | docs: freqtrade.io (Docker or `setup.ps1`) | GPL-3.0 |
| Stocks, futures, options, one code path backtest → paper → live (C#/Python) | QuantConnect Lean (QuantConnect/Lean) | `uv tool install lean` (Lean CLI, needs Docker locally) | Apache-2.0 |
| Production event-driven engine, nanosecond clock, Rust core + Python API | NautilusTrader (nautechsystems/nautilus_trader) | `uv pip install nautilus_trader` | LGPL-3.0 |

Rules: start with backtesting.py or vectorbt for research, move to freqtrade/Lean/Nautilus only when an edge survives walk-forward and costs. Claude builds and backtests; live keys, deposits and live switches stay with the user (no trade execution by Claude). Engine defaults hide fees and slippage: set both explicitly in every run.

## Detailed worked examples and patterns

Detailed sections (starting with `## Implementation Patterns`) live in `references/details.md`. Read that file when the navigation summary above is insufficient.

## Best Practices

### Do's

- **Use point-in-time data** - Avoid look-ahead bias
- **Include transaction costs** - Realistic estimates
- **Test out-of-sample** - Always reserve data
- **Use walk-forward** - Not just train/test
- **Monte Carlo analysis** - Understand uncertainty

### Don'ts

- **Don't overfit** - Limit parameters
- **Don't ignore survivorship** - Include delisted
- **Don't use adjusted data carelessly** - Understand adjustments
- **Don't optimize on full history** - Reserve test set
- **Don't ignore capacity** - Market impact matters
