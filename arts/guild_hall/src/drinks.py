import math
from pathlib import Path

from PIL import Image

from palette import PALETTE

OUT = Path(__file__).resolve().parent.parent / "out" / "drinks"
WIDE, TALL, MID = 24, 32, 12


class Cup:
    def __init__(self):
        self.dots = {}
        self.mist = {}

    def put(self, x, y, tone):
        self.dots[x, y] = tone

    def disc(self, cy, rx, ry, paint, cx=MID):
        for y in range(TALL):
            for x in range(WIDE):
                nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny <= 1:
                    tone = paint if isinstance(paint, str) else paint(nx, ny)
                    if tone:
                        self.put(x, y, tone)

    def stack(self, floor, tall, wide, ry, paint, cx=MID):
        for z in range(tall):
            self.disc(floor - z, wide(z) if callable(wide) else wide, ry, lambda nx, ny, z=z: paint(nx, z), cx)

    def line(self, spots, tone, shade=None):
        for x, y in spots:
            self.put(x, y, tone)
            if shade:
                self.put(x + 1, y, shade)

    def rows(self, x, y, key, rows):
        for j, row in enumerate(rows):
            for i, sign in enumerate(row):
                if sign != ".":
                    self.put(x + i, y + j, key[sign])

    def image(self):
        img = Image.new("RGBA", (WIDE, TALL), (0, 0, 0, 0))
        edge = {(x + dx, y + dy) for x, y in self.dots for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(self.dots)
        for spots in (dict.fromkeys(edge, "OUT"), self.dots, self.mist):
            for (x, y), tone in spots.items():
                if not (0 <= x < WIDE and 0 <= y < TALL):
                    raise SystemExit("a drink leaves its frame at %d,%d" % (x, y))
                img.putpixel((x, y), (*PALETTE[tone], 255))
        return img


def china(nx, z):
    return "L3" if nx < -0.55 else ("E3" if nx < 0.25 else ("E2" if nx < 0.7 else "E1"))


def handle(cup, x, y):
    cup.rows(x, y, {"a": "E3", "b": "E2", "c": "E1"}, ["aab.", "..bb", "...b", "...b", "...c", "..cc", "ccc."])


def ice(cup, x, y, tones):
    cup.rows(x, y, dict(zip("abc", tones)), ["aab", "abb", "bbc"])


def lit(tones, cut=(-0.62, 0.35)):
    return lambda nx: tones[0] if nx < cut[0] else (tones[1] if nx < cut[1] else tones[2])


def layered(layers):
    def paint(nx, z):
        tones = next(tones for top, tones in layers if z < top)
        return lit(tones)(nx)

    return paint


def americano():
    cup = Cup()
    cup.stack(28, 13, lambda z: 6.2 + min(z, 5) * 0.36, 2.4, china, 10)
    cup.disc(15, 8, 3, "L3", 10)
    cup.disc(15.4, 6.8, 2.2, lambda nx, ny: "W3" if ny < -0.35 and nx < 0.2 else ("W0" if ny > 0.3 else "W1"), 10)
    handle(cup, 18, 18)
    for x, y in ((7, 10), (6, 9), (6, 8), (7, 7), (8, 6), (8, 5), (7, 4), (12, 10), (13, 9), (13, 8), (12, 7), (11, 6), (11, 5), (12, 4), (13, 3)):
        cup.mist[x, y] = "P1" if y > 6 else "P2"
    return cup


def cold_brew():
    cup = Cup()
    cup.stack(28, 18, lambda z: 5.8 + z * 0.12, 2, layered(((6, ("W2", "W0", "OUT")), (12, ("W3", "W1", "W0")), (16, ("W4", "W2", "W1")), (18, ("L3", "L2", "L1")))))
    for x, y in ((7, 14), (12, 13), (15, 16), (10, 18)):
        ice(cup, x, y, ("P3", "W6", "W5"))
    cup.line([(6, y) for y in range(15, 26)], "L2")
    cup.stack(11, 3, 8.6, 2, lambda nx, z: "L3" if nx < -0.4 else ("L2" if nx < 0.5 else "L1"))
    cup.disc(8.6, 7.4, 1.6, lambda nx, ny: "L2" if ny < -0.2 else "L3")
    cup.line([(12, 8), (12, 7), (12, 6), (13, 5), (13, 4), (13, 3), (14, 2), (14, 1)], "A3", "A1")
    return cup


def lemon_ade():
    cup = Cup()
    cup.stack(28, 20, lambda z: 5.4 + z * 0.12, 2, layered(((17, ("L3", "F4", "F3")), (20, ("L3", "L2", "L1")))))
    cup.disc(28, 5, 1.2, "F3")
    cup.disc(9, 7.8, 2.2, "L3")
    cup.disc(9.4, 6.8, 1.6, lambda nx, ny: "L2" if ny < 0 else "F4")
    for x, y in ((8, 14), (12, 17), (8, 20)):
        ice(cup, x, y, ("L3", "L3", "F3"))
    for x, y in ((14, 23), (11, 25), (15, 14), (9, 25), (13, 27), (16, 20)):
        cup.put(x, y, "F2")
    cup.line([(9, 9), (9, 8), (9, 7), (8, 6), (8, 5), (8, 4), (7, 3)], "A3", "A1")

    def slice_of(nx, ny):
        far = math.hypot(nx, ny)
        return "G3" if far > 0.86 and nx + ny > 0 else ("F3" if far > 0.8 else ("L3" if far > 0.62 else "F3"))

    cup.disc(8, 5, 5, slice_of, 17)
    for x, y in ((16, 5), (17, 5), (16, 6), (17, 6), (16, 7), (17, 7), (16, 8), (17, 8), (16, 9), (17, 9), (16, 10), (17, 10), (14, 7), (15, 7), (18, 7), (19, 7), (14, 8), (15, 8), (18, 8), (19, 8)):
        cup.put(x, y, "L3" if x in (16, 17) and y in (7, 8) else "F4")
    cup.rows(10, 5, {"a": "N2", "b": "N1"}, [".aa", "aab", "ab."])
    return cup


def cafe_latte():
    cup = Cup()
    cup.stack(28, 2, 10.6, 2.8, lambda nx, z: "E1" if z == 0 else china(nx, z), 12)
    cup.disc(27, 8, 1.8, "E1")
    cup.rows(17, 16, {"a": "E3", "b": "E2", "c": "E1"}, [".aab.", "...bb", "....b", "....c", "...cc", "bccc."])
    cup.stack(26, 9, lambda z: 4.4 + min(z, 7) * 0.6, 2, china, 10)
    cup.disc(16, 8.8, 4.6, "L3", 10)
    cup.disc(16, 7.5, 3.5, lambda nx, ny: "K0" if ny < -0.6 else ("K1" if ny < 0.1 and nx < 0.5 else "K2"), 10)
    cup.rows(7, 14, {"w": "F4", "e": "P3"}, ["ww..ww", "wwwwww", ".wwww.", "..ee.."])
    return cup


def vanilla_latte():
    cup = Cup()
    cup.stack(28, 18, lambda z: 5.2 + z * 0.13, 2, layered(((8, ("L3", "E3", "E2")), (10, ("K4", "K3", "K2")), (13, ("K3", "K2", "K1")), (18, ("K2", "K1", "K0")))))
    cup.disc(11, 7.8, 2.3, "L3")
    cup.disc(9.8, 7, 2.8, lambda nx, ny: "L3" if nx < 0.1 else "E3")
    cup.disc(7.4, 5.2, 2.4, lambda nx, ny: "L3" if nx < 0.2 else ("E2" if ny > 0.2 else "E3"))
    cup.disc(5, 3, 2, lambda nx, ny: "L3" if nx < 0.3 else "E3")
    cup.line([(9, 7), (10, 7), (12, 7), (8, 10), (9, 10), (10, 10), (13, 10), (14, 10)], "E2")
    cup.line([(15, 7), (16, 6), (16, 5), (17, 4), (17, 3), (18, 2)], "W3", "W1")
    cup.rows(1, 5, {"y": "F4", "s": "F3", "o": "F1"}, ["yy.yy", "yyoyy", ".ooo.", "ssoss", "ss.ss"])
    cup.line([(6, y) for y in range(15, 26)], "L3")
    return cup


def matcha_latte():
    cup = Cup()
    cup.stack(28, 18, 7.4, 2.2, layered(((8, ("L3", "E3", "E2")), (18, ("N2", "V3", "V2")))))
    for x, drop in zip(range(6, 19), (0, 1, 2, 2, 1, 0, 0, 1, 2, 3, 2, 1, 0)):
        for y in range(20, 21 + drop):
            cup.put(x, y + 1, "N2" if x < 8 else ("V3" if x < 15 else "V2"))
    cup.disc(11, 7.4, 2.8, "L3")
    cup.disc(11.2, 6.4, 2, lambda nx, ny: "V3" if ny < -0.2 else "N2")
    for x, y in ((8, 9), (12, 10)):
        ice(cup, x, y, ("L3", "F4", "N2"))
    ice(cup, 9, 16, ("F4", "N2", "V2"))
    ice(cup, 13, 17, ("N2", "N2", "V1"))
    cup.line([(15, 10), (15, 9), (15, 8), (16, 7), (16, 6), (16, 5), (17, 4), (17, 3)], "W6", "W4")
    cup.line([(16, 6), (15, 9)], "W3", "W3")
    cup.line([(5, y) for y in range(13, 27)], "L3")
    return cup


def energy_drink():
    cup = Cup()
    metal = lit(("L3", "L2", "L1"))
    cup.stack(28, 1, 5, 1.6, lambda nx, z: metal(nx))
    cup.stack(27, 19, lambda z: 6.4 if 0 < z < 18 else 5.8, 2, layered(((2, ("L3", "L2", "L1")), (17, ("U2", "U1", "B0")), (19, ("L3", "L2", "L1")))))
    cup.disc(8, 5.4, 1.9, "L3")
    cup.disc(8.2, 4.4, 1.3, lambda nx, ny: "L1" if ny < 0 else "L2")
    cup.line([(11, 8), (12, 8)], "S2")
    cup.line([(11, 7), (12, 7)], "L3")
    cup.rows(8, 13, {"a": "F4", "b": "F3", "c": "F2"}, ["....abb", "...abb.", "..abb..", ".abbbbc", "...bbc.", "..bbc..", "..bc...", ".bc....", ".c....."])
    cup.line([(7, y) for y in range(12, 24)], "C1")
    for x, y in ((7, 25), (16, 12), (15, 22)):
        cup.put(x, y, "L2")
    return cup


DRINKS = (americano, cold_brew, lemon_ade, cafe_latte, vanilla_latte, matcha_latte, energy_drink)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in DRINKS:
        draw().image().save(OUT / ("drink_%s.png" % draw.__name__))


if __name__ == "__main__":
    build()
