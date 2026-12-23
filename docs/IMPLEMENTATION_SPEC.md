# ALPHA implementation specification

## 1. Design invariants

- Four strategy agents are independent decision-makers.
- Agent IDs are stable: `A1_BARCHART`, `A2_MSNR_STORYLINE`, `A3_MSNR_APEX`, `A4_M15_LIQUIDITY`.
- Every order intent is tagged with agent ID, unique magic number, basket ID, strategy version, signal timestamp and idempotency key.
- One agent cannot mutate another agent's basket or trade state.
- Shared services may reject risk-increasing actions but may not create, reverse or modify strategy signals.
- Default mode is research. The live adapter must refuse to start unless an explicit live-enable flag and validated account configuration are present.

## 2. Component boundaries

### Strategy layer
Each agent consumes normalized market data and emits immutable signal/order-intent objects. It does not call MT5 directly.

### Risk guardian
Validates proposed intents against:
- per-agent position and basket caps;
- aggregate ALPHA position cap (8);
- configured aggregate open-risk and margin budgets;
- daily and peak drawdown limits;
- symbol, spread, quote freshness and trading-session constraints;
- account state, kill switch and duplicate-intent registry.

Risk limits are mandatory configuration, not hard-coded guesses. Until configured, the guardian fails closed for live execution.

### Execution adapter
Owns broker-specific symbol resolution, volume normalization, order submission, modification, cancellation and result parsing. It must distinguish submitted, accepted, partially filled, filled, rejected and unknown outcomes.

### Reconciliation
Periodically compares broker positions/orders with agent-owned ledger entries. Unknown positions are quarantined for operator review; never silently assign them to an agent.

### Ledger and telemetry
Append-only events record signal creation, risk decision, order request, broker response, fill, modification, close and reconciliation discrepancy. All timestamps are UTC internally with broker timestamp retained separately.

## 3. Agent contracts

### A1 — Barchart Intelligence
Scheduled analysis ahead of configured sessions. Inputs may include options Greeks, futures prices and synchronized XAUUSD spot quotes. Futures basis is:

`basis = futures_price - spot_price`

`spot_equivalent_level = futures_level - basis`

Only use synchronized quotes for the correct futures expiry. Reject stale/mismatched data. Greeks are features, not standalone proof of reversal or breakout. All execution is on HFM XAUUSD.

### A2 — MSNR Storyline Confirmation
Candidate workflow: D1/H1 storyline → fresh H4 support/resistance → H4 rejection → M30 directional confirmation → entry. The precise A/V, gap, OCL, RBS/SBR and freshness definitions must be frozen in a versioned rulebook before backtesting. Neutral/ambiguous storyline means no trade.

### A3 — MSNR Apex Limit
Independent MSNR implementation. Candidate workflow: HTF storyline → fresh H4 level → deterministic structural-apex identification → rejection/breakout validation → limit price, expiry and invalidation. Apex definition and exact limit-price formula are currently unresolved. No look-ahead: only information available at decision time may be used.

### A4 — M15 Liquidity
Use the previous completed M15 candle's high and low. Monitor the current candle using live ticks. A sweep alone is insufficient: require a measurable retreat from the swept extreme to establish rejection. Previous-low sweep plus lower-side rejection may produce a buy setup; previous-high sweep plus upper-side rejection may produce a sell setup. Threshold, buffer, stop and invalidation are configurable and remain unresolved. Do not label an incomplete candle's developing wick as a completed candle wick.

## 4. Basket and trade management

Each agent has:
- unique magic number;
- at most one active basket;
- at most two trades in that basket;
- independent TP, adaptive SL and ledger;
- separate realized/unrealized P&L and performance metrics.

Profit protection target: activate when basket profit reaches 50% of configured expected basket TP. The percentage of profit to lock and trailing rule must be explicitly configured. Stop updates must be monotonic in protection: a long stop may only rise; a short stop may only fall. Never loosen a stop.

## 5. Backtest protocol

- Use identical timestamped HFM XAUUSD data and broker specifications where comparisons require it.
- Model bid/ask, spread, commission, swap where relevant, slippage, latency, partial fills, rejected orders and pending-order expiry.
- Avoid look-ahead and survivorship bias; signal calculations must be causal.
- Split development, validation and untouched out-of-sample periods chronologically.
- Run walk-forward tests and stress spread/slippage assumptions.
- Report each agent separately: net expectancy in R, profit factor, Sharpe, max drawdown, win rate, average R, trade count, exposure time, costs and rejected/expired order rates.
- Also report portfolio-level overlap, correlation, aggregate drawdown and worst-case concurrent exposure.
- No agent is promoted to live based on in-sample performance alone.

## 6. Operational states

`DISABLED → RESEARCH → PAPER → LIVE_ARMED`

Live arming requires explicit operator action, validated configuration, verified account identity/mode, broker symbol checks, risk limits and successful preflight. Any critical reconciliation or safety failure transitions to `HALTED` and blocks new entries.

## 7. Acceptance criteria

- Unit tests prove agent isolation and unique magic-number ownership.
- Guardian rejects unconfigured live risk, stale data, duplicate intents, over-cap baskets and aggregate risk breaches.
- Stop manager rejects any loosening modification.
- Reconciliation detects unknown/missing broker positions.
- Backtest replay is deterministic for a fixed data/config/version tuple.
- Live execution tests are conducted on demo first; no live trading until a separate release review.
