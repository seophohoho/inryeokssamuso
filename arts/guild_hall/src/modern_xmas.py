import math

from iso import h2
from kit import Prop
from modern_props import BOARD, rimmed, steps
from modern_wood import oak

TIERS = ((-18, 45, 54), (-45, 37, 48), (-70, 28, 42), (-92, 19, 36))
LEAVES = ("N1", "N2", "V1", "V3")
BALLS = ((-33, -17, "R"), (-15, -7, "G"), (5, -13, "A"), (24, -10, "R"), (36, -20, "G"), (-24, -42, "A"), (-6, -36, "R"), (14, -40, "G"),
         (27, -47, "A"), (-19, -66, "G"), (0, -62, "A"), (18, -69, "R"), (-10, -88, "R"), (8, -87, "G"))
SHEEN = {"R": ("R1", "R2", "R3"), "G": ("G2", "G3", "F3"), "A": ("A1", "A2", "A3")}
STAR = [
    "......a......",
    "......a......",
    ".....aba.....",
    ".....aba.....",
    "aaaaabbbcaaac",
    ".abbbbbbbbbc.",
    "..abbbbbbbc..",
    "...abbbbbc...",
    "...abbbbbc...",
    "..abbbcbbbc..",
    "..abbc.cbbc..",
    ".abc.....cbc.",
]
BOW = [
    ".aaa...aaa.",
    "abbba.abbbc",
    "abccbabccbc",
    ".abbbcbbbc.",
    "..aabcbac..",
    ".abc...abc.",
]


def branches(c, cx, cy, k, base, half, tall):
    z = 100 + k * 10

    def hem(x):
        bulge = math.sqrt(max(0, 1 - (x / half) ** 2)) * half * 0.3
        tip = abs((x + 60 + k * 3) % 8 - 4)
        return base + bulge + 2 - tip * 1.1

    for y in range(base - tall, base + half):
        rise = max(0, (base - y) / tall)
        reach = half * (1 - rise) ** 0.9 + (h2(y // 2, k, 7) * 2.4 - 1.2) * (rise < 0.85)
        for x in range(-half, half + 1):
            low = hem(x)
            if abs(x) > reach or y > low:
                continue
            row = (low - y + abs(x) * 0.18) % 10
            lit = -x / half * 0.75 + rise * 0.35 + (h2((x + 60) // 2, y, k) - 0.5) * 0.75
            lit += 0.35 if row > 6.5 else (-0.75 if row < 2 else 0)
            tone = "V3" if lit > 0.98 else ("N2" if lit > 0.4 else ("N1" if lit > -0.42 else "V1"))
            c.put(cx + x, cy + y, "V0" if low - y < 1 else tone, z)


def swag(c, cx, cy, y, half, sag):
    for x in range(-half, half + 1):
        drop = (1 - (x / half) ** 2) * sag - x * 0.16
        if (x + half) % 3 < 2 and c.get(cx + x, cy + round(y + drop)) in LEAVES:
            c.put(cx + x, cy + round(y + drop), "F3" if (x + half) % 6 < 2 else "G3", 160)


def ball(c, x0, y0, tones):
    deep, base, light = tones
    for y in range(-3, 4):
        for x in range(-3, 4):
            if math.hypot(x, y) < 3.3:
                far = math.hypot(x + 1, y + 1)
                c.put(x0 + x, y0 + y, light if far < 1.5 else (base if far < 3 else deep), 170)
    c.put(x0 - 1, y0 - 2, "L3", 171)
    c.put(x0, y0 - 4, "F3", 171)


def christmas_tree():
    p = Prop(2, 2, 176)
    c = p.c
    p.box(2, 62, 2, 62, 0, 3, rimmed(oak(True, 41), 60, 60, "!P3"), *steps(p, *BOARD))
    hem = lambda nx, ny, z: "E3" if math.hypot(nx, ny) > 0.86 else ("R3" if int(math.atan2(ny, nx) * 6 + 20) % 2 else "R2")
    p.lathe(32, 32, 3, 5, 30, lambda nx, z, w: "E3" if nx < 0.2 else "E2", hem)
    cx, cy = 64, c.oy + 32
    for k, (base, half, tall) in enumerate(TIERS):
        branches(c, cx, cy, k, base, half, tall)
    for y, half, sag in ((-28, 35, 9), (-54, 28, 8), (-78, 20, 6), (-98, 11, 4)):
        swag(c, cx, cy, y, half, sag)
    for x, y, kind in BALLS:
        ball(c, cx + x, cy + y, SHEEN[kind])
    for k in range(46):
        x, y = int(h2(k, 3, 9) * 76) - 38, -int(h2(k, 5, 9) * 104) - 8
        if c.get(cx + x, cy + y) in LEAVES:
            c.put(cx + x, cy + y, "F4", 165)
            c.put(cx + x, cy + y + 1, "F2", 165)
    c.sprite(STAR, {"a": "F4", "b": "F3", "c": "G3"}, cx - 6, cy - 135, 180)
    return p.finish(gap=40, outer=True, ink="V0")


def wrap(paper, ribbon, w, d, pattern):
    def top(l, b):
        return ribbon if abs(l - (w - 1) / 2) < 2 or abs(b - (d - 1) / 2) < 2 else paper

    def face(n):
        def fn(l, z):
            if abs(l - (n - 1) / 2) < 2:
                return ribbon
            if pattern == "dots" and z % 5 == 2 and (l + z // 5 * 3) % 6 == 1 or pattern == "stripes" and (l + z) % 6 == 0:
                return ribbon
            return paper

        return fn

    return top, face(w), face(d)


def gift(p, l, d, z, w, b, h, paper, ribbon, pattern=None, bow=True):
    top, front, side = wrap(paper, ribbon, w, b, pattern)
    p.box(l, l + w, d, d + b, z, z + h - 4, None, front, side)
    plain, ahead, flank = wrap(paper, ribbon, w + 2, b + 2, None)
    p.box(l - 1, l + w + 1, d - 1, d + b + 1, z + h - 4, z + h, plain, ahead, flank)
    if bow:
        light, base, deep = {"G3": ("F3", "G3", "G2"), "C2": ("L3", "C2", "C1"), "R2": ("R3", "R2", "R1"), "E2": ("L3", "E3", "E1")}[ribbon]
        x, y = p.at(l + w / 2, d + b / 2, z + h)
        p.c.sprite(BOW, {"a": light, "b": base, "c": deep}, x - 5, y - 5, z + h + 20)


def single(w, d, h, paper, ribbon, pattern=None):
    def make():
        p = Prop(1, 1, 72)
        gift(p, (32 - w) // 2, (32 - d) // 2, 0, w, d, h, paper, ribbon, pattern)
        return p.finish(gap=9, outer=True, ink="W0")

    return make


def pile(facing):
    p = Prop(1, 2, 110, facing) if facing == "c" else Prop(2, 1, 110, facing)
    gift(p, 20, 3, 0, 26, 20, 20, "E2", "R2", "dots", False)
    gift(p, 25, 6, 20, 16, 14, 13, "A2", "C2", "stripes")
    gift(p, 4, 10, 0, 15, 17, 13, "R2", "G3")
    gift(p, 46, 13, 0, 14, 15, 11, "N1", "G3", "stripes")
    return p.finish(gap=9, outer=True, ink="W0")


CATALOG = [
    ("christmas_tree", christmas_tree, None, 2, 2, True),
    ("gift_red", single(24, 24, 22, "R2", "G3"), None, 1, 1, False), ("gift_blue", single(26, 22, 15, "A2", "C2", "stripes"), None, 1, 1, False),
    ("gift_green", single(19, 19, 28, "N1", "E2", "dots"), None, 1, 1, False),
    ("gift_pile_c", pile, "c", 1, 2, False), ("gift_pile_r", pile, "r", 2, 1, False),
]
