import math
import random

from PIL import Image

from iso import h2, in_diamond, line, texel, vnoise
from palette import PALETTE, shift

TW, TH, COLS = 64, 32, 8
JOINT = "M2"
SIDES = ("UL", "UR", "DR", "DL")


def pixels():
    for y in range(TH):
        for x in range(TW):
            if in_diamond(x, y):
                yield x, y


def veins(seed, count, length, spread=0.5, heading=None):
    rnd = random.Random(seed)
    out = {}
    for k in range(count):
        ang = (heading if heading is not None else rnd.uniform(0, math.pi)) + rnd.uniform(-0.3, 0.3)
        px, py = rnd.uniform(14, 50), rnd.uniform(16, 48)
        px -= math.cos(ang) * length / 2
        py -= math.sin(ang) * length / 2
        stack = [(px, py, ang, length, 0)]
        while stack:
            sx, sy, sa, left, depth = stack.pop()
            last = (int(sx), int(sy / 2))
            while left > 0:
                sa += rnd.uniform(-spread, spread)
                sa += (ang - sa) * 0.25 if depth == 0 else 0
                nx, ny = sx + math.cos(sa) * 5, sy + math.sin(sa) * 5
                cur = (int(nx), int(ny / 2))
                for p in line(*last, *cur):
                    out[p] = max(out.get(p, 0), 2 if depth == 0 else 1)
                if depth < 2 and rnd.random() < 0.28:
                    stack.append((nx, ny, sa + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.1), left * 0.45, depth + 1))
                sx, sy, last = nx, ny, cur
                left -= 5
    return out


def cloud_noise(x, y, big, small, seed):
    X, Y = x * 0.85 + y * 1.05, y * 1.7 - x * 0.5
    X += (vnoise(x, y * 2, 5, seed + 21) - 0.5) * 7
    Y += (vnoise(x, y * 2, 5, seed + 22) - 0.5) * 7
    return vnoise(X, Y, big, seed) * 0.72 + vnoise(X, Y, small, seed + 5) * 0.28


def slab_edge(iu, iv, base):
    if iu == 0 or iv == 0:
        return JOINT
    if iu == 1 or iv == 1:
        return shift(base, 1)
    if iu == 31 or iv == 31:
        return shift(base, -1)
    return None


def marble(seed, base="M4", count=2, length=44, heading=None, cloud=0.5):
    vs = veins(seed, count, length, heading=heading)

    def fn(x, y):
        iu, iv = texel(x, y)
        e = slab_edge(iu, iv, base)
        if e:
            return e
        n = cloud_noise(x, y, 16, 7, seed)
        c = base
        if n > 0.5 + cloud * 0.22:
            c = shift(base, 1)
        elif n < 0.5 - cloud * 0.36:
            c = shift(base, -1)
        v = vs.get((x, y), 0)
        if v == 2:
            return shift(base, -2) if h2(x // 3, y, seed) < 0.45 else shift(base, -1)
        if v == 1:
            return shift(base, -1)
        if vs.get((x, y - 1), 0) == 2 and h2(x // 2, y, seed + 3) < 0.55:
            return shift(base, 2)
        return c

    return fn


def dark_marble(seed, count=2, heading=None):
    vs = veins(seed, count, 46, heading=heading)

    def fn(x, y):
        iu, iv = texel(x, y)
        e = slab_edge(iu, iv, "M1")
        if e:
            return e
        v = vs.get((x, y), 0)
        if v == 2:
            return "M3" if h2(x // 2, y, seed) < 0.5 else "M2"
        if v == 1:
            return "M2"
        n = cloud_noise(x, y, 15, 6, seed)
        if n < 0.36:
            return "M0"
        if n > 0.68:
            return "M2"
        return "M1"

    return fn


def cracked(seed, base_fn, deep="M0", soft="M1"):
    paths = [
        [(6, 13), (13, 14), (17, 12), (24, 14), (29, 13), (35, 16), (41, 15), (47, 18), (52, 17)],
        [(29, 13), (31, 10), (36, 8), (38, 5)],
        [(35, 16), (33, 20), (36, 23), (34, 27)],
        [(17, 12), (20, 9), (23, 8)],
        [(41, 15), (45, 12), (48, 12)],
    ]
    crack, chips = set(), set()
    for p in paths:
        for a, b in zip(p, p[1:]):
            crack.update(line(*a, *b))
    for cx, cy, r in ((30, 14, 3), (41, 16, 2)):
        for x in range(cx - 2 * r, cx + 2 * r + 1):
            for y in range(cy - r, cy + r + 1):
                if abs(x - cx) / 2 + abs(y - cy) <= r * (0.6 + 0.4 * h2(x // 2, y, seed)):
                    chips.add((x, y))

    def fn(x, y):
        iu, iv = texel(x, y)
        c = base_fn(x, y)
        if iu == 0 or iv == 0:
            return c
        if (x, y) in crack:
            return deep if h2(x // 2, y, seed) < 0.6 else soft
        if (x, y) in chips:
            return "M2" if (x, y - 1) not in chips else "M3"
        if (x, y - 1) in crack and h2(x // 3, y, seed + 1) < 0.7:
            return shift(c, 1)
        return c

    return fn


def mossy(seed, base_fn, amount=1.0):
    def cover(iu, iv):
        d = min(iu, iv * 1.2, (31 - iu) * 1.9, (31 - iv) * 1.5)
        n = vnoise(iu, iv, 5, seed) * 0.65 + vnoise(iu, iv, 2.4, seed + 1) * 0.35
        big = vnoise(iu, iv, 13, seed + 2)
        return n * 13 * amount - d - 1.2 - max(0.0, 0.6 - big) * 14

    def fn(x, y):
        iu, iv = texel(x, y)
        m = cover(iu, iv)
        if iu > 0 and iv > 0 and m > 0:
            r = h2(x, y, seed + 9)
            if m < 0.9:
                return "V1"
            if cover(iu - 1, iv - 1) < 0.9:
                return "V3" if r < 0.55 else "V2"
            return "V3" if r < 0.1 else ("V1" if r > 0.72 else "V2")
        if iu > 1 and iv > 1 and m > -0.8:
            return shift(base_fn(x, y), -1)
        return base_fn(x, y)

    return fn


def gold_trim(seed):
    inner = marble(seed, count=1, length=26)

    def fn(x, y):
        iu, iv = texel(x, y)
        e = slab_edge(iu, iv, "M4")
        if e:
            return e
        d = min(iu, iv, 31 - iu, 31 - iv)
        cu, cv = min(iu, 31 - iu), min(iv, 31 - iv)
        if cu <= 9 and cv <= 9:
            k = max(cu, cv)
            lit = (iu < 16) or (iv < 16 and iu < 16)
            if cu >= 3 and cv >= 3:
                if k == 9 or cu == 3 or cv == 3:
                    return "G3" if lit else "G2"
                if k == 8 or cu == 4 or cv == 4:
                    return "G1"
                if 5 <= cu <= 7 and 5 <= cv <= 7:
                    return "R3" if iu % 32 < 16 and cu == 5 else "R2"
        if d == 5:
            return "G4" if (iu == 5 or iv == 31 - 5) and h2(iu // 4, iv // 4, 3) < 0.35 else "G3"
        if d == 6:
            return "G2"
        if d == 7:
            return "G1" if iu == 7 or iv == 7 else "M3"
        if d < 5:
            return "M5" if h2(iu // 5, iv // 5, seed) < 0.3 else "M4"
        if d == 8 and (iu == 31 - 8 or iv == 31 - 8):
            return "M5"
        return inner(x, y)

    return fn


def flagstone(seed):
    cells = [
        (1, 18, 1, 13, "S3"), (19, 31, 1, 13, "S4"),
        (1, 10, 14, 31, "S4"), (11, 31, 14, 22, "S3"),
        (11, 21, 23, 31, "S4"), (22, 31, 23, 31, "S3"),
    ]

    def fn(x, y):
        iu, iv = texel(x, y)
        if iu == 0 or iv == 0:
            return JOINT
        for k, (a0, a1, b0, b1, base) in enumerate(cells):
            if a0 <= iu <= a1 and b0 <= iv <= b1:
                if (iu == a1 and a1 != 31) or (iv == b1 and b1 != 31):
                    return "S1"
                if (iu == a0 and iv == b0) or (iu == a0 and iv >= b1 - 1):
                    return "S1" if h2(k, 1, seed) < 0.5 else "S2"
                if iu == a0 or iv == b0:
                    return shift(base, 1)
                if iu == a1 - 1 or iv == b1 - 1:
                    return shift(base, -1)
                n = vnoise(x, y * 2, 6, seed + k) * 0.6 + vnoise(x, y * 2, 3, seed + k + 9) * 0.4
                if n > 0.7:
                    return shift(base, 1)
                if n < 0.27:
                    return shift(base, -1)
                return base
        return "S1"

    return fn


def star_shape(X, Y, big, small, waist):
    r = math.hypot(X, Y)
    if r == 0:
        return 1.0, 0, 0.0
    ang = math.atan2(Y, X)
    k = round(ang / (math.pi / 4))
    da = ang - k * math.pi / 4
    tip = big if k % 2 == 0 else small
    ax, ay = r * math.cos(da), r * math.sin(da)
    width = (1 - ax / tip) * waist
    return width - abs(ay), k % 8, ay


def star_inlay(seed):
    base = marble(seed, count=1, length=30)

    def fn(x, y):
        iu, iv = texel(x, y)
        if min(iu, iv) == 0:
            return JOINT
        X, Y = x + 0.5 - 32, (y + 0.5 - 16) * 2
        w, k, side = star_shape(X, Y, 23, 13, 6)
        if w > 0:
            return "G4" if side * 1 > 0 and k in (2, 3, 4, 5) else ("G3" if side > 0 else "G2")
        if w > -1.6:
            return "M1"
        r = math.hypot(X, Y)
        if 17.5 < r < 19.5 and w < -2:
            return "M2"
        return base(x, y)

    return fn


def carpet_band(d, along):
    if d == 0:
        return "M1"
    if d <= 3:
        strand = (along // 2) % 2 == 0
        if strand:
            return "G3" if d >= 2 else "G2"
        return "R0" if d == 3 else "W0"
    if d == 4:
        return "G1"
    if d == 5:
        return "G4" if (along // 2) % 4 == 0 else "G3"
    if d == 6:
        return "G3"
    if d == 7:
        return "G1"
    if d == 8:
        return "R0"
    return None


def carpet_field(iu, iv):
    mu, mv = min(iu, 31 - iu), min(iv, 31 - iv)
    du, dv = abs(iu - 15.5), abs(iv - 15.5)
    s = du + dv
    m = max(du, dv)
    if m < 1:
        return "G3"
    if m < 2:
        return "R0"
    if m < 4:
        return "R3" if iu <= 15 else "R1"
    if m < 5:
        return "R1"
    if min(du, dv) < 1 and 6 <= m < 10:
        return "R3"
    if min(du, dv) < 2 and 7 <= m < 9:
        return "R1"
    if 10 <= s < 11.2 and min(du, dv) > 3:
        return "R1"
    if abs(mu - mv) < 1 and 10 <= mu <= 11:
        return "R1"
    n = h2(iu // 2, iv // 2, 77)
    if n < 0.07:
        return "R1"
    if n > 0.95:
        return "R3"
    return "R2"


def corner_block(cu, cv, lit):
    k = max(cu, cv)
    if k <= 1:
        return "G4" if lit else "G3"
    if k == 2:
        return "G1"
    if k == 3:
        return "R3" if lit else "R2"
    along = min(cu, cv)
    return carpet_band(k, along)


def carpet(connects):
    open_sides = [s for s in SIDES if s not in connects]

    def fn(x, y):
        iu, iv = texel(x, y)
        dist = {"UL": (iu, iv), "UR": (iv, iu), "DR": (31 - iu, iv), "DL": (31 - iv, iu)}
        best = None
        for s in open_sides:
            d, along = dist[s]
            if best is None or d < best[0]:
                best = (d, along)
        if best and best[0] <= 8:
            return carpet_band(*best)
        for s, t in (("UL", "UR"), ("UR", "DR"), ("DR", "DL"), ("DL", "UL")):
            if s in connects and t in connects:
                cu, cv = dist[s][0], dist[t][0]
                if max(cu, cv) <= 8:
                    return corner_block(cu, cv, iu > 15 and iv > 15 or s == "UR")
        if best and best[0] == 9:
            return "R1"
        return carpet_field(iu, iv)

    return fn


def emblem_color(gx, gy):
    X, Y = gx + 0.5 - 64, (gy + 0.5 - 32) * 2
    r = math.hypot(X, Y)
    lx, ly = gx % 64, gy
    if r > 43.5:
        u, v = (gx + 2 * gy - 63) / 2 + 0.25, (2 * gy - gx + 64) / 2 + 0.25
        d = min(u, v, 64 - u, 64 - v)
        if d < 1 and (u < 1 or v < 1):
            return JOINT
        if 4 <= d < 5:
            return "G3"
        if 5 <= d < 6:
            return "G1"
        if d < 4:
            return "M4" if d >= 1.9 else "M5"
        if r < 46:
            return "M2"
        n = vnoise(gx, gy * 2, 7, 41)
        return "M0" if n < 0.4 else ("M2" if n > 0.72 else "M1")
    if r > 41.5:
        return "G4" if X + Y < -20 else ("G3" if X + Y < 25 else "G2")
    if r > 39.8:
        return "G2" if X + Y < 10 else "G1"
    if r > 33.5:
        ang = math.atan2(Y, X)
        seg = (ang / (2 * math.pi) * 32) % 1
        idx = int((ang / (2 * math.pi) * 32) % 32)
        if seg < 0.16:
            return "R0"
        return ("R3" if h2(idx, 3) < 0.35 else "R2") if idx % 2 == 0 else ("M6" if h2(idx, 5) < 0.4 else "M5")
    if r > 31.8:
        return "G2" if X + Y < 10 else "G1"
    if r < 10.5:
        if r > 8.6:
            return "G4" if X + Y < 0 else "G2"
        if r > 7.2:
            return "R0"
        if -5 < X < -1 and -4.5 < Y < -1.5:
            return "M6"
        return "R3" if X + Y < 0 and r > 2.5 else ("R2" if X + Y < 5 else "R1")
    w, k, side = star_shape(X, Y, 32, 21, 10)
    if w > 0:
        lit = side > 0
        if k % 2 == 0:
            return "G4" if lit else "G2"
        return "M6" if lit else "M3"
    if w > -1.4:
        return "B0"
    n = h2(gx // 3, gy // 2, 13)
    if 24.3 < r < 26.2:
        return "B3" if n < 0.5 else "B2"
    if (gx // 1 + gy * 2) % 7 == 0 and n < 0.4:
        return "B0"
    return "B2" if n > 0.78 else "B1"


def emblem(dc, dr):
    ox, oy = 32 + (dc - dr) * 32, (dc + dr) * 16

    def fn(x, y):
        return emblem_color(x + ox, y + oy)

    return fn


def catalog():
    light = [marble(11, heading=0.5), marble(23, heading=2.4), marble(37, count=1, length=50, heading=0.2)]
    tiles = [
        ("marble_light_a", light[0]),
        ("marble_light_b", light[1]),
        ("marble_light_c", light[2]),
        ("marble_dark_a", dark_marble(52, heading=0.4)),
        ("marble_dark_b", dark_marble(31, heading=2.7)),
        ("marble_cracked", cracked(3, marble(61, count=0))),
        ("marble_mossy", mossy(8, marble(29, count=1, length=34, heading=0.3), 1.1)),
        ("marble_star", star_inlay(83)),
        ("marble_gold_trim", gold_trim(91)),
        ("flagstone", flagstone(4)),
        ("flagstone_mossy", mossy(14, flagstone(7), 0.85)),
        ("marble_dark_cracked", None),
    ]
    tiles[11] = ("marble_dark_cracked", cracked(9, dark_marble(47, count=0), "OUT", "M0"))
    out = [{"name": n, "fn": f, "connects": [], "group": None, "dc": 0, "dr": 0} for n, f in tiles]
    for dc, dr in ((0, 0), (1, 0), (0, 1), (1, 1)):
        out.append({"name": "emblem_c%dr%d" % (dc, dr), "fn": emblem(dc, dr), "connects": [],
                    "group": "emblem", "dc": dc, "dr": dr})
    for mask in range(16):
        con = [s for i, s in enumerate(SIDES) if mask >> i & 1]
        name = "carpet_" + ("_".join(s.lower() for s in con) if con else "none")
        out.append({"name": name, "fn": carpet(con), "connects": con, "group": "carpet", "dc": 0, "dr": 0})
    return out


def build():
    cat = catalog()
    rows = -(-len(cat) // COLS)
    sheet = Image.new("RGBA", (TW * COLS, TH * rows), (0, 0, 0, 0))
    px = sheet.load()
    meta = []
    for i, t in enumerate(cat):
        bx, by = i % COLS * TW, i // COLS * TH
        for x, y in pixels():
            px[bx + x, by + y] = PALETTE[t["fn"](x, y)] + (255,)
        meta.append({"id": i, "name": t["name"], "connects": t["connects"], "group": t["group"],
                     "dc": t["dc"], "dr": t["dr"]})
    return sheet, meta


if __name__ == "__main__":
    import sys
    s, _ = build()
    s.resize((s.width * 3, s.height * 3), Image.NEAREST).save(sys.argv[1])
