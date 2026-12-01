"""Процедурный звук: гул, шаги, двери, статика, крик. Без внешних файлов."""
from __future__ import annotations

import math
import random
from array import array

import pygame

SR = 22050


def _clamp(value: float) -> float:
    return -1.0 if value < -1.0 else (1.0 if value > 1.0 else value)


def _mk_stereo(samples, volume: float = 1.0) -> pygame.mixer.Sound:
    buf = array("h")
    for left, right in samples:
        buf.append(int(_clamp(left * volume) * 32767))
        buf.append(int(_clamp(right * volume) * 32767))
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _mk_mono(samples, volume: float = 1.0) -> pygame.mixer.Sound:
    buf = array("h")
    for sample in samples:
        value = int(_clamp(sample * volume) * 32767)
        buf.append(value)
        buf.append(value)
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _pan(left: float, right: float, pan: float):
    gl = 0.5 - 0.35 * pan
    gr = 0.5 + 0.35 * pan
    return left * gl, right * gr


def _footstep(pan: float, base: float, dur: float, heavy: bool):
    count = int(SR * dur)
    out = []
    for i in range(count):
        t = i / SR
        env = math.exp(-t * (8.0 if heavy else 13.0))
        env *= min(1.0, t * 120.0)
        thud = math.sin(2 * math.pi * base * t) * (0.95 if heavy else 0.7)
        thud += math.sin(2 * math.pi * base * 0.5 * t) * 0.4
        noise = random.uniform(-1.0, 1.0) * (0.5 if heavy else 0.3)
        sample = (thud + noise) * env
        out.append(_pan(sample, sample, pan))
    return _mk_stereo(out)


def _slam(pan: float):
    count = int(SR * 0.55)
    out = []
    for i in range(count):
        t = i / SR
        env = math.exp(-t * 7.0)
        thump = math.sin(2 * math.pi * (48.0 - 20.0 * t) * t) * 0.9
        noise = random.uniform(-1.0, 1.0) * 0.8 * math.exp(-t * 20.0)
        sample = (thump + noise) * env
        out.append(_pan(sample, sample, pan))
    return _mk_stereo(out)


def _click():
    count = int(SR * 0.05)
    out = []
    for i in range(count):
        t = i / SR
        env = math.exp(-t * 60.0)
        sample = math.sin(2 * math.pi * 1400.0 * t) * env * 0.6
        sample += random.uniform(-1.0, 1.0) * env * 0.2
        out.append(sample)
    return _mk_mono(out)


def _burst(dur: float, vol: float):
    count = int(SR * dur)
    out = []
    for i in range(count):
        t = i / SR
        env = min(1.0, t * 80.0) * math.exp(-t * 10.0)
        out.append(random.uniform(-1.0, 1.0) * env * vol)
    return _mk_mono(out)


def _static_loop(dur: float = 0.8):
    count = int(SR * dur)
    raw = [random.uniform(-1.0, 1.0) for _ in range(count)]
    fade = int(SR * 0.05)
    for i in range(fade):
        a = i / fade
        raw[i] = raw[i] * a + raw[count - fade + i] * (1.0 - a)
    return _mk_mono([s * 0.5 for s in raw])


def _scream(dur: float = 1.5):
    count = int(SR * dur)
    out = []
    phase = 0.0
    for i in range(count):
        t = i / SR
        freq = 520.0 * math.exp(-t * 1.4) + 70.0
        phase += 2 * math.pi * freq / SR
        saw = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
        noise = random.uniform(-1.0, 1.0)
        env = min(1.0, t * 30.0) * math.exp(-t * 1.1)
        sample = (saw * 0.55 + noise * 0.45) * env
        out.append(math.tanh(sample * 2.2))
    return _mk_mono(out, 0.9)


def _chime():
    count = int(SR * 1.2)
    out = []
    freqs = (392.0, 523.25, 659.25)
    for i in range(count):
        t = i / SR
        sample = 0.0
        for k, freq in enumerate(freqs):
            start = k * 0.16
            if t >= start:
                tt = t - start
                sample += math.sin(2 * math.pi * freq * tt) * math.exp(-tt * 3.0) * 0.22
        out.append(sample)
    return _mk_mono(out, 0.7)


def _power_down():
    count = int(SR * 1.4)
    out = []
    phase = 0.0
    for i in range(count):
        t = i / SR
        freq = 320.0 * math.exp(-t * 1.6) + 40.0
        phase += 2 * math.pi * freq / SR
        out.append(math.sin(phase) * math.exp(-t * 1.2) * 0.7)
    return _mk_mono(out, 0.8)


def _ambient(dur: float = 4.0):
    count = int(SR * dur)
    out = []
    for i in range(count):
        t = i / SR
        mod = 0.65 + 0.35 * math.sin(2 * math.pi * 0.25 * t)
        sample = (
            math.sin(2 * math.pi * 55.0 * t) * 0.5
            + math.sin(2 * math.pi * 82.5 * t) * 0.22
            + math.sin(2 * math.pi * 27.5 * t) * 0.28
        )
        sample *= 0.32 * mod
        out.append((sample, sample))
    return _mk_stereo(out)


class Audio:
    """Обёртка над mixer. При отсутствии звуковой карты молча отключается."""

    def __init__(self):
        self.ok = False
        self.muted = False
        self._static_on = False
        self.sounds: dict = {}
        try:
            pygame.mixer.init(frequency=SR, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(24)
            self.ok = True
        except Exception:
            return
        try:
            self.sounds = {
                "ambient": _ambient(),
                "static": _static_loop(),
                "click": _click(),
                "cam": _burst(0.16, 0.35),
                "cam_switch": _burst(0.10, 0.22),
                "slam_left": _slam(-0.8),
                "slam_right": _slam(0.8),
                "step_blind_left": _footstep(-0.85, 58.0, 0.34, False),
                "step_blind_right": _footstep(0.85, 58.0, 0.34, False),
                "step_deaf_left": _footstep(-0.85, 42.0, 0.40, True),
                "step_deaf_right": _footstep(0.85, 42.0, 0.40, True),
                "scream": _scream(),
                "chime": _chime(),
                "power_down": _power_down(),
            }
        except Exception:
            self.ok = False
            return
        self.ambient = pygame.mixer.Channel(0)
        self.static = pygame.mixer.Channel(1)
        self.ambient.play(self.sounds["ambient"], loops=-1)
        self.ambient.set_volume(0.55)
        self.static.play(self.sounds["static"], loops=-1)
        self.static.set_volume(0.0)

    def play(self, name: str, volume: float = 1.0) -> None:
        if not self.ok or self.muted:
            return
        sound = self.sounds.get(name)
        if sound is None:
            return
        channel = pygame.mixer.find_channel()
        if channel is not None:
            channel.set_volume(volume)
            channel.play(sound)

    def set_static(self, on: bool) -> None:
        if not self.ok or on == self._static_on:
            return
        self._static_on = on
        self.static.set_volume(0.16 if (on and not self.muted) else 0.0)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.ok:
            self.ambient.set_volume(0.0 if self.muted else 0.55)
            self.static.set_volume(
                0.0 if (self.muted or not self._static_on) else 0.16
            )
            if self.muted:
                for index in range(2, pygame.mixer.get_num_channels()):
                    pygame.mixer.Channel(index).stop()
        return self.muted

    def stop_oneshots(self) -> None:
        if not self.ok:
            return
        for index in range(2, pygame.mixer.get_num_channels()):
            pygame.mixer.Channel(index).stop()
