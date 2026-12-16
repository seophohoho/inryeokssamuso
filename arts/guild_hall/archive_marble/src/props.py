import math

from iso import h2, line, vnoise
from kit import (GOLD, MARBLE, Prop, candle, edged, gold_round, grain, iron_round, marble_round, open_book,
                 round_shade, stack_books, stone, wax_round, wood_round)
from palette import shift
from walls import emblem_star


def frame_panel(w, h, frame, inner, m=3):
    def fn(l, z):
        e = min(l, w - 1 - l, z, h - 1 - z)
        if e < m:
            c = frame if isinstance(frame, str) else frame(l, z)
            if l == 0 or z == h - 1:
                return shift(c, 1)
            if l == w - 1 or z == 0:
                return shift(c, -1)
            return c
        if e == m:
            return shift(frame if isinstance(frame, str) else frame(l, z), -2 if (z == h - 1 - m or l == m) else 1)
        return inner if isinstance(inner, str) else inner(l - m - 1, z - m - 1)

    return fn


def fluted(z0, z1, n=8):
    def fn(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        f = (th * n) % 1
        base = marble_round(nx)
        if z < z0 + 2 or z >= z1 - 2:
            return base
        v = vnoise(th * 30 + z * 0.35, z * 0.5 - th * 14, 8, 21)
        if abs(v - 0.5) < 0.03 and vnoise(th * 12, z * 0.4, 6, 8) > 0.58:
            return shift(base, -1)
        if f < 0.26:
            return shift(base, -2 if nx > -0.3 else -1)
        if f < 0.45 and nx < 0.4:
            return shift(base, 1)
        return base

    return fn


def acanthus(z0, h, gold=False):
    rnd = gold_round if gold else marble_round

    def fn(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        t = (z - z0) / h
        row = 0 if t < 0.5 else 1
        f = abs(((th * 5 + row * 0.5) % 1) - 0.5) * 2
        tt = (t * 2) % 1
        c = rnd(nx)
        if f > 0.92 - tt * 0.5 and tt > 0.12:
            return shift(c, -2)
        if f < 0.16:
            return shift(c, -1)
        if tt > 0.72:
            return "G4" if nx < 0.1 else "G3" if nx < 0.6 else "G2"
        return c

    return fn


def pillar_marble():
    p = Prop(1, 1, 192)
    st = stone("M4", 5)
    p.box(1, 31, 1, 31, 0, 8, stone("M4", 3), edged(30, 8, st), edged(30, 8, st))
    p.box(3, 29, 3, 29, 8, 11, "M4", lambda l, z: "G3" if z == 2 else "G2" if z == 1 else "G1", lambda l, z: "G3" if z == 2 else "G2" if z else "G1")
    p.lathe(16, 16, 11, 15, 16, marble_round, "M5")
    p.lathe(16, 16, 15, 17, 14, lambda nx, z, w: shift(marble_round(nx), -1), "M4")
    p.lathe(16, 16, 17, 20, 15, marble_round, "M5")
    p.lathe(16, 16, 20, 122, 12.5, fluted(20, 122), "M4")
    p.lathe(16, 16, 122, 125, 14, gold_round, "G3")
    p.lathe(16, 16, 125, 151, lambda z: 12.5 + ((z - 125) / 26) ** 2 * 7, acanthus(125, 26), "M4")
    p.box(5, 27, 5, 27, 150, 152, "G3", lambda l, z: ("G1", "G3")[z], lambda l, z: ("G1", "G3")[z])
    p.box(4, 28, 4, 28, 152, 159, abacus_top, edged(24, 7, stone("M4", 8)), edged(24, 7, stone("M4", 9)))
    return p.finish()


def abacus_top(a, b):
    e = min(a, b, 23 - a, 23 - b)
    if e == 0:
        return "M6"
    if e == 3:
        return "M3"
    if e == 4:
        return "M6"
    return stone("M4", 31)(a, b)


def pillar_gold():
    p = Prop(1, 1, 192)
    dark = stone("M1", 14)
    p.box(1, 31, 1, 31, 0, 6, "M1", edged(30, 6, dark), edged(30, 6, dark))
    trim = lambda l, z: ("G1", "G2", "G3")[z]
    p.box(1, 31, 1, 31, 6, 9, "G2", trim, trim)
    p.box(4, 28, 4, 28, 9, 12, "R2", "R2", "R2")
    p.lathe(16, 16, 12, 17, lambda z: 15.5 - abs(z - 14) * 0.6, gold_round, "G3")
    p.lathe(16, 16, 17, 19, 12.5, lambda nx, z, w: shift(gold_round(nx), -1), "G2")
    p.lathe(16, 16, 19, 22, 14, gold_round, "G3")

    def spiral(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        f = (th * 0.9 + (z - 22) / 27.0) % 1
        base = marble_round(nx)
        if f < 0.05 or 0.36 <= f < 0.41:
            return shift(gold_round(nx), -1)
        if f < 0.36:
            g = gold_round(nx)
            k = int((z * 1.0 + th * 9) // 3) % 4
            if 0.17 < f < 0.24:
                return "R3" if k == 0 and nx < 0.3 else ("R2" if k == 0 else shift(g, -1))
            return g
        if 0.41 <= f < 0.47 or f > 0.95:
            return shift(base, -2)
        v = vnoise(th * 26 - z * 0.3, z * 0.6 + th * 10, 7, 44)
        return shift(base, -1) if abs(v - 0.5) < 0.035 and vnoise(th * 12, z * 0.4, 6, 9) > 0.55 else base

    p.lathe(16, 16, 22, 120, 12.5, spiral, "M4")
    p.lathe(16, 16, 120, 124, 14, gold_round, "G3")
    p.lathe(16, 16, 124, 127, 12.5, lambda nx, z, w: "R3" if nx < -0.3 else ("R2" if nx < 0.4 else "R1"), "R2")

    def leaf(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        t = (z - 127) / 24
        f = abs(((th * 6) % 1) - 0.5) * 2
        c = gold_round(nx)
        if f > 0.95 - t * 0.35:
            return "G1" if nx < 0.3 else "W0"
        if f < 0.2:
            return shift(c, -1)
        return shift(c, 1) if t > 0.8 else c

    p.lathe(16, 16, 127, 151, lambda z: 12.5 + ((z - 127) / 24) ** 2 * 7, leaf, "G3")
    p.box(5, 27, 5, 27, 150, 152, "M1", "M1", "M1")

    def top(a, b):
        e = min(a, b, 23 - a, 23 - b)
        if e < 3:
            return "G3" if e else "G4"
        return "G1" if e == 3 else stone("M1", 12)(a, b)

    face = lambda l, z: "G1" if z == 0 else ("G4" if z == 6 else ("G1" if l % 6 == 3 and 2 <= z <= 4 else "G3"))
    p.box(4, 28, 4, 28, 152, 159, top, face, face)
    return p.finish()


def note(l0, z0, w, h, col="M6", pin="R3", kind="text", seed=0):
    def fn(l, z):
        x, y = l - l0, z0 + h - 1 - z
        if 0 <= x < w and 0 <= y < h:
            if x == w // 2 and y == 0:
                return pin
            if x == w - 1 and y == h - 1 or x == w - 2 and y == h - 1:
                return "S3"
            if y == 0:
                return col
            if kind == "text":
                if y == 2 and 2 <= x < w - 2:
                    return "S1"
                if y >= 4 and y % 2 == 0 and 1 <= x < w - 1 - int(h2(y, seed) * 4) and y < h - 2:
                    return "S3"
            if kind == "face":
                cx, cy = w / 2, h * 0.42
                r = math.hypot(x + 0.5 - cx, (y + 0.5 - cy))
                if y >= h - 4:
                    return "R2" if y == h - 3 and 1 < x < w - 2 else col
                if r < 2.2:
                    return "S2" if y < cy - 0.5 else "S4"
                if y > cy + 1 and abs(x + 0.5 - cx) < 3.4:
                    return "S1"
            if kind == "map":
                n = vnoise(x, y, 3, seed)
                if abs(n - 0.5) < 0.07:
                    return "S2"
                if n > 0.66:
                    return "V2"
                if (x, y) == (w - 4, 3) or (x, y) == (w - 5, 4):
                    return "R3"
            if kind == "seal":
                if y == 2 and 1 < x < w - 2:
                    return "S2"
                if y in (4, 6) and 1 <= x < w - 2:
                    return "S3"
                if math.hypot(x + 0.5 - w + 3.5, y + 0.5 - h + 3.5) < 1.8:
                    return "R3" if x < w - 3 else "R2"
            if x == w - 1 or y == h - 1:
                return shift(col, -1)
            return col
        if 1 <= x <= w and 1 <= y <= h:
            return "W0"
        return None

    return fn


def quest_board(facing):
    p = Prop(1, 2, 136, facing, 128) if facing == "c" else Prop(2, 1, 136, facing, 128)
    w1 = grain("W2", 3, vertical=True)
    for l in (3, 54):
        p.box(l, l + 7, 2, 30, 0, 5, grain("W3", 4), edged(7, 5, "W2"), edged(28, 5, grain("W2", 5)))
        p.box(l + 1, l + 6, 7, 13, 5, 74, "W3", edged(5, 69, w1), w1)
        p.box(l + 1, l + 6, 13, 18, 5, 10, "W3", "W2", "W2")
    p.box(8, 56, 8, 22, 16, 19, grain("W3", 8), edged(48, 3, grain("W3", 9)), "W2")
    notes = [
        note(5, 28, 11, 15, "M6", "R3", "face", 1), note(18, 32, 10, 11, "S5", "G3", "text", 2),
        note(30, 29, 14, 13, "S5", "B2", "map", 5), note(4, 11, 9, 14, "S5", "G3", "seal", 4),
        note(15, 13, 12, 16, "M6", "R3", "text", 7), note(29, 12, 9, 14, "M6", "G3", "seal", 6),
        note(40, 10, 8, 16, "S5", "R3", "text", 8), note(25, 8, 7, 7, "M6", "B2", "text", 11),
    ]
    back = grain("W2", 12, plank=8)

    def board(l, z):
        e = min(l, 54 - 1 - l, z, 49 - z)
        if e < 3:
            c = grain("W3", 13)(l, z)
            if e == 0 and (l == 0 or z == 49):
                return "W4"
            return "W2" if e == 2 else c
        if (l < 6 or l > 47) and (z < 6 or z > 43) and e < 5:
            return "G3" if e == 3 else "G2"
        if e == 3 and (z == 46 or l == 3):
            return "W0"
        for n in notes:
            c = n(l, z)
            if c:
                return c
        return back(l, z)

    p.box(5, 59, 9, 14, 22, 72, "W3", board, grain("W2", 15))
    shingle = lambda off: (lambda l, z: "R0" if (l + off) % 5 == 0 else ("R3" if z % 4 == 3 else "R2"))
    tile = lambda off: (lambda l, d: "R0" if (l + off + (d // 4) * 2) % 5 == 0 else ("R1" if d % 4 == 3 else "R2"))
    p.box(0, 64, 2, 21, 72, 76, tile(0), shingle(0), "W2")
    p.box(0, 64, 5, 18, 76, 79, tile(2), shingle(2), "W2")
    p.box(0, 64, 8, 15, 79, 82, tile(1), shingle(1), "W2")
    p.box(0, 64, 10, 13, 82, 84, "G3", "G2", "G2")

    def plaque(l, z):
        s = emblem_star(l + 0.5 - 9, z + 0.5 - 9, 8.2, 5.4, 3)
        r = math.hypot(l + 0.5 - 9, z + 0.5 - 9)
        if r > 9:
            return None
        if r > 7.8:
            return "G3" if l < 9 else "G2"
        return s or ("B1" if l < 9 else "B0")

    p.front(22, 23, 41, 65, 83, plaque)
    p.lathe(16, 15, 19, 25, 2.5, round_shade(["B0", "B1", "B2", "B3"], 0, 3), "OUT")
    for k, l in enumerate((40, 43, 46)):
        p.box(l, l + 3, 10, 21, 19, 22, "S5", lambda x, z: "S4" if (x, z) != (1, 1) else "S1", "S4")
    return p.finish()


def rail(colors):
    return lambda l, z: colors[min(z, len(colors) - 1)]


def reception_counter(facing):
    p = Prop(1, 3, 128, facing) if facing == "c" else Prop(3, 1, 128, facing)
    base = grain("W1", 21)
    p.box(2, 94, 4, 29, 0, 5, "W2", edged(92, 5, base), edged(25, 5, base))
    gw = grain("W3", 22, vertical=True)

    def damask(l, z):
        u, v = (l - 7) % 8, z % 8
        d = abs(u - 3.5) + abs(v - 3.5)
        if d < 1.5:
            return "G3"
        if 3 <= d < 4.2:
            return "R3"
        return "R2"

    panel = frame_panel(20, 25, gw, damask, 3)

    def body(l, z):
        if l < 4 or l >= 84:
            return "G1" if l in (0, 87) else ("G4" if z in (1, 23) else ("G3" if l in (1, 85) else "G2"))
        k = (l - 4) // 20
        x = (l - 4) % 20
        if k == 1 and x == 19 or k == 2 and x == 0:
            pass
        X, Z = l + 0.5 - 44, z + 0.5 - 12.5
        r = math.hypot(X, Z)
        if r < 11.5:
            if r > 10:
                return "G4" if X - Z < -4 else ("G3" if X - Z < 6 else "G1")
            s = emblem_star(X, Z, 9.2, 6, 3.4)
            return s or ("B1" if X - Z < 4 else "B0")
        return panel(x, z)

    end = frame_panel(21, 25, gw, damask, 3)
    p.box(4, 92, 6, 27, 5, 30, None, body, end)
    trim = rail(("G1", "G3", "M4", "M5"))
    veins = stone("M4", 25)

    def slab(l, d):
        e = min(l, 95 - l, d, 27 - d)
        if e == 0:
            return "M6"
        if e == 2:
            return "G2"
        return veins(l, d)

    p.box(0, 96, 2, 30, 30, 34, slab, trim, trim)
    open_book(p, 40, 11, 34, 17, 11, "R2")
    p.lathe(64, 12, 34, 38, 3.4, round_shade(["B0", "B1", "B2", "B3"], 0, 3), "OUT")
    x, y = p.at(64, 12, 38)
    quill = [(0, 0), (1, -1), (1, -2), (2, -3), (2, -4), (3, -5), (3, -6), (4, -7), (4, -8), (5, -9), (5, -10), (6, -11)]
    for i, (dx, dy) in enumerate(quill):
        p.c.put(x + dx, y + dy, "S4" if i < 4 else "M6", 60)
        if 4 <= i < 11:
            p.c.put(x + dx + 1, y + dy, "M5", 60)
            p.c.put(x + dx + 2, y + dy, "M3", 60)
            if i < 9:
                p.c.put(x + dx - 1, y + dy, "M4", 60)
    p.lathe(30, 22, 34, 36, 4.5, gold_round, "G2")
    p.lathe(30, 22, 36, 40, lambda z: 4 - (z - 36) ** 2 * 0.16, gold_round, "G4")
    p.lathe(30, 22, 40, 42, 1, gold_round, "G4")
    stack_books(p, 72, 8, 34, [(14, 11, 4, "B1", 0), (12, 10, 3, "R2", 1), (13, 10, 4, "V1", 0)])
    for i in range(4):
        p.box(8 + i % 2, 19 + i % 2, 10, 20, 34 + i, 35 + i, "S5" if i < 3 else (lambda l, d: "!S3" if d % 2 == 0 and 1 < l < 9 and d > 1 else "!M6"), "S5", "S4")
    candle(p, 24, 9, 34, 7)
    return p.finish()


def turned_leg(p, l, d, h):
    p.box(l - 3, l + 3, d - 3, d + 3, 0, 4, "W3", "W2", "W2")
    p.lathe(l, d, 4, h, lambda z: 3.2 + 1.2 * math.sin((z - 4) / (h - 4) * math.pi * 2.2) ** 2, wood_round)


def plate(p, l, d, z, food):
    p.lathe(l, d, z, z + 1, 7.5, lambda nx, zz, w: "M3" if nx < 0.3 else "M2",
            lambda nx, ny, zz: ("M6" if nx + ny < -0.5 else "M5") if math.hypot(nx, ny) > 0.72 else "M4")
    if food == "bread":
        p.lathe(l, d, z + 1, z + 5, lambda q: 5 - (q - z - 1) ** 2 * 0.28, round_shade(["W1", "W2", "W3", "W4"], 0.4, 3), "W4")
    elif food == "grapes":
        for dx, dd, zz, c in ((-2, 0, 1, "P1"), (2, 1, 1, "P1"), (0, 2, 1, "P2"), (0, 0, 3, "P2")):
            p.lathe(l + dx, d + dd, z + zz, z + zz + 3, 2.2, round_shade(["B0", "P1", "P2", "B3"], 0, 2.4), c)
    elif food == "cheese":
        p.box(l - 4, l + 4, d - 3, d + 3, z + 1, z + 5, "G3", lambda x, zz: "G2" if (x, zz) in ((2, 1), (5, 2)) else "G3", "G3")


def mug(p, l, d, z):
    p.lathe(l, d, z, z + 7, 3, lambda nx, zz, w: "G2" if zz in (z + 1, z + 5) and nx < 0.5 else wood_round(nx), "M6")


def long_table(facing):
    p = Prop(1, 3, 120, facing) if facing == "c" else Prop(3, 1, 120, facing)
    for l in (6, 90):
        for d in (6, 26):
            turned_leg(p, l, d, 23)
    p.box(8, 88, 14, 18, 6, 10, grain("W2", 33), grain("W2", 34), "W2")
    p.box(4, 8, 8, 24, 6, 10, "W3", "W2", "W2")
    p.box(88, 92, 8, 24, 6, 10, "W3", "W2", "W2")
    p.box(4, 92, 5, 27, 18, 23, None, edged(88, 5, grain("W1", 31)), edged(22, 5, grain("W1", 32)))
    planks = grain("W3", 36, plank=7)

    def top(l, d):
        if 9 <= d <= 18:
            if d in (9, 18):
                return "!G2" if (l // 2) % 2 else "!G3"
            if d in (10, 17):
                return "!R1"
            u = abs((l % 16) - 7.5) + abs(d - 13.5)
            return "!G3" if u < 1.5 else ("!R1" if 3.5 <= u < 4.6 else ("!R3" if h2(l // 2, d, 4) > 0.93 else "!R2"))
        if l in (0, 95) or d in (0, 27):
            return "W4"
        if l in (6, 89):
            return "W1"
        return planks(l, d)

    edge = lambda l, z: ("W1", "W2", "W3", "W4")[z] if h2(l // 5, z, 8) < 0.9 else "W2"
    p.box(0, 96, 2, 30, 23, 27, top, edge, edge)

    def drape(d, z):
        if z < 2:
            return "G3" if d % 2 == 0 else "G1"
        if z == 2 or d in (0, 9):
            return "G3"
        return "R2" if d % 4 else "R1"

    if facing == "r":
        p.c.right(96.5, 11, 21, 13, 27, drape)
    else:
        p.c.left(96.5, 11, 21, 13, 27, drape)
    plate(p, 14, 22, 27, "bread")
    mug(p, 23, 24, 27)
    plate(p, 38, 8, 27, "cheese")
    mug(p, 28, 7, 27)
    plate(p, 50, 23, 27, "grapes")
    mug(p, 60, 24, 27)
    plate(p, 76, 22, 27, "bread")
    mug(p, 70, 7, 27)
    plate(p, 82, 8, 27, "grapes")
    candle(p, 32, 14, 27, 8)
    candle(p, 64, 14, 27, 8)
    open_book(p, 42, 12, 27, 11, 7, "B1")
    return p.finish()


def bench(facing):
    p = Prop(1, 2, 88, facing) if facing == "c" else Prop(2, 1, 88, facing)
    slat = grain("W3", 41, plank=0)
    p.box(5, 59, 4, 8, 14, 35, "W4", edged(54, 21, lambda l, z: "W1" if l % 9 == 0 or z == 5 or z == 16 else grain("W2", 42, vertical=True)(l, z)), "W2")
    p.box(4, 60, 3, 9, 34, 37, grain("W3", 44), edged(56, 3, "W3"), "W3")
    p.box(5, 59, 8, 26, 10, 13, slat, edged(54, 3, grain("W3", 45)), "W2")
    cushion = lambda l, d: "R1" if l % 18 == 0 else ("G3" if d in (0, 15) else ("R3" if h2(l // 3, d // 2, 4) > 0.85 else "R2"))
    p.box(6, 58, 9, 25, 13, 16, cushion, lambda l, z: "R1" if l % 18 == 0 else ("G2" if z == 0 else "R2"), "R2")
    for l in (1, 58):
        side = grain("W2", 46 + l, vertical=True)

        def end(d, z):
            if z in (0, 1):
                return "W1"
            if d in (2, 20) or z == 19 and 2 < d < 20:
                return "W1"
            X, Z = d + 0.5 - 12, z + 0.5 - 11
            s = math.hypot(X, Z)
            if s < 4.4:
                return "G3" if s > 3 else ("R2" if s < 1.6 else "W1")
            return side(d, z)

        p.box(l, l + 5, 3, 28, 0, 21, "W4", edged(5, 21, side), end)
        p.box(l, l + 5, 2, 9, 21, 39, "W3", edged(5, 18, side), edged(7, 18, side))
        p.box(l - 1, l + 6, 9, 29, 20, 23, "W4", edged(7, 3, "W3"), edged(20, 3, "W3"))
        p.lathe(l + 2.5, 5.5, 39, 44, lambda z: 3.6 - abs(z - 41) * 0.8, gold_round, "G4")
    return p.finish()


BOOK_COLORS = ("R2", "B1", "V1", "W2", "R1", "P1", "B2", "V2", "G2", "S3", "R3")


def shelf_row(seed, width, height, extras=()):
    import random
    rnd = random.Random(seed)
    cols = []
    l = 0
    while l < width:
        ex = next((e for e in extras if e[0] <= l < e[0] + e[1]), None)
        if ex:
            for k in range(ex[1]):
                if l < width:
                    cols.append(("item", ex[2], k, ex[1]))
                    l += 1
            continue
        w = rnd.choice((2, 3, 3, 4, 4, 5))
        h = rnd.randint(height - 6, height - 2)
        col = rnd.choice(BOOK_COLORS)
        band = rnd.choice((None, 2, 3, None))
        for k in range(min(w, width - l)):
            cols.append(("book", col, k, w, h, band))
            l += 1

    def fn(l, z):
        c = cols[min(l, width - 1)]
        if c[0] == "item":
            return item_px(c[1], c[2], z, c[3], height)
        _, col, k, w, h, band = c
        if z >= h:
            return "W0"
        if z == h - 1:
            return shift(col, 1)
        if band and (z == band or z == h - 1 - band):
            return "G3" if k < w - 1 else "G1"
        if k == 0:
            return shift(col, 1)
        if k == w - 1:
            return shift(col, -1)
        if w >= 4 and z == h // 2 and 0 < k < w - 1:
            return "G4"
        return col

    return fn


SKULL = [".aaaaa.", "aaaaaab", "aooaoob", "aooaoob", ".aabab.", ".ababa.", "..aba.."]
POTION = ["..w..", "..s..", "..s..", ".sss.", "srrrs", "srhrs", "srrrs", ".sss."]
ORB = ["..bbb..", ".bhbbc.", ".hbbbc.", ".bbbcc.", "..bcc..", "..ggg..", ".ggggg."]


def item_px(kind, k, z, w, height):
    if kind == "scrolls":
        row = z // 4
        off = (k + row * 2) % 4
        if z >= 12 - row or k >= w - row or row > 2:
            return "W0"
        if off == 0 or z % 4 == 3:
            return "W0" if off == 0 and z % 4 == 3 else "S4"
        return "S1" if (off, z % 4) == (2, 1) else "S5"
    art, key = {
        "skull": (SKULL, {"a": "M6", "b": "S4", "o": "OUT"}),
        "potion": (POTION, {"w": "W3", "s": "M4", "r": "V2", "h": "V3"}),
        "orb": (ORB, {"b": "B2", "h": "B3", "c": "B1", "g": "G3"}),
    }[kind]
    y = len(art) - 1 - z
    x = k - (w - len(art[0])) // 2
    if 0 <= y < len(art) and 0 <= x < len(art[0]) and art[y][x] in key:
        return key[art[y][x]]
    return "W0"


def bookshelf(facing):
    p = Prop(1, 2, 136, facing) if facing == "c" else Prop(2, 1, 136, facing)
    vert = grain("W2", 51, vertical=True)
    rows = [
        (6, 16, shelf_row(3, 52, 14, ((34, 14, "scrolls"),))),
        (24, 16, shelf_row(9, 52, 14, ((4, 9, "skull"),))),
        (42, 15, shelf_row(14, 52, 13, ((30, 7, "potion"), (37, 7, "potion")))),
        (59, 14, shelf_row(22, 52, 12, ((12, 9, "orb"),))),
    ]

    def front(l, z):
        if z < 5:
            return "W1" if z < 1 else ("W3" if z == 4 else "W2")
        if l < 4 or l >= 56:
            x = l if l < 4 else l - 56
            if z % 18 == 5:
                return "G3"
            return ("W4", "W3", "W2", "W1")[x]
        for z0, h, fn in rows:
            if z0 <= z < z0 + h:
                c = fn(l - 4, z - z0)
                if z >= z0 + h - 2:
                    return "W0"
                if l == 4 and c != "W0":
                    return shift(c, -1)
                return c
        return "W4" if (z + 1) in [r[0] for r in rows] else "W2"

    side = frame_panel(21, 76, vert, grain("W1", 54, vertical=True), 3)
    p.box(2, 62, 3, 24, 0, 76, None, front, side)
    crown = rail(("W1", "G3", "G2", "W3", "W4"))
    p.box(0, 64, 2, 26, 75, 80, edged(64, 24, grain("W3", 55)), crown, crown)

    def crest(l, z):
        h = 8 - abs(l + 0.5 - 12) * 0.55
        if z > h:
            return None
        s = math.hypot(l + 0.5 - 12, (z + 0.5 - 3.5))
        if s < 2.6:
            return "R3" if l < 12 else "R2"
        return "G4" if z > h - 1.4 else ("G1" if s < 3.6 else "G3")

    p.front(25, 20, 44, 80, 89, crest)
    stack_books(p, 47, 8, 80, [(12, 10, 3, "R2", 0), (10, 9, 3, "B1", 1)])
    for l in (6, 9):
        p.box(l, l + 3, 6, 20, 80, 83, "S5", lambda x, z: "S4" if (x, z) != (1, 1) else "S1", "S4")
    return p.finish()


def curve(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]
        q = (round(x), round(y))
        if not out or out[-1] != q:
            if out:
                out.extend(line(*out[-1], *q)[1:])
            else:
                out.append(q)
    return out


def candelabra():
    p = Prop(1, 1, 128)
    c = p.c
    p.box(2, 30, 2, 30, 0, 4, stone("M4", 61), edged(28, 4, "M4"), edged(28, 4, "M4"))
    p.box(6, 26, 6, 26, 4, 7, "G3", rail(("G1", "G3", "G3")), rail(("G1", "G3", "G3")))
    p.lathe(16, 16, 7, 15, lambda z: 10 - (z - 7) * 0.95, gold_round, "G3")
    p.lathe(16, 16, 15, 66, lambda z: 2.2 + (2.6 if 26 <= z < 31 else 0) + (3.4 if 50 <= z < 56 else 0) + (1.2 if z in (25, 31, 49, 56) else 0), gold_round, "G3")
    cx, cy = 32, p.c.oy + 16
    ends = [(-22, 62, 0), (22, 62, 0), (-12, 60, 5), (12, 60, 5)]
    for dx, z, dy in ends:
        top = (cx + dx, cy + dy - z)
        pts = curve((cx + (1 if dx > 0 else -1), cy - 46), (cx + dx * 1.05, cy + dy - 40), top)
        for x, y in pts:
            c.put(x + 1, y, "G1", 90 + dy)
            c.put(x, y + 1, "G1", 90 + dy)
        for x, y in pts:
            c.put(x, y, "G3" if dx < 0 else "G2", 90.1 + dy)
            c.put(x - 1, y, "G4" if dx < 0 else "G3", 90.1 + dy)
    spots = [(0, 68, 0)] + ends
    for dx, z, dy in sorted(spots, key=lambda s: s[2]):
        x, y = cx + dx, cy + dy - z
        for i in range(-4, 4):
            c.put(x + i, y, ("G3", "G4", "G4", "G3", "G3", "G2", "G2", "G1")[i + 4], 100 + dy)
            if -3 <= i < 3:
                c.put(x + i, y + 1, "G2" if i < 0 else "G1", 100 + dy)
            if -2 <= i < 2:
                c.put(x + i, y + 2, "G2" if i < 0 else "G1", 100 + dy)
        h = 12 if dx == 0 else 9
        for j in range(1, h + 1):
            for i, col in ((-2, "M6"), (-1, "M6"), (0, "S5"), (1, "S4")):
                c.put(x + i, y - j, col, 100 + dy)
        c.put(x - 2, y - h + 1, "S5", 100 + dy)
        c.put(x - 3, y - h + 3, "M6", 100 + dy)
        p.flames.append((x - (0 if dx else 0), y - h - 1, "m"))
    return p.finish(crease=-1, outer=True)


def potted_fern():
    p = Prop(1, 1, 104)
    p.box(3, 29, 3, 29, 0, 4, stone("M4", 63), edged(26, 4, "M4"), edged(26, 4, "M4"))
    glaze = round_shade(["B0", "B1", "B2", "B3"], 0, 2.5, 1)

    def urn(nx, z, w):
        if z in (7, 23, 24):
            return gold_round(nx)
        if 13 <= z <= 17:
            th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
            f = abs(((th * 6) % 1) - 0.5) * 2
            if abs(f - abs(z - 15) / 3) < 0.3:
                return "M6" if nx < 0 else "M4"
        return glaze(nx)

    def width(z):
        if z < 8:
            return 9 - (z - 4) * 0.6
        if z < 22:
            return 7 + 7 * math.sin((z - 7) / 15 * math.pi * 0.62)
        return 14.5 if z >= 23 else 13

    p.lathe(16, 16, 4, 25, width, urn, "W0")
    cx, cy = 32, p.c.oy + 16 - 25
    fronds = [
        (-7, -43, 0, 4), (8, -45, 0, 4), (-18, -38, 0, 4), (19, -36, 0, 4),
        (-25, -23, 1, 5), (25, -24, 1, 5), (-13, -33, 1, 5), (13, -34, 1, 5), (0, -42, 1, 5),
        (-27, -5, 2, 5), (27, -6, 2, 5), (-18, 6, 2, 5), (17, 7, 2, 5), (-7, -22, 2, 4), (8, -20, 2, 4), (0, 8, 2, 5),
    ]
    tones = [("V0", "V0", "V1"), ("V0", "V1", "V2"), ("V1", "V2", "V3")]
    for i, (dx, dy, t, wide) in enumerate(fronds):
        lo, mid, hi = tones[t]
        top = min(dy - 6, -18) - (8 if t == 2 else 2)
        pts = curve((cx + (1 if dx > 0 else -1) * 2, cy), (cx + dx * 0.5, cy + top), (cx + dx, cy + dy), 40)
        n = len(pts)
        z = 100 + t * 10 + i * 0.1
        for k, (x, y) in enumerate(pts):
            f = k / (n - 1)
            px, py = pts[min(n - 1, k + 3)]
            qx, qy = pts[max(0, k - 3)]
            tx, ty = px - qx, py - qy
            m = math.hypot(tx, ty) or 1
            tx, ty = tx / m, ty / m
            r = wide * math.sin(min(1.0, f * 1.6) * math.pi / 2) * (1 - f ** 3) if f > 0.12 else 0
            notch = k % 4
            r = r - (2 if notch == 0 else 0)
            for s in (-1, 1):
                ux, uy = -ty * s, tx * s
                lit = uy < -0.25 or (abs(uy) <= 0.25 and ux < 0)
                q = 0.5
                while q <= r:
                    X, Y = round(x + ux * q + tx * q * 0.6), round(y + uy * q + ty * q * 0.6)
                    col = lo if notch == 0 else ((hi if notch == 2 and q > 1 else mid) if lit else (mid if notch == 2 else lo))
                    p.c.put(X, Y, col, z)
                    q += 0.5
        for k, (x, y) in enumerate(pts):
            p.c.put(x, y, hi if k % 3 else mid, z + 0.05)
    return p.finish(gap=7, crease=-1, outer=True)


def altar():
    p = Prop(3, 2, 176, "r")
    st = stone("M4", 71)

    def step(w):
        return lambda l, z: "G3" if z == 4 else ("M6" if z == 5 else ("M2" if z == 0 else ("M2" if l % 24 == 0 else st(l, z))))

    def carpet_top(x0, x1, inner):
        def fn(l, d):
            if x0 <= l < x1:
                e = min(l - x0, x1 - 1 - l)
                if e == 0:
                    return "!G2"
                if e == 1:
                    return "!G3"
                if e == 2:
                    return "!R1"
                return "!R3" if (l + d) % 8 == 0 else "!R2"
            return inner(l, d)
        return fn

    def carpet_front(x0, x1, inner):
        def fn(l, z):
            if x0 <= l < x1:
                e = min(l - x0, x1 - 1 - l)
                return "G1" if e == 0 else ("G3" if e == 1 else ("R1" if z < 5 else "R2"))
            return inner(l, z)
        return fn

    p.box(1, 95, 1, 63, 0, 6, carpet_top(33, 61, stone("M4", 72)), carpet_front(33, 61, step(94)), step(62))
    p.box(9, 87, 1, 53, 6, 12, carpet_top(25, 53, stone("M4", 73)), carpet_front(25, 53, step(78)), step(52))

    def reredos(l, z):
        for cx, half, spring, kind in ((33, 14, 60, "mid"), (10, 9, 42, "side"), (56, 9, 42, "side")):
            x = l + 0.5 - cx
            rad = half * 2 * 0.95
            off = rad - half

            def inside(m):
                h, r = half - m, rad - m
                if z < spring:
                    return abs(x) < h and z >= m
                return (abs(x) + off) ** 2 + (z + 0.5 - spring) ** 2 < r * r

            if inside(0):
                if not inside(1.2):
                    return "G4" if x < 0 or z > spring + 8 else "G2"
                if not inside(2.4):
                    return "G3" if x < 0 else "G1"
                if not inside(3.4):
                    return "OUT"
                if kind == "mid":
                    X, Y = x, z + 0.5 - 62
                    r = math.hypot(X, Y)
                    s = emblem_star(X, Y, 10, 6.6, 3.8)
                    if s:
                        return s
                    ray = int((math.atan2(Y, X) / math.pi + 1) * 12) % 2
                    if ray and r < 17:
                        return "B2"
                    if r > 15 and h2(l, z, 3) > 0.9:
                        return "G4"
                    return "B1" if r < 15 else "B0"
                u = (l + z) % 7
                v = (l - z) % 7
                if u == 0 or v == 0:
                    return "G2"
                return "R2" if (u, v) != (3, 3) else "G3"
        if z < 46:
            if z >= 43:
                return "G3" if z == 44 else "G1"
            return "M4" if l % 23 else "M2"
        return None

    def rim(l, z):
        return "M4" if reredos(l, z) else None

    for d in range(4, 9):
        p.front(d, 15, 81, 12, 110, rim, -1)
    p.front(9, 15, 81, 12, 110, reredos)
    p.c.right(81, 4, 9, 12, 58, lambda b, z: "G3" if z >= 43 else "M4")
    for l, z in ((48, 93), (25, 68), (71, 68)):
        p.lathe(l, 8, z, z + 6, lambda q: 2.6 - abs(q - z - 2) * 0.5, gold_round, "G4")

    def frontal(l, z):
        if 17 <= l < 39:
            x = l - 17
            if z < 3:
                return "G3" if x % 2 == 0 else "G1"
            if z == 3 or x in (0, 21):
                return "G3"
            if z == 4 or x in (1, 20):
                return "R0"
            s = emblem_star(x + 0.5 - 11, z + 0.5 - 16, 9, 6, 3.2)
            fold = h2(x // 3, 1, 5)
            return s or ("R3" if fold > 0.8 else "R2")
        k = l if l < 17 else l - 39
        x = k - 8
        if z < 3 or z > 25:
            return "M5" if z in (2, 29) else "M4"
        if abs(x + 0.5) < 5.5 and z < 17 or math.hypot(x + 0.5, z - 16.5) < 5.5:
            if abs(x + 0.5) > 4 and z < 17 or z >= 17 and math.hypot(x + 0.5, z - 16.5) > 4:
                return "G3" if x < 0 else "G2"
            return "M1" if x < 1 else "M2"
        return st(l, z)

    p.box(20, 76, 14, 40, 12, 42, None, frontal, frame_panel(26, 30, "M4", stone("M4", 76), 3))

    def mensa(l, d):
        if 18 <= l < 42:
            e = min(l - 18, 41 - l)
            return "!G3" if e == 0 else ("!R1" if e == 1 else ("!R3" if (l * 3 + d) % 11 == 0 else "!R2"))
        e = min(l, 61 - l, d, 31 - d)
        return "M6" if e == 0 else stone("M4", 77)(l, d)

    def mensa_front(l, z):
        if 18 <= l < 42:
            return "G3" if l in (18, 41) else "R2"
        return ("G1", "G3", "M4", "M5")[z]

    p.box(17, 79, 11, 43, 42, 46, mensa, mensa_front, rail(("G1", "G3", "M4", "M5")))
    open_book(p, 41, 28, 46, 15, 10, "B1")
    for l in (24, 72):
        p.lathe(l, 20, 46, 48, 5, gold_round, "G3")
        p.lathe(l, 20, 48, 58, lambda z: 1.6 + (1.6 if z in (52, 53) else 0), gold_round)
        p.lathe(l, 20, 58, 60, 4, gold_round, "G2")
        p.lathe(l, 20, 60, 70, 2.1, wax_round, "M6")
        p.flame(l, 20, 71, "m")
    for l, h in ((32, 6), (64, 6)):
        candle(p, l, 34, 46, h, False)
    p.lathe(48, 19, 46, 48, 4.5, gold_round, "G3")
    p.lathe(48, 19, 48, 52, 1.4, gold_round)
    p.lathe(48, 19, 52, 59, lambda z: 2.4 + (z - 52) ** 0.7 * 0.9, gold_round, lambda nx, ny, z: "R2" if math.hypot(nx, ny) < 0.75 else "G4")
    return p.finish()


def chest():
    p = Prop(1, 1, 80, "r")
    pl = grain("W2", 81, plank=5)

    def strap(l, n):
        return l < 3 or l >= n - 3

    def front(l, z):
        if strap(l, 26) or z < 2:
            if (l in (1, 24)) and z % 4 == 2:
                return "G4"
            return "G1" if l in (2, 25) or z == 0 else "G3"
        return pl(l, z)

    def side(d, z):
        if d < 2 or d >= 20 or z < 2:
            return "G2" if z else "G1"
        return pl(d, z)

    p.box(3, 29, 6, 28, 0, 13, None, front, side)
    p.box(2, 30, 5, 29, 13, 15, "G3", lambda l, z: "G4" if z else "G2", lambda l, z: "G3" if z else "G1")
    for z in range(15, 27):
        t = (z - 15) / 12
        h = 11.5 * math.sqrt(max(0, 1 - t * t))
        t2 = (z - 14) / 12
        sh = 1 if t > 0.55 else 0

        def lid(l, zz, z=z, sh=sh):
            if strap(l, 26) or 11 <= l < 15:
                return shift("G3" if l not in (2, 25, 14) else "G1", sh)
            c = "W2" if (z - 15) % 4 else "W1"
            return shift(c, sh if h2(l // 4, z, 7) < 0.8 else sh - 1)

        def lid_top(l, d, z=z):
            if strap(l, 26) or 11 <= l < 15:
                return "G3" if l not in (2, 25, 14) else "G2"
            return "W3" if h2(l // 5, z, 3) < 0.75 else "W2"

        p.box(3, 29, 17 - h, 17 + h, z, z + 1, lid_top, lid, lambda d, zz: "W2" if d % 5 else "W1")

    def lock(l, z):
        if l in (0, 7) or z in (0, 8):
            return "G1" if l == 7 or z == 0 else "G4"
        if 3 <= l <= 4 and 2 <= z <= 5:
            return "OUT"
        return "G3"

    p.front(30, 12, 20, 8, 17, lock)
    return p.finish()


def barrel():
    p = Prop(1, 1, 80)
    p.box(4, 28, 4, 28, 0, 3, lambda a, b: "W1" if a % 6 == 5 else grain("W2", 91, vertical=True)(a, b), lambda l, z: "W1" if l % 6 == 5 else "W2", grain("W2", 92))

    def stave(nx, z, w):
        th = math.asin(max(-1, min(1, nx))) / math.pi + 0.5
        if z in (7, 8, 9, 31, 32, 33):
            if z in (9, 33):
                return shift(iron_round(nx), 1)
            return iron_round(nx) if (int(th * 12) % 4 or z not in (8, 32)) else "M4"
        f = (th * 9) % 1
        c = wood_round(nx)
        if z in (6, 30):
            return shift(c, -1)
        if f < 0.16:
            return shift(c, -1)
        if vnoise(th * 40, z * 0.3, 2, 17) > 0.74:
            return shift(c, 1)
        return c

    def lid(nx, ny, z):
        r = math.hypot(nx, ny)
        if r > 0.82:
            return "W4" if nx + ny < 0 else "W3"
        if r > 0.72:
            return "W0" if nx + ny < 0.2 else "W1"
        u = int((nx - ny + 2) * 3.2)
        e = ((nx - ny + 2) * 3.2) % 1
        if abs(nx - 0.1) < 0.1 and abs(ny + 0.1) < 0.2:
            return "W1"
        return "W2" if e < 0.14 else ("W3" if u % 2 else "W4")

    p.lathe(16, 16, 3, 39, lambda z: 13.8 + 3.8 * (1 - ((z - 20.5) / 18) ** 2), stave, lid)
    return p.finish()


def crate_face(n, h, seed):
    g = grain("W3", seed, plank=6)

    def fn(l, z):
        e = min(l, n - 1 - l, z, h - 1 - z)
        if e < 3:
            if (l in (1, n - 2)) and (z in (1, h - 2)):
                return "M3"
            if l == 0 or z == h - 1:
                return "W4"
            if e == 2:
                return "W1" if l == n - 3 or z == 2 else "W2"
            return "W3"
        x, y = l - 3, z - 3
        k = x * (h - 6) / (n - 6) - y
        if abs(k) < 2.4:
            return "W4" if k < -1.2 else "W3"
        if 2.4 <= k < 3.6:
            return "W0"
        return shift(g(l, z), -1)

    return fn


def crate_top(n, seed):
    g = grain("W3", seed, plank=6)

    def fn(a, b):
        e = min(a, b, n - 1 - a, n - 1 - b)
        if e < 3:
            return "W4" if e == 0 else ("W2" if e == 2 else "W3")
        return shift(g(a, b), -1)

    return fn


def crate_stack():
    p = Prop(1, 1, 88)
    p.box(2, 30, 2, 30, 0, 24, crate_top(28, 101), crate_face(28, 24, 102), crate_face(28, 24, 103))
    p.box(3, 22, 4, 23, 24, 42, crate_top(19, 104), crate_face(19, 18, 105), crate_face(19, 18, 106))
    sack = round_shade(["S1", "S2", "S3", "S4", "S5", "M6"], 0.8, 4.6)

    def sw(z):
        return (5.8, 6.8, 7.2, 7.2, 6.8, 6, 5, 3.6, 2.6, 2.4, 3.2, 3.8)[z - 24]

    p.lathe(23, 25, 24, 36, sw, lambda nx, z, w: ("R3" if nx < 0 else "R2") if z in (32, 33) else sack(nx), "W2")
    return p.finish()


class Figure:
    def __init__(self, canvas):
        self.c = canvas
        self.z = 300

    def part(self, pts, edge="M0"):
        self.z += 1
        if edge:
            for x, y in pts:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if (x + dx, y + dy) not in pts:
                        self.c.put(x + dx, y + dy, edge, self.z)
        for (x, y), col in pts.items():
            self.c.put(x, y, col, self.z + 0.5)

    def roll(self, y0, y1, width, fn, cx=32, edge="M0"):
        pts = {}
        for y in range(y0, y1):
            w = width(y)
            for x in range(math.floor(cx - w), math.ceil(cx + w)):
                dx = x + 0.5 - cx
                if abs(dx) < w:
                    pts[(x, y)] = fn(dx / w, y, x)
        self.part(pts, edge)

    def ellipse(self, cx, cy, rx, ry, fn, edge="M0"):
        self.roll(math.floor(cy - ry), math.ceil(cy + ry), lambda y: rx * math.sqrt(max(0, 1 - ((y + 0.5 - cy) / ry) ** 2)),
                  lambda nx, y, x: fn((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry), cx, edge)

    def capsule(self, x0, y0, x1, y1, r0, r1, dim=0, edge="M0"):
        pts = {}
        vx, vy = x1 - x0, y1 - y0
        n = vx * vx + vy * vy
        for y in range(math.floor(min(y0, y1) - 8), math.ceil(max(y0, y1) + 8)):
            for x in range(math.floor(min(x0, x1) - 8), math.ceil(max(x0, x1) + 8)):
                px, py = x + 0.5 - x0, y + 0.5 - y0
                t = max(0.0, min(1.0, (px * vx + py * vy) / n))
                r = r0 + (r1 - r0) * t
                qx, qy = px - vx * t, py - vy * t
                d = math.hypot(qx, qy)
                if d < r:
                    lum = (-qx * 0.8 - qy * 0.6) / r
                    i = 3 + (2 if lum > 0.5 else 1 if lum > 0 else 0 if lum > -0.45 else -1) + dim
                    pts[(x, y)] = MARBLE[max(0, min(5, i))]
        self.part(pts, edge)


def statue_wing(side):
    pts = {}
    tops = ((0, 46), (3, 34), (7, 26), (11, 25), (15, 31), (19, 42), (24, 58))
    for k in range(25):
        a = next(i for i in range(len(tops) - 1) if tops[i][0] <= k <= tops[i + 1][0])
        (k0, y0), (k1, y1) = tops[a], tops[a + 1]
        top = y0 + (y1 - y0) * (k - k0) / (k1 - k0)
        for y in range(round(top), 124):
            u = k - (y - 60) * 0.075 if y > 60 else k
            f = int(math.floor(u / 4))
            g = (u / 4) % 1
            tip = 92 + f * 6.5 - ((g - 0.45) * 2) ** 2 * 5
            if y > tip:
                continue
            d = y - top
            if d < 2:
                col = 5
            elif d < 30:
                row = int(d // 8)
                h = (k + row * 2.5) % 5
                low = d % 8 > 6.2 - abs(h - 2.5) * 0.9
                col = 2 if low else (5 if d % 8 < 2 and h < 3 else 4)
            else:
                col = 2 if g < 0.22 else (5 if g < 0.5 else 4)
                if d < 33:
                    col = 2
                if f <= 0:
                    col -= 1 if g > 0.5 else 0
            if side > 0:
                col -= 1
            x = 5 + k if side < 0 else 58 - k
            pts[(x, y)] = MARBLE[max(0, min(5, col))]
    return pts


def guardian_statue():
    p = Prop(1, 1, 192)
    st = stone("M4", 111)
    p.box(1, 31, 1, 31, 0, 6, stone("M4", 112), edged(30, 6, st), edged(30, 6, st))
    trim = rail(("G1", "G3"))
    p.box(3, 29, 3, 29, 6, 8, "M5", trim, trim)

    def face(l, z):
        e = min(l, 23 - l, z, 27 - z)
        if e == 2:
            return "G3" if l == 2 or z == 25 else "G2"
        if e < 2:
            return st(l, z)
        s = emblem_star(l + 0.5 - 12, z + 0.5 - 14, 8, 5.4, 3)
        if s:
            return s
        return "M1" if e == 3 and (l == 3 or z == 24) else "M2"

    p.box(4, 28, 4, 28, 8, 36, None, face, face)
    p.box(3, 29, 3, 29, 36, 38, "M4", trim, trim)
    p.box(2, 30, 2, 30, 38, 43, stone("M4", 114), edged(28, 5, st), edged(28, 5, st))
    f = Figure(p.c)
    f.part(statue_wing(-1))
    f.part(statue_wing(1))
    ring = {}
    for y in range(28, 60):
        for x in range(16, 48):
            r = math.hypot(x + 0.5 - 32, y + 0.5 - 43)
            if 10.6 < r < 13.4:
                a = math.atan2(y + 0.5 - 43, x + 0.5 - 32)
                ring[(x, y)] = "G4" if r > 12 and a < -0.9 else ("G3" if x < 36 else "G2")
    f.part(ring, "W0")

    def robe(nx, y, x):
        t = (y - 84) / 50
        if y >= 131:
            return "G2" if nx > 0.2 else "G3"
        if y == 130:
            return "M1"
        w = math.sin(nx * 7.5 + 0.9 + t * 0.6) + 0.35 * math.sin(nx * 15 + 2)
        c = marble_round(nx * 0.95)
        if w < -0.75:
            return shift(c, -2)
        if w < -0.25:
            return shift(c, -1)
        if w > 0.85 and nx < 0.5:
            return shift(c, 1)
        return c

    f.roll(84, 134, lambda y: 9 + 8.5 * ((y - 84) / 50) ** 0.9, robe)

    def tabard(nx, y, x):
        if abs(nx) > 0.72:
            return "G3" if nx < 0 else "G2"
        return "M5" if nx < -0.1 else ("M4" if nx < 0.4 else "M3")

    f.roll(86, 124, lambda y: 5 + (y - 86) * 0.05 - max(0, y - 118) * 0.9, tabard, edge="M1")

    def torso(nx, y, x):
        if y >= 84:
            return "G4" if y == 84 and nx < 0 else ("G3" if nx < 0.3 else "G2")
        c = marble_round(nx * 0.95)
        if y in (72, 73) and abs(nx) > 0.12:
            return shift(c, -1 if y == 73 else 0)
        if y in (77, 80):
            return shift(c, -1)
        return c

    f.roll(57, 88, lambda y: 8 + 3.5 * math.sin(min(1, (y - 55) / 12) * math.pi / 2) - max(0, y - 68) * 0.17, torso)
    f.ellipse(32, 68, 3, 3, lambda a, b: "M6" if a < -0.2 and b < -0.3 else ("R3" if a + b < 0.3 else "R2"), "G2")

    def ball(dim):
        def fn(a, b):
            if b > 0.62:
                return "G3" if a < 0.1 else "G2"
            t = -a * 0.75 - b * 0.65
            i = 3 + (2 if t > 0.45 else 1 if t > 0 else 0 if t > -0.4 else -1) + dim
            return MARBLE[max(0, min(5, i))]
        return fn

    blade = {}
    for y in range(90, 136):
        h = 2.6 if y < 130 else (136 - y) * 0.43
        for x in range(28, 36):
            dx = x + 0.5 - 32
            if abs(dx) < h:
                blade[(x, y)] = "M6" if dx < -1 else ("M4" if dx < 0 else ("M2" if dx < 1 else "M3"))
    f.part(blade)
    f.capsule(19.5, 66, 19, 79, 4.2, 3.8)
    f.capsule(44.5, 66, 45, 79, 4.2, 3.8, -1)
    f.capsule(19.5, 80, 29, 86, 3.6, 3)
    f.capsule(44.5, 80, 35, 86, 3.6, 3, -1)
    f.ellipse(20.5, 63, 6, 5.6, ball(0))
    f.ellipse(43.5, 63, 6, 5.6, ball(-1))
    guard = {}
    for x in range(23, 41):
        for y in (90, 91, 92):
            if abs(x + 0.5 - 32) > 8 and y == 92:
                continue
            guard[(x, y)] = "G4" if y == 90 and x < 34 else ("G3" if x < 33 and y < 92 else "G2")
    f.part(guard, "W0")
    f.ellipse(32, 79, 2.6, 2.6, lambda a, b: "G4" if a + b < -0.3 else ("G3" if a + b < 0.5 else "G2"), "W0")
    f.ellipse(32, 85.5, 4.2, 3.8, lambda a, b: ("M6" if a < -0.2 else "M5") if b < -0.1 else ("M4" if a < 0.2 else "M2"))
    for x in (30, 32, 34):
        p.c.put(x, 87, "M2", 900)

    def helm(nx, y, x):
        c = marble_round(nx * 0.95)
        if y in (41, 42):
            return "G3" if nx < 0.2 else "G2"
        if y in (47, 48) and abs(x + 0.5 - 32) < 5:
            return "OUT"
        if y > 48 and x in (31, 32):
            return "OUT"
        if y == 49 and abs(x + 0.5 - 32) < 5.5:
            return shift(c, 1)
        if y > 51 and x in (28, 35) and y % 2 == 0:
            return "M1"
        return c

    def helm_w(y):
        if y < 41:
            return 7.4 * math.sqrt(max(0, 1 - ((41 - y) / 8.5) ** 2))
        if y < 51:
            return 7.5
        return 7.5 - (y - 51) * 0.62

    f.roll(33, 59, helm_w, helm)
    crest = {}
    for y in range(24, 41):
        for x in (31, 32):
            crest[(x, y)] = "G4" if x == 31 else "G2"
    f.part(crest, "W0")
    return p.finish()


class Beam:
    def __init__(self, img):
        self.img = img

    def image(self):
        return self.img


class BeamProp:
    def __init__(self, img):
        self.c = Beam(img)
        self.W, self.H = img.size


def light_beam():
    from PIL import Image

    from palette import PALETTE
    img = Image.new("RGBA", (128, 192), (0, 0, 0, 0))
    px = img.load()
    x0, y0, x1, y1 = -4, 0, 84, 168
    bands = ("R3", "F1", "G3", "G4", "B3", "B2", "G4", "G3", "P2")
    for y in range(172):
        t = y / y1
        c = x0 + (x1 - x0) * t
        half = 13 + 17 * t
        for x in range(128):
            s = (x + 0.5 - c) / half
            if abs(s) >= 1:
                continue
            k = int((s + 1) / 2 * 9)
            a = (124 - 64 * t) * max(0.0, min(1.0, (y - 38) / 46))
            edge = 1 - abs(s)
            if edge < 0.12:
                a *= 0.4
            elif edge < 0.28:
                a *= 0.7
            if (k * 5 + 2) % 4 == 0:
                a *= 0.62
            if t > 0.9:
                a *= (1.024 - t) / 0.124
            a = int(a // 8) * 8
            if a > 0:
                px[x, y] = PALETTE[bands[k]] + (a,)
    cx, cy, rx, ry = 82, 168, 45, 22
    for y in range(140, 192):
        for x in range(128):
            X, Y = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            r = math.hypot(X, Y)
            if r >= 1:
                continue
            u, v = (x - cx) / 2 + (y - cy), (y - cy) - (x - cx) / 2
            i, j = math.floor(u / 7), math.floor(v / 7)
            lead = u % 7 < 1 or v % 7 < 1
            wob = r + (h2(i, j, 4) - 0.5) * 0.22
            if wob > 0.93 or r > 0.97:
                continue
            fade = 1.0 if wob < 0.5 else (0.78 if wob < 0.7 else (0.55 if wob < 0.84 else 0.32))
            if lead:
                col, a = "G4", 44
            else:
                col = ("B2", "R3", "G3", "P2", "B3", "G4", "B2", "F1")[int(h2(i, j, 15) * 8)]
                a = 128
            a = int(a * fade // 8) * 8
            old = px[x, y][3]
            px[x, y] = PALETTE[col] + (max(a, old),)
    for k in range(34):
        t = 0.36 + h2(k, 1, 5) * 0.6
        s = h2(k, 2, 5) * 1.6 - 0.8
        x, y = int(x0 + (x1 - x0) * t + s * (13 + 17 * t)), int(t * y1)
        px[x, y] = PALETTE["M6"] + (184,)
        if k % 5 == 0:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < 128 and 0 <= y + dy < 192:
                    px[x + dx, y + dy] = PALETTE["G4"] + (112,)
    return BeamProp(img)


CATALOG = [
    ("pillar_marble", pillar_marble, None, 1, 1, True),
    ("pillar_gold", pillar_gold, None, 1, 1, True),
    ("quest_board_c", quest_board, "c", 1, 2, True),
    ("quest_board_r", quest_board, "r", 2, 1, True),
    ("reception_counter_c", reception_counter, "c", 1, 3, False),
    ("reception_counter_r", reception_counter, "r", 3, 1, False),
    ("long_table_c", long_table, "c", 1, 3, False),
    ("long_table_r", long_table, "r", 3, 1, False),
    ("bench_c", bench, "c", 1, 2, False),
    ("bench_r", bench, "r", 2, 1, False),
    ("bookshelf_c", bookshelf, "c", 1, 2, True),
    ("bookshelf_r", bookshelf, "r", 2, 1, True),
    ("candelabra", candelabra, None, 1, 1, True),
    ("potted_fern", potted_fern, None, 1, 1, False),
    ("altar", altar, None, 3, 2, True),
    ("guardian_statue", guardian_statue, None, 1, 1, True),
    ("chest", chest, None, 1, 1, False),
    ("barrel", barrel, None, 1, 1, False),
    ("crate_stack", crate_stack, None, 1, 1, False),
    ("light_beam", light_beam, None, 0, 0, False),
]


def build():
    out = []
    for name, fn, facing, c, r, tall in CATALOG:
        img = (fn(facing) if facing else fn()).c.image()
        out.append((img, {"name": name, "file": "out/props/%s.png" % name, "width": img.width, "height": img.height,
                          "footprint": {"c": c, "r": r}, "facing": facing, "collidable": name != "light_beam", "tall": tall}))
    return out
