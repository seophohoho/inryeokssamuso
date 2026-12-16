import math

from PIL import Image

from iso import Iso, h2, line, vnoise
from palette import shift

TW, TH, COLS, WALL = 64, 128, 8, 96
COURSE = 10
BASE, STRING, CORNICE = 12, 82, 85
WINDOW = 16, 11.5, 22, 56


class Wall:
    def __init__(self, sides):
        self.c = Iso(TW, TH, 32, TH - 32)
        self.sides = sides

    def plane(self, side, d, s0, s1, z0, z1, fn, sh=0):
        g = fn if isinstance(fn, str) else (lambda s, z: fn(s + s0, z + z0))
        if side == "NE":
            self.c.left(d, s0, s1, z0, z1, g, sh)
        else:
            self.c.right(d, s0, s1, z0, z1, g, sh - 1)

    def slab(self, side, d0, d1, s0, s1, z0, z1, top, front, end, sh=0):
        g = front if isinstance(front, str) else (lambda s, z: front(s + s0, z + z0))
        if side == "NE":
            self.c.box(s0, s1, d0, d1, z0, z1, top, g, end, sl=sh, sr=sh - 1, st=sh + 1)
        else:
            self.c.box(d0, d1, s0, s1, z0, z1, top, end, g, sl=sh, sr=sh - 1, st=sh + 1)


def block_of(s, z):
    row = int((z - BASE) // COURSE)
    joints = ((6, 24), (14, 31), (2, 19))[row % 3]
    s = s % 32
    k = 0
    for i, j in enumerate(joints):
        if s >= j:
            k = i + 1
    k %= len(joints)
    start = joints[k - 1]
    end = joints[k]
    return row, k, (s - start) % 32, (end - 1 - s) % 32, (z - BASE) % COURSE


def ashlar(s, z, seed=0, shared=True):
    row, k, l, r, h = block_of(s, z)
    if l == 0 or h == 0:
        return "S2"
    crosses = block_of(0, z)[1] == k
    tone = h2(row, k, 3 if crosses else 3 + seed)
    base = "S3" if tone < 0.3 else "S4"
    if tone > 0.86:
        base = "S3"
    if h == COURSE - 1 or l == 1:
        return shift(base, 1) if h2(s // 3, z, 5) < 0.8 else base
    if h == 1 or r == 0:
        return shift(base, -1)
    if crosses and (l < 3 or s % 32 < 2 or s % 32 > 29):
        return base
    n = vnoise(s + row * 37 + k * 11, z * 1.6, 5, 9 + seed) * 0.6 + vnoise(s + k * 31, z * 1.6, 2.3, 4 + seed) * 0.4
    if n > 0.72:
        return shift(base, 1)
    if n < 0.26:
        return shift(base, -1)
    return base


def face(seed=0):
    def fn(s, z):
        if z < BASE:
            return "S3"
        if z < STRING:
            c = ashlar(s, z, seed)
            return shift(c, -1) if z >= STRING - 3 else c
        return "S2"

    return fn


def plinth_front(s, z):
    if z == 0:
        return "M1"
    if z >= 8:
        return "M4" if z == 8 else "M5"
    if s % 16 == 0:
        return "M1"
    n = vnoise(s % 32, z * 2, 8, 12, period=4)
    if s % 16 == 1:
        return "M4"
    if n > 0.66:
        return "M4"
    if n < 0.3:
        return "M2"
    return "M3"


def crown_front(s, z):
    z -= CORNICE
    if z < 5:
        if s % 8 < 5:
            return "S5" if z == 4 or s % 8 == 0 else ("S3" if s % 8 == 4 or z == 0 else "S4")
        return "S1"
    return "S4"


def crown_top_front(s, z):
    z -= CORNICE + 5
    if z == 0:
        return "G1"
    if z == 1:
        return "G4" if s % 16 in (3, 4, 5) else "G3"
    if z == 2:
        return "G2"
    if z == 5:
        return "S5"
    return "S4" if h2(s // 4, z, 4) < 0.85 else "S5"


def dressing(w, side, seed=0, plinth=True, cornice=True):
    w.plane(side, 0, 0, 32, 0, WALL, face(seed))
    if plinth:
        w.slab(side, 0, 4, 0, 32, 0, 10, "M4", plinth_front, None)
        w.slab(side, 0, 2, 0, 32, 10, 12, "M3", "M4", None)
    if cornice:
        w.plane(side, 1, 0, 32, STRING, CORNICE, lambda s, z: "G1" if z == STRING else ("G3" if z == STRING + 1 else "G2"))
        w.slab(side, 0, 2, 0, 32, CORNICE, CORNICE + 5, None, crown_front, None)
        w.slab(side, 0, 5, 0, 32, CORNICE + 5, WALL, "S4", crown_top_front, None)


def mutate(w, side, fn, d=0):
    def g(s, z):
        return fn(int(s), int(z))

    w.plane(side, d, 0, 32, 0, WALL, g)


def stone_a(side):
    w = Wall([side])
    dressing(w, side, 0)
    return w


def stone_b(side):
    w = Wall([side])
    dressing(w, side, 8)
    crack = {}
    pts = [(9, 77), (12, 70), (10, 64), (15, 57), (14, 50), (19, 44), (18, 38)]
    for a, b in zip(pts, pts[1:]):
        for p in line(*a, *b):
            crack[p] = 1
    for a, b in (((15, 57), (21, 60)), ((21, 60), (25, 58)), ((14, 50), (8, 46))):
        for p in line(*a, *b):
            crack[p] = 1

    def moss(s, z):
        n = vnoise(s, z * 0.8, 7, 33) * 0.55 + vnoise(s, z, 3, 34) * 0.45
        d = min(s, 31 - s)
        return n * 13 + 3 - (z - 12) * 0.7 - max(0, 7 - d) * 1.6

    def fn(s, z):
        if (s, z) in crack:
            return "S1"
        if (s, z + 1) in crack and h2(s, z, 4) < 0.6:
            return "S5"
        if z >= 12 and moss(s, z) > 4:
            e = moss(s, z + 1) <= 4
            return "V3" if e else ("V1" if h2(s, z, 2) < 0.35 else "V2")
        return None

    mutate(w, side, fn)
    return w


def arch_inside(s, z, c, half, sill, spring, point=1.35):
    if z < sill:
        return False
    if z < spring:
        return abs(s - c) < half
    rad = half * 2 * point / 1.35 * 0.95
    off = rad - half
    dx = abs(s - c) + off
    dz = z - spring
    return dx * dx + dz * dz < rad * rad


def glass(s, z):
    c, half, sill, spring = WINDOW
    x, y = s + 0.5 - c, z + 0.5
    if not arch_inside(s + 0.5, y, c, half - 1.2, sill + 1, spring):
        return "!OUT"
    edge = not arch_inside(s + 0.5, y, c, half - 3.4, sill + 3.4, spring)
    if edge:
        k = int(z // 4) if abs(x) > 6 or z > spring else int(s // 3)
        if z % 4 == 0 and z < spring + 8 and abs(x) > 5:
            return "!OUT"
        return ("!R3", "!G3", "!B2", "!G3")[k % 4]
    if not arch_inside(s + 0.5, y, c, half - 4.2, sill + 4.2, spring):
        return "!OUT"
    cy = 59.5
    X, Y = x, y - cy
    r = math.hypot(X, Y)
    if r < 8.0:
        if r > 6.8:
            return "!G3" if X - Y < 0 else "!G2"
        star = emblem_star(X, Y, 7.4, 4.8, 3)
        if star and star != "R0":
            return "!" + star
        return "!B3" if X - Y < -5 else ("!B2" if X - Y < 2 else "!B1")
    if r < 9.0:
        return "!OUT"
    if z > cy:
        return "!B3" if (s + z) % 5 == 0 else ("!B2" if X < 0 else "!B1")
    if abs(x) < 0.6:
        return "!OUT"
    if abs(z - 33) < 0.6 and abs(x) < 7:
        return "!OUT"
    px, pz = abs(x) - 3.4, (z + 0.5 - sill - 7) % 9 - 4.5
    d = abs(px) * 1.35 + abs(pz)
    row = int((z - sill - 7) // 9)
    if z < 33:
        return ("!G4" if abs(x) < 2.5 else "!G3") if (z - sill) > 8 else ("!R3" if x < 0 else "!R2")
    if d < 1.3:
        return "!M6"
    if d < 3.2:
        return ("!R3", "!G3", "!R3", "!V3")[row % 4] if x < 0 else ("!F1", "!G3", "!R2", "!V2")[row % 4]
    if d < 4.3:
        return "!OUT"
    return ("!B2" if pz > 0 else "!B1") if px < 0 else ("!P2" if pz > 0 else "!P1")


def recess(w, side, inside, depth, deep_fn, jamb="S3", sill="S5", sill_z=None):
    def fn(s, z):
        if not inside(s + 0.5, z + 0.5):
            return None
        steps = depth * 2
        for k in range(1, steps + 1):
            t = k / 2
            if not inside(s + 0.5 - t, z + 0.5 - t):
                if not inside(s + 0.5 - t + 0.5, z + 0.5 - t):
                    return sill if z - t < (sill_z if sill_z is not None else -1) + 1 else shift(jamb, -1)
                return jamb
        return deep_fn(int(math.floor(s - depth)), int(math.floor(z - depth)))

    mutate(w, side, fn)


def window(side):
    w = Wall([side])
    dressing(w, side, 2)
    c, half, sill, spring = WINDOW

    def frame(s, z):
        a, b = s + 0.5, z + 0.5
        if arch_inside(a, b, c, half, sill, spring):
            return None
        if arch_inside(a, b, c, half + 3, sill - 3, spring):
            ang = math.atan2(b - spring, a - c)
            if b > spring and int((ang / math.pi) * 9 + 20) != int((math.atan2(b - spring, a - 1 - c) / math.pi) * 9 + 20):
                return "S2"
            if b <= spring and int(b) % 8 == 2:
                return "S2"
            return "S5" if a < c or b > spring + 6 else "S4"
        if arch_inside(a, b, c, half + 4, sill - 4, spring) and z >= sill - 3:
            return "S2"
        return None

    mutate(w, side, frame)

    def glow(s, z):
        return glass(s + 2, z + 2)

    recess(w, side, lambda a, b: arch_inside(a, b, c, half, sill, spring), 2, glow, sill_z=sill)
    w.slab(side, 0, 3, 3, 29, sill - 4, sill - 1, "S4", lambda s, z: "S4" if z > sill - 4 else "S2", "S3")
    return w


def emblem_star(X, Y, big=9.6, small=6.4, waist=3.4):
    r = math.hypot(X, Y)
    if r < 2.3:
        return "M6" if X < -0.4 and Y > 0.4 else "R1"
    if r < 3.3:
        return "G1"
    ang = math.atan2(Y, X)
    k = round(ang / (math.pi / 4))
    da = ang - k * math.pi / 4
    tip = big if k % 2 == 0 else small
    ax, ay = r * math.cos(da), r * math.sin(da)
    w = (1 - ax / tip) * waist - abs(ay)
    if w > 0:
        if k % 2 == 0:
            return "G4" if (ay > 0) == (k in (2, 4, -4)) else "G3"
        return "G3"
    if w > -1.1:
        return "R0"
    return None


def banner(side):
    w = Wall([side])
    dressing(w, side, 5)
    s0, s1, top = 4, 28, 78

    def low(s):
        return 23 + (12 - abs(s + 0.5 - 16)) * 0.8

    def inside(s, z):
        return s0 <= s < s1 and low(s) <= z < top

    def shade(s, z):
        if not inside(s, z) and inside(s - 3, z + 3) and z >= 12:
            return shift(ashlar(s, z, 5), -1)
        return None

    mutate(w, side, shade)

    def cloth(s, z):
        if not inside(s, z):
            return None
        x = s + 0.5 - 16
        e = min(s - s0, s1 - 1 - s)
        b = z - low(s)
        if b < 2.4:
            return "G3" if s % 2 else "G1"
        fold = math.sin(s * 0.82 + (top - z) * 0.03 + 0.4)
        if e == 0:
            return "G2"
        if e == 1 or b < 4:
            return "G4" if fold > 0.6 else "G3"
        if e == 2 or b < 5.2:
            return "R0"
        star = emblem_star(x, (z + 0.5 - 56) * 0.86)
        if star:
            return star
        if z > 73:
            return "R0" if z < 75 else ("R1" if fold < 0 else "R2")
        for k in (0, 5):
            if abs((z - 40 + k) - abs(x) * -0.8 - 0) < 0.8 and abs(x) < 7.5:
                return "G3" if k == 0 else "G2"
        return "R3" if fold > 0.74 else ("R1" if fold < -0.55 else "R2")

    w.plane(side, 2, 0, 32, 0, WALL, cloth)
    w.slab(side, 1, 4, 2, 30, 77, 80, "G4", lambda s, z: "G3" if z > 77 else "G1", "G2")
    for k in (1, 29):
        w.slab(side, 0, 5, k, k + 2, 76, 81, "G4", "G3", "G2")
    return w


FLAME = [
    ".....a......",
    ".....aa.....",
    "....aba..a..",
    "...aaba..a..",
    "...abba.aba.",
    "..aabbbaaba.",
    "..abbcbabba.",
    ".aabccbbcba.",
    ".abbcccccba.",
    ".abccdccdcb.",
    ".abccddddcb.",
    "..bcddddcb..",
    "..bbcdddcb..",
    "...bbcccb...",
    "....bbbb....",
]
FLAME_KEY = {"a": "R3", "b": "F1", "c": "G3", "d": "M6"}


def torch(side):
    w = Wall([side])
    dressing(w, side, 1)

    def halo(s, z):
        r = math.hypot(s + 0.5 - 14, (z + 0.5 - 66) * 0.9)
        if z >= STRING - 2 or z < BASE:
            return None
        c = ashlar(s, z, 1)
        if r < 13.5:
            return shift(c, 1) if c != "S5" else "S5"
        if r < 16 and (s + z) % 2 == 0 and c in ("S3", "S4"):
            return shift(c, 1)
        return None

    mutate(w, side, halo)

    def plate(s, z):
        if s in (11, 20) or z in (36, 53):
            return "G3" if s == 11 or z == 53 else "G1"
        if s in (13, 18) and z in (38, 51):
            return "G4"
        return "M1" if h2(s, z, 2) < 0.8 else "M2"

    w.slab(side, 0, 2, 11, 21, 36, 54, "G4", plate, "M0")
    w.slab(side, 2, 6, 15, 17, 43, 46, "M3", "M2", "M1")
    ca, cb = (16, 8) if side == "NE" else (8, 16)

    def wood(nx, z, r):
        return "W4" if nx < -0.4 else ("W3" if nx < 0.1 else ("W2" if nx < 0.6 else "W1"))

    def iron(nx, z, r):
        return "M4" if nx < -0.5 else ("M2" if nx < 0.2 else "M1")

    def wrap(nx, z, r):
        if z % 3 == 0:
            return "W0"
        return "G2" if nx < -0.2 else "G1"

    w.c.lathe(ca, cb, 34, 54, lambda z: 2 + (z - 34) * 0.03, wood)
    w.c.lathe(ca, cb, 42, 46, 4, iron, "M3")
    w.c.lathe(ca, cb, 53, 60, lambda z: 3.4 + (z - 53) * 0.25, wrap, "R2")
    x, y = w.c.point(ca, cb, 60)
    w.c.sprite(FLAME, FLAME_KEY, int(x) - 6, int(y) - 13, 200)
    return w


def pier_tone(l, width):
    t = l / max(1, width - 1)
    return t


def pier_side(width):
    def fn(l, z):
        e = min(l, width - 1 - l)
        if z < 4:
            return "M3" if z else "M1"
        if z < 10:
            return "M4" if z < 9 else "M5"
        if z < 13:
            return "G3" if z == 12 else "G1" if z == 10 else "G2"
        if z < 72:
            if e == 0:
                return "M5"
            if (z - 13) % 20 == 0:
                return "M2"
            if width > 8 and 3 <= l < width - 3 and 17 < z < 68:
                if l == 3 or z == 67:
                    return "M2"
                if l == width - 4 or z == 18:
                    return "M5"
                return "M3"
            return "M4" if h2(l, z // 3, 7) < 0.88 else "M3"
        if z < 75:
            return "G1" if z == 72 else "G3"
        if z < 85:
            k = (l + (z // 3) * 2) % 4
            return "G4" if k == 0 else ("G2" if k == 3 else "G3")
        if z < 87:
            return "G1" if z == 85 else "G2"
        return "M5" if z == 95 else "M4"

    return fn


def corner():
    w = Wall(["NW", "NE"])
    for side in ("NW", "NE"):
        dressing(w, side, 0)
    fn = pier_side(11)
    c = w.c
    c.box(0, 13, 0, 13, 0, 10, "M5", pier_side(13), pier_side(13))
    c.box(0, 11, 0, 11, 10, 85, "M5", lambda a, z: fn(a, z + 10), lambda b, z: fn(b, z + 10))
    c.box(0, 13, 0, 13, 75, 87, "M5", lambda a, z: fn(a, z + 75), lambda b, z: fn(b, z + 75))
    c.box(0, 14, 0, 14, 87, 96, "M5", lambda a, z: fn(a, z + 87), lambda b, z: fn(b, z + 87))
    return w


def pilaster(side):
    w = Wall([side])
    dressing(w, side, 0)

    def part(z0, z1, half, d, width):
        fn = pier_side(width)
        s0 = 16 - half
        w.slab(side, 0, d, s0, 16 + half, z0, z1, "M5", lambda s, z: fn(s - s0, z), lambda s, z: fn(min(s, width - 1), z + z0))

    part(0, 10, 8, 6, 16)
    part(10, 85, 6, 4, 12)
    part(75, 87, 7, 5, 14)
    part(87, 96, 8, 7, 16)
    return w


def door(side, part):
    w = Wall([side])
    dressing(w, side, 3 + part, plinth=False)
    off = part * 32
    c, half, sill, spring = 32, 22, 0, 44

    def inside(a, b):
        return arch_inside(a + off, b, c, half, -8, spring, 1.15)

    p0, p1 = (0, 5) if part == 0 else (27, 32)
    w.slab(side, 0, 4, p0, p1, 0, 10, "M4", plinth_front, "M3")
    w.slab(side, 0, 2, p0, p1, 10, 12, "M3", "M4", "M3")

    def frame(s, z):
        a, b = s + off + 0.5, z + 0.5
        if arch_inside(a, b, c, half, -8, spring, 1.15):
            return None
        if arch_inside(a, b, c, half + 5, -8, spring, 1.15):
            rim = arch_inside(a, b, c, half + 1.2, -8, spring, 1.15)
            if rim:
                return "G3" if a < c else "G2"
            if b > spring:
                k0 = int(math.atan2(b - spring, a - c) / math.pi * 13)
                k1 = int(math.atan2(b - spring, a - 1 - c) / math.pi * 13)
                if k0 != k1:
                    return "M1"
            elif int(b) % 11 == 10:
                return "M1"
            return "M5" if a < c else "M4"
        if arch_inside(a, b, c, half + 6, -8, spring, 1.15):
            return "S1"
        return None

    mutate(w, side, frame)

    def leaf(s, z):
        a = s + off + 0.5
        x = a - c
        if abs(x) < 1:
            return "!OUT"
        if z < 3:
            return "M1"
        for hz in (12, 34, 54):
            if hz <= z < hz + 3 and abs(x) > 3:
                if z == hz:
                    return "M0"
                if int(abs(x)) % 6 == 5 and z == hz + 1:
                    return "G3"
                return "M2" if z == hz + 2 else "M1"
        r = math.hypot(abs(x) - 4.5, z - 27.5)
        if 1.6 < r < 3.1:
            return "G4" if z > 28 else "G2"
        p = int(abs(x)) % 5
        if p == 0:
            return "W0"
        g = vnoise(abs(x) * 2, z * 0.35, 1.7, int(abs(x)) // 5)
        if p == 1:
            return "W4" if g > 0.4 else "W3"
        return "W2" if g < 0.36 else "W3"

    recess(w, side, inside, 3, leaf, jamb="M3", sill="M4")
    return w


KINDS = [("stone_a", stone_a), ("stone_b", stone_b), ("window", window), ("banner", banner), ("torch", torch)]


def catalog():
    out = []
    for name, fn in KINDS:
        for side in ("NW", "NE"):
            out.append((name + "_" + side.lower(), side, None, 0, fn(side)))
    out.append(("corner", "CORNER", None, 0, corner()))
    for side in ("NW", "NE"):
        out.append(("pilaster_" + side.lower(), side, None, 0, pilaster(side)))
    for side in ("NW", "NE"):
        for part in (0, 1):
            out.append(("door_%s_%s" % ("ab"[part], side.lower()), side, "door_" + side.lower(), part, door(side, part)))
    return out


def build():
    cat = catalog()
    rows = -(-len(cat) // COLS)
    sheet = Image.new("RGBA", (TW * COLS, TH * rows), (0, 0, 0, 0))
    meta = []
    for i, (name, side, group, part, w) in enumerate(cat):
        sheet.paste(w.c.image(), (i % COLS * TW, i // COLS * TH))
        meta.append({"id": i, "name": name, "side": side, "group": group, "part": part})
    return sheet, meta


if __name__ == "__main__":
    import sys
    s, _ = build()
    bg = Image.new("RGBA", s.size, (90, 90, 110, 255))
    bg.alpha_composite(s)
    bg.resize((s.width * 3, s.height * 3), Image.NEAREST).save(sys.argv[1])
