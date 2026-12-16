import math

from iso import Iso, h2, vnoise
from palette import shift

FLAME_S = [".a.", "aba", "bcb", ".d."]
FLAME_L = [
    "......a.......",
    ".....aa...a...",
    ".....aba..a...",
    "..a..abba.aa..",
    "..aa.abba.ab..",
    "..aba.bbbabb..",
    ".aabbabcbbbba.",
    ".abbbbbccbbba.",
    ".abbcbcccbcba.",
    "aabccccdccccba",
    "abbccdddddccba",
    ".abccdddddcbb.",
    ".abbccdddccba.",
    "..abbccccbba..",
]
FLAME_KEY = {"a": "F1", "b": "F2", "c": "F3", "d": "F4"}


class Prop:
    def __init__(self, c, r, h, facing=None, w=None):
        self.C, self.R, self.H = c, r, h
        self.W = w or 64 * max(c, r)
        self.facing = facing
        self.c = Iso(self.W, h, self.W // 2 - 32 * (c - r), h - 16 * (c + r))
        self.L = 32 * max(c, r) if facing else 32
        self.flames = []

    def box(self, l0, l1, d0, d1, z0, z1, top, front, side, sh=0):
        n = l1 - l0
        if self.facing == "c":
            L = self.L
            t = top if top is None or isinstance(top, str) else (lambda a, b: top(n - 1 - b, a))
            f = front if front is None or isinstance(front, str) else (lambda b, z: front(n - 1 - b, z))
            self.c.box(d0, d1, L - l1, L - l0, z0, z1, t, side, f, st=1 + sh, sl=sh, sr=sh - 1)
        else:
            self.c.box(l0, l1, d0, d1, z0, z1, top, front, side, st=1 + sh, sl=sh, sr=sh - 1)

    def front(self, d, l0, l1, z0, z1, fn, sh=0):
        n = l1 - l0
        if self.facing == "c":
            f = fn if isinstance(fn, str) else (lambda b, z: fn(n - 1 - b, z))
            self.c.right(d, self.L - l1, self.L - l0, z0, z1, f, sh - 1)
        else:
            self.c.left(d, l0, l1, z0, z1, fn, sh)

    def ab(self, l, d):
        return (d, self.L - l) if self.facing == "c" else (l, d)

    def lathe(self, l, d, z0, z1, w, fn, cap=None):
        a, b = self.ab(l, d)
        self.c.lathe(a, b, z0, z1, w, fn, cap)

    def at(self, l, d, z):
        x, y = self.c.point(*self.ab(l, d), z)
        return math.floor(x), math.floor(y)

    def flame(self, l, d, z):
        x, y = self.at(l, d, z)
        self.flames.append((x, y))

    def finish(self, gap=5, crease=-1, outer=False, joints=(), ink="OUT"):
        c = self.c
        c.crease(gap, crease)
        before = c.col[:]
        if outer:
            c.halo(ink)
        else:
            c.outline(ink)
        for y in range(c.h if joints else 0):
            for x in range(c.w):
                i = y * c.w + x
                if before[i] is None or c.col[i] == before[i]:
                    continue
                m, d = y + 0.5 - c.oy + c.zb[i], (x + 0.5 - c.ox) / 2
                for axis, at, lo, hi in joints:
                    v, o = (m + d, m - d) if axis == "a" else (m - d, m + d)
                    if abs(v - at) < 1.6 and lo < o < hi and c.zb[i] > 1:
                        c.col[i] = before[i]
        for x, y in self.flames:
            c.sprite(FLAME_S, FLAME_KEY, x - 1, y - 3, None)
        return self


def round_shade(ramp, lo, hi, spec=0):
    def fn(nx, z=0, w=0):
        t = math.cos(math.asin(max(-1, min(1, nx))) + 0.85)
        if nx > 0.88:
            t += 0.35
        k = lo + (hi - lo) * max(0.0, min(0.999, (t + 0.38) / 1.36)) ** 1.2
        i = int(round(k)) + (spec if -0.62 < nx < -0.38 else 0)
        return ramp[max(0, min(len(ramp) - 1, i))]

    return fn


WOOD = ["W0", "W1", "W2", "W3", "W4", "W5", "W6"]
IRON = ["S0", "S1", "S2", "S3", "S4"]
BRASS = ["W1", "W3", "G2", "G3", "F3"]
CLAY = ["R0", "R1", "R2", "R3", "R4"]
CLOTH = ["P1", "P2", "P3"]
BLUE = ["B0", "B1", "B2"]
GREEN = ["V0", "V1", "V2", "V3"]
wood_round = round_shade(WOOD, 1, 4.2)
dark_round = round_shade(WOOD, 0, 3.2)
iron_round = round_shade(IRON, 0, 3)
brass_round = round_shade(BRASS, 1, 3.2)
clay_round = round_shade(CLAY, 0, 3.3)
wax_round = round_shade(["P1", "P2", "P3"], 0, 2)


def grain(base, seed, vertical=False, plank=0, lively=1.0):
    def fn(l, z):
        p, q = (z, l) if vertical else (l, z)
        k = q // plank if plank else 0
        if plank and q % plank == 0:
            return shift(base, -1)
        n = vnoise(p * 0.2 + k * 17, q * 1.2 + k * 7, 1.6, seed + k)
        if n > 1 - 0.2 * lively:
            return shift(base, 1)
        if n < 0.18 * lively:
            return shift(base, -1)
        return base

    return fn


def edged(w, h, fn, hi=1, lo=-1):
    def g(l, z):
        c = fn if isinstance(fn, str) else fn(l, z)
        if z == h - 1:
            return shift(c, hi)
        if z == 0 or l == w - 1:
            return shift(c, lo)
        return c

    return g


def stone(base, seed, course=8, length=14, shiftby=5):
    def fn(l, z):
        row, h = z // course, z % course
        s = (l + row * shiftby + int(h2(row, 2, seed) * 5)) % length
        k = (l + row * shiftby + int(h2(row, 2, seed) * 5)) // length
        if h == 0 or s == 0:
            return shift(base, -2)
        t = h2(k, row, seed)
        c = shift(base, 1) if t > 0.78 else (shift(base, -1) if t < 0.3 else base)
        if h == course - 1 and s > 1:
            return shift(c, 1)
        return c

    return fn


def candle(p, l, d, z, h=6):
    p.lathe(l, d, z, z + 1, 4, brass_round, "G2")
    p.lathe(l, d, z + 1, z + 1 + h, 1.9, wax_round, "P3")
    p.flame(l, d, z + h + 2)


def paper(p, l, d, z, w, h, seed=1, lines=True):
    def top(x, y):
        if x in (0, w - 1) or y in (0, h - 1):
            return "!P2"
        if lines and y % 2 == 0 and 1 < x < w - 2 and h2(x // 3, y, seed) < 0.75:
            return "!P1"
        return "!P3"

    p.box(l, l + w, d, d + h, z, z + 1, top, "P1", "P1")


def open_book(p, l, d, z, w=14, h=10, cover="R1"):
    p.box(l - 1, l + w + 1, d - 1, d + h + 1, z, z + 1, "!" + cover, cover, cover)
    m = w // 2

    def page(x, y):
        if x == m:
            return "!P1"
        if y % 2 == 0 and 1 < x < w - 2 and abs(x - m) > 1 and h2(x // 3, y, 6) < 0.75:
            return "!P1"
        return "!P3" if y > 0 else "!P2"

    p.box(l, l + w, d, d + h, z + 1, z + 2, page, "P2", "P1")


def books(p, l, d, z, items):
    for w, h, t, col in items:
        p.box(l, l + w, d, d + h, z, z + t, "!" + shift(col, 1), (lambda c, n: lambda x, y: c if y in (0, n - 1) or x < 2 else "P2")(col, t), col)
        z += t


def mug(p, l, d, z, r=3.2, h=6, foam=False):
    p.lathe(l, d, z, z + h, r, lambda nx, q, w: shift(wood_round(nx), -1) if q in (z + 1, z + h - 2) else wood_round(nx), "P3" if foam else "W1")


def plate(p, l, d, z, food=None):
    p.lathe(l, d, z, z + 1, 6.5, lambda nx, q, w: "S2", lambda nx, ny, q: "S3" if math.hypot(nx, ny) > 0.7 else "S4")
    if food == "bread":
        p.lathe(l, d, z + 1, z + 4, lambda q: 4.4 - (q - z - 1) ** 2 * 0.4, wood_round, "W5")
    if food == "cheese":
        p.box(l - 3, l + 3, d - 2, d + 2, z + 1, z + 4, "G3", "G3", "G3")


def bottle(p, l, d, z, ramp, h=12, r=2.6):
    body = round_shade(ramp, 0, len(ramp) - 1, 0)
    p.lathe(l, d, z, z + h, lambda q: r if q < z + h * 0.58 else (r * 0.7 if q < z + h * 0.68 else 1.2), lambda nx, q, w: "W4" if q >= z + h - 1 else body(nx))
