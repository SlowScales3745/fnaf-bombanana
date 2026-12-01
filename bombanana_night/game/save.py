"""Сохранение прогресса (открытые ночи) в save.json рядом с игрой."""
from __future__ import annotations

import json
import os

_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_PATH = os.path.join(_DIR, "save.json")


def default() -> dict:
    return {"unlocked": 1, "completed": []}


def load() -> dict:
    data = default()
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            try:
                unlocked = int(raw.get("unlocked", 1))
            except (TypeError, ValueError):
                unlocked = 1
            data["unlocked"] = max(1, min(5, unlocked))
            completed = raw.get("completed", [])
            if isinstance(completed, list):
                clean = set()
                for item in completed:
                    try:
                        value = int(item)
                    except (TypeError, ValueError):
                        continue
                    if 1 <= value <= 5:
                        clean.add(value)
                data["completed"] = sorted(clean)
    except Exception:
        pass
    return data


def save(data: dict) -> None:
    try:
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
