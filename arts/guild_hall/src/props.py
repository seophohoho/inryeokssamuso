import math
import random

from PIL import Image

from floor import spark
from iso import h2, line, vnoise
from kit import Prop, clay_round, dark_round, edged, grain, iron_round, round_shade, stone, wood_round
from palette import PALETTE, shift

COUNTER_TOP = 31


def counter_front(n, solid=()):
    def fn(l, z):
        if z < 4:
            return "W0" if z == 0 else "W1"
        if z >= 24:
            return "W1" if z == 24 else "W2"
        x = l % 16
        if x < 3:
            return "W4" if x == 0 else "W3"
        if x == 3 or z == 23:
            return "W1"
        if x == 15 or z == 4:
            return "W3"
        v = vnoise(l * 1.3, z * 0.2, 1.7, 14)
        return "W3" if v > 0.8 else ("W1" if v < 0.16 else "W2")

    return fn


def counter_top(w, d, seed):
    g = grain("W4", seed, plank=9, lively=0.8)

    def fn(l, b):
        if b == d - 1:
            return "W5"
        return g(l, b)

    return fn


def bar_counter(facing):
    p = Prop(1, 3, 120, facing) if facing == "c" else Prop(3, 1, 120, facing)
    fr = counter_front(96)
    p.box(0, 96, 6, 27, 0, 27, None, fr, lambda d, z: fr(d + 1, z))
    lip = lambda l, z: ("W2", "W4", "W4", "W5")[z]
    p.box(0, 96, 3, 30, 27, COUNTER_TOP, counter_top(96, 27, 21), lip, lip)
    return p.finish(joints=(("a" if facing == "r" else "b", 96, 4, 30.6),))


def bar_counter_corner():
    p = Prop(1, 1, 72)
    fr = counter_front(27)
    p.box(0, 27, 0, 27, 0, 27, None, lambda l, z: fr(l, z), lambda b, z: fr(26 - b, z))
    lip = lambda l, z: ("W2", "W4", "W4", "W5")[z]
    g = grain("W4", 21, plank=9, lively=0.8)

    def top(a, b):
        if a == 29 or b == 29:
            return "W5"
        return g(a, b) if b > a else g(b, a)

    p.box(0, 30, 0, 30, 27, COUNTER_TOP, top, lip, lip)
    return p.finish(joints=(("a", 0, 0.5, 30.6), ("b", 0, 0.5, 30.6)))


def shelf_unit(facing, rows, height):
    p = Prop(1, 2, height + 60, facing) if facing == "c" else Prop(2, 1, height + 60, facing)

    def front(l, z):
        if z < 5:
            return "W0" if z == 0 else ("W3" if z == 4 else "W2")
        if l < 3 or l >= 57:
            return ("W4", "W3", "W2")[l] if l < 3 else ("W3", "W2", "W1")[l - 57]
        for z0, h, fn in rows:
            if z0 <= z < z0 + h:
                if z >= z0 + h - 2:
                    return "W0"
                return fn(l - 3, z - z0)
        return "W4" if any(z + 1 == r[0] for r in rows) else "W2"

    p.box(2, 62, 3, 22, 0, height, None, front, edged(19, height, grain("W2", 54, vertical=True)))
    lip = lambda l, z: ("W1", "W3", "W4")[z]
    p.box(1, 63, 2, 24, height, height + 3, grain("W3", 55, plank=11), lip, lip)
    return p.finish()


def row_of(seed, height, kinds, gap=0.12):
    rnd = random.Random(seed)
    cols = []
    while len(cols) < 54:
        kind = rnd.choice(kinds)
        if rnd.random() < gap:
            cols += [None] * rnd.randint(2, 4)
            continue
        if kind == "book":
            w, h, col = rnd.choice((3, 3, 4, 5)), rnd.randint(height - 6, height - 3), rnd.choice(("R1", "R2", "B1", "V1", "W3", "P1", "R1", "W4"))
            cols += [("book", k, w, h, col) for k in range(w)]
        elif kind == "bottle":
            h, col = rnd.randint(height - 6, height - 3), rnd.choice(("V2", "R2", "B1", "G2", "V1"))
            cols += [("bottle", k, 5, h, col) for k in range(5)] + [None]
        elif kind == "mug":
            cols += [("mug", k, 6, 6, "W4") for k in range(6)] + [None]
        elif kind == "jar":
            cols += [("jar", k, 6, 8, rnd.choice(("P2", "R3", "S3"))) for k in range(6)] + [None]
            cols[-7:-1] = [("jar", k, 6, 8, cols[-2][4]) for k in range(6)]

    def fn(l, z):
        c = cols[l] if l < len(cols) else None
        if c is None:
            return "W0"
        kind, k, w, h, col = c
        if z >= h:
            return "W0"
        if kind == "book":
            if z == h - 3 and w > 3:
                return "P1"
            return shift(col, 1) if k == 0 else (shift(col, -1) if k == w - 1 else col)
        if kind == "bottle":
            neck = z >= h * 0.6
            if neck and k in (0, 1, 3, 4) and not (k in (1, 3) and z < h * 0.6 + 1):
                return "W0"
            if z == h - 1:
                return "W4"
            return shift(col, 1) if k == 1 else (shift(col, -1) if k == 4 else col)
        if kind == "mug":
            if k == 5:
                return "W3" if z in (1, 4) else ("W0" if z in (0, 5) else "W2") if z in (1, 2, 3, 4) else "W0"
            return "W2" if z in (1, 4) else ("W5" if k == 0 else ("W3" if k == 4 else "W4"))
        if z == h - 1:
            return "W3"
        return shift(col, 1) if k == 1 else (shift(col, -1) if k == 5 else col)

    return fn


def bar_shelf(facing):
    rows = [(6, 18, row_of(4, 16, ("jar", "mug", "jar"))), (26, 16, row_of(11, 14, ("mug", "bottle", "mug"))),
            (44, 17, row_of(17, 15, ("bottle",), 0.05)), (63, 16, row_of(23, 14, ("bottle", "bottle", "mug"), 0.08))]

    return shelf_unit(facing, rows, 81)


def bookshelf(facing):
    rows = [(6, 18, row_of(31, 16, ("book", "book", "jar"))), (26, 17, row_of(37, 15, ("book",))),
            (45, 16, row_of(41, 14, ("book", "book", "bottle"))), (63, 14, row_of(47, 12, ("book",)))]

    return shelf_unit(facing, rows, 79)


def desk(facing):
    p = Prop(1, 2, 100, facing) if facing == "c" else Prop(2, 1, 100, facing)

    def front(l, z):
        if 20 <= l < 38:
            return "W0" if z < 20 else "W2"
        x = l if l < 20 else l - 38
        n = 20 if l < 20 else 18
        if x in (0, n - 1) or z in (0, 22):
            return "W4" if x == 0 or z == 22 else "W1"
        if z % 11 == 0:
            return "W1"
        if z % 11 == 5 and abs(x - n / 2) < 2:
            return "G2"
        return "W3" if z % 11 != 10 else "W4"

    p.box(4, 60, 6, 27, 0, 23, None, front, edged(21, 23, grain("W2", 72, vertical=True)))
    lip = lambda l, z: ("W2", "W4", "W5")[z]
    p.box(2, 62, 4, 29, 23, 26, grain("W4", 73, plank=8, lively=0.8), lip, lip)
    return p.finish()


def leg(p, l, d, h, r=3):
    p.box(l - r, l + r, d - r, d + r, 0, h, "W3", "W2", "W2")


def long_table(facing):
    p = Prop(1, 3, 104, facing) if facing == "c" else Prop(3, 1, 104, facing)
    for l in (9, 87):
        for d in (7, 26):
            leg(p, l, d, 21)
        p.box(l - 2, l + 2, 7, 26, 4, 8, "W3", "W2", "W2")
    p.box(9, 87, 14, 18, 4, 7, "W3", "W2", "W2")
    p.box(5, 91, 5, 28, 18, 22, None, "W1", "W1")
    edge = lambda l, z: ("W2", "W3", "W4")[z]
    p.box(1, 95, 2, 30, 22, 25, grain("W4", 81, plank=7, lively=0.9), edge, edge)
    return p.finish()


def small_table():
    p = Prop(1, 1, 72)
    p.lathe(16, 16, 0, 3, 16.5, dark_round, "W3")
    p.lathe(16, 16, 3, 20, 3.4, dark_round)
    p.lathe(16, 16, 20, 23, 21, lambda nx, z, w: shift(wood_round(nx), 1 if z == 22 else -1),
            lambda nx, ny, z: "W3" if math.hypot(nx, ny) < 0.86 and abs(abs(nx - ny) - 0.42) < 0.035 else ("W4" if math.hypot(nx, ny) > 0.9 else "W5"))
    return p.finish()


def bench(facing):
    p = Prop(1, 2, 72, facing) if facing == "c" else Prop(2, 1, 72, facing)
    for l in (10, 54):
        p.box(l - 2, l + 2, 9, 25, 0, 12, "W3", "W2", grain("W2", 91, vertical=True))
    p.box(10, 54, 15, 19, 5, 8, "W3", "W2", "W2")
    edge = lambda l, z: ("W2", "W3", "W4")[z]
    p.box(3, 61, 7, 27, 12, 15, grain("W4", 92, plank=10, lively=0.9), edge, edge)
    return p.finish()


def stool():
    p = Prop(1, 1, 56)
    for l, d in ((9, 9), (9, 23), (23, 9), (23, 23)):
        leg(p, l, d, 13, 2)
    p.box(9, 23, 21, 23, 5, 7, "W2", "W2", "W2")
    p.box(21, 23, 9, 23, 5, 7, "W2", "W2", "W2")
    p.lathe(16, 16, 13, 16, 14.5, lambda nx, z, w: shift(wood_round(nx), 1 if z == 15 else 0),
            lambda nx, ny, z: "W4" if math.hypot(nx, ny) > 0.8 else ("W4" if int((nx + ny + 3) * 4) % 4 == 0 else "W5"))
    return p.finish()


def note(l0, z0, w, h, col, pin, seed):
    def fn(l, z):
        x, y = l - l0, z0 + h - 1 - z
        if 0 <= x < w and 0 <= y < h:
            if x == w // 2 and y == 0:
                return pin
            if y == 2 and 1 < x < w - 2:
                return "W3"
            if y >= 4 and y % 2 == 0 and 1 <= x < w - 1 - int(h2(y, seed) * 4) and y < h - 1:
                return "P1"
            return shift(col, -1) if x == w - 1 or y == h - 1 else col
        if 1 <= x <= w and 1 <= y <= h:
            return "W1"
        return None

    return fn


def quest_board(facing):
    p = Prop(1, 2, 124, facing) if facing == "c" else Prop(2, 1, 124, facing)
    for l in (4, 55):
        p.box(l, l + 5, 4, 28, 0, 4, "W3", "W2", "W2")
        p.box(l, l + 5, 10, 15, 4, 72, "W3", edged(5, 68, grain("W2", 12, vertical=True)), "W2")
    notes = [note(5, 24, 11, 14, "P3", "R2", 1), note(20, 27, 13, 11, "P2", "S3", 2), note(37, 24, 10, 14, "P3", "R2", 3),
             note(8, 6, 12, 13, "P2", "S3", 4), note(24, 7, 9, 14, "P3", "R2", 5), note(38, 6, 9, 12, "P2", "S3", 6)]
    back = grain("W3", 15, plank=9)

    def face(l, z):
        e = min(l, 53 - l, z, 43 - z)
        if e < 3:
            return "W4" if e == 0 and (z == 43 or l == 0) else ("W1" if e == 2 else "W3")
        for n in notes:
            c = n(l, z)
            if c:
                return c
        return back(l, z)

    p.box(5, 59, 11, 16, 24, 68, "W4", face, "W2")
    cap = lambda l, z: ("W1", "W3", "W4")[z]
    p.box(1, 63, 7, 20, 70, 73, grain("W3", 16, plank=7), cap, cap)
    return p.finish()


def fireplace(facing):
    p = Prop(1, 3, 160, facing) if facing == "c" else Prop(3, 1, 160, facing)
    st = stone("S2", 5)
    slabs = lambda l, d: "S1" if l % 24 == 0 else ("S3" if vnoise(l, d, 6, 9) > 0.68 else "S2")
    p.box(3, 93, 2, 30, 0, 6, slabs, lambda l, z: "S0" if z == 0 or l % 24 == 0 else ("S3" if z == 5 else "S2"), lambda l, z: "S0" if z == 0 else "S2")
    p.box(8, 88, 2, 20, 6, 50, None, st, st)

    def mouth(l, z):
        x, y = l - 24, z - 12
        if not (0 <= l < 48):
            return None
        half = 20
        dx = l + 0.5 - 24
        if z < 22:
            ok = abs(dx) < half
        else:
            ok = math.hypot(dx, (z - 22) * 1.9) < half
        if ok:
            if z < 2:
                return "!S0"
            if abs(dx) > half - 3 and dx < 0:
                return "S1"
            if math.hypot(dx, z - 6) < 15:
                return "!R1" if math.hypot(dx, z - 5) < 10 else "!R0"
            return "!S0" if (z % 6 == 0 or (l + z // 6 * 5) % 10 == 0) else "!W0"
        big = abs(dx) < half + 4 if z < 22 else math.hypot(dx, (z - 22) * 1.7) < half + 4
        if big:
            k = int(math.atan2(max(0, z - 22) * 1.8, dx) / math.pi * 9) if z > 22 else z // 7
            edge = k != (int(math.atan2(max(0, z - 22) * 1.8, dx - 1.3) / math.pi * 9) if z > 22 else (z - 1) // 7)
            return "S1" if edge else "S3"
        return None

    p.front(20, 24, 72, 6, 44, mouth)
    mantel = lambda l, z: ("W1", "W3", "W3", "W4")[z]
    p.box(4, 92, 1, 25, 50, 54, grain("W4", 35, plank=12, lively=0.7), mantel, mantel)
    flue = stone("S2", 8)
    p.box(22, 74, 2, 14, 54, 92, "S2", flue, flue)

    def crest(l, z):
        r = math.hypot(l + 0.5 - 11, z + 0.5 - 11)
        if r > 11:
            return None
        if r > 9.2:
            return "W4" if l < 11 else "W3"
        return "P2" if spark(l + 0.5 - 11, z + 0.5 - 11, 7.6) else "R1"

    p.front(15, 37, 59, 62, 84, crest)
    for l, d, r in ((40, 23, 2.6), (48, 25, 2.6), (56, 23, 2.6)):
        p.box(l - 8, l + 8, d - 2, d + 2, 6, 10, "W3", "W1", "W2")
    return p.finish()


def barrel():
    p = Prop(1, 1, 72)

    def stave(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        if z in (5, 6, 12, 13, 27, 28, 33, 34):
            return iron_round(nx)
        c = wood_round(nx)
        return shift(c, -1) if (th * 9) % 1 < 0.15 else c

    def lid(nx, ny, z):
        r = math.hypot(nx, ny)
        if r > 0.84:
            return "W5"
        if r > 0.74:
            return "W1"
        return "W2" if abs(abs(nx - ny) - 0.34) < 0.05 else "W4"

    p.lathe(16, 16, 0, 38, lambda z: 15.2 + 3.6 * (1 - ((z - 19) / 19) ** 2), stave, lid)
    return p.finish()


def crate_face(n, h, seed):
    g = grain("W3", seed, plank=7, lively=0.8)

    def fn(l, z):
        e = min(l, n - 1 - l, z, h - 1 - z)
        if e < 3:
            return "W5" if z == h - 1 else ("W2" if e == 2 else "W4")
        return shift(g(l, z), -1)

    return fn


def crate_stack():
    p = Prop(1, 1, 84)
    lid = lambda n: (lambda a, b: "W4" if min(a, b, n - 1 - a, n - 1 - b) < 3 else ("W2" if b % 7 == 0 else "W3"))
    p.box(2, 30, 2, 30, 0, 22, lid(28), crate_face(28, 22, 102), crate_face(28, 22, 103))
    p.box(4, 23, 4, 22, 22, 38, lid(19), crate_face(19, 16, 105), crate_face(18, 16, 106))
    return p.finish()


def sack():
    p = Prop(1, 1, 64)
    cloth = round_shade(["W2", "W3", "P1", "P2", "P3"], 0.4, 3.2)

    def bag(l, d, r, tall):
        def w(z):
            t = z / tall
            if t < 0.62:
                return r * (0.9 + 0.1 * math.sin(t / 0.62 * math.pi))
            if t < 0.82:
                return r * (0.9 - (t - 0.62) * 2.7)
            return r * (0.36 + (t - 0.82) * 1.5)
        p.lathe(l, d, 0, tall, w, lambda nx, z, q: "R1" if abs(z / tall - 0.8) < 0.05 else cloth(nx), "W3")

    bag(22, 12, 11, 26)
    bag(17, 26, 10.5, 21)
    return p.finish(gap=3)


def chest():
    p = Prop(1, 1, 72, "r")
    g = grain("W3", 81, plank=6, lively=0.8)
    band = lambda l: l < 3 or l >= 23

    def front(l, z):
        if band(l) or z == 0:
            return "S2" if l not in (2, 25) else "S1"
        return g(l, z)

    p.box(3, 29, 7, 28, 0, 13, None, front, lambda d, z: "S1" if d < 2 or d > 18 else g(d, z))
    p.box(2, 30, 6, 29, 13, 15, "W4", "W4", "W3")
    for z in range(15, 24):
        t = (z - 15) / 9
        h = 11 * math.sqrt(max(0, 1 - t * t))
        tone = "W4" if t > 0.5 else "W3"
        p.box(3, 29, 17.5 - h, 17.5 + h, z, z + 1, lambda l, d: "S3" if band(l) else "W4",
              lambda l, q, tone=tone: "S3" if band(l) else tone, lambda d, q: "W2")
    p.front(30, 13, 19, 8, 15, lambda l, z: "OUT" if l in (2, 3) and z in (2, 3) else "G2")
    return p.finish()


def potted_plant():
    p = Prop(1, 1, 92)
    p.lathe(16, 16, 0, 2, 13, dark_round, "W2")

    def width(z):
        return 8.5 + (z - 2) * 0.3 if z < 16 else 14

    p.lathe(16, 16, 2, 20, width, clay_round, "W0")
    cx, cy = 32, p.c.oy + 16 - 19
    leaves = [(-12, -38, 0), (11, -40, 0), (-1, -45, 0), (-23, -26, 1), (22, -27, 1), (-9, -30, 1), (12, -28, 1),
              (-25, -8, 2), (25, -9, 2), (-14, -14, 2), (15, -13, 2), (1, -19, 2)]
    tones = (("V0", "V1", "V1"), ("V0", "V1", "V2"), ("V1", "V2", "V3"))
    for i, (dx, dy, t) in enumerate(leaves):
        lo, mid, hi = tones[t]
        z = 100 + t * 10 + i * 0.1
        bx, by = cx + dx * 0.35, cy + dy * 0.45 - (8 if t == 2 else 2)
        n = 26
        pts = []
        for k in range(n + 1):
            u = k / n
            pts.append(((1 - u) ** 2 * cx + 2 * u * (1 - u) * bx + u * u * (cx + dx), (1 - u) ** 2 * cy + 2 * u * (1 - u) * by + u * u * (cy + dy)))
        for k in range(n):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            m = math.hypot(x1 - x0, y1 - y0) or 1
            nx, ny = -(y1 - y0) / m, (x1 - x0) / m
            u = k / n
            r = 5.2 * math.sin(max(0, (u - 0.25) / 0.75) * math.pi) ** 0.8 if u > 0.25 else 0.6
            for s in (-1, 1):
                q = 0.0
                while q <= r:
                    lit = ny * s < 0 or (abs(ny) < 0.3 and nx * s < 0)
                    p.c.put(round(x0 + nx * s * q), round(y0 + ny * s * q), hi if lit and q > 0.8 else (mid if q > 0.4 else lo), z)
                    q += 0.5
    return p.finish(gap=7, outer=True)


def pillar_wood():
    p = Prop(1, 1, 132)
    v = grain("W2", 111, vertical=True)
    p.box(5, 27, 5, 27, 0, 6, "W3", edged(22, 6, "W2"), "W2")
    p.box(9, 23, 9, 23, 6, 92, None, edged(14, 86, v), v)
    for k in range(14):
        p.box(9 - k * 0.3, 23 + k * 0.3, 9 - k * 0.3, 23 + k * 0.3, 78 + k, 79 + k, "W3", "W2" if k % 5 else "W1", "W2")
    p.box(4, 28, 4, 28, 92, 98, grain("W3", 112, plank=8), edged(24, 6, "W3"), edged(24, 6, "W3"))
    return p.finish()


def weapon_rack(facing):
    p = Prop(1, 2, 108, facing) if facing == "c" else Prop(2, 1, 108, facing)
    for l in (5, 55):
        p.box(l, l + 4, 6, 26, 0, 4, "W3", "W2", "W2")
        p.box(l, l + 4, 12, 16, 4, 44, "W4", "W2", "W2")
    p.box(6, 58, 12, 16, 34, 38, "W4", "W3", "W2")
    p.box(6, 58, 12, 22, 6, 9, "W4", "W3", "W2")
    for l, kind in ((14, "sword"), (24, "spear"), (35, "axe"), (46, "sword")):
        if kind == "sword":
            p.box(l, l + 3, 17, 18, 9, 38, "S4", lambda x, z: "S4" if x == 0 else "S3" if x == 1 else "S2", "S2")
            p.box(l - 2, l + 5, 16, 19, 38, 40, "!G2", "G2", "W3")
            p.box(l, l + 3, 17, 18, 40, 47, "!G2", lambda x, z: "R1" if z % 2 else "W2", "W2")
        else:
            p.box(l, l + 2, 17, 18, 9, 58, "W5", "W4", "W3")
            if kind == "spear":
                p.front(18, l - 2, l + 4, 58, 68, lambda x, z: ("S4" if x < 3 else "S2") if abs(x - 2.5) < (10 - z) * 0.34 else None)
            else:
                p.front(19, l - 6, l + 4, 44, 56, lambda x, z: ("S4" if x == 0 or z > 9 else "S3") if math.hypot(x - 9, (z - 5.5) * 0.9) < 9 and x < 8 and abs(z - 5.5) < 5.6 - x * 0.4 + 1 else None)
    return p.finish()


INNKEEPER = [
    "........hhhhhh........",
    "......hhhhhhhhhh......",
    ".....hhhihhhhhhhh.....",
    ".....hhiihhhhhhhh.....",
    "....hhisssssssshhh....",
    "....hhssssssssskhh....",
    "....hsssssssssskkh....",
    "....hsbbsssbbsskkh....",
    "....ssosssssosskks....",
    "....ssosssssosskks....",
    ".....ssssnnsssskk.....",
    ".....hsshhhhhskkh.....",
    ".....hhhhihhhhhhh.....",
    "......hhhmmmhhhh......",
    "......hihhhhhhhh......",
    ".......hhihhhhh.......",
    ".....cccihhhhhddd.....",
    "...ccccccihhhddddddd..",
    "..cccccccaihhadddddd..",
    "..ccccwcccaaaadddddde.",
    ".cccccwccccccdddwddde.",
    ".ccccewwwwwwwwwwwedde.",
    ".ccccewpppppppqqwedde.",
    ".ccccewpppppppqqwedde.",
    ".cccceppppppppqqqedde.",
    ".sssseppppppppqqqekkk.",
    ".sssseppppppppqqqekkk.",
    ".ssskeppppppppqqqekkk.",
    "..sskgggggGGgggggkkk..",
    "..ssspppppppppqqqkkk..",
    "...ssppppppppqqqqkk...",
    "....eppppppppqqqqe....",
    "....eppqppppppqqqe....",
    "....eppqppppppqqqe....",
    "....eppqppppppqqqe....",
    "....eppppppppqqqqe....",
    ".....ppppppppqqqq.....",
    ".....tttttttttuuu.....",
    ".....ttttttuuuuuu.....",
    ".....tttttxuuuuuu.....",
    ".....ttttt.uuuuuu.....",
    ".....ttttt.uuuuuu.....",
    "....lllll...lllll.....",
    "...llllll...llllll....",
    "...llllll...llllll....",
]
INNKEEPER_KEY = {
    "h": "R2", "i": "R3", "s": "R4", "k": "R3", "b": "R1", "o": "OUT", "n": "R3", "m": "R0", "c": "P2", "d": "P1", "e": "W3",
    "a": "P3", "w": "P3", "p": "P3", "q": "P2", "g": "W2", "G": "G3", "t": "W2", "u": "W1", "x": "W0", "l": "W1",
}


def innkeeper():
    p = Prop(1, 1, 72)
    p.c.sprite(INNKEEPER, INNKEEPER_KEY, 21, 72 - 23 - len(INNKEEPER), 50)
    p.c.halo()
    return p


QUESTION = [".####.", "##..##", "....##", "...##.", "..##..", "..##..", "......", "..##..", "..##.."]


def guide_sign():
    p = Prop(1, 1, 76, "r")
    for l in (4, 25):
        p.box(l, l + 3, 10, 26, 0, 3, "W3", "W2", "W2")
        p.box(l, l + 3, 16, 19, 3, 40, "W4", "W3", "W2")

    def face(l, z):
        e = min(l, 23 - l, z, 25 - z)
        if e < 2:
            return "W4" if z == 25 or l == 0 else "W3"
        x, y = l - 9, 17 - z
        if 0 <= y < 9 and 0 <= x < 6 and QUESTION[y][x] == "#":
            return "P3"
        return "S0" if e > 2 else "W1"

    p.box(4, 28, 17, 20, 14, 40, "W4", face, "W2")
    return p.finish()


class Overlay:
    def __init__(self, w, h):
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.c = self

    def image(self):
        return self.img


def pool(w, h, core, peak):
    o = Overlay(w, h)
    px = o.img.load()
    for y in range(h):
        for x in range(w):
            r = math.hypot((x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2))
            if r >= 1:
                continue
            a = int(peak * (1 - r) ** 1.5 / 3) * 3
            if a > 0:
                px[x, y] = PALETTE[core] + (a,)
    return o


def glow_lantern():
    return pool(256, 128, "F2", 51)


def glow_fire():
    return pool(320, 160, "F2", 63)


CATALOG = [
    ("bar_counter_c", bar_counter, "c", 1, 3, False), ("bar_counter_r", bar_counter, "r", 3, 1, False),
    ("bar_counter_corner", bar_counter_corner, None, 1, 1, False),
    ("bar_shelf_c", bar_shelf, "c", 1, 2, True), ("bar_shelf_r", bar_shelf, "r", 2, 1, True),
    ("innkeeper", innkeeper, None, 1, 1, False),
    ("guide_sign", guide_sign, None, 1, 1, False),
    ("fireplace_c", fireplace, "c", 1, 3, True), ("fireplace_r", fireplace, "r", 3, 1, True),
    ("quest_board_c", quest_board, "c", 1, 2, True), ("quest_board_r", quest_board, "r", 2, 1, True),
    ("bookshelf_c", bookshelf, "c", 1, 2, True), ("bookshelf_r", bookshelf, "r", 2, 1, True),
    ("desk_c", desk, "c", 1, 2, False), ("desk_r", desk, "r", 2, 1, False),
    ("long_table_c", long_table, "c", 1, 3, False), ("long_table_r", long_table, "r", 3, 1, False),
    ("bench_c", bench, "c", 1, 2, False), ("bench_r", bench, "r", 2, 1, False),
    ("weapon_rack_c", weapon_rack, "c", 1, 2, True), ("weapon_rack_r", weapon_rack, "r", 2, 1, True),
    ("small_table", small_table, None, 1, 1, False), ("stool", stool, None, 1, 1, False),
    ("pillar_wood", pillar_wood, None, 1, 1, True), ("potted_plant", potted_plant, None, 1, 1, False),
    ("chest", chest, None, 1, 1, False), ("barrel", barrel, None, 1, 1, False),
    ("crate_stack", crate_stack, None, 1, 1, False), ("sack", sack, None, 1, 1, False),
    ("glow_lantern", glow_lantern, None, 0, 0, False), ("glow_fire", glow_fire, None, 0, 0, False),
]


def build(catalog=CATALOG):
    out = []
    for name, fn, facing, c, r, tall in catalog:
        prop = fn(facing) if facing else fn()
        img = prop.c.image()
        out.append((img, {"name": name, "file": "out/props/%s.png" % name, "width": img.width, "height": img.height,
                          "footprint": {"c": c, "r": r}, "facing": facing, "mount": "floor" if c else "overlay", "collidable": c > 0, "tall": tall,
                          **getattr(prop, "extra", {})}))
    return out
