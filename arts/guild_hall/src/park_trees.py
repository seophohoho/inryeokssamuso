import math

from park_ray import RAMPS, Scene, noise, soften, tone

SUN = (-0.52, -0.66, 0.54)
LEAF = ((" ab ", "abbc", "bbcd", " cd "), (" aab ", "abbbc", " bccd"), ("ab ", "abc", " cd"))
PETAL = ((" ab ", "abab", "bacb", " bc "), ("aab", "bab", " bc"), (" a ", "abb", "bc "))
NEEDLE = (("a a a", "abab ", " bcbc"), (" a a", "abab", "bcb "), ("a a ", " bab", "bcbc"))


class Tree:
    def __init__(self, wide, tall):
        self.s = Scene(wide, tall)
        self.w, self.h = wide, tall
        self.x, self.y = wide / 2, tall - 16

    def trunk(self, spots, ramp="bark", seed=1, base=2.6):
        for (x0, y0, r0), (x1, y1, r1) in zip(spots, spots[1:]):
            steps = max(1, int(math.hypot(x1 - x0, y1 - y0) * 2))
            for i in range(steps + 1):
                t = i / steps
                x, y, r = self.x + x0 + (x1 - x0) * t, self.y - y0 - (y1 - y0) * t, r0 + (r1 - r0) * t
                for u in range(math.floor(x - r), math.ceil(x + r) + 1):
                    side = (u + 0.5 - x) / max(r, 0.6)
                    if abs(side) > 1:
                        continue
                    k = base - side * 1.5 + (noise(u, int(y) // 3, seed) - 0.5) * 1.5
                    self.s.put(u, y, tone(ramp, k))
        return self

    def roots(self, r, ramp="bark"):
        for i, (dx, dy) in enumerate(((-1.7, 0.1), (-0.9, 0.55), (0.3, 0.75), (1.1, 0.45), (1.7, 0.05))):
            for k in range(6):
                t = k / 5
                x, y = self.x + dx * r * t, self.y + dy * r * t + 1
                self.s.put(x, y - (1 - t) * 2, tone(ramp, 2.8 - (dx > 0) - t))
                self.s.put(x, y - (1 - t) * 2 + 1, tone(ramp, 1))
        return self

    def tuft(self, x, y, ramp, k, stamp):
        for j, row in enumerate(stamp):
            for i, ch in enumerate(row):
                if ch != " ":
                    self.s.put(x + i - len(row) // 2, y + j - len(stamp) // 2, tone(ramp, k + {"a": 1, "b": 0, "c": -1, "d": -2}[ch]))

    def crown(self, blobs, ramp, stamps=LEAF, seed=1, base=3.0, reach=2.3, gap=3.2, flat=1.0, sparkle=0.0, low=1):
        top, bottom = min(y - r for _, y, r in blobs), max(y + r for _, y, r in blobs)
        left, right = min(x - r for x, _, r in blobs), max(x + r for x, _, r in blobs)
        for n, (bx, by, r) in enumerate(blobs):
            tall = r * flat
            for y in range(int(-tall), int(tall) + 1):
                half = r * math.sqrt(max(0, 1 - (y / tall) ** 2))
                for x in range(int(-half) + 1, int(half)):
                    self.s.put(self.x + bx + x, self.y + by + y, tone(ramp, low))
            marks = []
            rows = int(tall * 2 / gap) + 1
            for j in range(rows + 1):
                for i in range(int(r * 2 / gap) + 2):
                    x = -r + (i + (j % 2) / 2) * gap + (noise(i, j, seed + n * 7) - 0.5) * gap
                    y = -tall + j * gap + (noise(i, j, seed + n * 7 + 1) - 0.5) * gap
                    u, v = x / r, y / tall
                    far = u * u + v * v
                    if far > 1.04:
                        continue
                    z = math.sqrt(max(0, 1 - far))
                    glow = u * SUN[0] + v * SUN[1] + z * SUN[2]
                    whole = (bottom - (by + y)) / (bottom - top) - 0.5 - ((bx + x - left) / (right - left) - 0.5) * 0.5
                    marks.append((glow + whole * 0.75 + (noise(i, j, seed + n * 7 + 2) - 0.5) * 0.55, x, y, noise(i, j, seed + n + 3)))
            for glow, x, y, dice in sorted(marks):
                k = max(low, base + (glow - 0.32) * reach)
                self.tuft(self.x + bx + x, self.y + by + y, ramp, k, stamps[int(dice * len(stamps))])
                if sparkle and noise(x * 9, y * 9, seed) < sparkle:
                    self.s.put(self.x + bx + x, self.y + by + y, tone(ramp, k + 2))
        return self

    def strands(self, spots, ramp, seed=1, base=3.2):
        for n, (x, y, length, lean) in enumerate(spots):
            glow = 0.9 - (x / (self.w * 0.42)) * 0.9 + (noise(n, 1, seed) - 0.5) * 1.4
            for k in range(int(length)):
                t = k / length
                u = self.x + x + lean * math.sin(t * 1.6) * 6 + math.sin(k * 0.21 + n) * 0.8
                v = self.y + y + k
                tint = base + glow - t * 0.5 + (k % 4 < 2) * 0.7
                self.s.put(u, v, tone(ramp, tint))
                if k % 4 == 0 and t < 0.93:
                    self.s.put(u - 1, v + 1, tone(ramp, tint + 0.5))
                if k % 4 == 2 and t < 0.9:
                    self.s.put(u + 1, v + 1, tone(ramp, tint - 1))
        return self

    def done(self):
        self.s.halo(soften)
        return self.s.image()


def ring(seed, count, wide, tall, up, r0, r1, core=()):
    out = []
    for k in range(count):
        ang = math.tau * k / count + noise(k, 1, seed) * 0.5
        r = r0 + (r1 - r0) * noise(k, 2, seed)
        out.append((math.cos(ang) * wide, -up + math.sin(ang) * tall, r))
    out += [(x, -up + y, r) for x, y, r in core]
    return sorted(out, key=lambda q: q[1] * 0.35 + (abs(q[0]) < wide * 0.6) * 9 - q[2] * 0.1)


def zelkova(seed):
    t = Tree(172, 190).roots(9)
    t.trunk([(0, -1, 8), (1, 22, 6.2), (0, 52, 5)], seed=seed)
    for x, y in ((-34, 92), (-15, 104), (14, 106), (36, 90)):
        t.trunk([(x * 0.04, 42, 4), (x * 0.5, 68, 3), (x, y, 1.6)], seed=seed + x)
    blobs = ring(seed, 9, 46, 27, 104, 21, 27, ((-16, -14, 28), (20, -10, 27), (0, 8, 28), (-4, -30, 22)))
    return t.crown(blobs, "leaf", seed=seed).done()


def linden(seed):
    t = Tree(124, 164).roots(6)
    t.trunk([(0, -1, 5.4), (-1, 24, 4.2), (0, 60, 3.4)], seed=seed)
    for x, y in ((-20, 84), (18, 88)):
        t.trunk([(0, 46, 2.8), (x, y, 1.4)], seed=seed + x)
    blobs = ring(seed, 7, 29, 32, 92, 16, 21, ((-8, -14, 22), (9, -4, 22), (0, 14, 21), (0, -32, 17)))
    return t.crown(blobs, "leaf", seed=seed, base=3.7).done()


def cherry(seed):
    t = Tree(164, 158).roots(7)
    bend = 4 if seed % 2 else -4
    t.trunk([(0, -1, 6.4), (bend, 18, 5), (-bend * 0.5, 44, 4)], seed=seed, base=1.9)
    for x, y in ((-46, 74), (-20, 86), (16, 88), (44, 76)):
        t.trunk([(-bend * 0.4, 36, 3.6), (x * 0.45, 60, 2.6), (x, y, 1.3)], seed=seed + x, base=1.9)
    blobs = ring(seed, 10, 48, 20, 84, 16, 22, ((-20, -10, 23), (22, -8, 23), (0, -20, 22), (0, 6, 21)))
    t.crown(blobs, "bloom", PETAL, seed=seed, base=3.3, reach=2.6, gap=3.0, sparkle=0.1)
    return t.done()


def willow(seed):
    t = Tree(176, 184).roots(8)
    t.trunk([(0, -1, 7.4), (-3, 26, 5.8), (2, 60, 4.8), (0, 92, 3.4)], seed=seed)
    for x, y in ((-40, 118), (-18, 128), (20, 128), (42, 116)):
        t.trunk([(1, 66, 3.6), (x * 0.5, 100, 2.6), (x, y, 1.4)], seed=seed + x)
    back = [((k / 23 - 0.5) * 112, -124 + abs(k / 23 - 0.5) * 36 + noise(k, 5, seed) * 8, 54 + noise(k, 1, seed) * 36, (k / 23 - 0.5) * 1.2) for k in range(24)]
    t.strands(back, "willow", seed, 1.6)
    blobs = ring(seed, 8, 46, 14, 122, 15, 20, ((-14, -8, 20), (16, -8, 20), (0, 4, 19)))
    t.crown(blobs, "willow", seed=seed, base=3.4, reach=2.2)
    front = []
    for k in range(58):
        x = (noise(k, 2, seed) - 0.5) * 120
        lift = 1 - (x / 66) ** 2
        front.append((x, -116 - lift * 16 + noise(k, 3, seed) * 26, 44 + noise(k, 4, seed) * 44, x / 90))
    t.strands(sorted(front, key=lambda q: q[1]), "willow", seed + 9, 3.0)
    return t.done()


def pine(seed):
    side = 1 if seed % 2 else -1
    t = Tree(152, 172).roots(7)
    path = [(0, -1, 6.4), (side * 7, 24, 5.2), (side * -5, 52, 4.4), (side * 6, 84, 3.4), (side * 1, 116, 2.2)]
    t.trunk(path, "bark", seed, 3.1)
    limbs = ((side * -5, 52, side * -40, 62), (side * 0, 66, side * 38, 74), (side * 6, 84, side * -26, 92), (side * 5, 90, side * 28, 102))
    for x0, y0, x1, y1 in limbs:
        t.trunk([(x0, y0, 2.8), ((x0 + x1) / 2, (y0 + y1) / 2 - 2, 2.2), (x1, y1, 1.4)], "bark", seed + int(x1), 2.8)
    for x, y, r in ((side * -42, 68, 23), (side * 40, 80, 24), (side * -26, 98, 22), (side * 26, 108, 21), (side * -2, 124, 24)):
        t.crown([(x - r * 0.45, -y + 3, r * 0.62), (x + r * 0.5, -y + 3, r * 0.6), (x, -y, r * 0.8)], "pine", NEEDLE, seed + int(x), 3.4, 2.7, 3.0, 0.52)
    return t.done()


def maple(seed):
    t = Tree(140, 150).roots(6)
    t.trunk([(0, -1, 5.4), (-2, 22, 4.4), (1, 48, 3.6)], seed=seed)
    for x, y in ((-34, 76), (-12, 86), (16, 86), (34, 74)):
        t.trunk([(0, 40, 3), (x * 0.5, 60, 2.2), (x, y, 1.2)], seed=seed + x)
    blobs = ring(seed, 8, 38, 22, 82, 15, 20, ((-14, -10, 21), (16, -8, 21), (0, 6, 21), (0, -22, 17)))
    return t.crown(blobs, "red", seed=seed, base=3.0, reach=2.2, sparkle=0.06).done()


def bush(ramp, seed, wide=26, buds=None):
    t = Tree(64, 52)
    blobs = [(-wide * 0.42, -8, 10), (wide * 0.42, -8, 10), (0, -13, 12), (-wide * 0.16, -7, 11), (wide * 0.2, -6, 10)]
    t.crown(blobs, "leaf" if buds else ramp, seed=seed, base=3.0, reach=2.1, gap=3)
    if buds:
        for k in range(46):
            x, y = (noise(k, 1, seed) - 0.5) * wide * 1.5, -3 - noise(k, 2, seed) * 20
            if t.s.col[int(t.y + y) * t.w + int(t.x + x)] is None:
                continue
            k0 = 2.6 + (noise(k, 3, seed) - 0.3) * 2 - x / wide
            for dx, dy, up in ((0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 1), (0, -1, 1)):
                t.s.put(t.x + x + dx, t.y + y + dy, tone(buds, k0 + up))
    return t.done()


def reeds(seed, cattail=True):
    t = Tree(64, 70)
    blades = []
    for k in range(17):
        x = (noise(k, 1, seed) - 0.5) * 34
        blades.append((noise(k, 2, seed) * 8, x, 22 + noise(k, 3, seed) * 22, (noise(k, 4, seed) - 0.5) * 14, k))
    for d, x, tall, lean, k in sorted(blades):
        for i in range(int(tall)):
            p = i / tall
            u, v = x + lean * p * p, d - 5 - i
            c = 1.2 + p * 2.6 - x / 30
            t.s.put(t.x + u, t.y + v, tone("reed", c))
            if p < 0.72:
                t.s.put(t.x + u + 1, t.y + v, tone("reed", c - 1))
        if cattail and k % 4 == 0:
            for i in range(8):
                for w in (0, 1, 2):
                    t.s.put(t.x + x + lean + w - 1, t.y + d - 5 - tall + i, tone("bark", 3.4 - w))
            t.s.put(t.x + x + lean, t.y + d - 6 - tall, tone("reed", 4))
    return t.done()


def irises(seed):
    t = Tree(64, 60)
    for k in range(13):
        x, d, tall = (noise(k, 1, seed) - 0.5) * 32, noise(k, 2, seed) * 8, 15 + noise(k, 3, seed) * 14
        lean = (noise(k, 4, seed) - 0.5) * 9
        for i in range(int(tall)):
            p = i / tall
            t.s.put(t.x + x + lean * p * p, t.y + d - 5 - i, tone("leaf", 1.6 + p * 2.8))
            t.s.put(t.x + x + lean * p * p + 1, t.y + d - 5 - i, tone("leaf", 1 + p * 2))
        if k % 2:
            u, v = int(t.x + x + lean), int(t.y + d - 6 - tall)
            for j, row in enumerate((" c ", "bcb", "bdb", "a a")):
                for i, ch in enumerate(row):
                    if ch != " ":
                        t.s.put(u + i - 1, v + j - 2, ("gold", 3) if ch == "d" else ("iris", "abc".index(ch) + 1))
    return t.done()


def boulder(seed, size):
    t = Tree(64, 56)
    lumps = {0: ((0, 0, 15, 12), (-13, 4, 8, 6)), 1: ((-5, 0, 12, 9), (10, 3, 9, 7)), 2: ((0, 2, 10, 7),)}[size]
    for n, (cx, cy, rx, ry) in enumerate(lumps):
        for y in range(-ry, 4):
            for x in range(-rx, rx + 1):
                edge = 1 - 0.13 * noise(int(math.atan2(y, x) * 2.2 + 9), n, seed)
                u, v = x / rx, (y / ry if y < 0 else y / 5)
                if u * u + v * v > edge:
                    continue
                facet = noise((x + y) // 6 + 20, (x - y * 2) // 9 + 20, seed)
                k = 4.1 - u * 1.3 - (v if y < 0 else v * 1.6 + 0.4) * 1.5 + (facet - 0.5) * 1.8
                name = "stone"
                if y < -ry * 0.45 and noise(x // 3, y // 2, seed + 3) < 0.4:
                    name, k = "grass", k * 0.62
                t.s.put(t.x + cx + x, t.y + cy + y - 2, tone(name, min(k, 6)))
    return t.done()


TREES = {
    "zelkova_0": (lambda: zelkova(3), 34), "zelkova_1": (lambda: zelkova(12), 34), "linden_0": (lambda: linden(5), 24), "linden_1": (lambda: linden(21), 24),
    "cherry_0": (lambda: cherry(4), 33), "cherry_1": (lambda: cherry(11), 33), "cherry_2": (lambda: cherry(18), 33), "willow_0": (lambda: willow(6), 36), "willow_1": (lambda: willow(15), 36),
    "pine_0": (lambda: pine(7), 30), "pine_1": (lambda: pine(8), 30), "maple_0": (lambda: maple(9), 28),
}
PLANTS = {
    "bush_0": lambda: bush("leaf", 2), "bush_1": lambda: bush("leaf", 8, 30), "azalea_0": lambda: bush("leaf", 5, 28, "azalea"), "azalea_1": lambda: bush("leaf", 14, 26, "bloom"),
    "reeds_0": lambda: reeds(3), "reeds_1": lambda: reeds(8), "reeds_2": lambda: reeds(13, False), "irises_0": lambda: irises(4), "irises_1": lambda: irises(9),
    "boulder_0": lambda: boulder(3, 0), "boulder_1": lambda: boulder(6, 1), "boulder_2": lambda: boulder(9, 2),
}
assert all(len(RAMPS[name]) > 4 for name in ("leaf", "willow", "pine", "bloom"))
