"""Процедурная графика: офис, монитор, комнаты, обезьяны, эффекты."""
from __future__ import annotations

import math
import random

import pygame

from .config import (
    AMBER,
    BG,
    BLACK,
    BLIND_C,
    CAMS,
    CAM_HOLD,
    CYAN,
    DEAF_C,
    DESK,
    DESK_LIGHT,
    FLOOR,
    GREEN,
    HACK_LEN,
    HACK_STAGES,
    HEIGHT,
    MONKEYS,
    MUTE_C,
    RED,
    ROOM_NAMES,
    TEXT,
    TEXT_DIM,
    WALL,
    WALL_DARK,
    WALL_LIGHT,
    WIDTH,
)

_FONTS: dict = {}
_STATIC: list = []


def font(size: int, bold: bool = False, mono: bool = False, title: bool = False):
    key = (size, bold, mono, title)
    if key in _FONTS:
        return _FONTS[key]
    if title:
        names = ("bahnschrift", "arialblack", "impact", "arial")
    elif mono:
        names = ("consolas", "couriernew", "lucidaconsole", "arial")
    else:
        names = ("bahnschrift", "segoeui", "arial")
    chosen = None
    for name in names:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            try:
                chosen = pygame.font.Font(path, size)
                break
            except Exception:
                continue
    if chosen is None:
        chosen = pygame.font.Font(None, size)
    _FONTS[key] = chosen
    return chosen


def text(
    surf,
    value: str,
    size: int,
    color,
    pos,
    align: str = "left",
    bold: bool = False,
    mono: bool = False,
    title: bool = False,
    shadow: bool = True,
    alpha: int = 255,
):
    img = font(size, bold, mono, title).render(value, True, color)
    if alpha < 255:
        img.set_alpha(alpha)
    x, y = pos
    if align == "center":
        x -= img.get_width() // 2
    elif align == "right":
        x -= img.get_width()
    if shadow:
        sh = font(size, bold, mono, title).render(value, True, BLACK)
        sh.set_alpha(150 if alpha >= 255 else alpha // 2)
        surf.blit(sh, (x + 2, y + 2))
    surf.blit(img, (x, y))
    return pygame.Rect(x, y, img.get_width(), img.get_height())


def panel(surf, rect, fill=(18, 18, 26), border=(70, 74, 92), radius: int = 10):
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, 2, border_radius=radius)


def button(
    surf,
    rect,
    label: str,
    *,
    active: bool = False,
    enabled: bool = True,
    color=AMBER,
    size: int = 26,
    sub: str | None = None,
):
    if not enabled:
        fill, border, text_color = (20, 20, 26), (52, 54, 66), (90, 92, 104)
    elif active:
        fill = tuple(min(255, int(c * 0.35)) for c in color)
        border = color
        text_color = (255, 255, 255)
    else:
        fill, border, text_color = (22, 23, 31), (86, 90, 108), TEXT
    pygame.draw.rect(surf, fill, rect, border_radius=8)
    pygame.draw.rect(surf, border, rect, 2, border_radius=8)
    cy = rect.centery if sub is None else rect.centery - 9
    text(surf, label, size, text_color, (rect.centerx, cy), "center", bold=True)
    if sub:
        text(surf, sub, 14, TEXT_DIM, (rect.centerx, rect.centery + 13), "center")


# --------------------------------------------------------------------------
# Обезьяны
# --------------------------------------------------------------------------
def _glow(surf, center, radius: int, color, alpha: int):
    if radius <= 0 or alpha <= 0:
        return
    radius = int(radius)
    alpha = max(0, min(255, int(alpha)))
    layer = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(layer, (*color, alpha), (radius, radius), radius)
    surf.blit(layer, (center[0] - radius, center[1] - radius))


def draw_monkey(surf, cx: int, cy: int, scale: float, kind: str, t: float = 0.0, reveal: float = 1.0):
    r = 48.0 * scale
    accent = MONKEYS[kind]["color"]
    base = MONKEYS[kind].get("fur", accent)
    fur = tuple(min(255, int(c * 0.82 + 24)) for c in base)
    dark = tuple(max(0, int(c * 0.30)) for c in base)
    muzzle = tuple(min(255, int(c * 0.55 + 118)) for c in base)
    reveal = max(0.0, min(1.0, reveal))

    bob = math.sin(t * 2.0 + {"blind": 0.0, "mute": 2.0, "deaf": 4.0}[kind])
    cy = int(cy + bob * 2.5 * scale)

    body = pygame.Rect(0, 0, int(r * 2.15), int(r * 1.65))
    body.center = (int(cx), int(cy + r * 1.2))
    pygame.draw.ellipse(surf, dark, body)
    pygame.draw.ellipse(surf, fur, body.inflate(-int(r * 0.3), -int(r * 0.35)))
    chest = pygame.Rect(0, 0, int(r * 1.0), int(r * 0.9))
    chest.center = (int(cx), int(cy + r * 1.28))
    pygame.draw.ellipse(surf, muzzle, chest)

    for sx in (-1, 1):
        ear = (int(cx + sx * r * 0.98), int(cy - r * 0.05))
        pygame.draw.circle(surf, fur, ear, int(r * 0.46))
        pygame.draw.circle(surf, dark, ear, int(r * 0.46), max(1, int(2 * scale)))
        if kind == "deaf":
            pygame.draw.circle(surf, (20, 20, 26), ear, int(r * 0.2))
            pygame.draw.circle(surf, accent, ear, int(r * 0.2), max(1, int(2 * scale)))
        else:
            pygame.draw.circle(surf, dark, ear, int(r * 0.2))

    pygame.draw.circle(surf, fur, (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, dark, (int(cx), int(cy)), int(r), max(1, int(3 * scale)))

    mz = pygame.Rect(0, 0, int(r * 1.15), int(r * 0.82))
    mz.center = (int(cx), int(cy + r * 0.4))
    pygame.draw.ellipse(surf, muzzle, mz)

    if kind == "blind":
        band = pygame.Rect(int(cx - r * 0.78), int(cy - r * 0.36), int(r * 1.56), int(r * 0.36))
        pygame.draw.rect(surf, (214, 210, 198), band, border_radius=max(3, int(6 * scale)))
        pygame.draw.rect(surf, (158, 154, 144), band, max(1, int(2 * scale)), border_radius=max(3, int(6 * scale)))
        for i in range(5):
            sx = band.left + band.width * (i + 0.5) / 5
            pygame.draw.line(
                surf,
                (150, 146, 136),
                (int(sx), band.top + 3),
                (int(sx), band.bottom - 3),
                max(1, int(1.5 * scale)),
            )
        pygame.draw.circle(surf, (176, 52, 52), (band.right - max(2, int(r * 0.1)), band.centery), max(1, int(2 * scale)))

        hand = (int(cx + r * 1.02), int(cy + r * 1.0))
        length = r * 2.5 * reveal
        tip = (int(hand[0] + r * 0.55), int(hand[1] + length))
        if reveal > 0.02:
            pygame.draw.line(surf, (238, 238, 244), hand, tip, max(2, int(5 * scale)))
            pygame.draw.line(surf, (184, 184, 194), hand, tip, max(1, int(1.5 * scale)))
            pygame.draw.circle(surf, (214, 44, 44), tip, max(2, int(4 * scale)))
            _glow(surf, tip, int(r * 0.24), (255, 74, 64), int(90 * reveal))
        pygame.draw.arc(
            surf,
            dark,
            pygame.Rect(int(cx - r * 0.2), int(cy + r * 0.42), int(r * 0.4), int(r * 0.28)),
            0.3,
            math.pi - 0.3,
            max(1, int(2 * scale)),
        )

    elif kind == "deaf":
        ex = r * 0.4
        ey = cy - r * 0.16
        eye_r = r * (0.19 + 0.09 * reveal)
        for sx in (-1, 1):
            center = (int(cx + sx * ex), int(ey))
            _glow(surf, center, int(eye_r * 2.2), (255, 160, 60), int(60 * reveal))
            pygame.draw.circle(surf, (255, 214, 150), center, int(eye_r))
            pygame.draw.circle(surf, (30, 16, 8), center, int(eye_r * 0.55))
            pygame.draw.ellipse(
                surf,
                (255, 244, 220),
                (
                    center[0] - max(1, int(eye_r * 0.18)),
                    center[1] - max(1, int(eye_r * 0.6)),
                    max(2, int(eye_r * 0.36)),
                    max(2, int(eye_r * 1.2)),
                ),
            )
            pygame.draw.circle(
                surf,
                (255, 255, 255),
                (center[0] - int(eye_r * 0.3), center[1] - int(eye_r * 0.35)),
                max(1, int(eye_r * 0.2)),
            )
        if reveal > 0.25:
            h = max(1, int(r * 0.2 * (reveal - 0.25) / 0.75))
            cy3 = int(cy - r * 0.62)
            _glow(surf, (int(cx), cy3), int(r * 0.3), (255, 160, 60), int(50 * reveal))
            pygame.draw.ellipse(
                surf,
                (255, 200, 120),
                (int(cx - r * 0.1), cy3 - h, max(2, int(r * 0.2)), h * 2),
            )
            pygame.draw.ellipse(
                surf,
                (30, 16, 8),
                (int(cx - r * 0.03), cy3 - max(1, int(h * 0.55)), max(1, int(r * 0.06)), max(1, int(h * 1.1))),
            )
        pygame.draw.line(
            surf,
            dark,
            (int(cx - r * 0.16), int(cy + r * 0.52)),
            (int(cx + r * 0.16), int(cy + r * 0.52)),
            max(1, int(2 * scale)),
        )

    else:
        ex = r * 0.36
        ey = cy - r * 0.16
        for sx in (-1, 1):
            center = (int(cx + sx * ex), int(ey))
            pygame.draw.circle(surf, (245, 238, 220), center, int(r * 0.15))
            pygame.draw.circle(
                surf,
                (20, 18, 20),
                (center[0] + int(r * 0.03 * sx), center[1] + int(r * 0.02)),
                int(r * 0.08),
            )
            pygame.draw.circle(
                surf,
                (255, 255, 255),
                (center[0] - int(r * 0.05), center[1] - int(r * 0.06)),
                max(1, int(r * 0.04)),
            )

        mw = r * (0.55 + 0.95 * reveal)
        mh = r * (0.14 + 0.75 * reveal)
        mouth = pygame.Rect(0, 0, int(mw), int(mh))
        mouth.center = (int(cx), int(cy + r * 0.44))
        pygame.draw.ellipse(surf, (10, 8, 10), mouth)
        if reveal > 0.12:
            for i in range(8):
                tx = mouth.left + mouth.width * (i + 0.5) / 8
                tw = max(2, int(r * 0.06))
                th = max(2, int(mouth.height * 0.3))
                pygame.draw.polygon(
                    surf,
                    (234, 228, 208),
                    [(int(tx - tw), mouth.top + 2), (int(tx + tw), mouth.top + 2), (int(tx), mouth.top + th)],
                )
                pygame.draw.polygon(
                    surf,
                    (222, 214, 194),
                    [(int(tx - tw), mouth.bottom - 2), (int(tx + tw), mouth.bottom - 2), (int(tx), mouth.bottom - th)],
                )
        pygame.draw.ellipse(surf, (126, 130, 138), mouth, max(1, int(2 * scale)))
        for i in range(9):
            tx = int(mouth.left + mouth.width * (i + 0.5) / 9)
            tick = max(1, int(mouth.height * 0.16))
            pygame.draw.line(surf, (162, 166, 174), (tx, mouth.top), (tx, mouth.top + tick), max(1, int(1.5 * scale)))
            pygame.draw.line(surf, (162, 166, 174), (tx, mouth.bottom), (tx, mouth.bottom - tick), max(1, int(1.5 * scale)))
        pull_x = int(mouth.right - r * 0.04)
        pull_y = int(mouth.centery)
        pygame.draw.rect(
            surf,
            (182, 186, 194),
            (pull_x, pull_y, max(2, int(r * 0.16)), max(2, int(r * 0.1))),
            border_radius=max(1, int(2 * scale)),
        )
        pygame.draw.circle(
            surf,
            (204, 208, 216),
            (pull_x + int(r * 0.08), pull_y + int(r * 0.16)),
            max(1, int(r * 0.05)),
        )


def draw_monkey_face(surf, cx: int, cy: int, scale: float, kind: str, t: float, reveal: float = 1.0):
    """Крупный портрет для джампскейра: те же приметы, что и у модели."""
    r = 120.0 * scale
    accent = MONKEYS[kind]["color"]
    base = MONKEYS[kind].get("fur", accent)
    fur = tuple(min(255, int(c * 0.78 + 18)) for c in base)
    dark = tuple(max(0, int(c * 0.26)) for c in base)
    muzzle = tuple(min(255, int(c * 0.5 + 110)) for c in base)
    reveal = max(0.0, min(1.0, reveal))
    cx += random.randint(-4, 4)
    cy += random.randint(-4, 4)

    for sx in (-1, 1):
        ear = (int(cx + sx * r * 1.0), int(cy))
        pygame.draw.circle(surf, fur, ear, int(r * 0.48))
        pygame.draw.circle(surf, dark, ear, int(r * 0.48), 3)
        if kind == "deaf":
            pygame.draw.circle(surf, (20, 20, 26), ear, int(r * 0.22))
            pygame.draw.circle(surf, accent, ear, int(r * 0.22), 3)
        else:
            pygame.draw.circle(surf, dark, ear, int(r * 0.2))

    pygame.draw.circle(surf, fur, (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, dark, (int(cx), int(cy)), int(r), 5)

    mz = pygame.Rect(0, 0, int(r * 1.1), int(r * 0.9))
    mz.center = (int(cx), int(cy + r * 0.38))
    pygame.draw.ellipse(surf, muzzle, mz)

    if kind == "blind":
        band = pygame.Rect(int(cx - r * 0.8), int(cy - r * 0.38), int(r * 1.6), int(r * 0.38))
        pygame.draw.rect(surf, (214, 210, 198), band, border_radius=6)
        pygame.draw.rect(surf, (158, 154, 144), band, 3, border_radius=6)
        for i in range(6):
            sx = band.left + band.width * (i + 0.5) / 6
            pygame.draw.line(surf, (150, 146, 136), (int(sx), band.top + 3), (int(sx), band.bottom - 3), 3)
        pygame.draw.circle(surf, (176, 52, 52), (band.right - 6, band.centery), 3)

        if reveal > 0.02:
            hand = (int(cx + r * 1.02), int(cy + r * 0.62))
            tip = (int(cx + r * 1.58), int(cy - r * (0.18 + 1.15 * reveal)))
            pygame.draw.line(surf, (238, 238, 244), hand, tip, max(4, int(r * 0.05)))
            pygame.draw.line(surf, (184, 184, 194), hand, tip, max(2, int(r * 0.015)))
            pygame.draw.circle(surf, (214, 44, 44), tip, max(3, int(r * 0.035)))
            _glow(surf, tip, int(r * 0.17), (255, 74, 64), int(115 * reveal))
        pygame.draw.arc(
            surf,
            dark,
            pygame.Rect(int(cx - r * 0.24), int(cy + r * 0.46), int(r * 0.48), int(r * 0.3)),
            0.3,
            math.pi - 0.3,
            4,
        )

    elif kind == "deaf":
        eyes = [
            (-0.4, -0.16, 0.2),
            (0.4, -0.16, 0.2),
            (0.0, -0.6, 0.15),
            (-0.66, 0.2, 0.11),
            (0.66, 0.2, 0.11),
        ]
        for index, (ex, ey, er) in enumerate(eyes):
            appear = 1.0 if index < 2 else reveal
            if appear <= 0.02:
                continue
            center = (int(cx + ex * r), int(cy + ey * r))
            eye_r = max(2, int(r * er * (0.6 + 0.4 * appear)))
            _glow(surf, center, int(eye_r * 2.4), (255, 160, 60), int(80 * appear))
            pygame.draw.circle(surf, (255, 214, 150), center, eye_r)
            pygame.draw.circle(surf, (30, 16, 8), center, max(1, int(eye_r * 0.55)))
            pygame.draw.ellipse(
                surf,
                (255, 244, 220),
                (
                    center[0] - max(1, int(eye_r * 0.18)),
                    center[1] - max(1, int(eye_r * 0.6)),
                    max(2, int(eye_r * 0.36)),
                    max(2, int(eye_r * 1.2)),
                ),
            )
        pygame.draw.line(surf, dark, (int(cx - r * 0.16), int(cy + r * 0.54)), (int(cx + r * 0.16), int(cy + r * 0.54)), 3)

    else:
        for sx in (-1, 1):
            center = (int(cx + sx * r * 0.36), int(cy - r * 0.16))
            pygame.draw.circle(surf, (245, 238, 220), center, int(r * 0.14))
            pygame.draw.circle(surf, (20, 18, 20), (center[0] + int(r * 0.03 * sx), center[1] + int(r * 0.02)), int(r * 0.075))
            pygame.draw.circle(surf, (255, 255, 255), (center[0] - int(r * 0.05), center[1] - int(r * 0.06)), max(1, int(r * 0.035)))

        mw = r * (0.6 + 1.5 * reveal)
        mh = r * (0.16 + 1.0 * reveal)
        mouth = pygame.Rect(0, 0, int(mw), int(mh))
        mouth.center = (int(cx), int(cy + r * 0.46))
        pygame.draw.ellipse(surf, (10, 8, 10), mouth)
        if reveal > 0.1:
            for i in range(9):
                tx = mouth.left + mouth.width * (i + 0.5) / 9
                tw = max(2, int(r * 0.055))
                th = max(2, int(mouth.height * 0.26))
                pygame.draw.polygon(
                    surf,
                    (234, 228, 208),
                    [(int(tx - tw), mouth.top + 3), (int(tx + tw), mouth.top + 3), (int(tx), mouth.top + th)],
                )
                pygame.draw.polygon(
                    surf,
                    (222, 214, 194),
                    [(int(tx - tw), mouth.bottom - 3), (int(tx + tw), mouth.bottom - 3), (int(tx), mouth.bottom - th)],
                )
        pygame.draw.ellipse(surf, (126, 130, 138), mouth, 3)
        for i in range(11):
            tx = int(mouth.left + mouth.width * (i + 0.5) / 11)
            tick = max(2, int(mouth.height * 0.14))
            pygame.draw.line(surf, (162, 166, 174), (tx, mouth.top), (tx, mouth.top + tick), 2)
            pygame.draw.line(surf, (162, 166, 174), (tx, mouth.bottom), (tx, mouth.bottom - tick), 2)
        pull_x = int(mouth.right - r * 0.03)
        pull_y = int(mouth.centery)
        pygame.draw.rect(surf, (182, 186, 194), (pull_x, pull_y, max(3, int(r * 0.14)), max(3, int(r * 0.09))), border_radius=3)
        pygame.draw.circle(surf, (204, 208, 216), (pull_x + int(r * 0.07), pull_y + int(r * 0.14)), max(2, int(r * 0.045)))


# --------------------------------------------------------------------------
# Офис
# --------------------------------------------------------------------------
OFFICE_W = 1920
LEFT_DOOR = pygame.Rect(446, 148, 300, 412)
RIGHT_DOOR = pygame.Rect(1174, 148, 300, 412)
LEFT_PANEL = pygame.Rect(330, 190, 100, 212)
RIGHT_PANEL = pygame.Rect(1490, 190, 100, 212)
MONITOR_RECT = pygame.Rect(840, 360, 240, 200)
OFFICE_LIGHT_SWITCH = pygame.Rect(752, 232, 64, 100)

# Палитра офиса: тёплый бетон, дерево и металл вместо неоновых контуров.
OFF_WALL = (62, 66, 63)
OFF_WALL_DARK = (43, 46, 44)
OFF_WAINSCOT = (68, 53, 40)
OFF_WAINSCOT_DARK = (50, 39, 30)
OFF_TRIM = (104, 86, 62)
OFF_CEIL = (36, 39, 37)
OFF_METAL = (108, 110, 104)
OFF_METAL_LIGHT = (138, 140, 133)
OFF_METAL_DARK = (68, 70, 66)
OFF_DOOR = (96, 99, 95)
OFF_DOOR_DARK = (70, 73, 70)
OFF_FLOOR_A = (44, 46, 43)
OFF_FLOOR_B = (31, 33, 31)
OFF_WOOD = (80, 56, 38)
OFF_WOOD_LIGHT = (112, 80, 52)
OFF_WARM = (255, 206, 138)

_OFFICE_SCENE = None


def _scene_surface():
    global _OFFICE_SCENE
    if _OFFICE_SCENE is None:
        _OFFICE_SCENE = pygame.Surface((OFFICE_W, HEIGHT))
    return _OFFICE_SCENE


def _office_poster(surf, rect, title, accent):
    pygame.draw.rect(surf, (38, 30, 24), rect.inflate(16, 16))
    pygame.draw.rect(surf, (150, 144, 124), rect)
    pygame.draw.rect(surf, (118, 112, 96), rect, 2)
    inner = rect.inflate(-18, -18)
    pygame.draw.rect(surf, (128, 122, 104), inner, 1)
    bx, by = inner.centerx, inner.y + int(inner.height * 0.36)
    pygame.draw.arc(surf, accent, pygame.Rect(bx - 34, by - 34, 68, 72), 0.5, 2.7, 10)
    pygame.draw.arc(surf, (190, 168, 80), pygame.Rect(bx - 30, by - 30, 60, 64), 0.6, 2.6, 4)
    pygame.draw.circle(surf, (110, 96, 62), (bx - 28, by - 32), 5)
    text(surf, title, 13, (54, 48, 38), (inner.centerx, inner.bottom - 36), "center", mono=True, bold=True)
    for i in range(3):
        yy = inner.bottom - 18 + i * 5
        pygame.draw.line(surf, (94, 88, 74), (inner.x + 8, yy), (inner.right - 8, yy), 1)


def _office_window(surf, rect):
    pygame.draw.rect(surf, (40, 43, 42), rect.inflate(18, 18))
    pygame.draw.rect(surf, (12, 20, 30), rect)
    pyro = pygame.Surface(rect.size, pygame.SRCALPHA)
    for i in range(18):
        px = (i * 47 + 13) % rect.width
        py = (i * 31 + 9) % max(1, int(rect.height * 0.7))
        pygame.draw.circle(pyro, (190, 202, 210, 120), (px, py), 1)
    pyro.fill((80, 110, 150, 10))
    surf.blit(pyro, rect.topleft)
    pygame.draw.circle(surf, (206, 210, 196), (rect.right - 54, rect.y + 46), 18)
    skyline = ((0.0, 0.78), (0.16, 0.66), (0.28, 0.74), (0.4, 0.58), (0.52, 0.72), (0.66, 0.62), (0.82, 0.7), (1.0, 0.6))
    for i in range(len(skyline) - 1):
        x1, h1 = skyline[i]
        x2, h2 = skyline[i + 1]
        pygame.draw.polygon(
            surf,
            (15, 20, 26),
            [
                (rect.x + int(rect.width * x1), rect.y + int(rect.height * h1)),
                (rect.x + int(rect.width * x2), rect.y + int(rect.height * h2)),
                (rect.x + int(rect.width * x2), rect.bottom),
                (rect.x + int(rect.width * x1), rect.bottom),
            ],
        )
    for i in range(12):
        px = rect.x + 12 + (i * 37) % max(1, rect.width - 24)
        py = rect.y + int(rect.height * 0.68) + (i * 13) % max(1, int(rect.height * 0.24))
        pygame.draw.rect(surf, (128, 104, 60), (px, py, 4, 5))
    for x in (rect.x + rect.width // 3, rect.x + rect.width * 2 // 3):
        pygame.draw.line(surf, (58, 62, 60), (x, rect.y), (x, rect.bottom), 5)
    pygame.draw.line(surf, (58, 62, 60), (rect.x, rect.centery), (rect.right, rect.centery), 5)
    pygame.draw.rect(surf, (74, 78, 74), rect, 5)
    pygame.draw.rect(surf, (28, 30, 29), rect.inflate(12, 12), 3)


def _office_locker(surf, rect):
    pygame.draw.rect(surf, (72, 76, 72), rect)
    pygame.draw.rect(surf, (48, 50, 47), rect, 3)
    pygame.draw.line(surf, (52, 55, 52), (rect.centerx, rect.y + 6), (rect.centerx, rect.bottom - 6), 2)
    for i in range(5):
        yy = rect.y + 18 + i * 14
        pygame.draw.line(surf, (58, 62, 58), (rect.x + 10, yy), (rect.centerx - 8, yy), 2)
    pygame.draw.circle(surf, (150, 146, 132), (rect.centerx + 12, rect.centery), 4)
    pygame.draw.rect(surf, (60, 64, 60), (rect.x + 10, rect.bottom - 26, 26, 14), 2)


def _office_background(surf, world, t):
    surf.fill(OFF_WALL)
    pygame.draw.rect(surf, OFF_CEIL, (0, 0, OFFICE_W, 92))
    for i in range(9):
        shade = 32 + i
        pygame.draw.rect(surf, (shade, shade + 3, shade + 1), (0, i * 10, OFFICE_W, 10))

    # трубы под потолком
    for y, col in ((18, (58, 60, 56)), (32, (74, 76, 71))):
        pygame.draw.line(surf, col, (0, y), (OFFICE_W, y), 8)
        for x in range(90, OFFICE_W, 230):
            pygame.draw.rect(surf, (92, 94, 88), (x, y - 7, 14, 22), 2)
            pygame.draw.rect(surf, (54, 56, 52), (x + 3, y - 4, 8, 16), 1)

    # стена с мягким градиентом
    pygame.draw.rect(surf, OFF_WALL, (0, 92, OFFICE_W, 464))
    for i in range(36):
        y = 92 + i * 10
        c = 62 - i // 8
        pygame.draw.rect(surf, (c, c + 4, c + 1), (0, y, OFFICE_W, 10))

    for x in range(30, OFFICE_W, 150):
        pygame.draw.line(surf, OFF_WALL_DARK, (x, 92), (x, 402), 2)
        pygame.draw.line(surf, (80, 84, 80), (x + 2, 92), (x + 2, 402), 1)

    # деревянная панель снизу
    pygame.draw.rect(surf, OFF_WAINSCOT, (0, 402, OFFICE_W, 154))
    for x in range(0, OFFICE_W, 96):
        pygame.draw.line(surf, OFF_WAINSCOT_DARK, (x, 406), (x, 548), 2)
        pygame.draw.line(surf, (84, 66, 48), (x + 2, 406), (x + 2, 548), 1)
    pygame.draw.rect(surf, OFF_TRIM, (0, 394, OFFICE_W, 12))
    pygame.draw.rect(surf, (34, 30, 26), (0, 404, OFFICE_W, 3))
    pygame.draw.rect(surf, OFF_WAINSCOT_DARK, (0, 548, OFFICE_W, 8))
    pygame.draw.rect(surf, (24, 22, 20), (0, 556, OFFICE_W, 3))

    # кафельный пол в перспективе
    pygame.draw.rect(surf, (26, 28, 27), (0, 556, OFFICE_W, HEIGHT - 556))
    ys = [556.0]
    y = 556.0
    step = 8.0
    while y < HEIGHT:
        y += step
        step *= 1.22
        ys.append(min(float(HEIGHT), y))
    for i in range(len(ys) - 1):
        col = OFF_FLOOR_A if i % 2 == 0 else OFF_FLOOR_B
        pygame.draw.rect(surf, col, (0, int(ys[i]), OFFICE_W, int(ys[i + 1] - ys[i]) + 1))
    for x in range(-800, OFFICE_W + 801, 130):
        pygame.draw.line(surf, (22, 24, 22), (960, 330), (x, HEIGHT), 2)
    pygame.draw.line(surf, (18, 20, 18), (0, 556), (OFFICE_W, 556), 4)

    # лампа на потолке
    flick = 1.0
    if world.power_out or not world.office_light:
        flick = 0.0
    elif world.power < 20:
        flick = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 37.0))
    if flick > 0:
        _glow(surf, (960, 120), 250, OFF_WARM, int(18 * flick))
    pygame.draw.rect(surf, (86, 88, 82), (770, 34, 380, 18), border_radius=5)
    pygame.draw.rect(surf, (52, 54, 50), (770, 34, 380, 18), 2, border_radius=5)
    if flick > 0:
        pygame.draw.rect(surf, (232, 222, 188), (790, 52, 340, 7))
        _glow(surf, (960, 62), 170, (255, 230, 180), int(13 * flick))
    else:
        pygame.draw.rect(surf, (64, 66, 62), (790, 52, 340, 7))
        pygame.draw.rect(surf, (36, 38, 36), (796, 54, 328, 3))


def _draw_doorway(surf, rect, side, world, t):
    # тёмный коридор за дверью
    pygame.draw.rect(surf, (7, 8, 9), rect)
    inner = rect.inflate(-34, -34)
    pygame.draw.rect(surf, (11, 12, 13), inner)
    pygame.draw.rect(surf, (20, 22, 22), inner, 2)
    far = pygame.Rect(0, 0, inner.width // 3, inner.height // 3)
    far.center = (rect.centerx, rect.y + int(rect.height * 0.46))
    pygame.draw.rect(surf, (9, 10, 11), far)
    pygame.draw.rect(surf, (22, 24, 24), far, 2)

    # металлическая рама
    frame = rect.inflate(26, 26)
    pygame.draw.rect(surf, (28, 30, 28), frame)
    pygame.draw.rect(surf, OFF_METAL_DARK, frame, 10)
    pygame.draw.rect(surf, OFF_METAL, frame.inflate(-8, -8), 3)
    for rx in range(frame.left + 12, frame.right, 46):
        pygame.draw.circle(surf, (150, 152, 146), (rx, frame.top + 7), 2)
        pygame.draw.circle(surf, (150, 152, 146), (rx, frame.bottom - 7), 2)
    for ry in range(frame.top + 12, frame.bottom, 46):
        pygame.draw.circle(surf, (150, 152, 146), (frame.left + 7, ry), 2)
        pygame.draw.circle(surf, (150, 152, 146), (frame.right - 7, ry), 2)

    # лампа над дверью
    lamp_rect = pygame.Rect(rect.centerx - 42, rect.y - 46, 84, 16)
    pygame.draw.rect(surf, (44, 46, 43), lamp_rect, border_radius=3)
    pygame.draw.rect(surf, (72, 74, 70), lamp_rect, 2, border_radius=3)

    lit = world.lights[side]
    if lit:
        light = pygame.Surface((rect.width + 72, rect.height + 32), pygame.SRCALPHA)
        w, h = rect.width + 72, rect.height + 32
        pygame.draw.polygon(light, (255, 196, 118, 58), [(36, 0), (w - 36, 0), (w, h), (0, h)])
        surf.blit(light, (rect.x - 36, rect.y - 8))
        _glow(surf, (rect.centerx, rect.y - 12), 100, (255, 204, 132), 80)
        pygame.draw.circle(surf, (255, 234, 184), (rect.centerx, rect.y - 14), 7)
        pygame.draw.rect(surf, (170, 146, 104), frame, 3)
    else:
        pygame.draw.circle(surf, (48, 50, 46), (rect.centerx, rect.y - 14), 7)

    at_door = world.at_door(side)
    if at_door:
        _door_figure(surf, rect, at_door[0], lit, t, reveal=at_door[0].appear)

    # опускающаяся металлическая дверь
    anim = world.door_anim[side]
    if anim > 0.02:
        h = int(rect.height * anim)
        door = pygame.Rect(rect.x, rect.y, rect.width, h)
        pygame.draw.rect(surf, OFF_DOOR_DARK, door)
        pygame.draw.rect(surf, OFF_DOOR, door, 3)
        for yy in range(door.top + 12, door.bottom, 28):
            pygame.draw.line(surf, (54, 56, 52), (door.left + 8, yy), (door.right - 8, yy), 5)
            pygame.draw.line(surf, (126, 128, 122), (door.left + 8, yy + 2), (door.right - 8, yy + 2), 2)
        bar = pygame.Rect(door.x, door.bottom - 16, door.width, 16)
        pygame.draw.rect(surf, (46, 48, 44), bar)
        for i in range(0, door.width, 26):
            pygame.draw.polygon(
                surf,
                (166, 132, 44),
                [
                    (bar.x + i, bar.bottom),
                    (bar.x + i + 13, bar.top),
                    (bar.x + i + 20, bar.top),
                    (bar.x + i + 7, bar.bottom),
                ],
            )
    pygame.draw.rect(surf, (30, 32, 30), (rect.x - 10, rect.bottom, rect.width + 20, 8))


def _door_figure(surf, rect, monkey, lit: bool, t: float, reveal: float = 1.0):
    cx = rect.centerx
    cy = rect.y + int(rect.height * 0.52)
    if lit:
        draw_monkey(surf, cx, cy, 1.02, monkey.kind, t, reveal=reveal)
        return
    body = pygame.Rect(0, 0, 132, 210)
    body.midbottom = (cx, rect.bottom - 6)
    pygame.draw.ellipse(surf, (5, 5, 9), body)
    pygame.draw.circle(surf, (5, 5, 9), (cx, cy), 62)
    base = MONKEYS[monkey.kind].get("fur", MONKEYS[monkey.kind]["color"])
    dim = tuple(max(40, int(c * 0.55)) for c in base)
    reveal = max(0.0, min(1.0, reveal))
    if monkey.kind == "deaf":
        for ex, ey, rr in ((-24, -10, 5), (24, -10, 5), (0, -38, 4), (-40, 12, 3), (40, 12, 3)):
            appear = 1.0 if rr > 4 or ey > -30 else reveal
            _glow(surf, (cx + ex, cy + ey), int(rr * 3.2), (255, 160, 60), int(55 * appear))
            pygame.draw.circle(surf, dim, (cx + ex, cy + ey), int(rr * appear))
    elif monkey.kind == "blind":
        band = pygame.Rect(cx - 44, cy - 22, 88, 22)
        pygame.draw.rect(surf, (96, 94, 88), band, border_radius=3)
        pygame.draw.rect(surf, (58, 56, 54), band, 2, border_radius=3)
        if reveal > 0.02:
            hand = (cx + 54, cy + 36)
            tip = (cx + 86, cy + 36 - int(120 * reveal))
            pygame.draw.line(surf, (150, 150, 158), hand, tip, 3)
            _glow(surf, tip, 7, (255, 74, 64), int(70 * reveal))
            pygame.draw.circle(surf, (170, 50, 50), tip, 3)
    else:
        mw = int(30 + 42 * reveal)
        pygame.draw.line(surf, (110, 112, 122), (cx - mw // 2, cy + 30), (cx + mw // 2, cy + 30), 4)
        if reveal > 0.15:
            for i in range(6):
                tx = cx - mw // 2 + mw * i // 5
                tick = max(2, int(6 * reveal))
                pygame.draw.line(surf, (150, 152, 162), (tx, cy + 30), (tx, cy + 30 + tick), 2)
                pygame.draw.line(surf, (150, 152, 162), (tx, cy + 34), (tx, cy + 34 - tick), 2)


def _control_panel(surf, rect, side: str, world, hotspots):
    pygame.draw.rect(surf, (34, 36, 34), rect.inflate(10, 10), border_radius=7)
    pygame.draw.rect(surf, (104, 106, 100), rect, border_radius=5)
    pygame.draw.rect(surf, (62, 64, 60), rect, 2, border_radius=5)
    for cx, cy in (
        (rect.x + 7, rect.y + 7),
        (rect.right - 7, rect.y + 7),
        (rect.x + 7, rect.bottom - 7),
        (rect.right - 7, rect.bottom - 7),
    ):
        pygame.draw.circle(surf, (172, 174, 166), (cx, cy), 2)
    text(surf, "ПУЛЬТ", 11, (42, 44, 42), (rect.centerx, rect.y + 6), "center", mono=True)
    door_rect = pygame.Rect(rect.x + 8, rect.y + 26, rect.width - 16, 78)
    light_rect = pygame.Rect(rect.x + 8, rect.y + 114, rect.width - 16, 78)
    closed = world.doors[side]
    lit = world.lights[side]
    button(surf, door_rect, "ДВЕРЬ", active=closed, color=(186, 76, 62), size=14, sub="ЗАКРЫТА" if closed else "ОТКРЫТА")
    button(surf, light_rect, "СВЕТ", active=lit, color=(206, 168, 74), size=14, sub="ВКЛ" if lit else "ВЫКЛ")
    pygame.draw.circle(surf, (230, 84, 68) if closed else (46, 104, 72), (rect.x + 11, rect.y + 17), 3)
    pygame.draw.circle(surf, (245, 202, 96) if lit else (58, 60, 56), (rect.right - 11, rect.y + 17), 3)
    hotspots[f"door_{side}"] = door_rect
    hotspots[f"light_{side}"] = light_rect


def _office_light_switch(surf, world, wide):
    rect = OFFICE_LIGHT_SWITCH
    on = world.office_light
    pygame.draw.rect(surf, (32, 34, 32), rect.inflate(10, 10), border_radius=5)
    pygame.draw.rect(surf, (120, 122, 114), rect, border_radius=4)
    pygame.draw.rect(surf, (72, 74, 68), rect, 2, border_radius=4)
    for cx, cy in (
        (rect.x + 8, rect.y + 8),
        (rect.right - 8, rect.y + 8),
        (rect.x + 8, rect.bottom - 8),
        (rect.right - 8, rect.bottom - 8),
    ):
        pygame.draw.circle(surf, (164, 166, 158), (cx, cy), 2)
    text(surf, "СВЕТ", 12, (38, 40, 38), (rect.centerx, rect.y + 5), "center", mono=True, bold=True, shadow=False)
    pygame.draw.circle(
        surf,
        (110, 220, 130) if on else (128, 48, 42),
        (rect.x + 13, rect.y + 36),
        4,
    )
    pivot = (rect.centerx, rect.y + 52)
    end = (rect.centerx, rect.y + 32 if on else rect.y + 72)
    pygame.draw.line(surf, (44, 46, 42), (pivot[0] - 5, pivot[1]), (pivot[0] + 5, pivot[1]), 2)
    pygame.draw.line(surf, (34, 36, 33), pivot, end, 8)
    pygame.draw.line(surf, (226, 226, 218), pivot, end, 4)
    pygame.draw.circle(surf, (238, 238, 230), end, 7)
    pygame.draw.circle(surf, (150, 152, 144), end, 7, 2)
    text(
        surf,
        "ВКЛ" if on else "ВЫКЛ",
        12,
        (226, 228, 218) if on else (238, 156, 140),
        (rect.centerx, rect.y + 78),
        "center",
        mono=True,
        bold=True,
        shadow=False,
    )
    wide["office_light"] = rect.inflate(10, 10)


def _draw_desk(surf):
    pygame.draw.polygon(surf, (40, 30, 24), [(430, 548), (1490, 548), (1610, 730), (310, 730)])
    pygame.draw.polygon(surf, OFF_WOOD, [(430, 548), (1490, 548), (1610, 720), (310, 720)])
    pygame.draw.polygon(surf, OFF_WOOD_LIGHT, [(430, 548), (1490, 548), (1502, 574), (418, 574)])
    for i in range(14):
        y = 580 + i * 11
        pygame.draw.line(surf, (68, 48, 34), (350 + i * 8, y), (1560 - i * 6, y), 1)
    pygame.draw.line(surf, (132, 96, 62), (430, 548), (1490, 548), 3)
    pygame.draw.line(surf, (30, 22, 18), (430, 548), (310, 720), 4)
    pygame.draw.line(surf, (30, 22, 18), (1490, 548), (1610, 720), 4)
    pygame.draw.line(surf, (22, 16, 13), (310, 720), (1610, 720), 5)


def _draw_papers(surf):
    for x, y, w, h in ((600, 592, 100, 66), (620, 612, 88, 58), (1260, 600, 96, 64)):
        pygame.draw.rect(surf, (196, 190, 170), (x, y, w, h))
        pygame.draw.rect(surf, (150, 146, 130), (x, y, w, h), 1)
        for i in range(4):
            pygame.draw.line(surf, (120, 118, 110), (x + 8, y + 12 + i * 12), (x + w - 10, y + 12 + i * 12), 1)


def _draw_mug(surf):
    x, y = 1240, 498
    pygame.draw.rect(surf, (150, 140, 122), (x, y, 40, 50), border_radius=4)
    pygame.draw.rect(surf, (108, 100, 86), (x, y, 40, 50), 2, border_radius=4)
    pygame.draw.ellipse(surf, (62, 42, 30), (x + 4, y - 3, 32, 8))
    pygame.draw.arc(surf, (150, 140, 122), (x + 34, y + 12, 22, 26), -1.2, 1.2, 5)
    pygame.draw.rect(surf, (74, 60, 48), (x + 4, y + 46, 32, 4), border_radius=2)


def _draw_crt(surf, world, t, wide):
    shell = pygame.Rect(MONITOR_RECT.x - 14, MONITOR_RECT.y - 14, MONITOR_RECT.width + 28, MONITOR_RECT.height + 28)
    pygame.draw.rect(surf, (118, 116, 106), shell, border_radius=16)
    pygame.draw.rect(surf, (86, 84, 76), shell, 3, border_radius=16)
    for i in range(6):
        pygame.draw.line(surf, (96, 94, 86), (shell.right - 26, shell.y + 18 + i * 6), (shell.right - 10, shell.y + 18 + i * 6), 1)
    screen = MONITOR_RECT.inflate(-24, -30)
    pygame.draw.rect(surf, (12, 24, 20), screen, border_radius=6)
    _glow(surf, screen.center, 120, (60, 180, 120), 16)
    for yy in range(screen.top + 2, screen.bottom, 4):
        pygame.draw.line(surf, (16, 38, 32), (screen.left + 2, yy), (screen.right - 2, yy), 1)
    text(surf, "BOMBANANA", 18, (96, 210, 140), (screen.centerx, screen.centery - 26), "center", bold=True, mono=True)
    text(surf, "SECURITY", 12, (64, 142, 102), (screen.centerx, screen.centery - 2), "center", mono=True)
    text(surf, "SPACE — КАМЕРЫ", 12, (120, 210, 160), (screen.centerx, screen.centery + 24), "center", mono=True)
    text(surf, "H — ВЗЛОМ", 11, (96, 200, 150), (screen.centerx, screen.centery + 42), "center", mono=True)
    pygame.draw.circle(surf, (90, 220, 130), (shell.x + 18, shell.bottom - 16), 4)
    wide["monitor"] = shell


def _draw_tablet_device(surf, wide):
    rect = pygame.Rect(704, 590, 196, 106)
    pygame.draw.polygon(
        surf,
        (16, 18, 20),
        [(rect.x + 8, rect.y + 6), (rect.right - 6, rect.y), (rect.right, rect.bottom), (rect.x, rect.bottom - 10)],
    )
    pygame.draw.polygon(
        surf,
        (44, 48, 54),
        [(rect.x + 12, rect.y + 10), (rect.right - 12, rect.y + 4), (rect.right - 6, rect.bottom - 6), (rect.x + 6, rect.bottom - 14)],
    )
    screen = pygame.Rect(rect.x + 22, rect.y + 22, rect.width - 50, rect.height - 44)
    pygame.draw.rect(surf, (8, 18, 16), screen, border_radius=4)
    _glow(surf, screen.center, 52, (70, 210, 150), 16)
    for y in range(screen.top + 3, screen.bottom - 2, 4):
        pygame.draw.line(surf, (12, 30, 24), (screen.x + 2, y), (screen.right - 2, y), 1)
    text(surf, "HACK", 15, (108, 228, 166), (screen.centerx, screen.centery - 10), "center", bold=True, mono=True)
    text(surf, "H", 13, (150, 240, 190), (screen.centerx, screen.centery + 10), "center", bold=True, mono=True)
    pygame.draw.circle(surf, (96, 224, 152), (rect.x + 16, rect.bottom - 24), 3)
    wide["tablet"] = rect.inflate(18, 18)


def _draw_fan(surf, t):
    center = (1124, 500)
    pygame.draw.rect(surf, (58, 60, 56), (center[0] - 6, center[1] + 32, 12, 30))
    pygame.draw.rect(surf, (44, 46, 43), (center[0] - 26, center[1] + 58, 52, 8), border_radius=4)
    pygame.draw.circle(surf, (38, 40, 37), center, 46)
    pygame.draw.circle(surf, (86, 88, 82), center, 46, 3)
    for i in range(3):
        ang = t * 7.0 + i * 2 * math.pi / 3
        end = (int(center[0] + math.cos(ang) * 34), int(center[1] + math.sin(ang) * 34))
        pygame.draw.line(surf, (96, 102, 96), center, end, 8)
        pygame.draw.circle(surf, (126, 132, 124), end, 9)
    for r in (16, 30, 44):
        pygame.draw.circle(surf, (70, 72, 68), center, r, 1)
    pygame.draw.circle(surf, (24, 26, 24), center, 9)


def _draw_office_scene(surf, world, t, wide):
    _office_background(surf, world, t)
    _office_window(surf, pygame.Rect(64, 158, 250, 210))
    _office_poster(surf, pygame.Rect(120, 414, 168, 112), "BOMBANANA!", (214, 190, 70))
    _office_poster(surf, pygame.Rect(890, 142, 130, 120), "BOMBANANA!", (214, 190, 70))
    _office_poster(surf, pygame.Rect(1660, 150, 168, 132), "СМЕНА 12", (180, 70, 60))
    _office_locker(surf, pygame.Rect(1690, 320, 170, 220))
    _draw_doorway(surf, LEFT_DOOR, "left", world, t)
    _draw_doorway(surf, RIGHT_DOOR, "right", world, t)
    _control_panel(surf, LEFT_PANEL, "left", world, wide)
    _control_panel(surf, RIGHT_PANEL, "right", world, wide)
    _office_light_switch(surf, world, wide)
    _draw_desk(surf)
    _draw_papers(surf)
    _draw_tablet_device(surf, wide)
    _draw_mug(surf)
    _draw_crt(surf, world, t, wide)
    _draw_fan(surf, t)


def _pan_arrow(surf, x, direction, t):
    alpha = 46 + int(26 * (0.5 + 0.5 * math.sin(t * 3.0)))
    chev = pygame.Surface((26, 84), pygame.SRCALPHA)
    if direction < 0:
        pts = [(20, 4), (6, 42), (20, 80)]
    else:
        pts = [(6, 4), (20, 42), (6, 80)]
    pygame.draw.lines(chev, (226, 216, 190, alpha), False, pts, 4)
    surf.blit(chev, (x, 424))


def _draw_office_hud(surf, world, t, night):
    pygame.draw.rect(surf, (20, 22, 22), (24, 20, 250, 96), border_radius=10)
    pygame.draw.rect(surf, (96, 100, 94), (24, 20, 250, 96), 2, border_radius=10)
    text(surf, world.clock_text(), 44, (236, 198, 112), (42, 28), mono=True, bold=True)
    text(surf, f"НОЧЬ {night}", 18, (168, 172, 162), (44, 82), mono=True)

    power_color = RED if world.power < 20 else (GREEN if world.power > 55 else AMBER)
    pygame.draw.rect(surf, (20, 22, 22), (1006, 20, 250, 108), border_radius=10)
    pygame.draw.rect(surf, (96, 100, 94), (1006, 20, 250, 108), 2, border_radius=10)
    text(surf, "ЭНЕРГИЯ", 15, TEXT_DIM, (1024, 30), mono=True)
    text(surf, f"{int(round(world.power))}%", 34, power_color, (1238, 26), "right", mono=True, bold=True)
    for i in range(5):
        bar = pygame.Rect(1024 + i * 44, 82, 34, 14)
        filled = i < world.power_usage()
        pygame.draw.rect(surf, (58, 60, 56) if not filled else power_color, bar, border_radius=3)
    text(surf, "РАСХОД", 11, TEXT_DIM, (1024, 62), mono=True)
    if world.power < 20 and int(t * 3) % 2 == 0:
        text(surf, "ЭНЕРГИЯ НА ИСХОДЕ", 18, RED, (1131, 138), "center", mono=True, bold=True)

    objective = pygame.Rect(510, 20, 260, 70)
    pygame.draw.rect(surf, (20, 22, 22), objective, border_radius=10)
    pygame.draw.rect(surf, (96, 100, 94), objective, 2, border_radius=10)
    done = bool(world.hacked)
    text(surf, "ЦЕЛЬ", 12, TEXT_DIM, (objective.x + 16, objective.y + 10), mono=True)
    text(
        surf,
        f"ВЗЛОМ {len(world.hacked)}/1",
        26,
        GREEN if done else AMBER,
        (objective.x + 16, objective.y + 26),
        mono=True,
        bold=True,
    )
    text(
        surf,
        "ВЫПОЛНЕНО" if done else "H — ПЛАНШЕТ",
        11,
        GREEN if done else TEXT_DIM,
        (objective.right - 14, objective.y + 14),
        "right",
        mono=True,
    )

    if world.hack_timer > 0 and world.hack_message:
        alpha = 255 if world.hack_timer > 0.8 else int(255 * world.hack_timer / 0.8)
        ok = world.hack_message.endswith("ВЗЛОМАН")
        toast = pygame.Rect(340, 96, 600, 38)
        pygame.draw.rect(surf, (10, 26, 16) if ok else (34, 12, 10), toast, border_radius=8)
        pygame.draw.rect(surf, GREEN if ok else RED, toast, 2, border_radius=8)
        text(
            surf,
            world.hack_message,
            18,
            (150, 235, 180) if ok else (255, 150, 136),
            (toast.centerx, toast.y + 8),
            "center",
            bold=True,
            alpha=alpha,
        )

    pygame.draw.rect(surf, (20, 22, 22), (24, 636, 300, 62), border_radius=10)
    pygame.draw.rect(surf, (96, 100, 94), (24, 636, 300, 62), 2, border_radius=10)
    text(surf, "ШУМ", 15, TEXT_DIM, (40, 644), mono=True)
    noise_rect = pygame.Rect(40, 668, 264, 16)
    pygame.draw.rect(surf, (44, 46, 42), noise_rect, border_radius=4)
    noise_color = RED if world.noise > 60 else (AMBER if world.noise > 25 else GREEN)
    fill = pygame.Rect(noise_rect.x, noise_rect.y, int(noise_rect.width * world.noise / 100.0), noise_rect.height)
    pygame.draw.rect(surf, noise_color, fill, border_radius=4)
    for i in range(1, 6):
        x = noise_rect.x + noise_rect.width * i / 6
        pygame.draw.line(surf, (20, 22, 20), (x, noise_rect.y), (x, noise_rect.bottom), 1)

    text(
        surf,
        "A/D — осмотреться   SPACE — камеры   H — планшет взлома",
        13,
        TEXT_DIM,
        (1256, 674),
        "right",
        mono=True,
    )
    text(
        surf,
        "Q/E — двери   Z/C — свет у двери   L — лампа   ESC — пауза",
        13,
        TEXT_DIM,
        (1256, 694),
        "right",
        mono=True,
    )

    deaf_at_door = any(
        monkey.kind == "deaf"
        for side in ("left", "right")
        for monkey in world.at_door(side)
    )
    if deaf_at_door:
        seen = world.office_light or world.monitor_open or any(world.lights.values())
        if seen and int(t * 4) % 2 == 0:
            warn = pygame.Rect(406, 136, 468, 38)
            pygame.draw.rect(surf, (36, 10, 10), warn, border_radius=8)
            pygame.draw.rect(surf, RED, warn, 2, border_radius=8)
            text(
                surf,
                "ГЛУХОЙ ВИДИТ СВЕТ — ВЫКЛЮЧИ ЛАМПУ (L)",
                16,
                (255, 156, 142),
                (warn.centerx, warn.y + 9),
                "center",
                bold=True,
            )
        elif not seen:
            calm = pygame.Rect(452, 136, 376, 34)
            pygame.draw.rect(surf, (10, 26, 18), calm, border_radius=7)
            pygame.draw.rect(surf, (58, 138, 92), calm, 2, border_radius=7)
            text(
                surf,
                "ТЕМНО — ГЛУХОЙ ТЕБЯ НЕ ВИДИТ",
                14,
                (128, 200, 150),
                (calm.centerx, calm.y + 8),
                "center",
                mono=True,
            )

    if world.hint_timer > 0 and world.hint_text:
        alpha = 255 if world.hint_timer > 1.0 else int(255 * world.hint_timer)
        hint_rect = pygame.Rect(340, 596, 600, 40)
        pygame.draw.rect(surf, (30, 24, 14), hint_rect, border_radius=8)
        pygame.draw.rect(surf, AMBER, hint_rect, 2, border_radius=8)
        text(surf, world.hint_text, 20, AMBER, (hint_rect.centerx, hint_rect.y + 9), "center", bold=True, alpha=alpha)


def draw_office(surf, world, t: float, hotspots: dict, night: int, pan: float = 0.0):
    scene = _scene_surface()
    wide: dict = {}
    _draw_office_scene(scene, world, t, wide)

    pan = max(-1.0, min(1.0, pan))
    offset = int(round((pan + 1.0) * 0.5 * (OFFICE_W - WIDTH)))
    surf.blit(scene, (-offset, 0))

    for key, rect in wide.items():
        hotspots[key] = rect.move(-offset, 0)

    if not world.office_light:
        shadow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shadow.fill((2, 5, 10, 132))
        surf.blit(shadow, (0, 0))
        screen = MONITOR_RECT.move(-offset, 0).inflate(-24, -30)
        _glow(surf, screen.center, 120, (50, 170, 120), 26)
        switch = OFFICE_LIGHT_SWITCH.move(-offset, 0)
        _glow(surf, (switch.x + 13, switch.y + 36), 28, (210, 72, 56), 28)

    if pan > -0.97:
        _pan_arrow(surf, 10, -1, t)
    if pan < 0.97:
        _pan_arrow(surf, WIDTH - 36, 1, t)

    _draw_office_hud(surf, world, t, night)

    draw_vignette(surf)


# --------------------------------------------------------------------------
# Планшет и взлом
# --------------------------------------------------------------------------
def draw_glyph(surf, center, radius: float, index: int, color, width: int = 3):
    """Девять процедурных символов для головоломки."""
    x, y = int(center[0]), int(center[1])
    r = max(4, int(radius))
    if index == 0:
        pygame.draw.circle(surf, color, (x, y), r, width)
        pygame.draw.circle(surf, color, (x, y), max(2, r // 4))
    elif index == 1:
        pygame.draw.polygon(
            surf,
            color,
            [(x, y - r), (x + int(r * 0.92), y + int(r * 0.72)), (x - int(r * 0.92), y + int(r * 0.72))],
            width,
        )
    elif index == 2:
        pygame.draw.rect(surf, color, (x - r, y - r, 2 * r, 2 * r), width, border_radius=3)
    elif index == 3:
        pygame.draw.polygon(surf, color, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)], width)
    elif index == 4:
        thick = max(3, r // 3)
        pygame.draw.rect(surf, color, (x - r, y - thick, 2 * r, 2 * thick))
        pygame.draw.rect(surf, color, (x - thick, y - r, 2 * thick, 2 * r))
    elif index == 5:
        pygame.draw.line(surf, color, (x - r, y - r), (x + r, y + r), width)
        pygame.draw.line(surf, color, (x + r, y - r), (x - r, y + r), width)
    elif index == 6:
        for step in (-1, 0, 1):
            yy = y + step * int(r * 0.55)
            pygame.draw.line(surf, color, (x - r, yy), (x + r, yy), width)
    elif index == 7:
        points = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.45
            ang = -math.pi / 2 + i * math.pi / 5
            points.append((x + int(math.cos(ang) * rr), y + int(math.sin(ang) * rr)))
        pygame.draw.polygon(surf, color, points, width)
    else:
        points = []
        for i in range(6):
            ang = -math.pi / 2 + i * math.pi / 3
            points.append((x + int(math.cos(ang) * r), y + int(math.sin(ang) * r)))
        pygame.draw.polygon(surf, color, points, width)


def _glyph_cell(surf, rect, glyph: int, color, *, active: bool = False, dim: bool = False, hotkey: str | None = None):
    fill = (12, 20, 22) if not active else (16, 34, 30)
    border = color if active else (54, 72, 76)
    if dim:
        fill = (14, 15, 18)
        border = (44, 46, 56)
    pygame.draw.rect(surf, fill, rect, border_radius=8)
    pygame.draw.rect(surf, border, rect, 2, border_radius=8)
    draw_glyph(surf, rect.center, rect.width * 0.3, glyph, (70, 78, 84) if dim else color, 3)


def _hidden_cell(surf, rect):
    pygame.draw.rect(surf, (12, 16, 20), rect, border_radius=8)
    pygame.draw.rect(surf, (60, 64, 74), rect, 2, border_radius=8)
    text(surf, "?", 30, (104, 108, 120), rect.center, "center", bold=True, mono=True)


def draw_tablet(surf, world, t: float, hotspots: dict):
    surf.fill((3, 5, 8))
    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.circle(glow, (40, 160, 130, 20), (WIDTH // 2, 330), 420)
    surf.blit(glow, (0, 0))

    frame = pygame.Rect(108, 42, 1064, 636)
    pygame.draw.rect(surf, (11, 15, 18), frame, border_radius=18)
    pygame.draw.rect(surf, (58, 88, 84), frame, 3, border_radius=18)
    pygame.draw.rect(surf, (24, 36, 36), frame.inflate(-16, -16), 1, border_radius=14)

    text(surf, "ПЛАНШЕТ — ВЗЛОМ", 28, CYAN, (frame.x + 28, frame.y + 12), bold=True, mono=True)
    text(
        surf,
        "СИСТЕМА BOMBANANA · H / ESC — ЗАКРЫТЬ",
        11,
        TEXT_DIM,
        (frame.x + 28, frame.y + 48),
        mono=True,
    )
    close = pygame.Rect(frame.right - 148, frame.y + 14, 120, 42)
    button(surf, close, "ЗАКРЫТЬ", color=AMBER, size=15)
    hotspots["tablet_close"] = close

    hacked_count = len(world.hacked)
    text(
        surf,
        f"ВЗЛОМАНО: {hacked_count}/1",
        13,
        GREEN if hacked_count else TEXT_DIM,
        (frame.right - 168, frame.y + 64),
        "right",
        mono=True,
        bold=bool(hacked_count),
    )

    left = pygame.Rect(frame.x + 24, frame.y + 92, 246, frame.h - 116)
    panel(surf, left, fill=(13, 19, 21), border=(52, 76, 74))
    text(surf, "ЦЕЛИ", 14, TEXT_DIM, (left.x + 14, left.y + 12), mono=True, bold=True)

    target = world.hack_target
    for index, kind in enumerate(("blind", "mute", "deaf")):
        rect = pygame.Rect(left.x + 12, left.y + 42 + index * 108, left.w - 24, 96)
        is_hacked = kind in world.hacked
        is_active = kind == target and not is_hacked
        color = MONKEYS[kind]["color"]
        tone = GREEN if is_hacked else color
        fill = (18, 34, 27) if is_hacked else ((22, 28, 32) if is_active else (15, 18, 22))
        pygame.draw.rect(surf, fill, rect, border_radius=8)
        pygame.draw.rect(surf, tone if (is_active or is_hacked) else (54, 58, 70), rect, 2, border_radius=8)
        pygame.draw.rect(surf, tone, (rect.x, rect.y + 8, 4, rect.h - 16), border_radius=2)
        text(surf, MONKEYS[kind]["name"], 18, tone, (rect.x + 16, rect.y + 12), bold=True)
        stage = world.hack_stage[kind]
        if is_hacked:
            status = "ВЗЛОМАН"
            status_color = GREEN
        elif not world.stage_ready(kind):
            status = f"ЖДИ {world.gate_clock(stage)}"
            status_color = (206, 154, 96) if is_active else TEXT_DIM
        else:
            status = f"ЭТАП {min(stage + 1, HACK_STAGES)}/{HACK_STAGES} · {world.hack_progress[kind]}/{HACK_LEN}"
            status_color = TEXT_DIM if not is_active else CYAN
        text(surf, status, 13, status_color, (rect.x + 16, rect.y + 40), mono=True, bold=is_hacked)
        bar = pygame.Rect(rect.x + 16, rect.bottom - 22, rect.w - 32, 9)
        pygame.draw.rect(surf, (30, 34, 40), bar, border_radius=4)
        progress = world.hack_progress[kind] / float(HACK_LEN)
        if is_hacked:
            progress = 1.0
        if progress > 0:
            filled = bar.copy()
            filled.width = max(3, int(bar.width * progress))
            pygame.draw.rect(surf, GREEN if is_hacked else color, filled, border_radius=4)
        if not is_hacked:
            hotspots[f"hack_target_{kind}"] = rect

    hint = pygame.Rect(left.x + 12, left.bottom - 92, left.w - 24, 78)
    text(
        surf,
        "Последовательность видна",
        11,
        TEXT_DIM,
        (hint.centerx, hint.y),
        "center",
        mono=True,
    )
    text(
        surf,
        "5 секунд, потом жми СКАН.",
        11,
        TEXT_DIM,
        (hint.centerx, hint.y + 18),
        "center",
        mono=True,
    )
    text(
        surf,
        "Ошибка сбрасывает этап",
        11,
        (210, 150, 120),
        (hint.centerx, hint.y + 40),
        "center",
        mono=True,
    )

    main = pygame.Rect(frame.x + 286, frame.y + 92, frame.w - 310, frame.h - 116)
    panel(surf, main, fill=(10, 17, 19), border=(52, 76, 74))
    target_name = MONKEYS[target]["name"] if target in MONKEYS else "—"
    stage = min(world.hack_stage.get(target, 0), HACK_STAGES - 1)
    gate_ready = world.stage_ready(target)
    reveal = world.hack_reveal.get(target, 0.0)
    text(surf, f"ЦЕЛЬ: {target_name}", 16, MONKEYS[target]["color"] if target in MONKEYS else TEXT, (main.x + 18, main.y + 12), mono=True, bold=True)
    text(
        surf,
        f"ЭТАП {min(world.hack_stage.get(target, 0) + 1, HACK_STAGES)}/{HACK_STAGES}",
        13,
        GREEN if gate_ready else (206, 154, 96),
        (main.right - 18, main.y + 16),
        "right",
        mono=True,
        bold=True,
    )

    sequence = world.hack_sequences[target][stage]
    box = 56
    gap = 14
    total = HACK_LEN * box + (HACK_LEN - 1) * gap
    sx = main.centerx - total // 2
    sy = main.y + 38
    progress = world.hack_progress[target]
    for i, glyph in enumerate(sequence):
        cell = pygame.Rect(sx + i * (box + gap), sy, box, box)
        done = i < progress
        known = done or reveal > 0.0 or target in world.hacked
        if known:
            _glyph_cell(surf, cell, glyph, GREEN if done else AMBER, active=done)
        else:
            _hidden_cell(surf, cell)

    pips = HACK_LEN * 24 + (HACK_LEN - 1) * 8
    px = main.centerx - pips // 2
    for i in range(HACK_LEN):
        pip = pygame.Rect(px + i * 32, sy + box + 10, 24, 10)
        pygame.draw.rect(surf, GREEN if i < progress else (40, 44, 50), pip, border_radius=4)

    scan_enabled = (
        world.office_light
        and target not in world.hacked
        and gate_ready
        and world.hack_scan_cd[target] <= 0.0
    )
    if reveal > 0.0:
        scan_label = "ВИДНО"
        scan_enabled = False
    elif world.hack_scan_cd[target] > 0.0:
        scan_label = f"СКАН {world.hack_scan_cd[target]:.1f}"
        scan_enabled = False
    elif not gate_ready:
        scan_label = "ЗАКРЫТО"
        scan_enabled = False
    elif not world.office_light:
        scan_label = "НУЖЕН СВЕТ"
        scan_enabled = False
    else:
        scan_label = "СКАН"
    scan = pygame.Rect(main.right - 158, main.y + 104, 140, 34)
    button(surf, scan, scan_label, enabled=scan_enabled, color=CYAN, size=13)
    if scan_enabled:
        hotspots["hack_scan"] = scan

    if reveal > 0.0:
        label = "СИМВОЛЫ — НАЖИМАЙ ПО ПОРЯДКУ"
        label_color = TEXT_DIM
    else:
        label = "ПОСЛЕДОВАТЕЛЬНОСТЬ СКРЫТА — НАЖМИ СКАН"
        label_color = (210, 160, 90)
    text(
        surf,
        label,
        12,
        label_color,
        (main.centerx, main.y + 122),
        "center",
        mono=True,
    )

    cell = 100
    gap = 16
    grid_total = 3 * cell + 2 * gap
    gx = main.centerx - grid_total // 2
    gy = main.y + 146
    light_on = world.office_light and target not in world.hacked and gate_ready
    for index in range(9):
        row, col = divmod(index, 3)
        rect = pygame.Rect(gx + col * (cell + gap), gy + row * (cell + gap), cell, cell)
        _glyph_cell(surf, rect, index, CYAN, dim=not light_on)
        if light_on:
            hotspots[f"glyph_{index}"] = rect

    if target in world.hacked:
        blocker = pygame.Rect(gx - 12, gy - 12, grid_total + 24, grid_total + 24)
        shade = pygame.Surface(blocker.size, pygame.SRCALPHA)
        shade.fill((4, 18, 12, 224))
        surf.blit(shade, blocker.topleft)
        pygame.draw.rect(surf, GREEN, blocker, 2, border_radius=10)
        text(surf, f"{target_name} ВЗЛОМАН", 26, GREEN, (blocker.centerx, blocker.centery - 24), "center", bold=True)
        text(surf, "ЦЕЛЬ нейтрализована", 14, (150, 220, 178), (blocker.centerx, blocker.centery + 12), "center", mono=True)
    elif not world.office_light:
        blocker = pygame.Rect(gx - 12, gy - 12, grid_total + 24, grid_total + 24)
        shade = pygame.Surface(blocker.size, pygame.SRCALPHA)
        shade.fill((22, 4, 4, 228))
        surf.blit(shade, blocker.topleft)
        pygame.draw.rect(surf, RED, blocker, 3, border_radius=10)
        text(surf, "СВЕТ ВЫКЛЮЧЕН", 26, (255, 120, 106), (blocker.centerx, blocker.centery - 58), "center", bold=True)
        text(
            surf,
            "Включи лампу в офисе (L),",
            16,
            (235, 178, 164),
            (blocker.centerx, blocker.centery - 18),
            "center",
        )
        text(
            surf,
            "чтобы видеть символы",
            15,
            (235, 178, 164),
            (blocker.centerx, blocker.centery + 6),
            "center",
            mono=True,
        )
        text(
            surf,
            "Без света головоломка недоступна",
            13,
            (190, 140, 130),
            (blocker.centerx, blocker.centery + 34),
            "center",
            mono=True,
        )
    elif not gate_ready:
        blocker = pygame.Rect(gx - 12, gy - 12, grid_total + 24, grid_total + 24)
        shade = pygame.Surface(blocker.size, pygame.SRCALPHA)
        shade.fill((26, 18, 6, 226))
        surf.blit(shade, blocker.topleft)
        pygame.draw.rect(surf, (206, 154, 72), blocker, 3, border_radius=10)
        text(surf, "ЭТАП ЗАБЛОКИРОВАН", 24, (245, 198, 118), (blocker.centerx, blocker.centery - 54), "center", bold=True)
        text(
            surf,
            f"Откроется в {world.gate_clock(stage)}",
            18,
            (238, 202, 150),
            (blocker.centerx, blocker.centery - 12),
            "center",
            mono=True,
        )
        text(
            surf,
            f"Сейчас {world.clock_text()}",
            14,
            (190, 164, 124),
            (blocker.centerx, blocker.centery + 18),
            "center",
            mono=True,
        )
        text(
            surf,
            "Пока этап закрыт, вернись к обороне",
            13,
            (206, 174, 130),
            (blocker.centerx, blocker.centery + 48),
            "center",
            mono=True,
        )

    if world.hack_timer > 0 and world.hack_message:
        alpha = 255 if world.hack_timer > 0.8 else int(255 * world.hack_timer / 0.8)
        ok = world.hack_message.endswith("ВЗЛОМАН")
        toast = pygame.Rect(main.x + 30, main.bottom - 34, main.w - 60, 26)
        pygame.draw.rect(surf, (12, 30, 18) if ok else (34, 12, 10), toast, border_radius=6)
        text(
            surf,
            world.hack_message,
            13,
            (150, 235, 180) if ok else (255, 150, 136),
            (toast.centerx, toast.y + 4),
            "center",
            mono=True,
            alpha=alpha,
        )

    text(
        surf,
        "4 этапа · этапы открываются по времени · последний — в 5:00 · ошибка сбрасывает этап",
        12,
        TEXT_DIM,
        (frame.centerx, frame.bottom - 18),
        "center",
        mono=True,
    )
    draw_vignette(surf)


# --------------------------------------------------------------------------
# Камеры
# --------------------------------------------------------------------------
def draw_monitor(surf, world, t: float, hotspots: dict):
    surf.fill((4, 5, 8))
    frame = pygame.Rect(18, 16, 1244, 688)
    pygame.draw.rect(surf, (9, 11, 15), frame, border_radius=20)
    pygame.draw.rect(surf, (62, 66, 84), frame, 3, border_radius=20)

    map_rect = pygame.Rect(46, 44, 302, 632)
    panel(surf, map_rect, fill=(16, 17, 24), border=(58, 62, 78))
    text(surf, "СИСТЕМА", 13, TEXT_DIM, (map_rect.centerx, map_rect.y + 10), "center", mono=True)
    text(surf, "НАБЛЮДЕНИЯ", 17, CYAN, (map_rect.centerx, map_rect.y + 28), "center", bold=True, mono=True)

    for index, (room, label, name) in enumerate(CAMS):
        btn = pygame.Rect(map_rect.x + 14, map_rect.y + 66 + index * 98, map_rect.width - 28, 82)
        active = world.active_cam == room
        button(surf, btn, label, active=active, color=CYAN, size=20, sub=name)
        hotspots[f"cam_{room}"] = btn

    close = pygame.Rect(map_rect.x + 30, map_rect.bottom - 64, map_rect.width - 60, 44)
    button(surf, close, "ЗАКРЫТЬ", color=AMBER, size=17)
    hotspots["close_monitor"] = close

    feed = pygame.Rect(368, 44, 878, 632)
    pygame.draw.rect(surf, (6, 8, 10), feed)
    pygame.draw.rect(surf, (40, 44, 56), feed, 2)
    draw_room(surf, feed, world.active_cam, world, t)

    label = next((lbl for room, lbl, _ in CAMS if room == world.active_cam), "CAM")
    name = ROOM_NAMES.get(world.active_cam, "")
    text(surf, label, 26, (220, 235, 230), (feed.x + 22, feed.y + 16), mono=True, bold=True)
    text(surf, name, 15, (150, 190, 175), (feed.x + 22, feed.y + 50), mono=True)
    if int(t * 2) % 2 == 0:
        pygame.draw.circle(surf, RED, (feed.right - 90, feed.y + 30), 8)
    text(surf, "REC", 16, (230, 120, 120), (feed.right - 74, feed.y + 20), mono=True)

    watched = [m for m in world.monkeys_in_room(world.active_cam) if m.state != "door"]
    if watched:
        if int(t * 2) % 2 == 0:
            text(surf, "ВЗГЛЯД — ДЕРЖИ В КАДРЕ", 13, GREEN, (feed.right - 22, feed.y + 54), "right", mono=True, bold=True)
        else:
            text(surf, "ОНА ЗАМИРАЕТ", 13, (150, 210, 170), (feed.right - 22, feed.y + 54), "right", mono=True)

    deaf_at_door = any(
        monkey.kind == "deaf"
        for side in ("left", "right")
        for monkey in world.at_door(side)
    )
    if deaf_at_door and int(t * 4) % 2 == 0:
        if world.office_light or any(world.lights.values()):
            warning = "ГЛУХОЙ У ДВЕРИ — ВЫКЛЮЧИ ЛАМПУ (L)"
        else:
            warning = "ГЛУХОЙ ВИДИТ ЭКРАН — ЗАКРОЙ КАМЕРЫ (SPACE)"
        warn_rect = pygame.Rect(feed.centerx - 250, feed.bottom - 62, 500, 36)
        pygame.draw.rect(surf, (36, 10, 10), warn_rect, border_radius=7)
        pygame.draw.rect(surf, RED, warn_rect, 2, border_radius=7)
        text(surf, warning, 14, (255, 156, 142), (warn_rect.centerx, warn_rect.y + 9), "center", bold=True)

    draw_static(surf, feed, t, 18)
    draw_scanlines(surf, 26)
    pygame.draw.rect(surf, (0, 0, 0), (0, 0, WIDTH, 10))
    text(surf, "SPACE / ESC — закрыть   1–5 — камеры", 14, TEXT_DIM, (WIDTH // 2, HEIGHT - 16), "center", mono=True)
    draw_vignette(surf)


def _room_floor(surf, rect, color, horizon: float = 0.62):
    horizon_y = rect.y + int(rect.height * horizon)
    pygame.draw.rect(surf, color, (rect.x, horizon_y, rect.width, rect.bottom - horizon_y))
    pygame.draw.line(surf, (60, 64, 78), (rect.x, horizon_y), (rect.right, horizon_y), 2)


def draw_room(surf, rect, room: str, world, t: float):
    surf.set_clip(rect)
    if room == "stage":
        pygame.draw.rect(surf, (24, 12, 16), rect)
        for i in range(10):
            shade = 20 + i * 3
            pygame.draw.rect(surf, (shade, 10, 14), (rect.x + i * rect.width // 10, rect.y, rect.width // 10 + 2, rect.height))
        for x in range(rect.x + 30, rect.right, 70):
            pygame.draw.line(surf, (40, 16, 22), (x, rect.y), (x, rect.y + int(rect.height * 0.55)), 2)
        stage_top = rect.y + int(rect.height * 0.62)
        pygame.draw.rect(surf, (46, 30, 26), (rect.x, stage_top, rect.width, rect.bottom - stage_top))
        pygame.draw.rect(surf, (66, 44, 34), (rect.x, stage_top, rect.width, 14))
        for i in range(3):
            sx = rect.x + int(rect.width * (0.25 + i * 0.25))
            pygame.draw.polygon(surf, (60, 50, 40), [(sx - 60, stage_top), (sx + 60, stage_top), (sx + 34, stage_top - 16), (sx - 34, stage_top - 16)])
            pygame.draw.polygon(surf, (70, 50, 30), [(sx - 50, rect.y), (sx + 50, rect.y), (sx + 110, stage_top), (sx - 110, stage_top)])
            pygame.draw.circle(surf, (240, 210, 120), (sx, rect.y + 28), 8)
            pygame.draw.polygon(surf, (42, 37, 22), [(sx - 60, rect.y + 40), (sx + 60, rect.y + 40), (sx + 110, stage_top), (sx - 110, stage_top)])
        text(surf, "BOMBANANA!", 40, (220, 190, 90), (rect.centerx, rect.y + 18), "center", bold=True, title=True, alpha=120)
        _place_monkeys(surf, rect, world, room, t, base_y=stage_top - 60)
    elif room == "kitchen":
        pygame.draw.rect(surf, (18, 24, 22), rect)
        _room_floor(surf, rect, (14, 18, 17), 0.66)
        for x in range(rect.x, rect.right, 64):
            pygame.draw.line(surf, (28, 38, 34), (x, rect.y), (x, rect.y + int(rect.height * 0.66)), 1)
        for y in range(rect.y, rect.y + int(rect.height * 0.66), 64):
            pygame.draw.line(surf, (28, 38, 34), (rect.x, y), (rect.right, y), 1)
        counter_y = rect.y + int(rect.height * 0.5)
        pygame.draw.rect(surf, (44, 46, 42), (rect.x + 40, counter_y, rect.width - 80, 34))
        pygame.draw.rect(surf, (70, 72, 64), (rect.x + 40, counter_y, rect.width - 80, 8))
        for i in range(3):
            pygame.draw.ellipse(surf, (30, 32, 30), (rect.x + 90 + i * 90, counter_y - 26, 60, 28))
            pygame.draw.ellipse(surf, (70, 74, 68), (rect.x + 90 + i * 90, counter_y - 26, 60, 28), 2)
        pygame.draw.rect(surf, (36, 40, 38), (rect.right - 170, rect.y + 90, 120, 230), border_radius=6)
        pygame.draw.rect(surf, (52, 58, 54), (rect.right - 164, rect.y + 96, 108, 80), border_radius=4)
        pygame.draw.line(surf, (70, 76, 70), (rect.right - 164, rect.y + 180), (rect.right - 56, rect.y + 180), 3)
        _place_monkeys(surf, rect, world, room, t, base_y=rect.y + int(rect.height * 0.62))
    elif room == "storage":
        pygame.draw.rect(surf, (20, 18, 24), rect)
        _room_floor(surf, rect, (15, 13, 18), 0.7)
        for row in range(3):
            y = rect.y + 80 + row * 120
            pygame.draw.rect(surf, (36, 32, 40), (rect.x + 50, y, rect.width - 100, 16))
            pygame.draw.rect(surf, (36, 32, 40), (rect.x + 50, y, 14, 100))
            pygame.draw.rect(surf, (36, 32, 40), (rect.right - 64, y, 14, 100))
            for col in range(6):
                bx = rect.x + 80 + col * 118
                bh = 40 + (col * 17 + row * 23) % 45
                pygame.draw.rect(surf, (74, 60, 44), (bx, y - bh, 74, bh))
                pygame.draw.rect(surf, (96, 78, 56), (bx, y - bh, 74, 8))
                pygame.draw.line(surf, (60, 48, 36), (bx + 37, y - bh), (bx + 37, y), 2)
        for i in range(3):
            pygame.draw.rect(surf, (50, 54, 44), (rect.x + 70 + i * 240, rect.bottom - 120, 74, 110), border_radius=8)
            pygame.draw.ellipse(surf, (60, 64, 52), (rect.x + 70 + i * 240, rect.bottom - 130, 74, 24))
        _place_monkeys(surf, rect, world, room, t, base_y=rect.bottom - 130)
    else:
        # коридоры
        pygame.draw.rect(surf, (22, 23, 33), rect)
        cx, cy = rect.centerx, rect.y + int(rect.height * 0.58)
        pygame.draw.polygon(surf, (38, 40, 54), [(rect.x, rect.y), (rect.right, rect.y), (cx + 96, cy - 64), (cx - 96, cy - 64)])
        pygame.draw.polygon(surf, (19, 19, 27), [(rect.x, rect.bottom), (rect.right, rect.bottom), (cx + 96, cy + 64), (cx - 96, cy + 64)])
        pygame.draw.polygon(surf, (33, 35, 48), [(rect.x, rect.y), (cx - 96, cy - 64), (cx - 96, cy + 64), (rect.x, rect.bottom)])
        pygame.draw.polygon(surf, (33, 35, 48), [(rect.right, rect.y), (cx + 96, cy - 64), (cx + 96, cy + 64), (rect.right, rect.bottom)])
        pygame.draw.rect(surf, (14, 16, 24), (cx - 96, cy - 64, 192, 128))
        pygame.draw.rect(surf, (52, 56, 74), (cx - 96, cy - 64, 192, 128), 3)
        pygame.draw.rect(surf, (70, 76, 96), (cx - 70, cy - 40, 140, 80), 2)
        pygame.draw.polygon(surf, (34, 36, 50), [(cx - 96, cy + 64), (cx + 96, cy + 64), (cx + 210, rect.bottom), (cx - 210, rect.bottom)])
        for i in range(4):
            k = (i + 1) / 4.0
            x1 = rect.x + (cx - 96 - rect.x) * k
            x2 = rect.right - (rect.right - cx - 96) * k
            y1 = rect.y + (cy - 64 - rect.y) * k
            y2 = rect.bottom - (rect.bottom - cy - 64) * k
            pygame.draw.line(surf, (52, 56, 72), (x1, y1), (x1, y2), 1)
            pygame.draw.line(surf, (52, 56, 72), (x2, y1), (x2, y2), 1)
        for side in (-1, 1):
            dx = cx + side * 250
            pygame.draw.rect(surf, (40, 43, 58), (dx - 50, cy - 84, 100, 168), 3)
            pygame.draw.rect(surf, (12, 13, 19), (dx - 44, cy - 78, 88, 156))
        glow = pygame.Surface((320, 160), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 220, 140, 26), (0, 0, 320, 160))
        surf.blit(glow, (cx - 160, cy - 300))
        pygame.draw.rect(surf, (90, 92, 108), (cx - 130, cy - 196, 260, 12))
        pygame.draw.rect(surf, (60, 62, 78), (cx - 110, cy - 206, 220, 10))
        text(surf, "СЕКТОР B", 22, (170, 172, 196), (cx, cy - 240), "center", mono=True, alpha=150)
        _place_monkeys(surf, rect, world, room, t, base_y=cy + 110)

    surf.set_clip(None)


def _place_monkeys(surf, rect, world, room: str, t: float, base_y: int):
    present = world.monkeys_in_room(room)
    count = len(present)
    for index, monkey in enumerate(present):
        x = rect.centerx + int((index - (count - 1) / 2.0) * 170)
        glow = pygame.Surface((220, 220), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*MONKEYS[monkey.kind]["color"], 60), (110, 110), 100)
        surf.blit(glow, (x - 110, base_y - 150))
        draw_monkey(surf, x, base_y - 70, 0.9, monkey.kind, t, reveal=monkey.appear)

        hold = CAM_HOLD.get(monkey.kind, 3.0)
        if monkey.state == "door":
            tag = pygame.Rect(x - 44, base_y + 2, 88, 20)
            pygame.draw.rect(surf, (24, 8, 10), tag, border_radius=4)
            pygame.draw.rect(surf, (120, 40, 44), tag, 1, border_radius=4)
            text(surf, "У ДВЕРИ", 12, (240, 120, 120), (x, base_y + 4), "center", mono=True, bold=True)
            continue
        progress = max(0.0, min(1.0, monkey.observed / hold))
        bar = pygame.Rect(x - 46, base_y + 12, 92, 8)
        pygame.draw.rect(surf, (24, 27, 34), bar, border_radius=3)
        if progress > 0:
            fill = bar.copy()
            fill.width = max(2, int(bar.width * progress))
            pygame.draw.rect(surf, MONKEYS[monkey.kind]["color"], fill, border_radius=3)
        pygame.draw.rect(surf, (74, 78, 94), bar, 1, border_radius=3)
        if progress > 0.02:
            text(surf, "ВЗГЛЯД", 10, TEXT_DIM, (x, base_y + 24), "center", mono=True, alpha=190)


# --------------------------------------------------------------------------
# Эффекты
# --------------------------------------------------------------------------
_VIGNETTE = None
_SCANLINES = None


def _ensure_effects():
    global _VIGNETTE, _SCANLINES, _STATIC
    if _VIGNETTE is None:
        small = pygame.Surface((160, 90), pygame.SRCALPHA)
        for y in range(90):
            for x in range(160):
                dx = (x - 80) / 80.0
                dy = (y - 45) / 45.0
                dist = min(1.0, math.hypot(dx, dy) / 1.18)
                small.set_at((x, y), (0, 0, 0, int(155 * dist * dist)))
        _VIGNETTE = pygame.transform.smoothscale(small, (WIDTH, HEIGHT))
    if _SCANLINES is None:
        lines = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 3):
            pygame.draw.line(lines, (0, 0, 0, 44), (0, y), (WIDTH, y))
        _SCANLINES = lines
    if not _STATIC:
        for _ in range(4):
            noise = pygame.Surface((128, 72))
            for y in range(72):
                for x in range(128):
                    value = random.randint(0, 255)
                    noise.set_at((x, y), (value, value, value))
            _STATIC.append(noise)


def draw_vignette(surf):
    _ensure_effects()
    surf.blit(_VIGNETTE, (0, 0))


def draw_scanlines(surf, alpha: int = 24):
    _ensure_effects()
    _SCANLINES.set_alpha(alpha)
    surf.blit(_SCANLINES, (0, 0))


def draw_static(surf, rect, t: float, alpha: int = 24):
    _ensure_effects()
    frame = _STATIC[int(t * 14) % len(_STATIC)]
    scaled = pygame.transform.scale(frame, rect.size)
    scaled.set_alpha(alpha)
    surf.blit(scaled, rect.topleft)
