import math

from PIL import Image

from iso import h2, in_diamond, line, texel, vnoise
from palette import PALETTE, shift

TW, TH, COLS = 64, 32, 8
SIDES = ("UL", "UR", "DR", "DL")
JOINTS = ((0, 18), (10, 28), (5, 22), (14, 30))
RUG_C, RUG_R = 4, 3


def pixels():
    for y in range(TH):
        for x in range(TW):
            if in_diamond(x, y):
                yield x, y


def board(iu, iv):
    row, h = iv // 8, iv % 8
    j0, j1 = JOINTS[row]
    if j0 <= iu < j1:
        return row, 1, iu - j0, h, False
    return row, 0, (iu - j1) % 32, h, j0 > 0


def plank_tone(iu, iv, seed):
    row, k, l, h, crosses = board(iu, iv)
    if h == 0:
        return "T1"
    if l == 0:
        return "T1"
    t = h2(row, k, 5 if crosses else 5 + seed)
    base = "T2" if t < 0.34 else "T3"
    edge = crosses and (iu < 3 or iu > 28)
    if edge:
        return base
    n = vnoise(iu * 0.22 + row * 9 + k * 5, h * 1.1 + row * 3, 1.5, 31 + seed)
    if n > 0.83:
        return shift(base, 1)
    if n < 0.16:
        return shift(base, -1) if base == "T3" else base
    if h == 1 and n > 0.62:
        return shift(base, 1)
    return base


def plank(seed):
    def fn(x, y):
        return plank_tone(*texel(x, y), seed)

    return fn


def worn(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        row, k, l, h, crosses = board(iu, iv)
        c = plank_tone(iu, iv, seed)
        if crosses or c == "T1" or (row + k) % 2:
            return c
        return "T4" if 1 < l and 1 < h < 7 and vnoise(iu * 0.3, iv * 0.8, 2, seed) > 0.3 else "T3"

    return fn


def nailed(seed):
    nails = {(3, 4), (16, 4), (13, 12), (26, 12), (8, 20), (20, 20), (17, 28), (28, 28)}

    def fn(x, y):
        iu, iv = texel(x, y)
        if (iu, iv) in nails:
            return "W1"
        return plank_tone(iu, iv, seed)

    return fn


def split(seed):
    crack = set()
    for a, b in (((18, 11), (27, 14)), ((27, 14), (33, 14)), ((33, 14), (41, 18)), ((33, 14), (37, 12))):
        crack.update(line(*a, *b))

    def fn(x, y):
        if (x, y) in crack:
            return "W1"
        c = plank_tone(*texel(x, y), seed)
        return shift(c, 1) if (x, y - 1) in crack and c != "T1" else c

    return fn


def patched(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        if 9 <= iu <= 23 and 8 <= iv <= 24:
            if iu in (9, 23) or iv in (8, 24):
                return "W1"
            if (iu, iv) in ((11, 11), (21, 11), (11, 21), (21, 21)):
                return "S3"
            if (iu - 9) % 5 == 0:
                return "W2"
            return "W4" if vnoise(iv * 0.3, iu * 1.2, 1.5, seed) > 0.62 else "W3"
        return plank_tone(iu, iv, seed)

    return fn


def flagstone(seed, cells):
    def fn(x, y):
        iu, iv = texel(x, y)
        if iu == 0 or iv == 0:
            return "S0"
        for k, (a0, a1, b0, b1, base) in enumerate(cells):
            if a0 <= iu <= a1 and b0 <= iv <= b1:
                if (iu == a1 and a1 != 31) or (iv == b1 and b1 != 31):
                    return "S0"
                n = vnoise(x, y * 2, 7, seed + k)
                if (iu == a0 or iv == b0) and n > 0.35:
                    return shift(base, 1)
                return shift(base, -1) if n < 0.28 else base
        return "S0"

    return fn


def star(X, Y, big, small, waist):
    r = math.hypot(X, Y)
    ang = math.atan2(Y, X)
    k = round(ang / (math.pi / 4))
    da = ang - k * math.pi / 4
    tip = big if k % 2 == 0 else small
    ax, ay = r * math.cos(da), r * math.sin(da)
    return (1 - ax / tip) * waist - abs(ay), k % 8, ay


def spark(X, Y, R):
    return math.sqrt(abs(X)) + math.sqrt(abs(Y)) < math.sqrt(R) or math.hypot(X, Y) < R * 0.3


def emblem_color(gx, gy):
    X, Y = gx + 0.5 - 64, (gy + 0.5 - 32) * 2
    r = math.hypot(X, Y)
    u, v = (gx + 2 * gy - 63) // 2, (2 * gy - gx + 64) // 2
    ground = plank_tone(u % 32, v % 32, 2)
    if r > 42:
        return ground
    if r > 40:
        return "W1"
    if r > 36:
        return "W4" if X + Y < 0 else "W3"
    if r > 34.5:
        return "W1"
    if r < 7:
        return "W1" if r > 5.4 else ("R3" if X + Y < 0 else "R2")
    w, k, side = star(X, Y, 32, 19, 9)
    if w > 0:
        if k % 2 == 0:
            return "T5" if side > 0 else "W4"
        return "W4" if side > 0 else "W3"
    if w > -1.4:
        return "W1"
    return "T1" if ground == "T1" else shift(ground, -1)


def emblem(dc, dr):
    ox, oy = 32 + (dc - dr) * 32, (dc + dr) * 16
    return lambda x, y: emblem_color(x + ox, y + oy)


def runner_band(d, along):
    if d == 0:
        return "T1"
    if d <= 2:
        return "P1" if (along // 2) % 2 == 0 else "T1"
    if d == 3:
        return "R0"
    if d <= 5:
        return "R3" if d == 4 else "R2"
    if d == 6:
        return "P1" if (along // 2) % 3 else "R2"
    if d == 7:
        return "R0"
    return None


def runner_field(iu, iv):
    du, dv = abs(iu - 15.5), abs(iv - 15.5)
    s = du + dv
    if s < 2.2:
        return "R3"
    if 4 <= s < 5.6:
        return "R2"
    return "R2" if vnoise(iu, iv, 3, 7) > 0.8 else "R1"


def carpet(connects):
    open_sides = [s for s in SIDES if s not in connects]

    def fn(x, y):
        iu, iv = texel(x, y)
        dist = {"UL": (iu, iv), "UR": (iv, iu), "DR": (31 - iu, iv), "DL": (31 - iv, iu)}
        best = min((dist[s] for s in open_sides), default=None)
        if best and best[0] <= 7:
            return runner_band(*best)
        for s, t in (("UL", "UR"), ("UR", "DR"), ("DR", "DL"), ("DL", "UL")):
            if s in connects and t in connects:
                k = max(dist[s][0], dist[t][0])
                if k <= 2:
                    return "R2"
                if k <= 7:
                    return runner_band(k, min(dist[s][0], dist[t][0]))
        return runner_field(iu, iv)

    return fn


def rug_color(u, v):
    U, V = RUG_C * 32, RUG_R * 32
    cu, cv = u + 0.5 - U / 2, v + 0.5 - V / 2
    eu, ev = min(u, U - 1 - u), min(v, V - 1 - v)
    if eu <= 3:
        if ev <= 1:
            return None
        return "P1" if (v // 2) % 2 == 0 and eu > 0 else None
    d = min(eu - 4, ev - 1)
    if d < 0:
        return None
    if d <= 1:
        return "R0"
    if d <= 3:
        return "R3"
    if d == 4:
        return "P2"
    if d <= 11:
        along = u if ev - 1 < eu - 4 else v
        k = (along % 12) - 6
        z = abs(k) - (d - 5)
        if abs(z) < 1:
            return "P2"
        return "R3" if z > 0 else "R2"
    if d == 12:
        return "P2"
    if d == 13:
        return "R0"
    au, av = abs(cu), abs(cv)
    m = au / 1.45 + av
    if m < 4:
        return "P2" if m < 2 else "R0"
    if m < 9:
        return "R3"
    if m < 10.5:
        return "P1"
    petal = math.hypot(cu / 1.4, cv)
    ang = math.atan2(cv, cu / 1.4)
    wave = 19 + 3.4 * math.cos(ang * 8)
    if petal < wave:
        if petal > wave - 1.6:
            return "P2"
        return "R1" if int(petal) % 5 == 2 else "R2"
    if petal < wave + 1.6:
        return "R0"
    qu, qv = U / 2 - 18 - au, V / 2 - 15 - av
    q = math.hypot(qu / 1.3, qv)
    if q < 13:
        if q > 11.6:
            return "P1"
        return "R3" if int(q) % 4 == 1 else "R2"
    if (u + v) % 14 < 2 and (u - v) % 14 < 2:
        return "R3"
    return "R1"


def rug(dc, dr):
    def fn(x, y):
        iu, iv = texel(x, y)
        return rug_color(iu + dc * 32, iv + dr * 32) or plank_tone(iu, iv, 1)

    return fn


def catalog():
    stones = [(1, 18, 1, 13, "S2"), (19, 31, 1, 13, "S3"), (1, 10, 14, 31, "S3"), (11, 31, 14, 22, "S2"),
              (11, 21, 23, 31, "S2"), (22, 31, 23, 31, "S2")]
    stones_b = [(1, 12, 1, 18, "S2"), (13, 31, 1, 10, "S2"), (13, 31, 11, 18, "S3"), (1, 20, 19, 31, "S2"), (21, 31, 19, 31, "S2")]
    plain = [
        ("plank_a", plank(1)), ("plank_b", plank(2)), ("plank_c", plank(6)), ("plank_worn", worn(9)),
        ("plank_nailed", nailed(12)), ("plank_split", split(4)), ("plank_patched", patched(3)),
        ("flagstone_a", flagstone(4, stones)), ("flagstone_b", flagstone(21, stones_b)),
    ]
    out = [{"name": n, "fn": f, "connects": [], "group": None, "dc": 0, "dr": 0} for n, f in plain]
    for dr in range(2):
        for dc in range(2):
            out.append({"name": "emblem_c%dr%d" % (dc, dr), "fn": emblem(dc, dr), "connects": [], "group": "emblem", "dc": dc, "dr": dr})
    for dr in range(RUG_R):
        for dc in range(RUG_C):
            out.append({"name": "rug_c%dr%d" % (dc, dr), "fn": rug(dc, dr), "connects": [], "group": "rug", "dc": dc, "dr": dr})
    for mask in range(16):
        con = [s for i, s in enumerate(SIDES) if mask >> i & 1]
        name = "carpet_" + ("_".join(s.lower() for s in con) if con else "none")
        out.append({"name": name, "fn": carpet(con), "connects": con, "group": "carpet", "dc": 0, "dr": 0})
    return out


def build(extra=()):
    cat = catalog() + list(extra)
    rows = -(-len(cat) // COLS)
    sheet = Image.new("RGBA", (TW * COLS, TH * rows), (0, 0, 0, 0))
    px = sheet.load()
    meta = []
    for i, t in enumerate(cat):
        bx, by = i % COLS * TW, i // COLS * TH
        for x, y in pixels():
            px[bx + x, by + y] = PALETTE[t["fn"](x, y)] + (255,)
        meta.append({"id": i, "name": t["name"], "connects": t["connects"], "group": t["group"], "dc": t["dc"], "dr": t["dr"]})
    return sheet, meta
