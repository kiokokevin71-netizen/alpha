from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from alpha.models import AgentId, OrderIntent


@dataclass(frozen=True, slots=True)
class RiskConfig:
    max_open_positions: int
    max_positions_per_agent: int
    max_open_risk_account_currency: Decimal
    max_daily_drawdown_pct: Decimal
    max_peak_drawdown_pct: Decimal
    live_enabled: bool = False


@dataclass(frozen=True, slots=True)
class RiskSnapshot:
    open_positions_total: int
    open_positions_by_agent: dict[AgentId, int]
    projected_open_risk_account_currency: Decimal
    daily_drawdown_pct: Decimal
    peak_drawdown_pct: Decimal
    kill_switch_active: bool = False


@dataclass(frozen=True, slots=True)
class RiskDecision:
    approved: bool
    reason: str


class RiskGuardian:
    """Account-level gate. It may reject intents but never creates strategy signals."""

    def __init__(self, config: RiskConfig) -> None:
        self.config = config

    def evaluate(self, intent: OrderIntent, snapshot: RiskSnapshot, *, live: bool) -> RiskDecision:
        if snapshot.kill_switch_active:
            return RiskDecision(False, "Emergency kill switch is active")
        if live and not self.config.live_enabled:
            return RiskDecision(False, "Live execution is not enabled")
        if live and (
            self.config.max_open_risk_account_currency <= 0
            or self.config.max_daily_drawdown_pct <= 0
            or self.config.max_peak_drawdown_pct <= 0
        ):
            return RiskDecision(False, "Live risk limits are not configured")
        if snapshot.open_positions_total >= self.config.max_open_positions:
            return RiskDecision(False, "Portfolio position cap reached")
        if snapshot.open_positions_by_agent.get(intent.agent_id, 0) >= self.config.max_positions_per_agent:
            return RiskDecision(False, "Agent position cap reached")
        if live and snapshot.projected_open_risk_account_currency > self.config.max_open_risk_account_currency:
            return RiskDecision(False, "Aggregate open-risk budget would be exceeded")
        if live and snapshot.daily_drawdown_pct >= self.config.max_daily_drawdown_pct:
            return RiskDecision(False, "Daily drawdown limit reached")
        if live and snapshot.peak_drawdown_pct >= self.config.max_peak_drawdown_pct:
            return RiskDecision(False, "Peak drawdown limit reached")
        return RiskDecision(True, "Approved by account-level risk checks")
