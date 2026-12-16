import math

from iso import Iso
from kit import CLAY, FLAME_KEY, FLAME_L, GREEN, Prop, books, bottle, brass_round, candle, edged, mug, open_book, paper, plate
from palette import PALETTE


class Item(Prop):
    def __init__(self, facing=None, h=64):
        Prop.__init__(self, 0, 0, h, facing, 64)
        self.c = Iso(64, h, 32, h - 1)

    def corner(self, w, d):
        return (0 if self.facing == "c" else -w), -d


def round_item(radius, draw):
    def make(facing):
        p = Item()
        draw(p, -radius / 2)
        return p.finish(outer=True, ink="W1")

    return make, (radius, None)


def box_item(w, d, draw):
    def make(facing):
        p = Item(facing)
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


def fire(facing):
    p = Item()
    p.c.sprite(FLAME_L, FLAME_KEY, 25, 64 - len(FLAME_L), None)
    return p


ROUND = {
    "item_mug": round_item(3.2, lambda p, m: mug(p, m, m, 0)),
    "item_beer": round_item(3.2, lambda p, m: mug(p, m, m, 0, foam=True)),
    "item_bread": round_item(6.5, lambda p, m: plate(p, m, m, 0, "bread")),
    "item_candle": round_item(4, lambda p, m: candle(p, m, m, 0, 8)),
    "item_bottle_green": round_item(2.6, lambda p, m: bottle(p, m, m, 0, GREEN, 13)),
    "item_bottle_red": round_item(2.6, lambda p, m: bottle(p, m, m, 0, CLAY[:4], 11)),
    "item_inkwell": round_item(2.6, inkwell),
    "item_bell": round_item(4, bell),
    "item_fire": (fire, (0, None)),
}
BOXED = {
    "item_paper": box_item(13, 10, lambda p, l, d: paper(p, l, d, 0, 13, 10, 3)),
    "item_ledger": box_item(18, 12, lambda p, l, d: open_book(p, l + 1, d + 1, 0, 16, 10, "R1")),
    "item_book": box_item(10, 7, lambda p, l, d: books(p, l, d, 0, [(10, 7, 3, "R1")])),
    "item_books_red": box_item(12, 9, lambda p, l, d: books(p, l, d, 0, [(12, 9, 3, "V1"), (11, 8, 3, "R1")])),
    "item_books_blue": box_item(13, 10, lambda p, l, d: books(p, l, d, 0, [(13, 10, 3, "R1"), (11, 9, 3, "B1")])),
    "item_box": box_item(13, 9, lambda p, l, d: p.box(l, l + 13, d, d + 9, 0, 5, "W4", edged(13, 5, "W3"), "W2")),
    "item_keg": box_item(14, 14, keg),
}


def trim(p):
    img = p.c.image()
    x0, y0, x1, _ = img.getbbox()
    half = max(32 - x0, x1 - 32)
    return img.crop((31 - half, y0 - 1, 33 + half, img.height + 1))


def foot(name, facing, length, l, d, z):
    if name in ROUND:
        pad = ROUND[name][1][0] / 2
        a, b = (d, length - l) if facing == "c" else (l, d)
        a, b = a + pad, b + pad
    else:
        w, t = BOXED[name][1]
        a, b = (d + t, length - l) if facing == "c" else (l + w, d + t)
    return a - z + 2, b - z + 2


def build():
    out = []
    for group, ways in ((ROUND, (None,)), (BOXED, ("c", "r"))):
        for name, (make, _) in group.items():
            for facing in ways:
                img = trim(make(facing))
                full = "%s_%s" % (name, facing) if facing else name
                out.append((img, {"name": full, "file": "out/props/%s.png" % full, "width": img.width, "height": img.height,
                                  "footprint": {"c": 0, "r": 0}, "facing": facing, "mount": "table", "collidable": False, "tall": False}))
    return out
