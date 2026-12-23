from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum


class AgentId(StrEnum):
    BARCHART = "A1_BARCHART"
    MSNR_STORYLINE = "A2_MSNR_STORYLINE"
    MSNR_APEX = "A3_MSNR_APEX"
    M15_LIQUIDITY = "A4_M15_LIQUIDITY"


class Side(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True, slots=True)
class MarketQuote:
    symbol: str
    bid: Decimal
    ask: Decimal
    timestamp_utc: datetime

    @property
    def spread(self) -> Decimal:
        return self.ask - self.bid


@dataclass(frozen=True, slots=True)
class OrderIntent:
    agent_id: AgentId
    magic_number: int
    basket_id: str
    idempotency_key: str
    symbol: str
    side: Side
    created_at_utc: datetime
    strategy_version: str
    requested_volume: Decimal
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
