import math
from functools import lru_cache

from PIL import Image

from park_ray import COLORS, diamond, noise, smooth, tone

CELL = 32
DROP = 16
GRASSES, PAVES, STONES, WATERS, DECKS = 8, 5, 3, 3, 2
SUB, CAP, GUARD = 8, 5.6, 9


def local(x, y):
    m, d = y + 0.5, (x + 0.5 - 32) / 2
    return m + d, m - d


def picture(w, h, fn):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = fn(x, y)
            if c is not None:
                px[x, y] = COLORS[c[:2]] + (c[2] if len(c) > 2 else 255,)
    return img


def tile(fn):
    return picture(64, 32, lambda x, y: fn(*local(x, y), x, y) if diamond(x, y) else None)


def tufts(seed, count):
    marks = {}
    for k in range(count):
        a, b = 4 + noise(k, 1, seed) * 24, 4 + noise(k, 2, seed) * 24
        x, y = int(32 + a - b), int((a + b) / 2)
        if noise(k, 3, seed) < 0.55:
            marks.update({(x, y): 4, (x - 1, y - 1): 4, (x + 1, y - 1): 5, (x, y + 1): 2})
        else:
            marks.update({(x, y): 2, (x + 1, y): 2})
    return marks


def grass_tone(seed):
    marks = tufts(seed, 7)

    def fn(a, b, x, y):
        k = marks.get((x, y))
        if k is not None:
            return tone("grass", k)
        rim = min(a, b, 32 - a, 32 - b, 6) / 6
        n = smooth(a / 7, b / 7, seed + 50)
        return tone("grass", 3 + (0.62 if n > 0.76 else -0.62 if n < 0.2 else 0) * (rim > 0.35))

    return fn


def pave_tone(seed):
    def fn(a, b, x, y):
        row = int(b // 8)
        p = (a + (row % 2) * 8) % 32
        if b % 8 < 1 or p % 16 < 1:
            return tone("path", 1.6 + (noise(x // 3, y, seed) < 0.3))
        n = noise(p // 16 + 7 * row, seed, 5)
        k = 3 + (n > 0.72) - (n < 0.26)
        if noise(x // 2, y, seed + 9) < 0.05:
            k -= 1
        if b % 8 >= 7 or p % 16 >= 15:
            k -= 0.6
        return tone("path", k)

    return fn


def slab_tone(seed):
    cuts = {0: (0, 13, 24), 1: (0, 9, 21), 2: (0, 16, 25)}

    def fn(a, b, x, y):
        row = int(b // 11) if b < 22 else 2
        top = (0, 11, 22)[row]
        edges = cuts[(row + seed) % 3]
        if b - top < 1 or any(0 <= a - e < 1 for e in edges):
            return tone("stone", 2)
        k = max(i for i, e in enumerate(edges) if a >= e)
        n = noise(k, row, seed + 20)
        lift = 4 + (n > 0.62) - (n < 0.25) * 0.8
        if noise(x // 3, y // 1, seed + 8) < 0.09:
            lift -= 1
        return tone("stone", lift)

    return fn


def deck_tone(side, seed):
    def fn(a, b, x, y):
        out = a if side == "l" else 32 - a
        if out < 4:
            return tone("wood", 5 if out >= 1 and noise(b // 9, 2, seed) > 0.15 else 3)
        if out < 5:
            return tone("wood", 1)
        row, p = int(b * 6 // 32), (b * 6 / 32) % 1
        if p < 0.17:
            return tone("wood", 1)
        k = 4 + (noise(row, 4, seed) > 0.66) - (noise(row, 6, seed) < 0.3)
        run = noise((a + noise(row, 1, seed) * 30) // 9, b // 1, seed + row)
        if run < 0.16:
            k -= 1
        if 7 <= out < 8 and 0.4 < p < 0.75:
            k = 1
        return tone("wood", k)

    return fn


def water_tone(seed):
    def fn(a, b, x, y):
        k = 3
        for i in range(4):
            u, v = 6 + noise(i, 1, seed) * 20, 6 + noise(i, 2, seed) * 20
            cx, cy, half = int(32 + u - v), int((u + v) / 2), 3 + int(noise(i, 3, seed) * 4)
            if y == cy and abs(x - cx) <= half:
                k = 4 if i % 2 else 2
        return tone("water", k)

    return fn


def field(fn):
    n, e = CELL // SUB, 1 / CELL

    @lru_cache(None)
    def at(i, j):
        c, r = i / n, j / n
        v = fn(c, r)
        return v / max(math.hypot(fn(c + e, r) - v, fn(c, r + e) - v) / e, 0.5) * CELL

    return lambda c, r: [[at(c * n + i, r * n + j) for i in range(n + 1)] for j in range(n + 1)]


class Rim:
    normal = 0, 0

    def __init__(self, grid, spot):
        self.grid, self.key = grid, "%d_%d" % spot

    def away(self, a, b):
        i, j = min(int(a // SUB), CELL // SUB - 1), min(int(b // SUB), CELL // SUB - 1)
        p, q = a / SUB - i, b / SUB - j
        (v00, v10), (v01, v11) = (row[i:i + 2] for row in self.grid[j:j + 2])
        return (v00 * (1 - p) + v10 * p) * (1 - q) + (v01 * (1 - p) + v11 * p) * q

    def run(self, a, b):
        return 0

    def stone(self, run, want):
        return 0, want / 2


class Cut(Rim):
    def __init__(self, grid, spot, corners, marks):
        super().__init__(grid, spot)
        self.corners = corners
        (m00, m10, m01, m11) = corners
        spots = []
        if m00 != m10:
            spots.append((marks["t"], 0))
        if m01 != m11:
            spots.append((marks["b"], 32))
        if m00 != m01:
            spots.append((0, marks["l"]))
        if m10 != m11:
            spots.append((32, marks["r"]))
        self.p, self.q = spots
        dx, dy = self.q[0] - self.p[0], self.q[1] - self.p[1]
        self.size = size = math.hypot(dx, dy)
        self.along, self.normal = (dx / size, dy / size), (-dy / size, dx / size)
        far = max(((0, 0), (32, 0), (0, 32), (32, 32)), key=lambda q: abs(self.line(*q)))
        if (self.line(*far) > 0) != corners[(far[0] > 0) + 2 * (far[1] > 0)]:
            self.normal = -self.normal[0], -self.normal[1]

    def line(self, a, b):
        return (a - self.p[0]) * self.normal[0] + (b - self.p[1]) * self.normal[1]

    def run(self, a, b):
        return (a - self.p[0]) * self.along[0] + (b - self.p[1]) * self.along[1]

    def stone(self, run, want):
        step = self.size / max(1, round(self.size / want))
        return int((run + step * 8) // step), (run + step * 8) % step


def rim_of(grid, spot, low, high):
    values = [v for row in grid for v in row]
    return Rim(grid, spot) if max(values) > low and min(values) < high else None


def cut_of(grid, spot):
    values = grid[0][0], grid[0][-1], grid[-1][0], grid[-1][-1]
    corners = tuple(v > 0 for v in values)
    if len(set(corners)) == 1:
        return None
    if corners in ((True, False, False, True), (False, True, True, False)):
        raise SystemExit("a cell has a saddle: %s" % (values,))
    marks = {}
    for name, i, j in (("t", 0, 1), ("b", 2, 3), ("l", 0, 2), ("r", 1, 3)):
        if corners[i] != corners[j]:
            marks[name] = max(1, min(CELL - 1, round(values[i] / (values[i] - values[j]) * CELL)))
    return Cut(grid, spot, corners, marks)


def seeded(key):
    return sum((i + 1) * ord(ch) for i, ch in enumerate(key)) % 997


def shore(cut):
    seed = seeded(cut.key)
    lawn = grass_tone(seed)

    def fn(a, b, x, y):
        far = -cut.away(a, b)
        if far <= 0:
            return None
        run = cut.run(a, b)
        block, into = cut.stone(run, 9)
        if far < CAP:
            if into < 1:
                return tone("stone", 2)
            k = 5 + (noise(block, 2, seed) > 0.6) - (noise(block, 3, seed) < 0.3)
            return tone("stone", k - (far > CAP - 1.3) * 1.4 + (far < 1.2) * 0.8)
        if far < CAP + 1.4:
            return tone("grass", 1)
        if far < CAP + 3 and noise(x, y // 2, seed) < 0.55:
            return tone("grass", 2)
        return lawn(a, b, x, y)

    return tile(fn)


def bank(cut):
    seed = seeded(cut.key)
    turn = cut.normal[1] * 0.9 - cut.normal[0] * 0.9

    def land(x, y):
        return diamond(x, y) and cut.away(*local(x, y)) < 0

    def fn(x, y):
        if land(x, y):
            return None
        up = next((k for k in range(1, DROP + 1) if land(x, y - k)), None)
        if up is None:
            return None
        course = 0 if up <= 7 else 1
        block, into = cut.stone(cut.run(*local(x, y - up)) + course * 5, 10)
        k = 3.4 + turn + (noise(block, course, seed) - 0.5) * 1.4
        if up in (1, 8) or into < 1:
            k -= 1.2
        if up >= DROP - 2:
            k = min(k - 1.3, 2)
        return tone("stone", k)

    return picture(64, 64, fn)


def skirt(se, sw):
    def fn(x, y):
        if diamond(x, y):
            return None
        right = x >= 32
        if not (se if right else sw):
            return None
        up = y - max((k for k in range(32) if diamond(x, k)), default=15)
        if not 0 < up <= DROP:
            return None
        run = (63 - x) if right else x
        course = 0 if up <= 4 else 1 if up <= 10 else 2
        shift = (0, 8, 2)[course]
        k = (6 if course == 0 else 4.4 + (noise((run + shift) // 16, course, 4) - 0.5) * 1.6) - right * 1.3
        if up in (4, 10) or course and (run + shift) % 16 < 1:
            k -= 1.6
        if up >= DROP - 1:
            k = min(k, 2)
        return tone("stone", k)

    return picture(64, 64, fn)


def brink(cut):
    seed = seeded(cut.key)
    lawn, pave = grass_tone(seed), pave_tone(seed % PAVES)

    def fn(a, b, x, y):
        far = cut.away(a, b)
        run = cut.run(a, b)
        if far > 3.4:
            return pave(a, b, x, y)
        if far > 2.4:
            return tone("path", 1)
        if far > -0.6:
            block, into = cut.stone(run, 8)
            return tone("stone", 3 if into < 1 else 5.4 + noise(block, 1, seed) * 1.2)
        if far > -2:
            return tone("grass", 1.4)
        return lawn(a, b, x, y)

    return tile(fn)


def edge(side):
    right = side == "se"

    def fn(x, y):
        up = y - (15 - x // 2 if right else (x - 32) // 2)
        if right != (x < 32) or not 0 <= up < DROP:
            return None
        if up < 3 + noise(x // 3, 1, 5) * 3:
            return tone("grass", 2 - right)
        if noise(x // 3, up // 2, 9) < 0.08:
            return tone("stone", 4 - right)
        return tone("earth", 2.6 - right + (noise(x // 4, up // 3, 7) - 0.5) * 1.6 - (up > 12))

    return picture(64, 32, fn)


def shade(half, seed):
    wide, tall = half * 2, half

    def fn(x, y):
        u, v = (x + 0.5 - half) / half, (y + 0.5 - half / 2) / (half / 2)
        r = math.hypot(u, v) + (smooth(x / 9, y / 5, seed) - 0.5) * 0.36
        return ("ink", 0, 74) if r < 0.8 else None

    return picture(wide, tall, fn)


def flowers(name, seed, count=13):
    marks = {}
    for k in range(count):
        a, b = 5 + noise(k, 1, seed) * 22, 5 + noise(k, 2, seed) * 22
        x, y = int(32 + a - b), int((a + b) / 2)
        if name == "clover":
            marks.update({(x, y): ("grass", 5), (x + 1, y): ("grass", 4), (x, y + 1): ("grass", 1), (x - 1, y): ("grass", 4)})
            continue
        ramp, top = {"daisy": ("plaster", 5), "tulip": ("red", 4), "violet": ("iris", 2), "petal": ("bloom", 4), "canola": ("gold", 3)}[name]
        if name == "petal":
            marks.update({(x, y): (ramp, top + k % 2), (x + 1, y + k % 2): (ramp, top - 1)})
            continue
        marks.update({(x, y + 1): ("grass", 1), (x, y): ("gold", 3) if name == "daisy" else (ramp, top - 1)})
        for u, v in ((x - 1, y), (x + 1, y), (x, y - 1)):
            marks.setdefault((u, v), (ramp, top))
    return picture(64, 32, lambda x, y: marks.get((x, y)) if diamond(x, y) else None)


def pads(seed, count, blooms):
    marks = {}
    spots = []
    for k in range(count * 6):
        x, y = 12 + noise(k, 1, seed) * 40, 7 + noise(k, 2, seed) * 18
        r = 4.5 + noise(k, 3, seed) * 3.5
        if diamond(int(x), int(y)) and all(math.hypot(x - u, (y - v) * 2) > (r + s) * 0.92 for u, v, s in spots):
            spots.append((x, y, r))
        if len(spots) == count:
            break
    for i, (cx, cy, r) in enumerate(sorted(spots, key=lambda q: q[1])):
        notch = noise(i, 5, seed) * math.tau
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                u, v = x + 0.5 - cx, (y + 0.5 - cy) * 2
                far, ang = math.hypot(u, v), math.atan2(v, u)
                if far > r or abs((ang - notch + math.pi) % math.tau - math.pi) < 0.32 and far > 1:
                    continue
                k = 3 + (u + v < -r * 0.35) - (far > r - 1.4)
                if abs(math.sin(ang * 4)) < 0.14 and far > 1.5:
                    k -= 1
                marks[x, y] = ("pad", max(1, k))
                marks.setdefault((x, y + 1), ("pad", 0))
        if i in blooms:
            x, y = int(cx), int(cy) - 1
            for dy, row in enumerate(("..d.d..", ".dedbd.", "cdeedcb", ".cbecb.", "..aba..")):
                for dx, ch in enumerate(row):
                    if ch != ".":
                        marks[x + dx - 3, y + dy - 4] = ("lotus", "abcde".index(ch))
            marks[x, y - 3] = ("gold", 3)
    return picture(64, 40, lambda x, y: marks.get((x, y - 4)))


def boxes(rim):
    n = CELL // SUB
    wet = [[rim.away((i + 0.5) * SUB, (j + 0.5) * SUB) > -GUARD for i in range(n)] for j in range(n)]
    found = []
    for j, row in enumerate(wet):
        i = 0
        while i < n:
            if not row[i]:
                i += 1
                continue
            k = i
            while k < n and row[k]:
                k += 1
            for box in found:
                if box[0] == i and box[2] == k and box[3] == j:
                    box[3] = j + 1
                    break
            else:
                found.append([i, j, k, j + 1])
            i = k
    return [[a * SUB - CELL, b * SUB - CELL, c * SUB - CELL, d * SUB - CELL] for a, b, c, d in found]


def base():
    out = {"grass_%d" % k: tile(grass_tone(100 + k)) for k in range(GRASSES)}
    out.update({"pave_%d" % k: tile(pave_tone(k)) for k in range(PAVES)})
    out.update({"slab_%d" % k: tile(slab_tone(k)) for k in range(STONES)})
    out.update({"water_%d" % k: tile(water_tone(30 + k)) for k in range(WATERS)})
    out.update({"deck_%s_%d" % (s, k): tile(deck_tone(s, 40 + k)) for s in "lr" for k in range(DECKS)})
    out.update({"skirt_%s" % name: skirt("se" in name, "sw" in name) for name in ("se", "sw", "sesw")})
    out.update({"edge_%s" % side: edge(side) for side in ("se", "sw")})
    out.update({"shade_%s" % size: shade(half, 3) for size, half in (("s", 26), ("m", 44), ("l", 64))})
    out.update({"bloom_%s_%d" % (name, k): flowers(name, 70 + k * 7 + i * 31) for i, name in enumerate(("clover", "daisy", "tulip", "violet", "petal", "canola")) for k in range(2)})
    out.update({"pads_%d" % k: pads(90 + k, 3 + k % 3, ((), (1,), (0, 2), ())[k % 4]) for k in range(6)})
    return out
