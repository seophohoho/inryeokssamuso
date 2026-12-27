from tempfile import TemporaryDirectory

import numpy as np
from engine import loudness
from gacha import RATE, save

SLOT = 0.4
TAKES = 4
BEATS = ((0.021, 0), (0.002, -0.5), (0, -2))
SOIL = ((40, -20), (97, -6), (125, -3.6), (160, -4.3), (205, -6.4), (430, -8.4), (555, -12.7), (910, -19.6), (1500, -27), (2500, -33), (4000, -38), (8000, -43), (16000, -55))
SPLIT = 900
SWING = 1.5
KNOCKS = ((0, 1), (0.0065, 0.5), (0.012, 0.45), (0.019, 0.2))
RUMBLE = 0.1
CLEAR = 5
LOUD = -34.3


def ground(size, rng):
    freqs = np.maximum(np.fft.rfftfreq(size, 1 / RATE), 1)
    marks, levels = zip(*SOIL)
    curve = 10 ** (np.interp(np.log(freqs), np.log(marks), levels) / 20)
    noise = np.fft.rfft(rng.normal(size=size)) * curve
    low = 1 / (1 + (freqs / SPLIT) ** 4)
    return np.fft.irfft(noise * low, size), np.fft.irfft(noise * (1 - low), size)


def press(at, rise, fall):
    return np.sin(np.pi / 2 * np.clip(at / rise, 0, 1)) ** 2 * np.exp(-np.maximum(at - rise, 0) / fall)


def later(sound, sec):
    gap = int(sec * RATE)
    return np.concatenate([np.zeros(gap), sound[: len(sound) - gap]])


def knock(at, clear, rng):
    body, dirt = ground(len(at), rng)
    return body * press(at, 0.0022, 0.0042) + clear * dirt * press(at, 0.0006, 0.0022)


def spray(at, rng):
    made = np.zeros(len(at))
    for start in rng.uniform(0.012, 0.07, 12):
        grain = ground(len(at), rng)[1] * press(at, 0.0005, rng.uniform(0.001, 0.003))
        made += later(grain, start) * rng.uniform(0.3, 1) * np.exp(-start / 0.03)
    return made


def step(lag, level, clear, rng):
    at = np.arange(int(SLOT * RATE)) / RATE
    made = clear * 0.35 * spray(at, rng) + RUMBLE * ground(len(at), rng)[0] * press(at, 0.004, 0.03)
    for start, gain in KNOCKS:
        hit = knock(at, clear, rng)
        made += later(hit / np.sqrt(np.sum(hit**2)), start * rng.uniform(0.8, 1.2)) * gain * rng.uniform(0.8, 1.2)
    made *= 10 ** ((level + rng.uniform(-SWING, SWING)) / 20) / np.abs(made).max()
    return later(made * np.clip((SLOT - at) / 0.05, 0, 1), lag)


def stride(sound, rng):
    slot, beat = int(SLOT * RATE), int(SLOT * RATE / 4)
    made = np.zeros(slot * 21)
    for n in range(20 * len(BEATS)):
        turn, foot = divmod(n, len(BEATS))
        take = foot * TAKES + rng.integers(TAKES)
        begin = turn * slot + foot * beat
        made[begin : begin + slot] += sound[take * slot : (take + 1) * slot]
    return made[slot : slot * 20]


def hoof(clear=CLEAR):
    rng = np.random.default_rng(12)
    sound = np.concatenate([step(lag, level, clear, rng) for lag, level in BEATS for _ in range(TAKES)])
    return sound * 10 ** ((LOUD - loudness(stride(sound, rng))) / 20)


def main():
    sound = hoof()
    with TemporaryDirectory() as folder:
        made = save("hoof", sound, folder)
    print("%s peak %.2f %d bytes" % (made.name, np.abs(sound).max(), made.stat().st_size))


if __name__ == "__main__":
    main()
