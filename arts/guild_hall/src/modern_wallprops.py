import math

from iso import h2
from modern_props import BOARD, card, star, steps
from modern_wood import lit_face, oak, slats
from wallprops import flat, mount


def poster(l, z):
    x, y = l - 43, 46 - z
    if not (0 <= x < 34 and 0 <= y < 42):
        return None
    if y < 27:
        return star(x + 0.5 - 17, 13.5 - y, 10.5, "!E3") or ("!N1" if (x - y) % 18 < 2 else "!V1")
    if y in (29, 30) and 4 <= x < 30:
        return "!S0"
    if y >= 33 and y % 3 == 0 and 4 <= x < 28 - (y - 33) * 2:
        return "!S4"
    return "!L3"


GRAND_CARDS = [card(5, 26, 17, 20, "B2", 21), card(24, 26, 17, 20, "R3", 22), card(5, 4, 17, 20, "N1", 23), card(24, 4, 17, 20, "O1", 24),
               card(79, 26, 17, 20, "G3", 25), card(98, 26, 17, 20, "B1", 26), card(79, 4, 17, 20, "R2", 27), card(98, 4, 17, 20, "B2", 28)]


def grand_board(facing):
    p = mount(4, facing)
    frame = oak(lit_face(p), 7)

    def face(l, z):
        e = min(l, 121 - l, z, 63 - z)
        if e < 3:
            return frame(l, z)
        if e == 3:
            return "!S2"
        x, y = l - 1, z - 1
        if y >= 51:
            if 5 <= x < 13:
                return star(x + 0.5 - 9, y + 0.5 - 55.5, 4.4) or "!E3"
            if y in (55, 56) and 17 <= x < 46 and x % 9 != 8:
                return "!S1"
            return "!S4" if y == 55 and 88 <= x < 114 and x % 3 else "!E3"
        for fn in [poster] + GRAND_CARDS:
            c = fn(x, y)
            if c:
                return c
        return "!E2"

    p.box(3, 125, 0, 5, 17, 81, "!P3", face, oak(lit_face(p, False), 4, True))
    return p.finish(outer=True, ink="W3")


def wall_art(facing):
    p = mount(2, facing)

    def canvas(l, z):
        e = min(l, 37 - l, z, 59 - z)
        if e < 3:
            return "!S1" if e == 0 else "!L3"
        x, y = l + 0.5 - 19, z + 0.5 - 30
        if math.hypot(x - 3, y - 11) < 9.5:
            return "!R4" if x + y < 10 else "!R3"
        r = math.hypot(x + 14, y + 22)
        if r < 24:
            return "!N1" if r < 14 else ("!E3" if r < 15.4 else "!N2")
        if math.hypot(x - 14, y + 20) < 15:
            return "!O1"
        return "!E2" if y < -2 else "!E3"

    p.box(13, 51, 0, 3, 20, 80, "!S2", canvas, "!S0")
    return p.finish(outer=True, ink="S2")


def window(facing):
    p = mount(2, facing)
    towers = [(0, 7, 27), (6, 13, 38), (12, 17, 24), (18, 26, 44), (25, 30, 30), (31, 37, 40), (36, 44, 26), (43, 50, 35)]

    def view(l, z):
        bush = 11 + 4 * math.sin(l * 0.42) + 2.5 * math.sin(l * 0.97 + 1)
        if z < bush:
            return "!N2" if z > bush - 3 or h2(l // 2, z // 2, 5) < 0.28 else "!N1"
        for k, (a, b, top) in enumerate(towers):
            if a <= l < b and z < top:
                if l == b - 1:
                    return "!E1"
                return "!L2" if (l - a) % 2 == 1 and z % 3 < 2 else ("!E2" if k % 2 else "!E3")
        puff = z + (h2(l // 6, z // 3, 3) - 0.5) * 5
        return "!L3" if 47 < puff < 51 and l % 23 > 7 or puff < 30 else "!L2"

    def face(l, z):
        if min(l, 53 - l, z, 61 - z) < 2 or l in (17, 35) or z == 44:
            return "!S1" if l in (0, 17, 35, 53) or z in (0, 44, 61) else "!S2"
        return view(l - 2, z - 2)

    flat(p, lambda l, z: face(l - 5, z - 20) if 5 <= l < 59 and 20 <= z < 82 else None, 1)
    p.box(3, 61, 0, 5, 17, 20, "!P3", *steps(p, *BOARD))
    return p.finish(outer=True, ink="S1")


def uplight(facing):
    p = mount(1, facing)
    bar = lambda l, z: "!S1" if z < 2 or z > 35 else ("!F3" if l in (0, 7) else ("!L3" if l in (3, 4) else "!F4"))
    p.box(12, 20, 0, 3, 34, 72, "!S2", bar, "!F3")
    return p.finish(outer=True, ink="T1")


def painting(facing):
    p = mount(2, facing)

    def face(l, z):
        e = min(l, 45 - l, z, 35 - z)
        if e < 3:
            return "!S1" if e == 0 else "!L3"
        x, y = l - 2, z - 2
        for k, (base, amp, w, tone) in enumerate(((6, 3, 0.2, "V1"), (11, 3, 0.16, "N1"), (16, 3.4, 0.19, "N2"), (21, 2.6, 0.23, "E1"))):
            if y < base + amp * math.sin(x * w + k * 1.7):
                return "!" + tone
        return "!R4" if math.hypot(x - 30, y - 26) < 3 else "!E3"

    p.box(9, 55, 0, 3, 38, 74, "!S2", face, "!S0")
    return p.finish(outer=True, ink="S2")


def glass_door(facing, d=0):
    p = mount(2, facing)
    frame = slats(lit_face(p))

    def face(l, z):
        if min(l, 43 - l) < 3 or z >= 66:
            return frame(l, 0) if z < 66 else oak(lit_face(p), 3)(l, z)
        x = l - 3
        if x in (0, 18, 19, 37) or z in (0, 1, 2, 65):
            return "!S1"
        if x in (15, 16, 21, 22) and 20 <= z < 48:
            return "!S0" if x in (16, 22) else "!S2"
        if z in (34, 35):
            return "!L3"
        k = (z - x * 1.2) % 44
        bush = 8 + 3 * math.sin(x * 0.5) + 2 * math.sin(x * 1.1)
        return "!L3" if k < 8 or 11 <= k < 13 else (("!N1" if (x + z) % 3 else "!N2") if z < bush else "!L2")

    p.box(10, 54, d, d + 3, 0, 70, "!P3", face, oak(lit_face(p, False), 2, True))
    p.box(8, 56, d, d + 7, 0, 2, "!E2", *steps(p, ("S4", "S3"), ("E1", "S4")))
    p.box(22, 42, d, d + 5, 73, 79, "!N2", lambda l, z: "!L3" if z in (2, 3) and 5 <= l < 15 else "!N1", "!V1")
    return p.finish(outer=True, ink="W2")


PIECES = (("wall_grand_board", grand_board, 4), ("wall_canvas", wall_art, 2), ("wall_city_window", window, 2), ("wall_painting", painting, 2),
          ("wall_glass_door", glass_door, 2), ("wall_uplight", uplight, 1))
