from tempfile import TemporaryDirectory

import numpy as np
from gacha import OVER, RATE, count, save, sine

LOW, HIGH = 450, 900
LONG = 0.08
PEAK = 0.24


def click():
    at = np.linspace(0, 1, count(LONG))
    bend = np.clip((at - 0.35) / 0.65, 0, 1) ** 1.3
    body = np.minimum(at * LONG / 0.003, 1) * np.clip((1 - at) / 0.45, 0, 1) ** 2
    sound = (sine(LOW * (HIGH / LOW) ** bend) * body)[::OVER]
    return np.pad(sound / np.abs(sound).max() * PEAK, (0, int(RATE * 0.03)))


def main():
    with TemporaryDirectory() as folder:
        made = save("ui_click", click(), folder)
    print("%s %d bytes" % (made.name, made.stat().st_size))


if __name__ == "__main__":
    main()
