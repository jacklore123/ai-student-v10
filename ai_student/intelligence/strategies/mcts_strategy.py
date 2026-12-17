"""Adapter exposing the mature legacy MCTS as an optional V10 strategy."""

from __future__ import annotations

import ai_student_legacy as legacy
from ai_student.domain import LearningAction, UnifiedStudentState


class LegacyMCTSStrategy:
    name = "legacy_mcts"

    ACTION_TYPES = {
        "jiangjie": "learn",
        "liti": "example",
        "fansi": "review",
        "hudong": "practice",
        "xiuxi": "rest",
    }

    def select(self, state: UnifiedStudentState, context=None) -> LearningAction:
        context = context or {}
        translated = legacy.StudentState()
        translated.attention = state.cognitive_state.attention
        translated.fatigue = state.cognitive_state.fatigue
        translated.retention = state.memory_strength
        planner = legacy.MCTSPlanner(
            iterations=int(context.get("iterations", 32)),
            depth=int(context.get("depth", 3)),
        )
        day = max(0, int(state.current_day))
        legacy_action, _stats, _elapsed = planner.decide(
            translated,
            day,
            float(context.get("difficulty", 0.5)),
            "感知积累期",
        )
        candidates = sorted(
            state.knowledge_state.values(),
            key=lambda item: (item.mastery, -item.application),
        )
        target = candidates[0] if candidates else None
        return LearningAction(
            action_type=self.ACTION_TYPES.get(legacy_action, "learn"),
            knowledge_point_id=target.concept_id if target else "",
            target=target.name if target else (state.learning_state.current_topic or "下一知识点"),
            difficulty=float(context.get("difficulty", 0.5)),
            duration_minutes=20,
            reason="旧版 MCTS 在克隆状态上推演后选择：" + legacy_action,
            strategy=self.name,
            expected_effect="保留旧 MCTS 规划能力，同时使用统一状态作为输入",
            evaluation="通过统一事件闭环记录结果",
            update_basis="MCTS 选择、模拟结果、统一状态转移",
        )
