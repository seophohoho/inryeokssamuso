from PIL import Image

from character import DIRECTIONS, FIGURES, FRAMES, H, W, cells, lowered
from hair import around
from palette import PALETTE


STAR = (
    "....h....",
    "...hhh...",
    "...hlh...",
    "hhhlhhhhm",
    ".hhhhhhm.",
    "..hhhmm..",
    "..hmmms..",
    ".mmm.mms.",
    ".ms...ss.",
)
HEART = (
    ".hh...hh.",
    "hlhh.hhms",
    "hlhmhmmms",
    "hhmmmmmms",
    ".mmmmmms.",
    "..mmmms..",
    "...mms...",
    "....s....",
)
CAT = (
    ".h......",
    ".hh.....",
    ".hlm....",
    ".hlmm...",
    ".hppmm..",
    ".hpppmm.",
    ".smpppss",
    ".smmsss.",
    "..ss....",
)
DOG = (
    "...hhhm.",
    "...hlhhm",
    "..hlhhmm",
    ".hhhhmss",
    "hhhhmmss",
    "hhhhmms.",
    "hhhmmms.",
    "hhmmmss.",
    "hmmmmss.",
    "hmmmmss.",
    "mpppps..",
    ".pppss..",
    "..sss...",
)
RABBIT = (
    ".hhh..",
    "hllhh.",
    "hlpph.",
    "hlpph.",
    "hlppm.",
    "hlppm.",
    ".hpphm",
    ".hpphm",
    ".hppmm",
    "..hmms",
    "..hms.",
)
BEAR = (
    "..hhh..",
    ".hlhhm.",
    "hhmmmhm",
    "hmpppmm",
    "hmpppmm",
    ".mmpps.",
    "..mss..",
)
RIBBON = (
    ".hh........hh.",
    "hlhhh....hhhhl",
    "hmmmhh..hhmmmh",
    "hmssmhpphmssmh",
    "hmmsmhpphmsmmh",
    "hmmmhsssshmmmh",
    ".mmsmh..hmmsm.",
    "...hms..smh...",
    "..hmms..smmh..",
)
SPROUT = (
    "...........hhh",
    "..........hlmh",
    "hhh......hlmmh",
    "hlhhh...hmmhms",
    "hhlmmh..mhhms.",
    ".mmhmmhmhsss..",
    "..sssmhh......",
    "......mh......",
    "......mh......",
)

DIAGONAL = {
    "ribbon": (
        ".hh........",
        "hlhh....hh.",
        "hmmhh..hhhl",
        "hmsmhpphmmh",
        "hmmshmmsmmh",
        ".mmhssshmmh",
        "...hm.hmms.",
        "..hms.smh..",
        "..ms..smmh.",
    ),
    "sprout": (
        "........hh.",
        ".......hlmh",
        "hhh...hlmms",
        "hlhh..mhms.",
        "hhmmh.hms..",
        ".mhmhhms...",
        "..ssmh.....",
        ".....mh....",
        ".....mh....",
    ),
}

BANDS = {
    "S": (15, (
        "....hlhhhhhhmm....",
        "...hhmmmmmmmmmm...",
        "..hhm........mmm..",
        ".hh............mm.",
        ".hm............ms.",
        "hm..............ms",
        "hm..............ms",
        ".m..............s.",
    )),
    "SW": (19, (
        ".lhhhhhmm...",
        "hmmmmmhmmmm.",
        ".......mmmmm",
        ".........mmm",
        ".........mms",
        ".........mms",
        "..........ms",
        "..........ms",
        "..........s.",
    )),
    "W": (21, (
        ".lhmm.",
        ".hmm..",
        ".hmm..",
        ".hmm..",
        "..hmm.",
        "..hmm.",
        "..hms.",
        "..hms.",
        "...ms.",
        "...s..",
    )),
}
VIEW = {"S": "S", "SW": "SW", "W": "W", "NW": "SW", "N": "S", "NE": "SW", "E": "W", "SE": "SW"}
MIRROR = ("NW", "E", "SE")
BACK = ("NW", "N", "NE")
PAIR = {
    "S": ((16, 0), (31, 0)),
    "SW": ((18, -2), (29, 2)),
    "W": ((23, -3), (24, 3)),
}
DOG_FAR = ("....hm", "..hhhm", ".hhhms", ".hhmms", "hhmms.", "hmmms.", "hmmm..", "hmmp..", ".ps...", ".s....")

HEADBANDS = (
    ("star", STAR, 2, "G2 G3 F3 F4", "G2 G3 F3 F4", "G3", ("..h..", ".hh..", ".hh..", "hlhhm", ".hhm.", ".mm..", ".ms..", ".ms..")),
    ("heart", HEART, 3, "R2 Q1 Q2 F4", "R2 Q1 Q2 F4", "Q1", (".hh.", "hlhm", "hmmm", "hmms", "hmms", ".ms.", ".ms.", "..s.")),
    ("cat", CAT, 4, "S0 S1 S2 S3", "S0 S1 S2 S3", "Q2", ("..h.", ".hh.", ".hhm", ".hhm", ".hmm", "hpmm", "hpmm", "mmss")),
    ("dog", DOG, 8, "W1 W3 W4 W6", "W1 W3 W6 P3", "P3", (".hhhm.", "hlhhmm", "hhhmms", "hhmmms", "hhmmms", "hhmmms", "hmmmms", "hmmmms", ".mmpps", ".mppps", "..mss.")),
    ("rabbit", RABBIT, 2, "P1 P3 F4 L3", "P2 P3 L3 F4", "Q2", (".hh.", "hlhm", "hlhm", "hphm", "hphm", "hphm", "hphm", ".hhm", ".hhm", ".hms", "..ms")),
    ("bear", BEAR, 5, "W2 W4 W6 P3", "W2 W4 W6 P3", "P3", (".hh.", "hlhm", "hhmm", "hhmm", "hmms", ".mms", "..s.")),
    ("ribbon", RIBBON, 3, "B0 B2 L1 L2", "B1 B2 L1 L3", "F3", (".hh.", "hlhm", "hhmm", "hmms", "hmms", ".ms.", ".hm.", ".hms", ".mms")),
    ("sprout", SPROUT, 2, "V0 V2 V3 P3", "V1 V2 V3 P3", "V2", ("....hh", "...hlm", "hh.hhm", "hmhmm.", ".mhm..", "..hm..", "..hm..", "..hm..")),
)


def stamp(pixels, rows, colors, x, y, flip=False):
    fill = {}
    for j, row in enumerate(rows):
        for i, tone in enumerate(row[::-1] if flip else row):
            if tone != ".":
                fill[x + i, y + j] = colors[tone]
    for point in fill:
        for p in around(*point):
            pixels[p] = "OUT"
    pixels.update(fill)


def draw(style, direction):
    name, front, top, band, tones, accent, side = style
    view = VIEW[direction]
    x, rows = BANDS[view]
    pixels = {}
    strap = dict(zip("smhl", band.split()))
    stamp(pixels, rows, strap, x, 10)
    colors = dict(zip("smhl", tones.split()))
    colors["p"] = colors["m"] if direction in BACK and name != "dog" else accent
    shape = side if view == "W" else front
    if name in DIAGONAL:
        if view == "SW":
            shape = DIAGONAL[name]
        stamp(pixels, shape, colors, (W - len(shape[0])) // 2, top, direction == "N")
    elif name == "dog" and view == "W":
        stamp(pixels, side, colors, 21, top)
    elif name == "dog" and view == "SW":
        stamp(pixels, DOG_FAR, colors, 14, top + 1)
        stamp(pixels, front, colors, 25, top + 1, True)
    else:
        width = len(shape[0])
        for i, (cx, offset) in enumerate(PAIR[view]):
            y = max(2, top + offset)
            x = cx - (width - 1 + i) // 2
            if name in ("star", "heart"):
                start = y + len(shape) - 1
                stamp(pixels, ("h",) * (15 + offset - start), strap, cx, start)
            stamp(pixels, shape, colors, x, y, flip=i == 1)
    return pixels


def sheet(style):
    out = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)))
    views = {d: draw(style, d) for d in DIRECTIONS}
    for i, j, d, f in cells():
        y0 = j * H + int(lowered(f))
        for (x, y), ink in views[d].items():
            col = W - 1 - x if d in MIRROR else x
            out.putpixel((i * W + col, y0 + y), PALETTE[ink])
    return out


def build():
    bodies = [f["name"] for f in FIGURES]
    out = []
    for style in HEADBANDS:
        name = "headband_" + style[0]
        out.append((sheet(style), {"name": name, "bodies": bodies, "file": "out/characters/hat/%s.png" % name}))
    return out
