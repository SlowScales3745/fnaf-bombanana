"""Главное приложение: состояния, ввод, отрисовка."""
from __future__ import annotations

import math
import random

import pygame

from . import art
from .audio import Audio
from .config import (
    AMBER,
    BG,
    BLACK,
    CAMS,
    CYAN,
    FPS,
    GREEN,
    HEIGHT,
    INTRO_LINES,
    MONKEYS,
    NIGHTS,
    NOISE_LAMP,
    NOISE_TABLET,
    ORDER,
    POWER_WARN,
    RED,
    TEXT,
    TEXT_DIM,
    TITLE,
    WIDTH,
)
from .save import load as load_save
from .save import save as save_game
from .world import World

NIGHT_COUNT = len(NIGHTS)


class App:
    def __init__(self, smoke: bool = False):
        pygame.mixer.pre_init(22050, -16, 2, 512)
        pygame.init()
        self.smoke = smoke
        self.fullscreen = True
        self.apply_display()
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.audio = Audio()
        self.save = load_save()
        self.smoke_frames = 0

        self.running = True
        self.state = "menu"
        self.t = 0.0
        self.hotspots: dict = {}

        self.menu_index = 0
        self.menu_items = ("play", "howto", "quit")

        self.night = 1
        self.world: World | None = None
        self.intro_t = 0.0
        self.jumpscare_t = 0.0
        self.jumpscare_kind: str | None = None
        self.result_kind: str | None = None
        self.result_reason = ""
        self.shake = 0.0
        self.pan = 0.0
        self.pan_target = 0.0

    # ------------------------------------------------------------------
    # Окно
    # ------------------------------------------------------------------
    def apply_display(self) -> None:
        if self.smoke:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
            return
        flags = pygame.SCALED
        if self.fullscreen:
            flags |= pygame.FULLSCREEN
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)

    def toggle_fullscreen(self) -> None:
        if self.smoke:
            return
        self.fullscreen = not self.fullscreen
        self.apply_display()

    # ------------------------------------------------------------------
    # Цикл
    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()
            if self.smoke:
                self.smoke_frames += 1
                self._smoke_step()
        pygame.quit()

    def _smoke_step(self) -> None:
        if self.smoke_frames == 1:
            self.start_night(1)
            self.state = "play"
        elif self.smoke_frames == 20:
            self.toggle_monitor()
        elif self.smoke_frames == 30:
            self.select_cam("westhall")
        elif self.smoke_frames == 45:
            self.toggle_monitor()
        elif self.smoke_frames == 55:
            self.toggle_door("left")
        elif self.smoke_frames == 65:
            self.toggle_light("right")
        elif self.smoke_frames == 75:
            self.toggle_monitor()
        elif self.smoke_frames == 80:
            self.toggle_tablet()
        elif self.smoke_frames == 90 and self.world is not None and self.world.tablet_open:
            for glyph in self.world.hack_sequences[self.world.hack_target][0]:
                self.hack_glyph(glyph)
        elif self.smoke_frames == 100:
            self.toggle_tablet()
        elif self.smoke_frames > 110:
            self.running = False

    def _update_pan(self, dt: float) -> None:
        """Поворот камеры обзора: A/D, стрелки или мышь у края экрана."""
        if self.world is None or self.world.monitor_open or self.world.tablet_open:
            return
        keys = pygame.key.get_pressed()
        move = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move += 1.0
        if move == 0.0 and pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()
            over_control = any(rect.collidepoint((mx, my)) for rect in self.hotspots.values())
            if not over_control:
                if mx <= 24:
                    move = -1.0
                elif mx >= WIDTH - 24:
                    move = 1.0
        if move != 0.0:
            self.pan_target = max(-1.0, min(1.0, self.pan_target + move * dt * 2.4))
        self.pan += (self.pan_target - self.pan) * min(1.0, dt * 9.0)
        if abs(self.pan_target - self.pan) < 0.001:
            self.pan = self.pan_target

    def update(self, dt: float) -> None:
        self.t += dt
        if self.state in ("menu", "howto", "gameover", "nohack", "win", "intro", "pause"):
            self.audio.set_static(False)
        if self.state == "intro":
            self.intro_t += dt
            if self.intro_t > 2.8:
                self.state = "play"
        elif self.state == "play" and self.world is not None:
            self._update_pan(dt)
            self.world.update(dt)
            self._process_events()
            if self.state != "play":
                return
            if self.world.attack is not None:
                self.start_jumpscare(self.world.attack)
            elif self.world.finished and self.world.won:
                self.win_night()
            elif self.world.finished and not self.world.won:
                self.nohack_night()
            self.audio.set_static(
                self.world.monitor_open and not self.world.power_out
            )
        elif self.state == "jumpscare":
            self.jumpscare_t += dt
            self.shake = max(0.0, self.shake - dt * 1.8)
            if self.jumpscare_t > 1.9:
                self.lose_night(self.jumpscare_kind)

    # ------------------------------------------------------------------
    # Переходы
    # ------------------------------------------------------------------
    def start_night(self, night: int) -> None:
        self.night = max(1, min(NIGHT_COUNT, night))
        self.world = World(self.night - 1)
        self.state = "intro"
        self.intro_t = 0.0
        self.jumpscare_t = 0.0
        self.jumpscare_kind = None
        self.result_kind = None
        self.shake = 0.0
        self.pan = 0.0
        self.pan_target = 0.0
        self.audio.stop_oneshots()
        self.audio.set_static(False)

    def start_jumpscare(self, kind: str | None) -> None:
        if self.state != "play":
            return
        self.state = "jumpscare"
        self.jumpscare_kind = kind
        self.jumpscare_t = 0.0
        self.shake = 1.0
        self.audio.set_static(False)
        self.audio.play("scream", 1.0)

    def lose_night(self, kind: str | None) -> None:
        self.state = "gameover"
        self.result_kind = kind
        if self.world is not None and self.world.power_out:
            self.result_reason = "ЭНЕРГИЯ КОНЧИЛАСЬ. ОНИ ПРИШЛИ."
        elif kind in MONKEYS:
            self.result_reason = MONKEYS[kind]["death"]
        else:
            self.result_reason = "ЭНЕРГИЯ КОНЧИЛАСЬ"
        self.audio.set_static(False)

    def win_night(self) -> None:
        self.state = "win"
        completed = set(self.save.get("completed", []))
        completed.add(self.night)
        self.save["completed"] = sorted(completed)
        self.save["unlocked"] = max(
            self.save.get("unlocked", 1), min(NIGHT_COUNT, self.night + 1)
        )
        save_game(self.save)
        self.audio.set_static(False)
        self.audio.play("chime", 0.8)

    def nohack_night(self) -> None:
        self.state = "nohack"
        self.result_reason = "ВЗЛОМ НЕ ВЫПОЛНЕН"
        self.audio.set_static(False)
        self.audio.play("power_down", 0.7)

    # ------------------------------------------------------------------
    # Действия
    # ------------------------------------------------------------------
    def _alive(self) -> bool:
        return (
            self.state == "play"
            and self.world is not None
            and not self.world.power_out
            and not self.world.finished
        )

    def toggle_monitor(self) -> None:
        if not self._alive():
            return
        if not self.world.monitor_open:
            self.world.tablet_open = False
        self.world.monitor_open = not self.world.monitor_open
        self.world.add_noise(14.0)
        self.audio.play("cam" if self.world.monitor_open else "click", 0.7)

    def toggle_tablet(self) -> None:
        if not self._alive():
            return
        if self.world.tablet_open:
            self.world.tablet_open = False
            self.audio.play("click", 0.6)
            return
        self.world.monitor_open = False
        self.world.tablet_open = True
        if self.world.hack_target in self.world.hacked:
            nxt = next((kind for kind in ORDER if kind not in self.world.hacked), None)
            if nxt is not None:
                self.world.hack_target = nxt
        self.world.add_noise(NOISE_TABLET)
        self.audio.play("cam_switch", 0.6)

    def select_hack_target(self, kind: str) -> None:
        if not self._alive() or not self.world.tablet_open:
            return
        if kind in self.world.hacked:
            return
        if self.world.hack_target != kind:
            self.world.hack_target = kind
            self.audio.play("cam_switch", 0.45)

    def hack_glyph(self, glyph: int) -> None:
        if not self._alive() or not self.world.tablet_open:
            return
        if not self.world.office_light:
            self.audio.play("cam", 0.5)
            return
        self.world.hack_click(glyph)

    def scan_hack(self) -> None:
        if not self._alive() or not self.world.tablet_open:
            return
        if not self.world.office_light:
            self.audio.play("cam", 0.5)
            return
        self.world.scan_hack()

    def select_cam(self, room: str) -> None:
        if not self._alive() or not self.world.monitor_open:
            return
        if room == self.world.active_cam:
            return
        self.world.active_cam = room
        self.world.add_noise(9.0)
        self.audio.play("cam_switch", 0.6)

    def toggle_door(self, side: str) -> None:
        if not self._alive():
            return
        self.world.doors[side] = not self.world.doors[side]
        self.world.add_noise(40.0)
        self.audio.play("slam_" + side, 0.9)

    def toggle_light(self, side: str) -> None:
        if not self._alive():
            return
        self.world.lights[side] = not self.world.lights[side]
        self.world.add_noise(12.0)
        self.audio.play("click", 0.7)

    def toggle_office_light(self) -> None:
        if not self._alive():
            return
        self.world.office_light = not self.world.office_light
        self.world.add_noise(NOISE_LAMP)
        self.audio.play("click", 0.65)

    def _process_events(self) -> None:
        if self.world is None:
            return
        for event in self.world.events:
            kind = event[0]
            if kind == "step":
                _, monkey_kind, side = event
                if monkey_kind == "blind":
                    self.audio.play("step_blind_" + side, 0.85)
                elif monkey_kind == "deaf":
                    self.audio.play("step_deaf_" + side, 1.0)
            elif kind == "hour":
                self.audio.play("chime", 0.45)
            elif kind == "gaze":
                self.audio.play("cam_switch", 0.4)
            elif kind == "power_out":
                self.audio.play("power_down", 0.9)
                self.audio.set_static(False)
            elif kind == "hack_hit":
                self.audio.play("cam_switch", 0.5)
            elif kind == "hack_scan":
                self.audio.play("cam_switch", 0.35)
            elif kind == "hack_ready":
                self.audio.play("chime", 0.4)
            elif kind == "hack_stage":
                self.audio.play("cam_switch", 0.65)
            elif kind == "hack_error":
                self.audio.play("cam", 0.75)
            elif kind == "hack_done":
                self.audio.play("chime", 0.85)
            elif kind == "attack":
                self.start_jumpscare(event[1])
                break
            elif kind == "win":
                self.win_night()
                break
            elif kind == "nohack":
                self.nohack_night()
                break
        self.world.events.clear()

    # ------------------------------------------------------------------
    # Ввод
    # ------------------------------------------------------------------
    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.on_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.on_click(event.pos)

    def on_key(self, key: int) -> None:
        if key == pygame.K_F11:
            self.toggle_fullscreen()
            return
        if key == pygame.K_m:
            self.audio.toggle_mute()
            return

        if self.state == "menu":
            if key in (pygame.K_UP, pygame.K_w):
                self.menu_index = (self.menu_index - 1) % len(self.menu_items)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % len(self.menu_items)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.activate_menu()
            elif pygame.K_1 <= key <= pygame.K_5:
                night = key - pygame.K_0
                if night <= self.save.get("unlocked", 1):
                    self.start_night(night)
            elif key == pygame.K_ESCAPE:
                self.running = False

        elif self.state == "howto":
            if key in (pygame.K_ESCAPE, pygame.K_SPACE, pygame.K_RETURN):
                self.state = "menu"

        elif self.state == "intro":
            if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                self.state = "play"

        elif self.state == "play":
            if key in (pygame.K_SPACE, pygame.K_TAB):
                self.toggle_monitor()
            elif key == pygame.K_h:
                self.toggle_tablet()
            elif key == pygame.K_ESCAPE:
                if self.world and self.world.tablet_open:
                    self.toggle_tablet()
                elif self.world and self.world.monitor_open:
                    self.toggle_monitor()
                else:
                    self.state = "pause"
            elif key == pygame.K_q:
                self.toggle_door("left")
            elif key == pygame.K_e:
                self.toggle_door("right")
            elif key == pygame.K_z:
                self.toggle_light("left")
            elif key == pygame.K_c:
                self.toggle_light("right")
            elif key == pygame.K_l:
                self.toggle_office_light()
            elif pygame.K_1 <= key <= pygame.K_5:
                self.select_cam(CAMS[key - pygame.K_1][0])
            elif key == pygame.K_p:
                self.state = "pause"

        elif self.state == "pause":
            if key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN):
                self.state = "play"
            elif key == pygame.K_q:
                self.state = "menu"

        elif self.state == "gameover":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                self.start_night(self.night)
            elif key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "nohack":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                self.start_night(self.night)
            elif key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "win":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.night < NIGHT_COUNT:
                    self.start_night(self.night + 1)
                else:
                    self.state = "menu"
            elif key == pygame.K_ESCAPE:
                self.state = "menu"

    def activate_menu(self) -> None:
        item = self.menu_items[self.menu_index]
        if item == "play":
            self.start_night(self.save.get("unlocked", 1))
        elif item == "howto":
            self.state = "howto"
        else:
            self.running = False

    def on_click(self, pos) -> None:
        for name, rect in self.hotspots.items():
            if rect.collidepoint(pos):
                self.click_hotspot(name)
                return
        if self.state == "intro":
            self.state = "play"

    def click_hotspot(self, name: str) -> None:
        if name == "menu_play":
            self.menu_index = 0
            self.activate_menu()
        elif name == "menu_howto":
            self.menu_index = 1
            self.activate_menu()
        elif name == "menu_quit":
            self.menu_index = 2
            self.activate_menu()
        elif name.startswith("night_"):
            night = int(name.split("_")[1])
            if night <= self.save.get("unlocked", 1):
                self.start_night(night)
        elif name == "howto_back":
            self.state = "menu"
        elif name == "monitor":
            self.toggle_monitor()
        elif name.startswith("door_"):
            self.toggle_door(name.split("_")[1])
        elif name.startswith("light_"):
            self.toggle_light(name.split("_")[1])
        elif name == "office_light":
            self.toggle_office_light()
        elif name == "tablet":
            self.toggle_tablet()
        elif name == "tablet_close":
            self.toggle_tablet()
        elif name.startswith("hack_target_"):
            self.select_hack_target(name.split("_", 2)[2])
        elif name == "hack_scan":
            self.scan_hack()
        elif name.startswith("glyph_"):
            self.hack_glyph(int(name.split("_")[1]))
        elif name == "close_monitor":
            self.toggle_monitor()
        elif name.startswith("cam_"):
            self.select_cam(name[4:])
        elif name == "pause_resume":
            self.state = "play"
        elif name == "pause_fullscreen":
            self.toggle_fullscreen()
        elif name == "pause_menu":
            self.state = "menu"
        elif name == "pause_sound":
            self.audio.toggle_mute()
        elif name == "retry":
            self.start_night(self.night)
        elif name == "to_menu":
            self.state = "menu"
        elif name == "next_night":
            if self.night < NIGHT_COUNT:
                self.start_night(self.night + 1)
            else:
                self.state = "menu"

    # ------------------------------------------------------------------
    # Отрисовка
    # ------------------------------------------------------------------
    def draw(self) -> None:
        self.hotspots = {}
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "howto":
            self.draw_howto()
        elif self.state == "intro":
            self.draw_intro()
        elif self.state == "play":
            self.draw_play()
        elif self.state == "pause":
            self.draw_play()
            self.draw_pause()
        elif self.state == "jumpscare":
            self.draw_jumpscare()
        elif self.state == "gameover":
            self.draw_gameover()
        elif self.state == "nohack":
            self.draw_nohack()
        elif self.state == "win":
            self.draw_win()
        pygame.display.flip()

    @staticmethod
    def wrap(value: str, size: int, max_width: int, bold: bool = False):
        f = art.font(size, bold)
        lines = []
        current = ""
        for word in value.split():
            test = (current + " " + word).strip()
            if not current or f.size(test)[0] <= max_width:
                current = test
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    # ------------------------------------------------------------------
    def draw_menu(self) -> None:
        s = self.screen
        s.fill(BG)
        for i, kind in enumerate(ORDER):
            x = WIDTH // 2 - 220 + i * 220
            glow = pygame.Surface((260, 260), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*MONKEYS[kind]["color"], 34), (130, 130), 120)
            s.blit(glow, (x - 130, 70))
            art.draw_monkey(s, x, 215, 0.92, kind, self.t)

        art.text(s, "ПЯТЬ НОЧЕЙ", 66, TEXT, (WIDTH // 2, 16), "center", bold=True, title=True)
        art.text(s, "В BOMBANANA!", 54, AMBER, (WIDTH // 2, 82), "center", bold=True, title=True)
        art.text(
            s,
            "НОЧНОЙ ХОРРОР ПО МОТИВАМ BOMBANANA!",
            14,
            TEXT_DIM,
            (WIDTH // 2, 146),
            "center",
            mono=True,
        )

        mx, my = pygame.mouse.get_pos()
        unlocked = self.save.get("unlocked", 1)
        items = (
            ("play", f"ИГРАТЬ — НОЧЬ {unlocked}"),
            ("howto", "КАК ИГРАТЬ"),
            ("quit", "ВЫХОД"),
        )
        for index, (key, label) in enumerate(items):
            rect = pygame.Rect(WIDTH // 2 - 190, 344 + index * 72, 380, 60)
            hover = rect.collidepoint(mx, my)
            art.button(
                s,
                rect,
                label,
                active=hover or self.menu_index == index,
                color=AMBER,
                size=24,
            )
            self.hotspots[f"menu_{key}"] = rect

        art.text(s, "НОЧИ", 15, TEXT_DIM, (WIDTH // 2 - 268, 610), "right", mono=True)
        completed = self.save.get("completed", [])
        for night in range(1, NIGHT_COUNT + 1):
            rect = pygame.Rect(WIDTH // 2 - 216 + (night - 1) * 88, 588, 76, 54)
            available = night <= unlocked
            done = night in completed
            art.button(
                s,
                rect,
                str(night),
                active=done,
                enabled=available,
                color=GREEN if done else AMBER,
                size=22,
            )
            self.hotspots[f"night_{night}"] = rect

        sound = "ВКЛ" if not self.audio.muted else "ВЫКЛ"
        art.text(s, f"M — звук: {sound}", 14, TEXT_DIM, (24, 690), mono=True)
        art.text(
            s,
            "F11 — полный экран    SPACE / ENTER — выбрать    ESC — выход",
            14,
            TEXT_DIM,
            (WIDTH - 24, 690),
            "right",
            mono=True,
        )
        art.draw_vignette(s)
        art.draw_scanlines(s, 14)

    # ------------------------------------------------------------------
    def draw_howto(self) -> None:
        s = self.screen
        s.fill(BG)
        art.text(s, "КАК ВЫЖИТЬ", 46, AMBER, (WIDTH // 2, 18), "center", bold=True, title=True)
        art.text(
            s,
            "Доживи до 6:00 и взломай хотя бы одного аниматроника.",
            16,
            TEXT_DIM,
            (WIDTH // 2, 76),
            "center",
            mono=True,
        )

        for index, kind in enumerate(ORDER):
            x = 34 + index * 408
            card = pygame.Rect(x, 108, 392, 428)
            art.panel(s, card, fill=(17, 18, 26), border=MONKEYS[kind]["color"])
            art.draw_monkey(s, x + 196, 172, 0.78, kind, self.t)
            art.text(
                s,
                MONKEYS[kind]["name"],
                26,
                MONKEYS[kind]["color"],
                (x + 196, 286),
                "center",
                bold=True,
            )
            y = 322
            for line in self.wrap(MONKEYS[kind]["ability"], 15, 352):
                art.text(s, line, 15, TEXT, (x + 20, y))
                y += 20
            y += 10
            for line in self.wrap(MONKEYS[kind]["counter"], 15, 352):
                art.text(s, line, 15, MONKEYS[kind]["color"], (x + 20, y), bold=True)
                y += 20

        note = pygame.Rect(34, 548, 1212, 106)
        art.panel(s, note, fill=(14, 15, 21), border=(60, 64, 80))
        art.text(s, "ЭНЕРГИЯ", 15, AMBER, (54, 558), mono=True, bold=True)
        art.text(
            s,
            "Камеры, закрытые двери, свет и планшет тратят заряд. На нуле двери откроются.",
            14,
            TEXT,
            (54, 580),
        )
        art.text(s, "ШУМ", 15, RED, (54, 606), mono=True, bold=True)
        art.text(
            s,
            "Громкие действия слышит Слепой. Тишина — твой щит.",
            14,
            TEXT,
            (110, 606),
        )
        art.text(s, "КАМЕРЫ", 15, CYAN, (640, 558), mono=True, bold=True)
        art.text(
            s,
            "Держи обезьяну в кадре — она замирает и отступает.",
            14,
            TEXT,
            (730, 558),
        )
        art.text(s, "ВЗЛОМ", 15, GREEN, (640, 606), mono=True, bold=True)
        art.text(
            s,
            "H — планшет. Решай головоломки только при включённой лампе.",
            14,
            TEXT,
            (718, 606),
        )

        back = pygame.Rect(WIDTH // 2 - 110, 660, 220, 44)
        art.button(s, back, "НАЗАД", color=AMBER, size=18)
        self.hotspots["howto_back"] = back
        art.draw_vignette(s)
        art.draw_scanlines(s, 14)

    # ------------------------------------------------------------------
    def draw_intro(self) -> None:
        s = self.screen
        s.fill(BLACK)
        art.draw_static(s, pygame.Rect(0, 0, WIDTH, HEIGHT), self.t, 16)
        fade = min(1.0, self.intro_t / 0.8)
        alpha = int(255 * fade)
        for index, kind in enumerate(ORDER):
            x = WIDTH // 2 - 220 + index * 220
            art.draw_monkey(s, x, 180, 0.72, kind, self.t)
        art.text(s, f"НОЧЬ {self.night}", 64, TEXT, (WIDTH // 2, 300), "center", bold=True, title=True, alpha=alpha)
        art.text(s, "12:00 AM", 32, AMBER, (WIDTH // 2, 388), "center", mono=True, alpha=alpha)
        line = INTRO_LINES[(self.night - 1) % len(INTRO_LINES)]
        art.text(s, line, 20, TEXT_DIM, (WIDTH // 2, 452), "center", alpha=int(220 * fade))
        if self.intro_t > 1.0:
            art.text(s, "SPACE — начать смену", 15, TEXT_DIM, (WIDTH // 2, 560), "center", mono=True)
        art.draw_vignette(s)

    def draw_play(self) -> None:
        s = self.screen
        if self.world is None:
            return
        if self.world.tablet_open:
            art.draw_tablet(s, self.world, self.t, self.hotspots)
        elif self.world.monitor_open:
            art.draw_monitor(s, self.world, self.t, self.hotspots)
        else:
            art.draw_office(s, self.world, self.t, self.hotspots, self.night, self.pan)

        if self.world.power_out:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            s.blit(overlay, (0, 0))
            if int(self.t * 2) % 2 == 0:
                art.text(s, "ЭНЕРГИЯ ОТКЛЮЧЕНА", 46, RED, (WIDTH // 2, HEIGHT // 2 - 40), "center", bold=True)
            art.text(s, "Они уже рядом...", 18, TEXT_DIM, (WIDTH // 2, HEIGHT // 2 + 30), "center")

    def draw_pause(self) -> None:
        s = self.screen
        self.hotspots = {}
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        s.blit(overlay, (0, 0))
        card = pygame.Rect(WIDTH // 2 - 230, 168, 460, 390)
        art.panel(s, card, fill=(15, 16, 23), border=AMBER)
        art.text(s, "ПАУЗА", 46, AMBER, (WIDTH // 2, 184), "center", bold=True, title=True)
        sound = "ЗВУК: ВКЛ" if not self.audio.muted else "ЗВУК: ВЫКЛ"
        screen = "ПОЛНЫЙ ЭКРАН: ВКЛ" if self.fullscreen else "ПОЛНЫЙ ЭКРАН: ВЫКЛ"
        buttons = (
            ("pause_resume", "ПРОДОЛЖИТЬ"),
            ("pause_fullscreen", screen),
            ("pause_sound", sound),
            ("pause_menu", "В МЕНЮ"),
        )
        for index, (key, label) in enumerate(buttons):
            rect = pygame.Rect(WIDTH // 2 - 170, 262 + index * 68, 340, 56)
            art.button(s, rect, label, color=AMBER, size=19)
            self.hotspots[key] = rect
        art.text(
            s,
            "ESC — продолжить    F11 — полный экран",
            13,
            TEXT_DIM,
            (WIDTH // 2, 530),
            "center",
            mono=True,
        )

    def draw_jumpscare(self) -> None:
        s = self.screen
        t = self.jumpscare_t
        if int(t * 18) % 2 == 0:
            s.fill((34, 2, 4))
        else:
            s.fill((12, 0, 2))
        kind = self.jumpscare_kind or "blind"
        scale = 1.0 + min(1.0, t * 1.7)
        cx = WIDTH // 2 + random.randint(-18, 18)
        cy = HEIGHT // 2 + random.randint(-14, 14)
        art.draw_monkey_face(s, cx, cy, scale, kind, t, reveal=min(1.0, t * 3.0))
        for _ in range(9):
            y = random.randint(0, HEIGHT)
            h = random.randint(2, 14)
            pygame.draw.rect(s, (random.randint(70, 180), 0, 0), (0, y, WIDTH, h))
        if t < 0.10:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((245, 245, 245, 230))
            s.blit(flash, (0, 0))
        art.draw_scanlines(s, 46)
        art.draw_vignette(s)

    def draw_gameover(self) -> None:
        s = self.screen
        s.fill((6, 4, 7))
        art.draw_static(s, pygame.Rect(0, 0, WIDTH, HEIGHT), self.t, 18)
        art.text(s, "ВАС ПОЙМАЛИ", 66, RED, (WIDTH // 2, 96), "center", bold=True, title=True)
        art.text(s, self.result_reason, 28, TEXT, (WIDTH // 2, 210), "center", bold=True)
        art.text(s, f"НОЧЬ {self.night}", 18, TEXT_DIM, (WIDTH // 2, 258), "center", mono=True)
        if self.result_kind in MONKEYS:
            art.draw_monkey(s, WIDTH // 2, 370, 1.0, self.result_kind, self.t)
        retry = pygame.Rect(WIDTH // 2 - 232, 566, 220, 58)
        menu = pygame.Rect(WIDTH // 2 + 12, 566, 220, 58)
        art.button(s, retry, "ЕЩЁ РАЗ", color=AMBER, size=20)
        art.button(s, menu, "В МЕНЮ", color=AMBER, size=20)
        self.hotspots["retry"] = retry
        self.hotspots["to_menu"] = menu
        art.text(s, "R / ENTER — ещё раз    ESC — меню", 14, TEXT_DIM, (WIDTH // 2, 660), "center", mono=True)
        art.draw_vignette(s)

    def draw_nohack(self) -> None:
        s = self.screen
        s.fill((7, 5, 6))
        art.draw_static(s, pygame.Rect(0, 0, WIDTH, HEIGHT), self.t, 16)
        art.text(s, "6:00 AM", 78, AMBER, (WIDTH // 2, 40), "center", bold=True, title=True)
        art.text(s, "ВЗЛОМ НЕ ВЫПОЛНЕН", 54, RED, (WIDTH // 2, 134), "center", bold=True, title=True)
        art.text(
            s,
            "Ты дожил до утра, но ни один аниматроник не взломан.",
            19,
            TEXT,
            (WIDTH // 2, 210),
            "center",
        )
        art.text(
            s,
            "Без взлома ночная смена не засчитывается.",
            16,
            TEXT_DIM,
            (WIDTH // 2, 240),
            "center",
        )
        for index, kind in enumerate(ORDER):
            x = WIDTH // 2 - 220 + index * 220
            art.draw_monkey(s, x, 382, 0.78, kind, self.t)
        note = pygame.Rect(WIDTH // 2 - 250, 506, 500, 42)
        pygame.draw.rect(s, (26, 18, 12), note, border_radius=8)
        pygame.draw.rect(s, AMBER, note, 2, border_radius=8)
        art.text(
            s,
            "Открой планшет (H) и взломай хотя бы одного.",
            15,
            AMBER,
            (note.centerx, note.y + 11),
            "center",
            mono=True,
        )
        retry = pygame.Rect(WIDTH // 2 - 232, 578, 220, 58)
        menu = pygame.Rect(WIDTH // 2 + 12, 578, 220, 58)
        art.button(s, retry, "ЕЩЁ РАЗ", color=AMBER, size=20)
        art.button(s, menu, "В МЕНЮ", color=AMBER, size=20)
        self.hotspots["retry"] = retry
        self.hotspots["to_menu"] = menu
        art.text(s, "R / ENTER — ещё раз    ESC — меню", 14, TEXT_DIM, (WIDTH // 2, 662), "center", mono=True)
        art.draw_vignette(s)

    def draw_win(self) -> None:
        s = self.screen
        s.fill((5, 9, 8))
        art.draw_static(s, pygame.Rect(0, 0, WIDTH, HEIGHT), self.t, 12)
        art.text(s, "6:00 AM", 82, AMBER, (WIDTH // 2, 44), "center", bold=True, title=True)
        if self.night >= NIGHT_COUNT:
            art.text(s, "ВСЕ ПЯТЬ НОЧЕЙ ПОЗАДИ", 34, GREEN, (WIDTH // 2, 172), "center", bold=True)
            art.text(
                s,
                "Ты дожил до утра. BOMBANANA! снова закрыт... до следующей ночи.",
                16,
                TEXT_DIM,
                (WIDTH // 2, 220),
                "center",
            )
            label = "В МЕНЮ"
        else:
            art.text(s, f"НОЧЬ {self.night} ПРОЙДЕНА", 34, GREEN, (WIDTH // 2, 172), "center", bold=True)
            art.text(s, "Ты дожил до утра. Но они вернутся.", 16, TEXT_DIM, (WIDTH // 2, 220), "center")
            label = "СЛЕДУЮЩАЯ НОЧЬ"

        hacked_names = (
            ", ".join(MONKEYS[kind]["name"] for kind in ORDER if kind in self.world.hacked)
            if self.world is not None
            else ""
        )
        if hacked_names:
            art.text(
                s,
                f"ВЗЛОМАН: {hacked_names}",
                18,
                GREEN,
                (WIDTH // 2, 250),
                "center",
                mono=True,
                bold=True,
            )

        for index, kind in enumerate(ORDER):
            x = WIDTH // 2 - 220 + index * 220
            art.draw_monkey(s, x, 360, 0.82, kind, self.t)

        if self.night >= NIGHT_COUNT:
            menu = pygame.Rect(WIDTH // 2 - 140, 556, 280, 58)
            art.button(s, menu, "В МЕНЮ", color=AMBER, size=20)
            self.hotspots["to_menu"] = menu
        else:
            nxt = pygame.Rect(WIDTH // 2 - 250, 556, 230, 58)
            menu = pygame.Rect(WIDTH // 2 + 20, 556, 230, 58)
            art.button(s, nxt, label, color=GREEN, size=19)
            art.button(s, menu, "В МЕНЮ", color=AMBER, size=19)
            self.hotspots["next_night"] = nxt
            self.hotspots["to_menu"] = menu
        art.draw_vignette(s)
