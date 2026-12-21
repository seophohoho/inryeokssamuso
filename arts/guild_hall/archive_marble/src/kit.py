import math

from iso import Iso, h2, vnoise
from palette import shift

FLAME_S = ["..a..", ".aba.", ".bcb.", ".bdb.", "..b.."]
FLAME_M = ["...a...", "...aa..", "..aba..", "..abba.", ".abcba.", ".bcdcb.", ".bcddb.", "..bcb.."]
FLAME_KEY = {"a": "R3", "b": "F1", "c": "G3", "d": "M6"}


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

    def top(self, l0, l1, d0, d1, z, fn, sh=1):
        n = l1 - l0
        if self.facing == "c":
            f = fn if isinstance(fn, str) else (lambda a, b: fn(n - 1 - b, a))
            self.c.top(d0, d1, self.L - l1, self.L - l0, z, f, sh)
        else:
            self.c.top(l0, l1, d0, d1, z, fn, sh)

    def ab(self, l, d):
        return (d, self.L - l) if self.facing == "c" else (l, d)

    def lathe(self, l, d, z0, z1, w, fn, cap=None):
        a, b = self.ab(l, d)
        self.c.lathe(a, b, z0, z1, w, fn, cap)

    def at(self, l, d, z):
        x, y = self.c.point(*self.ab(l, d), z)
        return math.floor(x), math.floor(y)

    def flame(self, l, d, z, size="s"):
        x, y = self.at(l, d, z)
        self.flames.append((x, y, size))

    def finish(self, gap=5, crease=-2, outer=False):
        self.c.crease(gap, crease)
        if outer:
            self.c.halo()
        else:
            self.c.outline()
        for x, y, size in self.flames:
            rows = FLAME_S if size == "s" else FLAME_M
            self.c.sprite(rows, FLAME_KEY, x - len(rows[0]) // 2, y - len(rows) + 1, None)
        return self


def round_shade(ramp, lo, hi, spec=None):
    def fn(nx, z=0, w=0):
        t = math.cos(math.asin(max(-1, min(1, nx))) + 0.85)
        if nx > 0.86:
            t += 0.5
        k = lo + (hi - lo) * max(0.0, min(0.999, (t + 0.38) / 1.36)) ** 1.2
        i = int(round(k))
        if spec and -0.62 < nx < -0.38:
            i += spec
        return ramp[max(0, min(len(ramp) - 1, i))]

    return fn


GOLD = ["W0", "G1", "G2", "G3", "G4"]
MARBLE = ["M1", "M2", "M3", "M4", "M5", "M6"]
WOOD = ["W0", "W1", "W2", "W3", "W4"]
IRON = ["M0", "M1", "M2", "M3", "M4"]
gold_round = round_shade(GOLD, 1, 3.4, 1)
marble_round = round_shade(MARBLE, 1, 4.6, 1)
wood_round = round_shade(WOOD, 1, 3.5)
iron_round = round_shade(IRON, 0, 2.6, 1)
wax_round = round_shade(["S3", "S4", "S5", "M6"], 0, 3)


def grain(base, seed, along=0.22, across=1.3, vertical=False, plank=0):
    def fn(l, z):
        p, q = (z, l) if vertical else (l, z)
        k = q // plank if plank else 0
        if plank and q % plank == 0:
            return shift(base, -2)
        n = vnoise(p * along + k * 17, q * across + k * 7, 1.6, seed + k)
        if plank and q % plank == plank - 1 and n > 0.35:
            return shift(base, 1)
        if n > 0.72:
            return shift(base, 1)
        if n < 0.27:
            return shift(base, -1)
        return base

    return fn


def edged(w, h, fn, hi=1, lo=-1):
    def g(l, z):
        c = fn if isinstance(fn, str) else fn(l, z)
        if z == h - 1 or l == 0:
            return shift(c, hi)
        if z == 0 or l == w - 1:
            return shift(c, lo)
        return c

    return g


def stone(base, seed):
    def fn(l, z):
        n = vnoise(l, z * 1.5, 6, seed) * 0.7 + vnoise(l, z * 1.5, 2.6, seed + 1) * 0.3
        v = abs(vnoise(l * 0.8 + z * 0.9, z - l * 0.3, 9, seed + 2) - 0.5)
        if v < 0.022:
            return shift(base, -1)
        if n > 0.7:
            return shift(base, 1)
        if n < 0.24:
            return shift(base, -1)
        return base

    return fn


def candle(p, l, d, z, h=8, stick=True, size="s"):
    if stick:
        p.lathe(l, d, z, z + 2, 4, gold_round, "G3")
        p.lathe(l, d, z + 2, z + 6, 1.5, gold_round)
        p.lathe(l, d, z + 6, z + 8, 3, gold_round, "G2")
        z += 8
    p.lathe(l, d, z, z + h, 1.9, wax_round, "M6")
    p.flame(l, d, z + h + 1, size)


def open_book(p, l, d, z, w=15, h=10, cover="R2"):
    p.box(l - 1, l + w + 1, d - 1, d + h + 1, z, z + 1, cover, shift(cover, -1), shift(cover, -1), 0)

    def page(x, y):
        m = w // 2
        if x == m:
            return "!S3"
        if x in (0, w - 1) or y in (0, h - 1):
            return "!S5"
        if y % 2 == 0 and 1 < x < w - 2 and abs(x - m) > 1 and h2(x // 3, y, 6) < 0.8:
            return "!S3"
        return "!M6"

    p.box(l, l + w, d, d + h, z + 1, z + 3, page, "S4", "S4")


def stack_books(p, l, d, z, books):
    for w, h, t, col, off in books:
        p.box(l + off, l + off + w, d, d + h, z, z + t, col,
              (lambda c, tt: lambda x, y: shift(c, 0) if y in (0, tt - 1) or x < 2 else "S5")(col, t), shift(col, 0))
        z += t
