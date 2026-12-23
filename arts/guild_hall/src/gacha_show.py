import json
import math
import sys
from pathlib import Path

from PIL import Image

from iso import h2
from palette import PALETTE
from panel import COIN_KEY, TICKET_KEY

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gacha_show"
PREVIEW = ROOT / "preview"
NAME = "gacha_show"
GRADES = ("common", "rare", "epic", "legendary")
BACKDROP = PALETTE["OUT"]
ZOOM = 3
QUARTER, EIGHTH = math.pi / 4, math.pi / 8
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))

W, H, MID = 176, 240, 88
ORB_X, ORB_Y, ORB_R = 88, 78, 53
BALL = 9
REACH = ORB_R - BALL - 3.5
DIAL_X, DIAL_Y, DIAL_R = 50, 169, 20
STAR_X, STAR_Y = 89, 169
PLATE = (108, 149, 43, 40)
BEZEL = (114, 154, 15, 30)
SLOT = (121, 169)
LAMP = (138.5, 163.5)
CHUTE = (54, 195, 68, 31)
TRAY = (57, 198, 119, 223)
REST = (88, 213)
LARGE = 64
POD, POD_Y, POD_R, POD_LIP = 80, 44, 28, 9
MEDAL, MEDAL_R = 48, 23
GLEAM = 96
TOKEN = 14

COIN = [
    ".....ooooo.....",
    "...ooHHHaaoo...",
    "..oHHaaaaaabo..",
    ".oHaaaaaaaaabo.",
    ".oHaaooooaaabo.",
    "oHaaaoaaaoaabbo",
    "oHaaaoaaaoaabbo",
    "oaaaaooooaabbbo",
    "oaaaaoaaaaabbbo",
    "oaaaaoaaaabbbco",
    ".oaaaoaaabbbco.",
    ".oaaaaaabbbbco.",
    "..oaabbbbbbco..",
    "...oobbbccoo...",
    ".....ooooo.....",
]
TICKET = [
    ".ooo...ooo.",
    "oHHaoooaabo",
    "oHaaaaaaabo",
    "oHaaaaaaabo",
    "oHbabababbo",
    "oHaaaaaaabo",
    "oHaaaSaaabo",
    "oHaaSSSaabo",
    "oHSSSSSSSbo",
    "oHaSSSSsabo",
    "oHaaSSsaabo",
    "oHaSSassabo",
    "oHaSaaasabo",
    "oHaaaaaaabo",
    "oHaaaaaaabo",
    "oabboooabbo",
    ".ooo...ooo.",
]
STAR = [
    "..........#..........",
    "..........#..........",
    ".........###.........",
    ".........###.........",
    ".........###.........",
    "........#####........",
    "........#####........",
    "#####################",
    ".###################.",
    "...###############...",
    "....#############....",
    ".....###########.....",
    "......#########......",
    "......#########......",
    ".....###########.....",
    ".....####...####.....",
    "....####.....####....",
    "....###.......###....",
    "....#...........#....",
]
ARROW = ["...#.....", "..##.....", ".########", "#########", ".########", "..##.....", "...#....."]
MARK = ["###.", "#..#", "#..#", "###.", "#...", "#..."]
BOLT = [".ab.", "abbc", "abcc", ".cc."]
BOLT_KEY = {"a": "L3", "b": "S4", "c": "S2"}
GLINTS = ([], ["#"], [".#.", "###", ".#."], ["..#..", "..#..", "#####", "..#..", "..#.."], ["...#...", "...#...", "...#...", "#######", "...#...", "...#...", "...#..."])

SHELLS = {
    "blue": ("C2", "A3", "A2", "A1"),
    "gold": ("F4", "F3", "G3", "G2"),
    "orange": ("F3", "F2", "F1", "R2"),
    "green": ("P3", "N2", "N1", "V1"),
    "purple": ("Q2", "U2", "U1", "B0"),
    "pink": ("L3", "Q2", "Q1", "R3"),
    "blank": ("L3", "E2", "E1", "S2"),
}
PILE = (
    (1, -27, "pink", 20, 20),
    (-27, -10, "purple", -25, 13),
    (-9, -12, "orange", 15, 13),
    (10, -11, "blue", -10, 13),
    (28, -9, "green", 30, 13),
    (-36, 5, "blue", 10, 7),
    (-18, 4, "blank", -35, 7),
    (0, 5, "green", 5, 7),
    (18, 4, "gold", -15, 7),
    (36, 5, "pink", 25, 7),
    (-27, 21, "green", -5, 4),
    (-9, 20, "gold", 40, 4),
    (9, 21, "purple", -20, 4),
    (27, 20, "blue", 12, 4),
    (-17, 35, "orange", -12, 2),
    (1, 36, "blue", 22, 2),
    (19, 35, "pink", -30, 2),
)
JOLTS = ((2, 0), (-1, 0), (0, -1), (1, 0), (-2, -1), (1, 0), (0, 0), (-1, 0), (2, -1), (0, 0), (-1, 0), (0, 0))
COIN_PATH = ((157, 127, 7.5, 7.5), (152, 130, 7.5, 7.5), (146, 135, 7.5, 7.5), (140, 142, 6.5, 7.5), (134, 150, 5.5, 7.5), (128, 159, 3.5, 7.5), (*SLOT, 1.5, 7.5),
             (*SLOT, 1.5, 4.5))
TICKET_PATH = ((157, 127, 11), (152, 130, 11), (146, 135, 11), (140, 142, 9), (134, 150, 7), (128, 159, 5), (*SLOT, 3), (*SLOT, 1))
DROP_PATH = ((72, 193, -1.9), (74, 201, -1.6), (77, 209, -1.2), (80, 213, -0.8), (83, 208, -0.45), (86, 213, -0.1), (87.5, 211, 0.1), (*REST, 0.2))

HERO_R = 10.5
MEDALS = {
    "common": ("W2", "W4", "P2", "P3", "E3"),
    "rare": ("B0", "A1", "A2", "A3", "C2"),
    "epic": ("B0", "U1", "U2", "Q1", "Q2"),
    "legendary": ("R1", "F1", "F2", "F3", "F4"),
    "blank": ("S0", "S2", "S3", "S4", "E1"),
}
TOKENS = {"gold": ("W2", "G3", "F3", "F4"), "silver": ("S1", "C1", "C2", "L3")}
HEROES = {
    "common": {"lid": ("W6", "W5", "W4", "W3", "W1"), "base": ("L3", "L3", "E3", "E1", "S2"), "glow": ("F4", "P3")},
    "rare": {"lid": ("L3", "A3", "A2", "A1", "B0"), "base": ("L3", "L3", "L3", "C2", "C1"), "glow": ("L3", "A3")},
    "epic": {"lid": ("L3", "U2", "U2", "U1", "B0"), "base": ("L3", "L3", "Q2", "Q1", "U1"), "glow": ("L3", "Q2")},
    "legendary": {"lid": ("F4", "R2", "R1", "R0", "OUT"), "base": ("F4", "F4", "F3", "G3", "W2"), "glow": ("F4", "F3")},
}


class Art:
    def __init__(self, w, h, ink=None):
        self.w, self.h = w, h
        self.ink = ink or [None] * (w * h)

    def copy(self):
        return Art(self.w, self.h, self.ink[:])

    def put(self, x, y, tone):
        if tone and 0 <= x < self.w and 0 <= y < self.h:
            self.ink[y * self.w + x] = tone

    def area(self, x0, y0, x1, y1, tone):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.put(x, y, tone(x, y) if callable(tone) else tone)

    def disc(self, cx, cy, r, tone):
        for y in range(math.floor(cy - r), math.ceil(cy + r)):
            for x in range(math.floor(cx - r), math.ceil(cx + r)):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                far = math.hypot(dx, dy)
                if far < r:
                    self.put(x, y, tone(dx, dy, far) if callable(tone) else tone)

    def stamp(self, rows, key, x, y):
        for j, row in enumerate(rows):
            for i, mark in enumerate(row):
                self.put(x + i, y + j, key.get(mark))

    def over(self, other, dx=0, dy=0):
        if (dx, dy) == (0, 0) and (other.w, other.h) == (self.w, self.h):
            self.ink = [b or a for a, b in zip(self.ink, other.ink)]
            return self
        for y in range(other.h):
            for x in range(other.w):
                self.put(x + dx, y + dy, other.ink[y * other.w + x])
        return self

    def cast(self, other, tone):
        for y in range(other.h):
            for x in range(other.w):
                if other.ink[y * other.w + x]:
                    self.put(x + 1, y + 1, tone)
        return self.over(other)

    def rim(self, tone):
        src = self.ink[:]
        for y in range(self.h):
            for x in range(self.w):
                if src[y * self.w + x] and any(not (0 <= x + i < self.w and 0 <= y + j < self.h and src[(y + j) * self.w + x + i]) for i, j in NEAR):
                    self.ink[y * self.w + x] = tone
        return self

    def halo(self, tone):
        src = self.ink[:]
        for y in range(self.h):
            for x in range(self.w):
                if src[y * self.w + x]:
                    for i, j in NEAR:
                        if 0 <= x + i < self.w and 0 <= y + j < self.h and not src[(y + j) * self.w + x + i]:
                            self.put(x + i, y + j, tone)
        return self

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        img.putdata([PALETTE[tone] + (255,) if tone else (0, 0, 0, 0) for tone in self.ink])
        return img


def glint(art, x, y, size, tone):
    rows = GLINTS[size]
    art.stamp(rows, {"#": tone}, x - len(rows) // 2, y - len(rows) // 2)


def star_face(dx, dy, big, small, turn=-math.pi / 2, whole=False):
    step = math.pi / 5
    k = int(((math.atan2(dy, dx) - turn) % (2 * math.pi)) / step) % 10
    (ax, ay), (bx, by) = (((big, small)[(k + n) % 2] * math.cos(turn + (k + n) * step), (big, small)[(k + n) % 2] * math.sin(turn + (k + n) * step)) for n in (0, 1))
    if not whole and ((bx - ax) * (dy - ay) - (by - ay) * (dx - ax)) * ((bx - ax) * -ay + (by - ay) * ax) < 0:
        return None
    nx, ny = by - ay, ax - bx
    if nx * ax + ny * ay < 0:
        nx, ny = -nx, -ny
    return -(nx + ny) / (math.hypot(nx, ny) * math.sqrt(2))


def ball(art, cx, cy, r, turn, shell, inside=None):
    spark, light, dark, line = shell
    ux, uy = math.sin(turn), -math.cos(turn)
    for y in range(math.floor(cy - r), math.ceil(cy + r)):
        for x in range(math.floor(cx - r), math.ceil(cx + r)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            far = math.hypot(dx, dy)
            if far >= r or (inside and not inside(x, y)):
                continue
            up = dx * ux + dy * uy
            if far >= r - 1.15:
                tone = line if up > 0 else "S2"
            elif abs(up) < 0.9:
                tone = line
            elif math.hypot(dx + r * 0.36, dy + r * 0.4) < r * 0.2:
                tone = spark if up > 0 else "L3"
            elif math.hypot(dx + r * 0.3, dy + r * 0.3) > r * 0.96:
                tone = dark if up > 0 else "E1"
            else:
                tone = light if up > 0 else "L3"
            art.put(x, y, tone)


def orb():
    art = Art(W, H)

    def tone(dx, dy, far):
        if far > ORB_R - 1.2:
            return "B0"
        lean = (dx + dy) / ORB_R
        if far > ORB_R - 3.6:
            return "L3" if lean < -0.75 else "C2" if lean < 0.35 else "L2" if lean < 0.95 else "L1"
        glow = math.hypot(dx + 16, dy + 22)
        return "C2" if glow < 33 else "L2" if glow < 37 else "C1"

    art.disc(ORB_X, ORB_Y, ORB_R, tone)
    return art


def shine(art):
    def tone(dx, dy, far):
        deg = math.degrees(math.atan2(dy, dx))
        if ORB_R - 12.5 < far < ORB_R - 8.5 and (-160 < deg < -113 or -105 < deg < -98):
            return "L3"
        if ORB_R - 8 < far < ORB_R - 6 and 24 < deg < 60:
            return "C2"
        return None

    art.disc(ORB_X, ORB_Y, ORB_R, tone)


def cap():
    part = Art(W, H)

    def dome(x, y):
        dx, dy = (x + 0.5 - MID) / 22, (28 - y - 0.5) / 14
        if dx * dx + dy * dy >= 1:
            return None
        if 0.5 < math.hypot(dx, dy) < 0.78 and 0.25 < dy and -0.66 < dx < -0.12:
            return "Q1"
        return "U1" if dx + (1 - dy) * 0.3 > 0.62 else "U2"

    part.area(MID - 22, 14, MID + 22, 28, dome)
    part.area(MID - 25, 27, MID + 25, 31, lambda x, y: "Q2" if y == 27 and x < MID + 8 else "R3" if y == 30 or x > MID + 17 else "Q1")
    part.rim("B0")
    knob = Art(W, H)

    def gold(dx, dy, far):
        if math.hypot(dx + 2, dy + 2) < 1.3:
            return "F4"
        return "F3" if dx + dy < 1.5 else "G3" if dx + dy < 5 else "G2"

    knob.disc(MID, 9.5, 5.6, gold)
    knob.rim("B0")
    return part.over(knob)


def collar():
    part = Art(W, H)
    for y in range(120, 139):
        k = y - 120
        wide = 38 if k < 9 else 38 + min(7, k - 8)
        for x in range(MID - wide, MID + wide):
            nx = (x + 0.5 - MID) / wide
            lift = round(3 * math.sqrt(max(0.0, 1 - nx * nx)))
            if k < lift:
                continue
            if k == lift + 1:
                tone = "L3" if nx < 0.1 else "S4"
            elif k == 9:
                tone = "S1"
            elif -0.62 < nx < -0.5:
                tone = "L3"
            elif nx < -0.84:
                tone = "S3"
            else:
                tone = "S4" if nx < 0.08 else "S3" if nx < 0.6 else "S2"
            part.put(x, y, tone)
    for x in (MID - 22, MID + 20):
        part.area(x, 124, x + 2, 126, "S1")
    return part.rim("B0")


def shell():
    part = Art(W, H)

    def body(x, y):
        if y < 147 or y > 222 or x > 156:
            return "U1"
        if y == 191:
            return "U1"
        if 205 <= y <= 214 and y % 3 == 1 and (22 <= x <= 44 or 131 <= x <= 153):
            return "U1"
        return "U2"

    part.area(14, 145, 162, 228, body)
    part.area(11, 137, 165, 145, lambda x, y: "Q2" if y == 138 else "R3" if y == 143 else "Q1")
    part.area(12, 228, 164, 234, lambda x, y: "S2" if y == 228 else "S0" if y == 233 else "S1")
    for x in (20, 134):
        part.area(x, 234, x + 22, 238, lambda x, y: "S1" if y == 234 else "S0")
    part.rim("B0")
    part.area(12, 144, 164, 145, "B0")
    part.area(14, 227, 162, 228, "B0")
    for x, y in ((17, 190), (155, 190), (17, 218), (155, 218)):
        part.stamp(BOLT, BOLT_KEY, x, y)
    return part


def star():
    part = Art(W, H)
    for j, row in enumerate(STAR):
        for i, mark in enumerate(row):
            if mark == "#":
                lit = star_face(i - 10, j - 10, 10, 3.8, whole=True)
                part.put(STAR_X - 10 + i, STAR_Y - 10 + j, "F4" if lit > 0.75 else "F3" if lit > 0.1 else "G3" if lit > -0.6 else "G2")
    return part


def plate():
    x0, y0, w, h = PLATE
    part = Art(W, H)

    def tone(x, y):
        i, j = x - x0, y - y0
        if 22 <= i <= 39 and 5 <= j <= 23:
            return "OUT" if j == 5 or i == 22 else "B0"
        return "E1" if max(i - w, j - h) == -2 else "E2" if max(i - w, j - h) == -3 or (i > 20 and j > 24) else "E3"

    part.area(x0, y0, x0 + w, y0 + h, tone)
    part.rim("B0")
    bx, by, bw, bh = BEZEL
    sx, sy = SLOT
    box = Art(W, H)

    def metal(x, y):
        i, j = x - bx, y - by
        if min(i, bw - 1 - i) + min(j, bh - 1 - j) < 2:
            return None
        if abs(x - sx) <= 1 and abs(y - sy) <= 9:
            return "OUT" if x < sx or y < sy - 7 else "B0"
        if abs(x - sx) <= 2 and abs(y - sy) <= 10:
            return "S2" if x < sx or y < sy else "L3"
        if i == 1 or j == 1:
            return "L3"
        return "S2" if i == bw - 2 or j == bh - 2 else "S4" if i + j < 26 else "S3"

    box.area(bx, by, bx + bw, by + bh, metal)
    part.cast(box.rim("B0"), "E1")
    part.stamp(ARROW, {"#": "U1"}, x0 + 26, y0 + 28)
    return part


def chute():
    x0, y0, w, h = CHUTE
    left, top, right, bottom = TRAY
    part = Art(W, H)

    def tone(x, y):
        i, j = x - x0, y - y0
        edge = min(i, j, w - 1 - i, h - 1 - j)
        if edge < 3 or (min(i, w - 1 - i) + j < 8):
            return "E3" if min(i, j) < 3 and i + j < w else "E2" if edge < 3 else "E1"
        if y >= bottom - 3:
            return "B2" if y == bottom - 3 else "B1"
        return "OUT" if j < 6 or i < 5 else "B0"

    part.area(x0, y0, x0 + w, y0 + h, tone)
    return part.rim("B0")


def chassis():
    art = Art(W, H)
    shine(art)
    art.over(cap())
    art.over(collar())
    art.over(shell())
    art.cast(star(), "U1")
    art.cast(plate(), "U1")
    art.cast(chute(), "U1")
    ring = Art(W, H)
    ring.disc(DIAL_X, DIAL_Y, DIAL_R, "B0")
    return art.cast(ring, "U1")


def dial(art, turn):
    ux, uy = math.cos(turn), math.sin(turn)

    def tone(dx, dy, far):
        if far > DIAL_R - 1.1:
            return "B0"
        lean = (dx + dy) / DIAL_R
        if far > DIAL_R - 4.6:
            deg = math.degrees(math.atan2(dy, dx)) % 45
            if far < DIAL_R - 2 and (deg < 3.5 or deg > 41.5):
                return "S1"
            return "L3" if lean < -0.95 else "S4" if lean < -0.1 else "S3" if lean < 0.8 else "S2"
        if far > DIAL_R - 5.7:
            return "S1"
        along, across = dx * ux + dy * uy, dy * ux - dx * uy
        near = max(-8.6, min(8.6, along))
        gx, gy = dx - near * ux, dy - near * uy
        grip = math.hypot(gx, gy)
        if far < 2.4:
            return "L3" if dx + dy < -0.9 else "S4" if dx + dy < 1.6 else "S2"
        if grip < 4.9:
            if grip > 3.8:
                return "B0"
            if math.hypot(along - 8.6, across) < 2:
                return "F4" if gx + gy < -1 and math.hypot(along - 8.6, across) < 1.2 else "F3"
            return "B2" if grip > 2.3 and gx + gy < -1.6 else "B1"
        if grip < 6.2 and gx + gy > 2:
            return "E1"
        return "E2" if far > 10.5 and lean > 0.3 else "L3"

    art.disc(DIAL_X, DIAL_Y, DIAL_R, tone)


def lamp(art, level):
    cx, cy = LAMP
    face, glow, shade, mark = (("G3", "F3", "G2", "W2"), ("F3", "F4", "G3", "W2"), ("F4", "F4", "F3", "G2"))[level]

    def tone(dx, dy, far):
        if far > 5.1:
            return "B0"
        return glow if far > 3.4 and dx + dy < -3.4 else shade if far > 3.4 and dx + dy > 3.4 else face

    art.disc(cx, cy, 6.2, tone)
    art.stamp(MARK, {"#": mark}, math.floor(cx) - 2, math.floor(cy) - 3)
    if level == 2:
        for dx, dy in ((0, -8), (0, 8), (-7, 0), (7, 0), (-6, -6), (6, -6), (-6, 6), (6, 6)):
            art.put(math.floor(cx) + dx, math.floor(cy) + dy, "F4")


def coin(art, cx, cy, wide, tall):
    if wide >= 7.5 and tall >= 7.5:
        art.stamp(COIN, COIN_KEY, cx - 7, cy - 7)
        return
    part = Art(art.w, art.h)

    def tone(x, y):
        dx, dy = (x - cx) / (wide + 0.1), (y - cy) / (tall + 0.1)
        if dx * dx + dy * dy >= 1:
            return None
        if wide < 2:
            return COIN_KEY["a"] if y < cy else COIN_KEY["b"]
        if x - cx > wide - 2.6:
            return COIN_KEY["c"]
        return COIN_KEY["H"] if dx + dy < -0.8 else COIN_KEY["b"] if dx + dy > 0.5 else COIN_KEY["a"]

    part.area(cx - 8, cy - 8, cx + 9, cy + 9, tone)
    part.rim(COIN_KEY["o"])
    if wide >= 3:
        stem, bowl = (-2, 2) if wide >= 6 else (-1, 1)
        part.area(cx + stem, cy - 3, cx + stem + 1, cy + 4, COIN_KEY["o"])
        for y in (cy - 3, cy):
            part.area(cx + stem, y, cx + bowl, y + 1, COIN_KEY["o"])
        part.area(cx + bowl, cy - 2, cx + bowl + 1, cy, COIN_KEY["o"])
    art.over(part)


def ticket(art, cx, cy, wide):
    part = Art(art.w, art.h)
    last, tall = len(TICKET[0]) - 1, len(TICKET)
    left, top = cx - wide // 2, cy - tall // 2
    if wide == 1:
        part.area(cx, top + 2, cx + 1, top + tall - 2, TICKET_KEY["b"])
    else:
        for i in range(wide):
            column = round(i * last / (wide - 1))
            part.stamp([row[column] for row in TICKET], TICKET_KEY, left + i, top)
    art.over(part.halo("F4") if wide > 3 else part)


def stirred(s):
    if s <= 0 or s >= 1:
        return [(x, y, kind, math.radians(turn)) for x, y, kind, turn, lift in PILE]
    swell = math.sin(math.pi * s) ** 0.7
    sway = 0.3 * math.sin(4 * math.pi * s) * swell
    found = []
    for i, (x, y, kind, turn, lift) in enumerate(PILE):
        a, b, c = h2(i, 1, 7), h2(i, 2, 7), h2(i, 3, 7)
        px = x * math.cos(sway) - y * math.sin(sway)
        py = x * math.sin(sway) + y * math.cos(sway)
        py -= lift * abs(math.sin(math.pi * ((2 + int(a * 2)) * s + b))) * swell
        px += lift * 0.45 * math.sin(2 * math.pi * (s * (1 + a) + c)) * swell
        far = math.hypot(px, py)
        if far > REACH:
            px, py = px * REACH / far, py * REACH / far
        ease = s * s * (3 - 2 * s)
        whirl = 2 * math.pi * (1 if c > 0.5 else -1) * (2 if lift > 10 else 1 if lift > 5 else 0) * ease
        found.append((px, py, kind, math.radians(turn) + whirl + 0.8 * math.sin(2 * math.pi * (2 * s + c)) * swell))
    return found


class Machine:
    def __init__(self):
        self.back = orb()
        self.front = chassis()

    def pose(self, stir=0.0, turn=0.0, lit=0, toss=None, drop=None, spark=0, jolt=(0, 0)):
        art = self.back.copy()
        for x, y, kind, spin in stirred(stir):
            ball(art, ORB_X + x, ORB_Y + y, BALL, spin, SHELLS[kind])
        art.over(self.front)
        dial(art, turn)
        lamp(art, lit)
        if drop:
            left, top, right, bottom = TRAY
            ball(art, drop[0], drop[1], BALL, drop[2], SHELLS["blank"], lambda x, y: left <= x < right and top <= y < bottom)
        if toss:
            paint, *spot = toss
            paint(art, *spot)
        if spark:
            glint(art, 111, 50, spark + 1, "L3")
            glint(art, 46, 96, spark, "L3")
        if jolt == (0, 0):
            return art
        return Art(W, H).over(art, *jolt)


def machine_plays():
    machine = Machine()
    idle = [(machine.pose(), 720), (machine.pose(lit=1, spark=1), 110), (machine.pose(lit=1, spark=2), 150), (machine.pose(lit=1, spark=1), 110)]
    coins = [(machine.pose(toss=(coin, *spot)), 60) for spot in COIN_PATH]
    tickets = [(machine.pose(toss=(ticket, *spot)), 60) for spot in TICKET_PATH]
    work = [(machine.pose(lit=2), 70)]
    turns, rest = len(JOLTS), 4
    for k in range(turns + rest):
        stir = k / (turns + rest - 1)
        turn = min(k + 1, turns) * 2 * math.pi / turns
        work.append((machine.pose(stir=stir, turn=turn % (2 * math.pi), lit=1, jolt=JOLTS[k] if k < turns else (0, 0)), 80))
    drop = [(machine.pose(lit=1, drop=spot), 60) for spot in DROP_PATH]
    return {"machine_idle": idle, "machine_work": coins + work, "machine_ticket": tickets + work, "machine_drop": drop}


def half(art, cx, cy, r, turn, side, tones, trim=None):
    spark, *ramp, line = tones
    ux, uy = math.sin(turn), -math.cos(turn)
    for y in range(math.floor(cy - r), math.ceil(cy + r)):
        for x in range(math.floor(cx - r), math.ceil(cx + r)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            far = math.hypot(dx, dy)
            up = (dx * ux + dy * uy) * side
            if far >= r or up < 0:
                continue
            glow = math.hypot(dx + r * 0.3, dy + r * 0.3)
            step = 0 if glow < r * 0.56 else 1 if glow < r * 0.98 else 2
            found = trim and far < r - 1.1 and trim(dy * ux - dx * uy, up * side)
            if isinstance(found, str):
                tone = found
            elif far >= r - 1.1 or up < 0.9:
                tone = line
            elif found:
                tone = found[step]
            else:
                tone = spark if side > 0 and math.hypot(dx + r * 0.38, dy + r * 0.42) < 1.6 else ramp[step]
            art.put(x, y, tone)


def plain(across, up):
    if abs(across) < 2 and abs(up) < 2.6:
        return "W1" if abs(across) > 1 or abs(up) > 1.6 else "W4"
    return None


def striped(across, up):
    if abs(across) + abs(up) < 3.7:
        return "B0" if abs(across) + abs(up) > 2.6 else "L3" if across + up < 0.5 else "C2"
    return ("L3", "L3", "C2") if 1.8 <= up < 3.7 else None


def zigzag(across, up):
    if abs(across) + abs(up) < 3.7:
        return "B0" if abs(across) + abs(up) > 2.6 else "L3" if across + up < 0.5 else "Q2"
    wave = abs((across + 30) % 6 - 3)
    return ("Q2", "Q2", "Q1") if 2.9 + wave <= up < 4.9 + wave else None


def royal(across, up):
    if math.hypot(across, up) < 3:
        return "OUT" if math.hypot(across, up) > 2 else "R3" if across - up < -0.4 else "R2"
    if 0.9 <= up < 3:
        return ("F4", "F3", "G3")
    lit = star_face(across, 6.3 - up, 3.5, 1.6)
    if lit is None:
        return None
    return "F4" if lit > 0 else "F3"


TRIMS = {"common": plain, "rare": striped, "epic": zigzag, "legendary": royal}


def pod_part(art, grade, cx, cy, turn, side, trimmed=True):
    look, zoom = HEROES[grade], POD_R / HERO_R
    trim = TRIMS[grade]
    if side > 0 and grade == "legendary":
        knob = Art(art.w, art.h)
        knob.disc(cx + math.sin(turn) * (POD_R + 2), cy - math.cos(turn) * (POD_R + 2), 5, lambda dx, dy, far: "F4" if dx + dy < -2 else "F3" if dx + dy < 3 else "G3")
        art.over(knob.rim("W2"))
    half(art, cx, cy, POD_R, turn, side, look["lid" if side > 0 else "base"], (lambda across, up: trim(across / zoom, up / zoom)) if trimmed else None)


def mouth(art, cx, cy, core, edge):
    for y in range(math.floor(cy - POD_LIP), math.ceil(cy + POD_LIP)):
        for x in range(math.floor(cx - POD_R), math.ceil(cx + POD_R)):
            far = math.hypot((x + 0.5 - cx) / POD_R, (y + 0.5 - cy) / POD_LIP)
            if far < 1:
                art.put(x, y, "S2" if far > 0.93 else "L3" if far > 0.8 else "S1" if far > 0.7 else edge if far > 0.4 else core)


def pod_stills(grade):
    core, edge = HEROES[grade]["glow"]
    whole, base, lid = Art(POD, POD), Art(POD, POD), Art(POD, POD)
    pod_part(whole, grade, POD / 2, POD_Y, 0.0, -1)
    pod_part(whole, grade, POD / 2, POD_Y, 0.0, 1)
    pod_part(base, grade, POD / 2, POD_Y, 0.0, -1, False)
    mouth(base, POD / 2, POD_Y, core, edge)
    pod_part(lid, grade, POD / 2 + 7, POD_Y - 13, 0.42, 1)
    return {"pod_%s" % grade: whole, "pod_%s_base" % grade: base, "pod_%s_lid" % grade: lid}


def medal(tones):
    line, dark, mid, light, spark = tones
    art = Art(MEDAL, MEDAL)

    def face(dx, dy, far):
        lean = (dx + dy) / MEDAL_R
        if far > MEDAL_R - 1.2:
            return line
        if far > MEDAL_R - 4:
            return spark if lean < -0.8 else light if lean < 0.3 else dark
        if far > MEDAL_R - 5.2:
            return dark if lean < 0.3 else light
        return light if far < MEDAL_R * 0.52 else mid

    art.disc(MEDAL / 2, MEDAL / 2, MEDAL_R, face)
    return art


def gleam(turn, long, short):
    art, c = Art(GLEAM, GLEAM), GLEAM / 2
    for y in range(GLEAM):
        for x in range(GLEAM):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            far, spin = math.hypot(dx, dy), (math.atan2(dy, dx) - turn) % (2 * math.pi)
            k = round(spin / QUARTER) % 8
            bend = (spin - k * QUARTER + math.pi) % (2 * math.pi) - math.pi
            along, across, reach = far * math.cos(bend), abs(far * math.sin(bend)), long if k % 2 else short
            if MEDAL_R - 2 <= along < reach:
                room = 2.6 * (1 - (along - MEDAL_R + 2) / (reach - MEDAL_R + 2))
                if across <= room + 0.4:
                    art.put(x, y, "L3" if across <= room * 0.55 + 0.4 else "C2")
    return art


def nova():
    art, c = Art(GLEAM, GLEAM), GLEAM / 2
    for y in range(GLEAM):
        for x in range(GLEAM):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            far, angle = math.hypot(dx, dy), math.atan2(dy, dx)
            k = round(angle / QUARTER)
            bend, reach = angle - k * QUARTER, 32 if k % 2 else 47
            along, across = far * math.cos(bend), abs(far * math.sin(bend))
            room = 7 * (1 - along / reach) ** 1.6 if along < reach else -1
            if far < 9 or across <= room:
                art.put(x, y, "L3" if far < 7 or across <= room - 1.3 else "F4")
    return art


def token(wide, tones):
    line, dark, light, spark = tones
    art, c = Art(TOKEN, TOKEN), TOKEN / 2
    if wide < 0.3:
        art.area(TOKEN // 2 - 1, 2, TOKEN // 2 + 1, TOKEN - 2, light)
        return art.rim(line).over(Art(TOKEN, TOKEN, [light if TOKEN // 2 - 1 <= n % TOKEN < TOKEN // 2 + 1 and 3 <= n // TOKEN < TOKEN - 3 else None for n in range(TOKEN * TOKEN)]))
    for y in range(TOKEN):
        for x in range(TOKEN):
            dx, dy = (x + 0.5 - c) / wide, y + 0.5 - c
            lit = star_face(dx, dy, 6.4, 3.1)
            if lit is not None:
                art.put(x, y, spark if lit > 0.5 else light if lit > -0.3 else dark)
    return art.rim(line)


def token_plays(name, tones):
    return {"token_%s_idle" % name: [(token(wide, tones), 80) for wide in (1, 0.62, 0.22, 0.62)]}


def ring(art, r, thick, tone, dashes=0, fill=0.5, mid=0.0):
    c = LARGE / 2
    for y in range(LARGE):
        for x in range(LARGE):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            if r - thick <= math.hypot(dx, dy) < r:
                arc = 2 * math.pi / dashes if dashes else 0
                if not dashes or ((math.atan2(dy, dx) - mid + arc * fill / 2) % arc) / arc <= fill:
                    art.put(x, y, tone)


def rays(art, count, start, reach, wide, tone, core=None, turn=0.0):
    c, step = LARGE / 2, 2 * math.pi / count
    for y in range(LARGE):
        for x in range(LARGE):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            far = math.hypot(dx, dy)
            bend = ((math.atan2(dy, dx) - turn + step / 2) % step) - step / 2
            along, across = far * math.cos(bend), abs(far * math.sin(bend))
            if start <= along < reach:
                gone = (along - start) / (reach - start)
                room = wide / 2 * (1 - gone if start < 8 else min(gone / 0.3, (1 - gone) / 0.7))
                if across <= room + 0.45:
                    art.put(x, y, core if core and across <= room / 2 - 0.3 else tone)


def specks(art, count, r, size, tone, turn=0.0):
    c = LARGE / 2
    for k in range(count):
        angle = turn + k * 2 * math.pi / count
        glint(art, math.floor(c + r * math.cos(angle)), math.floor(c + r * math.sin(angle)), size, tone)


def blot(art, r, core, edge):
    c = LARGE / 2
    for y in range(LARGE):
        for x in range(LARGE):
            far = math.hypot(x + 0.5 - c, y + 0.5 - c)
            if far < r:
                art.put(x, y, edge if far >= r - 1.4 else core)


BURSTS = {
    "common": (
        ((rays, 4, 0, 10, 5, "P3"), (blot, 6, "E3", "P3")),
        ((ring, 12, 4, "P3"), (ring, 11, 3, "E3"), (specks, 8, 16, 1, "P3", EIGHTH)),
        ((ring, 17, 2, "P3", 8, 0.6), (specks, 8, 21, 2, "E3", EIGHTH)),
        ((specks, 8, 21, 1, "P2", 0.0), (specks, 8, 25, 1, "P3", EIGHTH)),
    ),
    "rare": (
        ((rays, 4, 0, 13, 8, "A3", "L3"), (blot, 5, "L3", "C2")),
        ((rays, 4, 0, 12, 7, "A2", "A3", QUARTER), (rays, 4, 0, 25, 10, "A3", "L3"), (blot, 6, "L3", "C2")),
        ((ring, 16, 3, "A3", 4, 0.5, QUARTER), (rays, 4, 0, 32, 8, "A3", "L3"), (specks, 4, 21, 2, "L3", QUARTER), (blot, 4, "L3", "C2")),
        ((ring, 23, 2, "A2", 4, 0.36, QUARTER), (rays, 4, 17, 32, 5, "A3", "C2"), (specks, 4, 27, 3, "L3", QUARTER), (specks, 8, 13, 1, "C2", EIGHTH)),
        ((rays, 4, 26, 32, 3, "A2"), (specks, 4, 30, 1, "C2", QUARTER), (specks, 8, 21, 1, "A3", EIGHTH)),
    ),
    "epic": (
        ((rays, 8, 0, 12, 6, "U2", "Q2"), (blot, 6, "L3", "Q2")),
        ((rays, 4, 0, 18, 8, "U2", "Q2", QUARTER), (rays, 4, 0, 27, 10, "Q2", "L3"), (blot, 7, "L3", "Q2")),
        ((ring, 18, 3, "U2", 8, 0.5, EIGHTH), (rays, 4, 0, 26, 7, "U2", "Q2", QUARTER), (rays, 4, 0, 32, 9, "Q2", "L3"), (specks, 8, 27, 2, "L3", EIGHTH),
         (blot, 4, "L3", "Q2")),
        ((ring, 25, 2, "U2", 8, 0.4, EIGHTH), (rays, 4, 16, 30, 5, "U2", None, QUARTER), (rays, 4, 18, 32, 6, "Q2", "L3"), (specks, 8, 29, 3, "L3", EIGHTH),
         (specks, 8, 12, 1, "Q2", 0.0)),
        ((rays, 8, 27, 32, 3, "U2"), (specks, 8, 30, 1, "Q2", EIGHTH), (specks, 4, 21, 2, "L3", QUARTER), (specks, 4, 14, 1, "U2", 0.0)),
    ),
    "legendary": (
        ((rays, 16, 0, 15, 5, "F3", "F4"), (blot, 9, "F4", "F3")),
        ((ring, 14, 5, "F2"), (rays, 8, 0, 21, 8, "F2", "F3", EIGHTH), (rays, 8, 0, 29, 10, "F3", "F4"), (blot, 8, "F4", "F3")),
        ((ring, 21, 4, "F2", 8, 0.55, EIGHTH), (rays, 8, 0, 28, 8, "F2", "F3", EIGHTH), (rays, 8, 0, 32, 10, "F3", "F4"), (specks, 8, 30, 3, "F4", EIGHTH), (blot, 5, "F4", "F3")),
        ((rays, 8, 15, 31, 6, "F2", None, EIGHTH), (rays, 8, 13, 32, 8, "F3", "F4"), (specks, 4, 23, 4, "F4", QUARTER), (specks, 4, 12, 2, "F4", 0.0),
         (specks, 8, 30, 2, "F4", EIGHTH)),
        ((rays, 8, 26, 32, 4, "F3"), (rays, 8, 25, 31, 3, "F2", None, EIGHTH), (specks, 4, 26, 3, "F4", QUARTER), (specks, 4, 19, 2, "F3", 0.0),
         (specks, 8, 13, 1, "F4", EIGHTH)),
    ),
}
BURST_SPANS = {"common": 70, "rare": 75, "epic": 80, "legendary": 90}


def burst_plays(grade):
    frames = []
    for steps in BURSTS[grade]:
        art = Art(LARGE, LARGE)
        for paint, *how in steps:
            paint(art, *how)
        frames.append((art, BURST_SPANS[grade]))
    return {"burst_%s" % grade: frames + [("blank_64", 30)]}


def stills():
    pictures = {}
    for grade in GRADES:
        pictures.update(pod_stills(grade))
    for name, tones in MEDALS.items():
        pictures["medal_%s" % name] = medal(tones)
    pictures["nova"] = nova()
    pictures["blob"] = Art(LARGE, LARGE)
    blot(pictures["blob"], 30, "L3", "F4")
    for size in (1, 2):
        pictures["spark_%d" % size] = Art(7, 7)
        glint(pictures["spark_%d" % size], 3, 3, size + 1, "L3")
    return pictures


def build():
    pictures = {"blank_64": Image.new("RGBA", (LARGE, LARGE), (0, 0, 0, 0))}
    pictures.update({name: art.image() for name, art in stills().items()})
    known = {img.tobytes() + bytes(img.size): name for name, img in pictures.items()}
    plays = dict(machine_plays())
    for grade in GRADES:
        plays.update(burst_plays(grade))
    plays["gleam_idle"] = [(gleam(n * QUARTER / 4, *reach), 90) for n, reach in enumerate(((46, 36), (42, 39), (38, 43), (43, 38)))]
    for name, tones in TOKENS.items():
        plays.update(token_plays(name, tones))
    animations = {}
    for play, frames in plays.items():
        animations[play] = []
        for n, (art, span) in enumerate(frames):
            if isinstance(art, str):
                animations[play].append([art, span])
                continue
            img = art.image()
            name = known.setdefault(img.tobytes() + bytes(img.size), "%s_%d" % (play, n))
            pictures.setdefault(name, img)
            animations[play].append([name, span])
    OUT.mkdir(parents=True, exist_ok=True)
    for path in OUT.glob("*.png"):
        path.unlink()
    for name, img in pictures.items():
        img.save(OUT / (name + ".png"))
    return pictures, animations


def export(pack, dump, folder):
    pictures, animations = build()
    size = pack(NAME, pictures)
    packed = json.loads((folder / (NAME + ".json")).read_text(encoding="utf-8"))
    dump(NAME, {"frames": packed["frames"], "animations": animations, "meta": packed["meta"]})
    return size


def sizes(name):
    kinds = {"machine": (W, H), "pod": (POD, POD), "medal": (MEDAL, MEDAL), "gleam": (GLEAM, GLEAM), "nova": (GLEAM, GLEAM), "token": (TOKEN, TOKEN), "spark": (7, 7)}
    return kinds.get(name.split("_")[0], (LARGE, LARGE))


def check(folder):
    data = json.loads((folder / (NAME + ".json")).read_text(encoding="utf-8"))
    sheet = Image.open(folder / (NAME + ".png")).convert("RGBA")
    frames, animations = data["frames"], data["animations"]
    cut = {name: sheet.crop((f["frame"]["x"], f["frame"]["y"], f["frame"]["x"] + f["frame"]["w"], f["frame"]["y"] + f["frame"]["h"])) for name, f in frames.items()}
    inks = set(PALETTE.values())
    wanted = ["machine_idle", "machine_work", "machine_ticket", "machine_drop", "gleam_idle"] + ["burst_%s" % g for g in GRADES] + ["token_%s_idle" % name for name in TOKENS]
    span = {play: sum(ms for _, ms in steps) for play, steps in animations.items()}
    count = {play: len(steps) for play, steps in animations.items()}
    used = {name for steps in animations.values() for name, _ in steps} | set(stills())
    rests = {name for name, _ in animations.get("machine_idle", []) + animations.get("machine_drop", [])}
    floor = {name: cut[name].getchannel("A").getbbox() for name in cut if name.startswith("machine")}
    feet = {name: cut[name].crop((0, 226, W, H)).tobytes() for name in rests if name in cut}
    drops = [cut[name].crop(TRAY).tobytes() != cut[animations["machine_idle"][0][0]].crop(TRAY).tobytes() for name, _ in animations.get("machine_drop", []) if name in cut]
    limits = {"machine_idle": (2, 4, 0, 9999), "machine_work": (2, 99, 1500, 2000), "machine_ticket": (2, 99, 1500, 2000), "machine_drop": (2, 99, 400, 600)}
    limits.update({"gleam_idle": (4, 4, 0, 9999), **{"token_%s_idle" % name: (3, 4, 0, 9999) for name in TOKENS}})
    limits.update({"burst_%s" % g: (4, 6, 0, 9999) for g in GRADES})
    tests = [
        ("animations are the ones the show plays", sorted(set(wanted) ^ set(animations))),
        ("every animation step points at a frame and lasts a whole number of ms", sorted(
            "%s %s" % (play, step) for play, steps in animations.items() for step in steps
            if len(step) != 2 or step[0] not in frames or not isinstance(step[1], int) or step[1] <= 0)),
        ("every frame is a still or used by an animation", sorted(set(frames) ^ used)),
        ("frames have their sizes", sorted(name for name, img in cut.items() if img.size != sizes(name))),
        ("alpha is 0 or 255 and every color is in the palette", sorted(
            name for name, img in cut.items() if any(a not in (0, 255) or (a and (r, g, b) not in inks) for _, (r, g, b, a) in img.getcolors(1 << 16)))),
        ("no two frames are the same picture", sorted(
            name for name, img in cut.items() if sum(img.tobytes() == other.tobytes() and img.size == other.size for other in cut.values()) > 1)),
        ("frame counts and lengths are in range", sorted(
            "%s %d frames %d ms" % (play, count[play], span[play]) for play, (few, many, short, long) in limits.items()
            if play in animations and not (few <= len({name for name, _ in animations[play]}) and count[play] <= many and short <= span[play] <= long))),
        ("the machine keeps its feet in place outside the rattle", sorted(name for name in feet if feet[name] != feet[animations["machine_idle"][0][0]])),
        ("the machine never leaves its frame", sorted(name for name, box in floor.items() if not box or box[0] < 1 or box[1] < 1 or box[2] > W - 1 or box[3] > H - 1)),
        ("the capsule shows in every drop frame", [n for n, seen in enumerate(drops) if not seen]),
        ("the dropped capsule, the coin and the ticket never jump", [
            "%s step %d" % (kind, n) for kind, path, far in (("drop", DROP_PATH, BALL * 2), ("coin", COIN_PATH, len(COIN)), ("ticket", TICKET_PATH, len(TICKET)))
            for n in range(1, len(path)) if math.hypot(path[n][0] - path[n - 1][0], path[n][1] - path[n - 1][1]) > far]),
        ("the coin and the ticket take the same time", sorted({"machine_work", "machine_ticket"} if span.get("machine_work") != span.get("machine_ticket") else ())),
        ("bursts end on a blank frame", sorted(
            play for play, steps in animations.items() if play.startswith("burst") if cut[steps[-1][0]].getchannel("A").getbbox())),
        ("sheet matches the pictures in out", sorted(
            name for name in set(cut) | {p.stem for p in OUT.glob("*.png")}
            if name not in cut or not (OUT / (name + ".png")).exists() or Image.open(OUT / (name + ".png")).convert("RGBA").tobytes() != cut[name].tobytes())),
    ]
    failed = 0
    for title, wrong in tests:
        print("%s  %s%s" % ("ok  " if not wrong else "FAIL", title, "" if not wrong else ": " + ", ".join(str(w) for w in wrong[:8])))
        failed += bool(wrong)
    return failed


def lit(img, zoom=ZOOM):
    back = Image.new("RGBA", img.size, BACKDROP + (255,))
    back.alpha_composite(img)
    return back.resize((img.width * zoom, img.height * zoom), Image.NEAREST).convert("RGB")


def over(back, front):
    made = back.copy()
    made.alpha_composite(front)
    return made


def strip(rows, gap=6):
    wide = max(sum(img.width + gap for img in row) for row in rows) + gap
    tall = sum(max(img.height for img in row) + gap for row in rows) + gap
    sheet = Image.new("RGB", (wide, tall), BACKDROP)
    y = gap
    for row in rows:
        x = gap
        for img in row:
            sheet.paste(img, (x, y))
            x += img.width + gap
        y += max(img.height for img in row) + gap
    return sheet


def film(path, steps):
    frames = [img.convert("P", palette=Image.ADAPTIVE, colors=128, dither=Image.NONE) for img, _ in steps]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=[ms for _, ms in steps], loop=0, disposal=1)


def preview(pictures, animations):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for path in PREVIEW.glob(NAME + "*"):
        path.unlink()
    names = [name for name in pictures if name.startswith("machine")]
    strip([[lit(pictures[name]) for name in names[i:i + 8]] for i in range(0, len(names), 8)]).save(PREVIEW / (NAME + "_machine_3x.png"), optimize=True)
    rows = [[lit(pictures["pod_%s%s" % (grade, part)]) for part in ("", "_base", "_lid")] + [lit(over(pictures["pod_%s_lid" % grade], pictures["pod_%s_base" % grade]))] for grade in GRADES]
    rows += [[lit(pictures["medal_%s" % name]) for name in MEDALS], [lit(pictures[name]) for name, _ in animations["gleam_idle"]] + [lit(pictures["nova"])]]
    rows += [[lit(pictures[name]) for kind in TOKENS for name, _ in animations["token_%s_idle" % kind]] + [lit(pictures[name]) for name in ("spark_1", "spark_2", "blob")]]
    rows += [[lit(pictures[name]) for name, _ in animations["burst_%s" % grade]] for grade in GRADES]
    strip(rows).save(PREVIEW / (NAME + "_parts_3x.png"), optimize=True)
    for play in ("machine_idle",):
        film(PREVIEW / ("%s_%s.gif" % (NAME, play)), [(lit(pictures[name]), ms) for name, ms in animations[play]])
    steps = animations["machine_idle"] * 2 + animations["machine_work"] + animations["machine_drop"]
    film(PREVIEW / (NAME + "_machine_draw.gif"), [(lit(pictures[name]), ms) for name, ms in steps[:-1]] + [(lit(pictures[steps[-1][0]]), 1200)])


def main():
    import export as bundle
    size = export(bundle.pack, bundle.dump, bundle.CLIENT)
    print(NAME, size)
    pictures = {path.stem: Image.open(path).convert("RGBA") for path in sorted(OUT.glob("*.png"))}
    animations = json.loads((bundle.CLIENT / (NAME + ".json")).read_text(encoding="utf-8"))["animations"]
    preview(pictures, animations)
    return check(bundle.CLIENT)


if __name__ == "__main__":
    sys.exit(main())
