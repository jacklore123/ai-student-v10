"""V10 UI: the V9 look with a single TyploreEngine behind every action."""

from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List

import ai_student_legacy as legacy
from ai_student.engine import TyploreEngine
from ai_student.importers.content_input import ContentIngestor
from ai_student.importers.multimodal import MultimodalDatasetImporter
from ai_student.services.planner import LearningPlanner
from ai_student.services.trajectory import TrajectoryService
from ai_student.storage.database import TyploreStore
from ai_student.ui.v9_app import V9App


class V10App(V9App):
    """Preserve the V9 interface and route all learning through TyploreEngine."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.store = TyploreStore()
        self.v10_engine = TyploreEngine(self.store)
        self.trajectory = TrajectoryService(self.store)
        self.planner = LearningPlanner(self.store)
        self.content = ContentIngestor()
        self.multimodal = MultimodalDatasetImporter(self.store)
        self.student_id = "student-local"
        self._classic_window = None
        self._student_busy = False
        self._build()
        self.root.title("AI学生 V10")
        self.show_page("home")
        self.refresh()

    def _refresh_classic_progress(self) -> None:
        state = self.v10_engine.get_state(self.student_id)
        day = max(0, min(4380, int(state.current_day)))
        self.student_progress.configure(value=day)
        self.progress_text.configure(text=f"{day} / 4380 天")
        values = [item.mastery for item in state.knowledge_state.values()]
        mastery = sum(values) / max(1, len(values))
        try:
            equiv = legacy.GrowthCurve.inverse(max(1e-6, min(4.999999, mastery * 5.0)))
            ideal = legacy.GrowthCurve.ideal(day) / 5.0
            self.timeline_text.configure(
                text=(
                    f"统一学生状态 · 当前第 {day} 天 · 平均掌握度 {mastery * 100:.1f}% · "
                    f"同龄理想 {ideal * 100:.1f}% · 等效榜样 {legacy.age_str(equiv)} · "
                    f"专注 {state.cognitive_state.attention * 100:.0f}% · "
                    f"疲劳 {state.cognitive_state.fatigue * 100:.0f}%"
                )
            )
        except Exception as exc:
            self.timeline_text.configure(text="统一成长状态读取失败：" + str(exc))

    def _run_classic_simulation(self, days: int) -> None:
        if self._student_busy:
            return
        self._student_busy = True
        self.student_action_status.configure(
            text=f"TyploreEngine 正在逐日模拟 {days} 天，并写入事件与快照……"
        )

        def work() -> None:
            try:
                result = self.v10_engine.simulate_days(self.student_id, int(days))
                message = (
                    f"统一引擎完成 {result['completed_days']} 天模拟，"
                    f"当前第 {result['current_day']} 天。"
                )
            except Exception as exc:
                message = "模拟失败：" + str(exc)
            self.root.after(0, lambda: self._finish_classic_simulation(message))

        threading.Thread(target=work, daemon=True).start()

    def _sync_classic_to_v9(self) -> None:
        self.student_action_status.configure(
            text="V10 使用 TyploreStore 作为唯一数据源，学习循环已自动持久化，无需双写。"
        )

    def _generate_4380_dataset(self) -> None:
        if self._student_busy:
            return
        folder = filedialog.askdirectory(title="选择 V10 成长轨迹导出目录")
        if not folder:
            return
        self._student_busy = True
        self.student_action_status.configure(
            text="正在补齐 4380 天统一学习轨迹并导出……"
        )

        def work() -> None:
            try:
                current = self.v10_engine.get_state(self.student_id).current_day
                remaining = max(0, 4380 - current)
                if remaining:
                    self.v10_engine.simulate_days(self.student_id, remaining)
                paths = self.v10_engine.export_trajectory(
                    self.student_id, Path(folder)
                )
                message = (
                    "V10 4380 天统一轨迹已生成：\n"
                    + "\n".join(f"{key}: {value}" for key, value in paths.items())
                )
            except Exception as exc:
                message = "V10 数据集生成失败：" + str(exc)
            self.root.after(0, lambda: self._finish_classic_simulation(message))

        threading.Thread(target=work, daemon=True).start()

    def _refresh_plan(self) -> None:
        try:
            state = self.v10_engine.get_state(self.student_id)
            action = self.v10_engine.decision_engine.select_next_action(
                state, {"strategy": "rule"}
            )
            lines = [
                "TyploreEngine 今日学习计划",
                "=" * 38,
                f"行动：{action.action_type}",
                f"目标：{action.target}",
                f"知识点：{action.knowledge_point_id or '由引擎自动选择'}",
                f"预计时长：{action.duration_minutes} 分钟",
                f"策略：{action.strategy}（规则决策，不是强化学习）",
                f"原因：{action.reason}",
                f"预期效果：{action.expected_effect}",
                f"评估方式：{action.evaluation}",
                f"状态更新依据：{action.update_basis}",
                "",
                "执行学习后，结果会进入 LearningEvent、AssessmentRecord、",
                "StateTransition、StateSnapshot 和下一次决策。",
            ]
            self._set_text(self.plan_text, "\n".join(lines))
        except Exception as exc:
            self._set_text(self.plan_text, "V10 计划读取失败：" + str(exc))

    def open_classic(self) -> None:
        """Old runtime is intentionally not started from V10 learning UI."""

        messagebox.showinfo(
            "V10 统一引擎",
            "V10 的学习、记忆、决策和轨迹均由 TyploreEngine 统一处理。\n\n"
            "旧 AIStudentEngine 不再作为第二套学生运行时启动；"
            "其中 MCTS 仍作为可选策略适配器保留。\n\n"
            "教材、九字、视频等旧模块源码与兼容导入能力仍保留在项目中。",
            parent=self.root,
        )
