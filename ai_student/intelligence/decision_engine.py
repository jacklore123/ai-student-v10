"""Unified strategy dispatcher for V10."""

from __future__ import annotations

from typing import Any, Dict, Optional

from ai_student.domain import LearningAction, UnifiedStudentState
from ai_student.intelligence.strategies import FixedStrategy, LegacyMCTSStrategy, RuleStrategy
from ai_student.storage.database import TyploreStore


class DecisionEngine:
    """All strategies receive one state contract and return LearningAction."""

    def __init__(self, store: TyploreStore) -> None:
        self._strategies = {
            "rule": RuleStrategy(store),
            "legacy_mcts": LegacyMCTSStrategy(),
            "fixed": FixedStrategy(store),
        }

    def select_next_action(
        self,
        student_state: UnifiedStudentState,
        context: Optional[Dict[str, Any]] = None,
    ) -> LearningAction:
        context = dict(context or {})
        strategy_name = str(context.get("strategy") or "rule")
        strategy = self._strategies.get(strategy_name)
        if strategy is None:
            raise ValueError("unknown decision strategy: " + strategy_name)
        return strategy.select(student_state, context)
