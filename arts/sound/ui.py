import sys
from tempfile import TemporaryDirectory

import numpy as np
from gacha import RATE, Mix, bell, count, kick, knock, noise, save, shape, sine, slide, steady, steps


def snap(freq, sec, seed):
    body = shape(steps(slide(freq * 1.6, freq, sec, 0.4)), sec / 5, 0.0005)
    grit = shape(noise(steady(16000, sec), seed), sec / 14, 0.0003)
    return body + grit * 0.7


def ring(freqs, falls, sec):
    return sum(shape(sine(steady(freq, sec)), fall, 0.0008) / (n + 1) for n, (freq, fall) in enumerate(zip(freqs, falls)))


def scrape(start, end, sec, seed):
    at = np.arange(count(sec)) / count(1)
    shake = 0.55 + 0.45 * np.sin(2 * np.pi * 42 * at)
    swell = np.sin(np.pi * np.linspace(0, 1, count(sec))) ** 0.6
    return noise(slide(start, end, sec), seed) * shake * swell


def click():
    return Mix(0.12).add(0, snap(620, 0.034, 61)).add(0.055, snap(1150, 0.026, 62), 0.55).done(0.26)


def pick():
    return Mix(0.07).add(0, snap(1450, 0.032, 63)).done(0.17)


def voice():
    return Mix(0.06).add(0, shape(steps(slide(640, 580, 0.048)), 0.016, 0.002, 0.01)).done(0.12)


def board():
    mix = Mix(0.3)
    paper = noise(slide(5200, 12500, 0.11), 64) * np.sin(np.pi * np.linspace(0, 1, count(0.11))) ** 2
    return mix.add(0, paper, 0.4).add(0.1, knock(430, 0.07), 0.9).add(0.17, knock(560, 0.05), 0.4).done(0.3)


def desk():
    mix = Mix(0.95)
    mix.add(0, ring((2093, 4310, 6790, 9630), (0.2, 0.1, 0.05, 0.03), 0.9))
    return mix.add(0, snap(1800, 0.02, 65), 0.35).done(0.26)


def coin():
    mix = Mix(0.46)
    mix.add(0, bell(95, 0.12), 0.4).add(0.07, bell(90, 0.16), 0.45)
    return mix.add(0.2, knock(360, 0.07), 0.7).add(0.28, knock(270, 0.1), 0.8).done(0.3)


def cup():
    mix = Mix(0.4)
    mix.add(0, ring((2640, 4180, 6350), (0.055, 0.035, 0.02), 0.28))
    return mix.add(0.1, ring((2380, 3920, 5900), (0.075, 0.04, 0.02), 0.28), 0.6).add(0, snap(1300, 0.02, 66), 0.3).done(0.26)


def door():
    mix = Mix(0.58)
    swing = noise(slide(1400, 4200, 0.34), 67) * np.sin(np.pi * np.linspace(0, 1, count(0.34)) ** 0.7) ** 2
    mix.add(0, snap(420, 0.05, 68), 0.8).add(0.06, snap(700, 0.03, 69), 0.45)
    return mix.add(0.08, swing, 0.28).add(0.42, knock(190, 0.13), 0.7).add(0.42, kick(0.13, 120), 0.5).done(0.32)


def sit():
    mix = Mix(0.46)
    mix.add(0, scrape(1500, 850, 0.17, 70), 0.45)
    return mix.add(0.16, kick(0.13, 150), 0.9).add(0.16, knock(230, 0.09), 0.5).add(0.33, snap(980, 0.03, 71), 0.4).done(0.32)


def rise():
    mix = Mix(0.3)
    return mix.add(0, knock(280, 0.06), 0.5).add(0.04, scrape(850, 1700, 0.17, 72), 0.5).done(0.24)


SOUNDS = {"click": click, "pick": pick, "voice": voice, "board": board, "desk": desk, "coin": coin, "cup": cup, "door": door, "sit": sit, "rise": rise}


def main():
    total = 0
    with TemporaryDirectory() as folder:
        for name in sys.argv[1:] or SOUNDS:
            sound = SOUNDS[name]()
            made = save("ui_" + name, sound, folder)
            total += made.stat().st_size
            loud = 20 * np.log10(np.sqrt(np.mean(sound**2)))
            print("%-6s %5.2fs peak %.2f rms %6.1fdB %6d bytes" % (name, len(sound) / RATE, np.abs(sound).max(), loud, made.stat().st_size))
    print("total %d bytes" % total)


if __name__ == "__main__":
    main()
