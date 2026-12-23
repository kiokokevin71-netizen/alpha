from datetime import datetime, timezone
from decimal import Decimal

from alpha.models import AgentId, OrderIntent, Side
from alpha.risk import RiskConfig, RiskGuardian, RiskSnapshot


def make_intent(agent: AgentId = AgentId.MSNR_STORYLINE) -> OrderIntent:
    return OrderIntent(
        agent_id=agent,
        magic_number=41002,
        basket_id="basket-test",
        idempotency_key="intent-001",
        symbol="XAUUSD",
        side=Side.BUY,
        created_at_utc=datetime.now(timezone.utc),
        strategy_version="test",
        requested_volume=Decimal("0.01"),
    )


def make_snapshot(**overrides) -> RiskSnapshot:
    values = dict(
        open_positions_total=0,
        open_positions_by_agent={},
        projected_open_risk_account_currency=Decimal("1"),
        daily_drawdown_pct=Decimal("0"),
        peak_drawdown_pct=Decimal("0"),
    )
    values.update(overrides)
    return RiskSnapshot(**values)


def guardian() -> RiskGuardian:
    return RiskGuardian(RiskConfig(
        max_open_positions=8,
        max_positions_per_agent=2,
        max_open_risk_account_currency=Decimal("100"),
        max_daily_drawdown_pct=Decimal("2"),
        max_peak_drawdown_pct=Decimal("5"),
        live_enabled=False,
    ))


def test_fourth_agent_can_be_evaluated_independently():
    decision = guardian().evaluate(make_intent(AgentId.M15_LIQUIDITY), make_snapshot(), live=False)
    assert decision.approved


def test_portfolio_cap_blocks_ninth_position():
    decision = guardian().evaluate(
        make_intent(),
        make_snapshot(open_positions_total=8),
        live=False,
    )
    assert not decision.approved
    assert decision.reason == "Portfolio position cap reached"


def test_per_agent_cap_is_two():
    decision = guardian().evaluate(
        make_intent(),
        make_snapshot(open_positions_by_agent={AgentId.MSNR_STORYLINE: 2}),
        live=False,
    )
    assert not decision.approved
    assert decision.reason == "Agent position cap reached"


def test_kill_switch_blocks_new_entries():
    decision = guardian().evaluate(make_intent(), make_snapshot(kill_switch_active=True), live=False)
    assert not decision.approved


def test_live_mode_is_disabled_by_default():
    decision = guardian().evaluate(make_intent(), make_snapshot(), live=True)
    assert not decision.approved
    assert decision.reason == "Live execution is not enabled"
