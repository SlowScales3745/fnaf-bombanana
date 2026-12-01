"""Пять ночей в BOMBANANA! — точка входа.

Запуск:
    python main.py
Проверка без окна:
    python main.py --smoke
"""
from __future__ import annotations

import os
import sys


def main() -> int:
    smoke = "--smoke" in sys.argv
    if smoke:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)

    from game.app import App

    App(smoke=smoke).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
