from pathlib import Path

from PIL import Image

from palette import PALETTE

OUT = Path(__file__).resolve().parent.parent / "out" / "window"

RIM = ("W1", "W5", "W6", "W3")
WIDE = {"panel": 24, "tab": 24, "card": 12, "slot": 12, "stage": 40, "tip": 16, "bubble": 16}

COIN = [
    "..ooooo..",
    ".oHHaabo.",
    "oHaaaabbo",
    "oHaoooabo",
    "oaaoabobo",
    "oaaooobbo",
    "oaaobbbco",
    ".oabbbco.",
    "..ooooo..",
]
COIN_KEY = {"o": "W2", "H": "F4", "a": "F3", "b": "G3", "c": "G2"}

COLORS = {**PALETTE, "EDGE": (20, 20, 20)}

CLOCK = [
    "..rrrrr..",
    ".rwwwwwr.",
    "rwwwowwwr",
    "rwwwowwwr",
    "rwwwooowr",
    "rwwwwwwwr",
    "rwwwwwwsr",
    ".rwwwwsr.",
    "..rrrrr..",
]
CLOCK_KEY = {"r": "EDGE", "o": "W1", "w": "F4", "s": "P2"}

TAIL = [
    "offfffo",
    ".offfo.",
    "..ofo..",
    "...o...",
]
TAIL_KEY = {"o": "W1", "f": "F4"}


def picture(w, h, tone):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            name = tone(x, y)
            if name:
                img.putpixel((x, y), COLORS[name] + (255,))
    return img


def save(name, img):
    img.save(OUT / (name + ".png"))


def depths(size, x, y):
    return min(x, size - 1 - x), min(y, size - 1 - y)


def ringed(size, rim, fill, cut):
    def tone(x, y):
        across, down = depths(size, x, y)
        if across + down < cut:
            return None
        d = min(across, down, across + down - cut)
        return rim[d] if d < len(rim) else fill
    return picture(size, size, tone)


def tab(name, fill, open_below):
    size = WIDE["tab"]

    def tone(x, y):
        across = min(x, size - 1 - x)
        if across + y < 2:
            return None
        d = min(across, y, across + y - 2)
        if d < len(RIM):
            return RIM[d]
        return fill
    img = picture(size, size, tone)
    if open_below:
        for x in (0, 1, 2, 3, size - 4, size - 3, size - 2, size - 1):
            d = min(x, size - 1 - x)
            for k in range(len(RIM)):
                if d >= len(RIM) - 1 - k:
                    img.putpixel((x, size - len(RIM) + k), PALETTE[RIM[k] if d < len(RIM) else fill] + (255,))
    save(name, img)


def stage():
    size, floor = WIDE["stage"], 12

    def tone(x, y):
        d = min(depths(size, x, y))
        if d < 1:
            return "W3"
        up = size - 1 - y
        if up > floor:
            return "L1" if d > 1 else "B2"
        return "W3" if up == floor else "W6" if up == floor - 1 else "W5"
    save("stage", picture(size, size, tone))


def stamp(name, rows, key):
    save(name, picture(len(rows[0]), len(rows), lambda x, y: key.get(rows[y][x])))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    save("panel", ringed(WIDE["panel"], RIM, "P3", 2))
    tab("tab", "P2", False)
    tab("tab_hover", "P3", False)
    tab("tab_on", "P3", True)
    for name, rim, fill in (("card", "W5", "F4"), ("card_hover", "R2", "F4"), ("card_old", "P1", "P2"), ("card_old_hover", "R2", "P2")):
        save(name, ringed(WIDE["card"], (rim,), fill, 1))
    for name, rim, fill in (("slot", ("W5",), "P2"), ("slot_hover", ("W3",), "F4"), ("slot_on", ("R2", "R2"), "F4"), ("slot_empty", ("P2",), "P3")):
        save(name, ringed(WIDE["slot"], rim, fill, 0))
    save("off", ringed(16, ("P1",), "P2", 1))
    stage()
    save("tip", ringed(WIDE["tip"], ("W1", "W5"), "F4", 1))
    save("bubble", ringed(WIDE["bubble"], ("W1",), "F4", 3))
    stamp("bubble_tail", TAIL, TAIL_KEY)
    stamp("coin", COIN, COIN_KEY)
    stamp("clock", CLOCK, CLOCK_KEY)


if __name__ == "__main__":
    build()
