import math

from iso import h2, line, vnoise
from kit import Prop, round_shade
from logo import PLATE, SIGN, size
from modern_floor import ivory, petals
from modern_wood import lit_face, oak, slats
from palette import shift
from props import pool

DESK_TOP = 31
steel = round_shade(["S0", "S0", "S1", "S2"], 0, 2.6)
clay = round_shade(["S3", "S4", "E1", "E2", "E3"], 0.6, 3.6)
chalk = round_shade(["S4", "E1", "E2", "E3", "L3"], 0.6, 3.6)
timber = round_shade(["P1", "T5", "P2", "O1", "P3"], 0.6, 3.8)


def star(l, z, r, back=None):
    d = math.hypot(l, z)
    if d > r:
        return None
    if d > r - 1.3:
        return "!W5"
    w, k, side = petals(l, z, 4, r - 2, (r - 2) * 0.45, r * 0.26)
    return ("!W6" if side > 0 else "!W4") if w > 0 else back


def rimmed(stone, w, d, rim):
    def fn(l, b):
        return rim if min(l, b, w - 1 - l, d - 1 - b) == 0 else "!" + stone(l, b).lstrip("!")

    return fn


def steps(p, *tones):
    def side(front):
        k = 0 if lit_face(p, front) else 1
        return lambda l, z: "!" + tones[min(z, len(tones) - 1)][k]

    return side(True), side(False)


COUNTER = (("T5", "P1"), ("E2", "E1"), ("E2", "E1"), ("E3", "E2"))
BOARD = (("P2", "T5"), ("O1", "P2"), ("P3", "O1"))


def counter(w, d, seed):
    return rimmed(ivory(w, d, seed, 1), w, d, "!L3")


def toe(z):
    return ("!S2", "!S2", "!F3", "!F4")[z]


def flat_mark(art, l0, z0, back):
    tall = size(art)[1]
    return lambda l, z: "!" + art[l - l0, z0 + tall - 1 - z] if (l - l0, z0 + tall - 1 - z) in art else back


def raised(p, art, l0, d0, d1, z0):
    w, tall = size(art)
    near = -1 if p.facing == "c" else 1
    p.front(d1, l0, l0 + w, z0, z0 + tall, lambda l, z: "!" + art[l, tall - 1 - z] if (l, tall - 1 - z) in art else None)
    for x, y in art:
        l, z = l0 + x, z0 + tall - 1 - y
        lid, edge = (x, y - 1) not in art, (x + near, y) not in art
        if lid or edge:
            p.box(l, l + 1, d0, d1, z, z + 1, "!A1" if lid and edge else ("!C1" if lid else None), None, "!A1" if edge else None)


def logo_sign(facing):
    p = Prop(1, 11, 280, facing) if facing == "c" else Prop(11, 1, 280, facing)
    w = size(SIGN)[0]
    l0 = (p.L - w) // 2
    ahead, flank = oak(lit_face(p), 21), oak(lit_face(p, False), 22)
    p.box(l0 - 8, l0 + w + 8, 3, 29, 0, 8, rimmed(oak(True, 23), w + 16, 26, "!P3"), lambda l, z: toe(z) if z < 2 else ahead(l, z), lambda d, z: "!S2" if z < 2 else flank(d, z))
    raised(p, SIGN, l0, 10, 21, 8)
    return p.finish(gap=90, outer=True, ink="W3")


def reception_desk(facing):
    p = Prop(1, 4, 120, facing) if facing == "c" else Prop(4, 1, 120, facing)
    fins, end = slats(lit_face(p)), oak(lit_face(p, False), 8)

    panel, seam = ("!O1", "!W5") if lit_face(p) else ("!W6", "!W4")
    name = flat_mark(PLATE, 22, 7, panel)

    def front(l, z):
        if z < 4:
            return toe(z)
        if 17 <= l < 107:
            return seam if l in (17, 106) or z in (4, 26) else name(l, z)
        return fins(l, z)

    p.box(2, 126, 0, 28, 0, 27, None, front, lambda d, z: toe(z) if z < 4 else end(d, z))
    p.box(1, 127, 0, 30, 27, DESK_TOP, counter(126, 30, 9), *steps(p, *COUNTER))
    return p.finish(ink="W3", joints=(("b", 0, 1.5, 28), ("b", 0, 101, 126.5)) if facing == "r" else ())


def reception_wing(right):
    def make():
        p = Prop(1, 1, 72)
        a0, a1 = (6, 30) if right else (2, 26)
        board = oak(False, 12)
        panel = lambda d, z: toe(z) if z < 4 else board(d, z)
        drawers = lambda d, z: "!T5" if z % 9 == 0 or d in (0, 31) else ("!S1" if z % 9 == 7 and 11 < d < 21 else board(d, z))
        p.box(a0, a1, 0, 32, 0, 27, None, oak(True, 13), panel if right else drawers)
        t0, t1 = (4, 31) if right else (1, 28)
        p.box(t0, t1, 0, 32, 27, DESK_TOP, lambda l, d: "!L3" if l in (0, t1 - t0 - 1) else "!E3", *steps(p, *COUNTER))
        return p.finish(ink="W3", joints=(("b", 32, t0, t1),))

    return make


RECEPTIONIST = [
    "........hhhhhh........",
    "......hhiiiihhhh......",
    ".....hiiiihhhhhhh.....",
    ".....iiihhhhhhhhhj....",
    "....hihhhhhshhhhhjj...",
    "....hhshhssssshhhjj...",
    "....hssssssssssshjj...",
    "....hsbbsssbbsskhjj...",
    "....hsosssssosskkj....",
    "....hsosssssosskk.....",
    ".....sqssssssqsk......",
    ".....sssssnsssk.......",
    "......sssmmsskk.......",
    ".......ssssskk........",
    "........wwwwv.........",
    "......ccwwrwvdd.......",
    "....ccccwwrwvdddd.....",
    "...ccccccwrwcdddddd...",
    "..ccccccccrvddddddde..",
    "..cccccccccdddddddde..",
    ".ccccccccccdddddddde..",
    ".ccce.ccccccddddd.dde.",
    ".ccce.ccccccddddd.dde.",
    ".ccce.cccccdddddd.dde.",
    ".cccce.ccccddddd.ddde.",
    "..ccce.ccccdddd..dde..",
    "..wwwe.ccccdddd..wwv..",
    "..sskk.ccccdddd..skk..",
    "...ss..ccccddddd.kk...",
    "......cccccdddddd.....",
    "......cccccdddddd.....",
    "......ccccceddddd.....",
    "......cccccedddde.....",
    ".......tttttuuuu......",
    ".......ttttuuuuu......",
    ".......ttttxuuuu......",
    ".......tttt.uuuu......",
    ".......tttt.uuuu......",
    ".......llll.llll......",
    ".......llll.llll......",
    "......lllll.lllll.....",
    "......lllll.lllll.....",
]
RECEPTIONIST_KEY = {
    "h": "W1", "i": "W3", "j": "W0", "s": "K4", "k": "K3", "b": "W1", "o": "OUT", "q": "Q1", "n": "K2", "m": "K1", "w": "L3", "v": "L2",
    "c": "V2", "d": "V1", "e": "V0", "r": "R3", "t": "S1", "u": "S0", "x": "OUT", "l": "OUT",
}


def receptionist():
    p = Prop(1, 1, 72)
    p.c.sprite(RECEPTIONIST, RECEPTIONIST_KEY, 21, 72 - 18 - len(RECEPTIONIST), 50)
    p.c.halo()
    return p


def card(l0, z0, w, h, tone, seed, picture=0.45):
    cut = int(h * picture)

    def fn(l, z):
        x, y = l - l0, z0 + h - 1 - z
        if not (0 <= x < w and 0 <= y < h) or (x in (0, w - 1) and y in (0, h - 1)):
            return None
        if y < cut:
            if tone[0] in "BRNV" and y > cut - 3 - abs((x + seed) % 7 - 3):
                return "!" + shift(tone, 1)
            return "!" + tone
        k = y - cut
        if k == 1 and 1 <= x < w - 2:
            return "!S1"
        if k >= 4 and k % 3 == 1 and 1 <= x < w - 2 - int(h2(y, seed) * 4) and y < h - 1:
            return "!E1"
        return "!L3"

    return fn


def lit_screen(w, h, bar, cards):
    def fn(l, z):
        if min(l, w - 1 - l, z, h - 1 - z) < 1:
            return "!S2"
        if z >= h - 10:
            if 4 <= l < 10 and h - 8 <= z < h - 3:
                return "!E3" if abs(l - 6.5) + abs(z - h + 6) < 3 else "!" + bar
            return "!L3" if 13 <= l < w * 0.55 and z in (h - 6, h - 5) else "!" + bar
        for c in cards:
            t = c(l, z)
            if t:
                return t
        return "!E2"

    return fn


def display_board(bar, cards):
    def make(facing):
        p = Prop(1, 2, 148, facing) if facing == "c" else Prop(2, 1, 148, facing)
        p.box(3, 61, 2, 22, 0, 3, rimmed(oak(True, 3), 58, 20, "!P3"), *steps(p, *BOARD))
        for l in (14, 46):
            p.box(l, l + 4, 6, 11, 3, 16, None, "!S1", "!S0")
        face, frame = lit_screen(50, 76, bar, cards), oak(lit_face(p), 5)
        p.box(5, 59, 4, 12, 14, 94, "!P3", lambda l, z: face(l - 2, z - 2) if 2 <= l < 52 and 2 <= z < 78 else frame(l, z), oak(lit_face(p, False), 4, True))
        return p.finish(outer=True, ink="W3")

    return make


RED_CARDS = [card(3, 37, 13, 25, "R3", 1), card(18, 37, 13, 25, "G3", 2), card(33, 37, 14, 25, "N1", 3),
             card(3, 8, 13, 25, "B2", 4), card(18, 8, 13, 25, "O1", 5), card(33, 8, 14, 25, "R2", 6)]
BLUE_CARDS = [card(3, 45, 21, 17, "B2", 7, 0.5), card(26, 45, 21, 17, "O1", 8, 0.5), card(3, 26, 21, 17, "N1", 9, 0.5),
              card(26, 26, 21, 17, "B1", 10, 0.5), card(3, 7, 21, 17, "R3", 11, 0.5), card(26, 7, 21, 17, "L1", 12, 0.5)]


def globe_lamp():
    p = Prop(1, 1, 120)
    c = p.c
    p.lathe(16, 16, 0, 2, 13.5, steel, lambda nx, ny, z: "S2" if math.hypot(nx, ny) > 0.86 else "S1")
    p.lathe(16, 16, 2, 80, 1.5, steel, "S1")
    foot = c.oy + 16
    for dx, z, r in ((-11, 60, 7), (11, 69, 7), (0, 84, 8)):
        for x, y in line(32, foot - z + 6, 32 + dx, foot - z + 6) if dx else ():
            c.put(x, y, "S2", 80)
            c.put(x, y + 1, "S0", 80)
        for y in range(-r, r):
            for x in range(-r, r):
                q = math.hypot(x + 0.5, y + 0.5)
                if q < r:
                    lit = math.hypot(x + 2.5, y + 2.5)
                    c.put(32 + dx + x, foot - z + y, "L3" if lit < r * 0.36 else ("F4" if lit < r * 0.9 else ("F3" if q < r - 0.6 or y < 2 else "F2")), 90)
        for x in range(-3, 3):
            c.put(32 + dx + x, foot - z + r, "S2" if x < 1 else "S0", 91)
    return p.finish(outer=True, ink="S2")


CUSHION = (11, 29)
CUSHION_TOP = 15
GRAND_TOP = 25
TEA_TOP = 23
PERCHES = {1: (16,), 2: (20, 44)}


def seat(cells, facing, tones, back, pillows, away=False):
    n = 32 * cells
    p = Prop(1, cells, back + 48, facing) if facing == "c" else Prop(cells, 1, back + 48, facing)
    deep, lo, base, hi = tones
    ahead, flank = lit_face(p), lit_face(p, False)

    def part(l0, l1, d0, d1, *faces):
        p.box(l0, l1, *((32 - d1, 32 - d0) if away else (d0, d1)), *faces)

    for l in (4, n - 7):
        for d in (5, 26):
            part(l, l + 3, d, d + 3, 0, 4, "!T5", "!T5", "!P1")
    part(3, n - 3, 4, 29, 4, 7, None, *steps(p, *BOARD[:2]))
    seam = lambda l: cells > 1 and l == n // 2 - 8

    def cushion(lit, tall):
        face, low = (base, lo) if lit else (lo, deep)
        return lambda l, z: "!" + (low if seam(l) or z == 0 else (hi if lit and z == tall - 1 else face))

    def pad(lit):
        return lambda d, z: "!" + ((lo if z == 0 else base) if lit else (deep if z == 0 else lo))

    def rear(lit):
        wood, wide, tall = oak(lit, 3), n - 6, back - 3
        face, low = (base, lo) if lit else (lo, deep)
        return lambda l, z: wood(l, z) if min(l, wide - 1 - l) < 2 or z < 3 or z >= tall - 2 else "!" + (low if z == 3 else face)

    top = lambda l, d: "!" + (lo if seam(l) else hi)
    part(8, n - 8, 4, 12, 7, back, top, cushion(ahead, back - 7), pad(flank))
    part(8, n - 8, *CUSHION, 7, CUSHION_TOP, top, cushion(ahead, CUSHION_TOP - 7), pad(flank))
    for l, tone in () if away else pillows:
        part(l, l + 11, 12, 16, 15, 25, "!" + tone, "!" + (tone if ahead else shift(tone, -1)), "!" + (tone if flank else shift(tone, -1)))
    for l in (3, n - 9):
        part(l, l + 6, 4, 29, 4, 21, "!" + hi, pad(ahead), pad(flank))
        part(l, l + 6, 4, 29, 21, 23, "!P3", *steps(p, *BOARD[1:]))
    part(3, n - 3, 2, 5, 4, back + 1, "!P3", rear(ahead) if away else oak(ahead, 3), oak(flank, 4))
    from modern_study import lounge
    p.extra = lounge(facing, cells, PERCHES[cells], CUSHION[1] - 4, CUSHION_TOP, GRAND_TOP, away)
    return p.finish(ink="T1")


def sofa(facing):
    return seat(2, facing, ("S3", "S4", "E1", "E2"), 32, ((10, "N2"), (42, "R3")))


def armchair(facing, away=False):
    return seat(1, facing, ("S4", "E1", "E2", "E3"), 33, (), away)


def armchair_back(facing):
    return armchair(facing, True)


def slab_leg(p, l, d0, d1, h):
    p.box(l, l + 4, d0, d1, 0, 2, "!S2", "!S1", "!S0")
    p.box(l, l + 4, d0, d1, h - 2, h, None, "!S1", "!S0")
    p.box(l, l + 4, d0, d0 + 3, 0, h, None, "!S1", "!S0")
    p.box(l, l + 4, d1 - 3, d1, 0, h, None, "!S1", "!S0")


def grand_table(facing):
    p = Prop(1, 3, 104, facing) if facing == "c" else Prop(3, 1, 104, facing)
    for l in (6, 87):
        slab_leg(p, l, 5, 29, GRAND_TOP - 4)
    p.box(1, 95, 2, 30, GRAND_TOP - 4, GRAND_TOP, oak(True, 4, False, (), (9, 18)), *steps(p, ("P2", "T5"), ("P2", "T5"), ("O1", "P2"), ("O1", "P2")))
    return p.finish(ink="W3")


def tea_table(top=TEA_TOP):
    p = Prop(1, 1, 72)
    p.lathe(16, 16, 0, 2, 13.5, chalk, "E3")
    p.lathe(16, 16, 2, top - 3, lambda z: 2.6 + max(0, 5 - z) * 0.7, chalk)
    p.lathe(16, 16, top - 3, top, 20.5, lambda nx, z, w: timber(nx) if z < top - 1 else chalk(nx), lambda nx, ny, z: "P3" if math.hypot(nx, ny) > 0.94 else "L3")
    return p.finish(ink="T1")


def velvet_bench(facing):
    p = Prop(1, 2, 72, facing) if facing == "c" else Prop(2, 1, 72, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    p.box(5, 59, 8, 27, 0, 2, None, "!S1", "!S0")
    p.box(3, 61, 6, 28, 2, 10, None, oak(ahead, 6, False, (29,)), oak(flank, 7))
    pad = lambda lit: lambda l, z: "!" + ((("E1", "E2") if lit else ("S4", "E1"))[0 if l in (19, 38) or z == 0 else 1])
    p.box(3, 61, 6, 28, 10, 15, lambda l, d: "!E2" if l in (19, 38) else "!E3", pad(ahead), lambda d, z: pad(flank)(0, z))
    return p.finish(ink="T1")


SPINES = ("L3", "E1", "R3", "E3", "N1", "B2", "L3", "S3", "R4", "E1")


def shelf_row(seed, h):
    cells, k = [], 0
    while len(cells) < 60:
        k += 1
        pick = h2(k, seed, 3)
        if pick < 0.2:
            cells += [None] * 3
        elif pick < 0.42:
            r, tone = 4, ("L3", "S4", "R3")[int(h2(k, seed, 4) * 3)]
            cells += [("pot", x, r, tone) for x in range(2 * r)] + [None] * 2
        else:
            for j in range(3 + int(h2(k, seed, 5) * 3)):
                w, tall, tone = 2 + int(h2(k, j, seed) * 2), h - 5 - int(h2(j, k, seed + 1) * 4), SPINES[int(h2(k * 7 + j, seed, 6) * len(SPINES))]
                cells += [("book", x, tall, tone, w) for x in range(w)]

    def fn(l, z):
        c = cells[l] if 0 <= l < len(cells) else None
        if z == h - 1:
            return "!F4"
        if z == h - 2:
            return "!E3"
        if c and c[0] == "book" and z < c[2]:
            return "!" + (shift(c[3], -1) if c[1] == c[4] - 1 else ("E3" if z == c[2] - 3 and c[4] > 2 else c[3]))
        if c and c[0] == "pot" and z < 10:
            if z < 4:
                return "!" + (c[3] if 1 <= c[1] < 5 else shift(c[3], -1)) if 0 < c[1] < 2 * c[2] - 1 else "!E1"
            if math.hypot(c[1] + 0.5 - c[2], (z - 6.5) * 1.1) < 3.9:
                return "!N2" if h2(l, z, seed) < 0.5 else "!N1"
        return "!E2" if z > h - 6 else "!E1"

    return fn


def bookcase(facing):
    p = Prop(1, 2, 158, facing) if facing == "c" else Prop(2, 1, 158, facing)
    levels = [(22, shelf_row(31, 16)), (40, shelf_row(38, 16)), (58, shelf_row(45, 16)), (76, shelf_row(52, 16))]
    ahead = lit_face(p)
    wood, flank = oak(ahead, 5), oak(lit_face(p, False), 8, True)

    def front(l, z):
        if z < 2:
            return "!S1"
        if l in (2, 28, 31, 57) and z < 20:
            return "!T5"
        if z < 20:
            return "!S1" if z in (16, 17) and 11 < (l - 2) % 29 < 17 else wood(l, z)
        if l not in (0, 1, 29, 30, 58, 59) and z < 93:
            for z0, fn in levels:
                if z0 <= z < z0 + 16:
                    return fn(l - 2, z - z0)
        return wood(l, z)

    p.box(2, 62, 3, 25, 0, 95, oak(True, 8), front, flank)
    return p.finish(ink="W3")


def hearth(facing):
    p = Prop(1, 3, 160, facing) if facing == "c" else Prop(3, 1, 160, facing)
    stone, side, upper = ivory(84, 92, 11, 3), ivory(22, 92, 13, 2), ivory(60, 34, 9, 1)
    ahead, flank = lit_face(p), lit_face(p, False)
    fins = slats(ahead)

    def low(l, z):
        if 6 <= l < 78 and 1 <= z < 26:
            e = min(l - 6, 77 - l, z - 1, 25 - z)
            if e < 2:
                return "!S2" if e == 0 else "!S0"
            if z < 5:
                return ("!W1", "!F1", "!F2", "!F3")[z - 1 if h2(l, z, 4) < 0.7 else 0]
            return "!R0" if math.hypot((l - 42) / 2.6, z - 3) < 11 else "!OUT"
        return stone(l, z)

    p.box(2, 94, 1, 31, 0, 4, rimmed(ivory(92, 30, 6, 1), 92, 30, "!L3"), *steps(p, ("S4", "S4"), ("E1", "S4"), ("E2", "E1"), ("E3", "E2")))
    p.box(6, 90, 2, 21, 4, 50, None, low, side)
    p.box(3, 93, 1, 27, 50, 54, oak(True, 7), *steps(p, ("P2", "T5"), ("O1", "P2"), ("O1", "P2"), ("P3", "O1")))

    def over(l, z):
        if 12 <= l < 72:
            if min(l - 12, 71 - l, z, 37 - z) == 0:
                return "!S2"
            return star(l + 0.5 - 42, z + 0.5 - 19, 12, "!L3") or ("!" + upper(l - 12, z))
        return fins(l, z)

    p.box(6, 90, 2, 12, 54, 92, "!P3", over, oak(flank, 3, True))
    return p.finish(ink="W3")


def wardrobe(facing):
    p = Prop(1, 2, 150, facing) if facing == "c" else Prop(2, 1, 150, facing)
    ahead = lit_face(p)
    wood, fins = oak(ahead, 6, True), slats(ahead)

    def front(l, z):
        if z < 3:
            return "!S1"
        if z == 3 or z in (84, 85) or l in (0, 28, 57) and z < 84:
            return "!P2" if ahead else "!T5"
        if z > 85:
            return wood(l, z)
        if l < 28:
            return "!S1" if l in (24, 25) and 34 <= z < 56 else fins(l, z)
        x, y = l - 29, z - 4
        if min(x, 27 - x, y, 79 - y) < 2:
            return wood(l, z)
        if x in (3, 4) and 30 <= y < 52:
            return "!S1"
        k = (y - x) % 40
        return "!L3" if k < 3 else ("!E3" if k < 12 or 15 <= k < 17 else "!L2")

    p.box(3, 61, 3, 27, 0, 89, oak(True, 12), front, oak(lit_face(p, False), 9, True))
    return p.finish(ink="W3")


def globe():
    p = Prop(1, 1, 84)
    p.lathe(16, 16, 0, 2, 12, timber, "P3")
    p.lathe(16, 16, 2, 12, lambda z: 8.5 - (z - 2) * 0.35, timber, "P3")
    p.lathe(16, 16, 12, 19, 1.6, steel)
    cx, cy, r = 32, p.c.oy + 16 - 33, 12.5
    for y in range(-15, 16):
        for x in range(-15, 16):
            q = math.hypot(x + 0.5, y + 0.5)
            if q < r:
                nz = math.sqrt(1 - (q / r) ** 2)
                lon, lat = math.atan2((x + 0.5) / r, nz) * 10, (y + 0.5) / r * 12
                lit = -(x + y) / r * 0.6 + nz * 0.5
                ramp = ("V1", "N1", "N2") if vnoise(lon + 40, lat + 40, 6, 15) > 0.53 else ("E1", "E2", "E3")
                p.c.put(cx + x, cy + y, ramp[0 if lit < 0.05 else (1 if lit < 0.8 else 2)], 80)
            elif 13.4 < q < 15 and x - y * 0.4 > -2:
                p.c.put(cx + x, cy + y, "S2" if y < 0 else "S1", 80)
    return p.finish(gap=40, outer=True, ink="T1")


def tall_clock(facing):
    p = Prop(1, 1, 132, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    p.box(4, 28, 4, 28, 0, 3, "!P3", *steps(p, *BOARD))
    wood = oak(ahead, 17, True)

    def front(l, z):
        x, y = l + 0.5 - 9, z + 0.5 - 68
        r = math.hypot(x, y)
        if r < 7.6:
            if r > 6.5:
                return "!S1"
            if l == 9 and 67 <= z < 73 or z == 67 and 5 <= l < 10:
                return "!OUT"
            return "!S4" if r > 5 and (abs(x) < 1 or abs(y) < 1) else "!L3"
        if 4 <= l < 14 and 8 <= z < 56:
            if math.hypot(x, z + 0.5 - 16) < 3.2:
                return "!W6" if x < 0 else "!W5"
            return "!S1" if l in (4, 13) or z in (8, 55) or l == 8 and z > 18 else "!E2"
        return wood(l, z)

    p.box(7, 25, 8, 20, 3, 86, "!P3", front, oak(flank, 3, True))
    return p.finish(ink="W3")


def leaf(c, x0, y0, ang, length, wide, depth):
    ux, uy = math.cos(ang), -math.sin(ang)
    n = int(length) + 2
    for y in range(-n, n + 1):
        for x in range(-n, n + 1):
            s, t = x * ux + y * uy, -x * uy + y * ux
            if abs(s) > length:
                continue
            w = wide * math.sqrt(max(0, 1 - (s / length) ** 2)) * (1.12 if s < 0 else 0.92)
            if abs(t) >= w:
                continue
            bright = t * (1 if ux > 0 else -1) < 0
            tone = "N2" if bright else "N1"
            if abs(t) < 0.6:
                tone = "V3" if bright else "N2"
            elif int(s + abs(t) * 0.9 + 60) % 6 == 0 and abs(t) > 1.4:
                tone = "N1" if bright else "V1"
            if not bright and abs(t) > w - 1:
                tone = "V1"
            c.put(x0 + x, y0 + y, tone, depth)


def planter():
    p = Prop(1, 1, 108)
    c = p.c
    p.lathe(16, 16, 0, 2, 13.5, clay, "E3")
    p.lathe(16, 16, 2, 25, lambda z: 9.4 + math.sin(min(1, (z + 3) / 24) * math.pi * 0.62) * 4.2, clay, lambda nx, ny, z: "E3" if math.hypot(nx, ny) > 0.84 else "W1")
    cx, foot = 32, c.oy + 16
    leaves = ((-17, -40, 2.85, 10, 4.4), (17, -42, 0.3, 10, 4.4), (-8, -42, 2.3, 10, 4.6), (8, -45, 0.85, 10, 4.6), (-18, -56, 2.55, 11, 5), (18, -58, 0.6, 11, 5),
              (-3, -50, 1.8, 11, 5), (-11, -68, 2.1, 12, 5.2), (12, -71, 1.05, 12, 5.2), (3, -60, 1.35, 12, 5.2), (-2, -77, 1.65, 12, 5))
    for x1, y1, *_ in leaves:
        for x, y in line(cx + x1 // 6, foot - 24, cx + x1 // 2, foot + y1 + 6):
            c.put(x, y, "N1", 60)
            c.put(x + 1, y, "V1", 60)
    for k, (x1, y1, ang, length, wide) in enumerate(leaves):
        leaf(c, cx + x1, foot + y1, ang, length, wide, 100 + k)
    return p.finish(gap=40, outer=True, ink="V0")


def indoor_tree():
    p = Prop(1, 1, 120)
    c = p.c
    p.box(4, 28, 4, 28, 0, 3, None, "!S1", "!S0")
    p.box(3, 29, 3, 29, 3, 22, rimmed(lambda l, d: "W1" if h2(l, d, 4) < 0.7 else "W2", 26, 26, "!P3"), oak(True, 15, False, (), (6, 13)), oak(False, 19, False, (), (6, 13)))
    cx, foot = 32, c.oy + 16 - 22
    for a, b, x1, y1 in ((0, 0, -2, -26), (-2, -26, -10, -44), (-2, -26, 8, -48), (1, -14, 11, -32), (-2, -26, -1, -56)):
        for x, y in line(cx + a, foot + b, cx + x1, foot + y1):
            c.put(x, y, "W4", 60)
            c.put(x + 1, y, "W2", 60)
    tufts = ((-13, -40, 9), (13, -34, 8), (13, -48, 10), (-13, -54, 10), (0, -46, 9), (4, -62, 10), (-7, -66, 9))
    for k, (x0, y0, r) in enumerate(tufts):
        for y in range(-r, r + 1):
            for x in range(-r - 2, r + 3):
                q = math.hypot(x * 0.88, y * 1.15) / r
                if q + (h2((x + 40) // 2, (y + 40) // 2, k) - 0.5) * 0.5 < 0.86:
                    lit = -(x + y * 1.3) / r + (h2((x + 41) // 2, y, k) - 0.5) * 1.1
                    c.put(cx + x0 + x, foot + y0 + y, "V3" if lit > 1.35 else ("N2" if lit > 0.35 else ("N1" if lit > -0.75 else "V1")), 100 + k)
    for k in range(9):
        a = k * 0.7
        x1, y1 = cx + int(math.cos(a) * 9), foot - 1 + int(math.sin(a) * 4)
        for j in range(5):
            c.put(x1 + (j % 2), y1 - j, "N2" if j > 2 else "N1", 70)
    return p.finish(gap=40, outer=True, ink="V0")


def glow_candle():
    return pool(176, 88, "F2", 51)


CATALOG = [
    ("reception_desk_c", reception_desk, "c", 1, 4, False), ("reception_desk_r", reception_desk, "r", 4, 1, False),
    ("reception_wing_left", reception_wing(False), None, 1, 1, False), ("reception_wing_right", reception_wing(True), None, 1, 1, False),
    ("receptionist", receptionist, None, 1, 1, False),
    ("logo_sign_c", logo_sign, "c", 1, 11, True), ("logo_sign_r", logo_sign, "r", 11, 1, True),
    ("display_red_c", display_board("R2", RED_CARDS), "c", 1, 2, True), ("display_red_r", display_board("R2", RED_CARDS), "r", 2, 1, True),
    ("display_blue_c", display_board("B1", BLUE_CARDS), "c", 1, 2, True), ("display_blue_r", display_board("B1", BLUE_CARDS), "r", 2, 1, True),
    ("bookcase_c", bookcase, "c", 1, 2, True), ("bookcase_r", bookcase, "r", 2, 1, True),
    ("hearth_c", hearth, "c", 1, 3, True), ("hearth_r", hearth, "r", 3, 1, True),
    ("wardrobe_c", wardrobe, "c", 1, 2, True), ("wardrobe_r", wardrobe, "r", 2, 1, True),
    ("grand_table_c", grand_table, "c", 1, 3, False), ("grand_table_r", grand_table, "r", 3, 1, False),
    ("velvet_bench_c", velvet_bench, "c", 1, 2, False), ("velvet_bench_r", velvet_bench, "r", 2, 1, False),
    ("sofa_c", sofa, "c", 1, 2, False), ("sofa_r", sofa, "r", 2, 1, False),
    ("armchair_c", armchair, "c", 1, 1, False), ("armchair_r", armchair, "r", 1, 1, False),
    ("armchair_back_c", armchair_back, "c", 1, 1, False), ("armchair_back_r", armchair_back, "r", 1, 1, False),
    ("tall_clock_c", tall_clock, "c", 1, 1, True), ("tall_clock_r", tall_clock, "r", 1, 1, True),
    ("tea_table", tea_table, None, 1, 1, False), ("globe", globe, None, 1, 1, False), ("indoor_tree", indoor_tree, None, 1, 1, True),
    ("globe_lamp", globe_lamp, None, 1, 1, True), ("planter", planter, None, 1, 1, False),
    ("glow_candle", glow_candle, None, 0, 0, False),
]
