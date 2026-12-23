from alpha.deployment import (
    DeploymentChecks,
    ExecutionMode,
    deployment_arm_decision,
)


def valid_checks(**overrides):
    values = dict(
        mt5_connected=True,
        account_verified=True,
        broker_matches_hfm=True,
        account_is_demo=True,
        hedging_mode_verified=True,
        xauusd_symbol_verified=True,
        quote_is_fresh=True,
        spread_within_limit=True,
        risk_limits_configured=True,
        margin_sufficient=True,
        reconciliation_clean=True,
        kill_switch_clear=True,
    )
    values.update(overrides)
    return DeploymentChecks(**values)


def test_verified_demo_auto_arms_on_deployment():
    result = deployment_arm_decision(
        ExecutionMode.DEMO, valid_checks(), auto_arm_demo_on_deploy=True
    )
    assert result.armed


def test_demo_stays_disarmed_if_any_preflight_check_fails():
    result = deployment_arm_decision(
        ExecutionMode.DEMO,
        valid_checks(mt5_connected=False),
        auto_arm_demo_on_deploy=True,
    )
    assert not result.armed
    assert "MT5 is not connected" in result.reasons


def test_unreconciled_broker_positions_block_auto_arm():
    result = deployment_arm_decision(
        ExecutionMode.DEMO,
        valid_checks(reconciliation_clean=False),
        auto_arm_demo_on_deploy=True,
    )
    assert not result.armed
    assert "Broker reconciliation has unresolved discrepancies" in result.reasons


def test_live_never_auto_arms():
    result = deployment_arm_decision(
        ExecutionMode.LIVE,
        valid_checks(account_is_demo=False),
        auto_arm_demo_on_deploy=True,
        live_enabled=True,
    )
    assert not result.armed
    assert "Live execution requires a separate manual arm authorization" in result.reasons


def test_research_mode_never_arms():
    result = deployment_arm_decision(
        ExecutionMode.RESEARCH, valid_checks(), auto_arm_demo_on_deploy=True
    )
    assert not result.armed


def test_demo_auto_arm_can_be_disabled():
    result = deployment_arm_decision(
        ExecutionMode.DEMO, valid_checks(), auto_arm_demo_on_deploy=False
    )
    assert not result.armed
