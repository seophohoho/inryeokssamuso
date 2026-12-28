from tempfile import TemporaryDirectory

import numpy as np
from engine import LEAD, loudness
from gacha import RATE, save

SPAN, TAIL = 16.0, 0.1
SIZE = int(SPAN * RATE)
LOUD = -30
SINGERS = (
    {"tone": 4350, "beats": 4, "gap": 0.033, "beat": 0.019, "rest": 0.52, "calls": (5, 9), "pause": (1.2, 2.6), "gain": 1, "far": 0.25},
    {"tone": 4720, "beats": 3, "gap": 0.036, "beat": 0.021, "rest": 0.41, "calls": (6, 12), "pause": (1.6, 3.4), "gain": 0.5, "far": 0.5},
    {"tone": 3980, "beats": 5, "gap": 0.030, "beat": 0.017, "rest": 0.66, "calls": (4, 7), "pause": (2.2, 4.0), "gain": 0.34, "far": 0.7},
)
BELL = {"tone": 4120, "rate": 27, "gain": 0.16}
CROWD = 14
ECHO = 0.22


def pulse(tone, sec, rng):
    at = np.arange(int(sec * RATE)) / RATE
    bend = tone * (1.02 - 0.05 * at / sec)
    turn = 2 * np.pi * np.cumsum(bend) / RATE + rng.uniform(0, 2 * np.pi)
    body = np.sin(turn) + 0.09 * np.sin(2 * turn) + 0.03 * np.sin(3 * turn)
    return body * np.sin(np.pi * np.clip(at / sec, 0, 1)) ** 1.3


def put(track, begin, sound):
    spots = (int(begin * RATE) + np.arange(len(sound))) % SIZE
    np.add.at(track, spots, sound)


def sing(singer, rng):
    track, at = np.zeros(SIZE), rng.uniform(0, 1.5)
    while True:
        calls = rng.integers(*singer["calls"])
        if at + calls * singer["rest"] > SPAN - 0.4:
            return track
        for call in range(calls):
            swell = min(1, 0.55 + call * 0.2) * rng.uniform(0.88, 1)
            for beat in range(singer["beats"]):
                rise = 0.6 + 0.4 * (beat + 1) / singer["beats"]
                put(track, at + beat * singer["gap"], pulse(singer["tone"] * rng.uniform(0.996, 1.004), singer["beat"], rng) * swell * rise)
            at += singer["rest"] * rng.uniform(0.96, 1.05)
        at += rng.uniform(*singer["pause"])


def bell(rng):
    at = np.arange(SIZE) / RATE
    turns = round(BELL["tone"] * SPAN)
    flutter = 0.5 - 0.5 * np.cos(2 * np.pi * round(BELL["rate"] * SPAN) * np.arange(SIZE) / SIZE)
    swell = np.clip(np.sin(2 * np.pi * (3 * at / SPAN + rng.random())), 0, 1) ** 1.5
    return np.sin(2 * np.pi * turns * np.arange(SIZE) / SIZE) * flutter**2 * swell


def crowd(rng):
    made = np.zeros(SIZE)
    for _ in range(CROWD):
        singer = {"tone": rng.uniform(3700, 5200), "beats": int(rng.integers(3, 6)), "gap": rng.uniform(0.03, 0.045), "beat": rng.uniform(0.016, 0.024),
                  "rest": rng.uniform(0.38, 0.8), "calls": (4, 12), "pause": (0.4, 2.0)}
        made += np.roll(sing(singer, rng), int(rng.integers(SIZE))) * rng.uniform(0.3, 1)
    return made / CROWD


def distant(sound, rng, length=0.45):
    at = np.arange(int(length * 2 * RATE)) / RATE
    tail = np.zeros(SIZE)
    tail[: len(at)] = rng.normal(size=len(at)) * np.exp(-at / length * 5)
    tail /= np.sqrt(np.sum(tail**2))
    return np.fft.irfft(np.fft.rfft(sound) * np.fft.rfft(tail), SIZE)


def crickets():
    rng = np.random.default_rng(9)
    made = BELL["gain"] * bell(rng) + distant(crowd(rng), rng, 0.8) * 1.3
    for singer in SINGERS:
        voice = sing(singer, rng) * singer["gain"]
        made += voice * (1 - singer["far"]) + distant(voice, rng) * singer["far"] * ECHO * 2
    made *= 10 ** ((LOUD - loudness(made)) / 20)
    return np.concatenate([made[-int(LEAD * RATE) :], made, made[: int(TAIL * RATE)]])


def main():
    sound = crickets()
    with TemporaryDirectory() as folder:
        made = save("crickets", sound, folder)
    print("%s peak %.2f %d bytes" % (made.name, np.abs(sound).max(), made.stat().st_size))


if __name__ == "__main__":
    main()
