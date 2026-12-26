from tempfile import TemporaryDirectory

from gacha import Mix, noise, save, shape, slide, steady, steps


def snap(freq, sec, seed):
    body = shape(steps(slide(freq * 1.6, freq, sec, 0.4)), sec / 5, 0.0005)
    grit = shape(noise(steady(16000, sec), seed), sec / 14, 0.0003)
    return body + grit * 0.7


def click():
    return Mix(0.12).add(0, snap(620, 0.034, 61)).add(0.055, snap(1150, 0.026, 62), 0.55).done(0.26)


def main():
    with TemporaryDirectory() as folder:
        made = save("ui_click", click(), folder)
    print("%s %d bytes" % (made.name, made.stat().st_size))


if __name__ == "__main__":
    main()
