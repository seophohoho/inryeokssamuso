import math

from PIL import Image

from iso import Iso, h2, vnoise
from palette import shift

TW, TH, COLS, WALL = 64, 128, 8, 96
BASE, BEAM, BOARD = 8, 85, 11
ROW_TONE = ("W2", "W3", "W2", "W2", "W3", "W2", "W3")
ROW_JOINT = (9, 25, 17, 3, 21, 12, 28)


class Wall:
    def __init__(self):
        self.c = Iso(TW, TH, 32, TH - 32)

    def plane(self, side, d, s0, s1, z0, z1, fn, sh=0):
        g = fn if isinstance(fn, str) else (lambda s, z: fn(s + s0, z + z0))
        if side == "NE":
            self.c.left(d, s0, s1, z0, z1, g, sh)
        else:
            self.c.right(d, s0, s1, z0, z1, g, sh - 1)

    def slab(self, side, d0, d1, s0, s1, z0, z1, top, front, end, sh=0):
        g = front if isinstance(front, str) else (lambda s, z: front(s + s0, z + z0))
        if side == "NE":
            self.c.box(s0, s1, d0, d1, z0, z1, top, g, end, sl=sh, sr=sh - 1, st=sh + 1)
        else:
            self.c.box(d0, d1, s0, s1, z0, z1, top, end, g, sl=sh, sr=sh - 1, st=sh + 1)


def boards(s, z):
    row, h = (z - BASE) // BOARD, (z - BASE) % BOARD
    base = ROW_TONE[row % 7]
    if h == 0:
        return "W1"
    if s % 32 == ROW_JOINT[row % 7]:
        return "W1"
    n = vnoise((s % 32) * 0.25, h * 1.1 + row * 13, 1.6, 50 + row, period=8) if 3 < s % 32 < 29 else 0.5
    if h == BOARD - 1:
        return shift(base, 1) if h2(s % 32 // 5, row, 4) < 0.55 else base
    if n > 0.8:
        return shift(base, 1)
    if n < 0.17:
        return shift(base, -1)
    return base


def dressing(w, side):
    w.plane(side, 0, 0, 32, 0, WALL, lambda s, z: boards(s, z) if BASE <= z < BEAM else "W1")
    w.plane(side, 0, 0, 32, BEAM - 3, BEAM, lambda s, z: shift(boards(s, z), -1))
    w.slab(side, 0, 2, 0, 32, 0, BASE, "W2", lambda s, z: "W0" if z == 0 else ("W2" if z == BASE - 1 else "W1"), "W1")

    def beam(s, z):
        if z == BEAM:
            return "W1"
        if z == WALL - 1:
            return "W4"
        return "W3" if h2((s % 32) // 6, z, 9) < 0.82 else "W2"

    w.slab(side, 0, 4, 0, 32, BEAM, WALL, "W4", beam, "W2")


def mutate(w, side, fn, d=0):
    w.plane(side, d, 0, 32, 0, WALL, fn)


def wood_a(side):
    w = Wall()
    dressing(w, side)
    return w


def wood_b(side):
    w = Wall()
    dressing(w, side)
    knots = ((8, 34, 2.4), (22, 58, 2.8), (15, 73, 1.9))

    def fn(s, z):
        for a, b, r in knots:
            d = math.hypot((s + 0.5 - a) * 0.75, z + 0.5 - b)
            if d < r:
                return "W0" if d < r * 0.4 else ("W1" if d > r - 0.9 else "W2")
        if 11 <= s < 23 and 41 <= z < 51:
            if s in (12, 21) and z in (43, 48):
                return "S2"
            return "W1" if z in (41, 50) or s in (11, 22) else ("W4" if z == 49 else "W3")
        return None

    mutate(w, side, fn)
    return w


def timber(tone="W1"):
    def fn(s, z):
        if s == 0:
            return shift(tone, 1)
        n = vnoise(s * 1.2, z * 0.14, 1.6, 23)
        if n > 0.74:
            return shift(tone, 1)
        return shift(tone, -1) if n < 0.2 else tone

    return fn


def post_at(w, side, s0, s1, d=5):
    fn = timber("W2")
    w.slab(side, 0, d, s0, s1, 0, WALL, "W4", lambda s, z: fn(s - s0, z), lambda s, z: fn(s + 3, z))
    w.slab(side, 0, d + 1, s0 - 1, s1 + 1, 0, 7, "W3", "W2", "W2")


def post(side):
    w = Wall()
    dressing(w, side)
    post_at(w, side, 11, 21)
    return w


def end(side):
    w = Wall()
    dressing(w, side)
    post_at(w, side, 22, 31)
    return w


def corner():
    w = Wall()
    for side in ("NW", "NE"):
        dressing(w, side)
    fn = timber("W2")
    w.c.box(0, 9, 0, 9, 0, WALL, "W4", fn, lambda s, z: fn(s + 2, z))
    w.c.box(0, 11, 0, 11, 0, 7, "W3", "W2", "W2")
    return w


def rail(side, kind):
    w = Wall()

    def panel(s, z):
        if z >= 15:
            return "W1"
        row = z // 5
        j = (s + row * 7) % 14
        if z % 5 == 0 or j == 0:
            return "!S0"
        return "S3" if h2((s + row * 7) // 14, row, 3) < 0.4 and z % 5 == 4 else "S2"

    def cap(s, z):
        return "W1" if z == 0 else ("W3" if z < 4 else "W4")

    def part(side, s0=0, s1=32):
        if side == "SW":
            w.c.box(s0, s1, 27, 32, 0, 18, None, panel, panel)
            w.c.box(s0, s1, 26, 32, 17, 22, "W4", cap, cap)
        else:
            w.c.box(27, 32, s0, s1, 0, 18, None, panel, panel)
            w.c.box(26, 32, s0, s1, 17, 22, "W4", cap, cap)

    def stud(a0, a1, b0, b1, h):
        fn = timber("W2")
        w.c.box(a0, a1, b0, b1, 0, h, "W4", fn, fn)

    if side == "CORNER":
        part("SW")
        part("SE")
        stud(24, 32, 24, 32, 29)
        return w
    part(side)
    if kind == "post":
        if side == "SW":
            stud(12, 20, 25, 32, 27)
        else:
            stud(25, 32, 12, 20, 27)
    return w


def footing(side):
    w = Wall()

    def fn(s, z):
        if z >= 9:
            return "W3" if z == 13 else ("W1" if z == 9 else "W2")
        j = (s + (z // 5) * 8) % 16
        if z % 5 == 4 or j == 0:
            return "S0"
        return "S2" if side == "SE" else "S1"

    if side == "SW":
        w.c.left(0, 0, 32, -14, 0, fn, 0)
    else:
        w.c.right(0, 0, 32, -14, 0, fn, -1)
    return w


def catalog():
    out = []
    for name, fn in (("wood_a", wood_a), ("wood_b", wood_b), ("post", post), ("end", end)):
        for side in ("NW", "NE"):
            out.append((name + "_" + side.lower(), side, fn(side)))
    out.append(("corner", "CORNER", corner()))
    for side in ("SW", "SE"):
        out.append(("rail_" + side.lower(), side, rail(side, "plain")))
        out.append(("rail_post_" + side.lower(), side, rail(side, "post")))
    out.append(("rail_corner", "FRONT", rail("CORNER", "post")))
    for side in ("SW", "SE"):
        out.append(("footing_" + side.lower(), side, footing(side)))
    return out


def build():
    cat = [(name, side, w.c.image()) for name, side, w in catalog()]
    rows = -(-len(cat) // COLS)
    sheet = Image.new("RGBA", (TW * COLS, TH * rows), (0, 0, 0, 0))
    meta = []
    for i, (name, side, img) in enumerate(cat):
        sheet.paste(img, (i % COLS * TW, i // COLS * TH))
        meta.append({"id": i, "name": name, "side": side, "file": "out/walls/%s.png" % name})
    return sheet, meta, [img for _, _, img in cat]
