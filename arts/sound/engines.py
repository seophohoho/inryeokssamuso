from tempfile import TemporaryDirectory

import numpy as np
from gacha import RATE, save

LEAD, TAIL = 0.25, 0.1
SPANS = {"idle": 1.0, "run": 1.2}
LOUD = {"idle": -26, "run": -19}
ENGINES = {
    "car": (4, {"idle": 34, "run": 125}, ((130, 0.9, 1), (420, 0.6, 0.7), (1100, 0.7, 0.3)), 0.16, 1.8, 1),
    "sports": (8, {"idle": 52, "run": 265}, ((210, 0.8, 1), (640, 0.6, 0.9), (1700, 0.6, 0.5)), 0.2, 2.4, 2),
    "bike": (2, {"idle": 30, "run": 170}, ((170, 0.8, 1), (560, 0.5, 0.9), (1500, 0.6, 0.6)), 0.3, 2.8, 3),
}


def wobble(rng, at):
    return sum(rng.normal() * np.sin(2 * np.pi * (times * at + rng.random())) / times for times in range(1, 9)) * 0.02


def hiss(rng, size):
    freq = np.fft.rfftfreq(size, 1 / RATE) / 900
    made = np.fft.irfft(np.fft.rfft(rng.normal(size=size)) * freq / (1 + freq**2) ** 1.2, size)
    return made / made.std()


def weight(order, cylinders):
    if order % cylinders == 0:
        return 1.0
    return 0.42 if order % cylinders == cylinders // 2 else 0.2


def rumble(cylinders, fire, body, grit, drive, seed, gas, sec):
    rng = np.random.default_rng(seed)
    at = np.arange(int(round(sec * RATE))) / int(round(sec * RATE))
    cycles = round(sec * fire / cylinders)
    turn = 2 * np.pi * (cycles * at + wobble(rng, at))
    made = np.zeros(len(at))
    for order in range(1, 40 * cylinders):
        freq = order * cycles / sec
        if freq > 7000:
            break
        ring = sum(gain * np.exp(-0.5 * (np.log2(freq / tone) / wide) ** 2) for tone, wide, gain in body)
        dull = 1 + (freq / (350 + 2600 * gas**1.3)) ** 3
        made += weight(order, cylinders) * (order / cylinders) ** -0.55 * (ring + 0.05) / dull * np.sin(order * turn + rng.uniform(0, 2.2))
    beat = 0.25 + 0.75 * np.maximum(0, np.sin(cylinders * turn)) ** 2
    return np.tanh(drive * (made / np.abs(made).max() + grit * hiss(rng, len(at)) * beat * (0.2 + gas)))


def loudness(sound):
    freq = np.maximum(np.fft.rfftfreq(len(sound), 1 / RATE), 1) ** 2
    ear = 12194**2 * freq**2 / ((freq + 20.6**2) * np.sqrt((freq + 107.7**2) * (freq + 737.9**2)) * (freq + 12194**2)) * 10**0.1
    return 20 * np.log10(np.fft.irfft(np.fft.rfft(sound) * ear, len(sound)).std())


def loop(kind, gear):
    cylinders, fires, body, grit, drive, seed = ENGINES[kind]
    made = rumble(cylinders, fires[gear], body, grit, drive, seed, 0.12 if gear == "idle" else 1.0, SPANS[gear])
    made *= 10 ** ((LOUD[gear] - loudness(made)) / 20)
    return np.concatenate([made[-int(LEAD * RATE) :], made, made[: int(TAIL * RATE)]])


def main():
    with TemporaryDirectory() as folder:
        for kind in ENGINES:
            for gear in SPANS:
                sound = loop(kind, gear)
                made = save("engine_%s_%s" % (kind, gear), sound, folder)
                print("%s peak %.2f %d bytes" % (made.name, np.abs(sound).max(), made.stat().st_size))


if __name__ == "__main__":
    main()
