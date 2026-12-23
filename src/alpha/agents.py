from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from alpha.models import AgentId, OrderIntent


@dataclass(frozen=True, slots=True)
class AgentContext:
    market_data: Any
    own_open_positions: int
    own_active_basket_id: str | None


class StrategyAgent(ABC):
    """A strategy owns its signal logic and cannot access another agent's state."""

    agent_id: AgentId
    magic_number: int
    max_positions: int = 2

    @abstractmethod
    def evaluate(self, context: AgentContext) -> list[OrderIntent]:
        """Return zero or more proposed intents; never submit orders directly."""
        raise NotImplementedError


class BarchartIntelligenceAgent(StrategyAgent):
    agent_id = AgentId.BARCHART
    magic_number = 41001

    def evaluate(self, context: AgentContext) -> list[OrderIntent]:
        return []  # TODO: implement after provider, sessions and Greeks rules are specified.


class MSNRStorylineAgent(StrategyAgent):
    agent_id = AgentId.MSNR_STORYLINE
    magic_number = 41002

    def evaluate(self, context: AgentContext) -> list[OrderIntent]:
        return []  # TODO: freeze the MSNR rulebook before implementation.


class MSNR_ApexAgent(StrategyAgent):
    agent_id = AgentId.MSNR_APEX
    magic_number = 41003

    def evaluate(self, context: AgentContext) -> list[OrderIntent]:
        return []  # TODO: define apex geometry, limit price, expiry and invalidation.


class M15LiquidityAgent(StrategyAgent):
    agent_id = AgentId.M15_LIQUIDITY
    magic_number = 41004

    def evaluate(self, context: AgentContext) -> list[OrderIntent]:
        return []  # TODO: define sweep buffer, rejection threshold and invalidation.
