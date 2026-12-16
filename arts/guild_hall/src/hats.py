import math

from character import FIGURES, MALE
from hair import between, bodies
from modern import BLACK, BROWN, CHARCOAL, CREAM, GRAY, KHAKI, NAVY, PINK, WHITE, hue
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
        drop = 1.0 if frame in ("walk_1", "walk_3") else 0.0
        return [(c, r, part, 0) for c, r, part in self.parts], drop, {}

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


def dome(low, wide, deep, top, y=-0.2, bulge=0.62):
    return stack(((low, wide, deep, y, 0), (low + (top - low) * 0.4, wide, deep, y, 0), (low + (top - low) * bulge, wide * 0.9, deep * 0.9, y, 0),
                  (low + (top - low) * 0.86, wide * 0.62, deep * 0.62, y, 0), (top, wide * 0.2, deep * 0.2, y, 0)))


HATS = (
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


def build():
    known = bodies(MALE)
    return [(sheet(h, MALE, known), {"name": h.name, "bodies": [f["name"] for f in FIGURES], "file": "out/characters/hat/%s.png" % h.name}) for h in HATS]
