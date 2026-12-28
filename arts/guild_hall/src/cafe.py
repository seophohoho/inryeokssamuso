import math

from iso import h2, vnoise
from items import box_item, round_item
from kit import Prop, iron_round, round_shade
from modern_props import steps
from modern_study import CELL, DEEP, DESK_TOP, SEAT_TOP, WIDE, rest, span
from modern_wood import CHERRY_DIM, CHERRY_LIT, DARK_DIM, DARK_LIT, cherry, grained, lit_face, walnut
from wallprops import mount

SPAN = (8, 56)
LEAF, HEAD, CROWN = 60, 64, 67
BOARD = (10, 54, 70, 86)
FRONT = 24
WORD = "Cafe"
COUNTER_TOP = 31
BACKBAR_TOP = 30
SHOWCASE = (16, 40)
ROUND_TOP = 21.5
PENDANT = (58, 104)
WINDOW = (8, 88, 18, 64, 86)
BARS = (13, 27, 40, 53, 67)
RAILS = (11, 23, 35)
STONE = (("S0", "OUT"), ("S1", "S0"), ("S1", "S0"), ("S2", "S1"))
TIMBER, CHARCOAL, STEEL, CANE = ("W3", "W2"), ("S0", "OUT"), ("S1", "S0"), ("O1", "P2")
LEGS = ("W2", "W1")
LOW = (16, 32)
LEDGE = (14, 31)
SCREEN = (42, 24)
FENCE = (2, 46)
GOODS = (("E2", "Q2", "R2"), ("W3", "W2", "E3"), ("G3", "F3"), ("P3", "F2", "P3"), ("N2", "E3"))
GLYPHS = {
    "C": ("..#####.", ".##...##", "##.....#", "##......", "##......", "##......", "##......", "##.....#", ".##...##", "..#####."),
    "a": (".......", ".......", ".......", ".......", ".####..", "#...##.", ".#####.", "##..##.", "##..##.", ".###.##"),
    "f": ("...###", "..##.#", "..##..", "..##..", ".#####", "..##..", "..##..", "..##..", "..##..", ".####."),
    "e": ("......", "......", "......", "......", ".####.", "##..##", "######", "##....", "##..##", ".####."),
}
SMALL = {
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#"),
    "E": ("###", "#..", "##.", "#..", "###"),
    "N": ("#..#", "##.#", "#.##", "#..#", "#..#"),
    "U": ("#..#", "#..#", "#..#", "#..#", ".##."),
}
top_wood = grained(("W3", "W4", "W2"), ("W3", "W4", "W2"))
EDGE = (("W1", "W0"), ("W2", "W1"), ("W5", "W3"))
backing = grained(("R3", "R2", "R1"), ("R2", "R1", "R0"))
turned = round_shade(["W0", "W1", "W2", "W3", "W4"], 1, 3.6)


def tones(lit):
    return (*(DARK_LIT if lit else DARK_DIM), "W4" if lit else "W3")


def warm(lit):
    return (*(CHERRY_LIT if lit else CHERRY_DIM), "K2" if lit else "R3")


def brass(lit):
    return ("F3", "G3") if lit else ("G3", "G2")


def written(word, glyphs):
    art, pen = set(), 0
    for ch in word:
        rows = glyphs[ch]
        art |= {(pen + x, y) for y, row in enumerate(rows) for x, on in enumerate(row) if on == "#"}
        pen += len(rows[0]) + 1
    return art, pen - 1


def glass(lit):
    bright, mid, low = ("F4", "P3", "O1") if lit else ("P3", "O1", "P2")

    def fn(x, z):
        k = (x - z) % 20
        return "!" + (bright if k < 3 else (mid if k < 11 else low))

    return fn


def leaf(lit, right):
    base, low, deep, shine = tones(lit)
    glint, body = brass(lit)
    wood, pane = walnut(lit, 5, True), glass(lit)
    u0, u1 = (5, 17) if right else (3, 15)
    pull = (2, 3) if right else (17, 18)

    def inset(u, z, z0, z1):
        if u == u0 or z == z1:
            return "!" + deep
        if u == u1 or z == z0:
            return "!" + shine
        return None

    def fn(u, z, x):
        if z == 0 or u == 20 and not right:
            return "!W0"
        if u == 0 and right:
            return "!" + shine
        if u in pull and 27 <= z <= 42:
            return "!" + (glint if z in (27, 42) or u == pull[0] else body)
        if 1 <= z <= 6 and 1 <= u <= 19:
            return "!" + (glint if z == 6 else body)
        if u0 <= u <= u1 and 10 <= z <= 22:
            return inset(u, z, 10, 22) or wood(u + 9, z)
        if u0 <= u <= u1 and 26 <= z <= 55:
            return inset(u, z, 26, 55) or ("!" + base if u == (u0 + u1) // 2 or z in (35, 45) else pane(x, z))
        return wood(u, z)

    return fn


def doorway(lit):
    base, low, deep, shine = tones(lit)
    wood = walnut(lit, 3, True)
    left, right = leaf(lit, False), leaf(lit, True)

    def fn(x, z):
        if z < LEAF and 3 <= x <= 44:
            return left(x - 3, z, x) if x < 24 else right(x - 24, z, x)
        if x == 0 or z == HEAD - 1:
            return "!" + shine
        if x == 47 or z == LEAF or z < LEAF and x in (2, 45):
            return "!" + deep
        return wood(x, z)

    return fn


def door(p, d):
    lit, flank = lit_face(p), lit_face(p, False)
    l0, l1 = SPAN
    molding = lambda side: lambda l, z: "!" + (tones(side)[2], tones(side)[0], tones(side)[3])[z]
    p.box(l0, l1, d, d + 3, 0, HEAD, "!W4", doorway(lit), walnut(flank, 2, True))
    p.box(l0 - 2, l1 + 2, d, d + 5, HEAD, CROWN, "!W5", molding(lit), molding(flank))
    p.box(l0 - 2, l1 + 2, d, d + 7, 0, 2, "!S3", *steps(p, ("S2", "S1"), ("S3", "S2")))


def sign(p, d):
    lit, flank = lit_face(p), lit_face(p, False)
    l0, l1, z0, z1 = BOARD
    wide, tall = l1 - l0, z1 - z0
    art, long = written(WORD, GLYPHS)
    glint, body = brass(lit)
    ink, field = ("F4", "W1") if lit else ("F3", "W0")
    x0, top = (wide - long) // 2, tall - 4

    def face(l, z):
        edge = min(l, wide - 1 - l, z, tall - 1 - z)
        if edge == 0:
            return "!" + (glint if l == 0 or z == tall - 1 else body)
        if (l - x0, top - z) in art:
            return "!" + ink
        if edge > 1 and min(abs(l - 3), abs(l - wide + 4)) + abs(z - tall // 2) <= 1:
            return "!" + body
        return "!" + field

    p.box(l0, l1, d, d + 3, z0, z1, "!" + glint, face, "!" + brass(flank)[1])
    for l in (l0 + 6, l1 - 9):
        p.box(l, l + 3, d, d + 2, z1, z1 + 3, "!" + glint, "!" + body, "!" + brass(flank)[1])


def wall_door(facing):
    p = mount(2, facing)
    door(p, 0)
    sign(p, 0)
    return p.finish(outer=True, ink="W0")


def front_door(facing):
    p = mount(2, facing)
    door(p, FRONT)
    return p.finish(outer=True, ink="W0")


def menu_board(facing):
    p = mount(2, facing)
    lit = lit_face(p)
    base, low, deep, shine = warm(lit)
    wood = cherry(lit, 8)
    chalk, faint = ("E3", "S4") if lit else ("E2", "S3")
    title, long = written("MENU", SMALL)
    wide, tall = 48, 44
    x0 = (wide - long) // 2

    def face(l, z):
        edge = min(l, wide - 1 - l, z, tall - 1 - z)
        if edge < 3:
            return "!" + (shine if l == 0 or z == tall - 1 else (deep if edge == 2 else wood(l, z).lstrip("!")))
        x, y = l - 3, tall - 4 - z
        if (l - x0, y - 2) in title:
            return "!" + chalk
        if y == 9 and 4 <= x < 38:
            return "!" + faint
        row, line = (y - 12) // 4, (y - 12) % 4
        if y >= 12 and row < 6 and line == 1:
            for k, start in enumerate((3, 23)):
                n = 7 + int(h2(row, k, 17) * 5)
                if start <= x < start + n and h2(x, row, k + 3) > 0.14:
                    return "!" + chalk
                if x in (start + 14, start + 15):
                    return "!" + faint
        return "!S0"

    p.box(8, 56, 0, 3, 36, 36 + tall, "!" + shine, face, cherry(lit_face(p, False), 9, True))
    p.box(10, 54, 0, 5, 34, 36, "!" + shine, *steps(p, (low, deep), (shine, base)))
    return p.finish(outer=True, ink="R0")


def street(x, z):
    if z < 6:
        return "!path1" if (x + z) % 7 else "!path3"
    trunk = min(abs(x - 21), abs(x - 59)) < 1.5 and z < 36
    crown = vnoise(x, z, 8, 11) + (0.16 if 26 <= z < 58 else -0.1)
    if crown > 0.56 and z > 16:
        if vnoise(x, z, 11, 2) > 0.62:
            return "!leaf4" if h2(x, z, 4) < 0.6 else "!leaf3"
        shade = vnoise(x, z, 3, 5)
        return "!bloom5" if shade > 0.6 else ("!bloom4" if shade > 0.36 else "!bloom3")
    if trunk:
        return "!W2"
    if z < 12:
        return "!leaf2" if h2(x // 2, z, 8) < 0.7 else "!leaf1"
    if z < 34:
        return "!L2" if 14 <= z < 28 and x % 12 in (4, 5, 6, 7) and z % 8 > 2 else "!E2"
    return "!L3" if (x + z) % 41 < 3 or z > 50 else "!C2"


def window(facing, view=street):
    p = mount(3, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = warm(lit)
    l0, l1, sill, spring, crown = WINDOW
    wide, mid, rise = l1 - l0, (l1 - l0) / 2, crown - spring
    arch = spring - sill

    def inside(x, z, inset):
        a, half = x + 0.5 - mid, mid - inset
        if z < arch:
            return abs(a) < half and z >= inset
        return (a / half) ** 2 + ((z + 0.5 - arch) / (rise - inset)) ** 2 < 1

    def face(x, z):
        if not inside(x, z, 0):
            return None
        if not inside(x, z, 2):
            return "!S0"
        if z in (arch, arch + 1) or z < arch and (x in BARS or z in RAILS) or x in BARS[1:4]:
            return "!S0"
        return view(x, z)

    p.front(1, l0, l1, sill, crown, face)
    p.box(l0 - 2, l1 + 2, 0, 4, sill - 3, sill, "!" + shine, *steps(p, (deep, CHERRY_DIM[2]), (base, CHERRY_DIM[0]), (shine, CHERRY_DIM[0])))
    return p.finish(outer=True, ink="OUT")


def shelf(facing):
    p = mount(2, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = warm(lit)
    wood = backing(lit, 27, True, tuple(range(0, 56, 8)))
    white, cream, grey = ("L3", "E3", "E2") if lit else ("E3", "E2", "E1")
    kraft, fold = ("O1", "P2") if lit else ("P2", "P1")
    p.box(4, 60, 0, 2, 34, 86, "!" + shine, lambda l, z: "!" + deep if z in (0, 51) else wood(l, z), cherry(flank, 28, True))
    for z in (42, 57, 72):
        p.box(4, 60, 0, 8, z, z + 2, "!" + shine, *steps(p, (deep, CHERRY_DIM[2]), (shine, CHERRY_DIM[0])))

    def bag(l, z):
        if z >= 8:
            return "!" + fold
        return "!" + ("S0" if 2 <= z <= 4 and 1 <= l <= 4 else kraft)

    for l in (8, 17, 26):
        p.box(l, l + 6, 2, 6, 44, 54, "!" + kraft, bag, "!" + fold)
    for l in (38, 45, 52):
        p.box(l, l + 5, 2, 6, 44, 48 + (l % 3), "!" + white, "!" + cream, "!" + grey)
    for l in range(8, 34, 6):
        p.box(l, l + 4, 2, 6, 59, 63, "!W2", "!" + white, "!" + grey)
    for l in (38, 46):
        p.box(l, l + 6, 2, 6, 59, 67, "!S1", lambda x, z: "!" + ("S0" if z > 5 else ("R2", "G3", "W3")[(x + z) % 3]), "!S0")
    for l in range(10, 56, 7):
        p.box(l, l + 4, 2, 6, 74, 77 + (l % 2), "!" + white, "!" + cream, "!" + grey)
    return p.finish(outer=True, ink="R0")


def disc(p, mid, height, r, paint):
    def at(fn):
        def g(x, z):
            dx, dz = x + 0.5 - r, z + 0.5 - r
            k = math.hypot(dx, dz)
            return fn(dx, dz, k) if k <= r else None

        return g

    p.front(1, mid - r, mid + r, height - r, height + r, at(lambda dx, dz, k: "!OUT"))
    p.front(2, mid - r, mid + r, height - r, height + r, at(paint))


def clock(facing):
    p = mount(1, facing)
    r = 10

    def hand(dx, dz, ax, az, reach):
        along, across = dx * ax + dz * az, dx * az - dz * ax
        return 0 <= along <= reach and abs(across) < 0.75

    def paint(dx, dz, k):
        if k > r - 2:
            return "!S1" if dz > 0 and dx < 0 else "!S0"
        if k < 1.2 or hand(dx, dz, 0.5, 0.87, 6.5) or hand(dx, dz, -0.87, 0.3, 4.5):
            return "!OUT"
        if k > r - 4 and (abs(dx) < 0.7 or abs(dz) < 0.7):
            return "!S2"
        return "!L3"

    disc(p, 16, 64, r, paint)
    return p.finish(outer=True, ink="OUT")


def mirror(facing):
    p = mount(1, facing)
    r = 12

    def paint(dx, dz, k):
        if k > r - 2:
            return "!K2" if dz > 0 and dx < 0 else "!R2"
        if -4 < dx - dz < -1 or 5 < dx - dz < 6:
            return "!L3"
        return "!L1" if dz < -4 else "!L2"

    disc(p, 16, 58, r, paint)
    return p.finish(outer=True, ink="R0")


def lamp(facing):
    p = mount(1, facing)
    p.box(14, 18, 0, 1, 76, 82, None, "!S1", "!S0")
    p.box(15, 17, 1, 9, 79, 81, "!S2", "!S1", "!S0")
    p.box(15, 17, 8, 10, 76, 79, None, "!S1", "!S0")
    p.lathe(16, 9, 68, 76, lambda z: 2 + (76 - z) * 0.85, lambda nx, z, w: "F3" if z == 68 else ("S1" if nx < -0.3 else ("OUT" if nx > 0.5 else "S0")), "S1")
    return p.finish(outer=True, ink="OUT")


def stone(w, d, seed):
    def fn(l, b):
        if min(l, b, w - 1 - l, d - 1 - b) == 0:
            return "!S2"
        return "!S2" if h2(l // 2, b, seed) < 0.07 else "!S1"

    return fn


def cabinet(p, l0, l1, d0, d1, tall, seed, step, pulls=False):
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = tones(lit)
    wood, end = walnut(lit, seed, True), walnut(flank, seed + 1, True)

    def front(l, z):
        if z < 3:
            return "!S0"
        x = l % step
        if x == 0 and l or z == tall - 1:
            return "!" + deep
        if x == 1 and l > 1:
            return "!" + shine
        if pulls and x in (step - 4, step - 3) and 15 <= z <= 20:
            return "!S0"
        return wood(l, z)

    p.box(l0, l1, d0, d1, 0, tall, None, front, lambda d, z: "!S0" if z < 3 else end(d, z))


def counter(facing):
    p = Prop(1, 3, 120, facing) if facing == "c" else Prop(3, 1, 120, facing)
    cabinet(p, 2, 94, 3, 29, COUNTER_TOP - 4, 12, 23)
    for l in (10, 46, 82):
        p.box(l, l + 2, 29, 31, 0, 6, None, "!S1", "!S0")
    p.box(6, 90, 29, 31, 5, 7, "!S2", "!S1", "!S0")
    p.box(0, 96, 1, 31, COUNTER_TOP - 4, COUNTER_TOP, stone(96, 30, 9), *steps(p, *STONE))
    return p.finish(ink="OUT")


def vitrine(wide, lit, goods):
    frame, inner, glint, ledge = ("L3", "E3", "L3", "L1") if lit else ("L2", "E2", "E3", "S3")
    tall = SHOWCASE[1] - SHOWCASE[0]

    def fn(x, z):
        if x in (0, wide - 1) or z in (0, tall - 1):
            return "!" + frame
        if z == tall - 2:
            return "!F4"
        if z in (8, 15):
            return "!" + ledge
        row = 0 if z < 8 else (1 if z < 15 else 2)
        slot, u, up = (x - 3) // 6, (x - 3) % 6, z - (1, 9, 16)[row]
        if goods and x >= 3 and slot < (wide - 5) // 6 and u < 4:
            rows = GOODS[int(h2(slot, row, 31) * len(GOODS))]
            if up < len(rows):
                return "!" + rows[up]
        return "!" + (glint if (x + z) % 19 < 2 else inner)

    return fn


def showcase(facing):
    p = Prop(1, 2, 120, facing) if facing == "c" else Prop(2, 1, 120, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    z0, z1 = SHOWCASE
    cabinet(p, 2, 62, 3, 29, z0 - 2, 17, 20)
    p.box(0, 64, 1, 31, z0 - 2, z0, stone(64, 30, 5), *steps(p, ("S1", "S0"), ("S2", "S1")))
    lid = lambda l, b: "!L3" if min(l, b, 57 - l, 21 - b) < 2 or (l + b) % 11 < 2 else "!L2"
    p.box(3, 61, 5, 27, z0, z1, lid, vitrine(58, lit, True), vitrine(22, flank, False))
    return p.finish(ink="OUT")


def backbar(facing):
    p = Prop(1, 3, 120, facing) if facing == "c" else Prop(3, 1, 120, facing)
    cabinet(p, 2, 94, 2, 28, BACKBAR_TOP - 4, 23, 23, True)

    def fridge(x, z):
        if min(x, 18 - x, z, 17 - z) == 0:
            return "!S1"
        if z == 8:
            return "!S2"
        if x % 3 == 1 and z % 8 in (2, 3, 4, 5):
            return "!" + (("N2", "F2", "L3", "R3")[x // 3 % 4] if z % 8 == 5 else "B2")
        return "!B1" if (x + z) % 13 else "!B2"

    p.front(28, 27, 46, 5, 23, fridge)
    p.box(0, 96, 0, 30, BACKBAR_TOP - 4, BACKBAR_TOP, stone(96, 30, 3), *steps(p, *STONE))
    return p.finish(ink="OUT")


def table():
    p = Prop(1, 1, 64)

    def top(nx, ny, z):
        if math.hypot(nx, ny) > 0.9:
            return "W5" if nx + ny < -0.3 else "W2"
        return "W4" if h2(int((nx - ny) * 15), int((nx + ny) * 1.7), 23) < 0.24 else "W3"

    p.lathe(16, 16, 0, 2, 14, iron_round, "S2")
    p.lathe(16, 16, 2, DESK_TOP - 2, lambda z: 4 if z in (3, 4, 10, 11) else 2.4, turned)
    p.lathe(16, 16, DESK_TOP - 2, DESK_TOP, ROUND_TOP, lambda nx, z, w: turned(nx), top)
    return p.finish(ink="OUT")


def slab(p, l1, d0, d1, thick, seed, cross=()):
    grain = top_wood(True, seed, False, (), cross)
    top = lambda l, d: "!W2" if min(l, l1 - 1 - l, d, d1 - d0 - 1 - d) == 0 else grain(l, d)
    p.box(0, l1, d0, d1, DESK_TOP - thick, DESK_TOP, top, *steps(p, *EDGE[-thick:]))


def pendant(p, l, d):
    z0, z1 = PENDANT

    def shade(nx, z, w):
        if z == z0:
            return "F4" if abs(nx) < 0.55 else "F3"
        return "S1" if nx < -0.3 else ("OUT" if nx > 0.5 else "S0")

    p.lathe(l, d, z0, z0 + 8, lambda z: 7.5 - (z - z0) * 0.72, shade)
    p.lathe(l, d, z0 + 8, z0 + 10, 1.6, shade, "S1")
    for z in range(z0 + 10, z1):
        x, y = p.at(l, d, z)
        p.c.put(x, y, "S0", z)


def long_table(facing):
    p = Prop(1, 3, 176, facing) if facing == "c" else Prop(3, 1, 176, facing)
    for l in (8, 85):
        for d in (5, 25):
            p.box(l, l + 3, d, d + 3, 0, DESK_TOP - 3, None, "!S1", "!S0")
        p.box(l, l + 3, 5, 28, 0, 2, "!S2", "!S1", "!S0")
    p.box(11, 85, 15, 17, 5, 7, "!S2", "!S1", "!S0")
    slab(p, 96, 1, 31, 3, 31, (10, 20))
    for l in (16, 48, 80):
        pendant(p, l, 16)
    return p.finish(ink="OUT")


def bar(facing):
    p = Prop(1, 3, 82, facing) if facing == "c" else Prop(3, 1, 82, facing)
    d0, d1 = LEDGE
    for l in (3, 47, 91):
        for d in (d0 + 1, d1 - 4):
            p.box(l, l + 2, d, d + 2, 0, DESK_TOP - 2, None, "!S1", "!S0")
    p.box(3, 93, d1 - 4, d1 - 2, 4, 6, "!S2", "!S1", "!S0")
    slab(p, 96, d0, d1, 2, 37)
    return p.finish(ink="OUT")


def rect_table(facing):
    p = Prop(1, 2, 64, facing) if facing == "c" else Prop(2, 1, 64, facing)
    for l in (7, 54):
        p.box(l - 1, l + 4, 6, 26, 0, 2, "!S2", "!S1", "!S0")
        p.box(l, l + 3, 14, 18, 2, DESK_TOP - 3, None, "!S1", "!S0")
    p.box(10, 54, 15, 17, 5, 7, "!S2", "!S1", "!S0")
    slab(p, 64, 1, 31, 3, 43, (15,))
    return p.finish(ink="OUT")


def fluted(lit, tall):
    glint, base, groove = ("W4", "W3", "W1") if lit else ("W3", "W2", "W0")

    def fn(l, z):
        return "!" + (glint if z >= tall - 2 else (groove, glint, base, base)[l % 4])

    return fn


def feet(p):
    for l in (1, 58):
        p.box(l, l + 5, 7, 25, 0, 2, "!S2", "!S1", "!S0")


def partition(facing):
    p = Prop(1, 2, 112, facing) if facing == "c" else Prop(2, 1, 112, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    z0, z1 = FENCE
    feet(p)
    p.box(0, 64, 13, 19, 0, 2, None, "!S1", "!S0")
    p.box(0, 64, 13, 19, 2, z1, "!W5", fluted(lit, z1 - 2), walnut(flank, 52, True))
    p.box(0, 64, 12, 20, z1, z1 + 2, "!W5", *steps(p, *EDGE[1:]))
    return p.finish(ink="OUT")


def low_partition(facing):
    p = Prop(1, 2, 96, facing) if facing == "c" else Prop(2, 1, 96, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = tones(lit)
    z0, z1 = LOW
    wood = walnut(lit, 71)
    pale, mid, glint = ("L2", "L1", "L3") if lit else ("L1", "C1", "L2")

    def panel(l, z):
        u = l % 32
        if 3 <= u <= 28 and 3 <= z <= z0 - 3:
            if u == 3 or z == z0 - 3:
                return "!" + deep
            if u == 28 or z == 3:
                return "!" + shine
        return wood(l, z)

    def reed(l, z):
        if z == z1 - z0 - 5:
            return "!" + glint
        return "!" + (pale if l % 3 else mid)

    feet(p)
    p.box(0, 64, 12, 20, 0, z0, None, panel, walnut(flank, 72, True))
    p.box(0, 64, 11, 21, z0, z0 + 2, "!W5", *steps(p, *EDGE[1:]))
    p.front(16, 2, 62, z0 + 2, z1 - 2, reed)
    for l in (0, 31, 62):
        p.box(l, l + 2, 15, 17, z0 + 2, z1, "!S2", "!S1", "!S0")
    p.box(0, 64, 15, 17, z1 - 2, z1, "!S2", "!S1", "!S0")
    return p.finish(ink="OUT")


def channel(lit):
    base, seam, sheen = ("S0", "OUT", "S1") if lit else ("OUT", "OUT", "S0")

    def fn(l, z):
        if z >= 18:
            return "!" + sheen
        return "!" + (seam if l % 8 == 0 else (sheen if l % 8 == 1 else base))

    return fn


def sofa(facing, away=False):
    p = Prop(1, 1, 64 if away else 96, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    tall = SCREEN[away]
    near = 0 if away else 1

    def part(s0, s1, z0, z1, top, face, side):
        p.box(0, CELL, *span(away, s0, s1), z0, z1, top, face, side)

    hide, shade = "!" + CHARCOAL[not ahead], "!" + CHARCOAL[not flank]
    edge = lambda deep: lambda l, d: "!S0" if l == 0 else ("!S2" if d == (deep - 1) * near else "!S1")
    front = lambda l, z: "!S1" if z == 3 and ahead else hide
    part(-10, 14, 0, 3, None, "!" + LEGS[not ahead], "!" + LEGS[not flank])
    part(-4, 15, 3, SEAT_TOP, edge(19), front, shade)
    part(-10, -4, 3, 22, edge(6), channel(ahead), shade)
    part(-12, -10, 0, tall, "!W5", fluted(ahead, tall), walnut(flank, 62, True))
    p.extra = {**rest(facing, away), "body": [-CELL, -CELL, 0, 0]}
    return p.finish(ink="OUT")


def perch(facing, away):
    p = Prop(1, 1, 64, facing)
    ahead, flank = lit_face(p), lit_face(p, False)

    def part(a, b, s0, s1, z0, z1, cap, pair, face=None, side=True):
        p.box(a, b, *span(away, s0, s1), z0, z1, cap and "!" + cap, face or "!" + pair[not ahead], "!" + pair[not flank] if side else None)

    p.extra = rest(facing, away)
    return p, part, ahead


def rattan(facing, away=False):
    p, part, ahead = perch(facing, away)
    l0, l1 = WIDE
    weave = CANE if ahead else CANE[::-1]
    for l in (l0, l1 - 2):
        for s in (1, DEEP - 2):
            part(l, l + 2, s, s + 2, 0, 4, None, LEGS)
    part(l0, l1, 1, DEEP, 4, 5, "W4", LEGS)
    part(l0 + 1, l1 - 1, 2, DEEP - 1, 5, SEAT_TOP, "S1", CHARCOAL)
    for l in (l0, l1 - 2):
        part(l, l + 2, 0, 2, 5, 19, None, TIMBER)
    part(l0 + 2, l1 - 2, 0, 1, 5, 9, None, TIMBER, side=False)
    part(l0 + 2, l1 - 2, 0, 1, 9, 18, None, CANE, lambda l, z: "!" + weave[(l + z) % 2], False)
    part(l0, l1, 0, 2, 18, 21, "W5", TIMBER)
    return p.finish(outer=True, ink="OUT")


def bentwood(facing, away=False):
    p, part, ahead = perch(facing, away)
    l0, l1 = WIDE
    for l in (l0 + 1, l1 - 3):
        for s in (2, DEEP - 3):
            part(l, l + 2, s, s + 2, 0, 5, None, LEGS)
    part(l0, l1, 1, DEEP, 5, SEAT_TOP, "W4", TIMBER)
    for l in (l0, l1 - 2):
        part(l, l + 2, 0, 2, SEAT_TOP, 18, None, TIMBER)
    wood, gap = TIMBER[not ahead], LEGS[not ahead]
    part(l0 + 2, l1 - 2, 0, 1, 5, 18, None, TIMBER, lambda l, z: "!" + (gap if z in (5, 6, 9, 10) else wood), False)
    part(l0, l1, 0, 2, 18, 22, "W5", TIMBER)
    return p.finish(outer=True, ink="OUT")


def stool(facing):
    p, part, ahead = perch(facing, True)
    l0, l1 = WIDE
    for l in (l0 + 2, l1 - 4):
        for s in (3, DEEP - 5):
            part(l, l + 2, s, s + 2, 0, 5, None, STEEL)
    seat = lambda nx, ny, z: "W3" if math.hypot(nx, ny) > 0.8 else "W4"
    p.lathe(16, span(True, 8, 8)[0], 5, SEAT_TOP, 6.5, lambda nx, z, w: turned(nx), seat)
    return p.finish(outer=True, ink="OUT")


def blade(p, x0, y0, angle, long, wide, shades, z):
    dark, base, light = shades
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = x0 + ca * long / 2, y0 - sa * long / 2
    for y in range(int(cy - long), int(cy + long) + 1):
        for x in range(int(cx - long), int(cx + long) + 1):
            dx, dy = x + 0.5 - cx, cy - (y + 0.5)
            u, v = dx * ca + dy * sa, dy * ca - dx * sa
            if (u / (long / 2)) ** 2 + (v / (wide / 2)) ** 2 <= 1:
                p.c.put(x, y, light if abs(v) < 0.6 and u < long * 0.3 else (base if v * ca >= 0 else dark), z)


def plant():
    p = Prop(1, 1, 96)
    soil = lambda l, b: "!S2" if min(l, b, 17 - l, 17 - b) < 2 else ("!W1" if h2(l, b, 3) < 0.8 else "!W2")
    p.box(7, 25, 7, 25, 0, 13, soil, lambda l, z: "!S2" if z == 12 else "!S1", lambda l, z: "!S1" if z == 12 else "!S0")
    x, y = p.at(16, 16, 13)
    for k in range(34):
        p.c.put(x + (1 if 12 < k < 24 else 0), y - k, "W2", 20 + k)
    leaves = ((5, 205, 13, 7), (8, -25, 14, 7), (12, 160, 15, 8), (15, 30, 15, 8), (19, 195, 14, 7), (22, 5, 14, 8),
              (26, 140, 13, 7), (29, 50, 13, 7), (32, 105, 12, 7), (34, 75, 11, 6))
    for k, (up, turn, long, wide) in enumerate(leaves):
        blade(p, x, y - up, math.radians(turn), long, wide, ("V1", "V2", "V3") if k % 2 else ("V1", "N1", "N2"), 60 + 6 * k)
    return p.finish(outer=True, ink="OUT")


def seat(make, away):
    return lambda facing: make(facing, away)


def machine(p, l, d):
    lit, flank = lit_face(p), lit_face(p, False)
    steel, dull = ("L3", "L2") if lit else ("L2", "L1")

    def front(x, z):
        if z >= 9:
            return "!S0" if z == 10 and x % 6 == 3 else "!" + steel
        if z >= 5:
            return "!" + ("F1" if (x, z) == (17, 7) else ("L2" if z == 7 and x in (3, 6, 9) else "S0"))
        if x % 9 in (4, 5, 6):
            return "!S1" if z >= 3 else ("!S0" if x % 9 == 5 else "!" + dull)
        return "!" + dull

    p.box(l, l + 22, d, d + 12, 0, 2, lambda x, y: "!S2" if (x + y) % 2 else "!S1", "!S1", "!S0")
    p.box(l + 1, l + 21, d, d + 7, 2, 14, lambda x, y: "!E3" if x % 5 == 2 and y % 3 == 1 else "!" + steel, front, "!" + ("L2" if flank else "L1"))


def cake(p, m):
    crust = lambda nx, q, w: "E3" if q == 7 else ("R3" if nx < 0.1 else "R2")
    icing = lambda nx, ny, q: "R2" if math.hypot(nx, ny) < 0.3 else ("E3" if math.hypot(nx, ny) < 0.8 else "Q2")
    p.lathe(m, m, 0, 1, 5, lambda nx, q, w: "E1", "E2")
    p.lathe(m, m, 1, 4, 1.6, lambda nx, q, w: "E2" if nx < 0 else "E1")
    p.lathe(m, m, 4, 5, 6.5, lambda nx, q, w: "E2" if nx < 0.3 else "E1", "E3")
    p.lathe(m, m, 5, 10, 5, crust, icing)


def cup(p, m):
    p.lathe(m, m, 0, 1, 4, lambda nx, q, w: "E2", "E3")
    p.lathe(m, m, 1, 4, lambda q: 2 + (q - 1) * 0.4, lambda nx, q, w: "L3" if nx < 0.2 else "E2", "W2")


def grinder(p, m):
    p.lathe(m, m, 0, 8, 4, lambda nx, q, w: "S1" if nx < -0.2 else "S0", "S1")
    p.lathe(m, m, 8, 14, lambda q: 2.2 + (q - 8) * 0.5, lambda nx, q, w: "W2" if q < 11 else ("L2" if nx < 0 else "L1"), "S1")


def register(p, l, d):
    screen = lambda x, z: "!S0" if min(x, 7 - x, z, 6 - z) == 0 else ("!L3" if z in (2, 4) and 2 <= x < 5 else "!B2")
    p.box(l, l + 8, d, d + 6, 0, 1, "!S2", "!S1", "!S0")
    p.box(l + 3, l + 5, d + 2, d + 4, 1, 4, None, "!S1", "!S0")
    p.box(l, l + 8, d + 3, d + 4, 4, 11, "!S1", screen, "!S0")


def sprig(p, m):
    p.lathe(m, m, 0, 6, lambda q: (2.6, 2.6, 2.4, 2, 1.4, 1.4)[q], lambda nx, q, w: "L3" if nx < -0.2 else ("L2" if nx < 0.5 else "L1"), "L1")
    x, y = p.at(m, m, 6)
    for dx, tall in ((-3, 7), (1, 10), (4, 6)):
        for j in range(tall):
            u = x + round(dx * j / tall)
            p.c.put(u, y - j, "N1", 58)
            if j > 1 and j % 2 == 0:
                p.c.put(u + (1 if dx > 0 else -1), y - j, "N2", 60)


CATALOG = [
    ("front_cafe_door_c", front_door, "c", 1, 2, True), ("front_cafe_door_r", front_door, "r", 2, 1, True),
    ("cafe_counter_c", counter, "c", 1, 3, False), ("cafe_counter_r", counter, "r", 3, 1, False),
    ("cafe_table", table, None, 1, 1, False),
    ("cafe_table_long_c", long_table, "c", 1, 3, False), ("cafe_table_long_r", long_table, "r", 3, 1, False),
    ("cafe_chair_c", seat(rattan, False), "c", 1, 1, False), ("cafe_chair_r", seat(rattan, False), "r", 1, 1, False),
    ("cafe_chair_back_c", seat(rattan, True), "c", 1, 1, False), ("cafe_chair_back_r", seat(rattan, True), "r", 1, 1, False),
    ("cafe_showcase_c", showcase, "c", 1, 2, False), ("cafe_showcase_r", showcase, "r", 2, 1, False),
    ("cafe_backbar_c", backbar, "c", 1, 3, False), ("cafe_backbar_r", backbar, "r", 3, 1, False),
    ("cafe_bar_c", bar, "c", 1, 3, False), ("cafe_bar_r", bar, "r", 3, 1, False),
    ("cafe_bentwood_c", seat(bentwood, False), "c", 1, 1, False), ("cafe_bentwood_r", seat(bentwood, False), "r", 1, 1, False),
    ("cafe_bentwood_back_c", seat(bentwood, True), "c", 1, 1, False), ("cafe_bentwood_back_r", seat(bentwood, True), "r", 1, 1, False),
    ("cafe_stool_c", stool, "c", 1, 1, False), ("cafe_stool_r", stool, "r", 1, 1, False),
    ("cafe_plant", plant, None, 1, 1, False),
    ("cafe_table_rect_c", rect_table, "c", 1, 2, False), ("cafe_table_rect_r", rect_table, "r", 2, 1, False),
    ("cafe_partition_c", partition, "c", 1, 2, True), ("cafe_partition_r", partition, "r", 2, 1, True),
    ("cafe_partition_low_c", low_partition, "c", 1, 2, False), ("cafe_partition_low_r", low_partition, "r", 2, 1, False),
    ("cafe_sofa_c", seat(sofa, False), "c", 1, 1, True), ("cafe_sofa_r", seat(sofa, False), "r", 1, 1, True),
    ("cafe_sofa_back_c", seat(sofa, True), "c", 1, 1, False), ("cafe_sofa_back_r", seat(sofa, True), "r", 1, 1, False),
]
PIECES = (("wall_cafe_door", wall_door, 2), ("wall_menu_board", menu_board, 2), ("wall_cafe_window", window, 3), ("wall_cafe_shelf", shelf, 2),
          ("wall_cafe_clock", clock, 1), ("wall_cafe_lamp", lamp, 1), ("wall_cafe_mirror", mirror, 1))
ROUND = {"item_cake": round_item(5, cake), "item_cafe_cup": round_item(4, cup), "item_cafe_grinder": round_item(4, grinder),
         "item_cafe_sprig": round_item(2.6, sprig)}
BOXED = {"item_espresso": box_item(22, 12, machine), "item_cafe_register": box_item(8, 6, register)}
