from tempfile import TemporaryDirectory

import numpy as np
from gacha import RATE, save

LEAD, SPAN, TAIL = 0.25, 3.0, 0.1
FIRE, TWIN = 300, 301
AMPS = (1, 0.75, 0.5, 0.3, 0.16, 0.08, 0.04)
LOUD = -25


def sway(rng, at):
    return sum(rng.normal() * np.sin(2 * np.pi * (times * at + rng.random())) / times for times in range(1, 9)) * 0.167


def tone(cycles, at, drift):
    turn = 2 * np.pi * (cycles * at + drift)
    return sum(amp * np.sin((order + 1) * turn + order) for order, amp in enumerate(AMPS))


def breath(rng, size):
    freq = np.maximum(np.fft.rfftfreq(size, 1 / RATE), 1)
    made = np.fft.irfft(np.fft.rfft(rng.normal(size=size)) / np.sqrt((1 + (80 / freq) ** 4) * (1 + (freq / 320) ** 4)), size)
    return made / made.std()


def loudness(sound):
    freq = np.maximum(np.fft.rfftfreq(len(sound), 1 / RATE), 1) ** 2
    ear = 12194**2 * freq**2 / ((freq + 20.6**2) * np.sqrt((freq + 107.7**2) * (freq + 737.9**2)) * (freq + 12194**2)) * 10**0.1
    return 20 * np.log10(np.fft.irfft(np.fft.rfft(sound) * ear, len(sound)).std())


def engine():
    rng = np.random.default_rng(4)
    at = np.arange(int(SPAN * RATE)) / int(SPAN * RATE)
    drift = sway(rng, at)
    made = tone(FIRE, at, drift) + 0.7 * tone(TWIN, at, drift) + 0.3 * breath(rng, len(at))
    made *= 10 ** ((LOUD - loudness(made)) / 20)
    return np.concatenate([made[-int(LEAD * RATE) :], made, made[: int(TAIL * RATE)]])


def main():
    sound = engine()
    with TemporaryDirectory() as folder:
        made = save("engine", sound, folder)
    print("%s peak %.2f %d bytes" % (made.name, np.abs(sound).max(), made.stat().st_size))


if __name__ == "__main__":
    main()
