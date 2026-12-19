from modern_walls import rail
from modern_wood import CHERRY_DIM, CHERRY_LIT, cherry
from walls import WALL, Wall

PLINTH, RAIL, BAND = 4, 30, 88
BAY = 16
SEAM = 60
POOL = (36, 67)
RAIL_CAP = ("!S1", ("S0", "S0", "S1"))


def tones(side):
    lit = side == "NE"
    return lit, CHERRY_LIT if lit else CHERRY_DIM, "K2" if lit else "R3"


def band(s, z):
    z %= WALL
    return "!S1" if z == WALL - 1 else ("!OUT" if z == BAND else "!S0")


def boards(side, seed, tall=False):
    lit, (base, low, deep), shine = tones(side)
    wood = cherry(lit, seed, True)

    def fn(s, z):
        if z < PLINTH:
            return "!S1" if z == PLINTH - 1 else "!S0"
        if z == RAIL - 1:
            return "!" + shine
        if s % BAY == 0 or z == RAIL - 4 or tall and z == SEAM:
            return "!" + deep
        return wood(s, z + (0 if z < RAIL else 40))

    return fn


def plaster(side, washed):
    lit = side == "NE"
    wood = boards(side, 6)
    z0, z1 = POOL

    def fn(s, z):
        if z < RAIL:
            return wood(s, z)
        if z >= BAND:
            return band(s, z)
        if washed and z0 <= z < z1:
            reach = 2 + 11 * ((z1 - z) / (z1 - z0)) ** 0.5 - abs(s - 15.5)
            if reach > 2 and z > z0 + 7 or reach > 0 and (s + z) % 2 == 0:
                return "!F4" if lit else "!E3"
        return "E3"

    return fn


def panelled(side):
    wood = boards(side, 11, True)
    return lambda s, z: band(s, z) if z >= BAND else wood(s, z)


def dressing(w, side, face):
    lit, (base, low, deep), shine = tones(side)
    w.plane(side, 0, 0, 32, 0, WALL, face)
    w.slab(side, 0, 2, 0, 32, 0, PLINTH, "!S1", "!S0", "!S0")
    w.slab(side, 0, 2, 0, 32, RAIL - 3, RAIL, "!" + shine, lambda s, z: "!" + (deep if z % WALL == RAIL - 3 else base), "!" + low)
    w.slab(side, 0, 3, 0, 32, BAND, WALL, "!S1", band, "!S0")


def fin(w, side, s0, s1, d=4):
    lit, (base, low, deep), shine = tones(side)
    wood = cherry(lit, 14, True)

    def face(s, z):
        if z < PLINTH:
            return "!S1" if z == PLINTH - 1 else "!S0"
        if s == s0:
            return "!" + shine
        if s == s1 - 1:
            return "!" + deep
        return wood(s + 3, z)

    w.slab(side, 0, d, s0, s1, 0, BAND, None, face, cherry(not lit, 15, True))


def panel(side, washed=False):
    w = Wall()
    dressing(w, side, plaster(side, washed))
    return w


def wood(side):
    w = Wall()
    dressing(w, side, panelled(side))
    return w


def post(side):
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
        dressing(w, side, plaster(side, False))
    w.c.box(0, 8, 0, 8, 0, BAND, None, cherry(True, 21, True), cherry(False, 22, True))
    w.c.box(0, 8, 0, 8, BAND, WALL, "!S1", lambda s, z: band(s, z + BAND), lambda s, z: band(s, z + BAND))
    return w


def catalog():
    out = []
    for name, fn in (("cafe_a", panel), ("cafe_b", lambda side: panel(side, True)), ("cafe_post", post), ("cafe_end", end)):
        for side in ("NW", "NE"):
            out.append((name + "_" + side.lower(), side, fn(side)))
    out.append(("cafe_corner", "CORNER", corner()))
    for side in ("SW", "SE"):
        out.append(("cafe_rail_" + side.lower(), side, rail(side, "plain", RAIL_CAP)))
        out.append(("cafe_rail_post_" + side.lower(), side, rail(side, "post", RAIL_CAP)))
    out.append(("cafe_rail_corner", "FRONT", rail("CORNER", "post", RAIL_CAP)))
    for side in ("NW", "NE"):
        out.append(("cafe_wood_" + side.lower(), side, wood(side)))
    return out
