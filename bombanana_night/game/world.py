"""Симуляция ночи: время, энергия, шум и поведение трёх обезьян."""
from __future__ import annotations

import random
from dataclasses import dataclass

from .config import (
    BLIND_DOOR_GRACE,
    BLIND_NOISE_GAIN,
    CAM_HOLD,
    DEAF_DARK_RETREAT,
    DEAF_DOOR_BONUS,
    DEAF_DOOR_DARK_RETREAT,
    DEAF_LAMP_ATTACK,
    DEAF_LIGHT_ATTACK,
    DEAF_MONITOR_ATTACK,
    HACK_LEN,
    HACK_LOCK,
    HACK_NOISE_ERROR,
    HACK_NOISE_SCAN,
    HACK_NOISE_TICK,
    HACK_PREVIEW,
    HACK_SCAN_CD,
    HACK_SCAN_REVEAL,
    HACK_STAGES,
    HACK_STAGE_TIMES,
    HOUR_SECONDS,
    LEFT_PATH,
    MONKEYS,
    NIGHT_DURATION,
    NIGHTS,
    NOISE_BLIND_ATTACK,
    NOISE_BLIND_HEAR,
    NOISE_DECAY,
    POWER_BASE,
    POWER_DOOR,
    POWER_LAMP,
    POWER_LIGHT,
    POWER_MONITOR,
    POWER_TABLET,
    RIGHT_PATH,
)


@dataclass
class Monkey:
    kind: str
    side: str
    index: int = 0
    timer: float = 0.0
    door_timer: float = 0.0
    observed: float = 0.0
    state: str = "roam"
    delay: float = 0.0
    hinted: bool = False
    appear: float = 0.0


class World:
    def __init__(self, night_index: int):
        self.night_index = night_index
        self.night = night_index + 1
        self.cfg = NIGHTS[night_index]

        self.elapsed = 0.0
        self.hour = 0
        self.power = 100.0
        self.noise = 0.0

        self.monitor_open = False
        self.active_cam = "stage"
        self.office_light = True
        self.tablet_open = False
        self.doors = {"left": False, "right": False}
        self.lights = {"left": False, "right": False}
        self.door_anim = {"left": 0.0, "right": 0.0}

        # --- взлом через планшет: 4 этапа, последовательность видна не всегда ---
        self.hack_target = "blind"
        self.hack_sequences = {
            kind: [random.sample(range(9), HACK_LEN) for _ in range(HACK_STAGES)]
            for kind in ("blind", "mute", "deaf")
        }
        self.hack_stage = {kind: 0 for kind in ("blind", "mute", "deaf")}
        self.hack_progress = {kind: 0 for kind in ("blind", "mute", "deaf")}
        self.hack_reveal = {kind: HACK_PREVIEW for kind in ("blind", "mute", "deaf")}
        self.hack_scan_cd = {kind: 0.0 for kind in ("blind", "mute", "deaf")}
        self.hack_lock = {kind: 0.0 for kind in ("blind", "mute", "deaf")}
        self.hack_announced = {kind: True for kind in ("blind", "mute", "deaf")}
        self.hacked: set[str] = set()
        self.hack_message = ""
        self.hack_timer = 0.0

        self.monkeys: list[Monkey] = []
        for kind in ("blind", "mute", "deaf"):
            monkey = Monkey(kind, random.choice(("left", "right")))
            monkey.delay = self.cfg["start"]
            self.monkeys.append(monkey)

        self.events: list[tuple] = []
        self.attack: str | None = None
        self.power_out = False
        self.power_out_timer = 0.0
        self.finished = False
        self.won = False
        self.hint_text = ""
        self.hint_timer = 0.0

    # --- утилиты ---
    @staticmethod
    def path_for(monkey: Monkey) -> tuple:
        return LEFT_PATH if monkey.side == "left" else RIGHT_PATH

    def pos(self, monkey: Monkey) -> str:
        return self.path_for(monkey)[monkey.index]

    def add_noise(self, amount: float) -> None:
        self.noise = min(100.0, self.noise + amount)

    def clock_text(self) -> str:
        return "12:00 AM" if self.hour == 0 else f"{self.hour}:00 AM"

    def power_usage(self) -> int:
        bars = 1
        if self.office_light:
            bars += 1
        if self.monitor_open:
            bars += 1
        if self.tablet_open:
            bars += 1
        bars += sum(1 for value in self.doors.values() if value)
        bars += sum(1 for value in self.lights.values() if value)
        return min(5, bars)

    def monkeys_in_room(self, room: str) -> list[Monkey]:
        found = []
        for monkey in self.monkeys:
            if monkey.state == "hacked":
                continue
            if monkey.state == "door":
                if room == "westhall" and monkey.side == "left":
                    found.append(monkey)
                elif room == "easthall" and monkey.side == "right":
                    found.append(monkey)
            elif self.pos(monkey) == room:
                found.append(monkey)
        return found

    def at_door(self, side: str) -> list[Monkey]:
        return [
            monkey
            for monkey in self.monkeys
            if monkey.state == "door" and monkey.side == side
        ]

    # --- взлом ---
    def select_hack_target(self, kind: str) -> None:
        if kind in self.hack_progress and kind not in self.hacked:
            self.hack_target = kind

    def gate_clock(self, stage: int) -> str:
        seconds = HACK_STAGE_TIMES[max(0, min(stage, HACK_STAGES - 1))]
        minutes = int(round(seconds / HOUR_SECONDS * 60.0))
        hour = (minutes // 60) % 12
        minute = minutes % 60
        label = "12" if hour == 0 else str(hour)
        return f"{label}:{minute:02d} AM"

    def stage_ready(self, kind: str) -> bool:
        stage = self.hack_stage.get(kind, HACK_STAGES)
        return stage < HACK_STAGES and self.elapsed >= HACK_STAGE_TIMES[stage]

    def scan_hack(self) -> bool:
        """Короткая подсветка последовательности за шум."""
        if not self.tablet_open or not self.office_light:
            return False
        kind = self.hack_target
        if kind in self.hacked or self.hack_stage.get(kind, HACK_STAGES) >= HACK_STAGES:
            return False
        if not self.stage_ready(kind):
            self.hack_message = f"ЭТАП ДОСТУПЕН В {self.gate_clock(self.hack_stage[kind])}"
            self.hack_timer = 1.8
            return False
        if self.hack_scan_cd[kind] > 0.0:
            return False
        self.hack_reveal[kind] = HACK_SCAN_REVEAL
        self.hack_scan_cd[kind] = HACK_SCAN_CD
        self.add_noise(HACK_NOISE_SCAN)
        self.events.append(("hack_scan", kind))
        return True

    def hack_click(self, glyph: int) -> bool:
        """Щелчок по глифу. True — символ угадан."""
        if not self.tablet_open or not self.office_light:
            return False
        kind = self.hack_target
        if kind not in self.hack_progress or kind in self.hacked:
            return False
        stage = self.hack_stage[kind]
        if stage >= HACK_STAGES:
            return False
        if not self.stage_ready(kind):
            self.hack_message = f"ЭТАП ДОСТУПЕН В {self.gate_clock(stage)}"
            self.hack_timer = 1.8
            return False
        if self.hack_lock[kind] > 0.0:
            return False
        sequence = self.hack_sequences[kind][stage]
        progress = self.hack_progress[kind]
        if 0 <= progress < len(sequence) and glyph == sequence[progress]:
            self.hack_progress[kind] = progress + 1
            self.add_noise(HACK_NOISE_TICK)
            if self.hack_progress[kind] >= HACK_LEN:
                self.hack_progress[kind] = 0
                self.hack_stage[kind] = stage + 1
                self.hack_reveal[kind] = 0.0
                self.hack_announced[kind] = False
                if self.hack_stage[kind] >= HACK_STAGES:
                    self._finish_hack(kind)
                else:
                    self.hack_message = (
                        f"ЭТАП {self.hack_stage[kind]}/{HACK_STAGES} ГОТОВ"
                    )
                    self.hack_timer = 2.4
                    self.events.append(("hack_stage", kind))
            else:
                self.events.append(("hack_hit", kind))
            return True
        self.hack_progress[kind] = 0
        self.hack_lock[kind] = HACK_LOCK
        self.add_noise(HACK_NOISE_ERROR)
        self.hack_message = "НЕВЕРНО — ЭТАП СБРОШЕН"
        self.hack_timer = 1.8
        self.events.append(("hack_error", kind))
        return False

    def _finish_hack(self, kind: str) -> None:
        self.hacked.add(kind)
        monkey = next(m for m in self.monkeys if m.kind == kind)
        monkey.state = "hacked"
        monkey.index = 0
        monkey.door_timer = 0.0
        monkey.observed = 0.0
        monkey.appear = 0.0
        self.hack_message = f"{MONKEYS[kind]['name']} ВЗЛОМАН"
        self.hack_timer = 4.5
        self.tablet_open = False
        self.events.append(("hack_done", kind))

    # --- обновление ---
    def update(self, dt: float) -> None:
        if self.finished:
            return

        self.elapsed += dt
        self.hint_timer = max(0.0, self.hint_timer - dt)
        self.hack_timer = max(0.0, self.hack_timer - dt)

        if self.tablet_open:
            for kind in ("blind", "mute", "deaf"):
                self.hack_scan_cd[kind] = max(0.0, self.hack_scan_cd[kind] - dt)
                self.hack_lock[kind] = max(0.0, self.hack_lock[kind] - dt)
            active = self.hack_target
            if active in self.hack_reveal and active not in self.hacked:
                self.hack_reveal[active] = max(0.0, self.hack_reveal[active] - dt)

        for kind in ("blind", "mute", "deaf"):
            if kind in self.hacked:
                continue
            stage = self.hack_stage[kind]
            if stage >= HACK_STAGES or self.hack_announced[kind]:
                continue
            if self.elapsed >= HACK_STAGE_TIMES[stage]:
                self.hack_announced[kind] = True
                self.hack_reveal[kind] = HACK_PREVIEW
                self.hack_lock[kind] = 0.0
                self.hack_message = f"ЭТАП {stage + 1}/{HACK_STAGES} ДОСТУПЕН"
                self.hack_timer = 2.5
                self.events.append(("hack_ready", kind))

        hour = int(self.elapsed // HOUR_SECONDS)
        if hour > self.hour:
            self.hour = min(6, hour)
            if self.hour < 6:
                self.events.append(("hour",))

        if self.elapsed >= NIGHT_DURATION:
            self.finished = True
            self.won = bool(self.hacked)
            self.events.append(("win",) if self.won else ("nohack",))
            return

        for side in ("left", "right"):
            target = 1.0 if self.doors[side] else 0.0
            self.door_anim[side] += (target - self.door_anim[side]) * min(
                1.0, dt * 10.0
            )

        usage = POWER_BASE
        if self.office_light:
            usage += POWER_LAMP
        if self.monitor_open:
            usage += POWER_MONITOR
        if self.tablet_open:
            usage += POWER_TABLET
        usage += POWER_DOOR * sum(1 for value in self.doors.values() if value)
        usage += POWER_LIGHT * sum(1 for value in self.lights.values() if value)
        self.power = max(0.0, self.power - usage * dt)

        if self.power <= 0.0 and not self.power_out:
            self._enter_power_out()

        self.noise = max(0.0, self.noise - NOISE_DECAY * dt)

        for monkey in self.monkeys:
            monkey.appear = min(1.0, monkey.appear + dt * 2.2)

        if not self.power_out:
            for monkey in self.monkeys:
                self._update_monkey(monkey, dt)
        else:
            self.power_out_timer += dt
            if self.power_out_timer > 8.0 and self.attack is None:
                alive = [m for m in self.monkeys if m.state != "hacked"]
                if alive:
                    self._strike(random.choice(alive))

    def _enter_power_out(self) -> None:
        self.power = 0.0
        self.power_out = True
        self.monitor_open = False
        self.tablet_open = False
        self.office_light = False
        self.doors = {"left": False, "right": False}
        self.lights = {"left": False, "right": False}
        self.power_out_timer = 0.0
        self.events.append(("power_out",))

    def _interval(self, monkey: Monkey) -> float:
        base = self.cfg[monkey.kind]
        if monkey.kind == "blind":
            return base * (1.45 - BLIND_NOISE_GAIN * self.noise / 100.0)
        if monkey.kind == "mute":
            return base
        if self.lights[monkey.side]:
            return base * 0.45
        if self.monitor_open:
            return base * 0.82
        if self.office_light:
            return base * 1.35
        return base * 1.7

    def _update_monkey(self, monkey: Monkey, dt: float) -> None:
        if monkey.state == "hacked":
            return
        if monkey.delay > 0.0:
            monkey.delay -= dt
            return

        if monkey.state == "door":
            self._at_door(monkey, dt)
            return

        if (
            self.monitor_open
            and self.active_cam == self.pos(monkey)
        ):
            monkey.observed += dt
            if monkey.observed >= CAM_HOLD.get(monkey.kind, 3.0):
                monkey.observed = 0.0
                monkey.timer = 0.0
                self.events.append(("gaze", monkey.kind))
                self._retreat(monkey)
            return

        monkey.observed = max(0.0, monkey.observed - dt)
        monkey.timer += dt
        if monkey.timer < self._interval(monkey):
            return
        monkey.timer = 0.0

        if monkey.kind == "blind":
            if self.noise < NOISE_BLIND_HEAR:
                if monkey.index > 0:
                    self._retreat(monkey)
            else:
                self._advance(monkey)
        elif monkey.kind == "mute":
            self._advance(monkey)
        else:
            dark = not self.lights[monkey.side] and not self.monitor_open
            if dark and monkey.index > 0 and random.random() < 0.65:
                self._retreat(monkey)
            else:
                self._advance(monkey)

    def _advance(self, monkey: Monkey) -> None:
        path = self.path_for(monkey)
        if monkey.index >= len(path) - 1:
            return
        monkey.index += 1
        room = path[monkey.index]
        monkey.appear = 0.0
        if room.endswith("door"):
            monkey.state = "door"
            monkey.door_timer = 0.0
            self.events.append(("step", monkey.kind, monkey.side))
            self.events.append(("door", monkey.kind))
            if not monkey.hinted:
                monkey.hinted = True
                if self.night <= 2:
                    self.hint_text = MONKEYS[monkey.kind]["hint"]
                    self.hint_timer = 5.5
        else:
            self.events.append(("step", monkey.kind, monkey.side))

    def _retreat(self, monkey: Monkey) -> None:
        monkey.appear = 0.0
        if monkey.state == "door":
            monkey.state = "roam"
            monkey.index = 2
            monkey.door_timer = 0.0
            self.events.append(("retreat", monkey.kind, monkey.side))
            return
        if monkey.index > 0:
            monkey.index -= 1
            self.events.append(("retreat", monkey.kind, monkey.side))
        elif random.random() < 0.35:
            monkey.side = "right" if monkey.side == "left" else "left"
            self.events.append(("retreat", monkey.kind, monkey.side))

    def _strike(self, monkey: Monkey) -> None:
        if self.attack is not None:
            return
        self.attack = monkey.kind
        self.events.append(("attack", monkey.kind))

    def _at_door(self, monkey: Monkey, dt: float) -> None:
        monkey.door_timer += dt
        side = monkey.side

        if monkey.kind == "blind":
            if monkey.door_timer > BLIND_DOOR_GRACE and self.noise > NOISE_BLIND_ATTACK:
                self._strike(monkey)
            elif monkey.door_timer > 6.0:
                self._retreat(monkey)

        elif monkey.kind == "mute":
            if self.doors[side]:
                if monkey.door_timer > 2.0:
                    self._retreat(monkey)
            elif monkey.door_timer > 4.2:
                self._strike(monkey)

        else:
            sees_door_light = self.lights[side]
            sees_monitor = self.monitor_open
            sees_lamp = self.office_light
            if sees_door_light or sees_monitor or sees_lamp:
                limits = []
                if sees_door_light:
                    limits.append(DEAF_LIGHT_ATTACK)
                if sees_monitor:
                    limits.append(DEAF_MONITOR_ATTACK)
                if sees_lamp:
                    limits.append(DEAF_LAMP_ATTACK)
                limit = min(limits)
                if self.doors[side]:
                    limit += DEAF_DOOR_BONUS
                if monkey.door_timer > limit:
                    self._strike(monkey)
            elif self.doors[side]:
                if monkey.door_timer > DEAF_DOOR_DARK_RETREAT:
                    self._retreat(monkey)
            elif monkey.door_timer > DEAF_DARK_RETREAT:
                self._retreat(monkey)
