import math

from PIL import Image

import logo
from park_ground import picture
from park_ray import LIGHT, Box, Field, Hull, Post, Scene, lit, noise, plain, planks, rounded, soften, tone

EAVE, RISE = 92, 96
COLUMNS, SPREAD, REACH, FLARE = 8, 112, 138, 18
TURN = math.pi / COLUMNS
WIDE, TALL = 480, 470
STAGE = 132
SPILL, LOG, SUNK = 14, 29.5, 58


def octagon(a, b):
    far = math.hypot(a, b)
    ang = (math.atan2(b, a) + TURN) % (TURN * 2) - TURN
    return far * math.cos(ang) / math.cos(TURN), ang / TURN


def corner(k, r):
    ang = TURN * (2 * k + 1)
    return r * math.cos(ang), r * math.sin(ang)


def lacquer(face, a, b, z):
    if face == "top":
        return tone("stone", 5)
    r = math.hypot(a, b) or 1
    shine = lit((a / r, b / r, 0.1)) * 1.9
    if z < 6:
        return tone("stone", 4.6 + shine)
    if z > EAVE - 40:
        band = int(z - (EAVE - 40))
        if band in (0, 1, 9, 10):
            return tone("gold", 2.4 + shine)
        return tone("jade" if band < 9 or band > 28 else "blue", 2.6 + shine * 0.8)
    return tone("red", 2.9 + shine)


def beam(k0, k1):
    (a0, b0), (a1, b1) = corner(k0, SPREAD), corner(k1, SPREAD)
    dx, dy = a1 - a0, b1 - b0
    size = math.hypot(dx, dy)
    ux, uy, nx, ny = dx / size, dy / size, dy / size, -dx / size
    if nx + ny < 0:
        nx, ny = -nx, -ny
    mid = nx * (a0 + a1) / 2 + ny * (b0 + b1) / 2
    start = ux * a0 + uy * b0
    glow = lit((nx, ny, 0)) * 1.6

    def wall(z0, z1, thick, paint, trim=0):
        planes = ((nx, ny, 0, mid + thick), (-nx, -ny, 0, thick - mid), (ux, uy, 0, start + size - trim), (-ux, -uy, 0, -start - trim), (0, 0, 1, z1), (0, 0, -1, -z0))
        box = min(a0, a1) - 5, max(a0, a1) + 5, min(b0, b1) - 5, max(b0, b1) + 5, z0, z1
        return Hull(planes, lambda face, a, b, z: paint(face, ux * a + uy * b - start, z - z0), box)

    def lintel(face, run, z):
        if face != 0:
            return tone("jade", 3 if face == 4 else 1)
        p = min(run, size - run)
        if z < 2 or z >= 14:
            return tone("jade", 1.6 + glow)
        if p < 12:
            return tone("blue" if int(p) % 6 < 3 else "gold", 2.6 + glow)
        if p < 15:
            return tone("plaster", 4 + glow * 0.6)
        q = (run - size / 2) % 14 - 7
        if abs(q) + abs(z - 7.5) < 4.2:
            return tone("red" if abs(q) + abs(z - 7.5) > 1.8 else "gold", 3 + glow)
        return tone("jade", 2.8 + glow)

    def fret(face, run, z):
        if face != 0:
            return None
        if z < 1.4 or z > 7.6 or run % 9 < 1.4 or 3.6 < z < 5 and (run // 9) % 2:
            return tone("jade", 2.2 + glow)
        return None

    def rail(face, run, z):
        if face == 4:
            return tone("red", 4)
        if z >= 17:
            return tone("red", 3.1 + glow)
        if face != 0:
            return None
        if z < 2.5 or 8.5 < z < 10.5 or run % 11 < 2 or z < 9 and abs((run % 11) - 6 - (z - 5.5) * 0.9) < 0.9:
            return tone("red", 2.2 + glow)
        return None

    return wall, lintel, fret, rail


def reach(side):
    return REACH + FLARE * abs(side) ** 2.4


def height(a, b):
    r, side = octagon(a, b)
    p = r / reach(side)
    if p > 1:
        return None
    lift = 17 * abs(side) ** 3 * p ** 5
    return EAVE + 3 + RISE * ((1 - p) ** 1.5) + 10 * (1 - p) + lift


def shingles(face, a, b, z):
    r, side = octagon(a, b)
    ang = math.atan2(b, a)
    mid = round(ang / (TURN * 2)) * TURN * 2
    na, nb = math.cos(mid), math.sin(mid)
    glow = lit((na * 0.62, nb * 0.62, 0.78)) * 2.4 - 0.7
    if face == "edge":
        d = height(a, b)
        d = 0 if d is None else d - z
        if d < 3:
            return tone("tile", 3.4 + glow * 0.5)
        run = -a * nb + b * na
        if d < 6:
            return tone("plaster", 3) if run % 9 < 5 else tone("jade", 1)
        return tone("red" if run % 9 < 5 else "jade", 1.6 + glow * 0.3)
    if r > reach(side) - 3:
        run = -a * nb + b * na
        return tone("tile", 5 if run % 9 < 5 else 2)
    if 1 - abs(side) < 5.2 / max(r * math.tan(TURN), 1):
        return tone("tile", 4.6 + glow * 0.8)
    run = -a * nb + b * na
    q = (run + 90) % 9
    course = (reach(side) - r) % 11
    k = 2.4 + glow + (1.1 if q < 3 else 0.2 if q < 5 else -1)
    return tone("tile", k - (course < 1))


def pavilion_roof():
    s = Scene(WIDE, TALL, 10, 10)
    c = 160
    s.add(Field(lambda a, b: height(a - c, b - c), 9, (c - REACH - FLARE, c + REACH + FLARE, c - REACH - FLARE, c + REACH + FLARE, EAVE - 8, EAVE + RISE + 20), lambda face, a, b, z: shingles(face, a - c, b - c, z), 0.75))
    top = EAVE + RISE + 13
    s.add(Post(c, c, top - 4, top + 5, 13, lambda f, a, b, z: tone("tile", (5 if f == "top" else 3.4) + (0 if f == "top" else lit((a / 13, b / 13, 0)) * 1.8))))
    knob = lambda z: 9 - (z - top - 5) * 0.35 if z < top + 11 else 3.4 if z < top + 14 else max(0.6, 6.4 * math.sin(max(0, min(1, (top + 32 - z) / 18)) * math.pi * 0.86) ** 0.8)
    s.add(Post(c, c, top + 5, top + 32, knob, rounded("gold", 2.4, 2.2)))
    s.render().crease(7).halo()
    return s.image()


def pavilion_frame(ks, rails):
    s = Scene(WIDE, TALL, 10, 10)
    c = 160

    def moved(shape):
        for name in ("a", "b"):
            if hasattr(shape, name):
                setattr(shape, name, getattr(shape, name) + c)
        if isinstance(shape, Hull):
            shape.planes = tuple((na, nb, nz, h + (na + nb) * c) for na, nb, nz, h in shape.planes)
            paint = shape.paint
            shape.paint = lambda face, a, b, z: paint(face, a - c, b - c, z)
            shape.box = tuple(v + c if i < 4 else v for i, v in enumerate(shape.box))
        return shape

    for k in ks:
        wall, lintel, fret, rail = beam(k, k + 1)
        s.add(moved(wall(EAVE - 30, EAVE - 14, 3.5, lintel)), moved(wall(EAVE - 40, EAVE - 30, 1.2, fret, 4)))
        if k in rails:
            s.add(moved(wall(4, 24, 1.8, rail, 4)))
    s.render().crease(5).halo()
    return s.image()


def pavilion_column():
    s = Scene(64, 136)
    s.add(Post(16, 16, 0, 5, 9.5, rounded("stone", 4.4, 1.6)), Post(16, 16, 5, EAVE, 6, lambda f, a, b, z: lacquer(f, a, b, z + 5)))
    return s.render().halo().image()


def pavilion_stage():
    def fn(x, y):
        m, d = y + 0.5 - 80 * 1.0, (x + 0.5 - 200) / 2
        a, b = m + d - 20, m - d - 20
        r, _ = octagon(a, b)
        if r > STAGE + 14:
            return None
        if r > STAGE + 12:
            return tone("stone", 2)
        if r > STAGE + 2:
            ang = math.atan2(b, a) * 26
            return tone("stone", 3.4 if ang % 4 < 0.14 else 5.7 + (noise(ang // 4, 1, 4) - 0.5) * 1.6)
        if r > STAGE:
            return tone("wood", 1)
        p, q = a % 48, b % 48
        if p < 5 or q < 5:
            edge = p < 1 or q < 1 or (p >= 4 and q >= 5) or (q >= 4 and p >= 5)
            return tone("wood", 2 if edge else 4.4)
        run = b if (a // 48 + b // 48) % 2 else a
        cross = a if (a // 48 + b // 48) % 2 else b
        if cross % 7 < 1:
            return tone("wood", 2)
        return tone("wood", 3.6 + (noise((run + noise(cross // 7, 3) * 40) // 9, cross // 1, 6) > 0.8) - (noise(cross // 7, run // 48, 8) < 0.3) * 0.8)

    return picture(400, 260, fn)


class Side:
    def __init__(self, facing, cells, tall, wide=None):
        self.f, self.n = facing, cells * 32
        self.s = Scene(wide or 64 * cells, tall, *((1, cells) if facing == "c" else (cells, 1)))

    def box(self, l0, l1, d0, d1, z0, z1, paint):
        self.s.add(Box(d0, d1, l0, l1, z0, z1, paint) if self.f == "c" else Box(l0, l1, d0, d1, z0, z1, paint))
        return self

    def post(self, l, d, z0, z1, r, paint):
        self.s.add(Post(d, l, z0, z1, r, paint) if self.f == "c" else Post(l, d, z0, z1, r, paint))
        return self

    def done(self, gap=5, ink=None, night=False):
        return self.s.render().crease(gap).halo(ink).image(night)

    def cut(self, l0, l1, d, gap=5):
        img = self.done(gap)
        mid = img.width // 2
        return only(img, *((mid + d - l1, mid + d - l0) if self.f == "c" else (mid + l0 - d, mid + l1 - d)))

    def strip(self, d, gap=5, ink=None):
        left = d if self.f == "c" else 32 - d
        return only(self.done(gap, ink), left, left + 32)


def only(img, left, right):
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img.crop((left, 0, right, img.height)), (left, 0))
    return out


def rail(side, posts, first, last):
    p = Side("c", 1, 80, 112)
    d = 4 if side == "l" else 28
    l0, l1 = posts[0] if first else -48, posts[-1] if last else 80
    p.box(l0, l1, d - 2.5, d + 2.5, 24, 28, planks("wood", 5, 40, "u", 3))
    p.box(l0, l1, d - 1.5, d + 1.5, 11, 14, planks("wood", 4, 40, "u", 5))
    p.box(l0, l1, d - 2.5, d + 2.5, 0, 3, plain("wood", 3))
    for l in range(-48, 81, 8):
        if l0 < l < l1:
            p.box(l - 1.5, l + 1.5, d - 1.5, d + 1.5, 3, 24, plain("wood", 4))
    for at in posts:
        p.box(at - 4, at + 4, d - 4, d + 4, 0, 34, planks("wood", 4, 4, "v", 9))
        p.box(at - 5, at + 5, d - 5, d + 5, 34, 37, plain("wood", 5))
        p.post(at, d, 37, 46, lambda z: 4.4 * math.sin(max(0.02, min(1, (47 - z) / 10)) * math.pi * 0.8) ** 0.7, rounded("gold", 2.6, 2))
    return p.cut(-SPILL if first else 0, 32 + SPILL if last else 32, d)


def parapet(p, d, l0, l1):
    p.box(l0, l1, d - 2.5, d + 2.5, 15, 19, plain("stone", 6))
    p.box(l0, l1, d - 3.5, d + 3.5, 0, 4, plain("stone", 5))
    for l in (-32, 0, 32):
        if l0 < l + 16 <= l1:
            p.box(l + 6, min(l + 26, l1), d - 1, d + 1, 4, 15, lambda f, u, v: tone("stone", 4.4 + LIGHT[f] - (3 <= u < 17 and 2 <= v < 9) * 1.2 + (6 <= u < 14 and 4 <= v < 7) * 2))
    for l in {l0, l1, *(l for l in (-32, 0, 32, 64) if l0 < l < l1)}:
        p.box(l - 3.5, l + 3.5, d - 3.5, d + 3.5, 0, 24, plain("stone", 5, 0.12))


def balustrade(facing, d, first, last, stop=28):
    p = Side(facing, 1, 64, 112)
    parapet(p, d, 4 if first else -64, stop if last else 96)
    return p.cut(-SPILL if first else 0, 32 + SPILL if last else 32, d)


def balustrade_corner(facing):
    p = Side("r", 1, 64, 112)
    for p.f in "rc":
        parapet(p, 28, -64, 28)
    return only(p.done(), *((56, 84) if facing == "c" else (28, 56)))


def timber(face, a, b, z):
    r = math.hypot(a, b) or 1
    if face == "top":
        return tone("wood", 5 - (r > 3) + (r > 4.8))
    turn = math.atan2(b, a) * 5
    k = 3.4 + lit((a / r, b / r, 0.1)) * 2.4 - (noise(turn, z // 6, 4) < 0.2)
    return tone("wood", k - (z < 5) * 1.2)


def pier(logs):
    s = Scene(64, 64)
    s.add(Box(-4, 0, -64, 40, -7, 2, planks("wood", 4.4, 9, "u", 2)))
    s.add(*(Post(LOG - 32, l - 32, -16, 0.5, 6, timber) for l in logs))
    s.render().crease(5).halo()
    s.add(*(Post(LOG - 32, l - 32, -16, -15.6, 8.4, lambda f, a, b, z: tone("water", 5) if noise(math.atan2(b, a) * 3, 1, 6) > 0.25 else None) for l in logs))
    return only(s.render().image(), 32, 64)


def sunk():
    s = Scene(64, SUNK + 40)

    def paint(face, a, b, z):
        deep = 1 - z / SUNK
        x, y = int(a - b + 64), int((a + b) / 2 - z + 256)
        blur = (((x % 2) * 2 + (y % 2) * 3) % 4) / 4 - 0.4
        if deep + blur * 0.36 > 0.92:
            return None
        r = math.hypot(a, b) or 1
        glow = lit((a / r, b / r, 0.1)) * 1.5 if face != "top" else 0
        k = deep * 3.4 + blur * 0.9
        return tone("wood", 2.2 + glow) if k < 1 else tone("wood", 1 + glow * 0.7) if k < 2 else tone("water", 1 + glow * 0.5) if k < 2.9 else tone("water", 2)

    s.add(Post(16, 16, 0, SUNK, 6, paint))
    return s.render().image()


def enamel(k):
    return rounded("stone", k, 1.6, 4, 0)


def ball(z0, z1, r):
    return lambda z: r * math.sqrt(max(0, 1 - ((2 * z - z0 - z1) / (z1 - z0)) ** 2))


def globe(a, b, z0, z1, r, night=False):
    def milk(face, x, y, z):
        n = lit((x / r, y / r, 2 * z / (z1 - z0) - 1))
        if night:
            return tone("ember", 5 if n > -0.2 else 4 if n > -0.6 else 3)
        return tone("plaster", 5) if n > 0.1 else tone("plaster", 4) if n > -0.3 else tone("gold", 4)

    return Post(a, b, z0, z1, ball(z0, z1, r), milk)


def lamp(night=False):
    s = Scene(64, 150)
    s.add(Post(16, 16, 0, 4, 6.4, enamel(5.4)), Post(16, 16, 4, 7, 5, enamel(6)), Post(16, 16, 7, 18, lambda z: 3.9 - (z - 7) * 0.13, enamel(6)), Post(16, 16, 18, 20, 3.4, enamel(6.4)))
    s.add(Post(16, 16, 20, 98, 1.9, enamel(6)), Post(16, 16, 74, 76.5, 3, enamel(6.4)), Post(16, 16, 98, 100, 2.8, enamel(6.4)), Post(16, 16, 100, 106, ball(99, 106, 2.6), enamel(6.2)))
    for way in (1, -1):
        for k in range(29):
            t = k / 28 * math.pi
            out, z = way * (5.6 - 5.6 * math.cos(t)), 90 + 10 * math.sin(t)
            s.add(Post(16 + out, 16 - out, z - 1.2, z + 1.2, 1.25, enamel(6)))
        a, b = 16 + way * 11.2, 16 - way * 11.2
        s.add(Post(a, b, 87, 90.5, lambda z: 4.6 - (z - 87) * 0.9, enamel(6)), globe(a, b, 75.5, 88, 5.2, night))
    return s.render().crease(6).halo().image(night)


def lantern(night=False):
    s = Scene(64, 84)
    st = lambda k, g=0.1: rounded("stone", k, 1.7, 4, g)
    s.add(Post(16, 16, 0, 5, 12, st(4.4)), Post(16, 16, 5, 9, 9.5, st(5)), Post(16, 16, 9, 30, lambda z: 4.6 + abs(z - 19) * 0.12, st(4.4)), Post(16, 16, 30, 35, lambda z: 6 + (z - 30) * 1.1, st(4.8)))

    def house(face, u, v):
        if face != "top" and 4 <= u < 9 and 3 <= v < 11:
            return tone("ember", 5 if 5 <= u < 8 else 4) if night else tone("gold", 4 if 5 <= u < 8 else 3)
        return tone("stone", 5 + LIGHT[face])

    s.add(Box(9.5, 22.5, 9.5, 22.5, 35, 49, house))
    s.add(Hull(((0.62, 0, 1, 0.62 * 29 + 50), (-0.62, 0, 1, -0.62 * 3 + 50), (0, 0.62, 1, 0.62 * 29 + 50), (0, -0.62, 1, -0.62 * 3 + 50), (0, 0, -1, -49), (0, 0, 1, 57)),
               lambda f, a, b, z: tone("stone", (4.2, 5, 5.6, 5, 3, 6)[f] - (noise(a // 3, b // 3, 5) < 0.1)), (3, 29, 3, 29, 49, 57)))
    s.add(Post(16, 16, 57, 65, lambda z: 3.6 * math.sin(max(0.02, min(1, (66 - z) / 9)) * math.pi * 0.85), st(5)))
    return s.render().crease(5).halo().image(night)


def bench(facing):
    p = Side(facing, 2, 78)
    for l in (6, 54):
        p.box(l, l + 4, 9, 25, 0, 12, plain("iron", 2))
        p.box(l, l + 4, 7, 10, 12, 30, plain("iron", 2))
    for d in (10, 15.5, 21):
        p.box(2, 62, d, d + 4.6, 12, 14.5, planks("wood", 5, 40, "u" if facing == "r" else "u", int(d)))
    for z in (18, 24.5):
        p.box(2, 62, 6.5, 9, z, z + 5, planks("wood", 5, 40, "u", int(z)))
    return p.done(4)


def bench_back(facing):
    p = Side(facing, 2, 78)
    for l in (6, 54):
        p.box(l, l + 4, 7, 23, 0, 12, plain("iron", 2))
        p.box(l, l + 4, 22, 25, 0, 30, plain("iron", 2))
    for d in (6.5, 12, 17.5):
        p.box(2, 62, d, d + 4.6, 12, 14.5, planks("wood", 5, 40, "u", int(d)))
    for z in (18, 24.5):
        p.box(2, 62, 23, 25.5, z, z + 5, planks("wood", 5, 40, "u", int(z)))
    return p.done(4)


def hedge(facing):
    p = Side(facing, 1, 66)
    d0 = 17

    def leaves(face, u, v):
        n = noise(u // 2, v // 2, 4) + noise(u // 3 + 9, v // 3, 6)
        k = {"top": 4.2, "left": 2.8, "right": 1.7}[face] + (n > 1.35) - (n < 0.62)
        if face != "top" and v < 3:
            k = 0.4
        return tone("leaf", k)

    p.box(-32, 64, d0, 31, 0, 21, leaves)
    return p.strip(31, 6, soften)


def hedge_corner():
    s = Scene(64, 66)

    def leaves(face, u, v):
        n = noise(u // 2, v // 2, 4) + noise(u // 3 + 9, v // 3, 6)
        return tone("leaf", {"top": 4.2, "left": 2.8, "right": 1.7}[face] + (n > 1.35) - (n < 0.62) if v >= 3 or face == "top" else 0.4)

    s.add(Box(-32, 31, 17, 31, 0, 21, leaves), Box(17, 31, -32, 31, 0, 21, leaves))
    return only(s.render().crease(6).halo(soften).image(), 1, 63)


def masonry(name, seed):
    def paint(face, u, v):
        if face == "top":
            return tone("stone", 5)
        row = int(v // 7)
        p = (u + row * 7) % 32
        cell = int(p // 11)
        if v % 7 < 1.2 or p % 11 < 1.2:
            return tone("plaster", 1.6 + LIGHT[face] * 0.8)
        n = noise(cell, row, seed)
        return tone("stone" if n > 0.3 else "earth", (3.4 + n * 1.6 if n > 0.3 else 3.2) + LIGHT[face] * 1.1)

    return paint


def wall(side):
    s = Scene(64, 32 + 62)
    turns = ("nw", "ne") if side == "corner" else (side,)
    for turn in turns:
        course(s, turn, 0 if side == "corner" else -32)
    left, right = {"corner": (10, 54), "nw": (10, 42), "ne": (22, 54)}[side]
    return only(s.render().crease(6).halo().image(), left, right)


def course(s, side, start):
    def cap(face, u, v):
        run = v if side == "nw" and face == "top" else u
        if face == "top":
            return tone("tile", 4.4 if run % 8 < 3 else 2.8 if run % 8 < 5 else 1.8)
        return tone("tile", (5 if run % 8 < 4 else 2) + LIGHT[face] * 0.8)

    for d0, d1, z0, z1, paint in ((0, 10, 0, 38, masonry("stone", 3)), (-3, 14, 38, 42, cap), (0, 10, 42, 46, cap), (3, 7, 46, 50, plain("tile", 4))):
        s.add(Box(start, 64, d0, d1, z0, z1, paint) if side == "ne" else Box(d0, d1, start, 64, z0, z1, paint))


BUILD_C, BUILD_R, BUILD_H = 16, 5, 150
EAVES = 2


def office(night=False):
    wide, deep = BUILD_C * 32, BUILD_R * 32
    s = Scene(64 * BUILD_C + 8, (BUILD_C + BUILD_R) * 16 + BUILD_H + 66 + EAVES, BUILD_C, BUILD_R)
    s.oy -= EAVES

    def glass(u, v, w, h, k, room):
        if u < 1.5 or v < 1.5 or u >= w - 1.5 or v >= h - 1.5:
            return tone("wood", 4 + k)
        if abs(u - w / 2) < 0.8 or abs(v - h * 0.62) < 0.8:
            return tone("wood", 3 + k)
        if night and noise(room, 2, 21) > 0.25:
            return tone("ember", (1 if noise(u // 3, v // 2, 3) > 0.5 else 2) if v < 7 else 2.6 + v / h * 1.6 + k * 0.4)
        sheen = (u + v * 0.8) % 34
        if v < 7:
            return tone("leaf", 2 + (noise(u // 3, v // 2, 3) > 0.5) + k)
        return tone("glass", (3.6 if sheen < 5 else 3 if 8 < sheen < 10 else 1.8 + v / h) + k)

    def front(face, u, v):
        k = LIGHT[face]
        if face == "top":
            return tone("plaster", 3.4) if noise(u // 16, v // 16, 3) > 0.2 else tone("plaster", 3)
        long = u if face == "left" else u + 7
        size = wide if face == "left" else deep
        if v < 9:
            return tone("stone", 3.6 + k * 0.8 - (long % 24 < 1) - (v >= 8) * -1.2)
        if 68 <= v < 76:
            return tone("wood", (5 if v >= 74 else 4 if v >= 70 else 3) + k * 0.8)
        if v >= BUILD_H - 6:
            return tone("plaster", (5 if v >= BUILD_H - 2 else 3.4) + k)
        if face == "left" and abs(u - wide / 2) < 62 and v < 68:
            return tone("wood", 4.4 + k * 0.5 - (u % 6 < 1) * 1.4 + (noise(u // 6, v // 13, 5) > 0.7) * 0.6)
        if face == "left" and 76 <= v and abs(u - wide / 2) < 186:
            return tone("plaster", 4 - (v % 24 < 1) * 0.9 - ((u - wide / 2 + 186) % 62 < 1) * 0.9)
        bay = 62 if face == "left" else 53
        p = (u - 8) % bay
        for z0, z1 in ((17, 62), (84, 132)):
            if 6 <= p < bay - 9 and z0 <= v < z1 and 8 < u < size - 8:
                return glass(p - 6, v - z0, bay - 15, z1 - z0, k * 0.8, (u - 8) // bay + (z0 > 50) * 20 + (face != "left") * 40)
            if 4 <= p < bay - 7 and z0 - 4 <= v < z0:
                return tone("plaster", (5 if v >= z0 - 2 else 2.4) + k)
        joint = v % 25 < 1 or p < 1
        return tone("plaster", 3.6 + k - joint * 0.9 - (noise(u // 5, v // 1, 7) < 0.02) * 0.8)

    s.add(Box(0, wide, 0, deep, 0, BUILD_H, front))
    rim = plain("plaster", 4)
    s.add(Box(-1, wide + 1, deep - 7, deep + 2, BUILD_H, BUILD_H + 8, rim), Box(wide - 8, wide + 1, 0, deep + 2, BUILD_H, BUILD_H + 8, rim))
    s.add(Box(0, wide, 0, 7, BUILD_H, BUILD_H + 8, rim), Box(0, 7, 0, deep, BUILD_H, BUILD_H + 8, rim))

    for l0, l1, tall in ((40, 96, 15), (wide - 96, wide - 40, 15)):
        s.add(Box(l0, l1, 40, 78, BUILD_H, BUILD_H + tall, plain("stone", 5)))
    s.add(Box(200, 330, 30, 84, BUILD_H, BUILD_H + 6, lambda f, u, v: tone("wood", 4 + LIGHT[f]) if f != "top" or min(u, v, 130 - u, 54 - v) < 3 else tone("leaf", 3 + (noise(u // 3, v // 3, 8) > 0.55) - (noise(u // 2, v // 2, 9) < 0.25))))
    s.render().crease(6)
    letters(s, wide, deep, NIGHT_INKS if night else INKS)
    return s.halo().image(night)


INKS = {"L3": ("plaster", 5), "C2": ("glass", 4), "C1": ("glass", 1), "A3": ("blue", 3), "A2": ("blue", 2), "A1": ("blue", 1), "B0": ("blue", 0)}
NIGHT_INKS = {**INKS, "L3": ("ember", 5), "C2": ("ember", 4), "C1": ("ember", 3), "A3": ("neon", 2), "A2": ("neon", 1), "A1": ("neon", 0)}


def letters(s, wide, deep, inks):
    w, h = logo.size(logo.SIGN)
    left, low, front = wide / 2 - w / 2, 80, deep
    for step in range(7):
        for (x, y), ink in logo.SIGN.items():
            z = low + h - y
            for half in (0, 1):
                a = left + x + half * 0.5
                u, v = s.at(a, front + step, z)
                name, k = inks[ink]
                s.put(u, v, (name, k) if step == 6 else ("blue", 0), a + front + step + z + 40)


PARK = (
    (".#######.", ".......#.", ".......#.", "....#....", "....#....", "#########", ".........", "..#####..", ".#.....#.", ".#.....#.", "..#####.."),
    ("..###..#.", ".#...#.#.", ".#...#.#.", "..###..#.", ".......#.", "######.#.", "...#.###.", "...#...#.", ".#.......", ".#.......", ".#######."),
)


def garden(u, v, k):
    if v < 24 + 5 * math.sin(u * 0.4):
        return tone("leaf", 3 + (noise(u // 2, v // 2, 5) > 0.55) - (noise(u // 3, v // 3, 6) < 0.3) + k)
    if v < 30 + 4 * math.sin(u * 0.4 + 1):
        return tone("bloom", 3 + (noise(u // 2, v // 2, 7) > 0.5) + k)
    return tone("glass", (5 if (u + v) % 30 < 4 else 4 if v > 48 else 3) + k)


def gate(facing, d0, tall, view=None, night=False):
    p = Side(facing, 2, 164)
    top = tall - 12

    def pane(face, u, v):
        if face == "top":
            return tone("wood", 5)
        k = LIGHT[face] * 0.7 if facing == "c" else 0
        if u < 2 or u >= 44 or abs(u - 23) < 2 or v < 7 or v >= top - 2:
            return tone("wood", (3 if 0 <= u - 23 < 1 else 4) + k)
        if 3 <= abs(u - 23) < 5 and 20 <= v < 40:
            return tone("gold", 3 + k)
        if view:
            return view(u, v, k)
        if night:
            return tone("ember", (4 if v >= 34 else 3) + k)
        return tone("glass", (4 if (u + v) % 30 < 5 else 2 if v < 34 else 3) + k)

    p.box(8, 56, d0 + 1, d0 + 4, 0, top, pane)
    for l in (1, 56):
        p.box(l, l + 7, d0 - 1, d0 + 6, 0, tall - 6, planks("wood", 4, 7, "v", l))
        p.box(l - 1, l + 8, d0 - 2, d0 + 7, 0, 5, plain("stone", 5))
    p.box(0, 64, d0 - 2, d0 + 7, tall - 6, tall, planks("wood", 5, 12, "u", 3))
    if view:
        def board(face, u, v):
            if face == "top" or min(u, v, 34 - u, 19 - v) < 1.5:
                return tone("jade", 4 + LIGHT[face] * 0.6)
            i, j = int((u - 7) // 11), 14 - int(v)
            x = int((u - 7) % 11)
            if 0 <= i < 2 and x < 9 and 0 <= j < 11 and PARK[i][j][x] == "#" and face == "left":
                return tone("plaster", 5)
            return tone("jade", 1)

        p.box(15, 49, d0 + 1, d0 + 5, tall, tall + 19, board)
    return p.done(6, night=night)


def pavilion_side(k, railed):
    return pavilion_frame((k,), (k,) if railed else ())
