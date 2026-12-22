from pathlib import Path

from PIL import Image

from window import COLORS

OUT = Path(__file__).resolve().parent.parent / "out" / "window"

LIT = ("W3", "E3", "P3", "T5")
DIM = ("W3", "T5", "O1", "T5")
HEAD, RUN = 24, 96
GRAIN = {4: ((6, 34), (71, 15)), 7: ((40, 22),), 11: ((12, 14), (66, 26)), 15: ((34, 30),), 19: ((2, 22), (58, 18)), 21: ((84, 9),)}
INSIDE, SHEET = "E3", "MILK"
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

TICKET = [
    ".oooooooooooo.",
    "oHHHHHHHHHHHbo",
    "oaaabaaaSaaabo",
    ".oaaaaaSssaao.",
    ".oaabaSssssao.",
    ".oaaaaasstaao.",
    "oaaabaasatabbo",
    "obbbbbbbbbbbbo",
    ".oooooooooooo.",
]
TICKET_KEY = {"o": "B0", "H": "Q1", "a": "U2", "b": "U1", "S": "F4", "s": "F3", "t": "G3"}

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
CLOCK_KEY = {"r": "EDGE", "o": "W1", "w": "L3", "s": "E1"}

TAIL = [
    "offfffo",
    ".offfo.",
    "..ofo..",
    "...o...",
]
TAIL_KEY = {"o": "W3", "f": "MILK"}

PLATE_HEAD = 14

PIN = [
    ".#####.",
    "#######",
    "##...##",
    "##...##",
    "#######",
    ".#####.",
    "..###..",
    "..###..",
    "...#...",
]
PIN_KEY = {"#": "L3"}

MARKER = [
    "..ooooo..",
    ".oHHaaao.",
    "oHHaaaabo",
    "oHawwwabo",
    "oaawwwabo",
    "oaaaaabbo",
    ".oaaaabo.",
    ".oaaabbo.",
    "..oaabo..",
    "..oabbo..",
    "...obo...",
    "....o....",
]
MARKER_KEY = {"o": "OUT", "H": "A3", "a": "A2", "b": "A1", "w": "L3"}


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


def framed(w, h, fill):
    def tone(x, y):
        across, down = min(x, w - 1 - x), min(y, h - 1 - y)
        if across + down < 2:
            return None
        d = min(across, down, across + down - 2)
        if d >= len(LIT):
            return fill(x, y)
        near = y < h // 2 if down < across else x < w // 2
        return (LIT if near else DIM)[d]
    return picture(w, h, tone)


def oak(x, y):
    return "O1" if any(0 <= (x - start) % RUN < long for start, long in GRAIN.get(y, ())) else "P3"


def window():
    w, h = RUN + 10, HEAD + 13
    img = framed(w, h, lambda x, y: INSIDE)
    for y in range(2, HEAD):
        for x in range(2, w - 2):
            name = "W5" if y == HEAD - 1 else "T5" if y == HEAD - 2 else oak(x - 5, y)
            img.putpixel((x, y), COLORS[name] + (255,))
    save("window", img)


def tab(name, fill, open_below):
    size = WIDE["tab"]

    def tone(x, y):
        across = min(x, size - 1 - x)
        if across + y < 2:
            return None
        sunk = y - (size - 4) if open_below else -1
        if sunk >= 0:
            d = max(across, sunk)
            return fill if d > 1 else "W3" if d == 0 else LIT[1] if sunk >= across or x < size // 2 else DIM[1]
        d = min(across, y, across + y - 2)
        if d > 1:
            return fill
        return "W3" if d == 0 else LIT[1] if y <= across or x < size // 2 else DIM[1]
    save(name, picture(size, size, tone))


def key():
    size = 12

    def tone(x, y):
        across, down = depths(size, x, y)
        if across + down == 0:
            return None
        if min(across, down) == 0:
            return "W3"
        return "E1" if y >= size - 3 else "L3" if y == 1 else "E3"
    save("key", picture(size, size, tone))


def callout():
    size = 16

    def tone(x, y):
        across, down = depths(size, x, y)
        if across + down == 0:
            return None
        if x < 3:
            return "A2"
        return "C1" if min(across, down) == 0 else "C2"
    save("callout", picture(size, size, tone))


def stage():
    size, floor = WIDE["stage"], 12

    def tone(x, y):
        d = min(depths(size, x, y))
        if d < 1:
            return "W3"
        up = size - 1 - y
        if up > floor:
            return "L2" if d > 1 else "L1"
        return "W5" if up == floor else "P3" if up == floor - 1 else "O1"
    save("stage", picture(size, size, tone))


def plate():
    w, h = 16, PLATE_HEAD + 9

    def tone(x, y):
        across, down = min(x, w - 1 - x), min(y, h - 1 - y)
        if across + down == 0:
            return None
        if min(across, down) == 0:
            return "A1"
        if y < PLATE_HEAD:
            return "A3" if y == 1 else "A1" if y == PLATE_HEAD - 1 else "A2"
        return "C2" if y == PLATE_HEAD else "E2" if y == h - 2 else "MILK"
    save("plate", picture(w, h, tone))


def stamp(name, rows, key):
    save(name, picture(len(rows[0]), len(rows), lambda x, y: key.get(rows[y][x])))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    window()
    save("panel", framed(WIDE["panel"], WIDE["panel"], lambda x, y: INSIDE))
    tab("tab", "P2", False)
    tab("tab_hover", "O1", False)
    tab("tab_on", "P3", True)
    for name, rim, fill in (("card", "T5", SHEET), ("card_hover", "A2", SHEET), ("card_old", "E1", "E2"), ("card_old_hover", "A2", "E2")):
        save(name, ringed(WIDE["card"], (rim,), fill, 1))
    for name, rim, fill in (("slot", ("T5",), SHEET), ("slot_hover", ("A2",), SHEET), ("slot_on", ("A2", "A2"), "C2"), ("slot_empty", ("E1",), INSIDE)):
        save(name, ringed(WIDE["slot"], rim, fill, 0))
    save("off", ringed(16, ("E1",), "E2", 1))
    save("wood_on", ringed(16, ("A2", "A2"), "C2", 1))
    key()
    callout()
    stage()
    save("tip", ringed(WIDE["tip"], ("W3", "O1"), SHEET, 1))
    save("bubble", ringed(WIDE["bubble"], ("W3",), "MILK", 3))
    stamp("bubble_tail", TAIL, TAIL_KEY)
    stamp("coin", COIN, COIN_KEY)
    stamp("gacha_ticket", TICKET, TICKET_KEY)
    stamp("clock", CLOCK, CLOCK_KEY)
    plate()
    stamp("pin", PIN, PIN_KEY)
    stamp("marker", MARKER, MARKER_KEY)


if __name__ == "__main__":
    build()
