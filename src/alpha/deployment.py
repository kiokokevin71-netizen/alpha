from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ExecutionMode(StrEnum):
    DEMO = "demo"
    LIVE = "live"
    RESEARCH = "research"


@dataclass(frozen=True, slots=True)
class DeploymentChecks:
    mt5_connected: bool
    account_verified: bool
    broker_matches_hfm: bool
    account_is_demo: bool
    hedging_mode_verified: bool
    xauusd_symbol_verified: bool
    quote_is_fresh: bool
    spread_within_limit: bool
    risk_limits_configured: bool
    margin_sufficient: bool
    reconciliation_clean: bool
    kill_switch_clear: bool


@dataclass(frozen=True, slots=True)
class ArmDecision:
    armed: bool
    mode: ExecutionMode
    reasons: tuple[str, ...]


def deployment_arm_decision(
    mode: ExecutionMode,
    checks: DeploymentChecks,
    *,
    auto_arm_demo_on_deploy: bool,
    live_enabled: bool = False,
) -> ArmDecision:
    """Fail-closed deployment gate. Only verified demo can auto-arm."""
    failures: list[str] = []
    required = {
        "MT5 is not connected": checks.mt5_connected,
        "Trading account identity is not verified": checks.account_verified,
        "Connected broker is not HFM": checks.broker_matches_hfm,
        "XAUUSD symbol is not verified": checks.xauusd_symbol_verified,
        "Market quote is stale or unavailable": checks.quote_is_fresh,
        "Spread is outside the configured limit": checks.spread_within_limit,
        "Risk limits are missing or invalid": checks.risk_limits_configured,
        "Free margin or margin level is insufficient": checks.margin_sufficient,
        "Broker reconciliation has unresolved discrepancies": checks.reconciliation_clean,
        "Emergency kill switch is active": checks.kill_switch_clear,
        "Hedging account mode is not verified": checks.hedging_mode_verified,
    }
    failures.extend(message for message, passed in required.items() if not passed)

    if mode is ExecutionMode.RESEARCH:
        failures.append("Research mode cannot arm execution")
    elif mode is ExecutionMode.LIVE:
        if not live_enabled:
            failures.append("Live execution has not been explicitly enabled")
        failures.append("Live execution requires a separate manual arm authorization")
    elif mode is ExecutionMode.DEMO:
        if not checks.account_is_demo:
            failures.append("The verified account is not a demo account")
        if not auto_arm_demo_on_deploy:
            failures.append("Automatic demo arming is disabled")

    return ArmDecision(
        armed=(mode is ExecutionMode.DEMO and not failures),
        mode=mode,
        reasons=tuple(failures) if failures else ("All demo deployment checks passed",),
    )
