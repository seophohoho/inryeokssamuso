import sys
from tempfile import TemporaryDirectory

import numpy as np
from gacha import CEILING, FINE, OVER, RATE, Mix, count, noise, save, shape, sine, slide, steady


def pop(low, high, sec, flat=0.35, hold=0.55):
    at = np.linspace(0, 1, count(sec))
    bend = np.clip((at - flat) / (1 - flat), 0, 1) ** 1.3
    body = np.minimum(at * sec / 0.003, 1) * np.clip((1 - at) / (1 - hold), 0, 1) ** 2
    return sine(low * (high / low) ** bend) * body


def ring(freq, fall, sec):
    return shape(sine(steady(freq, sec)), fall, 0.002) + shape(sine(steady(freq * 2.76, sec)), fall / 4, 0.002) * 0.16


def brush(start, end, sec, seed):
    return noise(slide(start, end, sec), seed) * np.sin(np.pi * np.linspace(0, 1, count(sec))) ** 2


def soften(mix, peak):
    size = len(mix.body) // OVER * OVER
    freqs = np.fft.rfftfreq(size, 1 / FINE)
    spectrum = np.fft.rfft(mix.body[:size]) * np.clip((CEILING * 1.15 - freqs) / (CEILING * 0.15), 0, 1)
    sound = np.fft.irfft(spectrum, size)[::OVER]
    tail = np.clip((len(sound) - np.arange(len(sound))) / (RATE * 0.008), 0, 1)
    return sound / np.abs(sound).max() * peak * tail


def click():
    return soften(Mix(0.11).add(0, pop(450, 900, 0.08)), 0.24)


def pick():
    return soften(Mix(0.08).add(0, pop(680, 1180, 0.052)), 0.15)


def voice():
    return soften(Mix(0.06).add(0, pop(560, 660, 0.042, 0.5, 0.35)), 0.1)


def board():
    mix = Mix(0.26).add(0, brush(4200, 9000, 0.12, 64), 0.12)
    return soften(mix.add(0.07, pop(330, 560, 0.09)).add(0.15, pop(480, 760, 0.06), 0.45), 0.24)


def desk():
    return soften(Mix(0.8).add(0, pop(520, 1040, 0.06), 0.5).add(0.03, ring(1568, 0.17, 0.75)), 0.22)


def coin():
    mix = Mix(0.44).add(0, ring(1319, 0.05, 0.2), 0.6).add(0.075, ring(1760, 0.08, 0.3), 0.7)
    return soften(mix.add(0.22, pop(360, 250, 0.09)).add(0.31, pop(420, 700, 0.07), 0.6), 0.25)


def cup():
    mix = Mix(0.36).add(0, ring(1865, 0.05, 0.25), 0.7).add(0.09, ring(2217, 0.06, 0.25), 0.5)
    return soften(mix.add(0, pop(480, 820, 0.06), 0.6), 0.22)


def door():
    mix = Mix(0.46).add(0, pop(300, 480, 0.09)).add(0.06, brush(1400, 3800, 0.28, 67), 0.14)
    return soften(mix.add(0.29, pop(240, 420, 0.12), 0.9), 0.26)


def sit():
    mix = Mix(0.42).add(0, pop(430, 240, 0.12, 0.15)).add(0.03, brush(1100, 700, 0.14, 70), 0.12)
    return soften(mix.add(0.29, pop(640, 1000, 0.05), 0.5), 0.26)


def rise():
    return soften(Mix(0.2).add(0, pop(270, 620, 0.13, 0.2)).add(0.02, brush(700, 1200, 0.12, 72), 0.1), 0.22)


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
