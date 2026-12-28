import math

from PIL import Image

RAMPS = {
    "grass": ("#3f6140", "#517a45", "#668f4a", "#729c4e", "#7fa954", "#a6c86c"),
    "leaf": ("#1f3630", "#2b4c37", "#3a663f", "#4f8347", "#6da053", "#93bd62", "#bcd880"),
    "willow": ("#33492f", "#4a6636", "#66853f", "#86a34a", "#a7bf5a", "#c8d877", "#e3eba0"),
    "pine": ("#17292c", "#203c36", "#2c533f", "#3d6c48", "#558752", "#76a35f", "#9dbf74"),
    "bloom": ("#7a4562", "#a65f80", "#cb819c", "#e5a3b4", "#f4c2cb", "#fcdde0", "#fff2f0"),
    "azalea": ("#6b2a55", "#97386d", "#c44e86", "#e2729f", "#f39dbb", "#fcc9d6"),
    "bark": ("#2d1d20", "#402a29", "#573a2f", "#705038", "#8c6946", "#a98559"),
    "crust": ("#2d1d21", "#402a2a", "#573a30", "#705039", "#8c6947", "#a9855a"),
    "wood": ("#3b2526", "#57362d", "#774d36", "#976642", "#b58252", "#cfa069", "#e4bf8a"),
    "stone": ("#3d3b47", "#585661", "#75737b", "#949092", "#b2ada7", "#cdc7bc", "#e4dfd3", "#f3efe6"),
    "path": ("#8d7759", "#ab9271", "#c5ab87", "#d8c09b", "#e6d3b2", "#f1e4c9"),
    "tile": ("#1c202b", "#2a303d", "#3b4451", "#505c69", "#6a7783", "#8b979f", "#b0b9bd"),
    "red": ("#431820", "#652427", "#8a302d", "#ad4435", "#c95f49", "#dd8568"),
    "jade": ("#1c423f", "#286056", "#377f6b", "#549e84", "#82bd9f", "#b8dcc0"),
    "blue": ("#1b2350", "#27398a", "#2f5bea", "#4882ff", "#86b0ff"),
    "gold": ("#6d4427", "#966b32", "#ca9c4c", "#efc66c", "#ffe3a1"),
    "ink": ("#21151a", "#33262c", "#4a3c42"),
    "iron": ("#22222b", "#33343f", "#484a57", "#636673", "#868a95"),
    "earth": ("#3d2a26", "#553a2f", "#6e4d3a", "#876248", "#a07a59"),
    "glass": ("#3f6480", "#5f8ba6", "#86afc4", "#b3d1dc", "#dcecef", "#f7fcfb"),
    "plaster": ("#a3937f", "#bfae97", "#d8c9b1", "#eadfca", "#f6efdf", "#fdfaf0"),
    "ember": ("#a8622a", "#e09a3c", "#ffc85e", "#ffe08a", "#fff3c4", "#fffdf0"),
    "neon": ("#2f63e0", "#5b95ff", "#a9cbff"),
    "water": ("#1c4660", "#26607c", "#357b95", "#4e98aa", "#79b8bf", "#b5dcd8", "#e6f6f0"),
    "lotus": ("#a94f7c", "#d67fa3", "#f0adc4", "#fbd5de", "#fff4f3"),
    "pad": ("#23523f", "#33704a", "#4b8f55", "#70ab63", "#9cc67c"),
    "reed": ("#3f5a37", "#5d7c40", "#80a04c", "#a9c162", "#d2dc8b"),
    "iris": ("#3d3576", "#5b50a6", "#8278cf", "#b0a7ea"),
}
COLORS = {(name, k): tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for name, ramp in RAMPS.items() for k, v in enumerate(ramp)}
OUT = ("ink", 0)
FAR = -1e9
LIGHT = {"top": 1.0, "left": 0.0, "right": -1.0}


def hexes():
    return sorted({"#%02x%02x%02x" % c for c in COLORS.values()})


def tone(name, k):
    return name, max(0, min(len(RAMPS[name]) - 1, int(math.floor(k + 0.5))))


BRIGHT = ("ember", "neon")


def noise(x, y=0, s=0):
    n = (int(x) * 374761393 + int(y) * 668265263 + int(s) * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFF) / 65536.0


def smooth(x, y, s=0):
    ix, iy = math.floor(x), math.floor(y)
    tx, ty = x - ix, y - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = noise(ix, iy, s) * (1 - tx) + noise(ix + 1, iy, s) * tx
    b = noise(ix, iy + 1, s) * (1 - tx) + noise(ix + 1, iy + 1, s) * tx
    return a * (1 - ty) + b * ty


def lit(n):
    return max(-1.0, min(1.0, n[0] * -0.52 + n[1] * 0.3 + n[2] * 0.8))


def diamond(x, y):
    if not 0 <= y < 32:
        return False
    k = y if y < 16 else 31 - y
    return 31 - 2 * k <= x <= 32 + 2 * k


class Box:
    def __init__(self, a0, a1, b0, b1, z0, z1, paint):
        self.lo, self.hi, self.paint = (a0, b0, z0), (a1, b1, z1), paint

    def hit(self, p, q):
        lo = max(self.lo[0] - p, self.lo[1] - q, self.lo[2])
        ends = (self.hi[0] - p, self.hi[1] - q, self.hi[2])
        t = min(ends)
        return (t, ("right", "left", "top")[ends.index(t)]) if lo < t else None

    def color(self, p, q, t, face):
        a, b = p + t - self.lo[0], q + t - self.lo[1]
        z = t - self.lo[2]
        u, v = {"top": (a, b), "left": (a, z), "right": (b, z)}[face]
        return self.paint(face, u, v)

    def span(self):
        return self.lo[0], self.hi[0], self.lo[1], self.hi[1], self.lo[2], self.hi[2]


class Post:
    def __init__(self, a, b, z0, z1, wide, paint):
        self.a, self.b, self.z0, self.z1, self.paint = a, b, z0, z1, paint
        self.wide = wide if callable(wide) else lambda _: wide
        self.steps = callable(wide)
        self.most = max(self.wide(z0 + (z1 - z0) * k / 24) for k in range(25))

    def slab(self, p, q, z0, z1, r):
        u, v = p - self.a, q - self.b
        half = u + v
        root = half * half - 2 * (u * u + v * v - r * r)
        if r <= 0 or root <= 0:
            return None
        root = math.sqrt(root)
        low, high = max((-half - root) / 2, z0), min((-half + root) / 2, z1)
        return (high, "top" if high == z1 else "side") if low < high else None

    def hit(self, p, q):
        if not self.steps:
            return self.slab(p, q, self.z0, self.z1, self.wide(0))
        best, z = None, self.z1
        while z > self.z0:
            low = max(self.z0, z - 1)
            found = self.slab(p, q, low, z, self.wide((low + z) / 2))
            if found and (best is None or found[0] > best[0]):
                best = found
            z = low
        return best

    def color(self, p, q, t, face):
        a, b = p + t - self.a, q + t - self.b
        return self.paint(face, a, b, t - self.z0)

    def span(self):
        m = self.most
        return self.a - m, self.a + m, self.b - m, self.b + m, self.z0, self.z1


class Hull:
    def __init__(self, planes, paint, span):
        self.planes, self.paint, self.box = planes, paint, span

    def hit(self, p, q):
        low, high, face = FAR, -FAR, 0
        for i, (na, nb, nz, h) in enumerate(self.planes):
            speed, room = na + nb + nz, h - na * p - nb * q
            if abs(speed) < 1e-9:
                if room < 0:
                    return None
            elif speed > 0:
                if room / speed < high:
                    high, face = room / speed, i
            else:
                low = max(low, room / speed)
        return (high, face) if low < high else None

    def color(self, p, q, t, face):
        return self.paint(face, p + t, q + t, t)

    def span(self):
        return self.box


class Field:
    def __init__(self, height, thick, span, paint, step=1.0):
        self.height, self.thick, self.box, self.paint, self.step = height, thick, span, paint, step

    def hit(self, p, q):
        a0, a1, b0, b1, z0, z1 = self.box
        t, end = min(a1 - p, b1 - q, z1), max(a0 - p, b0 - q, z0)
        was = None
        while t >= end:
            z = self.height(p + t, q + t)
            if z is not None:
                if t <= z and t >= z - self.thick:
                    low, high = t, was if was is not None else t
                    for _ in range(4):
                        mid = (low + high) / 2
                        top = self.height(p + mid, q + mid)
                        if top is not None and mid <= top:
                            low = mid
                        else:
                            high = mid
                    top = self.height(p + low, q + low)
                    return low, "top" if top is not None and top - low < 1.6 else "edge"
                was = t if t > z else None
            else:
                was = None
            t -= self.step
        return None

    def color(self, p, q, t, face):
        return self.paint(face, p + t, q + t, t)

    def span(self):
        return self.box


class Scene:
    def __init__(self, wide, tall, cols=1, rows=1):
        self.w, self.h = wide, tall
        self.ox, self.oy = wide // 2 - (cols - rows) * 32, tall - (cols + rows) * 16
        self.shapes = []
        self.col = [None] * (wide * tall)
        self.deep = [FAR] * (wide * tall)

    def add(self, *shapes):
        self.shapes += shapes
        return self

    def at(self, a, b, z=0):
        return self.ox + a - b, self.oy + (a + b) / 2 - z

    def render(self):
        for shape in self.shapes:
            a0, a1, b0, b1, z0, z1 = shape.span()
            x0, x1 = math.floor(self.ox + a0 - b1) - 1, math.ceil(self.ox + a1 - b0) + 1
            y0, y1 = math.floor(self.oy + (a0 + b0) / 2 - z1) - 1, math.ceil(self.oy + (a1 + b1) / 2 - z0) + 1
            for y in range(max(0, y0), min(self.h, y1 + 1)):
                m = y + 0.5 - self.oy
                for x in range(max(0, x0), min(self.w, x1 + 1)):
                    d = (x + 0.5 - self.ox) / 2
                    found = shape.hit(m + d, m - d)
                    i = y * self.w + x
                    if found and found[0] > self.deep[i]:
                        c = shape.color(m + d, m - d, *found)
                        if c is not None:
                            self.col[i], self.deep[i] = c, found[0]
        self.shapes = []
        return self

    def put(self, x, y, c, deep=None):
        x, y = int(math.floor(x)), int(math.floor(y))
        if c is None or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = y * self.w + x
        if deep is None:
            self.col[i] = c
        elif deep >= self.deep[i]:
            self.col[i], self.deep[i] = c, deep

    def crease(self, gap=5, by=1):
        src, deep = self.col[:], self.deep
        for y in range(self.h):
            for x in range(self.w):
                i = y * self.w + x
                if src[i] is None or deep[i] <= FAR:
                    continue
                for u, v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= u < self.w and 0 <= v < self.h:
                        j = v * self.w + u
                        if src[j] is not None and deep[j] - deep[i] > gap:
                            self.col[i] = tone(src[i][0], src[i][1] - by)
                            break
        return self

    def halo(self, ink=None):
        src = self.col[:]
        for y in range(self.h):
            for x in range(self.w):
                if src[y * self.w + x] is not None:
                    continue
                for u, v in ((x, y + 1), (x + 1, y), (x - 1, y), (x, y - 1)):
                    if 0 <= u < self.w and 0 <= v < self.h and src[v * self.w + u] is not None:
                        name = src[v * self.w + u][0]
                        self.col[y * self.w + x] = ink(name) if ink else OUT
                        break
        return self

    def image(self, night=False):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        img.putdata([COLORS[c] + (255,) if c and (not night or c[0] in BRIGHT) else (0, 0, 0, 0) for c in self.col])
        return img


def plain(name, base, grain=0.0, seed=0):
    def paint(face, u, v):
        k = base + LIGHT[face]
        if grain and noise(u // 2, v // 2, seed) < grain:
            k -= 1
        return tone(name, k)

    return paint


def planks(name, base, wide=6, along="u", seed=0):
    def paint(face, u, v):
        p, q = (u, v) if along == "u" else (v, u)
        if q % wide < 1:
            return tone(name, base + LIGHT[face] - 2)
        k = base + LIGHT[face]
        row = int(q // wide)
        run = noise((p + noise(row, 3, seed) * 60) // (7 + noise(row, 5, seed) * 9), q // 1, seed + row)
        if run < 0.18:
            k -= 1
        elif run > 0.9:
            k += 1
        return tone(name, k)

    return paint


def rounded(name, base, reach=1.7, seed=0, grain=0.0):
    def paint(face, a, b, z):
        if face == "top":
            return tone(name, base + 1.2)
        r = math.hypot(a, b) or 1
        k = base + lit((a / r, b / r, 0.1)) * reach
        if grain and noise(math.atan2(a, b) * 5, z // 3, seed) < grain:
            k -= 1
        return tone(name, k)

    return paint


def soften(name):
    return (name, 0) if name in ("leaf", "willow", "pine", "grass", "pad", "reed", "azalea", "bloom") else OUT
