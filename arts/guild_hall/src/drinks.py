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


def hot_coffee():
    cup = Cup()
    cup.stack(28, 13, lambda z: 6.2 + min(z, 5) * 0.36, 2.4, china, 10)
    cup.disc(15, 8, 3, "L3", 10)
    cup.disc(15.4, 6.8, 2.2, lambda nx, ny: "W3" if ny < -0.35 and nx < 0.2 else ("W0" if ny > 0.3 else "W1"), 10)
    handle(cup, 18, 18)
    for x, y in ((7, 10), (6, 9), (6, 8), (7, 7), (8, 6), (8, 5), (7, 4), (12, 10), (13, 9), (13, 8), (12, 7), (11, 6), (11, 5), (12, 4), (13, 3)):
        cup.mist[x, y] = "P1" if y > 6 else "P2"
    return cup


def ice_americano():
    cup = Cup()
    cup.stack(28, 18, lambda z: 5.8 + z * 0.12, 2, layered(((6, ("W2", "W0", "OUT")), (12, ("W3", "W1", "W0")), (16, ("W4", "W2", "W1")), (18, ("L3", "L2", "L1")))))
    for x, y in ((7, 14), (12, 13), (15, 16), (10, 18)):
        ice(cup, x, y, ("P3", "W6", "W5"))
    cup.line([(6, y) for y in range(15, 26)], "L2")
    cup.stack(11, 3, 8.6, 2, lambda nx, z: "L3" if nx < -0.4 else ("L2" if nx < 0.5 else "L1"))
    cup.disc(8.6, 7.4, 1.6, lambda nx, ny: "L2" if ny < -0.2 else "L3")
    cup.line([(12, 8), (12, 7), (12, 6), (13, 5), (13, 4), (13, 3), (14, 2), (14, 1)], "A3", "A1")
    return cup


def latte():
    cup = Cup()
    cup.stack(28, 2, 10.6, 2.8, lambda nx, z: "E1" if z == 0 else china(nx, z), 12)
    cup.disc(27, 8, 1.8, "E1")
    cup.rows(17, 16, {"a": "E3", "b": "E2", "c": "E1"}, [".aab.", "...bb", "....b", "....c", "...cc", "bccc."])
    cup.stack(26, 9, lambda z: 4.4 + min(z, 7) * 0.6, 2, china, 10)
    cup.disc(16, 8.8, 4.6, "L3", 10)
    cup.disc(16, 7.5, 3.5, lambda nx, ny: "K0" if ny < -0.6 else ("K1" if ny < 0.1 and nx < 0.5 else "K2"), 10)
    cup.rows(7, 14, {"w": "F4", "e": "P3"}, ["ww..ww", "wwwwww", ".wwww.", "..ee.."])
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


DRINKS = (ice_americano, hot_coffee, latte, energy_drink)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in DRINKS:
        draw().image().save(OUT / ("drink_%s.png" % draw.__name__))


if __name__ == "__main__":
    build()
