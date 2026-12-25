import math

from hair import CENTER, HIGH, NATURAL, Style, between, fall, on_head

BACK = (180, 140, -140, 104, -104)


def crown(style, rise=0.5):
    for az in BACK:
        style.lock([(az, 62, 0.2, 2.6), (az, 26, rise, 2.8), (az, -10, rise - 0.2, 2.2)])


def fringe(style, spots, rise=0.8):
    for a0, a1, el in spots:
        style.lock([(a0 * 0.6, 72, 0.2, 2.4), (a0, 44, rise, 2.5), (a1 - 2, el + 12, rise, 2.0), (a1 + 2, el + 3, rise - 0.2, 0.7)])


def drawn(style, tie, spread=((-5.6, 42), (-3.0, 56), (0, 60), (3.0, 56), (5.6, 42))):
    for x, start in spread:
        style.comb([(x, start, -0.8, 1.7), (x, start + 28, 0.3, 2.3), (x * 0.9, (start + 28 + tie) / 2, 0.4, 2.4), (x * 0.3, tie, 0.2, 2.1)], n=18)


def pixie():
    s = Style("female_pixie", grain="whorl")
    s.shell((0.8, 0.8, 0.9), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.6, 2.7), (az, -24 if abs(az) > 120 else -8, 0.0, 1.0)])
    for a0, a1, el in ((20, -50, 10), (28, -26, 18), (34, 2, 22)):
        s.lock([(40, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    for a0, a1, el in ((44, 54, 14), (60, 76, -20), (-62, -74, -20)):
        s.lock([(a0, 60, 0.3, 2.3), (a0 + 4, 34, 0.8, 2.2), (a1, el, 0.5, 0.7)], root=0.25)
    return s


def bob():
    s = Style("female_bob")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az in (180, 152, -152, 124, -124, 98, -98, 74, -74):
        fall(s, az, [(39, 6.0, 2.4), (34, 6.6, 2.4), (30.6, 6.4, 2.2), (28.8, 5.2, 1.5)], n=12, sway=0.2, root=0.3)
    fringe(s, ((50, 54, 10), (24, 30, 14), (0, 4, 16), (-24, -22, 14), (-50, -48, 10)))
    return s


def straight():
    s = Style("female_straight")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az, tip in ((180, 15.8), (156, 16.2), (-156, 16.2), (130, 17.2), (-130, 17.2), (106, 19.0), (-106, 19.0)):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.3), (25, 6.3, 2.0), (tip, 6.2, 1.0)], n=18, sway=0.8, root=0.25)
    for az in (88, -88):
        fall(s, az, [(39, 6.0, 2.3), (33, 6.5, 2.1), (27, 6.2, 1.8), (20.5, 6.2, 0.8)], n=16, sway=0.6, root=0.2)
    for az in (70, -70):
        fall(s, az, [(39, 6.4, 2.3), (33, 7.0, 2.0), (27, 6.4, 1.5), (23.4, 6.2, 0.7)], n=16, sway=0.5, root=0.2)
    fringe(s, ((48, 52, 11), (24, 28, 14), (0, 4, 16), (-24, -22, 14), (-48, -46, 11)))
    return s


def wave():
    s = Style("female_wave")
    s.shell((1.0, 1.0, 1.1), HIGH)
    crown(s, 0.8)
    for k, az in enumerate((180, 152, -152, 124, -124, 98, -98)):
        path = []
        for i in range(9):
            z = 38 - i * 2.4
            path.append((z, 6.5 + 1.2 * math.sin(i * 1.5 + k) + i * 0.12, 2.7 - i * 0.16))
        fall(s, az, path, n=24, sway=0.8, root=0.2)
    for side in (1, -1):
        for k, az in enumerate((46, 70)):
            s.lock([(side * 8, 76 - k * 6, 0.9, 2.2), (side * az * 0.6, 56 - k * 6, 1.6, 2.4), (side * (az + 6), 26, 1.3, 2.1), (side * (az + 22), -4, 1.2, 1.9)], n=14, root=0.15)
        fall(s, side * 84, [(36, 7.4, 2.0), (32, 8.2, 2.0), (28.5, 7.2, 1.9), (25, 7.8, 1.7), (21.6, 6.6, 0.8)], n=18, sway=0.5)
    return s


def ponytail():
    s = Style("female_ponytail", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.6, 0.6, 0.6), NATURAL, bias=-0.1)
    drawn(s, 140)
    s.strand([(0, -6.4, 42.6, 1.7), (0, -7.8, 43.6, 1.6)], n=2, bias=-1.2)
    s.strand([(0, -8.6, 44.2, 2.2), (0, -11.4, 42.6, 2.9), (0, -12.4, 37.0, 3.0), (0, -11.2, 30.5, 2.4), (0, -9.4, 24.6, 0.6)], n=20, sway=1.2)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    for side in (1, -1):
        s.lock([(side * 58, 34, 0.5, 1.5), (side * 68, 8, 0.8, 1.4), (side * 70, -34, 0.8, 0.7)], root=0)
    return s


def twintail():
    s = Style("female_twintail")
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -14 if abs(az) > 120 else 6, 0.0, 1.7)])
    for side in (1, -1):
        s.strand([(side * 6.8, -2.4, 40.0, 1.6), (side * 8.2, -2.6, 40.6, 1.5)], n=2, bias=-1.2)
        s.strand([(side * 9.0, -2.6, 41.0, 2.0), (side * 11.0, -2.6, 38.6, 2.5), (side * 11.4, -2.2, 33.0, 2.5), (side * 10.6, -1.8, 27.0, 1.9), (side * 9.8, -1.6, 21.6, 0.6)], n=20, sway=1.0)
        s.lock([(side * 56, 34, 0.5, 1.5), (side * 66, 8, 0.8, 1.4), (side * 68, -30, 0.8, 0.7)], root=0)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    return s


def braids():
    s = Style("female_braids", crease=0.2)
    s.shell((0.8, 0.9, 0.9), HIGH)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.7), (az, -22 if abs(az) > 120 else -14, 0.2, 1.9)])
    for side in (1, -1):
        for k, az in enumerate((40, 62)):
            s.lock([(side * 6, 76 - k * 6, 0.8, 2.1), (side * az * 0.6, 56 - k * 6, 1.4, 2.3), (side * (az + 4), 26 - k * 4, 1.0, 2.0), (side * (az + 26), -6 - k * 8, 0.7, 1.5)], n=14, root=0.15)
        for k in range(5):
            x, y, z = side * (6.2 - k * 0.35), (0.6, 2.8, 4.4, 5.2, 5.4)[k], 30.4 - k * 2.9
            r = 2.0 - k * 0.05
            s.knot((x + (0.4 if k % 2 else -0.4), y, z), r, bias=0.1, sway=k * 0.1)
            s.knot((x, y, z - 1.45), math.sqrt(r * r - 1.45 ** 2) + 0.1, bias=-0.8, sway=k * 0.1)
        s.strand([(side * 4.7, 5.5, 16.0, 1.4), (side * 4.6, 5.3, 14.0, 0.7)], n=3, sway=0.6)
    return s


def bun():
    s = Style("female_bun", grain="comb", turns=4.5, depth=0.24, sharp=True)
    s.shell((0.5, 0.5, 0.5), NATURAL, bias=-0.1)
    drawn(s, 118)
    s.strand([(0, -2.6, 43.6, 2.5), (0, -2.8, 44.4, 2.5)], n=2, bias=-1.2)
    s.knot((0, -2.9, 47.2), 3.5)
    s.knot((1.5, -1.6, 46.4), 2.5)
    s.knot((-1.5, -4.0, 46.2), 2.5)
    for side in (1, -1):
        s.lock([(side * 10, 60, 0.3, 1.6), (side * 34, 40, 1.0, 1.9), (side * 52, 18, 1.1, 1.6), (side * 64, -30, 0.9, 0.7)], root=0)
    return s


def halfup():
    s = Style("female_halfup")
    s.shell((1.0, 1.1, 1.6), HIGH)
    for az, tip in ((180, 18.6), (154, 19.0), (-154, 19.0), (128, 20.0), (-128, 20.0), (104, 21.6), (-104, 21.6)):
        fall(s, az, [(38, 5.8, 2.6), (33, 6.4, 2.4), (26, 6.2, 2.1), (tip, 6.8, 0.9)], n=18, sway=0.8, root=0.2)
    for side in (1, -1):
        for k, (a0, el) in enumerate(((20, 54), (48, 36))):
            s.lock([(side * a0, el, 0.0, 1.9), (side * (a0 + 34), el - 2, 0.4, 2.0), (side * (a0 + 80 - k * 6), 34 - k * 6, 0.3, 1.9), (side * 172, 20, 1.2, 1.6)], n=16, root=0.1)
        s.lock([(side * 30, 46, 0.4, 1.4), (side * 54, 24, 1.2, 1.5), (side * 64, 0, 1.1, 1.3), (side * 66, -36, 0.9, 0.7)], root=0)
    s.lock([(180, 74, 0.2, 2.4), (180, 46, 0.6, 2.4), (180, 22, 0.8, 1.8)], root=0.5)
    s.knot((0, -9.0, 38.4), 1.5, bias=-1.0)
    s.knot((2.2, -8.4, 38.8), 1.6, bias=0.1)
    s.knot((-2.2, -8.4, 38.8), 1.6, bias=0.1)
    return s


def sidetail():
    s = Style("female_sidetail")
    s.shell((0.8, 0.9, 0.9), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.7), (az, -22 if abs(az) > 120 else -8, 0.2, 1.8)])
    for drop, r in ((0, 1.9), (2.2, 1.8)):
        s.strand([(-4.8 + drop, -5.0, 33.6 - drop, r), (0.6 + drop * 0.6, -6.4, 32.0 - drop, r), (4.6, -5.0, 30.8 - drop * 0.6, r), (6.6, -1.6, 29.8, 1.6)], n=14, root=0.15)
    s.strand([(6.9, -0.4, 29.4, 1.4), (7.0, 0.6, 28.8, 1.4)], n=2, bias=-1.2)
    s.strand([(7.0, 1.8, 28.2, 2.0), (6.8, 3.6, 25.0, 2.5), (6.2, 4.6, 20.6, 2.2), (5.4, 4.6, 15.8, 0.6)], n=18, sway=0.6)
    for a0, a1, el in ((-20, 48, 12), (-28, 24, 18), (-34, -2, 22)):
        s.lock([(-38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(-44, 56, 0.4, 2.0), (-56, 24, 1.0, 1.8), (-66, -34, 0.8, 0.7)], root=0.2)
    return s


def hime():
    s = Style("female_hime", depth=0.26, turns=15)
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az in (180, 156, -156, 130, -130, 106, -106):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.4), (25, 6.3, 2.2), (17.0, 6.3, 2.0)], n=18, sway=0.7, root=0.25)
    for side in (1, -1):
        s.lock([(side * 30, 70, 0.2, 2.3), (side * 60, 40, 1.0, 2.4), (side * 68, 10, 1.3, 2.1), (side * 70, -32, 1.6, 1.8)], root=0.2)
    for az in (-44, -22, 0, 22, 44):
        s.lock([(az * 0.6, 72, 0.2, 2.4), (az, 46, 0.9, 2.5), (az, 27, 0.9, 2.2)], root=1.1)
    return s


def curls():
    s = Style("female_curls", depth=0.0, crease=0.12, cut=2)
    s.shell((0.8, 0.8, 0.9), HIGH)
    for el, n, turn in ((82, 1, 180), (54, 7, 0), (28, 11, 16), (4, 11, 0)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 50), (24, 48), (40, 24), (56, 14), (66, 0), (180, 0)], abs(az)):
                s.ball(az, el + (k % 2) * 6 - 3, 1.2 + k % 2 * 0.5, 2.7 + k % 3 * 0.2)
    for j, z in enumerate((31.6, 28.0, 24.4, 21.0)):
        for k in range(9):
            az = 64 + 232 / 8 * k + (j % 2) * 12 - 6
            if j == 3 and k in (0, 8):
                continue
            a, q = math.radians(az), 7.6 + (k + j) % 2 * 0.7
            s.knot((CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), z + (k % 2) * 1.2), 2.7 - j * 0.12, sway=0.15 + j * 0.15)
    return s


def spacebuns():
    s = Style("female_spacebuns", sharp=True)
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -18 if abs(az) > 120 else 4, 0.0, 1.5)])
    for side in (1, -1):
        s.strand([(side * 5.0, -1.8, 42.6, 2.2), (side * 5.6, -1.9, 43.6, 2.1)], n=2, bias=-1.2)
        s.knot((side * 6.9, -2.0, 45.6), 3.4)
        s.knot((side * 8.0, -0.8, 44.6), 2.4)
        s.lock([(side * 56, 34, 0.5, 1.5), (side * 66, 8, 0.8, 1.4), (side * 68, -30, 0.8, 0.7)], root=0)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    return s


def plait(style, spots, r, thin=0.1, sway=0.15):
    for k, (x, y, z) in enumerate(spots):
        size = r - k * thin
        style.knot((x + (0.5 if k % 2 else -0.5), y, z), size, bias=0.1, sway=k * sway)
        if k + 1 < len(spots):
            u, v, w = spots[k + 1]
            style.knot(((x + u) / 2, (y + v) / 2, (z + w) / 2), size * 0.68, bias=-0.8, sway=k * sway)


def braid():
    s = Style("female_braid", crease=0.2)
    s.shell((0.7, 0.8, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.6), (az * 1.0, -18 if abs(az) > 120 else 0, 0.1, 1.9)])
    plait(s, [(0, -8.2 - 0.25 * k, 32.6 - k * 3.0) for k in range(6)], 2.8, 0.14)
    s.strand([(0, -9.8, 15.2, 1.5), (0, -9.8, 12.6, 0.6)], n=3, sway=1.0)
    for a0, a1, el in ((20, -48, 12), (28, -24, 18), (34, 2, 22)):
        s.lock([(38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    for side in (1, -1):
        s.lock([(side * 46, 56, 0.4, 2.0), (side * 58, 24, 1.0, 1.8), (side * 66, -26, 0.8, 0.7)], root=0.2)
    return s


def coils():
    s = Style("female_coils", crease=0.2, cut=2)
    s.shell((0.5, 0.6, 0.7), HIGH)
    for az in BACK:
        s.lock([(az, 62, 0.0, 2.4), (az, 26, 0.0, 2.4), (az, -22 if abs(az) > 120 else 10, -0.3, 1.5)], root=1.1)
    for side in (1, -1):
        for k, az in enumerate((36, 56)):
            s.lock([(side * 6, 76 - k * 6, 0.4, 2.0), (side * az * 0.6, 56 - k * 6, 0.6, 2.1), (side * (az + 4), 28 - k * 6, 0.2, 1.8), (side * 82, 10, 0.0, 1.5)], n=14, root=1.1)
        s.strand([(side * 7.0, -0.6, 35.6, 2.9), (side * 8.4, -0.6, 35.6, 2.9)], n=2, bias=-1.3)
        s.knot((side * 10.4, -0.6, 35.6), 3.5, bias=0.1)
        s.knot((side * 12.4, -0.5, 35.7), 2.2, bias=-1.0)
        s.knot((side * 13.2, -0.5, 35.8), 1.6, bias=0.2)
    return s


def drills():
    s = Style("female_drills", crease=0.2)
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -14 if abs(az) > 120 else 6, 0.0, 1.7)])
    for side in (1, -1):
        s.strand([(side * 6.6, -1.8, 39.6, 1.7), (side * 8.2, -1.8, 39.8, 1.6)], n=2, bias=-1.2)
        for k in range(6):
            z, r = 39.0 - k * 3.1, 3.1 - k * 0.32
            s.knot((side * (10.2 + 0.1 * k) + (0.3 if k % 2 else -0.3), -1.8, z), r, bias=0.12, sway=k * 0.14)
            s.knot((side * (10.2 + 0.1 * k), -1.8, z - 1.6), r * 0.82, bias=-0.55, sway=k * 0.14)
    for az in (-44, -22, 0, 22, 44):
        s.lock([(az * 0.6, 72, 0.2, 2.4), (az, 46, 0.9, 2.5), (az, 26, 0.9, 2.1)], root=1.1)
    for side in (1, -1):
        s.lock([(side * 54, 40, 0.5, 1.8), (side * 64, 12, 0.9, 1.6), (side * 68, -22, 0.9, 0.8)], root=0)
    return s


def flip():
    s = Style("female_flip", sharp=True)
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az in (180, 154, -154, 128, -128, 102, -102, 78, -78):
        fall(s, az, [(39, 6.0, 2.5), (33, 6.3, 2.3), (29.0, 6.2, 2.0), (26.6, 8.0, 1.5), (27.4, 10.4, 0.5)], n=16, sway=0.3, root=0.3)
    for a0, a1, el in ((-20, 50, 12), (-28, 24, 18), (-34, -2, 22)):
        s.lock([(-38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(-44, 56, 0.4, 2.0), (-54, 30, 1.0, 1.9), (-62, -6, 0.8, 0.8)], root=0.2)
    return s


def lowbun():
    s = Style("female_lowbun", grain="comb", turns=4.5, depth=0.2)
    s.shell((0.6, 0.6, 0.6), HIGH, bias=-0.1)
    for side in (1, -1):
        for k, (a, el) in enumerate(((26, 50), (46, 32), (60, 14))):
            s.lock([(side * 5, 74 - k * 8, 0.3, 1.9), (side * a, el, 0.5, 2.1), (side * (a + 50), el * 0.4 - 4, 0.3, 2.2), (side * 166, -18 - k * 4, 0.4, 1.8)], n=18, root=0.1)
    s.lock([(180, 74, 0.2, 2.4), (180, 40, 0.5, 2.6), (180, 0, 0.5, 2.4)], root=1.1)
    s.strand([(0, -6.8, 31.4, 2.2), (0, -7.8, 31.0, 2.1)], n=2, bias=-1.2)
    s.knot((0, -9.8, 30.8), 3.3)
    s.knot((2.2, -9.0, 30.2), 2.3)
    s.knot((-2.2, -9.0, 30.2), 2.3)
    return s


def puffs():
    s = Style("female_puffs", grain="comb", turns=4.5, depth=0.1, crease=0.12, cut=2)
    s.shell((0.6, 0.6, 0.6), [(0, 40), (12, 34), (34, 26), (50, 20), (62, 10), (68, -16), (84, -18), (90, 2), (104, 4), (112, -22), (140, -38), (180, -42)], bias=-0.05)
    for side in (1, -1):
        s.strand([(side * 5.6, -1.6, 41.6, 2.2), (side * 6.8, -1.8, 42.4, 2.1)], n=2, bias=-1.2)
        for k, (x, y, z) in enumerate(((0, 0, 0), (2.4, 0.6, 0.4), (0.4, 0.4, 2.8), (-1.6, 0.8, 1.6), (0.8, 2.6, 0.2), (0.8, -2.6, 0.4), (1.2, 0.4, -2.6), (2.4, 1.6, 2.2), (2.2, -1.8, -1.6), (-0.6, -1.8, 2.2))):
            s.knot((side * (9.0 + x), -2.0 + y, 42.6 + z), 2.5 + k % 3 * 0.15, bias=0.1)
    return s


def hush():
    s = Style("female_hush", sharp=True)
    s.shell((0.9, 1.0, 1.1), NATURAL)
    for az in BACK + (80, -80):
        s.lock([(az, 64, 0.6, 2.8), (az, 30, 1.5, 2.9), (az, 2, 2.4, 1.0)])
    for az, tip in ((180, 17.6), (156, 18.6), (-156, 18.6), (130, 19.4), (-130, 19.4), (104, 20.6), (-104, 20.6), (80, 22.6), (-80, 22.6)):
        fall(s, az, [(36, 5.6, 2.2), (31, 5.9, 1.7), (26, 5.8, 1.4), (tip, 7.4, 0.5)], n=16, sway=0.7, root=0.2)
    for side in (1, -1):
        s.lock([(side * 6, 76, 0.5, 2.1), (side * 18, 50, 1.4, 2.3), (side * 38, 28, 1.4, 1.9), (side * 58, 8, 1.6, 0.6)], root=0.2)
        s.lock([(side * 20, 68, 0.5, 2.1), (side * 46, 44, 1.5, 2.3), (side * 62, 14, 1.5, 1.8), (side * 74, -16, 2.0, 0.6)], root=0.2)
    s.lock([(0, 70, 0.4, 2.0), (2, 46, 1.0, 1.9), (6, 22, 0.9, 0.5)], root=0.2)
    return s


def tassel():
    s = Style("female_tassel", depth=0.24, turns=15)
    s.shell((0.8, 0.9, 1.0), HIGH)
    crown(s, 0.3)
    for az in range(65, 296, 23):
        fall(s, az, [(39, 5.8, 2.5), (34, 6.8, 2.1), (30, 6.7, 1.9), (27.4, 7.0, 1.7)], n=16, sway=0.4, root=0.3)
    for side in (-1, 1):
        for k in range(2):
            s.lock([(side * 8, 78, 0.3, 2.2), (side * (30 + k * 22), 60, 0.8, 2.4),
                    (side * (53 + k * 22), 22, 0.9, 2.2), (side * (58 + k * 22), -12, 0.8, 1.8)], n=16, root=0.2)
    return s


def bubbles():
    s = Style("female_bubbles", depth=0.15, crease=0.15, cut=2)
    s.shell((0.8, 0.8, 0.9), NATURAL)
    crown(s, 0.2)
    fringe(s, ((42, 46, 12), (16, 18, 15), (-12, -12, 16), (-40, -44, 12)))
    for side in (-1, 1):
        s.strand([(side * 6.2, -3.2, 36, 1.8), (side * 9.6, -2.8, 34.8, 1.5)], n=4, bias=-1.1)
        for k, (x, y, z, r) in enumerate(((10.6, -2, 32, 3.5), (11.2, -1, 25.4, 3.1), (10.6, 0, 19.6, 2.6))):
            s.knot((side * x, y, z), r, bias=0.12, sway=0.25 * k)
            s.knot((side * x, y + 0.4, z - r), 1.5, bias=-1.1, sway=0.25 * k)
        s.strand([(side * 10.6, 0.4, 16, 1.6), (side * 9.4, 0.8, 13, 0.6)], n=5, sway=0.7)
    return s


def halo():
    s = Style("female_halo", depth=0.12, crease=0.15, cut=2)
    s.shell((0.7, 0.7, 0.8), HIGH, bias=-0.15)
    drawn(s, 168)
    for k in range(20):
        az = k * 18
        el = 24 + 34 * math.cos(math.radians(az))
        s.ball(az, el + (-4 if k % 2 else 4), 2.2, 2.3, bias=0.32 if k % 2 else 0.0)
    for side in (-1, 1):
        s.lock([(side * 48, 32, 0.4, 1.3), (side * 58, 8, 1.1, 1.4), (side * 62, -18, 1.3, 1.2),
                (side * 52, -38, 1.6, 0.7)], root=0)
    return s


def bowbun():
    s = Style("female_bowbun", depth=0.16, sharp=True, crease=0.2)
    s.shell((0.6, 0.7, 0.8), NATURAL)
    drawn(s, 116)
    fringe(s, ((52, 58, 6), (26, 34, 13), (0, 8, 15), (-26, -20, 14), (-52, -50, 9)))
    for side in (-1, 1):
        s.strand([(side * 0.8, -2.0, 46.2, 1.3), (side * 5.8, -2.6, 48.8, 2.1),
                  (side * 5.8, -2.6, 45.2, 2.1), (side * 1.2, -2.0, 46, 1.4)], n=16)
        s.lock([(side * 58, 44, 0.4, 1.6), (side * 64, 10, 1.0, 1.5), (side * 70, -36, 1.0, 0.7)], root=0.1)
        s.strand([(0, -3.6, 46, 1.2), (side * 4.6, -6.6, 42.4, 1.6), (side * 4.2, -8.6, 36, 0.7)])
    s.strand([(0, -1.6, 43.2, 1.6), (0, -1.6, 47.2, 1.8)], n=6, bias=-0.65)
    return s


def lowtails():
    s = Style("female_lowtails")
    s.shell((0.8, 0.9, 0.9), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.7), (az, -22 if abs(az) > 120 else -8, 0.2, 1.8)])
    for side in (1, -1):
        s.strand([(side * 1.0, -6.6, 31.4, 1.9), (side * 4.4, -5.2, 30.6, 1.9), (side * 6.6, -1.8, 30.0, 1.7)], n=10, root=0.15)
        s.strand([(side * 6.9, -0.6, 29.6, 1.4), (side * 7.0, 0.4, 29.0, 1.4)], n=2, bias=-1.2)
        s.strand([(side * 7.0, 1.6, 28.4, 2.0), (side * 6.9, 3.4, 25.0, 2.5), (side * 6.4, 4.4, 20.4, 2.2), (side * 5.6, 4.4, 15.4, 0.6)], n=18, sway=0.6)
        s.lock([(side * 56, 34, 0.5, 1.5), (side * 66, 8, 0.8, 1.4), (side * 68, -30, 0.8, 0.7)], root=0)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    return s


def sidebraid():
    s = Style("female_sidebraid", crease=0.2)
    s.shell((0.8, 0.9, 0.9), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.7), (az, -22 if abs(az) > 120 else -8, 0.2, 1.8)])
    for drop, r in ((0, 1.9), (2.2, 1.8)):
        s.strand([(4.8 - drop, -5.0, 33.6 - drop, r), (-0.6 - drop * 0.6, -6.4, 32.0 - drop, r), (-4.6, -5.0, 30.8 - drop * 0.6, r), (-6.6, -1.6, 29.8, 1.6)], n=14, root=0.15)
    plait(s, [(-7.0, 1.2, 28.4), (-6.9, 3.2, 25.6), (-6.6, 4.2, 22.8), (-6.3, 4.6, 20.0), (-6.0, 4.6, 17.2)], 2.4, 0.12)
    s.strand([(-5.8, 4.6, 15.2, 1.4), (-5.6, 4.4, 12.8, 0.6)], n=3, sway=0.8)
    for a0, a1, el in ((20, -48, 12), (28, -24, 18), (34, 2, 22)):
        s.lock([(38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(44, 56, 0.4, 2.0), (56, 24, 1.0, 1.8), (66, -34, 0.8, 0.7)], root=0.2)
    return s


def afro():
    s = Style("female_afro", depth=0.0, crease=0.5)
    s.shell((0.8, 0.8, 0.8), NATURAL)
    for el, n, turn in ((86, 1, 180), (60, 7, 0), (36, 12, 15), (12, 14, 0), (-10, 14, 13), (-30, 12, 0)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 44), (40, 42), (54, 30), (74, 16), (86, -6), (100, -34), (180, -36)], abs(az)):
                s.ball(az, el, 3.0, 3.6 if abs(az) > 80 or el > 50 else 3.0)
    return s


def halfbun():
    s = Style("female_halfbun", sharp=True)
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az, tip in ((180, 17.8), (156, 18.2), (-156, 18.2), (130, 19.2), (-130, 19.2), (106, 20.8), (-106, 20.8)):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.3), (25, 6.3, 2.0), (tip, 6.2, 1.0)], n=18, sway=0.8, root=0.25)
    for az in (86, -86):
        fall(s, az, [(39, 6.0, 2.3), (33, 6.6, 2.1), (27, 6.3, 1.8), (22.0, 6.2, 0.8)], n=16, sway=0.6, root=0.2)
    s.strand([(0, -1.2, 43.6, 2.3), (0, -1.3, 44.4, 2.3)], n=2, bias=-1.2)
    s.knot((0, -1.4, 47.0), 3.3)
    s.knot((1.4, -0.4, 46.2), 2.3)
    s.knot((-1.4, -2.6, 46.0), 2.3)
    fringe(s, ((48, 52, 11), (24, 28, 14), (0, 4, 16), (-24, -22, 14), (-48, -46, 11)))
    return s


def apple():
    s = Style("female_apple", grain="comb", turns=4.5, depth=0.2, sharp=True)
    s.shell((0.7, 0.7, 0.7), HIGH, bias=-0.1)
    for x, start in ((-4.6, 48), (-2.4, 58), (0, 62), (2.4, 58), (4.6, 48)):
        s.comb([(x, start, -0.7, 1.7), (x * 0.8, start + 14, 0.5, 2.1), (x * 0.3, 84, 0.4, 2.0)], n=12)
    crown(s)
    for az in BACK + (76, -76):
        fall(s, az, [(39, 6.0, 2.4), (34, 6.6, 2.4), (30.6, 6.4, 2.2), (28.8, 5.4, 1.5)], n=12, sway=0.2, root=0.3)
    s.strand([(0, 1.2, 43.4, 1.3), (0, 1.3, 45.6, 1.2)], n=4, bias=-1.2, hat=False)
    for x, y, z in ((0, 1.4, 51.0), (-4.8, 1.0, 49.2), (4.8, 1.0, 49.2), (-2.4, 4.6, 49.6), (2.6, -2.4, 50.0)):
        s.strand([(0, 1.4, 46.2, 1.3), (x * 0.45, 1.4 + (y - 1.4) * 0.45, 46.2 + (z - 46.2) * 0.7, 1.5), (x, y, z, 0.5)], n=10, sway=0.5, hat=False)
    return s


def asym():
    s = Style("female_asym")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az, tip in ((74, 23.4), (98, 24.2), (124, 25.4), (152, 26.8), (180, 28.2), (-152, 29.6), (-124, 30.6), (-98, 31.2), (-74, 31.4)):
        fall(s, az, [(39, 6.0, 2.4), (34, 6.6, 2.4), ((34 + tip) / 2, 6.6, 2.2), (tip + 1.6, 6.2, 1.9), (tip, 5.4, 1.2)], n=16, sway=0.3, root=0.3)
    for a0, a1, el in ((-20, 48, 12), (-28, 24, 18), (-34, -2, 22)):
        s.lock([(-38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(-44, 56, 0.4, 2.0), (-56, 24, 1.0, 1.8), (-66, -24, 0.8, 0.7)], root=0.2)
    return s


def sidepony():
    s = Style("female_sidepony")
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -14 if abs(az) > 120 else 6, 0.0, 1.7)])
    s.strand([(6.6, -2.0, 40.6, 1.7), (8.0, -2.2, 41.2, 1.6)], n=2, bias=-1.2)
    s.strand([(8.8, -2.2, 41.6, 2.2), (11.0, -2.2, 39.4, 2.8), (11.8, -1.8, 33.6, 2.8), (11.0, -1.4, 27.4, 2.2), (10.0, -1.2, 21.0, 0.6)], n=20, sway=1.0)
    for a0, a1, el in ((-20, 48, 12), (-28, 24, 18), (-34, -2, 22)):
        s.lock([(-38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(-44, 56, 0.4, 2.0), (-56, 24, 1.0, 1.8), (-66, -30, 0.8, 0.7)], root=0.2)
    s.lock([(56, 34, 0.5, 1.5), (66, 8, 0.8, 1.4), (68, -30, 0.8, 0.7)], root=0)
    return s


def boxbraids():
    s = Style("female_boxbraids", depth=0.0, crease=0.1, cut=2)
    s.shell((0.6, 0.6, 0.6), HIGH, bias=-0.5)
    for k, az in enumerate((180, 156, -156, 132, -132, 108, -108, 86, -86, 66, -66)):
        a, tip = math.radians(az), (17.0, 18.6, 16.2)[k % 3] + (3.0 if abs(az) < 100 else 0)
        spots = [on_head(az, 70, 0.5), on_head(az, 44, 1.1), on_head(az, 18, 1.2)]
        spots += [(CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), z) for z, q in ((33, 7.6), (26, 7.4), (tip, 7.2))]
        s.strand([q + (r,) for q, r in zip(spots, (1.2, 1.5, 1.5, 1.4, 1.3, 1.2))], n=26, sway=0.7)
        s.knot((CENTER[0] + 7.2 * math.sin(a), CENTER[1] + 7.2 * math.cos(a), tip - 0.6), 1.6, bias=0.35, sway=0.7)
    for x, start in ((-4.6, 50), (4.6, 50), (-1.6, 58), (1.6, 58)):
        s.comb([(x, start, -0.2, 1.5), (x, start + 24, 1.2, 1.7), (x, 124, 1.2, 1.7), (x, 160, 1.0, 1.6)], n=16)
    return s


def wavybob():
    s = Style("female_wavybob")
    s.shell((1.0, 1.0, 1.1), HIGH)
    crown(s, 0.8)
    for k, az in enumerate((180, 152, -152, 124, -124, 98, -98, 76, -76)):
        fall(s, az, [(38 - i * 2.6, 6.6 + 1.3 * math.sin(i * 1.7 + k) + i * 0.3, 2.7 - i * 0.12) for i in range(5)], n=16, sway=0.4, root=0.2)
    for side in (1, -1):
        for k, az in enumerate((46, 70)):
            s.lock([(side * 8, 76 - k * 6, 0.9, 2.2), (side * az * 0.6, 56 - k * 6, 1.6, 2.4), (side * (az + 6), 26, 1.3, 2.1), (side * (az + 22), -4, 1.2, 1.9)], n=14, root=0.15)
    return s


def parted():
    s = Style("female_parted")
    s.shell((0.9, 1.0, 1.0), HIGH)
    crown(s, 0.6)
    for az, tip in ((180, 16.4), (156, 16.8), (-156, 16.8), (130, 17.8), (-130, 17.8), (106, 19.6), (-106, 19.6)):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.3), (25, 6.3, 2.0), (tip, 6.2, 1.0)], n=18, sway=0.8, root=0.25)
    for side in (1, -1):
        for k, az in enumerate((44, 66)):
            s.lock([(side * 6, 78 - k * 6, 0.8, 2.2), (side * az * 0.6, 58 - k * 6, 1.5, 2.4), (side * (az + 8), 26, 1.2, 2.1), (side * (az + 20), -6, 1.0, 1.9)], n=14, root=0.15)
        fall(s, side * 80, [(35, 7.0, 2.0), (30, 7.2, 2.0), (25, 6.8, 1.8), (19.5, 6.4, 0.8)], n=18, sway=0.5)
    return s


def lowpony():
    s = Style("female_lowpony", grain="comb", turns=4.5, depth=0.2)
    s.shell((0.6, 0.6, 0.6), NATURAL, bias=-0.1)
    drawn(s, 200)
    s.strand([(0, -6.8, 31.8, 1.8), (0, -7.8, 31.2, 1.7)], n=2, bias=-1.2)
    s.strand([(0, -8.6, 30.8, 2.3), (0, -10.0, 27.0, 2.9), (0, -10.2, 21.0, 2.7), (0, -9.8, 15.0, 2.0), (0, -9.4, 10.6, 0.6)], n=20, sway=1.0)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    for side in (1, -1):
        s.lock([(side * 58, 34, 0.5, 1.5), (side * 68, 8, 0.8, 1.4), (side * 70, -34, 0.8, 0.7)], root=0)
    return s


def curlypony():
    s = Style("female_curlypony", grain="comb", turns=4.5, depth=0.15, crease=0.12, cut=2)
    s.shell((0.6, 0.6, 0.6), NATURAL, bias=-0.1)
    drawn(s, 140)
    s.strand([(0, -6.4, 42.6, 1.7), (0, -7.8, 43.6, 1.6)], n=2, bias=-1.2)
    for k, (x, y, z, r) in enumerate(((0, -9.8, 44.2, 2.7), (1.6, -11.6, 42.0, 2.8), (-1.6, -12.0, 40.2, 2.9), (1.4, -12.6, 37.6, 3.0),
                                      (-1.4, -12.4, 35.2, 2.9), (1.2, -12.0, 32.6, 2.7), (-1.0, -11.4, 30.2, 2.4), (0.4, -10.8, 28.0, 1.9))):
        s.knot((x, y, z), r, bias=0.1 if k % 2 else 0.0, sway=k * 0.14)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    for side in (1, -1):
        s.lock([(side * 58, 34, 0.5, 1.5), (side * 68, 8, 0.8, 1.4), (side * 70, -34, 0.8, 0.7)], root=0)
    return s


def permbob():
    s = Style("female_permbob", depth=0.0, crease=0.12, cut=2)
    s.shell((0.8, 0.8, 0.9), NATURAL)
    for el, n, turn in ((82, 1, 180), (54, 7, 0), (28, 11, 16), (4, 11, 0), (-20, 11, 16)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 24), (40, 24), (56, 14), (66, -24), (180, -24)], abs(az)):
                s.ball(az, el + (k % 2) * 6 - 3, 1.2 + k % 2 * 0.5, 2.7 + k % 3 * 0.2)
    for k in range(9):
        a, q = math.radians(64 + 232 / 8 * k), 7.8 + k % 2 * 0.6
        s.knot((CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), 29.6 + (k % 2) * 1.0), 2.7, sway=0.15)
    return s


def sidebun():
    s = Style("female_sidebun", sharp=True)
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -18 if abs(az) > 120 else 4, 0.0, 1.5)])
    s.strand([(-5.0, -1.8, 42.6, 2.3), (-5.7, -1.9, 43.6, 2.2)], n=2, bias=-1.2)
    s.knot((-7.2, -2.0, 45.8), 3.7)
    s.knot((-8.6, -0.8, 44.6), 2.6)
    s.knot((-6.2, -3.4, 46.6), 2.4)
    for a0, a1, el in ((20, -48, 12), (28, -24, 18), (34, 2, 22)):
        s.lock([(38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(44, 56, 0.4, 2.0), (56, 24, 1.0, 1.8), (66, -30, 0.8, 0.7)], root=0.2)
    s.lock([(-56, 34, 0.5, 1.5), (-66, 8, 0.8, 1.4), (-68, -30, 0.8, 0.7)], root=0)
    return s


def verylong():
    s = Style("female_verylong")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    crown(s)
    for az, tip in ((180, 8.6), (156, 9.2), (-156, 9.2), (130, 10.6), (-130, 10.6), (106, 13.0), (-106, 13.0)):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.3), (25, 6.4, 2.1), (17, 6.4, 1.9), (tip, 6.0, 0.9)], n=24, sway=0.9, root=0.2)
    for az in (86, -86):
        fall(s, az, [(39, 6.0, 2.3), (33, 6.5, 2.1), (26, 6.2, 1.8), (18.5, 6.2, 0.8)], n=16, sway=0.6, root=0.2)
    for a0, a1, el in ((20, -48, 12), (28, -24, 18), (34, 2, 22)):
        s.lock([(38, 74, 0.3, 2.2), (a0, 52, 1.1, 2.5), ((a0 + a1) / 2, el + 18, 1.1, 2.2), (a1, el, 0.8, 0.6)], root=0.25)
    s.lock([(44, 56, 0.4, 2.0), (56, 24, 1.0, 1.8), (66, -26, 0.8, 0.7)], root=0.2)
    return s


def wolf():
    s = Style("female_wolf", sharp=True)
    s.shell((1.0, 1.1, 1.2), NATURAL)
    for az in BACK + (78, -78):
        s.lock([(az, 64, 0.7, 2.9), (az, 32, 1.7, 3.0), (az, 6, 2.6, 1.0)])
    for az, tip in ((180, 24.0), (154, 24.4), (-154, 24.4), (128, 25.2), (-128, 25.2), (104, 26.2), (-104, 26.2)):
        fall(s, az, [(35, 5.6, 2.0), (31, 5.8, 1.6), (28, 6.2, 1.3), (tip, 8.6, 0.5)], n=14, sway=0.5, root=0.2)
    for a0, a1, el in ((50, 62, -4), (28, 36, 10), (6, 12, 14), (-16, -10, 14), (-38, -36, 10), (-58, -66, -4)):
        s.lock([(a0 * 0.6, 72, 0.3, 2.4), (a0, 44, 1.2, 2.6), (a1 - 3, el + 14, 1.0, 1.7), (a1 + 3, el, 1.5, 0.4)])
    return s


def pigtails():
    s = Style("female_pigtails", sharp=True)
    s.shell((0.7, 0.7, 0.8), NATURAL)
    for az in BACK:
        s.lock([(az, 62, 0.2, 2.5), (az, 26, 0.3, 2.6), (az, -18 if abs(az) > 120 else 4, 0.0, 1.5)])
    for side in (1, -1):
        s.strand([(side * 6.4, -3.0, 33.0, 1.7), (side * 7.8, -3.0, 32.8, 1.6)], n=2, bias=-1.2)
        for x, y, z in ((12.6, -2.4, 28.4), (11.0, -4.2, 27.4), (11.6, -0.8, 27.8)):
            s.strand([(side * 8.6, -3.0, 32.6, 1.9), (side * (8.6 + (x - 8.6) * 0.55), -3.0 + (y + 3.0) * 0.5, 32.6 + (z - 32.6) * 0.4, 2.1), (side * x, y, z, 0.5)], n=10, sway=0.4)
        s.lock([(side * 56, 34, 0.5, 1.5), (side * 66, 8, 0.8, 1.4), (side * 68, -30, 0.8, 0.7)], root=0)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    return s


def aline():
    s = Style("female_aline", depth=0.24, turns=15)
    s.shell((0.8, 0.9, 1.0), HIGH)
    crown(s, 0.3)
    for az in (180, 156, -156, 132, -132, 108, -108, 86, -86, 66, -66):
        tip = between([(66, 23.6), (86, 25.0), (108, 27.6), (132, 30.0), (156, 31.6), (180, 32.2)], abs(az))
        fall(s, az, [(39, 5.8, 2.5), (34, 6.8, 2.2), ((34 + tip) / 2, 6.8, 2.0), (tip, 6.6, 1.6)], n=16, sway=0.3, root=0.3)
    for side in (-1, 1):
        for k in range(2):
            s.lock([(side * 8, 78, 0.3, 2.2), (side * (30 + k * 22), 60, 0.8, 2.4),
                    (side * (53 + k * 22), 22, 0.9, 2.2), (side * (58 + k * 22), -12, 0.8, 1.8)], n=16, root=0.2)
    return s


def braidtail():
    s = Style("female_braidtail", grain="comb", turns=4.5, depth=0.24, crease=0.2)
    s.shell((0.6, 0.6, 0.6), NATURAL, bias=-0.1)
    drawn(s, 140)
    s.strand([(0, -6.4, 42.6, 1.7), (0, -7.8, 43.6, 1.6)], n=2, bias=-1.2)
    plait(s, [(0, -9.4, 43.6), (0, -11.4, 41.4), (0, -12.2, 38.4), (0, -12.2, 35.2), (0, -11.8, 32.0), (0, -11.2, 28.8), (0, -10.6, 25.6), (0, -10.0, 22.4)], 2.6, 0.1, 0.14)
    s.strand([(0, -9.8, 20.4, 1.5), (0, -9.6, 17.6, 0.6)], n=3, sway=1.1)
    fringe(s, ((44, 50, 10), (20, 26, 14), (-4, 2, 16), (-28, -26, 14), (-50, -50, 10)))
    for side in (1, -1):
        s.lock([(side * 58, 34, 0.5, 1.5), (side * 68, 8, 0.8, 1.4), (side * 70, -34, 0.8, 0.7)], root=0)
    return s


def twist():
    s = Style("female_twist", grain="comb", turns=4.5, depth=0.22, sharp=True)
    s.shell((0.6, 0.6, 0.6), NATURAL, bias=-0.1)
    drawn(s, 150)
    s.strand([(0, -8.0, 33.0, 2.0), (0.6, -8.8, 36.5, 2.4), (-0.4, -8.8, 40.0, 2.4), (0, -7.6, 43.0, 2.0)], n=12, bias=0.1)
    for x, y, z in ((0, -7.0, 49.8), (-6.2, -7.6, 47.2), (6.2, -7.6, 47.2), (-3.4, -9.6, 49.2), (3.4, -6.0, 49.2), (-1.2, -11.2, 47.6)):
        s.strand([(0, -7.4, 43.6, 1.7), (x * 0.45, -7.4 + (y + 7.4) * 0.45, 43.6 + (z - 43.6) * 0.6, 1.7), (x, y, z, 0.5)], n=10, sway=0.4, hat=False)
    for side in (1, -1):
        s.lock([(side * 10, 60, 0.3, 1.6), (side * 34, 40, 1.0, 1.9), (side * 52, 18, 1.1, 1.6), (side * 64, -30, 0.9, 0.7)], root=0)
    return s


STYLES = (pixie, bob, straight, wave, ponytail, twintail, braids, bun, halfup, sidetail,
          hime, curls, spacebuns, braid, coils, drills, flip, lowbun, puffs, hush,
          tassel, bubbles, halo, bowbun, lowtails, sidebraid, afro, halfbun, apple, asym,
          sidepony, boxbraids, wavybob, parted, lowpony, curlypony, permbob, sidebun, verylong, wolf,
          pigtails, aline, braidtail, twist)
