from PIL import Image

from character import DIRECTIONS, FIGURES, FRAMES, H, W, cells, lowered
from palette import PALETTE

VIEWS = {
    "S": {"right": (19, 22, 20), "left": (25, 28, 20), "bridge": ((23, 21), (24, 21)), "arm": ((17, 21), (18, 21), (29, 21), (30, 21))},
    "SW": {"right": (17, 19, 19), "left": (20, 23, 20), "bridge": (), "arm": ((24, 21), (25, 21), (26, 21), (27, 20))},
    "W": {"left": (17, 19, 19), "bridge": ((16, 21),), "arm": ((20, 21), (21, 21), (22, 21), (23, 20))},
    "NW": {"bridge": (), "arm": ((17, 20), (18, 20))},
    "N": {"bridge": (), "arm": ()},
}
BIG = {
    "S": {"right": (18, 23, 19), "left": (24, 29, 19), "bridge": (), "arm": ((17, 21), (30, 21))},
    "SW": {"right": (16, 19, 18), "left": (19, 24, 19), "bridge": (), "arm": ((25, 21), (26, 21), (27, 20))},
    "W": {"left": (16, 20, 18), "bridge": (), "arm": ((21, 21), (22, 21), (23, 20))},
    "NW": {"bridge": (), "arm": ((17, 20), (18, 20))},
    "N": {"bridge": (), "arm": ()},
}
PATCH = {
    "S": (24, 28, 20, ((23, 19), (22, 19), (21, 18), (20, 18), (19, 17), (18, 17), (17, 16), (29, 20), (30, 20))),
    "SW": (19, 23, 20, ((18, 19), (17, 18), (24, 20), (25, 20), (26, 20), (27, 19), (28, 19), (29, 19))),
    "W": (16, 20, 19, tuple((x, 19) for x in range(21, 26)) + tuple((x, 18) for x in range(26, 31))),
    "NW": (0, 0, 0, tuple((x, 19) for x in range(17, 23)) + tuple((x, 18) for x in range(23, 31))),
    "N": (0, 0, 0, tuple((x, 19) for x in range(17, 22)) + tuple((x, 18) for x in range(22, 27)) + tuple((x, 17) for x in range(27, 31))),
    "NE": (0, 0, 0, tuple((x, 18) for x in range(17, 23)) + tuple((x, 17) for x in range(23, 31))),
    "E": (0, 0, 0, tuple((x, 17) for x in range(17, 24)) + tuple((x, 16) for x in range(24, 31))),
    "SE": (27, 30, 19, ((26, 18), (25, 18), (24, 17), (23, 17), (22, 17), (21, 16), (20, 16), (19, 16), (18, 16))),
}
MIRROR = {"SE": "SW", "E": "W", "NE": "NW"}
SWAP = {"left": "right", "right": "left"}


def view(direction, views=VIEWS):
    if direction not in MIRROR:
        return views[direction]
    out = {}
    for key, cells in views[MIRROR[direction]].items():
        if key in SWAP:
            out[SWAP[key]] = (47 - cells[1], 47 - cells[0], cells[2])
        else:
            out[key] = tuple((47 - x, y) for x, y in cells)
    return out


def lens(box):
    x0, x1, y = box
    inside = {(a, b) for a in range(x0 + 1, x1) for b in range(y + 1, y + 4)}
    top = {(a, y) for a in range(x0 + 1, x1)}
    low = {(a, y + 4) for a in range(x0 + 1, x1)}
    sides = {(a, b) for a in (x0, x1) for b in range(y + 1, y + 4)}
    corners = {(a, b) for a in (x0, x1) for b in (y, y + 4)}
    return inside, top, low, sides, corners


def wire(v):
    out = {q: "G2" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            inside, top, low, sides, _ = lens(v[side])
            out.update({q: "G2" for q in top | low | sides})
            out[min(top)] = "G3"
    return out


def square(v):
    out = {q: "B1" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            inside, top, low, sides, corners = lens(v[side])
            out.update({q: "B1" for q in top | low | sides | corners})
            out.update({q: "B0" for q in top})
    return out


def cat(v):
    out = {q: "R1" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            x0, x1, y = v[side]
            inside, top, low, sides, corners = lens(v[side])
            out.update({q: "R2" for q in low | sides})
            out.update({q: "R1" for q in top | {c for c in corners if c[1] == y}})
            tip = x0 if side == "right" else x1
            out[tip, y - 1] = "R1"
    return out


def sun(v):
    out = {q: "OUT" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            inside, top, low, sides, corners = lens(v[side])
            out.update({q: "OUT" for q in top | sides | low | {c for c in corners if c[1] == v[side][2]}})
            out.update({q: "S0" for q in inside})
            x, y = min(inside)
            out[x, y] = "S3"
    return out


def monocle(v):
    if "right" not in v:
        return {}
    x0, x1, y = v["right"]
    inside, top, low, sides, _ = lens(v["right"])
    out = {q: "G2" for q in top | low | sides}
    out[min(top)] = "F3"
    edge = x0 if x0 < 24 else x1
    out.update({(edge, y + 5 + k): "G2" if k % 2 else "G3" for k in range(3)})
    return out


def goggles(v):
    out = {}
    for x, y in v["bridge"] + v["arm"]:
        out[x, y], out[x, y + 1] = "W3", "W2"
    for side in SWAP:
        if side in v:
            inside, top, low, sides, corners = lens(v[side])
            out.update({q: "G2" for q in top | low | sides | corners})
            out.update({q: "B2" for q in inside})
            out.update({q: "B1" for q in inside if q[1] == v[side][2] + 3})
            out[min(inside, key=lambda q: (q[1], q[0]))] = "F4"
    return out


def big(v):
    v = view(v["facing"], BIG)
    both = "right" in v and "left" in v
    out = {q: "S0" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            x0, x1, y = v[side]
            nose = x1 if side == "right" else x0
            out.update({(x, b): "S0" for x in range(x0 + 2, x1 - 1) for b in (y, y + 6)})
            out.update({(x, b): "S0" for x in (x0 + 1, x1 - 1) for b in (y + 1, y + 5)})
            out.update({(x, y + k): "S0" for x in (x0, x1) for k in (2, 3, 4) if k == 3 or not both or x != nose})
            if x1 - x0 > 4:
                out[x0 + 1, y + 2] = "F4"
    return out


def eyepatch(v):
    x0, x1, y, strap = PATCH[v["facing"]]
    out = {q: "S0" for q in strap}
    if x1:
        out.update({(x, b): "S0" for x in range(x0, x1 + 1) for b in range(y, y + 4)})
        out.update({(x, y + 4): "OUT" for x in range(x0 + 1, x1)})
        out.update({(x, y): "OUT" for x in range(x0, x1 + 1)})
        out.update({(x0 + 1, y + 1): "S2", (x0 + 2, y + 1): "S1", (x0 + 1, y + 2): "S1"})
    return out


def brow(v):
    out = {q: "G3" for q in v["bridge"] + v["arm"]}
    for side in SWAP:
        if side in v:
            x0, x1, y = v[side]
            out.update({(x, y): "S0" for x in range(x0, x1 + 1)})
            out.update({(x, y + 1): "S0" for x in (x0, x1)})
            out.update({(x, y + 2): "G2" for x in (x0, x1)})
    return out


def wide(rows, rim, glass, other=None):
    def paint(v):
        facing = v["facing"]
        v = view(facing, BIG)
        out = {q: rim for q in v["arm"]}
        for side in SWAP:
            if side not in v:
                continue
            x0, x1, y = v[side]
            if facing == "S":
                if side == "right":
                    x0 = x1 - len(rows[0]) + 1
                else:
                    x1 = x0 + len(rows[0]) - 1
            colors = {"#": rim, "+": "L3", "o": other if other and side == "left" else glass}
            for j, row in enumerate(rows):
                for x in range(x0, x1 + 1):
                    mark = row[round((x - x0) * (len(row) - 1) / (x1 - x0))]
                    if mark != ".":
                        out[x, y + j] = colors[mark]
        return out
    return paint


def visor(v):
    v = view(v["facing"], BIG)
    out = {q: "B0" for q in v["arm"]}
    for side in SWAP:
        if side in v:
            x0, x1, y = v[side]
            for x in range(x0, x1 + 1):
                for j, color in enumerate(("B0", "A1", "A3", "L2", "A2", "B0")):
                    out[x, y + j] = "L3" if 0 < j < 4 and (x + j) % 7 == 1 else color
    return out


def variant(paint, **colors):
    return lambda v: {q: colors.get(ink, ink) for q, ink in paint(v).items()}


GLASSES = (
    ("wire", wire), ("square", square), ("cat", cat), ("sun", sun),
    ("monocle", monocle), ("goggles", goggles), ("round", big), ("eyepatch", eyepatch),
    ("brow", brow),
    ("slim", wide(("......", "......", "######", "#+ooo#", ".####."), "OUT", "U1")),
    ("cinema", wide(("######", "#+ooo#", "#oooo#", "#oooo#", "#oooo#", "######"), "E3", "R2", "A2")),
    ("heart", wide((".##.##.", "#+o#oo#", "#ooooo#", ".#ooo#.", "..#o#..", "...#..."), "R1", "Q1")),
    ("shutter", wide(("######", "#oooo#", "######", "#oooo#", "######", ".####."), "L3", "U1")),
    ("visor", visor),
    ("wire_silver", variant(wire, G2="C1", G3="L3")),
    ("wire_green", variant(wire, G2="N1", G3="N2")),
    ("square_brown", variant(square, B1="W3", B0="W1")),
    ("square_white", variant(square, B1="L2", B0="L3")),
    ("square_cobalt", variant(square, B1="A2", B0="A1")),
    ("cat_violet", variant(cat, R1="U1", R2="U2")),
    ("cat_honey", variant(cat, R1="W2", R2="G3")),
    ("sun_sunset", variant(sun, OUT="R1", S0="F1", S3="F3")),
    ("sun_forest", variant(sun, OUT="V0", S0="N1", S3="N2")),
    ("sun_ocean", variant(sun, OUT="B0", S0="A2", S3="L2")),
    ("goggles_orange", variant(goggles, W3="S1", W2="S0", G2="B0", B2="F2", B1="F1")),
    ("goggles_violet", variant(goggles, W3="U1", W2="B0", G2="L2", B2="U2", B1="U1")),
    ("goggles_green", variant(goggles, W3="V1", W2="V0", G2="S0", B2="N2", B1="N1")),
    ("round_gold", variant(big, S0="G3")),
    ("round_red", variant(big, S0="R2")),
    ("round_blue", variant(big, S0="A2")),
    ("monocle_silver", variant(monocle, G2="C1", G3="C2", F3="L3")),
    ("eyepatch_white", variant(eyepatch, S0="L2", OUT="C1", S2="L3", S1="C2")),
)


def draw(paint, direction, frame):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    drop = int(lowered(frame))
    for (x, y), name in paint({**view(direction), "facing": direction}).items():
        img.putpixel((x, y + drop), PALETTE[name] + (255,))
    return img


def sheet(paint):
    out = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for i, j, d, f in cells():
        out.paste(draw(paint, d, f), (i * W, j * H))
    return out


def build():
    return [(sheet(paint), {"name": name, "bodies": [f["name"] for f in FIGURES], "file": "out/characters/glasses/%s.png" % name}) for name, paint in GLASSES]
