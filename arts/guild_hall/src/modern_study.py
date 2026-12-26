from items import box_item, trim
from kit import Prop
from modern_props import slab_leg, steps
from modern_wood import lit_face, oak

CELL = 32
DESK_TOP = 14
SEAT_TOP = 7
HIP = 11
WIDE = (9, 23)
DEEP = 15
PAD = (11, 21, 2, 9)
LID = 6
FACES = {("c", False): "SE", ("r", False): "SW", ("c", True): "NW", ("r", True): "NE"}
OPENING = ("closed", "half")
TYPING = {False: ("open",), True: ("open", "open_2", "open_3")}
LEATHER = ("E3", "E2", "E1", "P1", "T1")
GRAPE = {(1, -2): "N2", (-1, -1): "U2", (0, -1): "U2", (1, -1): "U1", (-1, 0): "U2", (0, 0): "U1", (1, 0): "U1", (0, 1): "U1"}
CODE = {"open": ((5, 1, 3, "N2"), (4, 2, 4, "L3")), "open_2": ((5, 1, 3, "N2"), (4, 2, 5, "L3"), (3, 2, 3, "F2")),
        "open_3": ((5, 1, 3, "N2"), (4, 2, 5, "L3"), (3, 2, 5, "F2"), (2, 1, 2, "L3"))}


def baekbook(top, lit, shade, keys=("S0", "S1")):
    return {"base": (top, lit, shade), "cover": (top, top, lit), "keys": keys, "pad": lit, "tall": LID + 1,
            "bezel": "S0", "screen": "B0", "asleep": "S0", "back": (top, lit), "logo": GRAPE, "lines": CODE}


def editor(main, accent):
    colors = {"N2": main, "L3": "L3", "F2": accent}
    return {stage: [(z, x, n, colors[color]) for z, x, n, color in lines] for stage, lines in CODE.items()}


def levels(main, accent):
    bars = ((2, 4, 3, 1, 2, 3, 2, 1), (1, 2, 4, 3, 2, 4, 3, 2), (3, 1, 2, 4, 3, 2, 1, 3))
    return {stage: [(z, x, 1, accent if z == height else main) for x, height in enumerate(heights, 1) for z in range(1, height + 1)]
            for stage, heights in zip(TYPING[True], bars)}


def landscape(main, accent):
    return {stage: [(4, x, 2, "F3"), (3, x, 2, "F3"), (3, 1, 2, "L3"), (2, 1, 8, main),
                    (1, x - 2, 2, "L3"), (1, 1, 8, accent)] for x, stage in enumerate(TYPING[True], 4)}


def notebook(shell, keys, logo, colors, screen, lines, ears=None):
    top, lit, shade = shell
    inks = {"a": colors[0], "b": colors[1], "k": "S0", "w": "L3"}
    mark = {(x - len(row) // 2, y - len(logo) // 2): inks[c] for y, row in enumerate(logo) for x, c in enumerate(row) if c != "."}
    return {"base": shell, "cover": (top, top, lit), "keys": keys, "pad": lit, "tall": LID + 1,
            "bezel": shade, "screen": screen, "asleep": shade, "back": (top, lit), "logo": mark, "lines": lines, "ears": ears}


LAPTOPS = {
    "basic": {
        "base": ("S4", "S3", "S2"), "cover": ("S4", "S4", "S3"), "keys": ("S1", "S2"), "pad": "S4", "tall": LID,
        "bezel": "S4", "screen": "B2", "asleep": "B1", "back": ("S4", "S3"), "logo": {(0, 0): "L3"},
        "lines": {"open": ((3, 2, 5, "L3"), (2, 2, 2, "L3")), "open_2": ((3, 2, 5, "L3"), (2, 2, 4, "L3")), "open_3": ((3, 2, 5, "L3"), (2, 2, 6, "L3"))},
    },
    "baekbook": baekbook("C2", "L2", "C1"),
    "baekbook_gray": baekbook("S3", "S2", "S1"),
    "baekbook_black": baekbook("S1", "S0", "OUT", keys=("OUT", "S0")),
    "baekbook_midnight": baekbook("B1", "B0", "OUT", keys=("OUT", "B0")),
    "baekbook_sky": baekbook("L1", "B2", "B1"),
    "baekbook_starlight": baekbook("E3", "E2", "E1"),
    "baekbook_red": baekbook("R2", "R1", "R0"),
    "blackcat": notebook(("S0", "S1", "OUT"), ("S1", "Q1"), (".a...a.", ".a...a.", "w..b..w", "......."), ("F3", "Q2"),
                         "B0", editor("Q2", "F3"), ears="cat"),
    "panda": notebook(("L3", "L2", "S0"), ("S0", "S2"), ("kk.kk", "kb.bk", "..k..", "a...a"), ("Q1", "L3"),
                      "V0", editor("N2", "Q2"), ears="panda"),
    "bee": notebook(("F3", "G3", "W1"), ("S0", "F2"), ("bb.bb", ".b.b.", "kakak", "kakak", ".aka."), ("F2", "L3"),
                    "W0", levels("F2", "F4")),
    "sprout": notebook(("N1", "V1", "V0"), ("E3", "N2"), ("...aa", "bb.aa", ".bb..", "..a..", "..a.."), ("F4", "N2"),
                       "V0", landscape("N2", "N1")),
    "heart": notebook(("Q2", "Q1", "R1"), ("L3", "Q1"), (".a.a.", "abaaa", "aaaaa", ".aaa.", "..a.."), ("R1", "L3"),
                      "U1", editor("Q2", "F3")),
    "sunny": notebook(("A3", "A2", "A1"), ("C2", "F3"), (".www.", "wwaww", "waabw", ".wbw.", "..ww."), ("F3", "F2"),
                      "A3", landscape("V3", "N1")),
    "moon": notebook(("B0", "B1", "OUT"), ("C1", "U2"), (".aa..", "aa..b", "aa...", "aaa.a", ".aaa."), ("F3", "L3"),
                     "B0", landscape("U2", "U1")),
    "wave": notebook(("L2", "L1", "B1"), ("B1", "A3"), ("..aa.", ".abaw", ".ab..", "abbaa", "bbbbb"), ("A3", "A1"),
                     "B2", landscape("A3", "A1")),
    "arcade": notebook(("U2", "U1", "B0"), ("A3", "Q2"), (".wa..", ".aa..", "..w..", "..w.b", "kkkkk"), ("F2", "F3"),
                       "B0", levels("U2", "Q2")),
    "bolt": notebook(("B1", "B0", "OUT"), ("S0", "A3"), ("..aa.", ".aa..", ".aaab", "..ab.", ".ab.."), ("F3", "F2"),
                     "B0", levels("A3", "F3")),
    "retro": notebook(("E3", "E1", "W3"), ("O1", "T2"), ("kaakk", "kaakk", "kkkkk", "kbbbk", "kbbbk"), ("L2", "F1"),
                      "W0", editor("F2", "G3")),
    "terminal": notebook(("V0", "V1", "OUT"), ("S0", "N1"), ("a....", ".a...", "a....", "..bbb"), ("N2", "L3"),
                         "OUT", editor("N2", "N1")),
}


def spot(facing, l, d):
    return (d - CELL, -l) if facing == "c" else (l - CELL, d - CELL)


def span(away, s0, s1):
    return (CELL // 2 - s1, CELL // 2 - s0) if away else (CELL // 2 + s0, CELL // 2 + s1)


def laptop_name(kind, stage, away, facing):
    return "laptop_%s_%s%s_%s" % (kind, "back_" if away else "", stage, facing)


def laptop_frames(away, facing):
    return {kind: {"opening": [laptop_name(kind, stage, away, facing) for stage in OPENING],
                   "typing": [laptop_name(kind, stage, away, facing) for stage in TYPING[away]]} for kind in LAPTOPS}


def rest(facing, away):
    l0, l1 = WIDE
    d0, d1 = span(away, 0, DEEP)
    a, b = spot(facing, l0, d0), spot(facing, l1, d1)
    at = spot(facing, CELL // 2, span(away, HIP, HIP)[0])
    near = spot(facing, PAD[1] if facing == "r" else PAD[0], -PAD[2] if away else CELL + PAD[3])
    return {
        "body": [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
        "seats": [{"x": at[0], "y": at[1], "facing": FACES[facing, away],
                   "laptop": {"x": near[0] - DESK_TOP, "y": near[1] - DESK_TOP, "kinds": laptop_frames(away, facing)}}],
    }


def lounge(facing, cells, spots, hip, top, table, away=False):
    wide, rise = CELL * cells, top - SEAT_TOP
    place = (lambda l, d: (d - CELL, -l)) if facing == "c" else (lambda l, d: (l - wide, d - CELL))
    lean = PAD[0] - CELL // 2 if facing == "c" else PAD[1] - CELL // 2
    out = []
    for l in spots:
        at, near = place(l, CELL - hip if away else hip), place(l + lean, -PAD[2] if away else CELL + PAD[3])
        out.append({"x": at[0] - rise, "y": at[1] - rise, "facing": FACES[facing, away],
                    "laptop": {"x": near[0] - table, "y": near[1] - table, "kinds": laptop_frames(away, facing)}})
    return {"seats": out}


def chair(facing, away=False):
    p = Prop(1, 1, 64, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    l0, l1 = WIDE

    glint, top, face, shade, band = LEATHER

    def tone(lit, low=False):
        return "!" + ((shade if low else face) if lit else shade)

    def padded(lit, tall):
        return lambda l, z: "!" + (top if lit else face) if z == tall - 1 else tone(lit, z == 0)

    def part(a, b, s0, s1, z0, z1, cap, front=None, side=None):
        p.box(a, b, *span(away, s0, s1), z0, z1, cap, front or tone(ahead), side or tone(flank))

    for l in (l0, l1 - 2):
        for s in (1, DEEP - 2):
            part(l, l + 2, s, s + 2, 0, 4, None, "!G3" if ahead else "!G2", "!G3" if flank else "!G2")
    part(l0, l1, 1, DEEP, 4, 5, None, "!" + band, "!" + band)
    part(l0 + 1, l1 - 1, 3, DEEP, 5, SEAT_TOP, "!" + top, padded(ahead, 2), padded(flank, 2))
    for l in (l0, l1 - 2):
        part(l, l + 2, 3, 11, 5, SEAT_TOP + 3, "!" + glint, padded(ahead, 5), padded(flank, 5))
    part(l0, l1, 0, 3, 5, 18, "!" + glint, padded(ahead, 13), padded(flank, 13))
    part(l0 + 1, l1 - 1, 0, 3, 18, 19, "!" + glint, "!" + (top if ahead else face), "!" + (top if flank else face))
    p.extra = rest(facing, away)
    return p.finish(outer=True, ink="T1")


def desk(facing):
    p = Prop(1, 3, 82, facing) if facing == "c" else Prop(3, 1, 82, facing)
    for l in (6, 86):
        slab_leg(p, l, 6, 26, DESK_TOP - 2)
    grain = oak(True, 31, False, (), (15,))
    top = lambda l, d: ("!G3" if l % 32 in (15, 16) else "!T5") if d in (14, 15) else grain(l, d)
    p.box(0, 96, 1, 31, DESK_TOP - 2, DESK_TOP, top, *steps(p, ("P2", "T5"), ("O1", "P2")))
    return p.finish(ink="W3")


def laptop(kind, stage, away):
    wide, deep = PAD[1] - PAD[0], PAD[3] - PAD[2]
    look = LAPTOPS[kind]
    exact = lambda tone: "!" + tone

    def draw(p, l, d):
        ahead, flank = lit_face(p), lit_face(p, False)
        sides = lambda tones: (exact(tones[1] if ahead else tones[2]), exact(tones[1] if flank else tones[2]))
        rest = (deep - 2, deep - 1) if away else (0, 1)

        def deck(x, y):
            if x in (0, wide - 1) or y in rest:
                return exact(look["pad"] if y in rest and 3 <= x < wide - 3 else look["base"][0])
            return exact(look["keys"][0 if y % 2 == rest[0] % 2 else 1])

        def stamp(at, depth, height):
            x, y = p.at(at, depth, height)
            for (dx, dy), tone in look["logo"].items():
                p.c.put(x + dx, y + dy, tone)

        p.box(l, l + wide, d, d + deep, 0, 1, exact(look["base"][0]) if stage == "closed" else deck, *sides(look["base"]))
        if stage == "closed":
            p.box(l, l + wide, d, d + deep, 1, 2, exact(look["cover"][0]), *sides(look["cover"]))
            stamp(l + wide // 2 + 0.5, d + deep // 2 + 0.5, 2)
            return
        opened = stage != "half"
        tall = look["tall"] - (0 if opened else 3)
        hinge = d + (0 if away else deep - 1) + (0 if opened else 2 if away else -2)
        typed = look["lines"][stage] if opened else ()
        edge = lambda x, z: min(x, wide - 1 - x, z, tall - 1 - z) == 0
        ink = lambda x, z: next((tone for row, start, n, tone in typed if z == row and start <= x < start + n), look["screen"])
        glow = lambda x, z: exact(look["bezel"] if edge(x, z) else ink(x, z))
        back = lambda x, z: exact(look["back"][1 if edge(x, z) else 0])
        face = (glow if away else back) if opened else exact(look["asleep"] if away else look["back"][0])
        p.box(l, l + wide, hinge, hinge + 1, 1, 1 + tall, exact(look["base"][0]), face, sides(look["base"])[1])
        if look.get("ears"):
            for start in (l, l + wide - 3):
                p.box(start, start + 3, hinge, hinge + 1, tall + 1, tall + 2, "!S1", "!S0", "!OUT")
                if look["ears"] == "cat":
                    p.box(start + 1, start + 2, hinge, hinge + 1, tall + 2, tall + 3, "!S1", "!Q1", "!OUT")
                else:
                    p.box(start, start + 3, hinge, hinge + 1, tall + 2, tall + 3, "!S1", "!S0", "!OUT")
        if opened and not away:
            stamp(l + wide // 2 - 0.5, hinge + 1, 1 + tall // 2 + 0.5)

    return box_item(wide, deep, draw)[0]


def laptops():
    out = []
    for kind in LAPTOPS:
        for away in (False, True):
            for stage in OPENING + TYPING[away]:
                for facing in ("c", "r"):
                    img, name = trim(laptop(kind, stage, away)(facing)), laptop_name(kind, stage, away, facing)
                    out.append((img, {"name": name, "file": "out/props/%s.png" % name, "width": img.width, "height": img.height,
                                      "footprint": {"c": 0, "r": 0}, "facing": facing, "mount": "table", "collidable": False, "tall": False}))
    return out


CATALOG = [
    ("reading_desk_c", desk, "c", 1, 3, False), ("reading_desk_r", desk, "r", 3, 1, False),
    ("reading_chair_c", chair, "c", 1, 1, False), ("reading_chair_r", chair, "r", 1, 1, False),
    ("reading_chair_back_c", lambda facing: chair(facing, True), "c", 1, 1, False),
    ("reading_chair_back_r", lambda facing: chair(facing, True), "r", 1, 1, False),
]
