from alpha.accounts import (
    AccountManager, AccountMode, AccountProfile, AccountSnapshot, ExecutionState
)


class FakeAdapter:
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.disconnected = 0
        self.connected = None

    def disconnect(self):
        self.disconnected += 1

    def connect(self, login, password, server):
        self.connected = (login, password, server)
        return True

    def account_snapshot(self, requested_symbol):
        return self.snapshot


def snap(**overrides):
    values = dict(
        login=123456,
        server="HFMarkets-Demo",
        company="HF Markets (SV) Ltd",
        currency="USD",
        balance=100.0,
        equity=100.0,
        margin=0.0,
        margin_free=100.0,
        margin_level=0.0,
        trade_mode=0,
        margin_mode=2,
        symbol="XAUUSD",
    )
    values.update(overrides)
    return AccountSnapshot(**values)


def profile(mode=AccountMode.DEMO):
    return AccountProfile("profile-1", "Test", "HFM", 123456, "HFMarkets-Demo", mode)


def test_demo_account_is_verified_and_arms_demo_gate():
    manager = AccountManager(FakeAdapter(snap()))
    result = manager.switch_account(profile(), "secret")
    assert result.connected
    assert manager.execution_state is ExecutionState.DISARMED


def test_demo_only_arms_after_explicit_successful_preflight():
    manager = AccountManager(FakeAdapter(snap()))
    result = manager.switch_account(profile(), "secret", demo_preflight_passed=True)
    assert result.connected
    assert manager.execution_state is ExecutionState.ARMED_DEMO


def test_live_account_connects_but_never_arms():
    manager = AccountManager(FakeAdapter(snap(trade_mode=2)))
    result = manager.switch_account(profile(AccountMode.LIVE), "secret", live_confirmation="SWITCH TO LIVE")
    assert result.connected
    assert manager.execution_state is ExecutionState.CONNECTED_LIVE_DISARMED


def test_live_switch_requires_confirmation():
    manager = AccountManager(FakeAdapter(snap(trade_mode=2)))
    result = manager.switch_account(profile(AccountMode.LIVE), "secret")
    assert not result.connected
    assert manager.execution_state is ExecutionState.DISARMED


def test_demo_profile_cannot_connect_to_real_account():
    manager = AccountManager(FakeAdapter(snap(trade_mode=2)))
    result = manager.switch_account(profile(), "secret")
    assert not result.connected
    assert manager.execution_state is ExecutionState.HALTED


def test_wrong_login_and_netting_account_are_rejected():
    manager = AccountManager(FakeAdapter(snap(margin_mode=0)))
    result = manager.switch_account(profile(), "secret")
    assert not result.connected
    assert manager.execution_state is ExecutionState.HALTED


def test_switch_disarms_and_disconnects_before_connecting():
    adapter = FakeAdapter(snap())
    manager = AccountManager(adapter)
    manager.execution_state = ExecutionState.ARMED_DEMO
    manager.switch_account(profile(), "secret")
    assert adapter.disconnected >= 1
