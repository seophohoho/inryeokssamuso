from character import TILT
from modern import (BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GOLD, GRAY, KHAKI, LIGHT, NAVY, ORANGE, PINK, RED,
                    STONE, WHITE, WINE, ZIP, band, belt, crease, fly, fold, hue, outer, ribbed)

COBALT, VIOLET, LEAF = ("cobalt", 0), ("violet", 0), ("leaf", 0)
OAT, BUTTER, INK = ("oat", 0), ("butter", 0), ("ink", 0)


def print_height(s):
    return s.z - TILT * abs(s.y)


def racing(s):
    if s.arm:
        if s.along > 0.8:
            return BLACK
        if 0.24 < s.along < 0.44:
            return WHITE if s.along < 0.36 else BUTTER
        return COBALT if abs(s.fore) > 1 else BLACK
    if s.part == "roll" or s.z < 14.8:
        return BLACK
    if s.line():
        return ZIP
    if s.front and -4.8 < s.x < -2 and s.band(23.4, 25.4):
        return BUTTER
    yoke = s.z - abs(s.x) * 0.46
    if yoke > 20:
        return COBALT
    if yoke > 18:
        return WHITE
    return BUTTER if yoke > 17 else BLACK


def rugby(s):
    if not s.arm:
        if s.collar(2.2) or s.notch(23, 0.62):
            return WHITE
        if s.line() and s.z > 20:
            return NAVY
        if -4.5 < s.x < -2.5 and s.front and s.band(20.4, 23):
            return GOLD
    return ribbed(s, LEAF) or (CREAM if (s.z - 16.5) % 7 < 3.2 else LEAF)


def chore(s):
    if s.arm:
        return BROWN if s.along > 0.8 else RED
    x = abs(s.x)
    if s.collar(1.3) or (s.notch(22.5, 0.75) and x > 1.5):
        return BROWN
    if s.front:
        if x < 1.9:
            return WHITE
        if x < 3.1:
            return GOLD if s.x > 0 and s.z % 3.4 < 1 else WINE
        if 3.2 < x < 5.6 and (s.band(13, 16.5) or s.x > 0 and s.band(19, 22)):
            return hue(WINE, -1) if s.band(15.5, 16.5) or s.z > 21 else WINE
    return WINE if not s.front and s.band(21, 22) else RED


def jersey(s):
    if s.arm:
        return WHITE
    if s.collar(1.1) or s.notch(23.6, 0.6):
        return WHITE
    if s.collar(2.1) or s.notch(21.4, 0.62) or abs(s.x) > 4.9 or s.band(13, 14.2):
        return BUTTER
    x = -s.x if s.front else s.x
    z = print_height(s)
    if abs(x) < 3 and 14 < z < 20 and (z > 19 or abs(x - (z - 16) * 0.7) < 1):
        return WHITE
    return VIOLET


def nordic(s):
    edge = ribbed(s, WINE)
    if edge or s.collar(2):
        return edge or CREAM
    z = s.z - (0 if s.arm else abs(s.x) * 0.4)
    if 16.2 < z < 22.8:
        diamond = abs((s.x + 2) % 4 - 2) + abs(z - 19.5)
        return NAVY if diamond < 1.5 else CREAM if 17.4 < z < 21.6 else WINE
    return RED


def sling(s):
    if s.arm:
        return BLACK if s.along > 0.78 else CHARCOAL
    if s.part == "hood":
        return CHARCOAL
    if s.part == "bag":
        if s.band(18.6 + s.x * 0.28, 19.6 + s.x * 0.28):
            return ORANGE if s.x < -2 else ZIP
        return BLACK
    if abs(s.x - (s.z - 20) * 0.8) < 1.15:
        return ORANGE if s.front and s.band(22, 23.5) else BLACK
    return STONE if s.z < 13.4 else GRAY


def daisy(u, v, ground, petals):
    x, y = abs((u + 2.5) % 5 - 2.5), abs((v + 2.5) % 5 - 2.5)
    if x < 0.6 and y < 0.6:
        return BUTTER
    return petals if min(x, y) < 0.6 and max(x, y) < 1.55 else ground


def camp(s):
    if not s.arm:
        if s.collar(1.5) or s.notch(23, 0.74):
            return NAVY
        if s.line():
            return CREAM if s.z % 3 < 1 else NAVY
    return daisy(s.x + 2.5, print_height(s) - 1.5, BLUE, WHITE)


def gilet(s):
    if s.arm or s.part == "hood":
        return hue(BUTTER, -1) if s.arm and s.along > 0.8 else BUTTER
    if s.line():
        return ZIP
    if s.front and -4.6 < s.x < -1.4 and s.band(20.5, 22.5):
        return CREAM
    return hue(NAVY, -1 if s.z % 3.5 < 1 else 1)


def baseball(s):
    if s.arm:
        return BLACK if s.along > 0.5 else RED if s.along > 0.39 else WHITE
    if s.notch(23.2, 0.5) or s.collar(0.8):
        return BLACK
    if s.notch(21.5, 0.65) or s.collar(1.6) or s.line():
        return WINE
    if s.front and -4.8 < s.x < -1.6 and s.band(18.4, 22.4):
        return RED if s.x > -3 or not s.band(19.6, 21.2) else WHITE
    return LIGHT if fold(s, 2.9, 0.5) else WHITE


def duffle(s):
    if s.part in ("roll", "scarf") or not s.arm and s.z > 24 + abs(s.x) * 0.28:
        return WINE if s.z % 4.6 < 1.1 else RED
    if s.arm:
        return BROWN if 0.7 < s.along < 0.84 else CAMEL
    if s.front and abs(s.x) < 3 and s.band(13.4, 23) and (s.z - 14.5) % 3.5 < 1.25:
        return CREAM if abs(s.x) < 1.5 else BROWN
    return hue(CAMEL, -1) if s.line() or s.band(10.5, 11.6) else CAMEL


def moto(s):
    if outer(s, 0.8):
        return COBALT
    if s.leg and s.fore > 0 and 0.35 <= s.along <= 0.6:
        return STONE if s.along in (0.35, 0.6) else CHARCOAL
    return belt(s, "coal") or BLACK


def turnup(color, cuff, start):
    def paint(s):
        if s.leg and s.along >= start:
            return hue(cuff, -1 if s.along == start else 0)
        return belt(s, "leather") or hue(color, -1 if outer(s, 0.55) or fly(s) else 1 if crease(s) else 0)
    return paint


def carpenter(s):
    if outer(s, 1.7) and 0.28 < s.along < 0.63:
        return CAMEL if s.along < 0.36 else BLUE
    if s.leg and s.fore > 0 and abs(s.out) < 2 and 0.3 <= s.along <= 0.7:
        return hue(NAVY, 1) if 0.35 < s.along < 0.65 else BLUE
    return belt(s, "bark") or NAVY


def courtside(s):
    if outer(s, 1) or s.leg and s.along >= 0.55:
        return WHITE if s.along >= 0.65 else BUTTER
    return band(s, VIOLET) or VIOLET


def barrel(s):
    if s.leg and s.along > 0.75:
        return hue(CREAM, -1 if s.along < 0.86 else 0)
    return belt(s, "leather") or hue(OAT, -1 if crease(s) or fly(s) else 0)


def buckle(s):
    if outer(s, 1.6) and 0.22 < s.along <= 0.55:
        return ORANGE if s.along < 0.32 else CHARCOAL
    if s.leg and (s.along > 0.8 or 0.35 <= s.along <= 0.42):
        return BLACK
    return band(s, STONE) or STONE


def summit(s):
    if s.leg and (s.fore > 0 and 0.38 < s.along < 0.65 or s.along > 0.8):
        return hue(KHAKI, -2)
    return belt(s, "coal") or (BUTTER if outer(s, 0.65) and s.along < 0.4 else KHAKI)


def windowpane(s):
    vertical = abs(s.out) < 0.6 if s.leg else fold(s, 3, 0.5)
    horizontal = s.z % 4.4 < 1
    return belt(s, "coal") or (GRAY if vertical and horizontal else STONE if vertical or horizontal else CHARCOAL)


def wrap(s):
    if s.arm:
        return WHITE if s.along > 0.83 else VIOLET
    if s.notch(21.2, 0.6) or s.collar(1.6) or s.z < 16.6:
        return WHITE
    if s.front and abs(s.x - (s.z - 20) * 0.85) < 0.85:
        return PINK
    return VIOLET


def sprint(s):
    if s.arm:
        return WHITE if abs(s.fore) < 1 else COBALT if s.along < 0.74 else NAVY
    if s.part == "roll" or s.z < 16.5:
        return NAVY
    if s.line():
        return ZIP
    line = s.z - abs(s.x) * 0.85
    return WHITE if 17.5 < line < 19.6 else LIGHT if line > 17.5 else NAVY


def cherry(s):
    if s.arm:
        return CREAM if s.along > 0.77 else RED
    if s.collar(1.3) or s.front and s.z > 22.8 + abs(abs(s.x) - 2) * 1.1:
        return WHITE
    if s.line():
        return BUTTER if s.z % 3 < 1.3 else WINE
    return WINE if s.z < 15.7 else RED


def cat(s):
    edge = ribbed(s, BUTTER, 13.2)
    if edge or s.collar(1.8):
        return edge or BROWN
    x = abs(s.x)
    if s.front and not s.arm and x < 3.8 and s.band(16.5, 21.1 + (2 if x > 2 else 0)):
        if 1 < x < 2 and s.band(18.5, 19.6):
            return WHITE
        return PINK if x < 1 and s.band(17, 18) else BLACK
    return BUTTER


def shearling(s):
    if s.arm:
        return CREAM if s.along > 0.74 else BROWN
    if s.notch(19.6, 0.48):
        return BLACK
    if s.notch(17.7, 0.72) or s.collar(2.5) or s.z < 15.7:
        return OAT
    return ZIP if s.line() else BROWN


def argyle(s):
    if s.arm or s.notch(23.5, 0.55) or s.collar(1.4):
        return WHITE
    if s.notch(22, 0.67) or s.z < 15.2:
        return LEAF
    x, z = (s.x + 3) % 6 - 3, (print_height(s) - 15) % 6 - 3
    if abs(x) + abs(z) < 2.7:
        return CREAM
    return BUTTER if abs(abs(x) - abs(z)) < 0.6 else LEAF


def bolero(s):
    if s.arm:
        return PINK if 0.7 < s.along < 0.84 else BLACK
    x, z = abs(s.x), print_height(s)
    if s.front and x < min(4.5, 3.5 + (23 - s.z) * 0.42):
        if x < 3 and 16 + x <= z < 22 and (z < 21 or x > 1):
            return PINK if z < 21 else hue(PINK, -2)
        return WHITE
    return BLACK


def anorak(s):
    if s.arm:
        return BLACK if s.along > 0.8 else WHITE if 0.24 <= s.along < 0.48 else ORANGE
    if s.part == "hood":
        return ORANGE
    if (s.line() and s.z > 20) or s.z < 14.2:
        return BLACK
    if s.band(19.5, 22.6):
        return WHITE
    if s.front and abs(s.x) < 3.6 and s.band(15, 18.8):
        return BLACK if s.z > 17.6 else hue(ORANGE, -1)
    return ORANGE


def bib(s):
    if s.arm:
        return BUTTER if s.along > 0.35 else WHITE
    if s.z >= 21:
        if 2.1 < abs(s.x) < 3.8:
            return GOLD if s.front and s.z < 22.6 else NAVY
        return BUTTER if s.z % 3.2 < 1.5 else WHITE
    if s.front and abs(s.x) < 2.6 and s.band(16, 20):
        return LIGHT if s.z > 19 else BLUE
    return NAVY


def bowtie(s):
    if s.part == "bow":
        return BLACK
    if s.arm:
        return BLACK if s.along > 0.39 else WHITE
    if s.front and s.band(18.6, 23.4) and abs(abs(s.x) - (23.4 - s.z) * 0.38) < 0.75:
        return BLACK
    return hue(WHITE, -1) if s.collar(1.7) or s.line() else WHITE


def tiers(s):
    step = (s.z - 5) % 3.8
    if step < 0.95:
        return hue(VIOLET, 1) if s.z < 6 else INK
    return hue(WHITE, -1 if fold(s, 4, 0.65) else 0)


def split(s):
    if outer(s, 0.85):
        return WHITE
    if outer(s, 1.8) or s.leg and s.along > 0.8 and s.out > 0:
        return COBALT
    return band(s, NAVY) or NAVY


def buttons(s):
    if s.line():
        return BUTTER if s.z % 3.1 < 1.3 else NAVY
    if s.band(8.4, 9.4):
        return LIGHT
    return belt(s, "leather") or hue(BLUE, -1 if 2 < abs(s.x) < 3 else 0)


def patch(s):
    if s.leg and s.along >= 0.48:
        return STONE
    if s.leg and s.side > 0 and s.fore > 0 and 0.15 < s.along <= 0.36 and abs(s.out) < 1.6:
        return BUTTER
    return belt(s, "coal") or hue(BLACK, 1 if outer(s, 0.9) else 0)


def tartan(s):
    if s.z < 8.8 or s.z > 16.6:
        return BLACK
    if fold(s, 2.3, 0.62):
        return CAMEL if s.band(10, 11) else WINE
    return BLACK if s.band(10, 11.2) or s.band(14, 15.2) else RED


def twinkle(s):
    if s.leg and s.fore > 0 and s.side > 0:
        if (abs(s.out) < 0.8 and 0.15 < s.along < 0.58) or (abs(s.out) < 2 and 0.3 <= s.along <= 0.4):
            return PINK
    if outer(s, 0.7):
        return WHITE
    return belt(s, "snow") or hue(LIGHT, -1 if fly(s) or s.leg and s.along > 0.84 else 0)


def trail(s):
    if s.z < 7.2 or s.z > 16.8:
        return BLACK
    if 2.6 < abs(s.x) < 5.6 and s.front and s.band(8.4, 13.6):
        return BLACK if s.z > 12.5 else hue(KHAKI, 1)
    return ORANGE if abs(s.x) < 0.6 and s.front else KHAKI


def wildflower(s):
    if s.z > 16.5 or print_height(s) < 5:
        return BLACK
    return daisy(s.turn * 6.4 - 0.5, print_height(s) - 1.5, BLACK, WHITE)
