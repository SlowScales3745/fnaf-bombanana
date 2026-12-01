"""Константы, палитра, комнаты и настройка ночей.

«Пять ночей в BOMBANANA!» — ночной хоррор в духе FNAF, но с тремя
обезьянами-аниматрониками из BOMBANANA!: Слепой, Немой и Глухой.
У каждого — своя механика, основанная на отсутствующем чувстве.
"""
from __future__ import annotations

WIDTH = 1280
HEIGHT = 720
FPS = 60
TITLE = "ПЯТЬ НОЧЕЙ В BOMBANANA!"

# --- палитра ---
BG = (8, 8, 12)
BLACK = (0, 0, 0)
WALL = (27, 29, 39)
WALL_DARK = (15, 16, 23)
WALL_LIGHT = (45, 49, 65)
FLOOR = (13, 13, 19)
DESK = (35, 30, 31)
DESK_LIGHT = (62, 52, 48)
TEXT = (232, 234, 240)
TEXT_DIM = (138, 144, 160)
AMBER = (236, 190, 74)
RED = (222, 58, 58)
GREEN = (86, 205, 122)
CYAN = (92, 200, 220)
BLIND_C = (158, 120, 242)
MUTE_C = (80, 204, 126)
DEAF_C = (246, 146, 64)

# Все трое — коричневые обезьяны, но разных оттенков.
BLIND_FUR = (150, 112, 82)
MUTE_FUR = (128, 94, 68)
DEAF_FUR = (172, 130, 96)

MONKEYS = {
    "blind": {
        "name": "СЛЕПОЙ",
        "en": "BLIND",
        "color": BLIND_C,
        "fur": BLIND_FUR,
        "hint": "СЛЕПОЙ У ДВЕРИ — ЗАМРИ И НЕ ШУМИ",
        "death": "СЛЕПОЙ УСЛЫШАЛ ТЕБЯ",
        "ability": "Не видит и слышит не идеально, но громкие двери, свет и камеры всё равно привлекают его.",
        "counter": "Если он у двери — замри и не издавай ни звука.",
    },
    "mute": {
        "name": "НЕМОЙ",
        "en": "MUTE",
        "color": MUTE_C,
        "fur": MUTE_FUR,
        "hint": "НЕМОЙ У ДВЕРИ — ЗАКРОЙ ЕЁ",
        "death": "НЕМОЙ ПОДКРАЛСЯ В ТИШИНЕ",
        "ability": "Не издаёт ни звука. Ты не услышишь его шагов — только увидишь.",
        "counter": "Следи за ним по камерам. У двери — закрой её.",
    },
    "deaf": {
        "name": "ГЛУХОЙ",
        "en": "DEAF",
        "color": DEAF_C,
        "fur": DEAF_FUR,
        "hint": "ГЛУХОЙ ВИДИТ СВЕТ — ВЫКЛЮЧИ ЛАМПУ (L)",
        "death": "ГЛУХОЙ УВИДЕЛ СВЕТ",
        "ability": "Не слышит, но идёт на свет. Горящая лампа в офисе и экран монитора выдают тебя.",
        "counter": "У двери выключи лампу: L или щёлкни по выключателю на стене. В темноте он теряет тебя.",
    },
}

ORDER = ("blind", "mute", "deaf")

# --- время ---
NIGHT_DURATION = 180.0
HOUR_SECONDS = NIGHT_DURATION / 6.0

# --- энергия (%/сек) ---
POWER_BASE = 0.17
POWER_LAMP = 0.05
POWER_MONITOR = 0.40
POWER_TABLET = 0.32
POWER_DOOR = 0.50
POWER_LIGHT = 0.25
POWER_WARN = 20.0

# --- шум ---
NOISE_DECAY = 18.0
NOISE_DOOR = 40.0
NOISE_LIGHT = 12.0
NOISE_MONITOR = 14.0
NOISE_CAM = 9.0
NOISE_LAMP = 8.0
NOISE_TABLET = 6.0
# Слепой слышит хуже: реагирует только на громкие звуки.
NOISE_BLIND_HEAR = 22.0
NOISE_BLIND_ATTACK = 32.0
BLIND_NOISE_GAIN = 0.65
BLIND_DOOR_GRACE = 1.8

# --- камеры: сколько секунд держать обезьяну в кадре, чтобы она отступила ---
CAM_HOLD = {
    "blind": 3.8,
    "mute": 2.2,
    "deaf": 3.0,
}

# --- Глухой у двери: пока видит свет, он идёт на тебя ---
DEAF_LIGHT_ATTACK = 1.8
DEAF_LAMP_ATTACK = 3.2
DEAF_MONITOR_ATTACK = 5.0
DEAF_DOOR_BONUS = 1.2
DEAF_DARK_RETREAT = 3.2
DEAF_DOOR_DARK_RETREAT = 2.0

# --- взлом через планшет: 4 этапа, последний открывается в 5:00 ---
HACK_LEN = 5
HACK_STAGES = 4
# Секунды от начала ночи: 12:00, 2:00, 3:30, 5:00.
HACK_STAGE_TIMES = (0.0, 60.0, 105.0, 150.0)
HACK_PREVIEW = 5.0
HACK_SCAN_REVEAL = 2.5
HACK_SCAN_CD = 4.0
HACK_NOISE_TICK = 5.0
HACK_NOISE_ERROR = 14.0
HACK_NOISE_SCAN = 8.0
HACK_LOCK = 1.4

# --- комнаты ---
LEFT_PATH = ("stage", "kitchen", "westhall", "leftdoor")
RIGHT_PATH = ("stage", "storage", "easthall", "rightdoor")

ROOM_NAMES = {
    "stage": "СЦЕНА",
    "kitchen": "КУХНЯ",
    "storage": "СКЛАД",
    "westhall": "ЗАПАДНЫЙ КОРИДОР",
    "easthall": "ВОСТОЧНЫЙ КОРИДОР",
    "leftdoor": "ЛЕВАЯ ДВЕРЬ",
    "rightdoor": "ПРАВАЯ ДВЕРЬ",
}

CAMS = (
    ("stage", "CAM 1", "СЦЕНА"),
    ("kitchen", "CAM 2", "КУХНЯ"),
    ("storage", "CAM 3", "СКЛАД"),
    ("westhall", "CAM 4", "ЗАП. КОРИДОР"),
    ("easthall", "CAM 5", "ВОСТ. КОРИДОР"),
)

# --- ночи: базовые интервалы шага (сек) и задержка старта ---
NIGHTS = (
    {"blind": 13.0, "mute": 14.0, "deaf": 16.0, "start": 16.0},
    {"blind": 10.5, "mute": 11.0, "deaf": 12.5, "start": 13.0},
    {"blind": 8.5, "mute": 9.0, "deaf": 10.0, "start": 10.0},
    {"blind": 6.8, "mute": 7.2, "deaf": 8.0, "start": 8.0},
    {"blind": 5.2, "mute": 5.8, "deaf": 6.4, "start": 6.0},
)

INTRO_LINES = (
    "Объект BOMBANANA! закрыт на ночь.",
    "Три обезьяны. Три отсутствующих чувства.",
    "Не шуми. Не свети. Взломай.",
    "Они уже не спят.",
    "Последняя ночь. Доживи до утра.",
)
