# Rule 09: Algorithmic Trading & High-Frequency Crypto Execution

## 1. Centralized Exchange (CEX) Gateways & L2/L3 Orderbooks
- **Delta Orderbook Reconstruction:** Maintain local bids and asks dictionaries, apply initial depth snapshot, stream depth deltas via WebSocket, and continuously verify sequential update IDs (`lastUpdateId` / `u` / `U`).
- **Low-Latency Signing:** Use optimized HMAC-SHA256 request signing routines with pre-allocated byte buffers and microsecond-precision timestamps.
- **Connection Resilience:** Implement async WebSocket listeners with ping/pong keep-alive, automatic reconnection with exponential backoff and randomized jitter, and rate-limit tracking via response headers (`x-mbx-used-weight`, `ratelimit-remaining`).

## 2. Solana DEX & On-Chain Execution (RPC & MEV)
- **Dynamic Compute Budget:** Always compute and inject dynamic compute unit prices (`ComputeBudgetProgram.set_compute_unit_price`) based on network priority fee percentiles, and set strict compute unit limits (`set_compute_unit_limit`) to optimize packet size.
- **Jito MEV Bundles:** Route private transactions through Jito Block Engine endpoints (`https://mainnet.block-engine.jito.wtf/api/v1/bundles`) with tip instructions to ensure frontrun-protected, atomic block inclusion.
- **Jupiter API v6 Integration:** Quote fetching, versioned transaction deserialization, client-side signing with Ed25519 keypairs, and non-blocking submission.

## 3. EVM Smart Contract & Web3 Execution
- **Dynamic Gas Pricing:** Implement EIP-1559 dynamic fee calculation (`maxFeePerGas = baseFee * 2 + maxPriorityFeePerGas`).
- **Non-Standard ERC20 Handling:** Pre-approve exact amounts or handle non-standard tokens (e.g. USDT requiring reset to 0 before changing allowance).
- **Mempool & Private RPCs:** Route transactions through MEV-protected RPC endpoints (Flashbots Protect, Titan) to prevent sandwich attacks.

## 4. Execution Algorithms & Risk Management
- **Order Slicing:** Implement TWAP and VWAP algorithmic order execution to minimize slippage and market footprint.
- **Liquidation Defenses:** Real-time margin ratio monitoring, cross-margin balance shields, and automated risk-off triggers.
