# ALPHA — Four-Agent XAUUSD Trading System

ALPHA is a modular research and execution framework for four independent strategies trading HFM XAUUSD through MetaTrader 5.

> **Current status: architecture scaffold / research mode.** Live order placement is intentionally disabled. No strategy has been validated as profitable and no live-trading readiness is implied.

## Four independent agents

| ID | Agent | Strategy | Operating scope |
|---|---|---|---|
| A1 | Barchart Intelligence | Options Greeks + futures/spot basis intelligence | Scheduled session analysis; execution on HFM XAUUSD |
| A2 | MSNR Storyline | D1/H1 storyline, H4 levels/rejection, M30 confirmation | Continuous scanning |
| A3 | MSNR Apex | Structural apex and pending-limit execution hypothesis | Continuous scanning |
| A4 | M15 Liquidity | Sweep of previous M15 high/low followed by measurable rejection | Continuous scanning |

Each agent owns its own signal state, basket, magic number, order intents, trade ledger, TP/SL policy and performance metrics. Agents do not require agreement from one another and may generate opposing signals. The account must support hedging before opposing positions can be opened.

## Architecture

```mermaid
flowchart TB
  MD[Market data adapters] --> A1[Barchart intelligence]
  MD --> A2[MSNR storyline]
  MD --> A3[MSNR apex]
  MD --> A4[M15 liquidity]
  A1 --> RG[Shared account risk guardian]
  A2 --> RG
  A3 --> RG
  A4 --> RG
  RG --> EX[MT5 execution adapter]
  EX <--> MT5[HFM MT5 / XAUUSD]
  MT5 --> PM[Position reconciliation]
  PM --> L1[A1 ledger]
  PM --> L2[A2 ledger]
  PM --> L3[A3 ledger]
  PM --> L4[A4 ledger]
  PM --> UI[Monitoring dashboard]
```

The shared guardian enforces account-level safety only. It must not merge signals or introduce cross-agent consensus.

## Position limits

- Maximum 2 open trades per agent basket.
- Maximum 8 open ALPHA positions across four agents.
- Eight positions is a count ceiling, **not** a monetary risk budget.
- Aggregate exposure, margin, daily drawdown and peak drawdown limits must be explicitly configured before any execution is armed.
- Every agent has a unique MT5 magic number and independent basket identity.
- Stops may tighten but must never be loosened.
- Profit protection is intended to activate at 50% of that agent's configured basket TP; the lock and trailing formula remain configurable and must be validated.

## Safety and release policy

1. Research/backtest and paper-trading modes are the default.
2. Live execution remains disabled until broker contract details, account mode, risk limits, order semantics and strategy rules are verified.
3. Reject stale or missing market data, invalid symbol specifications, excessive spread, insufficient margin and duplicate order intents.
4. Reconcile broker positions against the local ledger; never assume an order succeeded merely because it was submitted.
5. Provide a shared emergency kill switch that blocks new entries and supports a separately reviewed flatten procedure.
6. Model transaction costs, spread, commission, slippage, rejected orders and pending-order expiry in backtests.
7. Keep each strategy's results separate; do not combine them to hide a failing agent.

## Unresolved specifications — must be settled before meaningful backtests

- Barchart data provider, four session definitions, publication/quote latency, futures contract selection and Greek data licensing.
- Exact MSNR definitions for A/V levels, gaps, OCL, RBS/SBR freshness, and the structural apex algorithm.
- Exact M15 wick rejection threshold, sweep buffer, invalidation and stop placement.
- Per-agent risk budget, aggregate account risk budget, daily/peak drawdown thresholds, spread ceilings and margin reserve.
- HFM symbol mapping, account hedging/netting mode, volume constraints, filling modes and server timezone.

Do not invent these values. Store them in reviewed configuration and record the source for each value.

## Development

Python 3.11+ is the intended research/runtime baseline. The MT5 adapter is isolated so strategy and backtest tests can run without a terminal connection.

See `docs/IMPLEMENTATION_SPEC.md` for the component contract and `config/example.toml` for deliberately non-live configuration.
