import math
import subprocess
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy import signal

RATE = 44100
OVER = 2
OUT = Path(__file__).resolve().parents[2] / "src" / "client" / "public" / "game" / "sounds"
LEAD = 0.25
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SEED = 20261223


def count(seconds):
    return int(round(seconds * RATE))


def hz(name):
    step = STEPS[name[0]]
    rest = name[1:]
    while rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 440.0 * 2 ** ((step + 12 * (int(rest) + 1) - 69) / 12)


def wave_of(kind, freq, n, duty=0.5):
    many = n * OVER
    pitch = np.repeat(np.asarray(freq, float), OVER) if np.ndim(freq) else np.full(many, float(freq))
    turns = np.cumsum(pitch) / (RATE * OVER)
    spot = turns % 1.0
    if kind == "sine":
        raw = np.sin(2 * np.pi * turns)
    elif kind == "square":
        raw = np.where(spot < duty, 1.0, -1.0) - (2 * duty - 1)
    elif kind == "saw":
        raw = 2 * spot - 1
    else:
        raw = 2 * np.abs(2 * spot - 1) - 1
    return signal.resample_poly(raw, 1, OVER)[:n]


def fade(n, half):
    return 0.5 ** (np.arange(n) / RATE / half)


def shape(n, attack=0.004, drop=0.06, hold=0.6, release=0.04):
    at = np.arange(n) / RATE
    rise = np.clip(at / max(attack, 1e-6), 0, 1)
    body = np.where(at < attack + drop, 1 - (1 - hold) * np.clip((at - attack) / max(drop, 1e-6), 0, 1), hold)
    tail = np.clip((n / RATE - at) / max(release, 1e-6), 0, 1)
    return rise * body * tail


def low(x, cut, order=2):
    return signal.sosfilt(signal.butter(order, cut, "low", fs=RATE, output="sos"), x)


def high(x, cut, order=2):
    return signal.sosfilt(signal.butter(order, cut, "high", fs=RATE, output="sos"), x)


def band(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, (lo, hi), "band", fs=RATE, output="sos"), x)


def glide(x, cuts, sharp=2.0, kind="band"):
    step = 2 * np.sin(np.pi * np.minimum(cuts, RATE / 6.5) / RATE)
    damp = 1 / sharp
    out = np.empty(len(x))
    lows = bands = 0.0
    for i in range(len(x)):
        lows += step[i] * bands
        highs = x[i] - lows - damp * bands
        bands += step[i] * highs
        out[i] = bands if kind == "band" else lows if kind == "low" else highs
    return out


def hiss(n, rng):
    return rng.standard_normal(n)


def curve(start, end, n, bend=1.0):
    return start + (end - start) * np.linspace(0, 1, n) ** bend


def sweep(start, end, n):
    return start * (end / start) ** np.linspace(0, 1, n)


class Mix:
    def __init__(self, seconds, loop=False):
        self.n = count(seconds)
        self.loop = loop
        self.data = np.zeros((self.n, 2))

    def add(self, at, mono, gain=1.0, pan=0.0):
        angle = (pan + 1) * math.pi / 4
        spots = count(at) + np.arange(len(mono))
        if self.loop:
            spots %= self.n
        else:
            keep = spots < self.n
            spots, mono = spots[keep], mono[keep]
        np.add.at(self.data[:, 0], spots, mono * gain * math.cos(angle))
        np.add.at(self.data[:, 1], spots, mono * gain * math.sin(angle))

    def room(self, seconds=1.1, wet=0.18, dark=6500, seed=3):
        rng = np.random.default_rng(seed)
        n = count(seconds)
        tail = np.stack([low(high(hiss(n, rng), 350), dark) * fade(n, seconds / 7) for _ in range(2)], axis=1)
        tail /= np.sqrt((tail**2).sum(axis=0))
        echo = np.stack([signal.fftconvolve(self.data[:, side], tail[:, side]) for side in range(2)], axis=1)
        if self.loop:
            spots = np.arange(len(echo)) % self.n
            folded = np.zeros_like(self.data)
            for side in range(2):
                np.add.at(folded[:, side], spots, echo[:, side])
            self.data += folded * wet
        else:
            self.data = np.concatenate([self.data, np.zeros((len(echo) - self.n, 2))]) + echo * wet
            self.n = len(self.data)
        return self

    def done(self, peak=0.89, push=1.0, out=0.0):
        data = self.data - self.data.mean(axis=0) if self.loop else np.stack([high(self.data[:, side], 25) for side in range(2)], axis=1)
        data = data / max(np.abs(data).max(), 1e-9)
        if push > 1:
            data = np.tanh(data * push) / math.tanh(push)
        if out and not self.loop:
            n = min(count(out), len(data))
            data[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
        return data / max(np.abs(data).max(), 1e-9) * peak


def pulse(freq, seconds, duty=0.25, wobble=0.0, **form):
    n = count(seconds)
    pitch = freq * (1 + wobble * np.sin(2 * np.pi * 5.5 * np.arange(n) / RATE) * np.clip(np.arange(n) / RATE / 0.18, 0, 1)) if wobble else freq
    return wave_of("square", pitch, n, duty) * shape(n, **form)


def deep(freq, seconds):
    n = count(seconds)
    body = wave_of("tri", freq, n) + 0.28 * low(wave_of("square", freq, n, 0.5), 900)
    return body * shape(n, 0.003, 0.05, 0.75, 0.03)


def soft(freqs, seconds, cut=1700):
    n = count(seconds)
    body = sum(wave_of("saw", f * bend, n) for f in freqs for bend in (0.996, 1.004))
    return low(body, cut) * shape(n, 0.16, 0.2, 0.8, 0.22) / len(freqs)


def bell(freq, seconds):
    n = count(seconds)
    parts = ((1.0, 1.0, 0.28), (2.76, 0.45, 0.12), (5.4, 0.22, 0.06), (8.9, 0.1, 0.035))
    body = sum(amount * wave_of("sine", freq * ratio, n) * fade(n, half * seconds / 0.9) for ratio, amount, half in parts)
    return body * shape(n, 0.002, 0.01, 1.0, 0.05)


def kick(strong=1.0):
    n = count(0.22)
    body = wave_of("sine", sweep(165, 44, n), n) * fade(n, 0.045)
    return (body + 0.3 * high(wave_of("square", 900, n), 700) * fade(n, 0.003)) * strong


def snare(rng, strong=1.0):
    n = count(0.16)
    return (band(hiss(n, rng), 1400, 8500) * fade(n, 0.032) + 0.5 * wave_of("tri", sweep(240, 170, n), n) * fade(n, 0.03)) * strong


def hat(rng, strong=1.0, wide=False):
    n = count(0.16 if wide else 0.04)
    return high(hiss(n, rng), 7000, 4) * fade(n, 0.04 if wide else 0.008) * strong


def metal(n, lift=1.0):
    bars = (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)
    return sum(wave_of("square", f * 5.1 * lift, n) for f in bars) / len(bars)


def tense():
    bpm = 172
    beat = 60 / bpm
    half, tick = beat / 2, beat / 4
    bar = beat * 4
    chords = (("D", "F", "A"), ("Bb", "D", "F"), ("G", "Bb", "D"), ("A", "C#", "E"))
    lows = ("D2", "Bb1", "G1", "A1")
    lead = (
        ((0, 1, "D5"), (1.5, 0.5, "D5"), (2, 1, "F5"), (3, 1, "E5"), (4, 2, "D5"), (6, 1, "A4"), (7, 1, "C5")),
        ((0, 1, "D5"), (1.5, 0.5, "D5"), (2, 1, "F5"), (3, 1, "G5"), (4, 2, "F5"), (6, 1, "D5"), (7, 1, "F5")),
        ((0, 1, "G5"), (1.5, 0.5, "G5"), (2, 1, "Bb5"), (3, 1, "A5"), (4, 2, "G5"), (6, 1, "D5"), (7, 1, "G5")),
        ((0, 1, "A5"), (1, 1, "G5"), (2, 1, "E5"), (3, 1, "C#5"), (4, 1, "E5"), (5, 1, "G5"), (6, 2, "A5")),
    )
    order = (0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 3, 2, 1)
    rng = np.random.default_rng(SEED)
    mix = Mix(bar * 4, loop=True)
    for index, (chord, root, line) in enumerate(zip(chords, lows, lead)):
        start = index * bar
        base = hz(root)
        for step, lift in enumerate((1, 1, 2, 1, 1, 2, 1, 2)):
            mix.add(start + step * half, deep(base * lift, half * 0.82), 0.5)
        ladder = [hz(f"{name}4") for name in chord]
        ladder = sorted(ladder + [f * 2 for f in ladder])
        for step, rung in enumerate(order):
            mix.add(start + step * tick, pulse(ladder[rung], tick * 0.9, 0.125, hold=0.35), 0.13, 0.45 if step % 2 else -0.45)
        for spot in (1.5, 3.5):
            for name in (chord[0], chord[2]):
                mix.add(start + spot * beat, pulse(hz(f"{name}4"), half * 0.55, 0.5, hold=0.4), 0.11, -0.2)
        for at, length, name in line:
            mix.add(start + at * half, pulse(hz(name), length * half * 0.92, 0.25, 0.006 if length >= 2 else 0, hold=0.55), 0.2, 0.1)
        for step in range(4):
            mix.add(start + step * beat, kick(), 0.62)
            if step % 2:
                mix.add(start + step * beat, snare(rng), 0.34)
        if index % 2:
            mix.add(start + bar - tick, kick(0.7), 0.5)
        for step in range(16):
            rolling = index == 3 and step >= 8
            mix.add(start + step * tick, hat(rng, 1.0 if step % 4 == 2 else 0.55), 0.12, 0.25)
            if rolling:
                mix.add(start + step * tick, snare(rng, 0.35 + 0.65 * (step - 8) / 7), 0.3)
    return mix.room(0.7, 0.1).done(0.8, 1.6)


def theme():
    bpm = 132
    beat = 60 / bpm
    half = beat / 2
    bar = beat * 4
    chords = (
        ("D3", "D", "F#", "A"), ("A2", "A", "C#", "E"), ("B2", "B", "D", "F#"), ("G2", "G", "B", "D"),
        ("D3", "D", "F#", "A"), ("A2", "A", "C#", "E"), ("G2", "G", "B", "D"), ("A2", "A", "C#", "E"),
    )
    lead = (
        ((0, 2, "F#5"), (2, 1, "A5"), (3, 1, "D6"), (4, 3, "A5"), (7, 1, "F#5")),
        ((0, 2, "E5"), (2, 1, "A5"), (3, 1, "C#6"), (4, 3, "B5"), (7, 1, "A5")),
        ((0, 2, "D5"), (2, 1, "F#5"), (3, 1, "B5"), (4, 2, "A5"), (6, 1, "F#5"), (7, 1, "D5")),
        ((0, 3, "G5"), (3, 1, "B5"), (4, 4, "D6")),
        ((0, 2, "F#5"), (2, 1, "A5"), (3, 1, "D6"), (4, 2, "E6"), (6, 2, "D6")),
        ((0, 2, "C#6"), (2, 1, "B5"), (3, 1, "A5"), (4, 3, "E5"), (7, 1, "A5")),
        ((0, 2, "B5"), (2, 1, "G5"), (3, 1, "B5"), (4, 2, "D6"), (6, 2, "B5")),
        ((0, 3, "A5"), (3, 1, "C#6"), (4, 4, "E6")),
    )
    rng = np.random.default_rng(SEED + 1)
    mix = Mix(bar * 8, loop=True)
    for index, ((root, *names), line) in enumerate(zip(chords, lead)):
        start = index * bar
        base = hz(root)
        tones = [hz(f"{name}4") for name in names]
        for step, lift in ((0, 1), (2, 1), (3, 1), (5, 1), (6, 1.5), (7, 2)):
            mix.add(start + step * half, deep(base * lift, half * (1.7 if step == 0 else 0.85)), 0.46)
        mix.add(start, soft(tones, bar * 1.02), 0.2)
        for step, pick in enumerate((0, 2, 3, 2, 4, 2, 3, 2)):
            ladder = tones + [tones[0] * 2, tones[1] * 2]
            pluck = pulse(ladder[pick], half * 0.8, 0.25, attack=0.002, drop=0.09, hold=0.12)
            mix.add(start + step * half, pluck, 0.12, 0.5)
            mix.add(start + step * half + beat * 0.75, pluck, 0.045, -0.5)
        for at, length, name in line:
            mix.add(start + at * half, pulse(hz(name), length * half * 0.94, 0.5, 0.007 if length >= 2 else 0, hold=0.62), 0.15, -0.08)
        for spot in (0, 1.5, 2):
            mix.add(start + spot * beat, kick(0.9), 0.5)
        for spot in (1, 3):
            mix.add(start + spot * beat, snare(rng, 0.8), 0.26)
        for step in range(8):
            mix.add(start + step * half, hat(rng, 0.9 if step % 2 else 0.5, wide=step == 7), 0.1, 0.3)
    return mix.room(1.2, 0.16).done(0.72, 1.4)


def crash():
    rng = np.random.default_rng(SEED + 2)
    mix = Mix(2.6)
    n = count(2.4)
    plate = high(hiss(n, rng), 3200, 2) * fade(n, 0.34) + 0.8 * high(metal(n), 2600, 2) * fade(n, 0.42)
    mix.add(0, plate * shape(n, 0.001, 0.02, 1.0, 0.3), 0.5, -0.15)
    mix.add(0.004, high(hiss(n, rng), 5200, 2) * fade(n, 0.26), 0.3, 0.3)
    hit = count(0.85)
    for name in ("D2", "A2", "D3", "A3", "D4", "F#4", "A4"):
        f = hz(name)
        horn = sum(wave_of("saw", f * bend, hit) for bend in (0.994, 1.0, 1.006))
        opened = glide(horn, sweep(5200, 700, hit), 1.2, "low")
        mix.add(0, opened * shape(hit, 0.002, 0.12, 0.45, 0.4), 0.075, 0.25 if f > 200 else 0)
    boom = count(0.7)
    mix.add(0, wave_of("sine", sweep(120, 38, boom), boom) * fade(boom, 0.13), 0.75)
    snap = count(0.03)
    mix.add(0, high(hiss(snap, rng), 1500) * fade(snap, 0.004), 0.5)
    return mix.room(1.5, 0.22).done(0.92, 1.8, 0.5)


def rustle():
    rng = np.random.default_rng(SEED + 3)
    mix = Mix(0.38)
    n = count(0.36)
    at = np.arange(n) / RATE
    swell = (np.exp(-(((at - 0.07) / 0.035) ** 2)) + 0.8 * np.exp(-(((at - 0.19) / 0.045) ** 2)) + 0.5 * np.exp(-(((at - 0.29) / 0.03) ** 2)))
    grain = np.abs(low(hiss(n, rng), 90)) * 14
    cloth = band(hiss(n, rng), 900, 5200) * swell * (0.55 + np.clip(grain, 0, 1))
    mix.add(0.01, cloth, 1.0, -0.1)
    return mix.done(0.5)


def whip():
    rng = np.random.default_rng(SEED + 4)
    mix = Mix(0.34)
    n = count(0.3)
    at = np.linspace(0, 1, n)
    air = glide(hiss(n, rng), sweep(420, 7200, n), 3.0) * np.sin(np.pi * at**0.7) ** 2
    mix.add(0, air, 1.0, 0.0)
    chirp = count(0.16)
    mix.add(0.1, wave_of("square", sweep(520, 2100, chirp), chirp, 0.25) * shape(chirp, 0.01, 0.05, 0.5, 0.06), 0.12, 0.2)
    return mix.room(0.4, 0.12).done(0.8)


def crackle(n, rng, thick):
    sparks = (rng.random(n) < thick / RATE) * rng.uniform(0.4, 1.0, n)
    marks = signal.fftconvolve(sparks, fade(count(0.012), 0.0018))[:n]
    return high(hiss(n, rng), 2400) * marks + 0.25 * band(hiss(n, rng), 3500, 9000) * low(np.abs(hiss(n, rng)), 30) * 4


def tear():
    rng = np.random.default_rng(SEED + 5)
    seconds = 0.9
    n = count(seconds)
    body = crackle(n * 2, rng, 260)
    cross = np.linspace(0, 1, n)
    folded = body[:n] * np.sqrt(cross) + body[n:] * np.sqrt(1 - cross)
    mix = Mix(seconds, loop=True)
    mix.add(0, np.roll(folded, n // 3), 1.0, -0.1)
    mix.add(0, np.roll(folded, -n // 4) * 0.6, 1.0, 0.4)
    return mix.done(0.6)


def rip():
    rng = np.random.default_rng(SEED + 6)
    mix = Mix(0.42)
    n = count(0.3)
    torn = glide(crackle(n, rng, 900) + 0.5 * hiss(n, rng), sweep(6500, 1500, n), 1.4) * shape(n, 0.002, 0.1, 0.5, 0.12)
    mix.add(0, torn, 1.0, 0.05)
    pop = count(0.08)
    mix.add(0.02, wave_of("sine", sweep(260, 110, pop), pop) * fade(pop, 0.015), 0.5)
    return mix.room(0.35, 0.1).done(0.85)


def flap():
    rng = np.random.default_rng(SEED + 7)
    mix = Mix(0.75)
    n = count(0.7)
    at = np.arange(n) / RATE
    beat = np.clip(np.sin(2 * np.pi * (11 + 9 * at) * at), 0, 1) ** 3
    mix.add(0, band(hiss(n, rng), 500, 3600) * beat * fade(n, 0.22), 1.0, 0.2)
    return mix.done(0.45, out=0.1)


def beam():
    rng = np.random.default_rng(SEED + 8)
    seconds = 1.75
    mix = Mix(seconds)
    n = count(seconds)
    grow = np.linspace(0, 1, n)
    for index, name in enumerate(("D4", "A4", "D5", "F#5", "A5")):
        f = hz(name)
        rise = wave_of("sine", f * 2 ** (grow**1.6 * 1.0), n) + 0.3 * wave_of("tri", f * 2.005 * 2 ** (grow**1.6), n)
        mix.add(0, rise * grow**1.5 * shape(n, 0.05, 0.1, 1.0, 0.12), 0.13, (index - 2) * 0.3)
    mix.add(0, glide(hiss(n, rng), sweep(600, 9000, n), 2.5) * grow**2.2 * shape(n, 0.05, 0.1, 1.0, 0.08), 0.32)
    for at, name in zip(np.linspace(0.5, 1.55, 9), ("D6", "E6", "F#6", "A6", "B6", "D7", "E7", "F#7", "A7")):
        mix.add(at, bell(hz(name), 0.5), 0.07, rng.uniform(-0.8, 0.8))
    low_n = count(0.5)
    mix.add(0, wave_of("sine", sweep(70, 140, low_n), low_n) * shape(low_n, 0.02, 0.1, 0.6, 0.25), 0.4)
    return mix.room(1.4, 0.25).done(0.85, 1.3, 0.4)


def fall():
    rng = np.random.default_rng(SEED + 9)
    mix = Mix(0.6)
    n = count(0.55)
    at = np.linspace(0, 1, n)
    air = glide(hiss(n, rng), sweep(3800, 700, n), 1.6) * np.sin(np.pi * at**0.6) ** 1.5
    shiver = 0.75 + 0.25 * np.sin(2 * np.pi * 23 * np.arange(n) / RATE)
    mix.add(0, air * shiver, 1.0)
    return mix.done(0.5)


def spot():
    rng = np.random.default_rng(SEED + 10)
    mix = Mix(0.55)
    thud = count(0.2)
    mix.add(0, wave_of("sine", sweep(150, 62, thud), thud) * fade(thud, 0.035), 1.0)
    click = count(0.02)
    mix.add(0, band(hiss(click, rng), 1800, 7000) * fade(click, 0.003), 0.7)
    mix.add(0.012, band(hiss(click, rng), 2500, 9000) * fade(click, 0.002), 0.35, 0.3)
    hum = count(0.5)
    buzz = low(wave_of("saw", 120, hum), 1400) * shape(hum, 0.01, 0.1, 0.35, 0.3)
    mix.add(0.01, buzz, 0.1)
    return mix.room(0.6, 0.2).done(0.8, out=0.15)


def land():
    rng = np.random.default_rng(SEED + 11)
    mix = Mix(0.3)
    thump = count(0.12)
    mix.add(0, low(hiss(thump, rng), 420) * fade(thump, 0.022), 1.0)
    mix.add(0, wave_of("sine", sweep(180, 90, thump), thump) * fade(thump, 0.02), 0.5)
    flick = count(0.07)
    mix.add(0.004, band(hiss(flick, rng), 2200, 8000) * fade(flick, 0.01), 0.55, 0.15)
    return mix.room(0.3, 0.1).done(0.7)


def slam():
    rng = np.random.default_rng(SEED + 12)
    mix = Mix(1.5)
    boom = count(0.6)
    mix.add(0, wave_of("sine", sweep(130, 42, boom), boom) * fade(boom, 0.1), 0.9)
    burst = count(0.25)
    mix.add(0, low(hiss(burst, rng), 2600) * fade(burst, 0.03), 0.5)
    hit = count(0.9)
    for name in ("D3", "A3", "D4", "F#4", "A4", "E5", "A5"):
        f = hz(name)
        body = wave_of("square", f, hit, 0.5) + wave_of("saw", f * 1.005, hit)
        mix.add(0.004, glide(body, sweep(6500, 1200, hit), 1.1, "low") * shape(hit, 0.002, 0.18, 0.35, 0.45), 0.055, 0.3 if f > 300 else -0.1)
    splash = count(0.9)
    mix.add(0.002, (high(hiss(splash, rng), 4500) + 0.6 * high(metal(splash, 1.3), 3500)) * fade(splash, 0.16), 0.2, -0.25)
    for index, name in enumerate(("A5", "D6", "F#6")):
        mix.add(0.05 + index * 0.045, bell(hz(name), 0.7), 0.07, (index - 1) * 0.5)
    return mix.room(1.2, 0.2).done(0.92, 1.7, 0.4)


def blip():
    mix = Mix(0.05)
    n = count(0.042)
    mix.add(0, wave_of("square", sweep(990, 880, n), n, 0.25) * shape(n, 0.001, 0.012, 0.3, 0.02), 1.0)
    return mix.done(0.35)


def chime():
    mix = Mix(1.2)
    rng = np.random.default_rng(SEED + 13)
    names = ("D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6", "A6", "B6", "D7", "F#7")
    for index, name in enumerate(names):
        at = 0.045 * index + 0.0012 * index**2
        mix.add(at, bell(hz(name), 0.75), 0.16 + 0.006 * index, rng.uniform(-0.75, 0.75))
    air = count(0.8)
    mix.add(0, high(hiss(air, rng), 8000) * np.sin(np.pi * np.linspace(0, 1, air)) ** 2 * 0.05, 1.0)
    return mix.room(1.6, 0.3).done(0.75, out=0.5)


def cut():
    rng = np.random.default_rng(SEED + 14)
    mix = Mix(0.22)
    click = count(0.03)
    mix.add(0, band(hiss(click, rng), 1500, 9000) * fade(click, 0.004), 1.0)
    stab = count(0.12)
    for name in ("D5", "A5"):
        mix.add(0.002, wave_of("square", hz(name), stab, 0.25) * shape(stab, 0.001, 0.03, 0.25, 0.05), 0.2)
    air = count(0.16)
    mix.add(0, glide(hiss(air, rng), sweep(900, 5200, air), 2.2) * np.sin(np.pi * np.linspace(0, 1, air)) ** 2, 0.5, 0.2)
    thud = count(0.09)
    mix.add(0, wave_of("sine", sweep(190, 80, thud), thud) * fade(thud, 0.018), 0.6)
    return mix.room(0.3, 0.12).done(0.8)


def turn():
    rng = np.random.default_rng(SEED + 15)
    mix = Mix(0.34)
    n = count(0.3)
    at = np.linspace(0, 1, n)
    cuts = 1400 + 3600 * np.sin(np.pi * at) ** 1.5
    mix.add(0, glide(hiss(n, rng), cuts, 1.8) * np.sin(np.pi * at**0.8) ** 2, 1.0, 0.1)
    return mix.done(0.42)


def fail():
    mix = Mix(0.62)
    for index, name in enumerate(("G3", "D3")):
        n = count(0.24)
        f = hz(name)
        body = low(wave_of("square", f, n, 0.5) + wave_of("square", f * 1.012, n, 0.5), 1900)
        mix.add(index * 0.2, body * shape(n, 0.004, 0.05, 0.7, 0.06), 0.5)
    return mix.room(0.4, 0.1).done(0.6)


SOUNDS = {
    "tense": (tense, True, "112k"),
    "theme": (theme, True, "112k"),
    "crash": (crash, False, "96k"),
    "rustle": (rustle, False, "80k"),
    "whip": (whip, False, "80k"),
    "tear": (tear, True, "96k"),
    "rip": (rip, False, "80k"),
    "flap": (flap, False, "80k"),
    "beam": (beam, False, "96k"),
    "fall": (fall, False, "80k"),
    "spot": (spot, False, "80k"),
    "land": (land, False, "80k"),
    "slam": (slam, False, "96k"),
    "blip": (blip, False, "80k"),
    "chime": (chime, False, "96k"),
    "cut": (cut, False, "80k"),
    "turn": (turn, False, "80k"),
    "fail": (fail, False, "80k"),
}


def save(name, data, loop, rate, folder):
    lead = count(LEAD)
    whole = np.concatenate([data[-lead:], data, data[:lead]]) if loop else data
    raw = Path(folder) / (name + ".wav")
    with wave.open(str(raw), "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.clip(whole, -1, 1) * 32767).astype("<i2").tobytes())
    made = OUT / f"scout_{name}.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", rate, str(made)], check=True)
    return made


def check(name, data, loop, made):
    peak = float(np.abs(data).max())
    level = 20 * math.log10(max(float(np.sqrt((data**2).mean())), 1e-9))
    seam = float(np.abs(data[0] - data[-1]).max())
    jump = float(np.abs(np.diff(data, axis=0)).max())
    edge = float(np.abs(data[-count(0.004):]).max())
    faults = []
    if peak > 0.99:
        faults.append("clips")
    if not np.isfinite(data).all():
        faults.append("not finite")
    if loop and seam > max(jump * 1.2, 0.05):
        faults.append(f"loop seam {seam:.3f}")
    if not loop and edge > 0.02:
        faults.append(f"ends loud {edge:.3f}")
    state = "ok  " if not faults else "FAIL"
    kind = f"loop {len(data) / RATE:.6f}" if loop else "shot"
    print(f"{state} {name:7s} {len(data) / RATE:6.2f}s peak {peak:.2f} level {level:6.1f}dB {made.stat().st_size:7d} bytes {kind} {' '.join(faults)}")
    return not faults


def main():
    wanted = sys.argv[1:] or list(SOUNDS)
    OUT.mkdir(parents=True, exist_ok=True)
    passed = True
    with TemporaryDirectory() as folder:
        for name in wanted:
            make, loop, rate = SOUNDS[name]
            data = make()
            passed = check(name, data, loop, save(name, data, loop, rate, folder)) and passed
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
