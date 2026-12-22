import math

import cafe
from cafe import BACKBAR_TOP, COUNTER_TOP, EDGE, STONE, blade, cabinet, feet, fluted, tones, top_wood
from iso import h2
from items import box_item, round_item
from kit import Prop
from modern_props import steps
from modern_wood import lit_face, walnut
from wallprops import mount

FRIDGE = 54
RACK = 60
BOARDS = (2, 16, 30, 44)
TIERS = (14, 22)
BED = 20
STAFF = 18
POUR_MS = 260
PAIRS = (("L3", "L2"), ("S1", "S0"), ("R3", "R2"), ("N2", "N1"), ("F3", "G3"), ("C2", "C1"), ("E3", "E2"))
DRINKS = ("N2", "F3", "R3", "L3", "C2", "F2")
LEAVES = (("V1", "V2", "V3"), ("V1", "N1", "N2"))

CASHIER = [
    "........cccccc........",
    "......ccaaaacccc......",
    ".....caaaaccccccd.....",
    "....ccccccccccccdd....",
    "..dddddddddcccccdhh...",
    "....hsssssssssshhhj...",
    "....hssssssssssshhj...",
    "....hsbbsssbbsskhhj...",
    "....hsosssssosskhj....",
    "....hsosssssosskhj....",
    ".....sqssssssqskhj....",
    ".....sssssnsssk.hj....",
    "......sssmmsskk.hh....",
    ".......ssssskk...h....",
    "........wsskv.........",
    "......wwewsevvv.......",
    "....wwwwewwevvvvv.....",
    "...wwwwwpppprvvvvvv...",
    "..wwwwwwppppprvvvvvx..",
    "..wwwwwwpgppprvvvvvx..",
    ".wwwwwwwppppprvvvvvx..",
    ".wwwx.wwppppprvv.vvx..",
    ".wwwx.wppppppprv.vvx..",
    ".wwwx.pppppppprr.vvx..",
    ".sssk.pppppppprr.sskk.",
    "..ssk.pppppppprr.ssk..",
    "..ssk.pppppppprr.ssk..",
    "..ssk.pppppppprr.skk..",
    "...ss.pppppppprrr.kk..",
    "......pppppppprrr.....",
    "......pppppppprrr.....",
    "......ppppppprrrr.....",
    "......ppppppprrrr.....",
    ".......tttttuuuu......",
    ".......ttttuuuuu......",
    ".......ttttjuuuu......",
    ".......tttt.uuuu......",
    ".......tttt.uuuu......",
    ".......llll.llll......",
    ".......llll.llll......",
    "......lllll.lllll.....",
    "......lllll.lllll.....",
]
CASHIER_KEY = {
    "c": "W3", "a": "W4", "d": "W1", "h": "S0", "i": "S1", "j": "OUT", "s": "K4", "k": "K3", "b": "W1", "o": "OUT", "q": "Q1", "n": "K2", "m": "K1",
    "w": "L3", "v": "L2", "x": "L1", "e": "W2", "p": "S1", "r": "S0", "g": "F3", "t": "W1", "u": "W0", "l": "OUT",
}
BARISTA = [
    "........cccccc........",
    "......cccaaaaccc......",
    ".....ccaaaacccccd.....",
    "....ccccccccccccdd....",
    "....dddddddddddddd....",
    "....hddddddddddddd....",
    "....hhkssssssssss.....",
    "....hhkssbbsssbbs.....",
    "....hhksosssssoss.....",
    ".....hksosssssoss.....",
    ".....hkssssssssqs.....",
    "......ksssssnssss.....",
    "......kbbbmmbbbb......",
    ".......kbbbbbb........",
    ".........wwwwv........",
    ".......wwwewwevv......",
    ".....wwwwwewwevvvv....",
    "...wwwwwwpppprvvvvvv..",
    "..wwwwwwwpppprvvvvvvx.",
    "..wwwwwwwpppprvvvvvvx.",
    ".wwwww.wwpppprvv.vvvx.",
    ".wwwww.wwyzzprvv.vvvx.",
    ".wwwwksssyzzfrrv.vvvx.",
    "..wwwksssyzzibbbsskvx.",
    "..www.kss.zzpgggsskv..",
    "...ww....pppgGG.sk....",
    "......ppppppprr.......",
    "......pppppppprr......",
    "......pppppppprr......",
    "......pppppppprr......",
    "......pppppppprr......",
    "......ppppppprrr......",
    "......ppppppprrr......",
    ".......tttttuuuu......",
    ".......ttttuuuuu......",
    ".......ttttjuuuu......",
    ".......tttt.uuuu......",
    ".......tttt.uuuu......",
    ".......llll.llll......",
    ".......llll.llll......",
    "......lllll.lllll.....",
    "......lllll.lllll.....",
]
BARISTA_KEY = {
    "c": "R2", "a": "R3", "d": "R1", "h": "W0", "j": "OUT", "s": "K4", "k": "K3", "b": "W1", "o": "OUT", "q": "Q1", "n": "K2", "m": "K1",
    "w": "L3", "v": "L2", "x": "L1", "e": "W1", "p": "W3", "r": "W2", "t": "S1", "u": "S0", "l": "OUT",
    "z": "L2", "y": "L3", "f": "S2", "g": "E3", "G": "E2", "i": "L3",
}
RAISED = {20: ".wwwww.wwyzzprvv.vvvx.", 21: ".wwwwksssyzzfrvv.vvvx.", 22: ".wwwwksssyzzirrv.vvvx.", 23: "..www.kss.zzibbbsskvx.", 24: "..www....pppgggsskv..."}
POURS = ({}, {}, RAISED, RAISED)
STEAM = (((14, 21), (13, 19)), ((13, 21), (14, 19)), ((14, 20), (13, 18)), ((13, 20), (14, 18)))


def plain(w, d, seed, ends=False):
    def fn(l, b):
        if b in (0, d - 1) or ends and l in (0, w - 1):
            return "!S2"
        return "!S2" if h2(l // 2, b, seed) < 0.07 else "!S1"

    return fn


def counter_one(facing):
    p = Prop(1, 1, 80, facing)
    cabinet(p, 0, 32, 3, 29, COUNTER_TOP - 4, 14, 16)
    p.box(15, 17, 29, 31, 0, 6, None, "!S1", "!S0")
    p.box(3, 29, 29, 31, 5, 7, "!S2", "!S1", "!S0")
    p.box(0, 32, 1, 31, COUNTER_TOP - 4, COUNTER_TOP, plain(32, 30, 11), *steps(p, *STONE))
    return p.finish(ink="OUT")


def counter_corner():
    p = Prop(1, 1, 80)
    tall = COUNTER_TOP - 4

    def face(lit, seed):
        wood, deep = walnut(lit, seed, True), tones(lit)[2]
        return lambda l, z: "!S0" if z < 3 else ("!" + deep if z == tall - 1 else wood(l, z))

    p.box(0, 29, 0, 29, 0, tall, None, face(True, 18), face(False, 19))
    p.box(0, 29, 29, 31, 5, 7, "!S2", "!S1", "!S0")
    p.box(29, 31, 0, 29, 5, 7, "!S2", "!S1", "!S0")
    p.box(29, 31, 29, 31, 0, 7, "!S2", "!S1", "!S0")
    top = lambda l, b: "!S2" if l == 30 or b == 30 or h2(l // 2, b, 13) < 0.07 else "!S1"
    p.box(0, 31, 0, 31, tall, COUNTER_TOP, top, *steps(p, *STONE))
    return p.finish(ink="OUT")


def backbar_one(facing):
    p = Prop(1, 1, 80, facing)
    cabinet(p, 0, 32, 2, 28, BACKBAR_TOP - 4, 25, 16, True)
    p.box(0, 32, 1, 30, BACKBAR_TOP - 4, BACKBAR_TOP, plain(32, 29, 7), *steps(p, *STONE))
    return p.finish(ink="OUT")


def sink(facing):
    p = Prop(1, 1, 80, facing)
    cabinet(p, 0, 32, 2, 28, BACKBAR_TOP - 4, 29, 16, True)
    stone = plain(32, 29, 17)

    def top(l, b):
        if 7 <= l < 25 and 8 <= b < 23:
            if l in (7, 24) or b in (8, 22):
                return "!L3"
            if (l, b) in ((15, 15), (16, 15)):
                return "!S1"
            return "!L1" if l < 10 or b < 11 else "!L2"
        return stone(l, b)

    p.box(0, 32, 1, 30, BACKBAR_TOP - 4, BACKBAR_TOP, top, *steps(p, *STONE))
    p.box(15, 17, 4, 6, BACKBAR_TOP, BACKBAR_TOP + 9, "!L3", "!L2", "!L1")
    p.box(15, 17, 6, 12, BACKBAR_TOP + 7, BACKBAR_TOP + 9, "!L3", "!L2", "!L1")
    p.box(15, 17, 11, 12, BACKBAR_TOP + 5, BACKBAR_TOP + 7, None, "!L2", "!L1")
    return p.finish(ink="OUT")


def fridge(facing):
    p = Prop(1, 1, 112, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    frame, glow, dark, sign = ("S1", "B2", "B1", "F3") if lit else ("S0", "B1", "B0", "F2")

    def door(l, z):
        if z < 4:
            return "!OUT"
        if z >= FRIDGE - 6:
            return "!" + (sign if z in (FRIDGE - 4, FRIDGE - 3) and 7 <= l < 21 and l % 4 != 2 else "S0")
        if l in (0, 1, 26, 27) or z in (4, FRIDGE - 7):
            return "!" + frame
        if l == 23 and 18 <= z <= 34:
            return "!L2"
        up, row = (z - 5) % 10, (z - 5) // 10
        if up == 0:
            return "!S2"
        u, slot = (l - 3) % 4, (l - 3) // 4
        if l >= 3 and slot < 5 and u < 3 and up <= 6 and row < 4:
            return "!" + ("L3" if up == 6 else DRINKS[(slot + row * 2) % len(DRINKS)])
        return "!" + (glow if (l + z) % 17 < 2 else dark)

    p.box(2, 30, 6, 30, 0, FRIDGE, "!S1", door, "!" + ("S1" if flank else "S0"))
    return p.finish(ink="OUT")


def tumbler(p, l, d, z, k, tall=9):
    light, dark = PAIRS[k % len(PAIRS)]
    lid = ("S2", "S1") if light != "S1" else ("L2", "L1")

    def body(nx, q, w):
        if q >= z + tall - 2:
            return lid[nx >= 0]
        return light if nx < 0.1 else dark

    p.lathe(l, d, z, z + tall, 2.6, body, lid[0])


def mug(p, l, d, z, k):
    light, dark = PAIRS[k % len(PAIRS)]
    p.lathe(l, d, z, z + 5, 2.8, lambda nx, q, w: light if nx < 0.1 else dark, "W1")


def bag(p, l, d, z, lit, flank):
    kraft, fold = ("O1", "P2") if lit else ("P2", "P1")
    face = lambda x, q: "!" + (fold if q >= 8 else ("S0" if 2 <= q <= 4 and 1 <= x <= 4 else kraft))
    p.box(l, l + 6, d, d + 4, z, z + 10, "!" + kraft, face, "!" + ("P2" if flank else "P1"))


def gift(p, l, d, z, lit, flank, k):
    light, dark = PAIRS[(2, 3, 5)[k % 3]]
    face = lambda x, q: "!" + ("F3" if x == 3 else (light if lit else dark))
    p.box(l, l + 7, d, d + 5, z, z + 5, lambda x, y: "!F3" if x == 3 or y == 2 else "!" + light, face, "!" + dark)


def stock(p, kind, l, d, z, k, lit, flank):
    if kind == "tumbler":
        tumbler(p, l + 3, d + 3, z, k, 9 + k % 2)
    elif kind == "mug":
        mug(p, l + 3, d + 3, z, k)
    elif kind == "bag":
        bag(p, l, d + 1, z, lit, flank)
    else:
        gift(p, l, d, z, lit, flank, k)


def display(facing):
    p = Prop(1, 2, 128, facing) if facing == "c" else Prop(2, 1, 128, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = tones(lit)
    steel, dim = ("S1", "S0") if lit else ("S0", "OUT")
    d0, d1 = 10, 23
    feet(p)
    p.box(0, 64, d0, d0 + 2, 2, RACK, None, lambda l, z: "!" + (deep if l % 4 == 0 else low), walnut(flank, 81, True))
    for l in (0, 62):
        p.box(l, l + 2, d0, d1, 0, RACK, None, "!" + steel, "!" + ("S1" if flank else "S0"))
    for z in BOARDS:
        p.box(2, 62, d0 + 2, d1, z, z + 2, "!W4", "!" + shine, "!" + low)
    p.box(0, 64, d0 - 1, d1 + 1, RACK, RACK + 2, "!W5", *steps(p, *EDGE[1:]))
    rows = (("bag", 8), ("mug", 7), ("tumbler", 7), ("tumbler", 8))
    for n, (z, (kind, pitch)) in enumerate(zip(BOARDS, rows)):
        for k, l in enumerate(range(5, 56, pitch)):
            if h2(k, n, 41) < 0.14:
                continue
            stock(p, kind, l, d0 + 4, z + 2, k + n * 3, lit, flank)
    gift(p, 8, 13, RACK + 2, lit, flank, 0)
    tumbler(p, 24, 16, RACK + 2, 2, 10)
    tumbler(p, 31, 16, RACK + 2, 0, 9)
    bag(p, 44, 14, RACK + 2, lit, flank)
    return p.finish(ink="OUT")


def gondola(facing):
    p = Prop(1, 2, 96, facing) if facing == "c" else Prop(2, 1, 96, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    base, low, deep, shine = tones(lit)
    wood, end = walnut(lit, 85, True), walnut(flank, 86, True)
    under, over = TIERS

    def panel(l, z):
        if z < 2:
            return "!S0"
        if l % 16 == 0 and l or z == under - 3:
            return "!" + deep
        return "!" + shine if l % 16 == 1 and l > 1 else wood(l, z)

    grain = top_wood(True, 87, False, (), ())
    lid = lambda w, d: lambda l, b: "!W2" if min(l, b, w - 1 - l, d - 1 - b) == 0 else grain(l, b)
    p.box(1, 63, 6, 26, 0, under - 2, None, panel, lambda d, z: "!S0" if z < 2 else end(d, z))
    p.box(0, 64, 5, 27, under - 2, under, lid(64, 22), *steps(p, *EDGE[1:]))
    p.box(8, 56, 9, 19, under, over - 2, None, wood, end)
    p.box(7, 57, 8, 20, over - 2, over, lid(50, 12), *steps(p, *EDGE[1:]))
    for k, l in enumerate(range(10, 52, 7)):
        stock(p, "tumbler" if k % 3 else "bag", l, 11, over, k + 1, lit, flank)
    for k, l in enumerate(range(3, 58, 8)):
        stock(p, ("mug", "gift", "mug", "tumbler")[k % 4], l, 20, under, k + 4, lit, flank)
    return p.finish(ink="OUT")


def tuft(p, l, d, z, seed, reach=14, spread=(35, 145), count=3):
    x, y = p.at(l, d, z)
    for k in range(count):
        turn = spread[0] + (spread[1] - spread[0]) * h2(seed, k, 3)
        long = reach - 4 + int(h2(seed, k, 5) * 5)
        blade(p, x, y - 1 - int(h2(seed, k, 7) * 4), math.radians(turn), long, 5 + k % 2, LEAVES[(seed + k) % 2], z + 6 + k * 2 + seed % 5)


def planter(facing, slat=fluted, end=walnut, rim="W2", ink="OUT"):
    p = Prop(1, 2, 96, facing) if facing == "c" else Prop(2, 1, 96, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    soil = lambda l, b: "!" + rim if min(l, b, 63 - l, 13 - b) < 1 else ("!W0" if h2(l, b, 5) < 0.75 else "!W1")
    for l in (3, 57):
        p.box(l, l + 4, 10, 22, 0, 3, None, "!S1", "!S0")
    p.box(0, 64, 9, 23, 3, BED, soil, slat(lit, BED - 3), end(flank, 91, True))
    for k, l in enumerate(range(3, 63, 4)):
        tuft(p, l, 12 + k % 3 * 4, BED, k + 11, 11 + k % 3 * 2, (25, 155), 4)
    return p.finish(outer=True, ink=ink)


def pot(p, tall, wide, shades, rim, taper=0.0):
    dark, base, light = shades

    def side(nx, q, w):
        if q >= tall - 2:
            return rim
        return light if nx < -0.35 else (dark if nx > 0.5 else base)

    p.lathe(20, 20, 0, tall, lambda q: wide + q * taper, side, lambda nx, ny, q: "W1" if math.hypot(nx, ny) < 0.78 else rim)
    return p.at(20, 20, tall)


def frond(p, x0, y0, turn, long, droop, shades, z):
    dark, base, light = shades
    ca, sa = math.cos(turn), math.sin(turn)
    way = 1 if ca >= 0 else -1
    for k in range(long * 2 + 1):
        t = k / (long * 2)
        x, y = x0 + ca * long * t, y0 - sa * long * t + droop * t * t
        reach = 1.5 + 5.5 * math.sin(math.pi * min(1, t * 1.15)) if t > 0.12 else 0
        if k % 2 == 0:
            for j in range(1, int(reach) + 1):
                p.c.put(round(x + way * j * 0.55), round(y + j * 0.9), dark if j > reach - 1.5 else base, z)
                p.c.put(round(x - way * j * 0.2), round(y - j * 0.75), base if j < reach - 1 else light, z)
        p.c.put(round(x), round(y), light, z + 1)


def palm():
    p = Prop(1, 1, 128)
    x, y = pot(p, 14, 6.5, ("OUT", "S0", "S1"), "S2", 0.1)
    for dx, tall in ((-2, 34), (0, 44), (2, 38), (1, 28)):
        for j in range(tall):
            p.c.put(x + dx + round(dx * j / 30), y - j, "V2" if j % 7 else "V1", 20 + j)
    fans = ((44, 150, 26, 16), (44, 30, 26, 16), (40, 118, 24, 7), (40, 62, 24, 7), (34, 172, 22, 20), (38, 8, 22, 20),
            (46, 95, 22, 2), (30, 200, 16, 14), (28, -20, 16, 14))
    for k, (up, turn, long, droop) in enumerate(fans):
        frond(p, x + (-1 if turn > 90 else 1), y - up, math.radians(turn), long, droop, LEAVES[k % 2], 70 + 4 * k)
    return p.finish(outer=True, ink="OUT")


def snake():
    p = Prop(1, 1, 96)
    x, y = pot(p, 12, 6, ("E1", "E2", "E3"), "L3", 0.05)
    leaves = ((2, 118, 22, 5), (2, 62, 23, 5), (4, 104, 30, 5), (4, 78, 32, 5), (3, 135, 17, 4), (3, 45, 18, 4), (6, 92, 36, 5))
    for k, (up, turn, long, wide) in enumerate(leaves):
        blade(p, x, y - up, math.radians(turn), long, wide, ("V0", "V1", "N1") if k % 2 else ("V1", "V2", "N2"), 30 + 5 * k)
    return p.finish(outer=True, ink="OUT")


def olive():
    p = Prop(1, 1, 112)
    x, y = pot(p, 15, 5.5, ("R2", "R3", "R4"), "R4", 0.16)
    for j in range(40):
        lean = round(math.sin(j / 9) * 1.6)
        p.c.put(x + lean, y - j, "W2", 22 + j)
        p.c.put(x + lean + 1, y - j, "W1", 22 + j)
    for k in range(64):
        turn, far = h2(k, 1, 61) * math.tau, math.sqrt(h2(k, 2, 61)) * 15
        cx, cy = x + math.cos(turn) * far * 1.15, y - 50 - math.sin(turn) * far * 0.85
        blade(p, cx, cy, math.radians(20 + h2(k, 3, 61) * 140), 7, 3.2, (("V1", "V2", "V3"), ("V1", "N1", "V3"), ("V2", "V3", "N2"))[k % 3], 70 + k)
    return p.finish(outer=True, ink="OUT")


def rack(facing):
    p = mount(2, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    steel, dim = ("S1", "S0") if lit else ("S0", "OUT")
    for l in (9, 53):
        p.box(l, l + 2, 0, 1, 36, 86, None, "!" + steel, "!" + dim)
    for n, z in enumerate((42, 58, 74)):
        for l in (9, 53):
            p.box(l, l + 2, 1, 6, z - 3, z, None, "!" + steel, "!" + dim)
        p.box(5, 59, 0, 8, z, z + 2, "!W4", *steps(p, ("W2", "W1"), ("W4", "W3")))
        for k, l in enumerate(range(8, 54, 7)):
            if h2(k, n, 73) < 0.12:
                continue
            stock(p, ("tumbler", "mug", "tumbler")[n], l, 1, z + 2, k + n * 2, lit, flank)
    return p.finish(outer=True, ink="OUT")


def ivy(facing):
    p = mount(1, facing)
    lit, flank = lit_face(p), lit_face(p, False)
    p.box(5, 27, 0, 8, 66, 68, "!W4", *steps(p, ("W2", "W1"), ("W4", "W3")))
    for l in (8, 22):
        p.box(l, l + 2, 1, 6, 63, 66, None, "!S1" if lit else "!S0", "!S0")
    p.box(11, 21, 1, 7, 68, 75, lambda l, b: "!W1" if 1 <= l < 9 and 1 <= b < 5 else "!E3", "!E3" if lit else "!E2", "!E2" if flank else "!E1")
    for k, (l, long) in enumerate(((7, 26), (11, 16), (15, 30), (19, 20), (24, 24), (13, 9), (21, 11))):
        x, y = p.at(l, 8, 74)
        for j in range(long):
            sway = round(math.sin((j + k * 3) / 4) * 1.4)
            p.c.put(x + sway, y + j, "V1", 80 - j * 0.1)
            if j % 3 == k % 3:
                side = 1 if (j // 3 + k) % 2 else -1
                tone = LEAVES[(j + k) % 2]
                p.c.put(x + sway + side, y + j, tone[1], 81)
                p.c.put(x + sway + side * 2, y + j, tone[2], 81)
                p.c.put(x + sway + side, y + j + 1, tone[1], 81)
    for k in range(7):
        tuft(p, 12 + k * 1.4, 4, 75, k + 31, 8, (20, 160), 1)
    return p.finish(outer=True, ink="OUT")


def staff(rows, key):
    p = Prop(1, 1, 72)
    p.c.sprite(rows, key, 21, 72 - STAFF - len(rows), 50)
    p.c.halo()
    return p


def cashier():
    return staff(CASHIER, CASHIER_KEY)


def barista(shot):
    def make():
        rows = [POURS[shot].get(k, row) for k, row in enumerate(BARISTA)]
        p = Prop(1, 1, 72)
        top = 72 - STAFF - len(rows)
        p.c.sprite(rows, BARISTA_KEY, 21, top, 50)
        for x, y in STEAM[shot]:
            p.c.put(21 + x, top + y, "L3", 51)
        p.c.halo()
        names = ["cafe_barista"] + ["cafe_barista_%d" % k for k in range(2, len(POURS) + 1)]
        p.extra = {"frames": names[shot:] + names[:shot], "ms": POUR_MS}
        return p

    return make


def machine_back(p, l, d):
    lit, flank = lit_face(p), lit_face(p, False)
    body, dim = ("S1", "S0") if lit else ("S0", "OUT")
    chrome = ("L3", "L2") if lit else ("L2", "L1")

    def back(x, z):
        if z >= 10:
            return "!" + chrome[z == 10]
        if 8 <= x < 14 and 4 <= z < 8:
            return "!" + ("R2" if z in (4, 7) or x in (8, 13) else "F3")
        return "!" + (dim if z in (1, 2) and x % 2 else body)

    p.box(l, l + 22, d, d + 12, 0, 2, lambda x, y: "!S2" if (x + y) % 2 else "!S1", "!S1", "!S0")
    p.box(l + 1, l + 21, d + 3, d + 12, 2, 14, lambda x, y: "!S1" if min(x, y, 19 - x, 8 - y) == 0 else "!L2", back,
          lambda x, z: "!" + (("L2" if flank else "L1") if z >= 10 else ("S1" if flank else "S0")))
    for x in (4, 9, 14):
        p.lathe(l + x + 1.5, d + 7, 14, 17, 1.8, lambda nx, q, w: "E3" if nx < 0.2 else "E2", "E3")


def blender(p, m):
    juice = lambda nx, q, w: ("R4" if nx < 0 else "R3") if q < 11 else ("L3" if nx < -0.3 else "L2")
    p.lathe(m, m, 0, 5, 4, lambda nx, q, w: "L2" if q == 2 and abs(nx) < 0.3 else ("S1" if nx < -0.2 else "S0"), "S1")
    p.lathe(m, m, 5, 14, lambda q: 2.4 + (q - 5) * 0.18, juice, "L2")
    p.lathe(m, m, 14, 16, 3.4, lambda nx, q, w: "S1" if nx < 0 else "S0", "S1")


def brewer(p, l, d):
    lit, flank = lit_face(p), lit_face(p, False)
    body, dim = ("S1", "S0") if lit else ("S0", "OUT")
    panel = lambda x, z: "!" + ("F1" if (x, z) == (9, 13) else ("L2" if z == 13 and x in (2, 4) else body))
    p.box(l, l + 12, d, d + 10, 0, 1, "!S2", "!" + body, "!" + dim)
    p.box(l, l + 12, d, d + 4, 1, 16, "!S2", panel, "!" + dim)
    p.box(l, l + 12, d + 4, d + 10, 12, 16, "!S2", panel, "!" + dim)
    p.lathe(l + 6, d + 7, 1, 8, lambda q: 3.1 if q < 6 else 2.2, lambda nx, q, w: ("W1" if nx > -0.3 else "W2") if q < 5 else ("L3" if nx < -0.2 else "L2"), "S1")


def dispenser(p, m):
    def tank(nx, q, w):
        if q >= 14:
            return "L3" if nx < -0.2 else "L2"
        if h2(int(nx * 4), q, 9) < 0.16:
            return "F4"
        return "F3" if nx < 0.1 else "F2"

    p.lathe(m, m, 0, 3, 4.3, lambda nx, q, w: "S1" if nx < 0 else "S0", "S1")
    p.lathe(m, m, 3, 16, 4.3, tank, "L3")
    p.lathe(m, m, 16, 18, 4.6, lambda nx, q, w: "S2" if nx < 0 else "S1", "S2")
    p.lathe(m, m, 18, 19, 1.4, lambda nx, q, w: "S1", "S2")
    x, y = p.at(m, m, 3)
    p.c.put(x - 1, y + 2, "L3", 30)
    p.c.put(x - 1, y + 3, "S1", 30)


def tower(p, m):
    glass = lambda nx, q, w: "L3" if nx < -0.3 else ("L1" if nx > 0.5 else "L2")
    p.lathe(m, m, 0, 1, 3.8, lambda nx, q, w: "W2", "W3")
    p.lathe(m, m, 1, 7, lambda q: 3 if q < 5 else 3 - (q - 4) * 0.7, lambda nx, q, w: ("W0" if nx > -0.2 else "W1") if q < 5 else glass(nx, q, w), "L2")
    p.lathe(m, m, 7, 10, 0.9, lambda nx, q, w: "L2")
    p.lathe(m, m, 10, 15, 2.4, lambda nx, q, w: "W1" if nx > 0 else "W2", "W1")
    p.lathe(m, m, 15, 17, 0.9, lambda nx, q, w: "S1")
    p.lathe(m, m, 17, 23, lambda q: 3.1 - abs(q - 20) * 0.35, glass, "L3")
    p.lathe(m, m, 23, 24, 3.8, lambda nx, q, w: "W2", "W3")
    x, y = p.at(m, m, 0)
    for j in range(1, 24):
        for dx in (-4, 4):
            p.c.put(x + dx, y - j, "W3" if dx < 0 else "W2", 2)


def syrups(p, l, d):
    p.box(l, l + 14, d, d + 4, 0, 1, "!S2", "!S1", "!S0")
    for k, (light, dark) in enumerate((("F2", "F1"), ("W2", "W1"), ("R3", "R2"))):
        a = l + 2.5 + k * 4.5
        p.lathe(a, d + 2, 1, 8, 1.9, lambda nx, q, w, light=light, dark=dark: ("L3" if 2 <= q <= 4 and nx < 0.4 else (light if nx < 0.1 else dark)), "S1")
        p.lathe(a, d + 2, 8, 10, 0.9, lambda nx, q, w: "S1", "S2")
        x, y = p.at(a, d + 2, 10)
        p.c.put(x, y - 1, "S2", 40)
        p.c.put(x - 1, y - 1, "S2", 40)


def cups(p, m):
    side = lambda nx, q, w: "E2" if q % 3 == 2 else ("L3" if nx < 0.1 else "L2")
    p.lathe(m, m, 0, 12, lambda q: 2.3 + q * 0.05, side, "E2")
    p.lathe(m + 6, m - 1, 0, 3, 2.6, lambda nx, q, w: "S1" if nx < 0 else "S0", "S2")


def dripper(p, m):
    p.lathe(m, m, 0, 6, lambda q: 3 if q < 4 else 2, lambda nx, q, w: ("W0" if nx > -0.2 else "W1") if q < 3 else ("L3" if nx < -0.2 else "L2"), "L2")
    p.lathe(m, m, 6, 7, 3.4, lambda nx, q, w: "W3" if nx < 0 else "W2", "W3")
    p.lathe(m, m, 7, 11, lambda q: 1.6 + (q - 7) * 0.6, lambda nx, q, w: "L3" if nx < 0.1 else "E2", "W1")


def kettle(p, m):
    body = lambda nx, q, w: "S2" if nx < -0.45 else ("OUT" if nx > 0.55 else ("S1" if nx < 0.1 else "S0"))
    p.lathe(m, m, 0, 7, lambda q: 3.4 - q * 0.12, body, "S1")
    p.lathe(m, m, 7, 8, 1.2, lambda nx, q, w: "S2", "S2")
    x, y = p.at(m, m, 3)
    for dx, dy in ((-4, 0), (-5, -1), (-6, -2), (-6, -3), (-7, -4), (-8, -4)):
        p.c.put(x + dx, y + dy, "S1", 20)
    for dx, dy in ((4, -3), (5, -3), (6, -2), (6, -1), (6, 0), (5, 1)):
        p.c.put(x + dx, y + dy, "W2", 20)


def jar(p, m):
    def side(nx, q, w):
        if h2(int(nx * 3 + 4), q, 21) < 0.42 and q < 7:
            return "G3" if h2(q, int(nx * 3), 2) < 0.6 else "W3"
        return "L3" if nx < -0.3 else "L2"

    p.lathe(m, m, 0, 9, 3.2, side, "L2")
    p.lathe(m, m, 9, 11, 3.5, lambda nx, q, w: "W3" if nx < 0 else "W2", "W4")
    p.lathe(m, m, 11, 12, 1, lambda nx, q, w: "W2", "W3")


def single(p, m):
    tumbler(p, m, m, 0, 2, 10)


def stand(p, l, d):
    lit = lit_face(p)
    paper, ink = ("L3", "S1") if lit else ("E3", "S1")
    face = lambda x, z: "!" + (("R2" if z == 7 else ink) if 1 <= x < 6 and z in (2, 4, 7) and (x + z) % 5 else paper)
    p.box(l, l + 7, d, d + 2, 0, 1, "!S1", "!S1", "!S0")
    p.box(l, l + 7, d, d + 1, 1, 10, "!L3", face, "!E2")


CATALOG = cafe.CATALOG + [
    ("cafe_counter_corner", counter_corner, None, 1, 1, False),
    ("cafe_counter_one_c", counter_one, "c", 1, 1, False), ("cafe_counter_one_r", counter_one, "r", 1, 1, False),
    ("cafe_backbar_one_c", backbar_one, "c", 1, 1, False), ("cafe_backbar_one_r", backbar_one, "r", 1, 1, False),
    ("cafe_sink_c", sink, "c", 1, 1, False), ("cafe_sink_r", sink, "r", 1, 1, False),
    ("cafe_fridge_c", fridge, "c", 1, 1, True), ("cafe_fridge_r", fridge, "r", 1, 1, True),
    ("cafe_display_c", display, "c", 1, 2, True), ("cafe_display_r", display, "r", 2, 1, True),
    ("cafe_display_low_c", gondola, "c", 1, 2, False), ("cafe_display_low_r", gondola, "r", 2, 1, False),
    ("cafe_planter_c", planter, "c", 1, 2, False), ("cafe_planter_r", planter, "r", 2, 1, False),
    ("cafe_palm", palm, None, 1, 1, False), ("cafe_snake_plant", snake, None, 1, 1, False), ("cafe_olive", olive, None, 1, 1, False),
    ("cafe_cashier", cashier, None, 1, 1, False),
    ("cafe_barista", barista(0), None, 1, 1, False),
] + [("cafe_barista_%d" % (k + 1), barista(k), None, 1, 1, False) for k in range(1, len(POURS))]
PIECES = cafe.PIECES + (("wall_cafe_rack", rack, 2), ("wall_cafe_ivy", ivy, 1))
ROUND = {**cafe.ROUND, "item_cafe_blender": round_item(4, blender), "item_cafe_dispenser": round_item(4.3, dispenser),
         "item_cafe_tower": round_item(4, tower), "item_cafe_cups": round_item(3, cups), "item_cafe_dripper": round_item(3.4, dripper),
         "item_cafe_kettle": round_item(3.4, kettle), "item_cafe_jar": round_item(3.5, jar), "item_cafe_tumbler": round_item(2.6, single)}
BOXED = {**cafe.BOXED, "item_espresso_back": box_item(22, 12, machine_back), "item_cafe_brewer": box_item(12, 10, brewer),
         "item_cafe_syrups": box_item(14, 4, syrups), "item_cafe_stand": box_item(7, 2, stand)}
