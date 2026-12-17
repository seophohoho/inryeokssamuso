import math

from PIL import Image

from floor import spark
from iso import h2, vnoise
from kit import Prop
from palette import PALETTE, shift

WALL = 96


def mount(cells, facing):
    c, r = (1, cells) if facing == "c" else (cells, 1)
    return Prop(c, r, WALL + 16 * (cells + 1), facing)


def flat(p, fn, d=0):
    p.front(d, 0, p.L, 0, WALL, fn)


def arch(l, z, c, half, sill, spring, squash=0.95):
    if z < sill:
        return False
    if z < spring:
        return abs(l - c) < half
    return math.hypot(l - c, (z - spring) / squash) < half


def recess(p, inside, depth, deep, jamb, sill):
    way = 1 if p.facing == "c" else -1

    def fn(l, z):
        a, b = l + 0.5, z + 0.5
        if not inside(a, b):
            return None
        for k in range(1, depth * 2 + 1):
            t = k / 2
            if not inside(a + way * t, b - t):
                return sill if inside(a + way * t, b) else jamb
        return deep(l, z)

    flat(p, fn)


def frame(p, c, half, sill, spring, lit):
    def fn(l, z):
        a, b = l + 0.5, z + 0.5
        if not arch(a, b, c, half + 3, sill - 2, spring):
            return None
        return lit if a < c and not arch(a, b, c, half + 2, sill - 2, spring) else shift(lit, -1)

    flat(p, fn)


def window(facing):
    p = mount(1, facing)
    c, half, sill, spring = 16, 9, 30, 56
    frame(p, c, half, sill, spring, "W4")

    def glass(l, z):
        x = l + 0.5 - c
        if abs(x) < 1 or z in (43, 56):
            return "W2"
        if z > 57 + 2.2 * math.sin(x * 0.9) - abs(x) * 0.5:
            return "V2" if int(x + 12) % 4 < 2 else "V1"
        if z - l > 33:
            return "!B2" if (z - l) % 9 < 3 else "!B1"
        return "!B1" if z > 42 or h2(l // 3, z // 3, 8) > 0.5 else "!B0"

    recess(p, lambda a, b: arch(a, b, c, half, sill, spring), 2, glass, "W2", "W4")
    p.box(3, 29, 0, 4, sill - 4, sill - 1, "W4", lambda l, z: "W3" if z else "W1", "W2")
    return p.finish(outer=True)


def banner(facing):
    p = mount(1, facing)
    l0, l1, top = 9, 23, 74

    def cloth(l, z):
        low = 42 - abs(l + 0.5 - 16) * 0.9
        if not (l0 <= l < l1 and low <= z < top):
            return None
        if l in (l0, l1 - 1) or z - low < 1.2:
            return "R0"
        if spark(l + 0.5 - 16, z + 0.5 - 57, 6.6):
            return "P2"
        if z in (45, 69):
            return "P1"
        return "R1" if l in (11, 12, 18) else "R2"

    flat(p, cloth, 2)
    p.box(7, 25, 0, 4, 74, 76, "W5", "W4", "W3")
    return p.finish(outer=True)


LAMP = [
    "....kk....",
    "...k..k...",
    "...kkkk...",
    "..kkkkkk..",
    ".kkkkkkkk.",
    ".kccddcck.",
    ".kcdeedck.",
    ".kcdeedck.",
    ".kcdeedck.",
    ".kbcddcbk.",
    ".kbbccbbk.",
    ".kkkkkkkk.",
    "..kkkkkk..",
]
LAMP_KEY = {"k": "W0", "b": "F1", "c": "F2", "d": "F3", "e": "F4"}


def lantern(facing):
    p = mount(1, facing)
    p.box(14, 18, 0, 1, 64, 80, "S1", "S1", "S0")
    p.box(15, 17, 1, 11, 74, 76, "S2", "S1", "S0")
    p.finish(outer=True)
    x, y = p.at(16, 10, 74)
    for k in range(5):
        p.c.put(x, y + k, "S1" if k % 2 else "W0")
    p.c.sprite(LAMP, LAMP_KEY, x - 5, y + 4, None)
    return p


def shelf(facing):
    p = mount(1, facing)
    for z in (40, 62):
        for l in (6, 24):
            p.box(l, l + 2, 0, 5, z - 5, z, "W2", "W2", "W1")
        p.box(3, 29, 0, 8, z, z + 2, "W4", "W3", "W2")
    items = ((6, 42, "S2", 4, 6), (12, 42, "R2", 3, 8), (15, 42, "B1", 3, 9), (18, 42, "V1", 3, 8), (23, 42, "P1", 4, 5),
             (6, 64, "V1", 3, 9), (11, 64, "W4", 4, 6), (17, 64, "W4", 4, 6), (23, 64, "R2", 3, 10))
    for l, z, col, n, h in items:
        p.box(l, l + n, 2, 6, z, z + h, col, lambda a, q, col=col, h=h: shift(col, 1) if q == h - 2 else col, col)
    return p.finish(outer=True)


def target(facing):
    p = mount(1, facing)

    def fn(l, z):
        r = math.hypot(l + 0.5 - 16, z + 0.5 - 56)
        if r >= 11.4:
            return None
        return "W2" if r > 10.2 else ("R3", "P2", "W3", "P2", "W3")[min(4, int(r / 2.1))]

    flat(p, fn, 1)
    for l, z in ((18, 58), (13, 52)):
        p.box(l, l + 1, 1, 5, z, z + 1, "S3", "R3", "R3")
    return p.finish(outer=True)


def door(facing):
    p = mount(2, facing)
    c, half, spring = 32, 15, 44
    frame(p, c, half + 1, -8, spring, "W5")

    def leaf(l, z):
        x = l + 0.5 - c
        if z in (16, 17, 42, 43) and x < 11:
            return "S1" if z % 2 else "S0"
        if math.hypot(x - 9, z - 29) < 1.6:
            return "G3"
        if int(x + 40) % 6 == 0:
            return "W1"
        n = vnoise(x * 1.4, z * 0.2, 1.6, 61)
        return "W4" if n > 0.72 else ("W2" if n < 0.2 else "W3")

    recess(p, lambda a, b: arch(a, b, c, half, -8, spring), 2, leaf, "W2", "W2")
    p.box(12, 52, 0, 4, 0, 2, "S2", "S2", "S1")
    return p.finish(outer=True)


def chart(facing):
    p = mount(2, facing)
    l0, l1, z0, z1 = 5, 59, 34, 74

    def sheet(l, z):
        if not (l0 <= l < l1 and z0 <= z < z1):
            return None
        x, y = l - l0, z1 - 1 - z
        if x in (0, 53) or y in (0, 39):
            return "P1"
        if y == 4 and 18 <= x < 36 or y == 5 and 20 <= x < 33:
            return "R2"
        col, u = x // 18, x % 18
        if 9 <= y < 37 and 3 <= u < 16:
            if col == 1 and 10 <= y < 26:
                r = math.hypot(u - 9, (y - 18) * 0.9)
                if 5.4 < r < 6.8:
                    return "W3"
                return "R2" if spark(u - 8.5, 17.5 - y, 5) else "P3"
            if y % 4 == 1 and u < 14 - int(h2(y, col, 5) * 6):
                return "W3" if h2(u // 3, y, col) < 0.8 else "P2"
            if y % 12 == 4 and u < 8:
                return "R3"
        return "P2" if vnoise(l, z, 9, 4) < 0.36 else "P3"

    flat(p, sheet, 1)
    for z in (z0 - 2, z1 - 1):
        p.box(3, 61, 0, 3, z, z + 3, "W5", "W3", "W2")
    return p.finish(outer=True)


def glow_wall(facing):
    img = Image.new("RGBA", (64, WALL + 32), (0, 0, 0, 0))
    px = img.load()
    for x in range(32):
        s = x + 0.5
        for y in range(img.height):
            z = WALL + s / 2 - y - 0.5
            r = math.hypot(s - 16, (z - 58) * 0.9)
            a = next((a for limit, a in ((7, 84), (11.5, 54), (15.5, 27)) if r < limit), 0)
            if a:
                px[32 + x if facing == "r" else 31 - x, y] = PALETTE["F2"] + (a,)
    return img


PIECES = (("wall_chart", chart, 2), ("wall_door", door, 2), ("wall_window", window, 1), ("wall_lantern", lantern, 1),
          ("wall_banner", banner, 1), ("wall_shelf", shelf, 1), ("wall_target", target, 1), ("glow_wall", glow_wall, 1))


def build(pieces=PIECES):
    out = []
    for name, fn, cells in pieces:
        for facing in "cr":
            made = fn(facing)
            img = made if isinstance(made, Image.Image) else made.c.image()
            full = "%s_%s" % (name, facing)
            c, r = (1, cells) if facing == "c" else (cells, 1)
            out.append((img, {"name": full, "file": "out/props/%s.png" % full, "width": img.width, "height": img.height,
                              "footprint": {"c": c, "r": r}, "facing": facing, "mount": "wall", "collidable": False, "tall": False}))
    return out
