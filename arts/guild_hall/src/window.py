import math
from pathlib import Path

from PIL import Image

from iso import h2, vnoise
from palette import PALETTE, shift

OUT = Path(__file__).resolve().parent.parent / "out" / "ui"

COLORS = {**PALETTE, "EDGE": (20, 20, 20), "MILK": (252, 247, 238)}

MID = 64
SIDE, HANG, POST = 20, 6, 14
BEAM, TOP = 28, 30
RAIL, FOOT = 12, 8
TORN = 10
SHEET = 60

ICONS = {
    "close": ("W1", ["#.....#", "##...##", ".##.##.", "..###..", ".##.##.", "##...##", "#.....#"]),
    "back": ("W1", ["...#...", "..##...", ".######", "#######", ".######", "..##...", "...#..."]),
    "next": ("W1", ["...#...", "...##..", "######.", "#######", "######.", "...##..", "...#..."]),
    "up": ("W1", ["...#...", "..###..", ".#####.", "#######", "..###..", "..###..", "..###.."]),
    "down": ("W1", ["..###..", "..###..", "..###..", "#######", ".#####.", "..###..", "...#..."]),
    "plus": ("L3", ["..##..", "..##..", "######", "######", "..##..", "..##.."]),
    "more": ("W2", ["..##..", "..##..", "######", "######", "..##..", "..##.."]),
    "less": ("W2", ["......", "......", "######", "######", "......", "......"]),
    "tick": ("A2", [".....##", ".....##", "....##.", "#...##.", "##.##..", ".####..", "..##..."]),
    "drop": ("W3", ["#####", ".###.", "..#.."]),
    "erase": ("W3", ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"]),
    "search": ("W3", [".###...", "#...#..", "#...#..", "#...#..", ".####..", "....##.", ".....##"]),
    "team": ("A2", ["..##....##..", ".####..####.", ".####..####.", "..##....##..", "............", ".####..####.", "############", "############"]),
    "seat_full": ("W3", ["..###..", "..###..", "..###..", ".......", ".#####.", "#######", "#######"]),
    "seat_empty": ("E1", ["..###..", "..#.#..", "..###..", ".......", ".#####.", "#.....#", "#######"]),
    "github": ("OUT", [
        "....#####....",
        "..#########..",
        ".###########.",
        ".##.#####.##.",
        "###..###..###",
        "##.........##",
        "##.........##",
        "##.........##",
        "###.......###",
        ".###.....###.",
        ".##.#...####.",
        "..##....###..",
        "....#...#....",
    ]),
}

NAIL = ["..ooo..", ".oaabo.", "oaHabbo", "oaabbco", "obbbcco", ".obcco.", "..ooo.."]
NAIL_KEY = {"o": "OUT", "a": "G3", "H": "F3", "b": "G3", "c": "G2"}

MIRROR = (124, 152)
DUMMY = {
    "wood": {"K0": "W5", "K1": "T5", "K2": "P2", "K3": "O1", "K4": "P3", "OUT": "W3"},
    "cloth": {"K0": "P1", "K1": "T5", "K2": "E1", "K3": "E2", "K4": "E3", "OUT": "W3"},
}

CHECK = [
    ".......##",
    "......###",
    "#....###.",
    "##..###..",
    "######...",
    ".####....",
    "..##.....",
]


class Sheet:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.dots = {}

    def put(self, x, y, name):
        if 0 <= x < self.w and 0 <= y < self.h:
            if name is None:
                self.dots.pop((x, y), None)
            else:
                self.dots[x, y] = name

    def stamp(self, x0, y0, rows, key):
        for y, row in enumerate(rows):
            for x, mark in enumerate(row):
                if mark in key:
                    self.put(x0 + x, y0 + y, key[mark])

    def save(self, name):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for spot, color in self.dots.items():
            img.putpixel(spot, COLORS[color] + (255,))
        img.save(OUT / (name + ".png"))


def grain(along, across, seed):
    long = vnoise((along % MID) / 8, across * 0.9, 1, seed, MID // 8)
    fine = vnoise((along % MID) / 4, across * 1.7, 1, seed + 9, MID // 4)
    n = long * 0.7 + fine * 0.3
    return -1 if n > 0.64 else 1 if n < 0.3 else 0


def timber(along, across, thick, base, seed):
    if across in (0, thick - 1):
        return "OUT"
    if across == 1:
        return shift(base, 2)
    if across == 2:
        return shift(base, 1)
    if across >= thick - 3:
        return shift(base, -1)
    return shift(base, grain(along, across, seed))


def iron(sheet, x0, y0, w, h):
    for y in range(h):
        for x in range(w):
            edge = x in (0, w - 1) or y in (0, h - 1)
            name = "OUT" if edge else "S3" if y == 1 or x == 1 else "S1" if y == h - 2 or x == w - 2 else "S2"
            sheet.put(x0 + x, y0 + y, name)


def rivet(sheet, x, y):
    sheet.put(x, y, "S4")
    sheet.put(x + 1, y, "S3")
    sheet.put(x, y + 1, "S3")
    sheet.put(x + 1, y + 1, "S0")


def frame():
    w = SIDE * 2 + MID
    h = TOP + MID + RAIL + FOOT
    sheet = Sheet(w, h)
    rail = TOP + MID
    for y in range(BEAM, h):
        for k in range(POST):
            sheet.put(HANG + k, y, timber(y - TOP, k, POST, "W3", 3))
            sheet.put(w - HANG - POST + k, y, timber(y - TOP + 29, k, POST, "W3", 4))
    for x in range(SIDE - 1, w - SIDE + 1):
        for k in range(RAIL):
            sheet.put(x, rail + k, timber(x - SIDE, k, RAIL, "W3", 5))
        for k in range(BEAM, TOP):
            sheet.put(x, k, "OUT")
    for x0 in (HANG, w - HANG - POST):
        for k in range(1, POST - 1):
            sheet.put(x0 + k, BEAM, "W0")
            sheet.put(x0 + k, BEAM + 1, "W1")
            sheet.put(x0 + k, h - 3, "W2")
            sheet.put(x0 + k, h - 2, "W1")
            sheet.put(x0 + k, h - 1, "OUT")
        for x, y in ((x0, h - 1), (x0 + POST - 1, h - 1)):
            sheet.put(x, y, None)
    for x in range(w):
        for k in range(BEAM):
            name = timber(x - SIDE, k, BEAM, "W4", 7)
            end = min(x, w - 1 - x)
            if end == 0:
                name = "OUT"
            elif end < 4 and 0 < k < BEAM - 1:
                name = "W5" if end == 1 or (k * 2 + end) % 7 == 0 else "W3"
            elif end == 4 and 0 < k < BEAM - 1:
                name = "W2"
            sheet.put(x, k, name)
    for x, y in ((0, 0), (w - 1, 0), (0, BEAM - 1), (w - 1, BEAM - 1)):
        sheet.put(x, y, None)
        sheet.put(min(max(x, 1), w - 2), min(max(y, 1), BEAM - 2), "OUT")
    for x0 in (HANG + 3, w - HANG - 3 - 8):
        iron(sheet, x0, 0, 8, BEAM)
        rivet(sheet, x0 + 3, 5)
        rivet(sheet, x0 + 3, BEAM - 7)
    for x0 in (HANG + 1, w - HANG - POST + 1):
        iron(sheet, x0, rail + 1, POST - 2, RAIL - 2)
        rivet(sheet, x0 + 5, rail + 5)
    sheet.save("frame")


def planks():
    wide, tall = 128, 72
    sheet = Sheet(wide, tall)
    for y in range(tall):
        board, k = divmod(y, 24)
        for x in range(wide):
            seam = (x + 47 * board + 20) % wide
            n = vnoise(x / 8, y * 0.8, 1, 20 + board, 16)
            name = "W2" if n > 0.86 else "W0" if n < 0.1 else "W1"
            if k == 0 or seam == 0:
                name = "W0"
            elif k == 1 or seam == 1:
                name = "W2"
            if seam in (4, wide - 4) and k in (6, 17):
                name = "OUT"
            sheet.put(x, y, name)
    sheet.save("planks")


def paper(name, fade, seed):
    size = TORN * 2 + SHEET
    last = size - 3

    def bite(t, side):
        n = vnoise((t - TORN) % SHEET / 5, side * 3.1, 1, seed + side, SHEET // 5)
        return 2 if n > 0.78 else 1 if n > 0.42 else 0

    def inside(x, y):
        left, right = bite(y, 0), last - bite(y, 1)
        top, bottom = bite(x, 2), last - bite(x, 3)
        if not (left <= x <= right and top <= y <= bottom):
            return False
        corner = min(x, last - x) + min(y, last - y)
        return corner >= 3

    sheet = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            if inside(x - 2, y - 2) or inside(x - 1, y - 1):
                sheet.put(x, y, "OUT")
    for y in range(size):
        for x in range(size):
            if not inside(x, y):
                continue
            near = [inside(x + i, y + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            wide = [inside(x + i, y + j) for i, j in ((2, 0), (-2, 0), (0, 2), (0, -2))]
            if not all(near):
                tone = "P1"
            elif not all(wide):
                tone = "P2"
            else:
                n = h2(x, y, seed)
                tone = "P2" if n > 0.988 else "P3"
            sheet.put(x, y, shift(tone, -fade))
    sheet.save(name)


def slab(name, rim, light, base, shade, pressed=False):
    size = 16
    sheet = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            across, down = min(x, size - 1 - x), min(y, size - 1 - y)
            if across + down == 0:
                continue
            if min(across, down) == 0 or across + down == 2:
                tone = rim
            elif pressed:
                tone = shade if y <= 2 else base
            else:
                tone = light if y == 1 else shade if y >= size - 3 else base
            sheet.put(x, y, tone)
    sheet.save(name)


def field(name, edge, shade, fill):
    size = 12
    sheet = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            if x in (0, size - 1) and y in (0, size - 1):
                continue
            rim = x in (0, size - 1) or y in (0, size - 1)
            sheet.put(x, y, edge if rim else shade if y == 1 or x == 1 else fill)
    sheet.save(name)


def seal():
    size = 25
    mid = size // 2
    sheet = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            dx, dy = x - mid, y - mid
            far = (dx * dx + dy * dy) ** 0.5
            rim = 11 + math.cos(math.atan2(dy, dx) * 12)
            if far > rim:
                continue
            if far > rim - 1.1:
                tone = "A1"
            elif far > 8.3:
                tone = "A3" if dx + dy < -5 else "A1" if dx + dy > 6 else "A2"
            else:
                tone = "A2"
            sheet.put(x, y, tone)
    sheet.stamp(mid - 4, mid - 3, CHECK, {"#": "L3"})
    sheet.save("seal")


def mirror():
    w, h = MIRROR
    sheet = Sheet(w, h)

    def depth(x, y):
        side = min(x, w - 1 - x)
        bow = 26
        if y < bow:
            far = math.hypot((bow - y) * 1.0, max(0, bow - side))
            return min(side, bow - far) if side < bow else min(side, y)
        return min(side, h - 1 - y)

    for y in range(h):
        for x in range(w):
            d = depth(x, y)
            if d < 0:
                continue
            if d < 1 or 6 <= d < 7 or 8 <= d < 9:
                name = "OUT"
            elif d < 2:
                name = "W6" if x + y < w else "W3"
            elif d < 5:
                name = shift("W4", grain(x if y < 8 or y > h - 9 else y, int(d), 71))
            elif d < 6:
                name = "W2"
            elif d < 8:
                name = "G3" if x + y < w + 20 else "G2"
            else:
                band = (x + y * 2) % 150
                name = "S3" if 22 <= band < 40 or 46 <= band < 50 else "S2"
                if d < 11 and (y < 40 or x < 12):
                    name = "S1"
            sheet.put(x, y, name)
    sheet.save("mirror")


def cubby(name, rim, fill):
    size = 16
    sheet = Sheet(size, size)
    for y in range(size):
        for x in range(size):
            d = min(x, y, size - 1 - x, size - 1 - y)
            tone = "OUT" if d == 0 else rim if d == 1 else "OUT" if d == 2 and (x == 2 or y == 2) else fill
            sheet.put(x, y, tone)
    sheet.save(name)


def mannequin(name, stuff):
    skin = Image.open(OUT.parent / "characters" / (name + ".png")).convert("RGBA")
    tone = {PALETTE[k]: v for k, v in DUMMY[stuff].items()}
    sheet = Sheet(48, 64)
    for y in range(64):
        for x in range(48):
            *color, alpha = skin.getpixel((x, y))
            if alpha:
                sheet.put(x, y, tone[tuple(color)])
    sheet.save("%s_%s" % (stuff, name))


def icons():
    for name, (color, rows) in ICONS.items():
        sheet = Sheet(len(rows[0]), len(rows))
        sheet.stamp(0, 0, rows, {"#": color})
        sheet.save(name)
    nail = Sheet(8, 9)
    for x, y in ((3, 7), (4, 7), (5, 7), (6, 6), (6, 5), (5, 8), (4, 8), (6, 7), (7, 5), (7, 6)):
        nail.put(x, y, "P1")
    nail.stamp(0, 0, NAIL, NAIL_KEY)
    nail.save("nail")
    thumb = Sheet(6, 12)
    for y in range(12):
        for x in range(6):
            rim = x in (0, 5) or y in (0, 11)
            thumb.put(x, y, "W5" if rim else "P3" if x == 1 or y == 1 else "O1" if x < 4 else "T5")
    thumb.save("thumb")


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    frame()
    planks()
    paper("paper", 0, 31)
    paper("paper_b", 0, 47)
    paper("paper_old", 1, 59)
    slab("wood", "W3", "P3", "O1", "T5")
    slab("wood_hover", "W3", "E3", "P3", "P2")
    slab("wood_down", "W3", "O1", "P2", "T5", pressed=True)
    slab("main", "A1", "A3", "A2", "A1")
    slab("main_hover", "A1", "C2", "A3", "A2")
    slab("main_down", "A1", "A2", "A2", "A1", pressed=True)
    slab("red", "R0", "R3", "R2", "R1")
    slab("red_hover", "R0", "R4", "R3", "R2")
    slab("red_down", "R0", "R2", "R2", "R1", pressed=True)
    field("field", "W5", "E2", "MILK")
    field("field_focus", "A2", "C2", "MILK")
    field("field_wrong", "F1", "F1", "MILK")
    field("tag", "E1", "E2", "E2")
    seal()
    mirror()
    cubby("cubby", "W3", "W1")
    cubby("cubby_hover", "W5", "W1")
    cubby("cubby_on", "G3", "W2")
    for name in ("base", "base_female"):
        for stuff in DUMMY:
            mannequin(name, stuff)
    icons()


if __name__ == "__main__":
    build()
