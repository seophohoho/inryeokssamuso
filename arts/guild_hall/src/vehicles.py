import json
import math
from pathlib import Path

from PIL import Image

import character
import exhaust
from iso import Iso
from palette import PALETTE, shift

ROOT = Path(__file__).resolve().parent.parent
W, H = 64, 56
SPOT = (32, 40)
FACINGS = character.DIRECTIONS
PHASES = 2
FPS = 8
EDGE = 2
RIM = 0.4
STEEP = 1
INF = float("inf")
SHADOW = (15, 9, 0)
PAINT = ("A3", "A2", "A1")
PROBE = ("N2", "N1", "V1")
DIM = {"A1": "A1", "V1": "V1"}
MATS = {
    "steel": ("S4", "S3", "S2"),
    "iron": ("S3", "S2", "S1"),
    "dark": ("S2", "S1", "S0"),
    "black": ("S1", "S0", "S0"),
    "leather": ("T4", "T3", "T2"),
    "tan": ("P3", "P2", "P1"),
    "glass": ("L2", "L1", "B2"),
    "wood": ("W5", "W4", "W3"),
    "bay": ("W4", "W3", "W2"),
    "white": ("L3", "L2", "L1"),
    "cream": ("E3", "E2", "E1"),
    "violet": ("U2", "U2", "U1"),
    "gold": ("F3", "G3", "G2"),
    "red": ("R3", "R2", "R1"),
}


class Canvas(Iso):
    def __init__(self):
        Iso.__init__(self, W, H, *SPOT)
        self.tag = [False] * (W * H)

    def set(self, x, y, c, z, near):
        i = y * self.w + x
        if z >= self.zb[i] - 1e-6:
            self.col[i], self.zb[i], self.tag[i] = c, z, near

    def crease(self, gap=5, n=-1):
        src, zb, w, h = self.col[:], self.zb, self.w, self.h
        for i, name in enumerate(src):
            if name is None:
                continue
            x, y = i % w, i // w
            near = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            if any(0 <= u < w and 0 <= v < h and src[v * w + u] is not None and zb[v * w + u] - zb[i] > gap for u, v in near):
                self.col[i] = DIM.get(name) or shift(name, n)


def span(lo, hi, at, way):
    if way == 0:
        return (-INF, INF) if lo <= at < hi else None
    a, b = (lo - at) / way, (hi - at) / way
    return (a, b) if a < b else (b, a)


def cell(at, lo, hi):
    return max(0, min(math.ceil(hi - lo) - 1, math.floor(at - lo)))


class Box:
    def __init__(self, u, v, z, tones, faces, near, tilt=0, lean=0):
        self.u, self.v, self.z, self.tones, self.faces, self.near, self.tilt, self.lean = u, v, z, tones, faces, near, tilt, lean
        self.corners = [(a + lean * (z[1] - c), b, c) for a in u for b in v for c in z]

    def under(self, car, u):
        level = self.z[1] + self.tilt * (u - self.u[self.tilt > 0])
        lean = 1 - self.tilt * car.du
        if abs(lean) < 1e-9:
            return (-INF, INF) if level >= 0 else None
        return (-INF, level / lean) if lean > 0 else (level / lean, INF)

    def hit(self, car, u, v):
        du, u = car.du + self.lean, u - self.lean * self.z[1]
        ends = [span(*self.u, u, du), span(*self.v, v, car.dv), self.z] + ([self.under(car, u)] if self.tilt else [])
        if None in ends:
            return None
        t = min(end[1] for end in ends)
        if max(end[0] for end in ends) >= t:
            return None
        face = [end[1] for end in ends].index(t)
        i, j, k = cell(u + du * t, *self.u), cell(v + car.dv * t, *self.v), cell(t, *self.z)
        top, side, front, rear = self.faces
        if face == 2 or (face == 3 and abs(self.tilt) < STEEP):
            shade, detail, at = 0, top, (i, j)
        elif face == 3:
            shade, detail, at = car.shade(-car.dv if self.tilt > 0 else car.dv), rear if self.tilt > 0 else front, (j, k)
        elif face == 0:
            shade, detail, at = car.shade(car.dv if du > 0 else -car.dv), front if du > 0 else rear, (j, k)
        else:
            shade, detail, at = car.shade(-car.du if car.dv > 0 else car.du), side, (i, k)
        got = detail(*at) if detail else None
        return t, (car.tone(got, shade) if got else self.tones[shade])


class Tyre:
    def __init__(self, at, v, r, phase, near):
        self.at, self.v, self.r, self.phase, self.near = at, v, r, phase, near
        self.corners = [(a, b, c) for a in (at - r, at + r) for b in v for c in (0, 2 * r)]

    def hit(self, car, u, v):
        across = span(*self.v, v, car.dv)
        if across is None:
            return None
        off, r = u - self.at, self.r
        a, b, c = car.du * car.du + 1, 2 * (car.du * off - r), off * off + r * r - (r - RIM) ** 2
        root = b * b - 4 * a * c
        if root <= 0:
            return None
        first, last = (-b - math.sqrt(root)) / (2 * a), (-b + math.sqrt(root)) / (2 * a)
        t = min(last, across[1])
        if max(first, across[0]) >= t:
            return None
        if t < last:
            return t, "S0"
        band = math.floor(math.atan2(t - r, off + car.du * t) / (math.pi / 4)) + self.phase
        return t, "S1" if band % 2 else "S0"


class Hub:
    def __init__(self, at, v, r, rim, phase, near):
        self.at, self.v, self.r, self.rim, self.phase, self.near = at, v, r, rim, phase, near
        self.corners = [(a, v, c) for a in (at - r - 1, at + r + 1) for c in (0, 2 * r + 2)]

    def hit(self, car, u, v):
        if car.dv * self.v <= 0:
            return None
        t, r = (self.v - v) / car.dv, self.r
        i, k = math.floor(u + car.du * t - self.at + r + 1), math.floor(t)
        far = math.hypot(i + 0.5 - r - 1, k + 0.5 - r)
        if t < 0 or far > r + 0.9 or (far > r and k + 0.5 <= r):
            return None
        if far > r:
            return t, "OUT"
        if far > r * 0.56:
            return t, "S0"
        return t, self.rim if (i + k + self.phase) % 2 == 0 else "S2"


class Car:
    def __init__(self, facing, phase, paint=PAINT):
        turn = math.radians(45 * (FACINGS.index(facing) + 1))
        self.cos, self.sin = round(math.cos(turn), 9), round(math.sin(turn), 9)
        self.du, self.dv = self.cos + self.sin, self.cos - self.sin
        self.phase = phase
        self.mats = {**MATS, "paint": paint}
        self.parts = []

    def floor(self, u, v):
        return u * self.cos - v * self.sin, u * self.sin + v * self.cos

    def nearer(self, u, v, near=None):
        return sum(self.floor(u, v)) > EDGE if near is None else near

    def shade(self, across):
        return 2 if across > 1e-6 else 1

    def tone(self, got, shade):
        return self.mats[got][shade] if got in self.mats else got

    def box(self, u, v, z, mat="paint", top=None, side=None, front=None, rear=None, near=None, tilt=0, sway=0):
        self.parts.append(Box(u, v, z, self.mats[mat], (top, side, front, rear), self.nearer(sum(u) / 2, sum(v) / 2, near), tilt, sway / (z[1] - z[0])))

    def wheel(self, at, half, r, rim="S4", wide=2):
        for side in (1, -1):
            near = side * self.dv > 0 or self.nearer(at, side * (half - wide / 2))
            self.parts.append(Tyre(at, tuple(sorted((side * (half - wide), side * half))), r, self.phase, near))
            self.parts.append(Hub(at, side * half, r, rim, self.phase, near))

    def single(self, at, r, rim="S4", wide=2):
        near = self.nearer(at, 0)
        self.parts.append(Tyre(at, (-wide / 2, wide / 2), r, self.phase, near))
        for side in (1, -1):
            self.parts.append(Hub(at, side * wide / 2, r, rim, self.phase, near))

    def frame(self, part):
        spots = [(SPOT[0] + a - b, SPOT[1] + (a + b) / 2 - z) for a, b, z in ((*self.floor(u, v), z) for u, v, z in part.corners)]
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        return max(0, math.floor(min(xs)) - 1), min(W - 1, math.ceil(max(xs)) + 1), max(0, math.floor(min(ys)) - 1), min(H - 1, math.ceil(max(ys)) + 1)

    def finish(self):
        c = Canvas()
        for part in self.parts:
            x0, x1, y0, y1 = self.frame(part)
            for y in range(y0, y1 + 1):
                down = y + 0.5 - SPOT[1]
                for x in range(x0, x1 + 1):
                    across = (x + 0.5 - SPOT[0]) / 2
                    a, b = down + across, down - across
                    got = part.hit(self, a * self.cos + b * self.sin, b * self.cos - a * self.sin)
                    if got:
                        c.set(x, y, got[1], got[0], part.near)
        c.crease(4, -1)
        c.outline("OUT")
        back, front = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
        whole = c.image()
        for y in range(H):
            for x in range(W):
                if c.col[y * W + x] is not None:
                    (front if c.tag[y * W + x] else back).putpixel((x, y), whole.getpixel((x, y)))
        return back, front


def stripe(lo, hi, color="L3"):
    return lambda i, j: color if lo <= j < hi else None


def framed(nv, nz, post="iron"):
    def fn(j, k):
        return post if j in (0, nv - 1) or k == nz - 1 else ("L3" if j - k in (3, 4, 9) else None)

    return fn


def seat(car, u, v, z0, top, mat="leather", head=True):
    car.box((u[0], u[1]), v, (z0, z0 + 2), mat)
    car.box((u[0], u[0] + 2), v, (z0 + 2, top), mat)
    if head:
        car.box((u[0], u[0] + 2), (-2, 2), (top, top + 2), mat)


def wheel_of(car, at, z):
    car.box((at, at + 1), (-2, 2), (z, z + 3), "black")


def sill(i, k):
    return "dark" if k == 0 else None


def lip(j, k):
    return "black" if k == 0 else None


def nose(car, halves, hood, wing, lamp):
    def arc(u, top, reach):
        return 2 + (top - 2) * math.sqrt(max(0, 1 - ((u - 8) / reach) ** 2))

    for n, half in enumerate(halves):
        u = 8 + n
        low, high = [arc(at, *hood) for at in (u, u + 1)], [arc(at, *wing) for at in (u, u + 1)]
        car.box((u, u + 1), (-min(5, half), min(5, half)), (2, low[0]), side=sill, front=lip, tilt=low[1] - low[0])
        for way in (-1, 1):
            for lo, hi in ((5, min(7, half)), (7, half)):
                if hi > lo:
                    lit = (lambda i, j: "L3") if lamp(u, lo) else None
                    car.box((u, u + 1), tuple(sorted((way * lo, way * hi))), (2, high[0]), top=lit, side=sill, front=lip, tilt=high[1] - high[0])


def mini(car):
    def grille(j, k):
        if k < 1:
            return "steel"
        if 3 <= k < 5 and (1 <= j < 3 or 9 <= j < 11):
            return "F4"
        if 2 <= k < 4 and 4 <= j < 8:
            return "S0"
        return None

    def tail(j, k):
        if k < 1:
            return "steel"
        if 4 <= k < 6 and (1 <= j < 3 or 9 <= j < 11):
            return "F1"
        if 2 <= k < 4 and 4 <= j < 8:
            return "L3"
        return None

    car.box((-11, 13), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-12, 14), v, (2, 9), side=lambda i, k: "steel" if k == 0 else None)
    car.box((7, 14), (-6, 6), (2, 8), front=grille, rear=lambda j, k: "dark")
    car.box((14, 15), (-6, 6), (2, 6), front=grille)
    car.box((-12, -5), (-6, 6), (2, 8), rear=tail, front=lambda j, k: "dark")
    car.box((-13, -12), (-6, 6), (2, 6), rear=tail)
    seat(car, (-5, 1), (-5, 5), 3, 12)
    wheel_of(car, 5, 7)
    car.box((7, 8), (-7, 7), (9, 14), "glass", front=framed(14, 5), rear=framed(14, 5), side=lambda i, k: "iron", top=lambda i, j: "iron")
    car.wheel(9, 9, 3.5, wide=3)
    car.wheel(-8, 9, 3.5, wide=3)


def roadster(car):
    def nose(j, k):
        if k < 1:
            return "dark"
        if k == 2 and (j < 3 or j >= 11):
            return "F4"
        return None

    def tail(j, k):
        if k < 1:
            return "dark"
        if 4 <= k < 6 and (j < 4 or j >= 12):
            return "F1"
        if 2 <= k < 4 and 6 <= j < 10:
            return "L3"
        return None

    def skirt(i, k):
        return "dark" if k == 0 else None

    def vent(i, j):
        return "dark" if i == 2 and 3 <= j < 9 else None

    car.box((-12, 16), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-13, 10), v, (2, 8), side=skirt)
        car.box((10, 17), v, (2, 7), side=skirt)
    car.box((7, 12), (-6, 6), (2, 7), top=vent, rear=lambda j, k: "dark")
    car.box((12, 17), (-6, 6), (2, 6))
    car.box((17, 19), (-7, 7), (2, 5), front=nose)
    car.box((-13, -5), (-6, 6), (2, 7), front=lambda j, k: "dark")
    car.box((-9, -5), (-3, 3), (7, 9))
    car.box((-15, -13), (-8, 8), (2, 9), rear=tail)
    seat(car, (-5, 1), (-5, 5), 3, 10, "dark", head=False)
    wheel_of(car, 5, 6)
    car.box((7, 8), (-7, 7), (8, 11), "glass", front=framed(14, 3, "dark"), rear=framed(14, 3, "dark"), side=lambda i, k: "dark", top=lambda i, j: "dark")
    car.wheel(12, 9, 3.5, "L2", 3)
    car.wheel(-9, 9, 3.5, "L2", 3)


def jeep(car):
    def grille(j, k):
        if 1 <= k < 5 and 3 <= j < 9:
            return "S0" if j % 2 else None
        if 3 <= k < 5 and (1 <= j < 3 or 9 <= j < 11):
            return "F4"
        return None

    def tail(j, k):
        far = math.hypot(j + 0.5 - 6, k + 0.5 - 3.5)
        if far < 1.4:
            return "S3"
        if far < 3.6:
            return "S0"
        if k == 5 and (j < 1 or j >= 11):
            return "F1"
        return None

    car.box((-10, 12), (-6, 6), (4, 5), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((6, 13), v, (4, 11))
        car.box((-4, 6), v, (4, 8))
        car.box((-11, -4), v, (4, 11))
    for v in ((-9, -8), (8, 9)):
        car.box((5, 13), v, (9, 10), "black")
        car.box((-11, -3), v, (9, 10), "black")
    car.box((6, 13), (-6, 6), (4, 11), front=grille, rear=lambda j, k: "dark")
    car.box((13, 15), (-8, 8), (3, 5), "iron")
    car.box((-11, -4), (-6, 6), (4, 11), rear=tail, front=lambda j, k: "dark", top=lambda i, j: "dark" if 1 <= i < 6 and 1 <= j < 11 else None)
    car.box((-13, -11), (-8, 8), (3, 5), "iron")
    seat(car, (-4, 2), (-5, 5), 5, 15, "tan")
    wheel_of(car, 5, 10)
    car.box((6, 7), (-8, 8), (11, 18), "glass", front=framed(16, 7, "black"), rear=framed(16, 7, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    for v in ((-8, -7), (7, 8)):
        car.box((-6, -5), v, (11, 19), "black")
    car.box((-6, -5), (-8, 8), (19, 20), "black")
    car.wheel(9, 9, 4.5, "S3", 3)
    car.wheel(-7, 9, 4.5, "S3", 3)


def kart(car):
    def plate(j, k):
        return "L3" if 2 <= j < 6 and 1 <= k < 4 else None

    car.box((-10, 14), (-5, 5), (2, 3), "iron", near=False)
    car.box((8, 12), (-4, 4), (3, 8), rear=lambda j, k: "dark")
    car.box((12, 14), (-4, 4), (3, 6), front=plate, top=stripe(3, 5))
    car.box((14, 15), (-7, 7), (2, 4), "steel")
    for v in ((-8, -5), (5, 8)):
        car.box((-3, 7), v, (2, 6), top=lambda i, j: "L3" if 3 <= i < 7 else None)
    car.box((-11, -6), (-4, 2), (3, 8), "iron", top=lambda i, j: "S1" if i % 2 else None, rear=lambda j, k: "S1" if k in (1, 3) else None)
    car.box((-10, -7), (2, 4), (3, 6), "steel")
    car.box((-12, -11), (-7, 7), (2, 4), "steel")
    car.box((-5, 1), (-4, 4), (3, 5), "black")
    car.box((-5, -3), (-4, 4), (5, 12), "black", rear=lambda j, k: "paint" if 1 <= j < 7 and 1 <= k < 6 else None)
    wheel_of(car, 6, 8)
    car.wheel(11, 9, 3, "F3", 3)
    car.wheel(-8, 9, 3.5, "F3", 3)


def supercar(car):
    def hood(i, j):
        if i >= 7 and (1 <= j < 4 or 12 <= j < 15):
            return "L3"
        if i >= 8 and 5 <= j < 11:
            return "black"
        if 1 <= i < 3 and (3 <= j < 6 or 10 <= j < 13):
            return "black"
        return None

    def flank(i, k):
        if k == 0:
            return "dark"
        return "black" if 7 <= i < 10 and 2 <= k < 5 else None

    def skirt(i, k):
        return "dark" if k == 0 else None

    def louver(i, j):
        return "black" if i % 2 == 0 and 2 <= j < 10 and i < 7 else None

    def tail(j, k):
        if k < 2:
            return "steel" if k == 0 and 6 <= j < 10 else "black"
        if k == 3 and (j < 6 or j >= 10):
            return "F1"
        return None

    car.box((-12, 17), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-14, -4), v, (2, 9), side=flank, tilt=0.22)
        car.box((-4, 9), v, (2, 7), side=skirt)
    car.box((7, 9), (-6, 6), (2, 7), rear=lambda j, k: "dark")
    car.box((9, 19), (-8, 8), (2, 7), top=hood, side=skirt, tilt=-0.4)
    car.box((19, 20), (-8, 8), (2, 3), "black")
    car.box((-13, -5), (-6, 6), (2, 9), top=louver, front=lambda j, k: "dark", tilt=0.22)
    for v in ((-5, -1), (1, 5)):
        car.box((-9, -5), v, (9, 11), front=lambda j, k: "dark", tilt=0.5)
    car.box((-15, -13), (-8, 8), (2, 7), rear=tail)
    for v in ((-6, -5), (5, 6)):
        car.box((-15, -14), v, (7, 10), "black")
    car.box((-17, -13), (-8, 8), (10, 11), "black", top=lambda i, j: "paint" if j < 2 or j >= 14 else None)
    seat(car, (-5, 1), (-5, 5), 3, 10, "black", head=False)
    wheel_of(car, 5, 6)
    car.box((7, 10), (-7, 7), (7, 10), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(12, 9, 3.5, "L2", 3)
    car.wheel(-9, 9, 4, "L2", 3)


def cabrio(car):
    def skirt(i, k):
        return "dark" if k == 0 else None

    def deck(i, j):
        return "black" if i >= 7 else None

    def tail(wide):
        def fn(j, k):
            if k == 0:
                return "dark"
            if k == 3:
                return "F1"
            return "L3" if k == 1 and wide / 2 - 2 <= j < wide / 2 + 2 else None

        return fn

    car.box((-13, 17), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 7.5, 7, 6.5, 5.5, 4), (6.5, 12.6), (7.5, 12.5), lambda u, lo: lo == 5 and 14 <= u < 17)
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7.5), side=skirt)
        car.box((-9, -5), v, (2, 9), side=skirt, tilt=-0.375)
        car.box((-15, -9), v, (2, 9), side=skirt, tilt=0.5)
    for v in ((-9, -8), (8, 9)):
        car.box((6, 8), v, (7, 9))
    car.box((6, 8), (-5, 5), (2, 7.5), rear=lambda j, k: "dark")
    car.box((-15, -5), (-5, 5), (2, 8), top=deck, front=lambda j, k: "dark", tilt=0.3)
    car.box((-16, -15), (-8, 8), (2, 6), rear=tail(16))
    car.box((-17, -16), (-6, 6), (2, 6), rear=tail(12))
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7.5, 10.5), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(12, 9, 3.5, "S3", 3)
    car.wheel(-9, 9, 4, "S3", 3)


def muscle(car):
    def hood(i, j):
        return "L3" if j in (3, 4, 7, 8) else None

    def skirt(i, k):
        return "steel" if k == 0 else None

    def grille(j, k):
        if k == 0:
            return "steel"
        if 2 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) and k > 2 else "black"
        return None

    def tail(j, k):
        if k == 0:
            return "steel"
        if 3 <= k < 5 and j in (1, 3, 5, 10, 12, 14):
            return "F1"
        return None

    car.box((-13, 17), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-15, 18), v, (2, 8), side=skirt)
    car.box((6, 18), (-6, 6), (2, 8), top=hood, rear=lambda j, k: "dark")
    car.box((18, 19), (-8, 8), (2, 8), front=grille)
    car.box((-15, -5), (-6, 6), (2, 8), top=hood, front=lambda j, k: "dark")
    car.box((-16, -15), (-8, 8), (2, 8), rear=tail)
    car.box((-16, -14), (-8, 8), (8, 9))
    seat(car, (-5, 1), (-5, 5), 3, 10, "black", head=False)
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "steel"), rear=framed(14, 4, "steel"), side=lambda i, k: "steel", tilt=-1.3)
    car.wheel(12, 9, 3.5, "S4", 3)
    car.wheel(-9, 9, 4, "S4", 3)


def classic(car):
    def louver(i, k):
        return "dark" if i % 2 == 0 and 1 <= k < 5 and i < 9 else None

    def grille(j, k):
        return "S1" if j % 2 and 1 <= k < 6 else None

    def spare(j, k):
        far = math.hypot(j + 0.5 - 4, k + 0.5 - 3)
        if far < 1.2:
            return "S4"
        return "S0" if far < 3.4 else None

    car.box((-12, 16), (-5, 5), (3, 4), "dark", near=False)
    car.box((5, 15), (-3, 3), (4, 10), side=louver)
    car.box((15, 16), (-3, 3), (4, 11), "steel", front=grille)
    for v in ((-5, -3), (3, 5)):
        car.box((14, 16), v, (8, 10), "steel", front=lambda j, k: "F4")
    for v in ((-9, -5), (5, 9)):
        car.box((8, 16), v, (8, 9), "black")
        car.box((16, 17), v, (6, 9), "black")
        car.box((4, 8), v, (4, 9), "black", tilt=1)
        car.box((-5, 4), v, (4, 5), "black")
        car.box((-13, -5), v, (8, 9), "black")
        car.box((-14, -13), v, (5, 9), "black")
    for v in ((-6, -4), (4, 6)):
        car.box((-8, 5), v, (4, 9))
    car.box((3, 5), (-4, 4), (4, 10), rear=lambda j, k: "dark")
    car.box((-12, -5), (-6, 6), (4, 9.5), front=lambda j, k: "dark", tilt=0.35)
    car.box((-13, -12), (-4, 4), (4, 10), rear=spare)
    seat(car, (-5, 1), (-4, 4), 5, 11, "leather", head=False)
    wheel_of(car, 3, 9)
    car.box((5, 6), (-5, 5), (10, 14), "glass", front=framed(10, 4, "steel"), rear=framed(10, 4, "steel"), side=lambda i, k: "steel", top=lambda i, j: "steel")
    car.wheel(12, 9, 4, "L3", 2)
    car.wheel(-9, 9, 4, "L3", 2)


def formula(car):
    def intake(j, k):
        return "black" if k >= 1 else None

    car.box((-12, 14), (-4, 4), (2, 3), "dark", near=False)
    for v in ((-6, -4), (4, 6)):
        car.box((-5, 9), v, (2, 7.5))
    car.box((7, 9), (-4, 4), (2, 7.5), rear=lambda j, k: "dark")
    car.box((9, 13), (-4, 4), (2, 6.5), top=lambda i, j: "L3" if j in (3, 4) else None, tilt=-0.3)
    car.box((13, 19), (-2, 2), (2, 5.3), top=lambda i, j: "L3" if j in (1, 2) else None, tilt=-0.4)
    car.box((17, 20), (-8, 8), (2, 3))
    for v in ((-9, -8), (8, 9)):
        car.box((16, 20), v, (2, 5), "black")
    for v in ((-8, -6), (6, 8)):
        car.box((-10, 3), v, (2, 6), front=intake, tilt=0.25)
        car.box((3, 8), v, (2, 4.5))
    car.box((-12, -5), (-4, 4), (2, 7.5), front=lambda j, k: "dark", tilt=0.5)
    car.box((-12, -5), (-2, 2), (2, 11), front=lambda j, k: "black" if k >= 6 else None, tilt=0.8)
    for v in ((-8, -7), (7, 8)):
        car.box((-18, -14), v, (4, 12))
    car.box((-18, -15), (-7, 7), (10.5, 12), "black")
    car.box((-17, -15), (-7, 7), (5, 6), "black")
    car.box((-15, -12), (-1, 1), (3, 6), "dark")
    seat(car, (-5, 1), (-4, 4), 3, 9, "black", head=False)
    wheel_of(car, 5, 6)
    car.wheel(12, 9, 3.5, "S4", 3)
    car.wheel(-9, 9, 4.5, "S4", 3)


def buggy(car):
    def skirt(i, k):
        return "dark" if k == 0 else None

    car.box((-9, 11), (-5, 5), (4, 5), "dark", near=False)
    for v in ((-7, -5), (5, 7)):
        car.box((-8, 6), v, (3, 9), side=skirt)
        car.box((5, 14), v, (3, 10), side=skirt, front=skirt, tilt=-0.55)
    car.box((5, 14), (-5, 5), (3, 10), front=skirt, rear=lambda j, k: "dark", tilt=-0.55)
    for v in ((-5, -3), (3, 5)):
        car.box((10, 12), v, (7, 9.5), "steel", front=lambda j, k: "F4")
    for v in ((-9, -7), (7, 9)):
        car.box((7, 15), v, (8.5, 9.5))
        car.box((-14, -3), v, (10.5, 11.5))
    car.box((-9, -5), (-7, 7), (4, 9), front=lambda j, k: "dark")
    car.box((-13, -9), (-4, 4), (4, 9), "steel", top=lambda i, j: "S1" if j % 2 else None, rear=lambda j, k: "S1" if k in (1, 3) else None)
    for v in ((-6, -5), (5, 6)):
        car.box((-14, -9), v, (7, 8.5), "steel", rear=lambda j, k: "S0")
    for v in ((-7, -6), (6, 7)):
        car.box((-7, -6), v, (9, 17), "black")
    car.box((-7, -6), (-7, 7), (17, 18), "black")
    seat(car, (-5, 1), (-4, 4), 5, 11, "black", head=False)
    wheel_of(car, 4, 9)
    car.box((5, 6), (-7, 7), (10, 14), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    car.wheel(11, 9, 4, "S4", 3)
    car.wheel(-8, 9, 5, "S4", 4)


def tailfin(car):
    def skirt(i, k):
        return "steel" if k in (0, 3) else None

    def grille(j, k):
        if k < 2:
            return "S1"
        return "F4" if k < 4 and j in (1, 2, 13, 14) else None

    def strip(i, j):
        return "steel" if j in (5, 6) else None

    car.box((-14, 17), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-16, 18), v, (2, 8), side=skirt)
        car.box((-17, -8), v, (8, 13), rear=lambda j, k: "F1" if k >= 1 else None, tilt=-0.55)
    car.box((6, 18), (-6, 6), (2, 8), top=strip, rear=lambda j, k: "dark")
    car.box((18, 19), (-8, 8), (2, 8), front=grille)
    car.box((19, 20), (-8, 8), (2, 4), "steel")
    car.box((-16, -5), (-6, 6), (2, 8), front=lambda j, k: "dark")
    car.box((-17, -16), (-8, 8), (2, 8))
    car.box((-18, -17), (-8, 8), (2, 4), "steel")
    seat(car, (-5, 1), (-5, 5), 3, 10, "tan", head=False)
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "steel"), rear=framed(14, 4, "steel"), side=lambda i, k: "steel", tilt=-1.3)
    car.wheel(12, 9, 3.5, "L3", 3)
    car.wheel(-10, 9, 3.5, "L3", 3)


def spider(car):
    def door(i, k):
        if k == 0:
            return "dark"
        return "black" if i < 3 and 2 <= k < 5 else None

    def deck(i, j):
        return "black" if 2 <= i < 10 else None

    def tail(j, k):
        if k == 0:
            return "dark"
        if k in (2, 3) and (1 <= j < 3 or 13 <= j < 15):
            return "F1"
        return "black" if 1 <= k < 4 and 4 <= j < 12 else None

    car.box((-14, 16), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 7.5, 7, 6.5, 5.5, 4), (5.5, 10.6), (7, 10.5), lambda u, lo: 11 <= u < 13 if lo == 7 else 13 <= u < 16)
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7), side=door)
        car.box((-11, -5), v, (2, 9.5), side=sill, tilt=-0.42)
        car.box((-17, -11), v, (2, 9.5), side=sill, tilt=0.4)
    car.box((6, 8), (-5, 5), (2, 7), rear=lambda j, k: "dark")
    car.box((-17, -5), (-3, 3), (2, 7), top=deck, front=lambda j, k: "dark")
    for v in ((-5, -3), (3, 5)):
        car.box((-17, -5), v, (2, 10.5), front=lambda j, k: "dark", tilt=0.3)
    car.box((-18, -17), (-8, 8), (2, 7), rear=tail)
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7, 10), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(11, 9, 3.5, "S4", 3)
    car.wheel(-11, 9, 4, "S4", 3)


def speedster(car):
    def tail(j, k):
        if k < 2:
            return "black"
        return "F1" if k == 3 else None

    car.box((-13, 17), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 8, 7.5, 7, 6, 4.5), (5.5, 12.6), (6.5, 12.5), lambda u, lo: lo == 5 and u == 17)
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 6.5), side=sill)
        car.box((-16, -5), v, (2, 8), side=sill, tilt=0.18)
    car.box((6, 8), (-5, 5), (2, 6.5), rear=lambda j, k: "dark")
    car.box((7, 8), (-6, 6), (6.5, 8), "black")
    car.box((-16, -5), (-5, 5), (2, 6.5), front=lambda j, k: "dark")
    for v in ((-5, -1), (1, 5)):
        car.box((-13, -5), v, (6.5, 10), front=lambda j, k: "black", tilt=0.42)
    car.box((-17, -16), (-8, 8), (2, 6), rear=tail)
    seat(car, (-5, 1), (-5, 5), 3, 9, "black", head=False)
    wheel_of(car, 5, 5)
    car.wheel(12, 9, 3.5, "S3", 3)
    car.wheel(-10, 9, 4, "S3", 3)


def suv(car):
    def flank(i, k):
        return "black" if k in (0, 3) else None

    def grille(j, k):
        if k == 0:
            return "dark"
        if 3 <= k < 6 and (1 <= j < 3 or 13 <= j < 15):
            return "L3"
        return "black" if k in (2, 4, 6) and 4 <= j < 12 else None

    def tail(j, k):
        far = math.hypot(j + 0.5 - 8, k + 0.5 - 4)
        if far < 1.6:
            return "S3"
        if far < 3.6:
            return "steel"
        if k < 1:
            return "dark"
        return "F1" if k in (1, 2) and (j < 2 or j >= 14) else None

    def blink(i, j):
        return "F3" if i >= 7 and j in (0, 15) else None

    car.box((-12, 14), (-6, 6), (4, 5), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-14, 15), v, (4, 12), side=flank)
    for v in ((-9, -8), (8, 9)):
        car.box((7, 15), v, (9, 10), "black")
        car.box((-13, -5), v, (9, 10), "black")
        car.box((-4, 7), v, (2.5, 4.5), "black")
    car.box((6, 15), (-8, 8), (4, 12), top=blink, front=grille, rear=lambda j, k: "dark")
    car.box((15, 16), (-8, 8), (4, 6), "dark")
    car.box((-14, -5), (-6, 6), (4, 12), front=lambda j, k: "dark")
    car.box((-10, -6), (-8, 8), (12, 14), "black")
    car.box((-15, -14), (-8, 8), (4, 12), rear=tail)
    seat(car, (-4, 2), (-5, 5), 5, 15, "black")
    wheel_of(car, 5, 11)
    car.box((6, 7), (-8, 8), (12, 18), "glass", front=framed(16, 6, "black"), rear=framed(16, 6, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    car.wheel(10, 9, 4.5, "S3", 3)
    car.wheel(-9, 9, 4.5, "S3", 3)


def bar(car, u, z, half=6, grip=2):
    for v in ((-half, 0), (0, half)):
        car.box(u, v, z, "steel", top=lambda i, j, lo=v[0]: "black" if (j < grip if lo else j >= half - grip) else None,
                side=lambda i, k: "black")


def kickboard(car):
    car.box((-6, 8), (-2.5, 2.5), (1.5, 3), top=lambda i, j: "black" if 2 <= i < 11 and 1 <= j < 4 else None, near=False)
    car.box((-11, -6), (-1.5, 1.5), (5, 6), rear=lambda j, k: "F1")
    car.box((-7, -6), (-1.5, 1.5), (3, 5), "dark")
    car.box((8, 10), (-1, 1), (3, 12), front=lambda j, k: "F4" if k == 8 else None)
    car.box((7, 8.5), (-1, 1), (12, 22), "steel")
    car.box((6.5, 9), (-1.5, 1.5), (23.5, 24.5), "black")
    bar(car, (7, 8.5), (22, 23.5), 5.5)
    car.single(-8.5, 2.5, "S3", 3)
    car.single(10, 2.5, "S3", 3)


def scooter(car):
    def tail(j, k):
        return "F1" if k >= 1 and 1 <= j < 5 else None

    def face(j, k):
        return "F4" if k >= 3 and 1 <= j < 3 else None

    car.box((1, 12), (-3, 3), (3, 4.5), "dark", near=False)
    car.box((-6, 2), (-3, 3), (3, 9.5))
    car.box((-11, -6), (-3, 3), (4.5, 9.5), rear=tail, tilt=0.5)
    for v in ((-4.5, -3), (3, 4.5)):
        car.box((-10, -1), v, (4, 8.5), side=sill, tilt=0.35)
        car.box((10, 12), v, (3, 14), side=sill)
    car.box((-8, 2), (-2.5, 2.5), (9.5, 11), "leather", near=False)
    car.box((11.5, 13), (-3, 3), (3, 16), rear=lambda j, k: "dark")
    car.box((11, 13), (-2, 2), (16, 22), front=face)
    car.box((13, 18), (-1.5, 1.5), (6.5, 8))
    bar(car, (9.5, 11), (20.5, 22))
    car.single(-7, 3, "L3", 3)
    car.single(14.5, 3, "L3", 3)


def motorcycle(car):
    def fins(i, k):
        return "steel" if k % 2 == 1 and 3 <= i < 9 else None

    def lens(j, k):
        return "F4" if 0 < k < 3 and 0 < j < 4 else None

    car.box((-12, -5), (-2, 2), (9.5, 11.5), rear=lambda j, k: "F1" if k else None, tilt=-0.2)
    car.box((-6, 3), (-2.5, 2.5), (10, 11), "leather", near=False)
    car.box((-3, 9), (-2, 2), (3, 9.5), "dark", side=fins, near=False)
    car.box((2, 11), (-2.5, 2.5), (9.5, 14.5), near=False, tilt=0.3)
    car.box((-11, 2), (2, 3.5), (3, 4.5), "steel", rear=lambda j, k: "black")
    for v in ((-3.5, -2), (2, 3.5)):
        car.box((6, 10), v, (4.5, 5.5), "iron")
        car.box((14, 15.5), v, (5, 10), "steel")
        car.box((13, 14.5), v, (10, 14.5), "steel")
        car.box((12, 13.5), v, (14.5, 19), "steel")
    car.box((12, 18.5), (-1.5, 1.5), (9.5, 10.5))
    car.box((13, 15), (-2.5, 2.5), (15, 19), "steel", front=lens)
    car.box((10.5, 12), (-1, 1), (14, 20.5), "black")
    bar(car, (9.5, 11), (20.5, 22))
    car.single(-7, 4.5, "S4", 3)
    car.single(15, 4.5, "S4", 3)


def toy_horse(car):
    def face(i, k):
        return "OUT" if (i, k) == (3, 2) else None

    car.box((-8, 8), (-2.5, 2.5), (2.5, 4), "wood", near=False)
    for at in (-6, 3.5):
        car.box((at, at + 2.5), (-2.5, 2.5), (4, 8), near=False)
    car.box((-7.5, 6.5), (-2.5, 2.5), (8, 12.5), near=False)
    car.box((-4, 2), (-3, 3), (12.5, 13.5), "red", near=False)
    car.box((6, 9.5), (-2, 2), (11, 19), sway=-3)
    car.box((5, 6), (-1, 1), (12, 20.5), "tan", sway=-3)
    car.box((6.5, 12.5), (-2, 2), (17.5, 21.5), side=face)
    car.box((12.5, 14), (-1.5, 1.5), (17.5, 20))
    for v in ((-2, -1), (1, 2)):
        car.box((7, 8.5), v, (21.5, 23))
    car.box((8.5, 10), (-4.5, 4.5), (19, 20.5), "wood")
    car.box((-9.5, -7.5), (-1, 1), (5, 11.5), "tan", sway=-1.5)
    car.wheel(5, 4.5, 2.5, "F3", 1.5)
    car.wheel(-5, 4.5, 2.5, "F3", 1.5)


def bicycle(car):
    def weave(a, k):
        return "P1" if (a + k) % 2 else None

    car.box((-4, 1.5), (-2, 2), (12.5, 14), "black", near=False)
    car.box((-2.5, -0.5), (-1.25, 1.25), (5, 12.5), near=False, sway=3.5)
    car.box((-3, 8.5), (-1.25, 1.25), (10, 12.5), near=False)
    car.box((7.5, 9.5), (-1.25, 1.25), (5, 12), sway=-5.5)
    car.box((-7, 3), (-1, 1), (4, 5.5), "steel", near=False)
    car.box((-2.5, -0.5), (-1, 1), (5, 11), "steel", near=False, sway=-4.5)
    car.box((-10.5, -3.5), (-1.25, 1.25), (10, 11))
    car.box((10, 16.5), (-1.25, 1.25), (10, 11))
    car.box((9, 10.5), (-1, 1), (5, 15), "steel", sway=2.5)
    car.box((8.5, 10), (-1, 1), (15, 19), "steel")
    car.box((10.5, 14.5), (-3, 3), (13.5, 17.5), "tan", top=lambda i, j: "T2" if 0 < i < 3 and 0 < j < 5 else None, side=weave, front=weave, rear=weave)
    bar(car, (8.5, 10), (19, 20.5), 5)
    car.single(-7, 5, "L3", 2.5)
    car.single(13, 5, "L3", 2.5)


def superbike(car):
    def cowl(i, k):
        return "black" if 3 <= i < 7 and 1 <= k < 4 else None

    def lens(j, k):
        return "F4" if 2 <= k < 4 and j != 2 else None

    car.box((-5, 2), (-2.5, 2.5), (10, 11.5), "black", near=False)
    car.box((-12, -5), (-2, 2), (10.5, 14.5), rear=lambda j, k: "F1" if k >= 2 else None, tilt=-0.4)
    car.box((-3, 10.5), (-2.5, 2.5), (3.5, 9.5), side=cowl, near=False)
    car.box((2, 9), (-2.5, 2.5), (9.5, 14.5), near=False, tilt=0.35)
    car.box((9, 15), (-2.5, 2.5), (8, 16), front=lens, tilt=-0.9)
    car.box((9, 12), (-2, 2), (16, 19), "glass", tilt=-1)
    car.box((-11, -1), (2.5, 4), (5, 7), "steel", rear=lambda j, k: "black")
    for v in ((-3.5, -2.5), (2.5, 3.5)):
        car.box((13.5, 15), v, (4.5, 10), "gold")
    car.box((11.5, 18.5), (-1.5, 1.5), (9.3, 10.3))
    bar(car, (7.5, 9), (16, 17.5), 5)
    car.single(-7.5, 4.5, "F3", 4)
    car.single(15, 4.5, "F3", 3)


GAIT = ((1, 3.5), (-1, -3), (1, -3.5), (-1, 3))


def legs(car, front, hind, half, tall, mat, hoof, thick=2.5):
    def foot(a, k):
        return hoof if k < 2 else None

    for at, pair in ((front, GAIT[:2]), (hind, GAIT[2:])):
        for side, sway in pair:
            v = tuple(sorted((side * half, side * (half - 2))))
            car.box((at, at + thick), v, (0, tall + 1), mat, side=foot, front=foot, rear=foot, sway=sway * car.phase)


def steed(car, coat, hair, tack, hoof="black", horn=False, wings=False, blaze=None):
    def face(i, k):
        return "OUT" if (i, k) == (4, 2) else None

    def nose(j, k):
        return "OUT" if k == 1 and j in (0, 3) else blaze if j in (1, 2) else None

    legs(car, 4.5, -12, 3.5, 8, coat, hoof, 3)
    car.box((-13, 8), (-3.5, 3.5), (8, 15), coat, near=False)
    car.box((-13.5, -9), (-3, 3), (10, 15.5), coat, near=False)
    car.box((8, 13), (-2.5, 2.5), (11, 22), coat, sway=-5)
    car.box((6.5, 8), (-1.25, 1.25), (14, 23.5), hair, sway=-5)
    car.box((9.5, 15.5), (-2.5, 2.5), (20, 24.5), coat, side=face, front=lambda j, k: blaze if j in (2, 3) else None, top=lambda i, j: blaze if i > 2 and j in (2, 3) else None)
    car.box((15.5, 18.5), (-2, 2), (18.5, 22.5), coat, front=nose, top=lambda i, j: blaze if j in (1, 2) else None)
    for v in ((-2.5, -1), (1, 2.5)):
        car.box((10, 11.5), v, (24.5, 26.5), coat)
    car.box((11.5, 14), (-1, 1), (24.5, 25.5), hair)
    car.box((-15.5, -13), (-1.5, 1.5), (4, 14.5), hair, sway=-1.5 - 2 * car.phase)
    car.box((-4.5, 3.5), (-4, 4), (15, 16), tack, near=False)
    car.box((-4.5, -3), (-3, 3), (16, 17.5), tack, near=False)
    for v in ((-4, -3.5), (3.5, 4)):
        car.box((-3, 2), v, (11, 15), tack, near=False)
    if horn:
        car.box((12, 14), (-1, 1), (24.5, 27.5), "gold", sway=-1)
    if wings:
        def feather(i, j):
            return "L2" if i % 3 == 2 else None

        for side in (-1, 1):
            for n, (lo, hi) in enumerate(((3.5, 6.5), (6.5, 9), (9, 11))):
                low = 14 + n * (-1 if car.phase else 1.5)
                car.box((-8 - 2 * n, 3 - 2 * n), tuple(sorted((side * lo, side * hi))), (low, low + 1.5), "white", top=feather, rear=lambda j, k: "L2")


def horse(car):
    steed(car, "bay", "black", "leather", blaze="L3")


def unicorn(car):
    steed(car, "white", "violet", "violet", "gold", horn=True)


def pegasus(car):
    steed(car, "cream", "gold", "glass", "gold", wings=True)


def camel(car):
    def face(i, k):
        return "OUT" if (i, k) == (4, 2) else None

    def fringe(i, k):
        return "F3" if k == 0 else None

    def tuft(i, j):
        return "leather"

    legs(car, 4, -11, 3.5, 10, "tan", "leather", 3)
    car.box((-12, 8), (-3.5, 3.5), (10, 16), "tan", near=False)
    car.box((-10.5, -4.5), (-3, 3), (16, 20.5), "tan")
    car.box((-9.5, -5.5), (-2, 2), (20.5, 22), "tan", top=tuft)
    car.box((3.5, 8.5), (-3, 3), (16, 20), "tan")
    car.box((4.5, 7.5), (-2, 2), (20, 21.5), "tan", top=tuft)
    car.box((-4.5, 3.5), (-4, 4), (16, 17), "red", near=False)
    for v in ((-4, -3.5), (3.5, 4)):
        car.box((-4.5, 3.5), v, (11.5, 16), "red", side=fringe, near=False)
    car.box((8, 11), (-2, 2), (10.5, 15), "tan")
    car.box((10, 13.5), (-2, 2), (12, 24), "tan", sway=-3)
    car.box((10, 16), (-2, 2), (22, 25.5), "tan", side=face)
    car.box((16, 18.5), (-1.75, 1.75), (21.5, 24), "tan", front=lambda j, k: "OUT" if k == 1 and j in (0, 2) else None)
    for v in ((-2, -1), (1, 2)):
        car.box((10.5, 12), v, (25.5, 27), "tan")
    car.box((-13.5, -12), (-1, 1), (8, 15), "leather", sway=-1 - 1.5 * car.phase)


def sled(car):
    def glide(i, k):
        return "S4" if (i + 2 * car.phase) % 4 < 2 else "S2"

    def trim(i, k):
        return "F3" if k == 0 else None

    def twinkle(j):
        return "F4" if (j + car.phase) % 2 else "F3"

    for v in ((-8, -6), (6, 8)):
        car.box((-13, 13), v, (0, 2), "steel", top=glide, side=glide)
        car.box((13, 15), v, (0, 5), "steel")
        car.box((14.5, 16.5), v, (5, 9), "steel")
        car.box((12.5, 15.5), v, (9, 11), "gold")
        for at in (-9, 5):
            car.box((at, at + 2), v, (2, 4), "dark")
        car.box((-12, -2), v, (4, 11), side=trim, tilt=-0.4)
        car.box((-2, 10), v, (4, 9.5), side=trim, tilt=0.3)
    car.box((-11, 10), (-6, 6), (4, 5), "dark", near=False)
    car.box((10, 12), (-8, 8), (4, 10.5), front=lambda j, k: twinkle(j) if k == 5 else None, rear=lambda j, k: "dark")
    car.box((-14, -12), (-8, 8), (4, 15), rear=lambda j, k: twinkle(j) if k == 9 or (k == 5 and 6 <= j < 10) else None, front=lambda j, k: "dark")
    car.box((-15, -12.5), (-6, 6), (15, 16.5), "gold")
    car.box((-11.5, -6.5), (-4, 4), (5, 11), "tan", top=lambda i, j: "P1" if (i + j) % 3 == 0 else None)
    car.box((-10.5, -7.5), (-2, 2), (11, 12.5), "red", top=lambda i, j: "F3" if j in (1, 2) else None)
    seat(car, (-5, 1), (-5, 5), 5, 12, "red", head=False)


KINDS = {
    "kickboard": (kickboard, 4),
    "toy_horse": (toy_horse, 6),
    "kart": (kart, -2),
    "bicycle": (bicycle, 7),
    "scooter": (scooter, 4),
    "mini": (mini, -3),
    "sled": (sled, 0),
    "buggy": (buggy, 1),
    "camel": (camel, 10),
    "roadster": (roadster, -3),
    "jeep": (jeep, 2),
    "horse": (horse, 9),
    "tailfin": (tailfin, -3),
    "motorcycle": (motorcycle, 4),
    "muscle": (muscle, -3),
    "classic": (classic, -1),
    "suv": (suv, 1),
    "cabrio": (cabrio, -3),
    "superbike": (superbike, 4),
    "formula": (formula, -3),
    "unicorn": (unicorn, 9),
    "supercar": (supercar, -3),
    "spider": (spider, -3),
    "pegasus": (pegasus, 9),
    "speedster": (speedster, -3),
}
SLIM = {"kickboard": (11, 4, 0), "toy_horse": (10, 4.5, 0), "bicycle": (14, 4, 3), "scooter": (14, 4.5, 4), "camel": (12, 5, 0), "horse": (12, 5, 0),
        "motorcycle": (15.5, 4.5, 4), "superbike": (15.5, 4.5, 4), "unicorn": (12, 5, 0), "pegasus": (12, 5, 0)}
POSES = {"kickboard": "grip"}
QUIET = ("kickboard", "toy_horse", "bicycle", "sled", "camel", "horse", "unicorn", "pegasus")
ANIMALS = ("camel", "horse", "unicorn", "pegasus")


def frames(kind, facing, paint=PAINT):
    out = []
    for phase in range(PHASES):
        car = Car(facing, phase, paint)
        KINDS[kind][0](car)
        out += car.finish()
    return out


def sheet(kind):
    img = Image.new("RGBA", (W * PHASES * 2, H * len(FACINGS)), (0, 0, 0, 0))
    for j, facing in enumerate(FACINGS):
        for i, frame in enumerate(frames(kind, facing)):
            img.paste(frame, (i * W, j * H))
    return img


def shape():
    return {"frame_width": W, "frame_height": H, "anchor": {"x": SPOT[0], "y": SPOT[1]}, "directions": list(FACINGS), "phases": PHASES, "fps": FPS,
            "paint": ["#%02x%02x%02x" % PALETTE[name] for name in reversed(PAINT)], "smoke": exhaust.shape()}


def meta(kind):
    long, wide, ahead = SLIM.get(kind, SHADOW)
    return {"name": kind, "file": "out/characters/vehicle/%s.png" % kind, "bodies": [figure["name"] for figure in character.FIGURES], "lift": KINDS[kind][1],
            "pose": POSES.get(kind, "sit"), "slim": kind in SLIM, "smoke": kind not in QUIET, "shadow": {"long": long, "wide": wide, "ahead": ahead}}


def build():
    return [(sheet(kind), meta(kind)) for kind in KINDS]


def save():
    folder = ROOT / "out" / "characters" / "vehicle"
    folder.mkdir(parents=True, exist_ok=True)
    exhaust.save()
    for old in folder.glob("*.png"):
        old.unlink()
    metas = []
    for img, meta in build():
        img.save(ROOT / meta["file"])
        metas.append(meta)
    return metas


def main():
    path = ROOT / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["ride"] = shape()
    manifest["vehicles"] = save()
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
