import math

from kit import Prop
from modern_wood import lit_face

TALL = 80
NEAR, FAR = 7, 25
BODY = 24
GLOBE = 12
MID = BODY + GLOBE + 0.5

FRONT = [
    "hhhhhhhhhhhhhhhhhh",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "ppppppppppeeeeeeep",
    "ppppppppppekkkkkep",
    "ppppppppppeeeeeeep",
    "ppppppppppeeeggeep",
    "ppppppppppeeeGGeep",
    "ppppppppppeeeeeeep",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "pppeeeeeeeeeeeeppp",
    "pppekkkkkkkkkkeppp",
    "pppekkkkkkkkkkeppp",
    "pppekkkkaabkkkeppp",
    "pppekkkaaabbkkeppp",
    "pppekkkbbbbbkkeppp",
    "pppekkkwwwvvkkeppp",
    "pppekkkkwvvkkkeppp",
    "pppeeeeeeeeeeeeppp",
    "dddddddddddddddddd",
    "dddddddddddddddddd",
]
BACK = [
    "hhhhhhhhhhhhhhhhhh",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "ppppkkkkkkkkkkpppp",
    "pppppppppppppppppp",
    "ppppkkkkkkkkkkpppp",
    "pppppppppppppppppp",
    "ppppkkkkkkkkkkpppp",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "ppoooooooooooooopp",
    "ppsppppppppppppopp",
    "ppspeeeeeeppppsopp",
    "ppopekkkkeppppgopp",
    "ppopeeeeeeppppsopp",
    "ppopekkkeeppppkopp",
    "ppopeeeeeeppppsopp",
    "ppsppppppppppppopp",
    "ppsppppppppppppopp",
    "ppoooooooooooooopp",
    "pppppppppppppppppp",
    "pppppppppppppppppp",
    "dddddddddddddddddd",
    "dddddddddddddddddd",
]
LIT = {"p": "U2", "h": "Q1", "e": "E3", "k": "B0", "d": "S1", "g": "F3", "G": "G3", "a": "F3", "b": "G3", "w": "L3", "v": "E1", "o": "U1", "s": "S4"}
DIM = {**LIT, "p": "U1", "h": "U2", "e": "E2", "d": "B0", "w": "L2", "o": "B0", "s": "S3"}
DIAL = [
    "..sss..",
    ".swwws.",
    "swwwwws",
    "swkkkws",
    "swwwwws",
    ".sttts.",
    "..sss..",
]
DIAL_KEY = {"s": "S3", "w": "L3", "k": "B0", "t": "S4"}
STAR = [
    "....S....",
    "...SSs...",
    "...Sss...",
    "SSSSsssss",
    ".Sssssst.",
    "..sssst..",
    "..sssst..",
    ".sss.stt.",
    ".s.....t.",
]
STAR_KEY = {"S": "F3", "s": "G3", "t": "G2"}
CAPSULE = [
    ".aab.",
    "aaabb",
    "bbbbb",
    "wwwvv",
    ".wvv.",
]
SHELLS = (("A3", "A2"), ("F3", "G3"), ("F2", "F1"), ("N2", "N1"), ("U2", "U1"), ("Q2", "Q1"))
PILE = ((-5, -7, 3, 0), (-1, -10, 4, 3), (3, -7, 3, 1), (7, -5, 2, 4))


def panel(rows, key):
    return lambda l, z: "!" + key[rows[BODY - 1 - z][l]]


def flank(key):
    return lambda d, z: "!" + key["d" if z < 2 else "h" if z == BODY - 1 else "p"]


def lid(l, d):
    wide = FAR - NEAR
    return "!Q1" if min(l, d, wide - 1 - l, wide - 1 - d) == 0 else "!U2"


def pile(turn):
    for top, left, count, first in PILE:
        shells = [(first + k + turn * 2) % len(SHELLS) for k in range(count)]
        yield (top, -left - count * 5, shells[::-1]) if turn > 1 else (top, left, shells)


def globe(p, turn):
    cx, cy = p.c.ox, p.c.oy + 16 - MID
    dots = [(x, y, x + 0.5, y + 0.5, math.hypot(x + 0.5, y + 0.5)) for y in range(-GLOBE, GLOBE) for x in range(-GLOBE, GLOBE)]

    def put(x, y, tone, z):
        p.c.put(math.floor(cx + x), math.floor(cy + y), tone, z)

    for x, y, nx, ny, far in dots:
        if far < GLOBE:
            put(x, y, "C1" if ny > -5.5 and far < GLOBE - 1 else "L1" if far > GLOBE - 3 and nx + ny > 7 else "C2", 40)
    for top, left, shells in pile(turn):
        for k, shell in enumerate(shells):
            light, dark = SHELLS[shell]
            key = {"a": light, "b": dark, "w": "L3", "v": "E1"}
            for j, row in enumerate(CAPSULE):
                for i, mark in enumerate(row):
                    x, y = left + k * 5 + i, top + j
                    if mark != "." and math.hypot(x + 0.5, y + 0.5) < GLOBE - 1.5:
                        put(x, y, key[mark], 41)
    for x, y, nx, ny, far in dots:
        if GLOBE - 4.5 < far < GLOBE - 2.5 and nx < -2 and ny < -1 and nx + ny < -8:
            put(x, y, "L3", 42)


def machine(p, away):
    turned = p.facing == "c"
    p.box(NEAR, FAR, NEAR, FAR, 0, BODY, lid, panel(BACK if away else FRONT, LIT if lit_face(p) else DIM), flank(LIT if lit_face(p, False) else DIM))
    x, y = p.at(NEAR if turned else FAR, 16, BODY / 2)
    p.c.sprite(STAR, STAR_KEY, x - 5 if turned else x - 4, y - 5, 30)
    if not away:
        x, y = p.at(NEAR + 5, FAR, 17)
        p.c.sprite(DIAL, DIAL_KEY, x - 3, y - 3, 30)
    p.lathe(16, 16, BODY, BODY + 2, 7.5, lambda nx, z, w: "S4" if nx < 0.2 else "S2", "S3")
    globe(p, turned + away * 2)
    top = BODY + GLOBE * 2
    p.lathe(16, 16, top - 2, top + 1, 5, lambda nx, z, w: "U2" if nx < 0.2 else "U1", "Q1")
    p.lathe(16, 16, top + 1, top + 3, 1.6, lambda nx, z, w: "F3" if nx < 0.2 else "G3", "F3")
    return p.finish(gap=90, ink="B0")


def view(away):
    return lambda facing: machine(Prop(1, 1, TALL, facing), away)


CATALOG = [
    ("gacha_machine_c", view(False), "c", 1, 1, False), ("gacha_machine_r", view(False), "r", 1, 1, False),
    ("gacha_machine_back_c", view(True), "c", 1, 1, False), ("gacha_machine_back_r", view(True), "r", 1, 1, False),
]
