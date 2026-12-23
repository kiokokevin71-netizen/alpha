from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class AccountMode(StrEnum):
    DEMO = "DEMO"
    LIVE = "LIVE"


class ExecutionState(StrEnum):
    DISARMED = "DISARMED"
    ARMED_DEMO = "ARMED_DEMO"
    CONNECTED_LIVE_DISARMED = "CONNECTED_LIVE_DISARMED"
    HALTED = "HALTED"


@dataclass(frozen=True, slots=True)
class AccountProfile:
    profile_id: str
    label: str
    broker: str
    login: int
    server: str
    mode: AccountMode


@dataclass(frozen=True, slots=True)
class AccountSnapshot:
    login: int
    server: str
    company: str
    currency: str
    balance: float
    equity: float
    margin: float
    margin_free: float
    margin_level: float
    trade_mode: int
    margin_mode: int
    symbol: str


class MT5Port(Protocol):
    def connect(self, login: int, password: str, server: str) -> bool: ...
    def disconnect(self) -> None: ...
    def account_snapshot(self, requested_symbol: str) -> AccountSnapshot: ...


@dataclass(frozen=True, slots=True)
class SwitchResult:
    connected: bool
    execution_state: ExecutionState
    message: str
    snapshot: AccountSnapshot | None = None


class AccountManager:
    """Owns one active MT5 account. Every switch disarms before reconnecting."""

    MT5_DEMO = 0
    MT5_REAL = 2
    MT5_RETAIL_HEDGING = 2

    def __init__(self, adapter: MT5Port) -> None:
        self._adapter = adapter
        self.active_profile: AccountProfile | None = None
        self.snapshot: AccountSnapshot | None = None
        self.execution_state = ExecutionState.DISARMED

    def disconnect(self) -> None:
        self.execution_state = ExecutionState.DISARMED
        self.snapshot = None
        self.active_profile = None
        self._adapter.disconnect()

    def switch_account(
        self,
        profile: AccountProfile,
        password: str,
        *,
        live_confirmation: str = "",
        demo_preflight_passed: bool = False,
        auto_arm_demo_on_deploy: bool = True,
    ) -> SwitchResult:
        # Fail closed first: never carry an armed state across an account switch.
        self.execution_state = ExecutionState.DISARMED
        self.snapshot = None
        self.active_profile = None
        self._adapter.disconnect()

        if not password:
            return SwitchResult(False, self.execution_state, "Password is required.")
        if profile.mode is AccountMode.LIVE and live_confirmation != "SWITCH TO LIVE":
            return SwitchResult(False, self.execution_state, "Live switch confirmation did not match.")

        try:
            connected = self._adapter.connect(profile.login, password, profile.server)
            if not connected:
                return SwitchResult(False, self.execution_state, "MT5 connection failed.")
            snapshot = self._adapter.account_snapshot("XAUUSD")
        except Exception as exc:
            self._adapter.disconnect()
            return SwitchResult(False, ExecutionState.HALTED, f"Account verification failed: {exc}")

        if snapshot.login != profile.login or snapshot.server != profile.server:
            self._adapter.disconnect()
            return SwitchResult(False, ExecutionState.HALTED, "Connected account identity does not match the selected profile.")
        if "hf" not in snapshot.company.lower() and "hfm" not in snapshot.company.lower() and "hotforex" not in snapshot.company.lower():
            self._adapter.disconnect()
            return SwitchResult(False, ExecutionState.HALTED, "Connected company could not be verified as HFM.")
        if not snapshot.symbol:
            self._adapter.disconnect()
            return SwitchResult(False, ExecutionState.HALTED, "XAUUSD symbol could not be resolved.")
        if snapshot.margin_mode != self.MT5_RETAIL_HEDGING:
            self._adapter.disconnect()
            return SwitchResult(False, ExecutionState.HALTED, "Hedging account mode is required for independent opposing agents.")

        if profile.mode is AccountMode.DEMO:
            if snapshot.trade_mode != self.MT5_DEMO:
                self._adapter.disconnect()
                return SwitchResult(False, ExecutionState.HALTED, "Selected profile is Demo but broker reports a non-demo account.")
            if auto_arm_demo_on_deploy and demo_preflight_passed:
                self.execution_state = ExecutionState.ARMED_DEMO
                message = "Verified HFM demo account. Deployment preflight passed; demo execution gate armed."
            else:
                self.execution_state = ExecutionState.DISARMED
                message = "Verified HFM demo account connected. Execution remains disarmed until deployment preflight passes."
        else:
            if snapshot.trade_mode != self.MT5_REAL:
                self._adapter.disconnect()
                return SwitchResult(False, ExecutionState.HALTED, "Selected profile is Live but broker reports a non-live account.")
            self.execution_state = ExecutionState.CONNECTED_LIVE_DISARMED
            message = "Verified HFM live account. Connected only; execution remains disarmed."

        self.active_profile = profile
        self.snapshot = snapshot
        return SwitchResult(True, self.execution_state, message, snapshot)
