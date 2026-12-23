from __future__ import annotations

from alpha.accounts import AccountSnapshot


class MetaTrader5Adapter:
    """Thin adapter around the official MetaTrader5 Python package (Windows terminal)."""

    def __init__(self) -> None:
        try:
            import MetaTrader5 as mt5
        except ImportError as exc:
            raise RuntimeError("MetaTrader5 package is not installed in this Python environment.") from exc
        self.mt5 = mt5

    def connect(self, login: int, password: str, server: str) -> bool:
        if not self.mt5.initialize(login=login, password=password, server=server):
            return False
        info = self.mt5.account_info()
        if info is None:
            self.mt5.shutdown()
            return False
        return True

    def disconnect(self) -> None:
        self.mt5.shutdown()

    def account_snapshot(self, requested_symbol: str) -> AccountSnapshot:
        info = self.mt5.account_info()
        if info is None:
            raise RuntimeError(f"MT5 account_info failed: {self.mt5.last_error()}")
        symbol = requested_symbol if self.mt5.symbol_info(requested_symbol) else ""
        if not symbol:
            candidates = self.mt5.symbols_get()
            matches = [item.name for item in (candidates or []) if item.name.upper().startswith(requested_symbol.upper())]
            if matches:
                symbol = matches[0]
                self.mt5.symbol_select(symbol, True)
        if not symbol:
            raise RuntimeError(f"No broker symbol matching {requested_symbol} was found.")
        return AccountSnapshot(
            login=int(info.login),
            server=str(info.server),
            company=str(info.company),
            currency=str(info.currency),
            balance=float(info.balance),
            equity=float(info.equity),
            margin=float(info.margin),
            margin_free=float(info.margin_free),
            margin_level=float(info.margin_level or 0.0),
            trade_mode=int(info.trade_mode),
            margin_mode=int(info.margin_mode),
            symbol=symbol,
        )
