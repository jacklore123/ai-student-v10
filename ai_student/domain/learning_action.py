"""Unified action contract returned by every V10 decision strategy."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class LearningAction:
    action_type: str
    knowledge_point_id: str
    target: str
    difficulty: float
    duration_minutes: int
    reason: str
    strategy: str
    expected_effect: str = ""
    evaluation: str = ""
    update_basis: str = ""

    def __post_init__(self) -> None:
        if not self.action_type.strip():
            raise ValueError("action_type is required")
        if not self.strategy.strip():
            raise ValueError("strategy is required")
        if not 0.0 <= float(self.difficulty) <= 1.0:
            raise ValueError("difficulty must be between 0 and 1")
        if int(self.duration_minutes) < 1:
            raise ValueError("duration_minutes must be positive")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
