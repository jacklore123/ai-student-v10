"""Transparent rule strategy over the existing LearningPlanner."""

from __future__ import annotations

from ai_student.domain import LearningAction, UnifiedStudentState
from ai_student.storage.database import TyploreStore


class RuleStrategy:
    name = "rule"

    def __init__(self, store: TyploreStore) -> None:
        self.store = store

    def select(self, state: UnifiedStudentState, context=None) -> LearningAction:
        context = context or {}
        if state.cognitive_state.fatigue > 0.72:
            return LearningAction(
                action_type="rest",
                knowledge_point_id="",
                target="恢复注意力和疲劳",
                difficulty=0.0,
                duration_minutes=10,
                reason="疲劳超过 72%",
                strategy=self.name,
                expected_effect="降低疲劳，恢复学习效率",
                evaluation="记录休息后的认知状态",
                update_basis="疲劳、注意力、休息事件",
            )
        candidates = sorted(
            state.knowledge_state.values(),
            key=lambda item: (item.mastery, -item.application, item.concept_id),
        )
        if not candidates:
            return LearningAction(
                action_type="learn",
                knowledge_point_id="",
                target=state.learning_state.current_topic or "基础学习",
                difficulty=0.5,
                duration_minutes=25,
                reason="当前没有知识状态，先学习一个知识点",
                strategy=self.name,
                expected_effect="建立第一条知识证据",
                evaluation="概念学习后的独立练习",
                update_basis="学习事件、评估、知识状态",
            )
        target = candidates[0]
        knowledge_id = target.concept_id
        item = target
        difficulty = 0.5 if item is None else max(0.0, min(1.0, 1.0 - item.mastery))
        action_type = "practice" if item.mastery < 0.55 else "review"
        return LearningAction(
            action_type=action_type,
            knowledge_point_id=knowledge_id,
            target=target.name or knowledge_id,
            difficulty=round(difficulty, 3),
            duration_minutes=15 if action_type == "review" else 20,
            reason="当前最薄弱知识点，掌握度 %.0f%%" % (target.mastery * 100),
            strategy=self.name,
            expected_effect="提升薄弱知识掌握和迁移",
            evaluation="同知识点变式练习",
            update_basis="正确率、理解、应用、迁移和遗忘水平",
        )
