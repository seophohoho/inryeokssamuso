import math

from iso import Iso
from logo import PLATE, size
from kit import CLAY, GREEN, Prop, books, bottle, brass_round, candle, edged, iron_round, mug, open_book, paper, plate, wood_round
from modern_props import raised
from palette import PALETTE


class Item(Prop):
    def __init__(self, facing=None, h=64, w=64):
        Prop.__init__(self, 0, 0, h, facing, w)
        self.c = Iso(w, h, w // 2, h - 1)

    def corner(self, w, d):
        return (0 if self.facing == "c" else -w), -d


def round_item(radius, draw):
    def make(facing):
        p = Item()
        draw(p, -radius / 2)
        return p.finish(outer=True, ink="W1")

    return make, (radius, None)


def box_item(w, d, draw, room=64):
    def make(facing):
        p = Item(facing, room, room * 2 if room > 64 else 64)
        draw(p, *p.corner(w, d))
        return p.finish(outer=True, ink="W1")

    return make, (w, d)


def inkwell(p, m):
    bottle(p, m, m, 0, ["S0", "S1", "S2"], 5, 2.6)
    x, y = p.at(m, m, 5)
    for k, (dx, dy) in enumerate(((0, 0), (1, -1), (1, -2), (2, -3), (3, -4), (3, -5), (4, -6), (5, -7))):
        p.c.put(x + dx, y + dy, "P2" if k < 3 else "P3", 90)
        if k > 2:
            p.c.put(x + dx + 1, y + dy, "P2", 90)


def bell(p, m):
    p.lathe(m, m, 0, 1, 4, brass_round, "G2")
    p.lathe(m, m, 1, 5, lambda q: 3.6 - (q - 1) ** 2 * 0.2, brass_round, "G3")
    p.lathe(m, m, 5, 6, 1, brass_round, "G3")


def keg(p, l0, d0):
    l, d, r = l0 + 7, d0 + 7, 6
    p.box(l0, l0 + 14, d0, d0 + 14, 0, 2, "W2", "W2", "W1")
    for k in range(2 * r):
        t = (k + 0.5 - r) / r
        h = r * math.sqrt(1 - t * t)

        def face(x, q, h=h, k=k):
            e = math.hypot(x + 0.5 - h, k + 0.5 - r) / r
            return "W2" if e > 0.8 else ("W3" if int(x) % 3 else "W4")

        p.box(l - h, l + h, d - 6, d + 6, 2 + k, 3 + k, "W3", face, lambda x, q: "S1" if x in (2, 9) else "W3")


def lamp(p, m):
    p.lathe(m, m, 0, 2, 4.4, wood_round, "O1")
    p.lathe(m, m, 2, 11, 1, iron_round)
    p.lathe(m, m, 11, 19, lambda q: 6.4 - (q - 11) * 0.35, lambda nx, q, w: "F3" if q < 12 or nx > 0.6 else ("F4" if nx < 0.1 else "P3"), "F4")


def cup(p, m):
    p.lathe(m, m, 0, 1, 4.6, lambda nx, q, w: "E2", lambda nx, ny, q: "E3")
    p.lathe(m, m, 1, 5, lambda q: 2 + (q - 1) * 0.35, lambda nx, q, w: "L3" if nx < 0 else "E2", "W1")


def vase(p, m):
    p.lathe(m, m, 0, 9, lambda q: (3.9, 3.7, 3.9, 4, 3.8, 3.2, 2.4, 1.8, 2)[int(q)], lambda nx, q, w: "E3" if nx < -0.2 else ("E2" if nx < 0.4 else "E1"), "S0")
    x, y = p.at(m, m, 9)
    for dx, dy in ((-5, -9), (4, -10), (0, -13)):
        for j in range(-dy):
            u = x + round(dx * j / -dy)
            p.c.put(u, y - j, "N1", 58)
            if j > 2 and j % 3 == 1:
                for way in (-1, 1):
                    p.c.put(u + way, y - j, "N2", 60)
                    p.c.put(u + way * 2, y - j - 1, "N2" if way < 0 else "N1", 60)


def pen_cup(p, m):
    p.lathe(m, m, 0, 6, 2.6, iron_round, "OUT")
    x, y = p.at(m, m, 6)
    for dx, tall, tone in ((-2, 5, "L3"), (0, 7, "R2"), (1, 5, "B2")):
        for j in range(tall):
            p.c.put(x + dx, y - j, tone, 90)


def fruit(p, m):
    p.lathe(m, m, 0, 1, 6.5, lambda nx, q, w: "T5", "P2")
    p.lathe(m, m, 1, 5, lambda q: 2 + q * 1.1, lambda nx, q, w: "P3" if nx < 0 else "O1", "P2")
    x, y = p.at(m, m, 6)
    for dx, dy, lo, hi in ((-3, 0, "N1", "N2"), (3, 0, "R2", "R3"), (0, 1, "F1", "F2"), (0, -3, "N1", "N2")):
        for v in range(-3, 3):
            for u in range(-3, 3):
                if math.hypot(u + 0.5, v + 0.5) < 2.9:
                    p.c.put(x + dx + u, y + dy + v, hi if u + v < -1 else lo, 70 + dy)


def laptop(p, l, d):
    p.box(l, l + 18, d, d + 12, 0, 1, lambda x, y: "!S3" if 6 <= x < 12 and y > 7 else ("!S1" if 1 < y < 7 and 1 <= x < 17 and y % 2 else "!S4"), "S3", "S3")
    p.box(l, l + 18, d, d + 1, 1, 12, "S4", lambda x, z: "!S4" if min(x, 17 - x, z, 10 - z) == 0 else ("!L3" if z in (5, 7) and 3 <= x < 9 else "!B2"), "S3")


def desk_logo(p, l, d):
    w = size(PLATE)[0]
    p.box(l, l + w + 4, d, d + 8, 0, 2, "!O1", "!P2" if p.facing == "r" else "!T5", "!T5" if p.facing == "r" else "!P2")
    raised(p, PLATE, l + 2, d + 2, d + 5, 2)


ROUND = {
    "item_mug": round_item(3.2, lambda p, m: mug(p, m, m, 0)),
    "item_beer": round_item(3.2, lambda p, m: mug(p, m, m, 0, foam=True)),
    "item_bread": round_item(6.5, lambda p, m: plate(p, m, m, 0, "bread")),
    "item_candle": round_item(4, lambda p, m: candle(p, m, m, 0, 8)),
    "item_bottle_green": round_item(2.6, lambda p, m: bottle(p, m, m, 0, GREEN, 13)),
    "item_bottle_red": round_item(2.6, lambda p, m: bottle(p, m, m, 0, CLAY[:4], 11)),
    "item_inkwell": round_item(2.6, inkwell),
    "item_bell": round_item(4, bell),
    "item_lamp": round_item(4.4, lamp),
    "item_cup": round_item(3, cup),
    "item_pen_cup": round_item(2.6, pen_cup),
    "item_fruit": round_item(6.5, fruit),
    "item_vase": round_item(4, vase),
}
BOXED = {
    "item_paper": box_item(13, 10, lambda p, l, d: paper(p, l, d, 0, 13, 10, 3)),
    "item_ledger": box_item(18, 12, lambda p, l, d: open_book(p, l + 1, d + 1, 0, 16, 10, "R1")),
    "item_laptop": box_item(18, 12, laptop),
    "item_book": box_item(10, 7, lambda p, l, d: books(p, l, d, 0, [(10, 7, 3, "R1")])),
    "item_books_red": box_item(12, 9, lambda p, l, d: books(p, l, d, 0, [(12, 9, 3, "V1"), (11, 8, 3, "R1")])),
    "item_books_blue": box_item(13, 10, lambda p, l, d: books(p, l, d, 0, [(13, 10, 3, "R1"), (11, 9, 3, "B1")])),
    "item_box": box_item(13, 9, lambda p, l, d: p.box(l, l + 13, d, d + 9, 0, 5, "W4", edged(13, 5, "W3"), "W2")),
    "item_keg": box_item(14, 14, keg),
    "item_logo": box_item(84, 8, desk_logo, 120),
}


def trim(p):
    img = p.c.image()
    x0, y0, x1, _ = img.getbbox()
    mid = p.c.ox
    half = max(mid - x0, x1 - mid)
    return img.crop((mid - 1 - half, y0 - 1, mid + 1 + half, img.height + 1))


def foot(name, facing, length, l, d, z, round=ROUND, boxed=BOXED):
    if name in round:
        pad = round[name][1][0] / 2
        a, b = (d, length - l) if facing == "c" else (l, d)
        a, b = a + pad, b + pad
    else:
        w, t = boxed[name][1]
        a, b = (d + t, length - l) if facing == "c" else (l + w, d + t)
    return a - z + 2, b - z + 2


def build(round=ROUND, boxed=BOXED):
    out = []
    for group, ways in ((round, (None,)), (boxed, ("c", "r"))):
        for name, (make, _) in group.items():
            for facing in ways:
                img = trim(make(facing))
                full = "%s_%s" % (name, facing) if facing else name
                out.append((img, {"name": full, "file": "out/props/%s.png" % full, "width": img.width, "height": img.height,
                                  "footprint": {"c": 0, "r": 0}, "facing": facing, "mount": "table", "collidable": False, "tall": False}))
    return out
