from modern_floor import ivory
from modern_wood import DIM, LIT, oak
from walls import WALL, Wall

PLINTH, RAIL, COVE = 4, 32, 84
STONE = ivory(32, WALL, 4, 3)
RAIL_CAP = ("!P3", ("P1", "P2", "O1"))


def glow(z):
    return "!F4" if z >= COVE - 5 else None


def plaster(side):
    lit = side == "NE"
    wood = oak(lit, 6, True, (0, 16))

    def fn(s, z):
        if z < RAIL:
            return wood(s % 32, z)
        if z < RAIL + 2:
            return "!" + (LIT if lit else DIM)[2 if z == RAIL else 0]
        return glow(z) or "E3"

    return fn


def boards(side):
    wood, edge = oak(side == "NE", 9, True, (2, 16, 29), (44,)), plaster(side)
    return lambda s, z: glow(z) or (wood(s, z) if 2 <= s < 30 else edge(s, z))


def cornice(s, z):
    z %= WALL
    if z == COVE:
        return "!F4"
    return "E1" if z in (COVE + 1, WALL - 3) else "E3"


def dressing(w, side, wood=False):
    tone = (LIT if side == "NE" else DIM)
    w.plane(side, 0, 0, 32, 0, WALL, (boards if wood else plaster)(side))
    w.slab(side, 0, 2, 0, 32, 0, PLINTH, "!" + tone[0], lambda s, z: "!" + tone[2 if z < PLINTH - 1 else 0], "!" + tone[1])
    w.slab(side, 0, 4, 0, 32, COVE, WALL, "!E3", cornice, "E3")


def fin(w, side, s0, s1, d=5):
    mid, lit = (s0 + s1) // 2, side == "NE"
    wood = oak(lit, 14, True, (0,))

    def face(s, z):
        if s in (mid - 1, mid) and 10 <= z < COVE - 6:
            return "!F4" if s == mid - 1 else "!F3"
        if s in (mid - 2, mid + 1) and 9 <= z < COVE - 5:
            return "!" + (LIT if lit else DIM)[2]
        return wood(s + 1, z)

    w.slab(side, 0, d, s0, s1, 0, COVE, "!P3", face, oak(not lit, 15, True))


def panel(side, wood=False):
    w = Wall()
    dressing(w, side, wood)
    return w


def pilaster(side):
    w = panel(side)
    fin(w, side, 11, 21)
    return w


def end(side):
    w = panel(side)
    fin(w, side, 22, 32)
    return w


def corner():
    w = Wall()
    for side in ("NW", "NE"):
        dressing(w, side)
    stone = lambda s, z: "!F4" if s == 4 and 10 <= z < COVE - 6 else STONE(s, z)
    w.c.box(0, 9, 0, 9, 0, COVE, "!E3", stone, stone)
    w.c.box(0, 9, 0, 9, COVE, WALL, "!E3", lambda s, z: cornice(s, z + COVE), lambda s, z: cornice(s, z + COVE))
    return w


def rail(side, kind, tones=RAIL_CAP):
    w = Wall()
    lid, edge = tones

    def glass(s, z):
        if z < 3:
            return ("S4", "E1", "E3")[z]
        if s % 32 == 0:
            return "L2"
        k = s + z
        return ("!L3" if k == 24 else "!L2") if k in (24, 25, 28) and 9 <= z < 17 else None

    def cap(s, z):
        return edge[z]

    def part(side, s0=0, s1=32):
        if side == "SW":
            w.c.left(31, s0, s1, 0, 19, glass, 0)
            w.c.box(s0, s1, 28, 32, 19, 22, lid, cap, cap)
        else:
            w.c.right(31, s0, s1, 0, 19, glass, -1)
            w.c.box(28, 32, s0, s1, 19, 22, lid, cap, cap)

    def stud(a0, a1, b0, b1, h):
        face = lambda s, z: "S0" if z < 3 else ("S2" if s < 2 else "S1")
        w.c.box(a0, a1, b0, b1, 0, h, "S1", face, face)

    if side == "CORNER":
        part("SW")
        part("SE")
        stud(27, 32, 27, 32, 24)
        return w
    part(side)
    if kind == "post":
        stud(*((14, 18, 27, 32) if side == "SW" else (27, 32, 14, 18)), 23)
    return w


def catalog():
    out = []
    for name, fn in (("panel_a", panel), ("panel_b", lambda side: panel(side, True)), ("pilaster", pilaster), ("panel_end", end)):
        for side in ("NW", "NE"):
            out.append((name + "_" + side.lower(), side, fn(side)))
    out.append(("panel_corner", "CORNER", corner()))
    for side in ("SW", "SE"):
        out.append(("balustrade_" + side.lower(), side, rail(side, "plain")))
        out.append(("balustrade_post_" + side.lower(), side, rail(side, "post")))
    out.append(("balustrade_corner", "FRONT", rail("CORNER", "post")))
    return out
