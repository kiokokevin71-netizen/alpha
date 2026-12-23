# ALPHA implementation specification

## 1. Design invariants

- Four strategy agents are independent decision-makers: A1 Barchart, A2 MSNR Storyline, A3 MSNR Apex, A4 M15 Liquidity.
- Every order intent is tagged with agent ID, unique magic number, basket ID, strategy version, signal timestamp and idempotency key.
- One agent cannot mutate another agent's basket or trade state.
- Shared services may reject risk-increasing actions but may not create, reverse or modify strategy signals.
- Default mode is research. Demo execution may auto-arm on deployment after all preflight checks pass. Live execution never auto-arms.

## 2. Deployment and arming policy

Deployment modes are RESEARCH, DEMO and LIVE. The deployment controller must run preflight before opening the execution gate.

### Automatic demo arming
When `auto_arm_demo_on_deploy = true`, the controller automatically arms demo execution only when all checks pass:
- MT5 terminal connected and account identity verified;
- broker identity matches HFM;
- account is confirmed demo, not merely assumed from a config label;
- hedging mode verified (the four agents may produce opposing positions);
- HFM XAUUSD symbol and contract specifications verified;
- quote is fresh and spread is within an explicitly configured maximum;
- aggregate/per-agent risk limits are present and valid;
- emergency kill switch is clear;
- reconciliation has completed with no unexplained broker positions or orders.

Any failed, missing, stale or indeterminate check leaves execution DISARMED. A process restart or redeployment must repeat preflight; it must never restore an old armed state from disk.

### Live execution
Live mode is fail-closed and cannot be auto-armed by deployment. It requires a separate explicit operator authorization after a release review, account identity verification, reviewed risk budgets, successful demo acceptance tests and reconciliation. Setting `live_enabled = true` alone is insufficient.

### Runtime safeguards
- Any critical connection loss, stale quote, spread breach, account mismatch, reconciliation discrepancy, risk breach or kill-switch activation blocks new entries and transitions execution to HALTED/DISARMED.
- Existing-position management and emergency risk reduction remain available where broker connectivity permits.
- Arming is not a strategy-readiness claim. Agents with incomplete signal logic must emit no orders.

## 3. Component boundaries

### Strategy layer
Each agent consumes normalized market data and emits immutable signal/order-intent objects. It does not call MT5 directly.

### Risk guardian
Validates proposed intents against per-agent caps, aggregate eight-position cap, aggregate open-risk and margin budgets, daily and peak drawdown limits, symbol, spread, quote freshness, account state, kill switch and duplicate-intent registry. Risk limits are mandatory, not guessed.

### Execution adapter
Owns broker-specific symbol resolution, volume normalization, order submission, modification, cancellation and result parsing. It distinguishes submitted, accepted, partially filled, filled, rejected and unknown outcomes.

### Reconciliation
Periodically compares broker positions/orders with agent-owned ledger entries. Unknown positions are quarantined for operator review; never silently assign them to an agent.

### Ledger and telemetry
Append-only UTC events record deployment preflight, arm/disarm, signal, risk decision, order request, broker response, fill, modification, close and reconciliation discrepancy.

## 4. Agent contracts

### A1 — Barchart Intelligence
Scheduled analysis ahead of configured sessions. Inputs may include options Greeks, futures prices and synchronized XAUUSD spot quotes. Futures basis is `futures_price - spot_price`; convert futures levels using `spot_equivalent_level = futures_level - basis`. Only synchronized quotes for the correct futures expiry are valid. Greeks are features, not standalone proof of direction. Execution is HFM XAUUSD only.

### A2 — MSNR Storyline Confirmation
Candidate workflow: D1/H1 storyline → fresh H4 support/resistance → H4 rejection → M30 directional confirmation → entry. Freeze precise A/V, gap, OCL, RBS/SBR and freshness definitions before backtesting. Neutral/ambiguous storyline means no trade.

### A3 — MSNR Apex Limit
Independent MSNR implementation: HTF storyline → fresh H4 level → deterministic structural-apex identification → rejection/breakout validation → limit price, expiry and invalidation. Apex geometry and exact limit-price formula must be frozen before implementation. No look-ahead.

### A4 — M15 Liquidity
Use previous completed M15 high/low; monitor current candle using live ticks. A sweep alone is insufficient; require measurable retreat from swept extreme. Previous-low sweep/rejection may produce buy; previous-high sweep/rejection may produce sell. Threshold, buffer, stop and invalidation must be defined before trading.

## 5. Basket and trade management

Each agent has a unique magic number, at most one active basket and at most two trades in that basket, independent TP/adaptive SL/ledger and separate P&L/statistics. Portfolio ceiling is eight positions, not a monetary risk budget.

Profit protection is intended to activate at 50% of configured expected basket TP. Lock percentage and trailing formula remain explicit configuration items. Stops may tighten only, never loosen.

## 6. Backtest protocol

Use timestamped HFM XAUUSD data and broker specs. Model bid/ask, spread, commission, swap, slippage, latency, partial fills, rejects and pending expiry. Use causal calculations, chronological development/validation/out-of-sample splits and walk-forward tests. Report per-agent expectancy in R, profit factor, Sharpe, drawdown, win rate, average R, trade count, exposure and costs; also portfolio overlap, correlation and concurrent exposure. No promotion to live from in-sample results alone.

## 7. Acceptance criteria

- Tests prove independent agent ownership, unique magic numbers and fail-closed deployment arming.
- Demo auto-arm succeeds only when every preflight check passes.
- Live deployment never auto-arms.
- Guardian rejects unconfigured risk, stale data, duplicate intents, over-cap baskets and aggregate risk breaches.
- Stop manager rejects stop loosening.
- Reconciliation detects unknown/missing broker positions.
- Replay is deterministic for a fixed data/config/version tuple.
- Strategy agents are not enabled for real orders until their rules are frozen, implemented and tested.
