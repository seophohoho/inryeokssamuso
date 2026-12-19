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
LINES = {"open": ((3, 5), (2, 2)), "open_2": ((3, 5), (2, 4)), "open_3": ((3, 5), (2, 6))}
FACES = {("c", False): "SE", ("r", False): "SW", ("c", True): "NW", ("r", True): "NE"}
OPENING = ("closed", "half")
TYPING = {False: ("open",), True: ("open", "open_2", "open_3")}
LEATHER = ("E3", "E2", "E1", "P1", "T1")


def spot(facing, l, d):
    return (d - CELL, -l) if facing == "c" else (l - CELL, d - CELL)


def span(away, s0, s1):
    return (CELL // 2 - s1, CELL // 2 - s0) if away else (CELL // 2 + s0, CELL // 2 + s1)


def laptop_name(stage, away, facing):
    return "reading_laptop_%s%s_%s" % ("back_" if away else "", stage, facing)


def rest(facing, away):
    l0, l1 = WIDE
    d0, d1 = span(away, 0, DEEP)
    a, b = spot(facing, l0, d0), spot(facing, l1, d1)
    at = spot(facing, CELL // 2, span(away, HIP, HIP)[0])
    near = spot(facing, PAD[1] if facing == "r" else PAD[0], -PAD[2] if away else CELL + PAD[3])
    return {
        "body": [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
        "seat": {"x": at[0], "y": at[1], "facing": FACES[facing, away],
                 "laptop": {"x": near[0] - DESK_TOP, "y": near[1] - DESK_TOP, "opening": [laptop_name(stage, away, facing) for stage in OPENING],
                            "typing": [laptop_name(stage, away, facing) for stage in TYPING[away]]}},
    }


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


def laptop(stage, away):
    wide, deep = PAD[1] - PAD[0], PAD[3] - PAD[2]

    def draw(p, l, d):
        ahead, flank = lit_face(p), lit_face(p, False)
        rest = (deep - 2, deep - 1) if away else (0, 1)
        keys = lambda x, y: "!S4" if x in (0, wide - 1) or y in rest else ("!S1" if y % 2 == rest[0] % 2 else "!S2")
        p.box(l, l + wide, d, d + deep, 0, 1, "!S4" if stage == "closed" else keys, "!S3" if ahead else "!S2", "!S3" if flank else "!S2")
        if stage == "closed":
            p.box(l, l + wide, d, d + deep, 1, 2, lambda x, y: "!L3" if (x, y) == (wide // 2, deep // 2) else "!S4", "!S4" if ahead else "!S3", "!S4" if flank else "!S3")
            return
        opened = stage != "half"
        tall = LID if opened else LID - 3
        hinge = d + (0 if away else deep - 1) + (0 if opened else 2 if away else -2)
        typed = LINES[stage] if opened else ()
        edge = lambda x, z: min(x, wide - 1 - x, z, tall - 1 - z) == 0
        glow = lambda x, z: "!S4" if edge(x, z) else ("!L3" if any(z == row and 2 <= x < 2 + n for row, n in typed) else "!B2")
        back = lambda x, z: "!S3" if edge(x, z) else ("!L3" if (x, z) == (wide // 2 - 1, tall // 2) else "!S4")
        face = (glow if away else back) if opened else ("!B1" if away else "!S4")
        p.box(l, l + wide, hinge, hinge + 1, 1, 1 + tall, "!S4", face, "!S3" if flank else "!S2")

    return box_item(wide, deep, draw)[0]


def laptops():
    out = []
    for away in (False, True):
        for stage in OPENING + TYPING[away]:
            for facing in ("c", "r"):
                img, name = trim(laptop(stage, away)(facing)), laptop_name(stage, away, facing)
                out.append((img, {"name": name, "file": "out/props/%s.png" % name, "width": img.width, "height": img.height,
                                  "footprint": {"c": 0, "r": 0}, "facing": facing, "mount": "table", "collidable": False, "tall": False}))
    return out


CATALOG = [
    ("reading_desk_c", desk, "c", 1, 3, False), ("reading_desk_r", desk, "r", 3, 1, False),
    ("reading_chair_c", chair, "c", 1, 1, False), ("reading_chair_r", chair, "r", 1, 1, False),
    ("reading_chair_back_c", lambda facing: chair(facing, True), "c", 1, 1, False),
    ("reading_chair_back_r", lambda facing: chair(facing, True), "r", 1, 1, False),
]
