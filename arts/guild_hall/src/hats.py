import math

import remix
import street
from character import FIGURES, MALE, lowered
from hair import between, bodies
from modern import BLACK, BLUE, BROWN, CAMEL, CHARCOAL, CREAM, GOLD, GRAY, KHAKI, LIGHT, NAVY, ORANGE, PINK, RED, WHITE, WINE, hue
from wear import Garment, sheet


def stack(rows, part="hat", thick=1.3, step=0.5):
    low, high = rows[0][0], rows[-1][0]
    out = []
    for k in range(math.ceil((high - low) / step) + 1):
        z = min(high, low + k * step)
        wide, deep, y, x = (between([(row[0], row[n]) for row in rows], z) for n in (1, 2, 3, 4))
        out.append(((x, y, z), (wide, deep, thick), part))
    return out


def rope(path, part, n=8):
    out = []
    for a, b in zip(path, path[1:]):
        for k in range(n + 1):
            x, y, z, r = (p + (q - p) * k / n for p, q in zip(a, b))
            out.append(((x, y, z), (r, r, r), part))
    return out


class Hat(Garment):
    def __init__(self, name, paint, *parts):
        super().__init__(name, paint)
        self.parts = [solid for part in parts for solid in part]

    def solids(self, frame, figure):
        return [(c, r, part, 0) for c, r, part in self.parts], lowered(frame), {}

    def look(self, spot):
        return self.paint(spot)


def seam(s, count, share, start=0.0):
    return (s.turn * count / math.tau + start + 8) % 1 < share


def cap(s):
    if s.part == "visor":
        return "red", 1 if s.z > 41 and s.y > 11.2 else 0
    if s.part == "button":
        return "linen", 0
    if s.z < 39.6:
        return None
    if s.front and abs(s.x) < 4.6 and s.z < 46.4:
        return "linen", 0
    return "red", -1 if seam(s, 6, 0.06, 0.5) else 0


def beanie(s):
    if s.part == "pom":
        return "linen", -1 if (s.px + int(s.z)) % 3 == 0 else 0
    if s.z < 38.8:
        return None
    if s.z < 42:
        return "mustard", -1 if s.px % 2 else 1
    return "mustard", -2 if 42 <= s.z < 42.8 else -1 if seam(s, 14, 0.4) else 0


def beret(s):
    if s.part == "stem":
        return "red", -1
    if s.z < 40.4:
        return None
    return "red", -2 if s.z < 41.8 else 0


def straw(s):
    if s.part == "brim":
        ring = math.hypot(s.x, s.y)
        return "mustard", 1 if ring > 12 else -1 if int(ring * 1.1) % 2 else 0
    if s.z < 43.4:
        return "red", 0
    return "mustard", -1 if int(s.z * 1.1) % 2 else 1


def ballcap(color, mark):
    def paint(s):
        if s.part == "visor":
            return hue(color, 1 if s.y > 11.4 else 0)
        if s.part == "button":
            return hue(color, 1)
        if s.z < 39.6:
            return None
        if s.front and abs(s.x) < 1.9 and s.band(42.2, 45.8) and not (s.x < 0.9 and s.band(43.4, 44.6)):
            return mark
        return hue(color, -1 if seam(s, 6, 0.06, 0.5) else 0)
    return paint


def camp(color, patch):
    def paint(s):
        if s.part == "visor":
            return hue(color, -1 if s.y < 10 else 0)
        if s.z < 39.6:
            return None
        if s.front and abs(s.x) < 3.2 and s.band(42, 45.2):
            return hue(patch, -1 if abs(s.x) > 2.2 or s.band(42, 42.8) else 0)
        return hue(color, -1 if s.z > 46.4 and s.z < 47.2 or seam(s, 5, 0.06, 0.6) else 0)
    return paint


def sunhat(color, stitch):
    def paint(s):
        if s.part == "brim":
            ring = math.hypot(s.x, s.y)
            return stitch if 11 < ring < 11.6 else color
        if s.z > 47.4 and math.hypot(s.x, s.y) > 7:
            return hue(color, 1)
        return hue(color, -1 if s.z < 43 else 0)
    return paint


def curly(color):
    return lambda s: hue(color, -1 if (s.px * 2 + int(s.z * 1.1) * 3) % 5 < 2 else 0)


def knitted(color, badge):
    def paint(s):
        if s.part == "band":
            return hue(WHITE, -1 if s.z < 46 else 0)
        if s.part == "cup":
            return hue(WHITE, -1) if abs(s.x) < 10.6 else WHITE if math.hypot(s.y, s.z - 38.6) > 1.4 else GRAY
        if s.z < 40.4:
            return None
        if badge and s.front and 2.4 < s.x < 4.6 and s.band(41.4, 43):
            return badge
        if s.z < 43.6:
            return hue(color, -1 if s.px % 2 else 0)
        return hue(color, -2 if s.z < 44.4 else 0)
    return paint


def balaclava(color):
    def paint(s):
        if s.z < 28.6 or s.y > 2 and abs(s.x) < 7.2 and 32.6 < s.z < 41.6:
            return None
        if s.y > 1 and abs(s.x) < 8.4 and 31.8 < s.z < 42.8 or s.z < 30:
            return hue(color, -1)
        return hue(color, -1 if int(s.turn * 5 + 20) % 2 and s.z < 46 else 0)
    return paint


def backcap(s):
    if s.part == "visor":
        return "green", 1 if s.y < -11 else 0
    if s.part == "button":
        return "white", 0
    if s.z < 39.6:
        return None
    if s.front and s.z > 41 and math.hypot(s.x, (s.z - 41) * 1.1) < 3.2:
        return ("coal", -1) if math.hypot(s.x, (s.z - 41) * 1.1) < 2.2 else ("white", 0)
    return "green", 0 if seam(s, 6, 0.06, 0.5) else 1


def snapback(s):
    if s.part == "visor":
        return "orange", 1 if s.y > 12 else 0
    if s.part == "button":
        return "orange", 0
    if s.z < 39.8:
        return None
    if s.front and abs(s.x) < 2.9 and s.band(42.2, 45.8):
        return ("orange", 0) if abs(s.x) < 1 or s.band(43.4, 44.6) else ("white", 0)
    return "coal", 0 if seam(s, 6, 0.06, 0.5) else 1


def bucket(s):
    if s.part == "brim":
        ring = math.hypot(s.x, s.y)
        return ("white", -1) if 11 < ring < 11.6 else ("sky", 0)
    if s.z > 47.4 and math.hypot(s.x, s.y) > 7:
        return "sky", 1
    return "sky", -1 if s.z < 43 else 0


def watch(s):
    if s.z < 40.4:
        return None
    if s.front and 2.4 < s.x < 4.6 and s.band(41.4, 43):
        return "orange", 0
    if s.z < 43.6:
        return "ash", -1 if s.px % 2 else 0
    return "ash", -2 if s.z < 44.4 else 0


def newsboy(s):
    if s.part == "visor":
        return "coal", 1
    if s.part == "button":
        return "coal", 1
    if s.z < 40.6:
        return None
    return "steel", -(seam(s, 8, 0.16)) - (s.z % 2.8 < 0.9)


def trapper(s):
    if s.part == "flap":
        return "white", -1 if (s.px + int(s.z) * 2) % 3 == 0 else 0
    if s.part == "fur":
        return ("white", -1 if (s.px + int(s.z) * 2) % 3 == 0 else 0) if s.y > -3 else ("leather", 0)
    if s.z < 39.6:
        return None
    return "leather", 0 if seam(s, 4, 0.08) else 1


def fedora(s):
    if s.part == "brim":
        return "camel", 1 if math.hypot(s.x, s.y) > 10.4 else 0
    if s.z < 44:
        return "bark", 0
    return "camel", -1 if abs(s.x) < 0.8 and s.z > 46 else 0


def helmet(s):
    if s.part == "shield":
        return ("navy", 2 if s.z > 43.2 else 1) if s.y > 2 else None
    if s.y > 1.6 and s.z < 40.8 or s.z < 33:
        return None
    if s.z < 34.2 or s.y > 0.2 and s.z < 41.8:
        return "coal", 1
    return ("red", 1) if abs(s.x) < 1.9 else ("white", 0)


def hardhat(s):
    if s.part == "brim":
        return "gold", 0 if math.hypot(s.x, s.y - 0.8) > 10.6 else -1
    if s.part == "ridge":
        return "gold", 1
    if s.z < 40.4:
        return None
    if s.front and abs(s.x) < 2 and s.band(42.2, 45.6):
        return ("green", 1) if abs(s.x) < 1 or s.band(43.3, 44.5) else ("white", 0)
    return "gold", 0


def graduate(s):
    if s.part == "tassel":
        return "gold", 1 if s.z < 43.4 else 0
    if s.part == "board":
        edge = abs(s.x) + abs(s.y)
        return None if edge > 13.6 else ("coal", 2 if edge > 12.2 else 1)
    return None if s.z < 39.8 else ("coal", 0)


def chef(s):
    if s.part == "band":
        return None if s.z < 39.8 else ("white", -1 if s.z > 43.4 else 0)
    return "white", -1 if seam(s, 9, 0.2) or s.z < 45 else 0


def santa(s):
    if s.part in ("fur", "pom"):
        return "white", -1 if (s.px + int(s.z) * 2) % 4 == 0 else 0
    return "red", 0


def crown(s):
    if s.part == "hat":
        return RED
    if s.part == "jewel":
        return WINE if abs(s.x) < 3 else street.COBALT
    if s.part == "tip":
        return street.BUTTER
    return hue(GOLD, -1 if s.band(41.7, 42.6) or s.band(45.2, 46) else 1)


def crown_points():
    points = []
    for i in range(6):
        x, y = math.sin(i * math.pi / 3), math.cos(i * math.pi / 3)
        points += stack(((44, 3.6, 3.6, 6.6 * y, 6.6 * x), (49, 0.7, 0.7, 9 * y, 9 * x)), "point", 0.7)
        points += [((x * 9, y * 9, 49.4), (1.1, 1.1, 1.1), "tip"),
                   ((x * 9.6, y * 9.6, 44), (1.5, 1.5, 1.8), "jewel")]
    return points


def witch(s):
    if s.part == "brim":
        return street.VIOLET if math.hypot(s.x, s.y) > 12.4 else NAVY
    if s.z < 45.6:
        if s.front and abs(s.x) < 2.8 and s.band(42.2, 45.5):
            return GOLD if abs(s.x) > 1.4 or not s.band(43.2, 44.5) else BLACK
        return BROWN
    if s.front and abs(s.x + 2.5) + abs(s.z - 48) < 1.8:
        return street.BUTTER
    return hue(street.VIOLET, -1 if s.z < 46.6 else 0)


def viking(s):
    if s.part == "horn":
        return CREAM if abs(s.x) > 11 else GOLD
    if s.z < 40.4:
        return None
    if s.z < 43.4:
        return BLACK if s.band(41.6, 42.7) and seam(s, 12, 0.24, 0.12) else GOLD
    return GOLD if abs(s.x) < 1.1 else ("plate", 0)


def pirate(s):
    if s.part == "band":
        return RED
    if s.part == "wing":
        if s.front:
            x = abs(s.x)
            if x < 3.1 and s.band(44.6, 49.6) and (x < 2.1 or s.band(45.6, 48.6)):
                return BLACK if 0.7 < x < 2.4 and s.band(46.4, 48) else WHITE
            if x < 4 and abs(s.z - 42 - x * 0.5) < 0.7:
                return WHITE
        if s.z > 50.4 - max(abs(s.x) - 1, 0) * 0.46:
            return GOLD
    return BLACK


def gat(s):
    if s.part == "cord":
        return GOLD if s.band(34, 36) or s.band(38, 39) else BLACK
    if s.part == "brim":
        return BLACK if math.hypot(s.x, s.y) > 13.6 else hue(NAVY, -1)
    return hue(BLACK, -1) if s.z < 44 or s.z > 50.8 else BLACK


def aviator(s):
    if s.part == "goggle":
        radius = math.hypot(abs(s.x) - 4, s.z - 44.4)
        if radius > 2.2:
            return GOLD
        return WHITE if s.z + s.x % 8 > 49.8 else LIGHT
    if s.part == "flap":
        return CREAM if s.z < 34.2 or s.y > 2 else BROWN
    if s.z < 40:
        return None
    if s.band(43, 45.6):
        return BLACK
    return CAMEL if abs(s.x) < 1 or s.z < 41.4 else BROWN


def mushroom(s):
    if s.part == "gills":
        return hue(CREAM, -1 if seam(s, 24, 0.3) else 0)
    if math.hypot(s.x, s.y) < 3:
        return CREAM
    for count, height, phase, width in ((7, 44.4, 0, 2.1), (5, 48, 0.5, 1.7)):
        angle = (s.turn * count / math.tau + phase + 0.5) % 1 - 0.5
        if math.hypot(angle * 10, (s.z - height) * 1.2) < width:
            return CREAM
    return RED


def frog(s):
    if s.part == "eye":
        if s.y > 4.8 and math.hypot(abs(s.x) - 6, s.z - 47.5) < 2.6:
            return BLACK if abs(abs(s.x) - 5.6) < 1.1 and s.band(46.4, 49.2) else WHITE
    elif s.z < 39.8:
        return None
    elif s.front:
        if 5.2 < abs(s.x) < 7.7 and s.band(42.1, 43.6):
            return PINK
        if abs(s.x) < 3.6 and abs(s.z - 42.8 - 0.12 * s.x ** 2) < 0.6:
            return BLACK
    return hue(street.LEAF, 1)


def tangerine(s):
    if s.part == "leaf":
        return street.LEAF if s.y < 0 else hue(street.LEAF, 1)
    if s.part == "stem":
        return KHAKI
    if s.z < 39.8:
        return None
    return hue(ORANGE, -1 if seam(s, 10, 0.11) or (int(s.turn * 10) + 3 * int(s.z)) % 13 == 0 else 0)


def party(s):
    if s.part == "pom":
        return street.BUTTER
    if s.part == "ruffle":
        return WHITE
    return (PINK, street.VIOLET, street.BUTTER, street.COBALT)[int((s.z + 10 * s.turn / math.tau) / 2.5) % 4]


def panda(s):
    if s.part == "ear":
        return BLACK
    if s.z < 39.8:
        return None
    if s.front:
        x = abs(s.x)
        if math.hypot(x - 4.3, s.z - 44.4) < 0.9:
            return WHITE
        if math.hypot(x - 4.6, s.z - 45.4 + x * 0.36) < 2.2 or x < 1.4 and s.band(41.8, 43.4):
            return BLACK
        if 5 < x < 7.4 and s.band(40.8, 42):
            return PINK
    return WHITE


def chick(s):
    if s.part == "beak":
        return hue(ORANGE, -1 if s.z < 42 else 0)
    if s.part == "tuft":
        return GOLD
    if s.z < 39.8:
        return None
    if s.front:
        if 3 < abs(s.x) < 5 and s.band(43, 45.6):
            return BLACK
        if 5 < abs(s.x) < 7.8 and s.band(41.6, 43):
            return PINK
    return street.BUTTER


def cake(s):
    if s.part == "berry":
        return hue(RED, 1 if seam(s, 12, 0.2) else -1)
    if s.part == "cream" or s.z > 46 + math.cos(8 * s.turn):
        return WHITE
    if s.z < 40:
        return None
    return RED if s.band(42.2, 43.6) else CREAM


def pudding(s):
    if s.part == "plate":
        return WHITE
    if s.part == "cherry":
        return RED
    if s.part == "cream":
        return CREAM
    if s.z > 45.6 + 0.8 * math.sin(s.turn * 6):
        return BROWN
    return street.BUTTER


def blackcat(s):
    x = abs(s.x)
    if s.part == "ear":
        return PINK if s.y > 1 and 46.2 < s.z < 49 and abs(x - 7.6) < (50 - s.z) * 0.45 else BLACK
    if s.z < 39.8:
        return None
    if s.front:
        if 3 < x < 5 and s.band(43, 45.6):
            return street.BUTTER
        if x < 1.3 and s.band(41.7, 43):
            return PINK
        if 6 < x < 8.6 and (s.band(41, 42) or s.band(43, 44)):
            return WHITE
    return BLACK


def watermelon(s):
    if s.z < 39.6:
        return None
    if s.z < 42.2:
        return street.LEAF if seam(s, 14, 0.3) else hue(street.LEAF, 1)
    if s.z < 43.6:
        return CREAM
    for count, height, phase in ((10, 45.7, 0.5), (7, 48.2, 0)):
        if abs(s.z - height) < 0.65 and seam(s, count, 0.19, phase + 0.095):
            return hue(BLACK, -2)
    return hue(PINK, -1) if s.z > 44.6 else WINE


def bee(s):
    if s.part == "antenna":
        return BLACK
    if s.part == "wing":
        return WHITE if s.z > 43.4 else LIGHT
    if s.z < 39.6:
        return None
    if s.z < 41 or s.band(43, 45):
        return BLACK
    return street.BUTTER


def bonnet(s):
    if s.part == "lace":
        return WHITE
    if s.part == "knot":
        return WINE
    if s.part == "bow":
        return RED if abs(s.z - 46) < 0.7 else PINK
    return NAVY if s.z < 44 else BLACK


def captain(s):
    if s.part == "visor":
        return BLACK if s.y < 12.6 else NAVY
    if s.part == "badge":
        x = abs(s.x)
        stem = x < 1 and s.band(44, 48.6) or x < 2 and s.band(47, 48)
        flukes = x < 2 and s.band(44, 45) or 2 < x < 3 and s.band(45, 46.6)
        return street.BUTTER if stem or flukes else NAVY
    if s.z < 40:
        return None
    if s.z < 43.6:
        return GOLD if s.front and (s.band(41.6, 42.6) or 6 < abs(s.x) < 8) else NAVY
    return WHITE


def tophat(s):
    if s.part == "brim":
        return CHARCOAL
    if s.band(42, 45):
        return GOLD if s.front and abs(s.x + 4) < 1.4 else RED
    return street.INK if s.z > 49.6 else BLACK


def dome(low, wide, deep, top, y=-0.2, bulge=0.62):
    return stack(((low, wide, deep, y, 0), (low + (top - low) * 0.4, wide, deep, y, 0), (low + (top - low) * bulge, wide * 0.9, deep * 0.9, y, 0),
                  (low + (top - low) * 0.86, wide * 0.62, deep * 0.62, y, 0), (top, wide * 0.2, deep * 0.2, y, 0)))


CLASSICS = (
    Hat("cap", cap, dome(39.8, 9.5, 9.2, 47.4), [((0, 8.4, 41 - k * 0.3), (6.6 - k * 0.2, 4.2, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("ballcap", ballcap(BLACK, WHITE), dome(39.8, 9.5, 9.2, 47.4), [((0, 8.6, 40.8 - k * 0.3), (6.4 - k * 0.2, 4.4, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("ballcap_navy", ballcap(NAVY, WHITE), dome(39.8, 9.5, 9.2, 47.4), [((0, 8.6, 40.8 - k * 0.3), (6.4 - k * 0.2, 4.4, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("ballcap_cream", ballcap(CREAM, BROWN), dome(39.8, 9.5, 9.2, 47.4), [((0, 8.6, 40.8 - k * 0.3), (6.4 - k * 0.2, 4.4, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("ballcap_pink", ballcap(PINK, WHITE), dome(39.8, 9.5, 9.2, 47.4), [((0, 8.6, 40.8 - k * 0.3), (6.4 - k * 0.2, 4.4, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("camp", camp(KHAKI, CREAM), stack(((39.8, 9.4, 9.2, -0.2, 0), (45.4, 9.2, 9, -0.2, 0), (47, 8.2, 8, -0.2, 0), (47.6, 5, 5, -0.2, 0))), [((0, 9, 40.8), (7.2, 4, 0.7), "visor")]),
    Hat("backcap", backcap, dome(39.8, 9.5, 9.2, 47.4), [((0, -8.6, 40.2 - k * 0.3), (6.4 - k * 0.2, 4.2, 0.8), "visor") for k in range(2)], [((0, -0.2, 48.4), (1.1, 1.1, 0.8), "button")]),
    Hat("snapback", snapback, stack(((39.8, 9.5, 9.2, -0.2, 0), (44.6, 9.5, 9.4, 0, 0), (46.8, 8.4, 8.4, -0.2, 0), (48, 5, 5, -0.4, 0))), [((0, 9.4, 41.2), (7.6, 4.6, 0.7), "visor"), ((0, -0.4, 49), (1.1, 1.1, 0.8), "button")]),
    Hat("bucket", bucket, stack(((39.9, 12.2, 11.4, 0, 0), (42.6, 9.6, 9.2, 0, 0)), "brim", 0.8), stack(((41.8, 9.2, 8.9, 0, 0), (47.6, 8.4, 8.0, 0, 0)), thick=0.8)),
    Hat("bucket_black", sunhat(BLACK, GRAY), stack(((39.9, 12.2, 11.4, 0, 0), (42.6, 9.6, 9.2, 0, 0)), "brim", 0.8), stack(((41.8, 9.2, 8.9, 0, 0), (47.6, 8.4, 8.0, 0, 0)), thick=0.8)),
    Hat("fluffy", curly(CREAM), stack(((39.6, 12, 11.4, 0, 0), (42.8, 10, 9.6, 0, 0)), "brim", 1.2), stack(((41.8, 9.6, 9.3, 0, 0), (47.4, 8.8, 8.4, 0, 0)), thick=1.2)),
    Hat("beanie", beanie, stack(((39.2, 9.8, 9.5, -0.2, 0), (41.8, 9.8, 9.5, -0.2, 0))), dome(41.6, 9.3, 9.0, 47.6), [((0, -0.4, 49.8), (2.7, 2.7, 2.5), "pom")]),
    Hat("watch", watch, stack(((41.2, 9.6, 9.3, -0.4, 0), (43.2, 9.6, 9.3, -0.4, 0))), dome(43, 9.0, 8.7, 48, -0.5)),
    Hat("watch_black", knitted(BLACK, None), stack(((41.2, 9.6, 9.3, -0.4, 0), (43.2, 9.6, 9.3, -0.4, 0))), dome(43, 9.0, 8.7, 48, -0.5)),
    Hat("headphones", knitted(CHARCOAL, None), stack(((41.2, 9.6, 9.3, -0.4, 0), (43.2, 9.6, 9.3, -0.4, 0))), dome(43, 9.0, 8.7, 48, -0.5), rope(((-9.6, 0, 41, 0.9), (-9, 0, 45.6, 0.9), (-5.2, 0, 49, 0.9), (0, 0, 50, 0.9), (5.2, 0, 49, 0.9), (9, 0, 45.6, 0.9), (9.6, 0, 41, 0.9)), "band"), [((side * 10, 0, 38.6), (1.7, 2.8, 3), "cup") for side in (-1, 1)]),
    Hat("balaclava", balaclava(GRAY), stack(((28.4, 5, 4.8, 0, 0), (31, 6.4, 6.2, 0, 0), (34, 9.6, 9.4, -0.2, 0), (39, 10, 9.7, -0.2, 0), (43, 9.8, 9.5, -0.2, 0), (46, 8, 7.8, -0.2, 0), (48, 4, 4, -0.2, 0)))),
    Hat("balaclava_pink", balaclava(PINK), stack(((28.4, 5, 4.8, 0, 0), (31, 6.4, 6.2, 0, 0), (34, 9.6, 9.4, -0.2, 0), (39, 10, 9.7, -0.2, 0), (43, 9.8, 9.5, -0.2, 0), (46, 8, 7.8, -0.2, 0), (48, 4, 4, -0.2, 0)))),
    Hat("beret", beret, stack(((41, 8.9, 8.7, 0, 0), (42.4, 10.6, 10.2, -0.4, 1.0), (44.6, 11.2, 10.4, -0.8, 1.8), (46.4, 8.6, 8.4, -0.8, 1.8), (47.4, 3, 3, -0.8, 1.6))), rope(((1.4, -0.8, 48, 0.7), (1.0, -0.8, 49.4, 0.6)), "stem", 3)),
    Hat("newsboy", newsboy, stack(((40.8, 9.2, 9.0, 0, 0), (42.6, 10.8, 10.4, -0.2, 0), (45, 10.6, 10.0, -0.4, 0), (46.8, 7.6, 7.4, -0.4, 0), (47.6, 3, 3, -0.4, 0))), [((0, 8.8, 40.8), (5.8, 3.4, 0.8), "visor"), ((0, -0.4, 48.8), (1.2, 1.2, 0.8), "button")]),
    Hat("trapper", trapper, dome(39.8, 9.4, 9.1, 48), stack(((40.6, 10.2, 9.9, -0.2, 0), (43, 10.2, 9.9, -0.2, 0)), "fur"), *(rope(((side * 9.0, -0.8, 40, 2.4), (side * 9.0, -0.6, 35.6, 2.3), (side * 8.6, -0.2, 32.8, 1.8)), "flap") for side in (-1, 1))),
    Hat("straw", straw, [((0, 0, 41.2), (14, 13.2, 0.8), "brim")], dome(41.6, 9.2, 8.9, 47.8, 0, 0.7)),
    Hat("fedora", fedora, [((0, 0.2, 41.3), (11.8, 11.4, 0.8), "brim")], stack(((41.6, 8.9, 8.8, 0, 0), (45.4, 8.2, 8.0, 0, 0), (47, 7.0, 7.4, 0, 0))), *(rope(((side * 3.1, 4.6, 47.4, 2.6), (side * 3.1, -4.4, 48, 2.6)), "hat") for side in (-1, 1))),
    Hat("helmet", helmet, stack(((33, 9.8, 9.6, -0.6, 0), (39, 10.3, 10, -0.4, 0), (44, 10.2, 9.9, -0.2, 0), (46.4, 8.2, 8, -0.2, 0), (47.8, 4.6, 4.6, -0.2, 0))), stack(((42.4, 10.6, 10.5, 0.4, 0), (44.4, 10.5, 10.4, 0.4, 0)), "shield", 0.8)),
    Hat("hardhat", hardhat, [((0, 0.9, 40.8), (11.2, 11.6, 0.8), "brim")], dome(40.6, 9.8, 9.5, 48, -0.2, 0.66), rope(((0, 7.6, 46.4, 0.8), (0, 4, 48.4, 0.9), (0, -0.4, 49.2, 0.9), (0, -5, 48, 0.9), (0, -8.2, 45, 0.8)), "ridge")),
    Hat("graduate", graduate, stack(((39.8, 9.3, 9.0, -0.2, 0), (46, 8.8, 8.5, -0.2, 0))), [((0, 0, 47), (15, 15, 0.8), "board")], rope(((0, 0, 48, 0.7), (7.6, 3.6, 47.8, 0.7), (8.6, 4.2, 44, 0.7), (8.6, 4.2, 41, 1.0)), "tassel")),
    Hat("chef", chef, stack(((39.8, 9.4, 9.1, -0.2, 0), (44, 9.4, 9.1, -0.2, 0)), "band"), stack(((44.2, 9.6, 9.3, -0.2, 0), (46, 11, 10.4, -0.2, 0), (47.4, 10.6, 10, -0.2, 0), (48.6, 7, 6.8, -0.2, 0)))),
    Hat("santa", santa, stack(((40.2, 10, 9.7, -0.2, 0), (42, 10, 9.7, -0.2, 0)), "fur"), stack(((42, 9.2, 8.9, -0.2, 0), (45, 7.8, 7.6, -0.4, 0.6), (47.6, 5.2, 5, -0.8, 2.4), (49, 3, 3, -1, 4.6))), rope(((5.4, -1, 48.8, 2.6), (9.6, -0.9, 46.8, 2.1), (12.2, 0, 43, 1.6)), "hat"), [((13, 0.4, 39.6), (2.7, 2.7, 2.7), "pom")]),
)


def pinstripe(s):
    return LIGHT if s.part == "hat" and seam(s, 14, 0.2) else street.COBALT


def hazard(s):
    if s.part == "brim" or s.part == "hat" and s.band(41, 43):
        return BLACK if seam(s, 14, 0.44, s.z * 0.15) else GOLD
    return ORANGE


def bistro(s):
    return WINE if s.part == "band" and (math.floor(s.turn * 14 / math.pi) + s.z // 2) % 2 else CREAM


def variant(style, suffix, **fabrics):
    original = next(h for h in CLASSICS if h.name == style)

    def paint(s):
        found = original.paint(s)
        if found is None:
            return None
        color, shade = found
        if color not in fabrics:
            return found
        fabric = fabrics[color]
        return hue(fabric(s) if callable(fabric) else fabric, shade)

    return Hat(f"{style}_{suffix}", paint, original.parts)


HATS = CLASSICS + (
    Hat("crown", crown, stack(((40.4, 9.6, 9.3, 0, 0), (45.2, 10, 9.6, 0, 0)), "rim", thick=0.8),
        dome(44, 8.7, 8.5, 47.4), crown_points()),
    Hat("witch", witch, [((0, 0, 42), (14.5, 13, 0.9), "brim")],
        stack(((42, 9.6, 9.3, 0, 0), (46, 7.5, 7.2, 0, 0), (49.6, 4.6, 4.3, 0, 0.8),
               (50.8, 2.5, 2, 0, 3.2), (51, 1.2, 1.1, 0, 4.8)), thick=0.9),
        rope(((4.4, 0, 50.8, 1.3), (10, 0, 47.8, 0.8)), "hat")),
    Hat("viking", viking, dome(40.2, 10, 9.8, 48.6),
        *(rope(((9 * side, 0, 44, 2.9), (12.2 * side, 0, 44.8, 2.1), (13.4 * side, 0, 46.4, 1.4),
                (13.2 * side, 0, 48.1, 0.7)), "horn", 4) for side in (-1, 1))),
    Hat("pirate", pirate, stack(((40, 9.8, 9.4, 0, 0), (42.4, 10, 9.4, 0, 0)), "band", 0.8),
        dome(42, 9.6, 9.2, 48.6),
        *(stack(((41.6, 10, 3.2, side * 6.6, 0), (44.4, 14.5, 3.2, side * 6.4, 0),
                 (46, 11, 3, side * 6.6, 0), (50, 2.6, 2, side * 6.6, 0)), "wing", 0.8) for side in (-1, 1))),
    Hat("gat", gat, [((0, 0, 42.2), (15, 14.4, 0.7), "brim")],
        stack(((42.4, 7.2, 7, 0, 0), (50.6, 6.6, 6.4, 0, 0)), thick=0.8),
        *(rope(((side * 9.6, 3, 42, 0.8), (side * 9.2, 4, 34, 0.8), (side * 7, 5, 30, 0.8)), "cord") for side in (-1, 1))),
    Hat("aviator", aviator, dome(40, 9.8, 9.6, 48.8),
        [((side * 9, 0, 38), (2, 3.2, 6.4), "flap") for side in (-1, 1)],
        [((side * 4, 8.6, 44.4), (3.6, 1.9, 3.4), "goggle") for side in (-1, 1)]),
    Hat("mushroom", mushroom, [((0, 0, 41.6), (12.8, 12, 1.9), "gills")],
        stack(((42.4, 13.4, 12.8, 0, 0), (44.2, 13, 12.4, 0, 0), (47.8, 9.6, 9.3, 0, 0),
               (49.6, 6.6, 6.4, 0, 0), (50.4, 2.8, 2.6, 0, 0)))),
    Hat("frog", frog, dome(40, 10, 9.8, 47.6),
        [((side * 6, 3.6, 47.5), (3.8, 3.3, 3.6), "eye") for side in (-1, 1)]),
    Hat("tangerine", tangerine, dome(40, 10.4, 10.2, 48.4),
        rope(((0, 0, 49, 1.4), (0, 0, 51.6, 0.8)), "stem", 4),
        stack(((49.6, 2, 0.9, 0, -2), (50.4, 3.4, 2, 0, -3.8), (51.1, 1, 0.9, 0, -5.8)), "leaf", 0.8)),
    Hat("party", party, stack(((41, 9.6, 9.3, 0, 0), (51.4, 1, 1, 0, 0)), thick=0.8),
        [((0, 0, 52), (2, 2, 2), "pom")],
        [((9 * math.sin(i * math.pi / 8), 9 * math.cos(i * math.pi / 8), 41.2), (2.1, 2.1, 1.7), "ruffle") for i in range(16)]),
    variant("cap", "duo", red=NAVY, linen=remix.halves(RED, WHITE)),
    variant("ballcap", "pinstripe", coal=pinstripe),
    variant("camp", "camo", green=remix.camo(KHAKI, CAMEL, BROWN), linen=ORANGE),
    variant("backcap", "split", green=remix.halves(street.VIOLET, BLACK), white=PINK),
    variant("snapback", "checker", coal=remix.checker(BLACK, WHITE, 2.8), orange=RED),
    variant("bucket", "gingham", sky=remix.gingham(WHITE, PINK, WINE, 5.5), white=RED),
    variant("fluffy", "leopard", linen=remix.leopard(CAMEL, BROWN, BLACK)),
    variant("beanie", "zigzag", mustard=remix.zigzag(NAVY, CREAM, 42, RED, 5), linen=RED),
    variant("watch", "stripe", ash=remix.bars(street.LEAF, CREAM, 4.6, 1.6), orange=GOLD),
    variant("headphones", "dots", coal=remix.polka(PINK, WINE, 5.5), snow=street.VIOLET, ash=WHITE),
    variant("balaclava", "snow", ash=remix.speckle(BLUE, LIGHT, WHITE)),
    variant("beret", "dots", red=remix.polka(street.VIOLET, CREAM, 5.5)),
    variant("newsboy", "check", steel=remix.gingham(CREAM, CAMEL, BROWN, 6), coal=BROWN),
    variant("trapper", "plaid", leather=remix.checker(RED, BLACK, 3.4), white=CREAM),
    variant("straw", "ribbon", mustard=CREAM, red=remix.bars(NAVY, WHITE, 3.4, 1.1, 0.5)),
    variant("fedora", "diamond", camel=BLACK, bark=remix.argyle(NAVY, RED, GOLD, 5.5)),
    variant("helmet", "racing", white=BLACK, red=remix.checker(street.COBALT, WHITE, 2), navy=LIGHT),
    variant("hardhat", "hazard", gold=hazard, green=NAVY),
    variant("chef", "bistro", white=bistro),
    variant("santa", "frost", red=remix.polka(street.COBALT, WHITE, 5), white=LIGHT),
    Hat("panda", panda, dome(40, 10, 9.8, 48),
        [((side * 7, 0, 48.2), (3.4, 2.5, 3.3), "ear") for side in (-1, 1)]),
    Hat("chick", chick, dome(40, 10, 9.8, 48.4),
        [((0, 9.4, 42), (2.6, 2.4, 1.3), "beak")],
        [((side * 1.2, 0, 49.6), (1.1, 1.4, 1.8 + side * 0.6), "tuft") for side in (-1, 1)]),
    Hat("cake", cake, stack(((40, 10, 9.8, 0, 0), (47.2, 10, 9.8, 0, 0)), thick=0.8),
        [((6.8 * math.sin(i * math.pi / 6), 6.8 * math.cos(i * math.pi / 6), 48.6),
          (1.8, 1.8, 1.5 if i % 2 else 2.2), "cream" if i % 2 else "berry") for i in range(12)]),
    Hat("pudding", pudding, [((0, 0, 41), (12, 11.4, 0.9), "plate")],
        stack(((41.4, 9.6, 9.2, 0, 0), (47.4, 7.6, 7.2, 0, 0)), thick=0.8),
        [((0, 0, 48.4), (4, 3.6, 1.8), "cream"), ((0, 0, 50.6), (2, 2, 2), "cherry")]),
    Hat("blackcat", blackcat, dome(40, 10, 9.8, 47.8),
        *(stack(((45, 4, 3, 0, side * 6.2), (50.4, 0.6, 0.6, 0, side * 9)), "ear", 0.8) for side in (-1, 1))),
    Hat("tophat", tophat, [((0, 0, 41.4), (12, 11.6, 0.8), "brim")],
        stack(((41.6, 8.6, 8.4, 0, 0), (46, 8, 7.8, 0, 0), (50, 9, 8.6, 0, 0)), thick=0.8)),
    variant("cap", "lemon", red=street.BUTTER, linen=street.LEAF),
    variant("ballcap", "wine", coal=WINE, snow=street.BUTTER),
    variant("camp", "denim", green=remix.speckle(NAVY, BLUE, LIGHT), linen=CAMEL),
    variant("backcap", "violet", green=street.VIOLET, white=street.BUTTER),
    variant("snapback", "ocean", coal=remix.dip(NAVY, LIGHT, 44), orange=street.COBALT),
    variant("bucket", "sunset", sky=remix.dip(PINK, ORANGE, 44), white=CREAM),
    variant("fluffy", "panda", linen=remix.dip(WHITE, BLACK, 43)),
    variant("beanie", "candy", mustard=remix.bars(RED, WHITE, 4.8, 2.4), linen=street.LEAF),
    Hat("watermelon", watermelon, dome(40, 10.6, 10.4, 49.2)),
    variant("headphones", "blue", coal=street.COBALT, snow=BLACK, ash=GOLD),
    variant("balaclava", "camo", ash=remix.camo(KHAKI, BROWN, BLACK)),
    Hat("bee", bee, dome(40, 10, 9.6, 46.6),
        *(rope(((side * 2, -0.6, 46.6, 0.65), (side * 4.6, -0.6, 50.8, 0.7)), "antenna", 4) for side in (-1, 1)),
        [((side * 4.6, -0.6, 50.8), (1.4, 1.4, 1.4), "antenna") for side in (-1, 1)],
        *(rope(((side * 8.6, -2.6, 41, 1.6), (side * 11.6, -4.6, 45.6, 2.2)), "wing", 5) for side in (-1, 1))),
    Hat("bonnet", bonnet, dome(41, 10, 9.6, 48),
        [((9.4 * math.sin(i * math.pi / 10), 9.2 * math.cos(i * math.pi / 10), 41.4), (1.9, 1.9, 1.6), "lace") for i in range(20)],
        [((-6.6, 9.8, 46), (1.5, 1.6, 1.6), "knot")],
        *(stack(((43.4, 0.9, 1, 8.6 + side, -6.6 + side * 4), (46, 2.2, 1.5, 8.6 + side, -6.6 + side * 2.8),
                 (48.6, 0.9, 1, 8.6 + side, -6.6 + side * 4)), "bow", 0.8) for side in (-1, 1))),
    variant("trapper", "sky", leather=LIGHT, white=WHITE),
    variant("straw", "lavender", mustard=street.OAT, red=street.VIOLET),
    variant("fedora", "snow", camel=WHITE, bark=BLACK),
    variant("helmet", "flame", white=RED, red=street.BUTTER, navy=BLACK),
    Hat("captain", captain, stack(((40, 9.4, 9.2, 0, 0), (43, 9.6, 9.4, 0, 0)), "band", 0.8),
        stack(((43, 9.8, 9.6, 0, 0), (46.4, 11.4, 11, 0.6, 0), (48.8, 9.8, 9.4, 0.8, 0)), thick=0.8),
        [((0, 9, 40.8), (7.6, 4.4, 0.8), "visor"), ((0, 11.4, 46), (3.6, 1.2, 3.2), "badge")]),
)


def build():
    known = bodies(MALE)
    return [(sheet(h, MALE, known), {"name": h.name, "bodies": [f["name"] for f in FIGURES], "file": "out/characters/hat/%s.png" % h.name}) for h in HATS]
