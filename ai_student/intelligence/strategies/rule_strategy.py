"""Transparent rule strategy over the existing LearningPlanner."""

from __future__ import annotations

from collections import Counter

from ai_student.domain import LearningAction, UnifiedStudentState
from ai_student.storage.database import TyploreStore
from ai_student.trajectory.events import utc_now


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
        if context.get("fast_simulation") and state.knowledge_state:
            target = min(
                state.knowledge_state.values(),
                key=lambda item: (item.mastery, item.concept_id),
            )
            return LearningAction(
                action_type="practice" if target.mastery < 0.55 else "review",
                knowledge_point_id=target.concept_id,
                target=target.name or target.concept_id,
                difficulty=max(0.1, min(0.95, 1.0 - target.mastery)),
                duration_minutes=20,
                reason="快速模拟：当前最薄弱知识点",
                strategy=self.name,
            )
        subject = str(context.get("subject") or "")
        points = self.store.list_knowledge_points(subject or None)
        if not points:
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
        goal = float(context.get("goal_mastery", 0.80))
        prerequisite_threshold = float(context.get("prerequisite_threshold", 0.55))
        time_budget = float(context.get("time_budget_minutes", 60))
        now = str(context.get("now") or utc_now())
        assessments = self.store.query_assessments(state.student_id)
        errors = Counter(
            item.knowledge_id
            for item in assessments
            if item.knowledge_id and item.outcome in ("incorrect", "partial")
        )
        due_ids = {
            item.knowledge_id
            for item in self.store.get_knowledge_states(state.student_id)
            if item.next_review_at and item.is_due(now)
        }

        def mastery(point_id: str) -> float:
            item = state.knowledge_state.get(point_id)
            return float(item.mastery) if item is not None else 0.0

        point_map = {item["knowledge_id"]: item for item in points}

        def first_unmet_leaf(point_id: str, trail=()) -> str:
            if point_id in trail:
                return point_id
            point = point_map.get(point_id, {"prerequisites": []})
            unmet = [
                prerequisite
                for prerequisite in point.get("prerequisites", [])
                if mastery(prerequisite) < prerequisite_threshold
            ]
            if unmet:
                return first_unmet_leaf(unmet[0], trail + (point_id,))
            return point_id

        selected = None
        selected_score = -1.0
        for point in points:
            point_id = point["knowledge_id"]
            prerequisites = list(point.get("prerequisites") or [])
            unmet = [
                prerequisite
                for prerequisite in prerequisites
                if mastery(prerequisite) < prerequisite_threshold
            ]
            if unmet:
                target_id = first_unmet_leaf(unmet[0])
                target_point = point_map.get(
                    target_id,
                    {"knowledge_id": target_id, "name": target_id, "difficulty": 0.5},
                )
                reason_prefix = (
                    "知识点 %s 的前置 %s 未达到 %.0f%%"
                    % (point["name"], target_id, prerequisite_threshold * 100)
                )
            else:
                target_id = point_id
                target_point = point
                reason_prefix = "前置知识已满足"
            current_mastery = mastery(target_id)
            if current_mastery >= goal and target_id not in due_ids:
                continue
            deficit = max(0.0, goal - current_mastery)
            error_weight = errors[target_id] * 0.08
            due_bonus = 0.65 if target_id in due_ids else 0.0
            score = deficit + error_weight + due_bonus
            if score <= selected_score:
                continue
            name = str(target_point.get("name") or target_id)
            if target_id in due_ids:
                action_type = "review"
            elif errors[target_id] and current_mastery < 0.60:
                action_type = "practice"
            elif any(word in name for word in ("概念", "意义")):
                action_type = "learn_concept"
            elif "图像" in name:
                action_type = "graph_analysis"
            elif any(word in name for word in ("公式", "关系")):
                action_type = "formula_application"
            elif any(word in name for word in ("综合", "迁移")):
                action_type = "assessment"
            else:
                action_type = "practice"
            if time_budget < 10:
                duration = max(1, int(time_budget))
            else:
                duration = {
                    "learn_concept": 25,
                    "graph_analysis": 25,
                    "formula_application": 25,
                    "assessment": 30,
                    "review": 15,
                    "practice": 20,
                }.get(action_type, 20)
                duration = min(duration, max(1, int(time_budget)))
            reason = (
                f"{reason_prefix}；当前掌握度 {current_mastery * 100:.0f}%，"
                f"目标 {goal * 100:.0f}%，历史错误/部分掌握 {errors[target_id]} 次，"
                f"复习需求 {'有' if target_id in due_ids else '无'}，"
                f"疲劳 {state.cognitive_state.fatigue * 100:.0f}%，"
                f"注意力 {state.cognitive_state.attention * 100:.0f}%，"
                f"时间预算 {time_budget:.0f} 分钟"
            )
            selected = (target_id, name, target_point, action_type, duration, reason, current_mastery)
            selected_score = score

        if selected is None:
            return LearningAction(
                action_type="rest",
                knowledge_point_id="",
                target="巩固与休息",
                difficulty=0.0,
                duration_minutes=max(1, min(10, int(time_budget) or 10)),
                reason="所有知识点已达到目标且暂无到期复习",
                strategy=self.name,
                expected_effect="维持记忆与认知状态",
                evaluation="记录休息",
                update_basis="疲劳、保持率",
            )
        target_id, name, target_point, action_type, duration, reason, current_mastery = selected
        return LearningAction(
            action_type=action_type,
            knowledge_point_id=target_id,
            target=name,
            difficulty=max(0.1, min(0.95, float(target_point.get("difficulty", 1.0 - current_mastery)))),
            duration_minutes=duration,
            reason=reason,
            strategy=self.name,
            expected_effect="提升薄弱知识掌握和迁移",
            evaluation="同知识点变式练习",
            update_basis="正确率、理解、应用、迁移和遗忘水平",
        )
