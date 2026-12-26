from tempfile import TemporaryDirectory

import numpy as np
from gacha import OVER, RATE, Mix, count, noise, save, shape, sine, slide, steady, steps


def snap(freq, sec, seed):
    body = shape(steps(slide(freq * 1.6, freq, sec, 0.4)), sec / 5, 0.0005)
    grit = shape(noise(steady(16000, sec), seed), sec / 14, 0.0003)
    return body + grit * 0.7


def click():
    return Mix(0.12).add(0, snap(620, 0.034, 61)).add(0.055, snap(1150, 0.026, 62), 0.55).done(0.26)


def hover():
    low, high, sec = 450, 900, 0.08
    at = np.linspace(0, 1, count(sec))
    bend = np.clip((at - 0.35) / 0.65, 0, 1) ** 1.3
    body = np.minimum(at * sec / 0.003, 1) * np.clip((1 - at) / 0.45, 0, 1) ** 2
    sound = (sine(low * (high / low) ** bend) * body)[::OVER]
    return np.pad(sound / np.abs(sound).max() * 0.08, (0, int(RATE * 0.03)))


def main():
    with TemporaryDirectory() as folder:
        for name, sound in ("ui_click", click()), ("ui_hover", hover()):
            made = save(name, sound, folder)
            print("%s %.2fs %.1fdB %d bytes" % (made.name, len(sound) / RATE, 20 * np.log10(np.sqrt(np.mean(sound**2))), made.stat().st_size))


if __name__ == "__main__":
    main()
