import math

from iso import h2, line, texel
from logo import MAT, size

SIDES = ("UL", "UR", "DR", "DL")
CREST_C, CREST_R = 6, 3
CORNERS = (("top", "UL", "UR"), ("right", "UR", "DR"), ("bottom", "DR", "DL"), ("left", "DL", "UL"))


def streaks(w, h, seed, count):
    out = {}

    def run(x, y, slope, k, left):
        while -3 < x < w + 3 and -6 < y < h + 6 and left > 0:
            n = len(out) + k * 7
            u, v = x + 3 + h2(n, seed, 1) * 5, y + slope * 5 + (h2(n, seed, 2) - 0.5) * 5
            for q in line(x, y, u, v):
                out.setdefault(q, k)
            if k < count and h2(n, seed, 3) < 0.24:
                run(u, v, slope + (0.9 if h2(n, seed, 4) < 0.5 else -0.9), k + count, 2 + int(h2(n, seed, 5) * 2))
            x, y, left = u, v, left - 1

    for k in range(count):
        run(-2, h * (k + 0.2 + 0.6 * h2(k, seed, 6)) / count, (h2(k, seed, 7) - 0.5) * 1.1, k, 99)
    return out


def ivory(w, h, seed, count=1):
    marks = streaks(w, h, seed, count)

    def fn(x, y):
        k = marks.get((x, y))
        if k is not None:
            return "E1" if k < count and h2(x // 3, y // 2, seed) < 0.5 else "E2"
        if marks.get((x, y - 1), count) < count or marks.get((x, y + 1), count) < count and h2(x // 4, seed) < 0.5:
            return "E2"
        return "E3"

    return fn


def slab(seed, joint, count):
    face = ivory(32, 32, seed, count)

    def fn(x, y):
        iu, iv = texel(x, y)
        return joint if iu == 0 or iv == 0 else face(iu, iv)

    return fn


def terrazzo(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        if iu == 0 or iv == 0:
            return "E2"
        chip = h2((iu + iv % 2) // 2, iv, seed)
        for edge, tone in ((0.045, "E3"), (0.085, "E1"), (0.092, "S4"), (0.104, "P2")):
            if chip < edge:
                return tone
        return "E2"

    return fn


def strip(seed):
    face = ivory(32, 32, seed)

    def fn(x, y):
        iu, iv = texel(x, y)
        if iu in (3, 4, 27, 28):
            return "O1" if iu in (3, 28) else "P2"
        return "E2" if iu in (0, 31) or iv == 0 else face(iu, iv)

    return fn


def felt(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        k = h2(iu // 2, iv, seed)
        return "S3" if k < 0.05 else ("E1" if k > 0.97 else "S4")

    return fn


def trim(d):
    return ("P2", "P2", "A1", "A1", "E3", "E3", "A1", "A1")[d] if d < 8 else None


def field(iu, iv):
    return "A1" if (iu + abs(iv % 8 - 4)) % 4 == 0 else "A2"


def royal(connects, turn=None):
    sides = [(s,) for s in SIDES if s not in connects] + ([turn] if turn else [])

    def fn(x, y):
        iu, iv = texel(x, y)
        away = {"UL": iu, "UR": iv, "DR": 31 - iu, "DL": 31 - iv}
        near = [max(away[s] for s in pair) for pair in sides]
        return (trim(min(near)) if near else None) or field(iu, iv)

    return fn


def petals(X, Y, count, big, small, waist):
    r, ang = math.hypot(X, Y), math.atan2(Y, X)
    step = math.pi / count
    k = round(ang / step)
    da = ang - k * step
    tip = big if k % 2 == 0 else small
    return (1 - r * math.cos(da) / tip) * waist - abs(r * math.sin(da)), k % 2, r * math.sin(da)


def crest_color(u, v):
    w, h = size(MAT)
    mark = MAT.get((u - CREST_C * 16 + w // 2, v - CREST_R * 16 + h // 2))
    if mark:
        return mark
    x, y = abs(u + 0.5 - CREST_C * 16), abs(v + 0.5 - CREST_R * 16)
    away = math.hypot(max(0, x - 72), max(0, y - 18))
    for reach, tone in ((20, "E3"), (21.5, "P2"), (23.5, "A1")):
        if away < reach:
            return tone
    return field(u % 32, v % 32)


def crest(dc, dr):
    def fn(x, y):
        iu, iv = texel(x, y)
        return crest_color(iu + dc * 32, iv + dr * 32)

    return fn


def catalog():
    plain = [("marble_white_" + n, slab(s, "E2", int(n not in "cf"))) for n, s in zip("abcdef", (3, 11, 24, 8, 17, 29))]
    plain += [("marble_white_" + n, terrazzo(s)) for n, s in zip("ghi", (35, 41, 52))]
    plain.insert(6, ("strip_brass", strip(7)))
    out = [{"name": n, "fn": f, "connects": [], "group": None, "dc": 0, "dr": 0} for n, f in plain]
    for dr in range(CREST_R):
        for dc in range(CREST_C):
            out.append({"name": "crest_c%dr%d" % (dc, dr), "fn": crest(dc, dr), "connects": [], "group": "crest", "dc": dc, "dr": dr})
    for mask in range(16):
        con = [s for i, s in enumerate(SIDES) if mask >> i & 1]
        name = "royal_" + ("_".join(s.lower() for s in con) if con else "none")
        out.append({"name": name, "fn": royal(con), "connects": con, "group": "royal", "dc": 0, "dr": 0})
    for name, *turn in CORNERS:
        out.append({"name": "royal_turn_" + name, "fn": royal(SIDES, tuple(turn)), "connects": list(SIDES), "group": "royal_turn", "dc": 0, "dr": 0})
    out += [{"name": "felt_" + n, "fn": felt(k), "connects": [], "group": None, "dc": 0, "dr": 0} for n, k in zip("abc", (61, 67, 73))]
    return out
