"""Typlore V10 unified-engine entry point."""

from __future__ import annotations

import sys
import tkinter as tk

from ai_student.cli import main as data_main
from ai_student.v10_selftest import run_v10_selftest


APP_NAME = "AI学生 V10"
APP_VERSION = "10.2.0"


def main(argv=None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["--data"]:
        return data_main(arguments[1:])
    if "--version" in arguments:
        print("AI学生 V" + APP_VERSION + " · Unified TyploreEngine")
        return 0
    if "--selftest-v10" in arguments:
        ok, lines = run_v10_selftest()
        print("\n".join(lines))
        return 0 if ok else 1
    if "--selftest" in arguments:
        ok, lines = run_v10_selftest()
        print("\n".join(lines))
        if not ok:
            return 1
        import ai_student_legacy as legacy

        legacy_code = legacy.main(["--selftest"])
        print("V10 自检与旧 V5 兼容自检均已执行。")
        return 0 if legacy_code == 0 else legacy_code
    smoke = "--smoke" in arguments
    from ai_student.ui.v10_app import V10App

    root = tk.Tk()
    app = V10App(root)
    if smoke:
        root.withdraw()
        root.after(1800, app.close)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
