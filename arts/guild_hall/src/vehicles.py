import json
import math
from pathlib import Path

from PIL import Image

import character
import exhaust
from iso import Iso
from palette import PALETTE, shift

ROOT = Path(__file__).resolve().parent.parent
FACINGS = character.DIRECTIONS
TAU = 2 * math.pi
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
    "snow": ("L3", "C2", "L2"),
    "pearl": ("L3", "L3", "C2"),
    "violet": ("U2", "U2", "U1"),
    "gold": ("F3", "G3", "G2"),
    "red": ("R3", "R2", "R1"),
    "crimson": ("H3", "H2", "H1"),
    "ember": ("S1", "S0", "S0"),
}


class Cut:
    def __init__(self, w, h, spot, rest, phases, fps):
        self.w, self.h, self.spot, self.rest, self.phases, self.fps, self.steps = w, h, spot, rest, phases, fps, rest + phases

    def shape(self):
        return {"frame_width": self.w, "frame_height": self.h, "anchor": {"x": self.spot[0], "y": self.spot[1]}, "rest": self.rest, "phases": self.phases, "fps": self.fps}


WHEELS = Cut(64, 56, (32, 40), 0, 2, 8)
STEEDS = Cut(88, 80, (44, 63), 1, 8, 20)


class Canvas(Iso):
    def __init__(self, cut):
        Iso.__init__(self, cut.w, cut.h, *cut.spot)
        self.tag = [False] * (cut.w * cut.h)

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
    def __init__(self, facing, step, paint=PAINT, cut=WHEELS):
        turn = math.radians(45 * (FACINGS.index(facing) + 1))
        self.cos, self.sin = round(math.cos(turn), 9), round(math.sin(turn), 9)
        self.du, self.dv = self.cos + self.sin, self.cos - self.sin
        self.cut, self.phase = cut, step
        self.beat = None if step < cut.rest else (step - cut.rest) / cut.phases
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
        w, h, spot = self.cut.w, self.cut.h, self.cut.spot
        spots = [(spot[0] + a - b, spot[1] + (a + b) / 2 - z) for a, b, z in ((*self.floor(u, v), z) for u, v, z in part.corners)]
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        return max(0, math.floor(min(xs)) - 1), min(w - 1, math.ceil(max(xs)) + 1), max(0, math.floor(min(ys)) - 1), min(h - 1, math.ceil(max(ys)) + 1)

    def finish(self):
        w, h, spot = self.cut.w, self.cut.h, self.cut.spot
        c = Canvas(self.cut)
        for part in self.parts:
            x0, x1, y0, y1 = self.frame(part)
            for y in range(y0, y1 + 1):
                down = y + 0.5 - spot[1]
                for x in range(x0, x1 + 1):
                    across = (x + 0.5 - spot[0]) / 2
                    a, b = down + across, down - across
                    got = part.hit(self, a * self.cos + b * self.sin, b * self.cos - a * self.sin)
                    if got:
                        c.set(x, y, got[1], got[0], part.near)
        c.crease(4, -1)
        c.outline("OUT")
        back, front = Image.new("RGBA", (w, h), (0, 0, 0, 0)), Image.new("RGBA", (w, h), (0, 0, 0, 0))
        whole = c.image()
        for y in range(h):
            for x in range(w):
                if c.col[y * w + x] is not None:
                    (front if c.tag[y * w + x] else back).putpixel((x, y), whole.getpixel((x, y)))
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


GRAND = 1.35
GALLOP = {"front": (0.4, 0.5), "hind": (0, 0.1), "duty": 0.35, "reach": (4.5, 5.5), "lift": 3.5, "bend": 2.2, "hock": 0.8}
PACE = {"front": (0, 0.5), "hind": (0.06, 0.56), "duty": 0.45, "reach": (3.5, 4), "lift": 3, "bend": 2, "hock": 0.5}


def stride(beat, duty, reach, lift):
    if beat < duty:
        return reach * (1 - 2 * beat / duty), 0, 0
    swing = math.pi * (beat - duty) / (1 - duty)
    return -reach * math.cos(swing), lift * math.sin(swing), math.sin(swing)


def legs(car, front, hind, half, tall, mat, hoof, thick=2.5, gait=GALLOP, q=lambda x: x, size=1):
    def foot(a, k):
        return hoof if k < round(2 * size) else None

    top = q(tall) + 1
    for n, (name, at, way) in enumerate((("front", front, 1), ("hind", hind, -1))):
        for side, late in zip((1, -1), gait[name]):
            u, v = (q(at), q(at) + q(thick)), tuple(sorted((side * q(half), side * q(half - 2))))
            if car.beat is None:
                car.box(u, v, (0, top), mat, side=foot, front=foot, rear=foot)
                continue
            reach, rise, bent = stride((car.beat - late) % 1, gait["duty"], gait["reach"][n] * size, gait["lift"] * size)
            knee = rise + (top - rise) / 2
            lean = reach / 2 + way * gait["bend"] * size * bent - (gait["hock"] * size if way < 0 else 0)
            car.box(u, v, (knee, top), mat, sway=lean)
            car.box((u[0] + lean, u[1] + lean), v, (rise, knee), mat, side=foot, front=foot, rear=foot, sway=reach - lean)


def spire(car, at, base, tall, lean=0.25):
    def twist(a, k):
        return "F4" if k % 3 == 1 else None

    low = round(tall * 0.4)
    z = base
    for half, rise in ((1.5, low), (1.1, tall - low - 2), (0.5, 2)):
        mid = at + lean * (z + rise - base)
        car.box((mid - half, mid + half), (-half, half), (z, z + rise), "gold", side=twist, front=twist, rear=twist, sway=-lean * rise)
        z += rise


PLUME = ((2.2, 0, 3.5), (2.2, 0.8, 5.5), (2.2, 1.2, 7.5), (2.2, 0.6, 9), (2, -0.8, 9.8), (1.6, -2.8, 8.5), (1.2, -5, 6.5), (1, -7.5, 4))
TUCK = ((13, 15, 2, 6, 0), (15, 17, 0, 8.5, 0.5), (17, 19, -2, 10, 1), (19, 21, -5, 9, 1), (21, 22.5, -9, 6, 0.5))
SPAN = 1.2
LOCKS = (1, 2, 2, 4, 3, 5, 4, 4, 5, 5, 4, 3, 3, 2, 2, 2)


def quill(car, side, u, v, z, row=None, steep=True):
    shaded = steep and side * car.dv < -1e-6
    body, edge = ("L2", "L1") if shaded else ("L3", "L2")
    mark = None if row is None else math.floor((u[1] - u[0]) * row)

    def feather(i, k):
        return edge if i < 2 or i == mark else body

    car.box(u, tuple(sorted((side * v[0], side * v[1]))), z, "white", side=feather, top=feather, rear=lambda j, k: edge if k == 0 else body)


def plumes(car, size):
    for side in (-1, 1):
        if car.beat is None:
            for low, high, lead, chord, out in TUCK:
                low, high, lead, chord = 13 + (low - 13) * SPAN, 13 + (high - 13) * SPAN, 2 + (lead - 2) * SPAN, chord * SPAN
                quill(car, side, ((lead - chord) * size, lead * size), ((3 + out) * size, (4.5 + out) * size), (low * size, high * size))
            continue
        theta, bend = 50 + 22 * math.cos(TAU * car.beat), 1 - 5 * math.sin(TAU * car.beat)
        v, z = 3 * size, 14.5 * size
        for n, (step, lead, chord) in enumerate(PLUME):
            step, lead, chord = step * SPAN, lead * SPAN, chord * SPAN
            turn = math.radians(theta + bend * n)
            v1, z1 = v + step * size * math.cos(turn), z + step * size * math.sin(turn)
            low_v, low_z, front = min(v, v1), min(z, z1), (lead + 1) * size
            quill(car, side, (front - chord * size, front), (low_v, max(v, v1, low_v + 2)), (low_z, max(z, z1, low_z + 1.6)), 0.42 if chord * size >= 9 else None, theta > 45)
            v, z = v1, z1


def hemmed(edge):
    return lambda i, k: edge if k == 0 else None


def tresses(car, q, nod, coat, hair, edge):
    hem = hemmed(edge)
    run = car.beat is not None
    top, low = q(22) - nod, q(11)
    lean = (q(-5) - nod) / (top - low)
    tall = top + 0.5 - (low + q(1))
    flow = (0.6 + 0.3 * math.sin(TAU * car.beat)) * q(1) if run else 0

    def lock(i, k):
        wide = LOCKS[min(k, len(LOCKS) - 1)]
        return None if i < wide else edge if i == wide else coat

    car.box((q(6) + nod, q(8) + nod), (q(-1.5), q(1.5)), (q(13), q(24) - nod), hair, sway=q(-5) - nod, side=hem, rear=hem)
    for side in (-1, 1):
        car.box((q(8) + nod - 0.5, q(8) + nod + q(4.5)), tuple(sorted((side * q(2.5), side * q(3.25)))), (low + q(1), top + 0.5), hair, sway=lean * tall - flow * 3,
                side=lock, rear=lock, front=lambda j, k: coat)
    car.box((q(11.5) + nod, q(14.5) + nod), (q(-1.25), q(1.25)), (q(24.5) - nod, q(26) - nod), hair)


def brush(car, q, hair, edge):
    hem = hemmed(edge)
    if car.beat is None:
        car.box((q(-15.5), q(-12.5)), (q(-2), q(2)), (q(2.5), q(15.5)), hair, sway=q(-2), side=hem, rear=hem)
        car.box((q(-14.5), q(-12.5)), (q(-1.25), q(1.25)), (q(13), q(17)), hair, sway=q(-1))
        return
    wave = math.sin(TAU * car.beat)
    car.box((q(-15.5), q(-12.5)), (q(-2), q(2)), (q(8.5) + wave, q(15.5)), hair, sway=q(-5.5) - 1.5 * wave, side=hem, rear=hem)
    car.box((q(-14.5), q(-12.5)), (q(-1.25), q(1.25)), (q(13), q(17)), hair, sway=q(-2.5) - wave)


def steed(car, coat, hair, tack, hoof="black", horn=0, wings=False, blaze=None, size=1, flowing=False, edge="L2", collar=None):
    def q(x):
        return x if size == 1 else round(x * size * 2) / 2

    eye, nostril, snout = (int(4.6 * size), int(2.5 * size)), round(size), math.ceil(q(2) * 2)

    def face(i, k):
        return "OUT" if (i, k) == eye else None

    def nose(j, k):
        return "OUT" if k == nostril and j in (0, snout - 1) else blaze if j in (1, 2) else None

    run = car.beat is not None
    nod = round(math.cos(TAU * (car.beat - 0.45))) if run else 0
    legs(car, 4.5, -12, 3.5, 8, coat, hoof, 3, GALLOP, q, size)
    car.box((q(-13), q(8)), (q(-3.5), q(3.5)), (q(8), q(15)), coat, near=False)
    car.box((q(-13.5), q(-9)), (q(-3), q(3)), (q(10), q(15.5)), coat, near=False)
    car.box((q(8) + nod, q(13) + nod), (q(-2.5), q(2.5)), (q(11), q(22) - nod), coat, sway=q(-5) - nod)
    if flowing:
        tresses(car, q, nod, coat, hair, edge)
    else:
        car.box((q(6.5) + nod, q(8) + nod), (q(-1.25), q(1.25)), (q(14), q(23.5) - nod), hair, sway=q(-5) - nod)
    car.box((q(9.5) + nod, q(15.5) + nod), (q(-2.5), q(2.5)), (q(20) - nod, q(24.5) - nod), coat, side=face,
            front=lambda j, k: blaze if j in (2, 3) else None, top=lambda i, j: blaze if i > 2 and j in (2, 3) else None)
    car.box((q(15.5) + nod, q(18.5) + nod), (q(-2), q(2)), (q(18.5) - nod, q(22.5) - nod), coat, front=nose, top=lambda i, j: blaze if j in (1, 2) else None)
    for v in ((q(-2.5), q(-1)), (q(1), q(2.5))):
        car.box((q(10) + nod, q(11.5) + nod), v, (q(24.5) - nod, q(26.5) - nod), coat)
    if not flowing:
        car.box((q(11.5) + nod, q(14) + nod), (q(-1), q(1)), (q(24.5) - nod, q(25.5) - nod), hair)
    if flowing:
        brush(car, q, hair, edge)
    elif run:
        wave = math.sin(TAU * car.beat)
        car.box((q(-15.5), q(-13)), (q(-1.5), q(1.5)), (q(7) + wave, q(14.5)), hair, sway=q(-5.5) - 1.5 * wave)
    else:
        car.box((q(-15.5), q(-13)), (q(-1.5), q(1.5)), (q(4), q(14.5)), hair, sway=q(-1.5))
    car.box((q(-4.5), q(3.5)), (q(-4), q(4)), (q(15), q(16)), tack, near=False)
    car.box((q(-4.5), q(-3)), (q(-3), q(3)), (q(16), q(17.5)), tack, near=False)
    for v in ((q(-4), q(-3.5)), (q(3.5), q(4))):
        car.box((q(-3), q(2)), v, (q(11), q(15)), tack, near=False)
    if collar:
        car.box((q(7.25), q(8.25)), (q(-3.75), q(3.75)), (q(9.5), q(15.25)), collar)
    if horn:
        spire(car, q(14) + nod, q(24.5) - nod, horn)
    if wings:
        plumes(car, size)


def horse(car):
    steed(car, "bay", "black", "leather", blaze="L3")


def unicorn(car):
    steed(car, "white", "violet", "violet", "gold", horn=13, size=GRAND)


def pegasus(car):
    steed(car, "snow", "pearl", "glass", "gold", wings=True, size=GRAND, flowing=True)


def red_hare(car):
    steed(car, "crimson", "ember", "gold", "black", blaze="F3", size=GRAND, flowing=True, edge="F2", collar="gold")


def camel(car):
    def face(i, k):
        return "OUT" if (i, k) == (4, 2) else None

    def fringe(i, k):
        return "F3" if k == 0 else None

    def tuft(i, j):
        return "leather"

    run = car.beat is not None
    nod = round(math.cos(TAU * (car.beat - 0.3))) if run else 0
    legs(car, 4, -11, 3.5, 10, "tan", "leather", 3, PACE)
    car.box((-12, 8), (-3.5, 3.5), (10, 16), "tan", near=False)
    car.box((-10.5, -4.5), (-3, 3), (16, 20.5), "tan")
    car.box((-9.5, -5.5), (-2, 2), (20.5, 22), "tan", top=tuft)
    car.box((3.5, 8.5), (-3, 3), (16, 20), "tan")
    car.box((4.5, 7.5), (-2, 2), (20, 21.5), "tan", top=tuft)
    car.box((-4.5, 3.5), (-4, 4), (16, 17), "red", near=False)
    for v in ((-4, -3.5), (3.5, 4)):
        car.box((-4.5, 3.5), v, (11.5, 16), "red", side=fringe, near=False)
    car.box((8, 11), (-2, 2), (10.5, 15), "tan")
    car.box((10 + nod, 13.5 + nod), (-2, 2), (12, 24 - nod), "tan", sway=-3 - nod)
    car.box((10 + nod, 16 + nod), (-2, 2), (22 - nod, 25.5 - nod), "tan", side=face)
    car.box((16 + nod, 18.5 + nod), (-1.75, 1.75), (21.5 - nod, 24 - nod), "tan", front=lambda j, k: "OUT" if k == 1 and j in (0, 2) else None)
    for v in ((-2, -1), (1, 2)):
        car.box((10.5 + nod, 12 + nod), v, (25.5 - nod, 27 - nod), "tan")
    car.box((-13.5, -12), (-1, 1), (8, 15), "leather", sway=-2 - 1.5 * math.sin(TAU * car.beat) if run else -1)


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


def rests(car, u, z, mat):
    for v in ((-4, -1), (1, 4)):
        car.box(u, v, z, mat)


def citycar(car):
    def face(j, k):
        if k == 0:
            return "black"
        if min(math.hypot(j + 0.5 - at, k + 0.5 - 3.5) for at in (2.5, 11.5)) < 1.6:
            return "F4"
        return "black" if k == 2 and 5 <= j < 9 else None

    def tail(j, k):
        if k == 0:
            return "black"
        if 4 <= k < 7 and (j < 2 or j >= 12):
            return "F1"
        return "L3" if k == 2 and 5 <= j < 9 else None

    car.box((-8, 9), (-5, 5), (3, 4), "dark", near=False)
    for v in ((-7, -5), (5, 7)):
        car.box((-10, 6), v, (3, 10.5), side=lip)
        car.box((6, 10), v, (3, 10.5), side=lip, tilt=-0.5)
    car.box((6, 10), (-5, 5), (3, 10.5), rear=lambda j, k: "dark", tilt=-0.5)
    car.box((10, 11), (-7, 7), (3, 8.5), front=face)
    car.box((-10, -5), (-5, 5), (3, 10.5), front=lambda j, k: "dark")
    car.box((-11, -10), (-7, 7), (3, 10.5), rear=tail)
    seat(car, (-5, 1), (-4, 4), 4, 12, "tan")
    wheel_of(car, 4, 9)
    car.box((5, 6), (-6, 6), (10.5, 16.5), "glass", front=framed(12, 6, "black"), rear=framed(12, 6, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    car.wheel(6.5, 9, 3, "L3", 3)
    car.wheel(-6, 9, 3, "L3", 3)


def hatchback(car):
    def grille(j, k):
        if k == 0:
            return "black"
        if 3 <= k < 5 and (1 <= j < 4 or 12 <= j < 15):
            return "F4"
        return "black" if k in (2, 3) and 6 <= j < 10 else None

    def hatch(j, k):
        if k == 0:
            return "black"
        if k >= 6:
            return "glass" if 1 < j < 14 and k < 8 else "black"
        if 3 <= k < 5 and (j < 3 or j >= 13):
            return "F1"
        return "L3" if k == 2 and 6 <= j < 10 else None

    car.box((-10, 14), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-4, 15), v, (2, 8), side=sill)
        car.box((-8, -4), v, (2, 11), side=sill, tilt=-0.75)
        car.box((-13, -8), v, (2, 11), side=sill)
    car.box((6, 15), (-6, 6), (2, 8), rear=lambda j, k: "dark")
    car.box((15, 16), (-8, 8), (2, 7), front=grille)
    car.box((-13, -5), (-6, 6), (2, 8), "black", front=lambda j, k: "dark")
    car.box((-14, -13), (-8, 8), (2, 11), rear=hatch)
    car.box((-15, -13), (-7, 7), (11, 12), "black")
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(10.5, 9, 3.5, "S4", 3)
    car.wheel(-8.5, 9, 3.5, "S4", 3)


def retro(car):
    def tail(j, k):
        if k == 0:
            return "steel"
        return "F1" if min(math.hypot(j + 0.5 - at, k + 0.5 - 2.5) for at in (2, 14)) < 1.5 else None

    def lid(i, j):
        return "dark" if i in (2, 4, 6) and 3 <= j < 7 else None

    def board(i, k):
        return "steel" if k == 0 else None

    car.box((-12, 14), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8.5, 8.5, 8.5, 8.5, 8, 7.5, 6.5, 5), (9.5, 8.6), (7, 8.5), lambda u, lo: lo == 5 and 13 <= u < 15)
    car.box((16, 17), (-6, 6), (2, 3.5), "steel")
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7.5), side=board)
        car.box((-9, -5), v, (2, 9), side=sill, tilt=-0.375)
        car.box((-15, -9), v, (2, 9), side=sill, tilt=0.6)
    car.box((6, 8), (-5, 5), (2, 9.5), rear=lambda j, k: "dark")
    car.box((-15, -5), (-5, 5), (2, 10), top=lid, front=lambda j, k: "dark", tilt=0.5)
    car.box((-16, -15), (-8, 8), (2, 5), rear=tail)
    car.box((-17, -16), (-7, 7), (2, 3.5), "steel")
    seat(car, (-5, 1), (-5, 5), 3, 10, "tan", head=False)
    wheel_of(car, 5, 8)
    car.box((6, 7), (-6, 6), (9.5, 14), "glass", front=framed(12, 5, "steel"), rear=framed(12, 5, "steel"), side=lambda i, k: "steel", top=lambda i, j: "steel")
    car.wheel(11, 9, 3.5, "L3", 3)
    car.wheel(-10, 9, 3.5, "L3", 3)


def boxcar(car):
    def face(j, k):
        if k == 0:
            return "black"
        if 4 <= k < 7 and (1 <= j < 4 or 12 <= j < 15):
            return "F4"
        if 2 <= k < 7 and 5 <= j < 11:
            return "black" if k % 2 == 0 else "steel"
        return None

    def tail(j, k):
        if k == 0:
            return "black"
        if 2 <= k < 9 and (j < 2 or j >= 14):
            return "F1"
        return "L3" if k == 2 and 6 <= j < 10 else None

    def flank(i, k):
        return "black" if k < 2 else None

    def cover(i, j):
        return "black" if 1 <= i < 7 and 1 <= j < 11 else None

    car.box((-11, 12), (-6, 6), (3, 4), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-13, 13), v, (3, 11.5), side=flank)
    for v in ((-9, -8), (8, 9)):
        car.box((5, 12), v, (8, 9), "black")
        car.box((-12, -5), v, (8, 9), "black")
    car.box((6, 13), (-6, 6), (3, 10.5), rear=lambda j, k: "dark")
    car.box((13, 14), (-8, 8), (3, 10.5), front=face)
    car.box((-13, -5), (-6, 6), (3, 11.5), top=cover, front=lambda j, k: "dark")
    car.box((-14, -13), (-8, 8), (3, 12), rear=tail)
    seat(car, (-5, 1), (-5, 5), 4, 13, "black")
    wheel_of(car, 5, 10)
    car.box((6, 7), (-8, 8), (10.5, 17), "glass", front=framed(16, 7, "black"), rear=framed(16, 7, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    car.wheel(8.5, 9, 3.5, "S4", 3)
    car.wheel(-8.5, 9, 3.5, "S4", 3)


def sedan(car):
    def door(i, k):
        if k == 0:
            return "dark"
        return "steel" if k == 4 and i in (6, 7, 13, 14) else None

    def tail(j, k):
        if k == 0:
            return "steel"
        if 3 <= k < 5 and (j < 4 or j >= 12):
            return "F1"
        return "L3" if k == 2 and 6 <= j < 10 else None

    car.box((-14, 16), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 8, 7.5, 7), (8, 12), (8, 12), lambda u, lo: lo == 7 and 16 <= u < 18)
    car.box((18, 19), (-6, 6), (2, 4.5), "black", front=lambda j, k: "steel" if k == 0 else None)
    for v in ((-8, -5), (5, 8)):
        car.box((-17, 8), v, (2, 8), side=door)
    car.box((6, 8), (-5, 5), (2, 8), rear=lambda j, k: "dark")
    car.box((-17, -11), (-5, 5), (2, 8), front=lambda j, k: "dark")
    car.box((-18, -17), (-8, 8), (2, 8.5), rear=tail)
    car.box((-19, -18), (-7, 7), (2, 4), "steel")
    seat(car, (-11, -6), (-5, 5), 3, 9.5, "tan", head=False)
    rests(car, (-11, -9), (9.5, 11), "tan")
    seat(car, (-5, 1), (-5, 5), 3, 10, "tan")
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(12, 9, 3.5, "S4", 3)
    car.wheel(-12, 9, 3.5, "S4", 3)


def wagon(car):
    def panel(i, k):
        if k == 0:
            return "steel"
        if 2 <= k < 6:
            return "W3" if k in (2, 5) or i % 6 == 0 else "wood"
        return None

    def grille(j, k):
        if k == 0:
            return "steel"
        if 2 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) else "S1" if j % 2 else "steel"
        return None

    def gate(j, k):
        if k == 0:
            return "steel"
        if 2 <= k < 6 and 3 <= j < 13:
            return "W3" if k in (2, 5) or j in (3, 12) else "wood"
        return "F1" if 3 <= k < 6 and (j < 2 or j >= 14) else None

    def strap(i, k):
        return "T2" if i in (1, 3) else None

    car.box((-14, 15), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-18, 6), v, (2, 9), side=panel)
        car.box((6, 17), v, (2, 8.5), side=lambda i, k: "steel" if k == 0 else None)
    car.box((6, 17), (-6, 6), (2, 8.5), rear=lambda j, k: "dark")
    car.box((17, 18), (-8, 8), (2, 8.5), front=grille)
    car.box((18, 19), (-8, 8), (2, 4), "steel")
    car.box((-18, -11), (-6, 6), (2, 5), "dark")
    car.box((-19, -18), (-8, 8), (2, 9), rear=gate, front=lambda j, k: "dark")
    car.box((-20, -19), (-8, 8), (2, 4), "steel")
    car.box((-17, -12), (-5, 0), (5, 9), "leather", side=strap, top=lambda i, j: strap(i, 0))
    car.box((-16, -13), (1, 5), (5, 8), "cream", top=lambda i, j: "red" if j in (1, 2) else None, side=lambda i, k: "red" if k == 2 else None)
    seat(car, (-11, -6), (-5, 5), 3, 9.5, "tan", head=False)
    seat(car, (-5, 1), (-5, 5), 3, 10, "tan")
    wheel_of(car, 5, 7)
    car.box((6, 7), (-7, 7), (8.5, 13.5), "glass", front=framed(14, 5, "steel"), rear=framed(14, 5, "steel"), side=lambda i, k: "steel", top=lambda i, j: "steel")
    car.wheel(12, 9, 3.5, "L3", 3)
    car.wheel(-12, 9, 3.5, "L3", 3)


def crossover(car):
    def flank(i, k):
        return "black" if k < 2 else None

    def grille(j, k):
        if k < 2:
            return "black"
        if 3 <= k < 5 and (1 <= j < 4 or 12 <= j < 15):
            return "F4"
        return "black" if k == 3 and 5 <= j < 11 else None

    def hatch(j, k):
        if k < 2:
            return "black"
        if k >= 6:
            return "glass" if 1 < j < 14 and k < 8 else "black"
        return "F1" if 3 <= k < 5 and (j < 3 or j >= 13) else None

    car.box((-12, 14), (-6, 6), (3, 4), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-4, 9), v, (3.5, 10), side=flank)
        car.box((9, 16), v, (3.5, 10), side=flank, tilt=-0.3)
        car.box((-8, -4), v, (3.5, 12.5), side=flank, tilt=-0.625)
        car.box((-14, -8), v, (3.5, 12.5), side=flank)
    for v in ((-9, -8), (8, 9)):
        car.box((7, 15), v, (7.5, 8.5), "black")
        car.box((-13, -5), v, (8.5, 9.5), "black")
    car.box((6, 9), (-6, 6), (3.5, 10), rear=lambda j, k: "dark")
    car.box((9, 16), (-6, 6), (3.5, 10), tilt=-0.3)
    car.box((16, 17), (-8, 8), (3.5, 8), front=grille)
    car.box((17, 18), (-6, 6), (3.5, 5), "steel")
    car.box((-14, -5), (-6, 6), (3.5, 9.5), "black", front=lambda j, k: "dark")
    car.box((-15, -14), (-8, 8), (3.5, 12.5), rear=hatch)
    car.box((-16, -14), (-7, 7), (12.5, 13.5), "black")
    seat(car, (-5, 1), (-5, 5), 4, 12, "black")
    wheel_of(car, 5, 9)
    car.box((6, 9), (-7, 7), (10, 14), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(11, 9, 4, "S4", 3)
    car.wheel(-9, 9, 4, "S4", 3)


def coupe(car):
    def pane(i, j):
        return "glass" if 1 <= j < 9 and 4 <= i < 9 else None

    def tail(j, k):
        if k == 0:
            return "dark"
        if k == 3:
            return "F1" if j < 5 or j >= 11 else "black"
        return None

    car.box((-13, 16), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 7.5, 7, 6, 4.5), (7, 11.6), (7.5, 11.5), lambda u, lo: lo == 5 and 15 <= u < 17)
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7.5), side=sill)
        car.box((-16, -5), v, (2, 8.5), side=sill)
    car.box((6, 8), (-5, 5), (2, 7.5), rear=lambda j, k: "dark")
    car.box((-15, -5), (-5, 5), (2, 11), top=pane, front=lambda j, k: "black", tilt=0.5)
    car.box((-17, -15), (-8, 8), (2, 7), rear=tail)
    car.box((-17, -16), (-8, 8), (7, 8))
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7.5, 10.5), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(12, 9, 3.5, "S4", 3)
    car.wheel(-10, 9, 3.5, "S4", 3)


def electric(car):
    BOLT = {6: (2, 3), 5: (1, 2), 4: (0, 1, 2, 3), 3: (1, 2), 2: (0, 1)}

    def face(j, k):
        if k < 2:
            return "black"
        return "L3" if k == 3 else None

    def tail(j, k):
        if k < 2:
            return "black"
        return "F1" if k == 5 else None

    def flank(i, k):
        if k < 2:
            return "black"
        return "F3" if i - 13 in BOLT.get(k, ()) else None

    car.box((-13, 15), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-15, 8), v, (2, 9), side=flank)
        car.box((8, 16), v, (2, 9), side=lambda i, k: "black" if k < 2 else None, tilt=-0.4)
    car.box((6, 8), (-6, 6), (2, 9), rear=lambda j, k: "dark")
    car.box((8, 16), (-6, 6), (2, 9), tilt=-0.4)
    car.box((16, 17), (-8, 8), (2, 6), front=face)
    car.box((-15, -5), (-6, 6), (2, 9), top=lambda i, j: "black" if i == 5 and 1 <= j < 11 else None, front=lambda j, k: "dark")
    car.box((-16, -15), (-8, 8), (2, 9.5), rear=tail)
    car.box((4, 5), (1.5, 5), (7.5, 10.5), "black", rear=lambda j, k: "L1")
    seat(car, (-5, 1), (-5, 5), 3, 10, "white")
    wheel_of(car, 5, 7)
    car.box((6, 10), (-7, 7), (9, 13), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(11, 9, 3.5, "L2", 3)
    car.wheel(-10, 9, 3.5, "L2", 3)


def targa(car):
    def tail(j, k):
        if k == 0:
            return "dark"
        return "F1" if k == 3 else None

    def pane(i, j):
        return "black" if j in (0, 11) or i == 0 else None

    car.box((-13, 15), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 7.5, 7, 6, 4.5), (6, 10.6), (7.5, 10.5), lambda u, lo: lo == 5 and 13 <= u < 16)
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7.5), side=sill)
        car.box((-10, -5), v, (2, 9), side=sill, tilt=-0.3)
        car.box((-16, -10), v, (2, 9), side=sill, tilt=0.45)
    for v in ((-8, -6), (6, 8)):
        car.box((-8, -5), v, (7.5, 15), "steel")
    car.box((-8, -5), (-8, 8), (15, 16.5), "steel")
    car.box((6, 8), (-5, 5), (2, 7.5), rear=lambda j, k: "dark")
    car.box((-14, -8), (-6, 6), (2, 13), "glass", top=pane, tilt=0.75)
    car.box((-16, -14), (-5, 5), (2, 8.5))
    car.box((-17, -16), (-8, 8), (2, 7), rear=tail)
    seat(car, (-5, 1), (-5, 5), 3, 10, "black", head=False)
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7.5, 10.5), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(11, 9, 3.5, "S4", 3)
    car.wheel(-11, 9, 3.5, "S4", 3)


def tuner(car):
    def door(i, k):
        if k == 0:
            return "black"
        slash = i - 2 * k
        return "L3" if 8 <= slash < 11 else "F2" if 11 <= slash < 13 else None

    def hood(i, j):
        return "black" if 3 <= i < 7 and 4 <= j < 8 else None

    def grille(j, k):
        if k < 1:
            return "black"
        if 1 <= k < 4 and 4 <= j < 12:
            return "S1" if (j + k) % 2 else "steel"
        return "F4" if 4 <= k < 6 and (j < 3 or j >= 13) else None

    def tail(j, k):
        if k == 0:
            return "black"
        return "F1" if 3 <= k < 5 and (j < 4 or j >= 12) else None

    car.box((-13, 16), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-15, 17), v, (2, 8), side=door)
    for v in ((-9, -8), (8, 9)):
        car.box((-6, 8), v, (2, 3.5), "black")
    car.box((6, 17), (-6, 6), (2, 8), top=hood, rear=lambda j, k: "dark")
    car.box((17, 18), (-8, 8), (2, 8), front=grille)
    car.box((18, 19.5), (-9, 9), (2, 3), "black")
    car.box((-15, -5), (-6, 6), (2, 8), front=lambda j, k: "dark")
    car.box((-16, -15), (-8, 8), (2, 8), rear=tail)
    car.box((-17.5, -16), (3, 6), (2.5, 4.5), "steel", rear=lambda j, k: "S0" if j == 1 and k == 1 else None)
    for v in ((-5, -4), (4, 5)):
        car.box((-15, -14), v, (8, 14), "black")
    car.box((-18, -13), (-8, 8), (14, 15))
    for v in ((-9, -8), (8, 9)):
        car.box((-18, -13), v, (13, 16.5), "black")
    seat(car, (-5, 1), (-5, 5), 3, 10.5, "red")
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(12, 9, 3.5, "G3", 3)
    car.wheel(-10, 9, 3.5, "G3", 3)


def wedge(car):
    def lens(j, k):
        return "F4" if k >= 1 else "black"

    def louver(i, j):
        return "black" if i % 2 == 0 and 1 <= j < 11 else None

    def belt(i, k):
        if k == 0:
            return "dark"
        return "black" if k == 3 else None

    def tail(j, k):
        if k == 0:
            return "dark"
        if 2 <= k < 5:
            return "F1" if j % 2 == 0 else "black"
        return None

    car.box((-13, 16), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-16, 6), v, (2, 7.5), side=belt)
        car.box((6, 19), v, (2, 7.5), side=sill, tilt=-0.32)
    car.box((6, 19), (-6, 6), (2, 7.5), rear=lambda j, k: "dark", tilt=-0.32)
    car.box((19, 20), (-8, 8), (2, 3.5), "black")
    for v in ((-7, -4), (4, 7)):
        car.box((13, 15), v, (4, 7.5), front=lens)
    car.box((-14, -5), (-6, 6), (2, 9), top=louver, front=lambda j, k: "dark", tilt=0.3)
    car.box((-16, -14), (-6, 6), (2, 7.5))
    car.box((-17, -16), (-8, 8), (2, 7.5), rear=tail)
    for v in ((-7, -6), (6, 7)):
        car.box((-17, -16), v, (7.5, 9), "black")
    car.box((-18, -15), (-8, 8), (9, 10))
    seat(car, (-5, 1), (-5, 5), 3, 9.5, "black")
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7.5, 10.5), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(12, 9, 3.5, "S4", 3)
    car.wheel(-10, 9, 3.5, "S4", 3)


def luxury(car):
    def grille(j, k):
        return "S1" if j % 2 and k >= 1 else None

    def lamp(j, k):
        if k == 0:
            return "steel"
        return "F4" if math.hypot(j + 0.5 - 1.5, k + 0.5 - 4.5) < 1.6 else None

    def flank(i, k):
        if k in (0, 3):
            return "steel"
        return "steel" if k == 5 and i in (5, 6, 12, 13) else None

    def tail(j, k):
        if k == 0:
            return "steel"
        if 2 <= k < 6 and (j < 2 or j >= 14):
            return "F1"
        return "steel" if k == 4 and 5 <= j < 11 else None

    car.box((-14, 16), (-5, 5), (2, 3), "dark", near=False)
    for v in ((-8, -5), (5, 8)):
        car.box((-16, 17), v, (2, 8.5), side=flank, front=lamp)
    car.box((6, 17), (-5, 5), (2, 8.5), top=lambda i, j: "steel" if j in (4, 5) else None, rear=lambda j, k: "dark")
    car.box((17, 18.5), (-4, 4), (2, 10.5), "steel", front=grille)
    car.box((16.5, 18), (-0.5, 0.5), (10.5, 12.5), "white")
    car.box((17, 19), (-8, 8), (2, 3.5), "steel")
    car.box((-16, -11), (-5, 5), (2, 8.5), front=lambda j, k: "dark")
    car.box((-17, -16), (-8, 8), (2, 8.5), rear=tail)
    car.box((-18, -17), (-8, 8), (2, 3.5), "steel")
    seat(car, (-11, -6), (-5, 5), 3, 10, "cream", head=False)
    rests(car, (-11, -9), (10, 11.5), "cream")
    seat(car, (-5, 1), (-5, 5), 3, 10.5, "cream")
    wheel_of(car, 5, 7)
    car.box((6, 7), (-7, 7), (8.5, 13.5), "glass", front=framed(14, 5, "steel"), rear=framed(14, 5, "steel"), side=lambda i, k: "steel", top=lambda i, j: "steel")
    car.wheel(12, 9, 3.5, "L3", 3)
    car.wheel(-12, 9, 3.5, "L3", 3)


def limo(car):
    def flank(i, k):
        if k in (0, 4):
            return "steel"
        return None

    def grille(j, k):
        if k == 0:
            return "steel"
        if 2 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) else "S1" if j % 2 else "steel"
        return None

    def tail(j, k):
        if k == 0:
            return "steel"
        return "F1" if 3 <= k < 5 and (j < 4 or j >= 12) else None

    def screen(j, k):
        return "glass" if k >= 5 and 1 <= j < 11 else None

    car.box((-17, 14), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-20, 16), v, (2, 8.5), side=flank)
    car.box((6, 16), (-6, 6), (2, 8.5), rear=lambda j, k: "dark")
    car.box((16, 17), (-8, 8), (2, 8.5), front=grille)
    car.box((17, 18), (-7, 7), (2, 4), "steel")
    for v in ((-7.5, -7), (7, 7.5)):
        car.box((15, 15.5), v, (8.5, 12.5), "steel")
        car.box((13, 15), v, (10.5, 12.5), "red")
    car.box((-7, -6), (-6, 6), (3, 12), "black", front=screen, rear=screen)
    car.box((-12, -9), (-5, -1), (3, 6.5), "wood")
    car.box((-11, -10), (-4, -3), (6.5, 9.5), "gold")
    car.box((-20, -18), (-6, 6), (2, 8.5), front=lambda j, k: "dark")
    car.box((-21, -20), (-8, 8), (2, 8.5), rear=tail)
    seat(car, (-18, -13), (-5, 5), 3, 10, "cream", head=False)
    rests(car, (-18, -16), (10, 11.5), "cream")
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 7)
    car.box((6, 7), (-7, 7), (8.5, 13.5), "glass", front=framed(14, 5, "steel"), rear=framed(14, 5, "steel"), side=lambda i, k: "steel", top=lambda i, j: "steel")
    car.wheel(11, 9, 3.5, "L3", 3)
    car.wheel(-15, 9, 3.5, "L3", 3)


def gt(car):
    def gill(i, k):
        if k == 0:
            return "dark"
        return "steel" if i in (9, 11) and 2 <= k < 5 else None

    def tail(j, k):
        if k == 0:
            return "dark"
        return "F1" if min(math.hypot(j + 0.5 - at, k + 0.5 - 3) for at in (2.5, 13.5)) < 1.6 else None

    car.box((-13, 17), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 7.5, 7, 6.5, 5.5, 4), (7, 12.6), (7.3, 12.5), lambda u, lo: lo == 5 and 15 <= u < 17)
    car.box((8, 15), (-2, 2), (2, 8), top=stripe(1, 3), front=lambda j, k: "black", tilt=-0.12)
    car.box((19.5, 20.5), (-3, 3), (2.2, 3.4), "black")
    for v in ((-8, -5), (5, 8)):
        car.box((-5, 8), v, (2, 7.5), side=gill)
        car.box((-9, -5), v, (2, 9), side=sill, tilt=-0.375)
        car.box((-15, -9), v, (2, 9), side=sill, tilt=0.5)
    car.box((6, 8), (-5, 5), (2, 8), top=stripe(4, 6), rear=lambda j, k: "dark")
    car.box((-15, -5), (-5, 5), (2, 8.5), top=stripe(4, 6), front=lambda j, k: "dark", tilt=0.3)
    car.box((-16, -15), (-8, 8), (2, 6.5), rear=tail)
    car.box((-17, -16), (-6, 6), (2, 5.5), rear=lambda j, k: "dark" if k == 0 else None)
    for v in ((-4.5, -2.5), (2.5, 4.5)):
        car.box((-18.5, -16), v, (2.3, 3.8), "steel", rear=lambda j, k: "S0")
    seat(car, (-5, 1), (-5, 5), 3, 10, "tan")
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7.5, 10.5), "glass", front=framed(14, 3, "steel"), rear=framed(14, 3, "steel"), side=lambda i, k: "steel", tilt=-1)
    car.wheel(12, 9, 3.5, "L3", 3)
    car.wheel(-10, 9, 3.5, "L3", 3)


def rally(car):
    def door(i, k):
        if k == 0:
            return "dark"
        far = math.hypot(i + 0.5 - 12, k + 0.5 - 4)
        if far < 1.1:
            return "S0"
        return "L3" if far < 3 else None

    def hood(i, j):
        if 2 <= i < 6 and 4 <= j < 8:
            return "black"
        return "L3" if j in (2, 9) else None

    def grille(j, k):
        if k == 0:
            return "black"
        if 2 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) else "black" if 4 <= j < 12 else None
        return None

    def tail(j, k):
        if k == 0:
            return "black"
        if 3 <= k < 5 and (j < 3 or j >= 13):
            return "F1"
        return "L3" if k == 2 and 6 <= j < 10 else None

    car.box((-12, 15), (-6, 6), (3, 4), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-14, 16), v, (3, 9.5), side=door)
    car.box((6, 16), (-6, 6), (3, 9.5), top=hood, rear=lambda j, k: "dark")
    car.box((16, 17), (-8, 8), (3, 9.5), front=grille)
    car.box((17, 18), (-8, 8), (3, 4.5), "black")
    car.box((14.5, 16), (-5, 5), (9.5, 11.5), "black", front=lambda j, k: "F4" if j % 3 != 2 else None)
    car.box((-14, -5), (-6, 6), (3, 9.5), top=lambda i, j: "L3" if j in (2, 9) else None, front=lambda j, k: "dark")
    car.box((-15, -14), (-8, 8), (3, 9.5), rear=tail)
    for v in ((-7, -6), (6, 7)):
        car.box((-7, -6), v, (9.5, 17), "black")
        car.box((-15, -14), v, (9.5, 13), "black")
    car.box((-7, -6), (-7, 7), (17, 18), "black")
    car.box((-17, -13), (-8, 8), (13, 14), top=lambda i, j: "L3" if j < 2 or j >= 14 else None)
    for at in (7, -14):
        for v in ((-9, -7), (7, 9)):
            car.box((at, at + 1), v, (1.5, 5), "red")
    seat(car, (-5, 1), (-5, 5), 4, 11, "black")
    wheel_of(car, 5, 8)
    car.box((6, 9), (-7, 7), (9.5, 13.5), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(11.5, 9, 4, "L3", 3)
    car.wheel(-9.5, 9, 4, "L3", 3)


def sport_sedan(car):
    def door(i, k):
        if k < 2:
            return "black"
        return "steel" if k == 4 and i in (6, 7, 13, 14) else None

    def hood(i, j):
        return "black" if 2 <= i < 7 and j in (2, 3, 8, 9) else None

    def grille(j, k):
        if k == 0:
            return "black"
        if 2 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) and k > 2 else "black"
        return None

    def tail(j, k):
        if k < 2:
            return "steel" if k == 0 and j in (2, 3, 5, 6, 9, 10, 12, 13) else "black"
        return "F1" if 3 <= k < 5 and (j < 4 or j >= 12) else None

    car.box((-14, 16), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-17, 17), v, (2, 8), side=door)
    car.box((6, 17), (-6, 6), (2, 8), top=hood, rear=lambda j, k: "dark")
    car.box((17, 18), (-8, 8), (2, 7.5), front=grille)
    car.box((18, 19), (-8, 8), (2, 3), "black")
    car.box((-17, -11), (-6, 6), (2, 8), front=lambda j, k: "dark")
    car.box((-18, -17), (-8, 8), (2, 8), rear=tail)
    car.box((-18.5, -17), (-8, 8), (8, 9), "black")
    seat(car, (-11, -6), (-5, 5), 3, 9.5, "black", head=False)
    rests(car, (-11, -9), (9.5, 11), "black")
    seat(car, (-5, 1), (-5, 5), 3, 10, "black")
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8, 12), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(12, 9, 3.5, "H3", 3)
    car.wheel(-12, 9, 3.5, "H3", 3)


def monster(car):
    def flank(i, k):
        if k == 0:
            return "dark"
        return "L3" if k == 3 and i >= 4 else "F2" if k == 2 and i >= 8 else None

    def grille(j, k):
        if k == 0:
            return "steel"
        if 3 <= k < 5 and (1 <= j < 3 or 13 <= j < 15):
            return "F4"
        return "black" if 1 <= k < 5 and 4 <= j < 12 else None

    def gate(j, k):
        if k == 0:
            return "steel"
        return "F1" if 3 <= k < 5 and (j < 2 or j >= 14) else None

    def lamps(j, k):
        return "F4" if j % 4 in (1, 2) else None

    car.box((-12, 13), (-4, 4), (6, 8.5), "iron", near=False)
    for at in (10, -10):
        car.box((at - 1, at + 1), (-7, 7), (6, 8), "iron")
        for v in ((-6.5, -5), (5, 6.5)):
            car.box((at - 0.75, at + 0.75), v, (8, 12), "gold", side=lambda i, k: "G2" if k % 2 else None, front=lambda j, k: "G2" if k % 2 else None,
                    rear=lambda j, k: "G2" if k % 2 else None)
    car.box((-13, 14), (-6, 6), (12, 13), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-15, 15), v, (12, 18), side=flank)
    car.box((6, 15), (-6, 6), (12, 18), top=lambda i, j: "black" if 2 <= i < 6 and 4 <= j < 8 else None, rear=lambda j, k: "dark")
    car.box((15, 16), (-8, 8), (12, 18), front=grille)
    car.box((-15, -5), (-6, 6), (12, 15), "dark", top=lambda i, j: "S2" if j % 3 == 1 else None)
    car.box((-16, -15), (-8, 8), (12, 18), rear=gate)
    for v in ((-7, -6), (6, 7)):
        car.box((-7, -6), v, (18, 23), "black")
    car.box((-7, -6), (-7, 7), (23, 25), "black", front=lamps)
    seat(car, (-5, 1), (-5, 5), 13, 20, "black", head=False)
    wheel_of(car, 5, 17)
    car.box((6, 7), (-7, 7), (18, 22), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", top=lambda i, j: "black")
    car.wheel(10, 11, 7, "S4", 5)
    car.wheel(-10, 11, 7, "S4", 5)


def hypercar(car):
    def intake(i, k):
        if k == 0:
            return "dark"
        return "black" if 2 <= k < 5 and i >= 2 else None

    def cover(i, j):
        if 5 <= i < 10 and (1 <= j < 4 or 6 <= j < 9):
            return "glass"
        return "black" if i in (1, 3) and 1 <= j < 9 else None

    def tail(j, k):
        if k == 0:
            return "black" if j % 3 else "steel"
        if k == 1:
            return "steel" if 6 <= j < 10 else "black"
        return "F1" if k == 3 else None

    car.box((-12, 16), (-5, 5), (2, 3), "dark", near=False)
    nose(car, (8, 8, 8, 8, 8, 8, 8, 7.5, 6.5, 5), (4.8, 10.6), (7.5, 10.5), lambda u, lo: lo == 7 and 12 <= u < 15)
    for v in ((-8, -5), (5, 8)):
        car.box((-4, 8), v, (2, 7), side=sill)
        car.box((-10, -4), v, (2, 9.5), side=intake, tilt=-0.4)
        car.box((-16, -10), v, (2, 9.5), side=sill, tilt=0.25)
    car.box((6, 8), (-5, 5), (2, 7), rear=lambda j, k: "dark")
    car.box((-16, -5), (-5, 5), (2, 8.5), top=cover, front=lambda j, k: "dark", tilt=0.15)
    car.box((-15, -5), (-0.5, 0.5), (2, 13), front=lambda j, k: "black", tilt=0.55)
    car.box((-17, -16), (-8, 8), (2, 8), rear=tail)
    for v in ((-8, -7), (7, 8)):
        car.box((-19, -15), v, (8, 12.5), "black")
    car.box((-19, -16), (-7, 7), (11, 12))
    seat(car, (-5, 1), (-5, 5), 3, 9.5, "black", head=False)
    wheel_of(car, 5, 6)
    car.box((6, 9), (-7, 7), (7, 10), "glass", front=framed(14, 3, "black"), rear=framed(14, 3, "black"), side=lambda i, k: "black", tilt=-1)
    car.wheel(11.5, 9, 3.5, "L2", 3)
    car.wheel(-10, 9, 3.5, "L2", 3)


def stockcar(car):
    SIDE = ("XXX", "X.X", "XXX", "X.X", "XXX")
    TOP = ("XXXX", "X..X", "XXXX", "X..X", "XXXX")

    def door(i, k):
        if k == 0:
            return "black"
        if 0 <= 6 - k < 5 and 0 <= i - 17 < 3:
            return "L3" if SIDE[6 - k][i - 17] == "X" else None
        return "F3" if k == 1 else None

    def hood(i, j):
        if 0 <= i - 3 < 5 and 0 <= j - 4 < 4:
            return "L3" if TOP[i - 3][j - 4] == "X" else None
        return None

    def grille(j, k):
        if k < 2:
            return "black"
        if 3 <= k < 5:
            return "F4" if j in (1, 2, 13, 14) else "black" if 4 <= j < 12 else None
        return None

    def tail(j, k):
        if k == 0:
            return "black"
        return "F1" if 3 <= k < 5 and (j < 3 or j >= 13) else None

    car.box((-13, 16), (-6, 6), (2, 3), "dark", near=False)
    for v in ((-8, -6), (6, 8)):
        car.box((-16, 17), v, (2, 8.5), side=door)
    for v in ((-9, -8), (8, 9)):
        car.box((-4, 3), v, (2, 3.2), "steel")
    car.box((6, 17), (-6, 6), (2, 8.5), top=hood, rear=lambda j, k: "dark")
    car.box((17, 18), (-8, 8), (2, 8.5), front=grille)
    car.box((18, 19), (-8, 8), (2, 4), "black")
    car.box((-16, -5), (-6, 6), (2, 8.5), top=stripe(5, 7, "F3"), front=lambda j, k: "dark")
    car.box((-17, -16), (-8, 8), (2, 8.5), rear=tail)
    car.box((-17.5, -16.5), (-8, 8), (8.5, 11.5), "black")
    seat(car, (-5, 1), (-5, 5), 3, 10.5, "black")
    wheel_of(car, 5, 7)
    car.box((6, 9), (-7, 7), (8.5, 12.5), "glass", front=framed(14, 4, "black"), rear=framed(14, 4, "black"), side=lambda i, k: "black", tilt=-1.3)
    car.wheel(12, 9, 3.5, "F3", 3)
    car.wheel(-10, 9, 3.5, "F3", 3)


KINDS = {
    "kickboard": (kickboard, 4),
    "toy_horse": (toy_horse, 6),
    "kart": (kart, -2),
    "citycar": (citycar, -2),
    "hatchback": (hatchback, -3),
    "bicycle": (bicycle, 7),
    "scooter": (scooter, 4),
    "retro": (retro, -3),
    "boxcar": (boxcar, 0),
    "mini": (mini, -3),
    "sled": (sled, 0),
    "buggy": (buggy, 1),
    "sedan": (sedan, -3),
    "wagon": (wagon, -3),
    "crossover": (crossover, 0),
    "camel": (camel, 10),
    "roadster": (roadster, -3),
    "jeep": (jeep, 2),
    "horse": (horse, 9),
    "tailfin": (tailfin, -3),
    "coupe": (coupe, -3),
    "electric": (electric, -3),
    "targa": (targa, -3),
    "tuner": (tuner, -3),
    "motorcycle": (motorcycle, 4),
    "gt": (gt, -3),
    "monster": (monster, 7),
    "muscle": (muscle, -3),
    "classic": (classic, -1),
    "suv": (suv, 1),
    "wedge": (wedge, -3),
    "luxury": (luxury, -3),
    "limo": (limo, -3),
    "cabrio": (cabrio, -3),
    "superbike": (superbike, 4),
    "rally": (rally, -2),
    "formula": (formula, -3),
    "unicorn": (unicorn, 14),
    "supercar": (supercar, -3),
    "hypercar": (hypercar, -3),
    "stockcar": (stockcar, -3),
    "spider": (spider, -3),
    "sport_sedan": (sport_sedan, -3),
    "pegasus": (pegasus, 14),
    "red_hare": (red_hare, 14),
    "speedster": (speedster, -3),
}
SLIM = {"kickboard": (11, 4, 0), "toy_horse": (10, 4.5, 0), "bicycle": (14, 4, 3), "scooter": (14, 4.5, 4), "camel": (12, 5, 0), "horse": (12, 5, 0),
        "motorcycle": (15.5, 4.5, 4), "superbike": (15.5, 4.5, 4)}
MID = {"unicorn": (16, 7, 0), "pegasus": (16, 7, 0), "red_hare": (16, 7, 0)}
POSES = {"kickboard": "grip"}
QUIET = ("kickboard", "toy_horse", "bicycle", "sled", "camel", "horse", "unicorn", "pegasus", "red_hare", "electric")
ANIMALS = ("camel", "horse", "unicorn", "pegasus", "red_hare")


def cut_of(kind):
    return STEEDS if kind in ANIMALS else WHEELS


def frames(kind, facing, paint=PAINT):
    out = []
    for step in range(cut_of(kind).steps):
        car = Car(facing, step, paint, cut_of(kind))
        KINDS[kind][0](car)
        out += car.finish()
    return out


def sheet(kind):
    cut = cut_of(kind)
    img = Image.new("RGBA", (cut.w * cut.steps * 2, cut.h * len(FACINGS)), (0, 0, 0, 0))
    for j, facing in enumerate(FACINGS):
        for i, frame in enumerate(frames(kind, facing)):
            img.paste(frame, (i * cut.w, j * cut.h))
    return img


def shape():
    return {**WHEELS.shape(), "directions": list(FACINGS), "paint": ["#%02x%02x%02x" % PALETTE[name] for name in reversed(PAINT)], "smoke": exhaust.shape()}


def meta(kind):
    long, wide, ahead = SLIM.get(kind) or MID.get(kind) or SHADOW
    return {"name": kind, "file": "out/characters/vehicle/%s.png" % kind, "bodies": [figure["name"] for figure in character.FIGURES], "lift": KINDS[kind][1],
            "pose": POSES.get(kind, "sit"), "steed": kind in ANIMALS, "slim": kind in SLIM, "mid": kind in MID, "smoke": kind not in QUIET,
            "shadow": {"long": long, "wide": wide, "ahead": ahead}}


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
    manifest["steed"] = STEEDS.shape()
    manifest["vehicles"] = save()
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
