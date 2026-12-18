import math

from iso import h2
from kit import Prop
from modern_floor import ivory
from modern_props import leaf, rimmed, steps
from modern_wallprops import glass_door
from modern_wood import lit_face, oak
from wallprops import flat, mount

TROUGH = 15
FRONT = 24
BLADES, SPRAYS = 27, 16
DOORS = ((2, 20), (21, 39), (40, 58))


def long_planter(facing):
    p = Prop(1, 3, 124, facing) if facing == "c" else Prop(3, 1, 124, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    stone, end = ivory(92, 12, 21, 2), ivory(18, 12, 23, 1)
    p.box(4, 92, 9, 23, 0, 2, None, "!S1", "!S0")
    band = lambda lit: lambda l, z: "!" + (("G3" if lit else "G2") if z == 10 else ("E3" if lit else "E2")) if z >= 10 else None
    p.box(2, 94, 7, 25, 2, TROUGH, None, lambda l, z: band(ahead)(l, z) or stone(l, z), lambda d, z: band(flank)(d, z) or end(d, z))
    p.box(1, 95, 6, 26, TROUGH, TROUGH + 2, rimmed(lambda l, d: "W1" if h2(l, d, 6) < 0.7 else "W2", 94, 20, "!L3"), *steps(p, ("E2", "E1"), ("E3", "E2")))
    for k in range(SPRAYS):
        l, d = 4 + k * 5.9, 11 + k % 2 * 10
        x, y = p.at(l, d, TROUGH + 2)
        leaf(p.c, x, y - 3, 0.5 + h2(k, 3, 41) * 2.1, 5, 2.3, 100 + sum(p.ab(l, d)))
    for k in range(BLADES):
        l, d = 5 + k * 3.3, 13 + k % 2 * 6
        ang, length = 1.57 + (h2(k, 1, 43) - 0.5) * 0.56, 9 + round(h2(k, 2, 47) * 5)
        x, y = p.at(l, d, TROUGH + 2)
        leaf(p.c, x + round(math.cos(ang) * length), y - round(math.sin(ang) * length) + 1, ang, length, 2.7, 300 + sum(p.ab(l, d)))
    return p.finish(gap=40, outer=True, ink="V0")


def locker(facing):
    p = Prop(1, 2, 116, facing) if facing == "c" else Prop(2, 1, 116, facing)
    ahead = lit_face(p)
    wood = oak(ahead, 27, True)
    face, edge = ("E3", "E1") if ahead else ("E2", "S4")

    def front(l, z):
        if z < 3:
            return "!S1"
        y = (z - 4) % 19
        for l0, l1 in DOORS:
            if l0 <= l < l1 and 4 <= z < 61:
                x = l - l0
                if y == 18 or x == 0:
                    return "!" + edge
                if y == 13 and 6 <= x < 12:
                    return "!G3" if x % 2 else "!G2"
                if x == 15 and 6 <= y < 11:
                    return "!S1"
                return "!" + face
        return wood(l, z)

    p.box(2, 62, 6, 28, 0, 63, oak(True, 29), front, oak(lit_face(p, False), 28, True))
    return p.finish(ink="W3")


def water_purifier():
    p = Prop(1, 1, 84)

    def front(l, z):
        if z < 2:
            return "!S1"
        if 2 <= l < 12 and 30 <= z < 39:
            if z in (34, 35) and l in (3, 4):
                return "!A3"
            if z in (34, 35) and l in (9, 10):
                return "!R3"
            return "!S0" if min(l - 2, 11 - l, z - 30, 38 - z) else "!S1"
        if 2 <= l < 12 and 12 <= z < 27:
            if z < 14:
                return "!S3"
            if l in (6, 7) and z >= 22:
                return "!S4"
            return "!S0" if z >= 24 else "!S1"
        return "!E3"

    p.box(9, 23, 10, 24, 0, 42, "!L3", front, lambda d, z: "!S1" if z < 2 else "!E2")
    return p.finish(ink="T1")


def front_glass_door(facing):
    return glass_door(facing, FRONT)


def wall_clock(facing):
    p = mount(1, facing)
    lit = lit_face(p)

    def face(l, z):
        x, y = l + 0.5 - 16, z + 0.5 - 66
        r = math.hypot(x, y)
        if r >= 9.6:
            return None
        if r > 8:
            return "!S1" if lit else "!S0"
        if l == 15 and 0 <= y < 6 or z == 65 and 0 <= x < 5:
            return "!OUT"
        if r > 6 and (abs(x) < 1 or abs(y) < 1):
            return "!S2"
        return "!L3" if lit else "!E3"

    flat(p, face, 1)
    return p.finish(outer=True, ink="S1")


CATALOG = [
    ("long_planter_c", long_planter, "c", 1, 3, False), ("long_planter_r", long_planter, "r", 3, 1, False),
    ("locker_c", locker, "c", 1, 2, True), ("locker_r", locker, "r", 2, 1, True),
    ("front_glass_door_c", front_glass_door, "c", 1, 2, True), ("front_glass_door_r", front_glass_door, "r", 2, 1, True),
    ("water_purifier", water_purifier, None, 1, 1, False),
]
PIECES = (("wall_clock", wall_clock, 1),)
