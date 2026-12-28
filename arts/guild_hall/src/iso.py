import math

from PIL import Image

from palette import PALETTE, shift
from park_ray import COLORS

INKS = {**PALETTE, **{"%s%d" % key: rgb for key, rgb in COLORS.items()}}

TOP = 1
LEFT = 0
RIGHT = -1


def h2(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFF) / 65536.0


def vnoise(x, y, scale, seed=0, period=None):
    fx, fy = x / scale, y / scale
    ix, iy = math.floor(fx), math.floor(fy)
    tx, ty = fx - ix, fy - iy
    tx = tx * tx * (3 - 2 * tx)
    ty = ty * ty * (3 - 2 * ty)

    def g(i, j):
        if period:
            i %= period
            j %= period
        return h2(i, j, seed)

    a = g(ix, iy) * (1 - tx) + g(ix + 1, iy) * tx
    b = g(ix, iy + 1) * (1 - tx) + g(ix + 1, iy + 1) * tx
    return a * (1 - ty) + b * ty


def line(x0, y0, x1, y1):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    e = dx + dy
    pts = []
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return pts
        e2 = 2 * e
        if e2 >= dy:
            e += dy
            x0 += sx
        if e2 <= dx:
            e += dx
            y0 += sy


def in_diamond(x, y):
    if not 0 <= y < 32:
        return False
    k = y if y < 16 else 31 - y
    return 31 - 2 * k <= x <= 32 + 2 * k


def texel(x, y):
    return (x + 2 * y - 31) // 2, (2 * y - x + 32) // 2


class Iso:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.col = [None] * (w * h)
        self.zb = [-1e9] * (w * h)

    def put(self, x, y, c, z=None):
        if c is None or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = y * self.w + x
        if z is None:
            self.col[i] = c
            return
        if z >= self.zb[i] - 1e-6:
            self.col[i] = c
            self.zb[i] = z

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.col[y * self.w + x]
        return None

    def point(self, a, b, z):
        return self.ox + a - b, self.oy + (a + b) / 2 - z

    def top(self, a0, a1, b0, b1, z, fn, sh=TOP):
        x0, x1 = math.floor(self.ox + a0 - b1), math.ceil(self.ox + a1 - b0)
        y0 = math.floor(self.oy + (a0 + b0) / 2 - z)
        y1 = math.ceil(self.oy + (a1 + b1) / 2 - z)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            m = y + 0.5 - self.oy + z
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                d = (x + 0.5 - self.ox) / 2
                a, b = m + d, m - d
                if a0 <= a < a1 and b0 <= b < b1:
                    c = fn if isinstance(fn, str) else fn(int(a - a0), int(b - b0))
                    self.put(x, y, shift(c, sh), z)

    def left(self, b, a0, a1, z0, z1, fn, sh=LEFT):
        x0, x1 = math.floor(self.ox + a0 - b), math.ceil(self.ox + a1 - b)
        for x in range(max(0, x0), min(self.w, x1 + 1)):
            a = x + 0.5 - self.ox + b
            if not a0 <= a < a1:
                continue
            base = (a + b) / 2 + self.oy
            for y in range(max(0, math.floor(base - z1) - 1), min(self.h, math.ceil(base - z0) + 2)):
                z = base - y - 0.5
                if z0 <= z < z1:
                    c = fn if isinstance(fn, str) else fn(int(a - a0), int(z - z0))
                    self.put(x, y, shift(c, sh), z)

    def right(self, a, b0, b1, z0, z1, fn, sh=RIGHT):
        x0, x1 = math.floor(self.ox + a - b1), math.ceil(self.ox + a - b0)
        for x in range(max(0, x0), min(self.w, x1 + 1)):
            b = a - (x + 0.5 - self.ox)
            if not b0 <= b < b1:
                continue
            base = (a + b) / 2 + self.oy
            for y in range(max(0, math.floor(base - z1) - 1), min(self.h, math.ceil(base - z0) + 2)):
                z = base - y - 0.5
                if z0 <= z < z1:
                    c = fn if isinstance(fn, str) else fn(int(b - b0), int(z - z0))
                    self.put(x, y, shift(c, sh), z)

    def box(self, a0, a1, b0, b1, z0, z1, top, left, right, st=TOP, sl=LEFT, sr=RIGHT):
        if left is not None:
            self.left(b1, a0, a1, z0, z1, left, sl)
        if right is not None:
            self.right(a1, b0, b1, z0, z1, right, sr)
        if top is not None:
            self.top(a0, a1, b0, b1, z1, top, st)

    def lathe(self, ca, cb, z0, z1, width, fn, cap=None):
        cx, cy = self.ox + ca - cb, self.oy + (ca + cb) / 2
        for z in range(z0, z1):
            w = width(z) if callable(width) else width
            if w <= 0:
                continue
            for x in range(math.floor(cx - w), math.ceil(cx + w)):
                dx = x + 0.5 - cx
                if abs(dx) >= w:
                    continue
                hh = math.sqrt(w * w - dx * dx) / 2
                yb = math.floor(cy - z + hh - 0.5)
                yt = math.ceil(cy - z - hh - 0.5)
                nx = dx / w
                self.put(x, yb, fn(nx, z, w), z + 0.5)
                for y in range(yt, yb):
                    c = None
                    if z == z1 - 1:
                        c = cap(nx, (y + 0.5 - cy + z) * 2 / w, z) if callable(cap) else cap
                    self.put(x, y, c if c else fn(nx, z, w), z + 0.5)

    def sprite(self, rows, key, x, y, z):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    self.put(x + i, y + j, key[ch], z)

    def crease(self, gap=5, n=-2):
        src, zb, w, h = self.col[:], self.zb, self.w, self.h
        for y in range(h):
            for x in range(w):
                i = y * w + x
                if src[i] is None or zb[i] < -1e8:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = x + dx, y + dy
                    if 0 <= u < w and 0 <= v < h:
                        j = v * w + u
                        if src[j] is not None and zb[j] - zb[i] > gap:
                            self.col[i] = shift(src[i], n)
                            break

    def outline(self, color="OUT", keep=()):
        src, w, h = self.col[:], self.w, self.h
        for y in range(h):
            for x in range(w):
                i = y * w + x
                if src[i] is None or src[i] in keep:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = x + dx, y + dy
                    if not (0 <= u < w and 0 <= v < h) or src[v * w + u] is None:
                        self.col[i] = color
                        break

    def halo(self, color="OUT"):
        src, w, h = self.col[:], self.w, self.h
        for y in range(h):
            for x in range(w):
                if src[y * w + x] is not None:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = x + dx, y + dy
                    if 0 <= u < w and 0 <= v < h and src[v * w + u] is not None:
                        c = src[v * w + u]
                        self.col[y * w + x] = "V0" if c[0] == "V" else color
                        break

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.h):
            for x in range(self.w):
                c = self.col[y * self.w + x]
                if c is not None:
                    px[x, y] = INKS[c] + (255,)
        return img
