---
name: algo-trading-crypto
description: HFT crypto algorithmic trading, exchange APIs (Binance, Bybit, OKX), Solana DEX, orderbook microstructure, and execution loops.
---

# Algorithmic Trading & High-Frequency Crypto Execution

This skill provides production-ready architectures, sub-millisecond event loops, orderbook reconstruction, and multi-venue execution strategies across centralized (CEX) and decentralized (DEX) platforms.

---

## 1. Centralized Exchange (CEX) Gateways

### Binance / Bybit WebSocket Real-Time L2 Orderbook
- **Connection Management:** Async WebSocket with ping/pong keep-alive, auto-reconnection with exponential backoff and jitter.
- **Delta Orderbook Reconstruction:** Maintain local bids and asks dictionaries, apply initial depth snapshot, stream depth deltas, and continuously verify sequential update IDs (`lastUpdateId` / `u` / `U`).

### High-Speed HMAC-SHA256 Signing
```python
import hmac
import hashlib
import time
from urllib.parse import urlencode

def sign_request(secret_key: str, params: dict) -> dict:
    params['timestamp'] = int(time.time() * 1000)
    query_string = urlencode(params)
    signature = hmac.new(
        secret_key.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    params['signature'] = signature
    return params
```

---

## 2. Solana DEX & On-Chain Execution (RPC & MEV)

### High-Priority Transaction Routing
- **Compute Unit Price:** Set `ComputeBudgetProgram.set_compute_unit_price(micro_lamports)` dynamically based on network congestion.
- **Compute Unit Limit:** Set `ComputeBudgetProgram.set_compute_unit_limit(units)` to the exact simulation estimate to minimize transaction size and compute penalties.
- **Jito MEV Bundles:** Send signed transactions to Jito Block Engine endpoints (`https://mainnet.block-engine.jito.wtf/api/v1/bundles`) with a tip instruction directed to random Jito tip accounts to prevent frontrunning and ensure guaranteed block inclusion.

### Jupiter Swap API v6 Pipeline
1. Quote Request: `GET https://quote-api.jup.ag/v6/quote?inputMint=...&outputMint=...&amount=...&slippageBps=50`
2. Swap Transaction: `POST https://quote-api.jup.ag/v6/swap` with user public key, wrap/unwrap SOL, and dynamic compute budget.
3. Local Signing: Deserialize transaction bytes into VersionedTransaction, sign with private key, and serialize.
4. Broadcast: Submit via non-staked RPC nodes or Jito bundle engine.

---

## 3. EVM Smart Contract & Web3 Execution

### Zero-Allowance Race Condition Defenses
- Pre-approve exact amounts or handle non-standard ERC20 tokens (`USDT` requires setting allowance to 0 before setting a new value).
- Use `eth_estimateGas` with 15-20% safety headroom for volatile state transactions.
- Implement EIP-1559 dynamic fee calculation (`maxFeePerGas = baseFee * 2 + maxPriorityFeePerGas`).

---

## 4. Execution Algorithms & Risk Management

- **VWAP / TWAP Slicing:** Slice large orders into time-weighted or volume-weighted child orders to minimize market impact and adverse selection.
- **Position Health & Liquidation Shield:** Calculate maintenance margin thresholds in real time; implement auto-deleveraging or stop-market liquidation defenses.
