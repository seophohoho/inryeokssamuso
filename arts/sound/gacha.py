import subprocess
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "src" / "client" / "public" / "game" / "sounds"
RATE = 44100
OVER = 4
FINE = RATE * OVER
CEILING = 15000
ONE, TEN, LATE, LANDING = 6.0, 8.8, 4.6, 2.26
GRADES = ("common", "rare", "epic", "legendary")
MAJOR, MINOR = (0, 4, 7), (0, 3, 7)
UNDER = {0: 5, 2: 3, 4: 4, 7: 3}
C, D = 60, 62


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


def count(sec):
    return int(round(sec * FINE))


def slide(start, end, sec, bend=1.0):
    return start * (end / start) ** (np.linspace(0, 1, count(sec)) ** bend)


def steady(freq, sec, shake=0.0, speed=6.0):
    at = np.arange(count(sec)) / FINE
    return freq * 2 ** (shake * np.clip(at / 0.25, 0, 1) * np.sin(2 * np.pi * speed * at) / 12)


def turns(freq):
    return np.cumsum(freq) / FINE


def pulse(freq, duty=0.25):
    return np.where(turns(freq) % 1 < duty, 1.0, -1.0)


def steps(freq):
    ramp = np.abs(turns(freq) % 1 * 2 - 1) * 2 - 1
    return np.round(ramp * 7.5) / 7.5


def sine(freq):
    return np.sin(2 * np.pi * turns(freq))


def noise(freq, seed=1):
    place = np.floor(turns(freq)).astype(int)
    return np.random.default_rng(seed).uniform(-1, 1, place[-1] + 1)[place]


def shape(sound, fall, rise=0.002, hold=0.0):
    at = np.arange(len(sound)) / FINE
    body = np.minimum(at / rise, 1) * np.exp(-np.maximum(at - hold, 0) / fall)
    return sound * body * np.clip((len(sound) - np.arange(len(sound))) / count(0.006), 0, 1)


class Mix:
    def __init__(self, sec):
        self.body = np.zeros(count(sec))

    def add(self, at, sound, gain=1.0):
        start = count(at)
        sound = sound[: max(0, len(self.body) - start)]
        self.body[start : start + len(sound)] += sound * gain
        return self

    def echo(self, gap, gain, times=3):
        dry = self.body.copy()
        for n in range(1, times + 1):
            far = count(gap * n)
            if far < len(dry):
                self.body[far:] += dry[: len(dry) - far] * gain**n
        return self

    def done(self, peak):
        size = len(self.body) // OVER * OVER
        spectrum = np.fft.rfft(self.body[:size])
        freqs = np.fft.rfftfreq(size, 1 / FINE)
        spectrum *= np.clip((CEILING * 1.15 - freqs) / (CEILING * 0.15), 0, 1) * np.clip(freqs / 30, 0, 1)
        sound = np.fft.irfft(spectrum, size)[::OVER]
        sound = np.tanh(sound / np.abs(sound).max() * 1.4)
        tail = np.clip((len(sound) - np.arange(len(sound))) / (RATE * 0.02), 0, 1)
        return sound / np.abs(sound).max() * peak * tail


def kick(sec=0.16, top=170):
    return shape(sine(slide(top, 42, sec, 0.5)), sec / 3)


def snare(sec=0.13, seed=3):
    return shape(noise(steady(9000, sec), seed), sec / 3.2) * 0.8 + shape(steps(slide(240, 150, sec)), sec / 5) * 0.5


def hat(sec=0.04, seed=5):
    return shape(np.diff(noise(steady(30000, sec), seed), prepend=0), sec / 3)


def crash(sec, seed=7):
    return shape(noise(slide(26000, 7000, sec), seed), sec / 3.4)


def knock(freq, sec=0.07):
    return shape(steps(slide(freq * 1.5, freq, sec, 0.4)), sec / 3.5) + shape(noise(steady(5200, sec), 11), sec / 12) * 0.5


def bell(note, sec, bright=0.35):
    return shape(pulse(steady(pitch(note), sec), 0.5), sec / 4) + shape(pulse(steady(pitch(note + 12), sec), 0.25), sec / 7) * bright


def lead(note, sec, shake=0.12, duty=0.25):
    return shape(pulse(steady(pitch(note), sec, shake), duty), sec * 0.9, 0.004, sec * 0.35)


def bass(note, sec):
    return shape(steps(steady(pitch(note), sec)), sec * 0.8, 0.003, sec * 0.3)


def bar(mix, at, step, root, chord, high, size=16, drums=True, tune=()):
    ladder = [root + 12 * octave + tone for octave in range(5) for tone in chord]
    order = (0, 1, 2, 3, 2, 3, 4, 5, 3, 4, 5, 6, 4, 5, 6, 7)
    for n in range(size):
        here = at + n * step
        mix.add(here, shape(pulse(steady(pitch(ladder[order[n] + high]), step * 1.3), 0.25), step * 0.8), 0.2)
        if n % 2 == 0:
            mix.add(here, bass(root - 24 + (12 if n % 4 else 0), step * 1.7), 0.5)
        if not drums:
            continue
        if n % 4 == 0:
            mix.add(here, kick(), 0.6)
        if n % 8 == 4:
            mix.add(here, snare(), 0.3)
        if n % 4 == 2:
            mix.add(here, hat(), 0.22)
    for start, length, note in tune:
        mix.add(at + start * step, lead(note, length * step), 0.2)


def roll(mix, at, sec, step, start, end):
    hits = int(round(sec / step))
    for n in range(hits):
        mix.add(at + n * step, snare(0.08, 20 + n), start + (end - start) * n / hits)


def rise(mix, at, sec, gain):
    swell = np.linspace(0, 1, count(sec)) ** 2
    mix.add(at, noise(slide(1500, 24000, sec), 31) * swell, gain)
    mix.add(at, pulse(slide(pitch(D), pitch(D + 24), sec, 1.3), 0.125) * swell, gain * 0.6)


def spin_one():
    mix, step = Mix(ONE + 0.05), ONE / 64
    tune = ((0, 6, D + 16), (6, 6, D + 19), (12, 4, D + 21))
    bar(mix, 0, step, D, MAJOR, 0, tune=tune)
    bar(mix, 16 * step, step, D - 3, MINOR, 2, tune=((0, 6, D + 21), (6, 6, D + 19), (12, 4, D + 21)))
    bar(mix, 32 * step, step, D - 7, MAJOR, 4, tune=((0, 6, D + 21), (6, 6, D + 24), (12, 4, D + 26)))
    bar(mix, 48 * step, step, D - 5, MAJOR, 4, tune=((0, 4, D + 23), (4, 4, D + 24), (8, 4, D + 26), (12, 4, D + 28)))
    roll(mix, 56 * step, 8 * step, step / 2, 0.08, 0.34)
    rise(mix, 48 * step, 16 * step, 0.16)
    return mix.done(0.36)


def spin_ten():
    mix, step = Mix(TEN + LANDING + 0.05), TEN / 92
    bar(mix, 0, step, C, MAJOR, 0, tune=((0, 6, C + 16), (6, 6, C + 19), (12, 4, C + 21)))
    bar(mix, 16 * step, step, C - 3, MINOR, 2, tune=((0, 6, C + 21), (6, 6, C + 19), (12, 4, C + 24)))
    bar(mix, 32 * step, step, C - 7, MAJOR, 4, 8, tune=((0, 8, C + 21),))
    bar(mix, 40 * step, step, C - 5, MAJOR, 4, 8, tune=((0, 4, C + 23), (4, 4, C + 26)))
    rise(mix, 36 * step, 12 * step, 0.14)
    bar(mix, 48 * step, step, D, MAJOR, 3, tune=((0, 6, D + 28), (6, 6, D + 26), (12, 4, D + 28)))
    bar(mix, 64 * step, step, D - 7, MAJOR, 5, tune=((0, 6, D + 24), (6, 6, D + 26), (12, 4, D + 29)))
    bar(mix, 80 * step, step, D - 5, MAJOR, 5, 12, tune=((0, 4, D + 26), (4, 4, D + 28), (8, 4, D + 31)))
    roll(mix, 84 * step, 8 * step, step / 2, 0.06, 0.26)
    beat = LANDING / 24
    for n in range(24):
        mix.add(TEN + n * beat, bass(D - 29 + (12 if n % 2 else 0), beat * 0.9), 0.42)
        if n % 4 == 0:
            mix.add(TEN + n * beat, kick(), 0.5)
    roll(mix, TEN, LANDING, beat / 2, 0.06, 0.3)
    rise(mix, TEN + 0.4, LANDING - 0.4, 0.16)
    return mix.done(0.36)


def work():
    mix = Mix(1.83)
    for at, note, gain in ((0.0, 88, 0.12), (0.12, 91, 0.1)):
        mix.add(at, bell(note, 0.12), gain)
    for at, note, gain in ((0.36, 93, 0.5), (0.41, 98, 0.4), (0.47, 90, 0.25)):
        mix.add(at, bell(note, 0.22), gain)
    return churn(mix)


def ticket():
    mix = Mix(1.83)
    for n, at in enumerate((0.0, 0.07, 0.14, 0.21)):
        mix.add(at, shape(noise(slide(9000, 6000, 0.05), 21 + n), 0.018, 0.006), 0.3 - 0.04 * n)
    mix.add(0.3, shape(noise(slide(4000, 15000, 0.17), 27), 0.12, 0.03), 0.6)
    mix.add(0.3, shape(steps(slide(240, 620, 0.17)), 0.12, 0.02), 0.3)
    mix.add(0.46, knock(260, 0.06), 0.8)
    return churn(mix)


def churn(mix):
    mix.add(0.49, bell(D + 24, 0.3), 0.35).add(0.55, bell(D + 31, 0.35), 0.35)
    for n in range(12):
        at = 0.56 + n * 0.08
        mix.add(at, knock(300 + 24 * n, 0.06), 0.6)
        mix.add(at + 0.04, knock(520 + 30 * n, 0.035), 0.28)
    generator = np.random.default_rng(9)
    for at in np.sort(generator.uniform(0.6, 1.72, 30)):
        mix.add(at, knock(generator.uniform(700, 1500), 0.035), generator.uniform(0.08, 0.22))
    return mix.done(0.45)


def drop():
    mix = Mix(0.6)
    mix.add(0, shape(steps(slide(900, 380, 0.17)), 0.2), 0.3)
    for at, freq, gain in ((0.18, 330, 1.0), (0.30, 420, 0.55), (0.42, 500, 0.3)):
        mix.add(at, knock(freq, 0.11), gain)
    return mix.done(0.5)


def pod():
    mix = Mix(0.5)
    mix.add(0, shape(pulse(slide(180, 760, 0.27, 0.7), 0.5), 0.3), 0.4)
    mix.add(0.27, knock(260, 0.14), 0.9).add(0.27, kick(0.14, 130), 0.7)
    return mix.done(0.45)


def tick():
    return Mix(0.08).add(0, knock(440, 0.06)).done(0.3)


def spark():
    mix = Mix(0.9)
    mix.add(0, kick(0.2, 210), 0.8).add(0, crash(0.45, 41), 0.6)
    generator = np.random.default_rng(12)
    for at in generator.uniform(0.12, 0.8, 34):
        mix.add(at, shape(noise(steady(generator.uniform(6000, 22000), 0.03), int(at * 1e6)), 0.007), 0.5 * (1 - at))
    return mix.done(0.36)


def unseal():
    mix = Mix(1.1)
    mix.add(0, kick(0.42, 260), 1.0).add(0, crash(0.9, 43), 0.5)
    mix.add(0, shape(pulse(slide(220, 1760, 0.34, 0.8), 0.25), 0.4), 0.3)
    for n, note in enumerate((D, D + 4, D + 7, D + 12, D + 16, D + 19, D + 24)):
        mix.add(0.04 * n, bell(note + 12, 0.4), 0.2)
    return mix.done(0.55)


def beam():
    mix = Mix(0.9)
    mix.add(0, kick(0.3, 220), 0.8).add(0, crash(0.6, 47), 0.35)
    for shift, gain in ((0, 0.3), (7, 0.2)):
        mix.add(0, shape(pulse(slide(pitch(D + shift), pitch(D + 24 + shift), 0.46, 0.7), 0.25), 0.5), gain)
    return mix.done(0.45)


def land(kind):
    mix, note = Mix(0.6), D + 7
    if kind == "blank":
        return mix.add(0, kick(0.16, 150), 0.9).add(0, knock(150, 0.16), 0.8).done(0.36)
    level = GRADES.index(kind)
    mix.add(0, kick(0.12, 190), 0.7).add(0, knock(620, 0.06), 0.4).add(0, bell(note, 0.42), 0.6)
    for n, extra in enumerate((12, 19, 24)[:level]):
        mix.add(0.045 * (n + 1), bell(note + extra, 0.4), 0.34)
    return mix.done(0.38)


def fanfare(kind):
    if kind == "blank":
        mix = Mix(1.5)
        for at, sec, note in ((0, 0.2, D + 7), (0.22, 0.2, D + 6), (0.44, 0.2, D + 5)):
            mix.add(at, lead(note, sec, 0, 0.5), 0.5).add(at, bass(note - 24, sec), 0.4)
        fall = steady(pitch(D + 4), 0.75, 0.5, 5.5) * np.linspace(1, 0.89, count(0.75))
        mix.add(0.66, shape(pulse(fall, 0.5), 0.4, 0.004, 0.2), 0.5).add(0.66, shape(steps(fall / 4), 0.5), 0.4)
        return mix.done(0.27)
    level = GRADES.index(kind)
    length = (1.1, 1.7, 2.5, 3.6)[level]
    mix = Mix(length)
    mix.add(0, kick(0.36, 240), 0.8).add(0, crash(min(length, 0.8 + 0.5 * level), 53), 0.24 + 0.05 * level)
    call = (
        ((0, 0.12, 7), (0.13, 0.75, 12)),
        ((0, 0.11, 7), (0.12, 0.11, 12), (0.24, 0.11, 16), (0.36, 1.0, 19)),
        ((0, 0.1, 7), (0.11, 0.1, 12), (0.22, 0.1, 16), (0.33, 0.22, 19), (0.57, 0.12, 16), (0.7, 1.4, 24)),
        ((0, 0.1, 7), (0.11, 0.1, 7), (0.22, 0.1, 7), (0.33, 0.3, 12), (0.66, 0.1, 12), (0.77, 0.1, 14), (0.88, 0.1, 16), (0.99, 0.3, 19), (1.32, 0.14, 16), (1.48, 1.9, 24)),
    )[level]
    for at, sec, tone in call:
        note = D + 12 + tone
        mix.add(at, lead(note, sec, 0.2), 0.36).add(at, lead(note - UNDER[tone % 12], sec, 0.2, 0.125), 0.2)
    start, sec, _ = call[-1]
    for tone in (-24, -12):
        mix.add(start, bass(D + tone, sec), 0.4)
    for tone in MAJOR:
        mix.add(start, lead(D + tone, sec, 0.1, 0.5), 0.1)
    if level:
        mix.add(start, kick(0.3, 200), 0.6).add(start, crash(0.5 + 0.3 * level, 59), 0.2)
        shine = [D + 36 + 12 * (n // 3) + MAJOR[n % 3] for n in range(3 + 2 * level)]
        for n in range(6 * level):
            mix.add(start + 0.06 + n * 0.055, bell(shine[n % len(shine)], 0.16), 0.13 * (1 - n / (7 * level)))
    if level > 1:
        mix.echo(0.13, 0.28, 2)
    return mix.done(0.5 + 0.05 * level)


def sounds():
    made = {"work": work, "ticket": ticket, "drop": drop, "pod": pod, "tick": tick, "spark": spark, "open": unseal, "beam": beam, "spin_1": spin_one, "spin_10": spin_ten}
    for kind in ("blank", *GRADES):
        made["land_" + kind] = lambda kind=kind: land(kind)
        made["fanfare_" + kind] = lambda kind=kind: fanfare(kind)
    return made


def save(name, sound, folder):
    raw = Path(folder) / (name + ".wav")
    with wave.open(str(raw), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())
    made = OUT / (name + ".mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "80k", str(made)], check=True)
    return made


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total, plan = 0, sounds()
    picked = sys.argv[1:] or list(plan)
    with TemporaryDirectory() as folder:
        for name in picked:
            sound = plan[name]()
            made = save(name, sound, folder)
            total += made.stat().st_size
            loud = 20 * np.log10(np.sqrt(np.mean(sound**2)))
            print("%-18s %5.2fs peak %.2f rms %6.1fdB %6d bytes" % (name, len(sound) / RATE, np.abs(sound).max(), loud, made.stat().st_size))
    if not sys.argv[1:]:
        for old in OUT.glob("*.mp3"):
            if old.stem not in plan:
                old.unlink()
    print("total %d bytes" % total)


if __name__ == "__main__":
    main()
