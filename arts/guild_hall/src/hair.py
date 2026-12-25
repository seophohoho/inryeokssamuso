import math

from PIL import Image

from character import DIRECTIONS, FOOT, FRAMES, H, HEAD, LIGHT, MALE, SOFT, TILT, W, WALKS, bounce, cast, cells, facing, pose
from palette import PALETTE

CENTER, SKULL = HEAD
TONES = ("W0", "W2", "W3", "W4", "W5")
STEPS = (-0.2, 0.36, 0.76, 0.95)


def on_head(az, el, rise=0.0):
    a, e = math.radians(az), math.radians(el)
    d = (math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e))
    return tuple(c + (r + rise) * q for c, r, q in zip(CENTER, SKULL, d))


def between(table, at):
    if at <= table[0][0]:
        return table[0][1]
    for (a, p), (b, q) in zip(table, table[1:]):
        if at <= b:
            return p + (q - p) * (at - a) / (b - a)
    return table[-1][1]


def fall(style, az, path, **more):
    a = math.radians(az)
    style.strand([(CENTER[0] + reach * math.sin(a), CENTER[1] + reach * math.cos(a), z, r) for z, reach, r in path], **more)


class Style:
    def __init__(self, name, grain="whorl", depth=0.2, turns=13, crease=0.3, cut=1, sharp=False):
        self.name = name
        self.grain, self.depth, self.turns, self.crease, self.cut, self.sharp = grain, depth, turns, crease, cut, sharp
        self.solids = []
        self.shed = set()
        self.count = 0

    def shell(self, grow, line, shift=(0, 0, 0), part="root", bias=0.0):
        center = tuple(c + s for c, s in zip(CENTER, shift))
        radii = tuple(r + g for r, g in zip(SKULL, grow))
        self.solids.append((center, radii, part, line, bias, 0))

    def strand(self, path, n=12, bias=0.0, sway=0.0, root=0.0, hat=True):
        self.count += 1
        name = "lock%d" % self.count
        if not hat:
            self.shed.add(name)
        for i in range(n + 1):
            t = i / n * (len(path) - 1)
            k = min(int(t), len(path) - 2)
            x, y, z, r = (p + (q - p) * (t - k) for p, q in zip(path[k], path[k + 1]))
            self.solids.append(((x, y, z), (r, r, r), "root" if i / n < root else name, None, bias, sway * i / n))

    def lock(self, path, n=12, root=0.4, **more):
        dense = []
        for (p, q) in zip(path, path[1:]):
            dense += [tuple(a + (b - a) * k / 4 for a, b in zip(p, q)) for k in range(4)]
        self.strand([on_head(az, el, rise) + (r,) for az, el, rise, r in dense + [path[-1]]], max(n, len(dense)), root=root, **more)

    def comb(self, path, n=14, root=0.0, **more):
        dense = []
        for (p, q) in zip(path, path[1:]):
            dense += [tuple(a + (b - a) * k / 4 for a, b in zip(p, q)) for k in range(4)]
        spots = []
        for x, turn, rise, r in dense + [path[-1]]:
            wide, a = math.sqrt(max(0, 1 - (x / SKULL[0]) ** 2)), math.radians(turn)
            spots.append((CENTER[0] + x * (1 + rise / SKULL[0]), CENTER[1] + (SKULL[1] + rise) * wide * math.cos(a), CENTER[2] + (SKULL[2] + rise) * wide * math.sin(a), r))
        self.strand(spots, max(n, len(dense)), root=root, **more)

    def knot(self, center, r, bias=0.0, sway=0.0):
        self.count += 1
        self.solids.append((center, (r, r, r), "lock%d" % self.count, None, bias, sway))

    def cinch(self, y, z, reach, back, bias):
        long = math.hypot(y, z - CENTER[2])
        out, up = y / long, (z - CENTER[2]) / long
        ring = [k * math.pi / 6 for k in range(13)]
        self.strand([(reach * math.cos(a), y - back * out - reach * math.sin(a) * up, z - back * up + reach * math.sin(a) * out, 0.7) for a in ring], n=36, bias=bias)

    def ball(self, az, el, rise, r, bias=0.0):
        self.knot(on_head(az, el, rise), r, bias)


def grown(line, spot):
    u = [(p - c) / r for p, c, r in zip(spot, CENTER, SKULL)]
    az = math.degrees(math.atan2(u[0], u[1]))
    el = math.degrees(math.atan2(u[2], math.hypot(u[0], u[1])))
    return el >= between(line, abs(az) if line[0][0] == 0 else az)


def streak(style, spot):
    x, y, z = ((p - c) / r for p, c, r in zip(spot, CENTER, SKULL))
    if style.grain == "comb":
        turn = x * 2.6 + 0.25 * math.sin(3 * math.atan2(z, y))
    else:
        turn = math.atan2(x, y) + 0.12 * math.sin(4 * z)
    return style.depth * math.cos(turn * style.turns) * (1 if style.grain == "comb" else min(1, math.hypot(x, y) / 0.8) ** 2)


def trace(style, right, ahead, drop, swing, bob):
    depth, normal, owner, bias = {}, {}, {}, {}
    for (cx, cy, cz), (rx, ry, rz), part, line, lean, loose in style.solids:
        cx, cz = cx + swing * loose, cz + (bob * min(1, loose) if loose else 0)
        gx, gy = cx * right[0] + cy * ahead[0], cx * right[1] + cy * ahead[1]
        reach = max(rx, ry)
        mid, tall = FOOT[1] + gy * TILT - cz + drop, rz + reach * TILT
        for y in range(math.floor(mid - tall), math.ceil(mid + tall)):
            for x in range(math.floor(FOOT[0] + gx - reach), math.ceil(FOOT[0] + gx + reach)):
                u, v = x + 0.5 - FOOT[0] - gx, y + 0.5 - mid
                o = (u * right[0] / rx, u * ahead[0] / ry, -v / rz)
                d = (right[1] / rx, ahead[1] / ry, TILT / rz)
                a, b, c = sum(q * q for q in d), sum(p * q for p, q in zip(o, d)), sum(p * p for p in o) - 1
                root = b * b - a * c
                if root < 0:
                    continue
                t = (-b + math.sqrt(root)) / a
                if t + gy <= depth.get((x, y), -1e9):
                    continue
                n = [p + t * q for p, q in zip(o, d)]
                spot = (cx + n[0] * rx, cy + n[1] * ry, cz + n[2] * rz)
                if line and not grown(line, spot):
                    continue
                n = [p / r for p, r in zip(n, (rx, ry, rz))]
                world = (n[0] * right[0] + n[1] * ahead[0], n[0] * right[1] + n[1] * ahead[1], n[2])
                size = math.sqrt(sum(p * p for p in world))
                depth[x, y], owner[x, y], bias[x, y] = t + gy, part, lean + streak(style, spot)
                normal[x, y] = tuple(p / size for p in world)
    return depth, normal, owner, bias


def around(x, y):
    return (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)


def runs(row):
    out = []
    for x in sorted(row):
        if out and out[-1][-1] == x - 1:
            out[-1].append(x)
        else:
            out.append([x])
    return out


def joined(seen, start):
    todo, patch = [start], set()
    while todo:
        q = todo.pop()
        if q in seen and q not in patch:
            patch.add(q)
            todo += around(*q)
    return patch


def specks(filled, least=3):
    left, found = {(x, y) for x in range(W) for y in range(H)} - filled, set()
    while left:
        patch = joined(left, min(left))
        left -= patch
        if len(patch) < least:
            found |= patch
    return found


def trim(seen, sharp):
    seen -= {(x, y) for x, y in seen if (x, y - 1) not in seen and (x, y + 1) not in seen and not ((x - 1, y) in seen and (x + 1, y) in seen)}
    for _ in range(0 if sharp else 2):
        top = min(y for _, y in seen)
        row = [x for x, y in seen if y == top]
        if max(len(run) for run in runs(row)) < 5:
            seen -= {(x, top) for x in row}
    left = set(seen)
    while left:
        patch = joined(seen, min(left))
        left -= patch
        if len(patch) < 5:
            seen -= patch


def tidy(level, least=3):
    level, left = dict(level), set(level)
    while left:
        todo, patch = [min(left)], set()
        while todo:
            q = todo.pop()
            if q in left and q not in patch:
                patch.add(q)
                todo += [p for p in around(*q) if level.get(p) == level[q]]
        left -= patch
        rim = [level[p] for q in sorted(patch) for p in around(*q) if p in level and p not in patch]
        if len(patch) < least and rim:
            best = max(sorted(set(rim)), key=rim.count)
            for q in patch:
                level[q] = best
    return level


def paint(style, body, right, ahead, drop, swing, bob):
    skin, owned = body
    depth, normal, owner, bias = trace(style, right, ahead, drop, swing, bob)
    seen = {q for q, d in depth.items() if d > skin.get(q, -1e9) - 0.25}
    trim(seen, style.sharp)
    level = {}
    for x, y in seen:
        total = [0, 0, 0]
        for dx, dy, weight in SOFT:
            q = (x + dx, y + dy)
            if q in seen and (owner[q] == owner[x, y] or weight > 0.8) and abs(depth[q] - depth[x, y]) < 3:
                total = [a + b * weight for a, b in zip(total, normal[q])]
        size = math.sqrt(sum(p * p for p in total))
        light = sum(p * q for p, q in zip(total, LIGHT)) / size + bias[x, y]
        level[x, y] = sum(light > step for step in STEPS)
    flat = tidy(level)
    level = dict(flat)
    for x, y in seen:
        for q in around(x, y):
            if style.cut < 2 and "root" in (owner.get(q), owner[x, y]):
                continue
            if q in seen and owner[q] != owner[x, y] and depth[q] - depth[x, y] > style.crease:
                level[x, y] = max(0, flat[x, y] - style.cut)
                break
    level = tidy(level)
    for x, y in seen:
        if (x, y + 1) not in seen and (x, y + 1) in skin:
            level[x, y] = max(0, min(level[x, y], flat[x, y] - 1))
    return seen, level, set(skin)


def draw(style, body, direction, frame, drop):
    right, ahead = facing(direction)
    swing = math.cos(WALKS.index(frame) * math.pi / 2) * 0.8 if frame in WALKS else 0
    seen, level, skin = paint(style, body, right, ahead, drop, swing, bounce(frame))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for x, y in seen:
        for q in around(x, y):
            if q not in seen and q not in skin:
                px[q] = PALETTE["OUT"] + (255,)
    body = skin | {p for q in skin for p in around(*q)}
    for q in specks(body | seen | {p for q in seen for p in around(*q)}) - specks(body):
        px[q] = PALETTE["OUT"] + (255,)
    for q in seen:
        px[q] = PALETTE[TONES[level[q]]] + (255,)
    return img


def bodies(figure=MALE):
    out = {}
    for _, _, d, f in cells():
        parts, drop = pose(f, figure)
        depth, _, owner = cast(parts, *facing(d))
        out[d, f] = (depth, owner), drop
    return out


def sheet(style, known):
    out = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for i, j, d, f in cells():
        body, drop = known[d, f]
        out.paste(draw(style, body, d, f, drop), (i * W, j * H))
    return out


NATURAL = [(0, 34), (35, 31), (54, 20), (62, 14), (68, -16), (84, -18), (90, 2), (104, 4), (112, -22), (140, -38), (180, -42)]
HIGH = [(0, 58), (16, 56), (32, 48), (50, 34)] + NATURAL[3:]


def crop():
    s = Style("male_crop", depth=0.1, turns=9)
    s.shell((0.35, 0.35, 0.3), NATURAL, part="side", bias=-0.45)
    s.shell((0.75, 1.0, 1.5), [(0, 38), (36, 36), (50, 30), (62, 22), (80, 26), (110, 28), (180, 14)], shift=(0, 0, 0.1))
    return s


def dandy():
    s = Style("male_dandy")
    s.shell((0.9, 1.0, 1.1), NATURAL)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 60, 0.2, 2.6), (az, 24, 0.4, 2.7), (az, -20 if abs(az) > 120 else -4, 0.0, 1.5)])
    for a0, a1, el in ((54, 74, -10), (30, 46, 10), (6, 20, 14), (-18, -6, 17), (-42, -32, 14), (-70, -72, -10)):
        s.lock([(a0 * 0.6, 72, 0.2, 2.4), (a0, 42, 0.7, 2.6), (a1 - 4, el + 14, 0.7, 2.0), (a1 + 5, el, 0.5, 0.5)])
    return s


def parted():
    s = Style("male_parted")
    s.shell((0.8, 0.9, 0.9), HIGH)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 60, 0.2, 2.6), (az, 24, 0.5, 2.7), (az, -20 if abs(az) > 120 else -4, 0.0, 1.5)])
    for side, spread in ((1, (34, 54, 76)), (-1, (34, 56, 78))):
        for k, az in enumerate(spread):
            s.lock([(16 + side * 10, 76 - k * 4, 0.9, 2.1), (16 + side * az * 0.6, 56 - k * 6, 1.9, 2.4), (side * az, 30 - k * 7, 1.2, 2.0), (side * (az + 12), 8 - k * 9, 1.0, 0.6)], root=0.2)
    return s


def spiky():
    s = Style("male_spiky", depth=0.1, sharp=True)
    s.shell((0.6, 0.6, 0.6), NATURAL)
    top = ((20, 70, 82, 6.6), (-150, 62, 74, 6.6))
    ring = tuple((az, 36, 46, 6.0) for az in (-68, -22, 24, 70, 116, 162, -152, -108))
    low = tuple((az, 8, 2, 3.6) for az in (96, 140, 180, -140, -96)) + tuple((az, -16, -30, 2.6) for az in (122, 160, -160, -122))
    for az, el, up, long in low + ring + top:
        s.lock([(az, el, -1.8, 3.3), (az + 3, (el * 2 + up) / 3, 0.8, 2.5), (az + 10, up, long, 0.3)], root=0.15)
    for a0, a1, el in ((52, 70, 0), (22, 36, 17), (-12, -2, 20), (-44, -42, 15), (-66, -74, -4)):
        s.lock([(a0, 54, 0.2, 2.5), (a0, 36, 1.2, 2.1), (a1, el, 1.4, 0.4)], root=0.15)
    return s


def curly():
    s = Style("male_curly", depth=0.0, crease=0.12, cut=2)
    s.shell((0.8, 0.8, 0.8), NATURAL)
    for el, n, turn in ((84, 1, 180), (56, 6, 0), (30, 10, 18), (4, 10, 0), (-22, 10, 18)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            low = between([(0, 24), (42, 24), (56, 16), (72, 0), (84, -8), (100, 0), (116, -26), (180, -30)], abs(az))
            if el >= low:
                s.ball(az, el + (k % 2) * 6 - 3, 1.0 + k % 2 * 0.5, 2.7 + k % 3 * 0.2)
    return s


def slick():
    s = Style("male_slick", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.3, 0.35, 0.3), HIGH, part="side", bias=-0.5)
    for x, start, lift in ((-5.2, 46, 0.1), (5.2, 46, 0.0), (-2.9, 60, 1.0), (2.9, 60, 0.8), (0, 64, 1.3)):
        s.comb([(x * 0.94, start, -0.5, 1.5), (x, start + 22, lift + 0.8, 2.5), (x, 112, lift, 2.7), (x, 150, 0.1, 2.5), (x * 0.8, 186, -0.2, 2.0), (x * 0.6, 214, 0, 1.0)], n=20)
    return s


def wolf():
    s = Style("male_wolf")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 62, 0.5, 2.8), (az, 26, 0.9, 2.8), (az, -8, 1.5, 0.9)])
    for x, y, out, tip in ((0, -5.4, 0, 24.2), (3.2, -4.8, 1.2, 24.8), (-3.2, -4.8, -1.2, 24.8), (5.6, -2.6, 3.0, 26.6), (-5.6, -2.6, -3.0, 26.6)):
        s.strand([(x, y, 33, 2.2), (x, y, 29, 1.8), (x + out, y - 2.0, tip, 0.4)], sway=0.5)
    for a0, a1, el in ((62, 78, -22), (36, 52, 8), (10, 26, 13), (-16, -6, 16), (-42, -38, 10), (-68, -76, -22)):
        s.lock([(a0 * 0.6, 72, 0.3, 2.4), (a0, 44, 1.2, 2.6), (a1 - 3, el + 14, 1.0, 1.7), (a1 + 3, el, 1.5, 0.4)])
    return s


def tail():
    s = Style("male_tail", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.5, 0.5, 0.5), HIGH, part="side", bias=-0.1)
    for x, start in ((-5.4, 44), (5.4, 44), (-3.0, 58), (3.0, 58), (0, 62)):
        s.comb([(x, start, -0.9, 1.6), (x, start + 28, 0.3, 2.2), (x * 0.9, 118, 0.3, 2.3), (x * 0.5, 152, 0.2, 2.2), (x * 0.1, 170, 0.2, 1.8)], n=18)
    s.strand([(0, -8.0, 38.4, 1.4), (0, -9.4, 38.8, 1.3)], n=2, bias=-1.2)
    s.strand([(0, -10.2, 38.8, 1.9), (0, -11.6, 35.8, 2.4), (0, -11.0, 31.8, 2.1), (0, -9.6, 27.2, 0.7)], sway=1.0)
    s.lock([(-18, 60, 0.4, 1.4), (-46, 38, 1.2, 1.5), (-60, 12, 0.9, 1.3), (-58, -32, 0.9, 0.8)], root=0)
    return s


def long():
    s = Style("male_long")
    s.shell((0.8, 0.9, 0.9), HIGH)
    for x, y, tip in ((0, -5.2, 18.6), (3.3, -4.8, 19.4), (-3.3, -4.8, 19.4), (6.0, -2.8, 21.2), (-6.0, -2.8, 21.2)):
        s.strand([(x * 0.8, y * 0.9, 40, 3.0), (x * 1.05, y - 0.6, 33, 2.4), (x * 1.05, y - 0.8, 26, 2.0), (x * 1.0, y - 1.4, tip, 0.6)], n=16, sway=0.8, root=0.3)
    for side in (1, -1):
        for k, az in enumerate((48, 72, 96)):
            s.lock([(side * 8, 76 - k * 6, 0.8, 2.2), (side * az * 0.6, 56 - k * 6, 1.4, 2.4), (side * (az + 10), 24 - k * 4, 1.0, 2.0), (side * (az + 34), -10 - k * 6, 0.6, 1.5), (side * (az + 40), -34, 0.4, 0.6)], n=16, root=0.15)
    return s


def mohawk():
    s = Style("male_mohawk", grain="comb", turns=4.5, depth=0.1, sharp=True)
    for x in (-1.3, 1.3):
        s.comb([(x, 40, -0.8, 1.5), (x, 60, 0.8, 1.9), (x, 120, 1.2, 2.0), (x, 180, 0.6, 1.9), (x, 216, 0, 1.2)], n=24)
    for turn, long in ((52, 5.0), (80, 6.8), (108, 7.0), (136, 6.2), (164, 5.0), (192, 3.6)):
        s.comb([(0, turn - 4, -0.5, 2.7), (0, turn + 2, long * 0.45, 2.1), (0, turn + 14, long, 0.4)], n=10)
    return s


def buzz():
    s = Style("male_buzz", depth=0.0)
    s.shell((0.3, 0.3, 0.25), [(0, 40), (38, 39), (48, 24), (64, 18), (72, -6), (84, -10), (90, 6), (106, 8), (114, -16), (140, -30), (180, -34)], bias=-0.4)
    return s


def bowl():
    s = Style("male_bowl", depth=0.24, turns=15)
    s.shell((0.3, 0.3, 0.3), NATURAL, part="side", bias=-0.7)
    s.shell((1.5, 1.6, 1.3), [(0, 12), (60, 10), (90, 2), (180, -6)])
    return s


def afro():
    s = Style("male_afro", depth=0.0, crease=0.5)
    s.shell((0.8, 0.8, 0.8), NATURAL)
    for el, n, turn in ((86, 1, 180), (58, 7, 0), (32, 12, 15), (8, 13, 0), (-14, 13, 14)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 42), (40, 40), (54, 30), (78, 24), (86, 4), (100, -14), (180, -16)], abs(az)):
                s.ball(az, el, 2.4, 3.4 if abs(az) > 80 or el > 50 else 2.9)
    return s


def pompadour():
    s = Style("male_pompadour", grain="comb", turns=4.5, depth=0.22)
    s.shell((0.3, 0.35, 0.3), HIGH, part="side", bias=-0.5)
    for x, up in ((-4.4, 0.8), (4.4, 0.6), (-2.5, 2.9), (2.5, 2.6), (0, 3.9)):
        s.comb([(x * 0.9, 50, -0.6, 1.8), (x, 54, up, 2.7), (x, 78, up, 3.0), (x, 112, up * 0.35, 2.8), (x, 150, 0.2, 2.5), (x * 0.8, 186, -0.2, 2.0), (x * 0.6, 212, 0, 1.0)], n=24)
    return s


def topknot():
    s = Style("male_topknot", grain="comb", turns=4.5, depth=0.22, sharp=True)
    s.shell((0.2, 0.2, 0.2), HIGH, part="side", bias=-0.55)
    for x, start in ((-4.4, 50), (4.4, 50), (-2.2, 58), (2.2, 58), (0, 60)):
        s.comb([(x, start, -0.8, 1.6), (x, start + 24, 0.4, 2.1), (x * 0.6, 96, 0.5, 2.0), (x * 0.1, 108, 0.4, 1.7)], n=18)
        s.comb([(x, 186, -0.8, 1.6), (x * 0.9, 154, 0.3, 2.1), (x * 0.2, 114, 0.4, 1.8)], n=14)
    s.strand([(0, -2.6, 44.2, 1.5), (0, -2.8, 45.4, 1.4)], n=2, bias=-1.2)
    s.knot((0, -3.0, 47.7), 2.5)
    return s


def dreads():
    s = Style("male_dreads", depth=0.0, crease=0.1, cut=2)
    s.shell((0.6, 0.6, 0.6), HIGH, bias=-0.6)
    for k, az in enumerate((180, 150, -150, 120, -120, 92, -92, 66, -66)):
        a, tip = math.radians(az), (22.6, 24.4, 21.8)[k % 3] + (2.4 if abs(az) < 100 else 0)
        spots = [on_head(az, 70, 0.6), on_head(az, 44, 1.3), on_head(az, 18, 1.5)]
        spots += [(CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), z) for z, q in ((33, 8.0), (28, 8.2), (tip, 8.6))]
        s.strand([q + (r,) for q, r in zip(spots, (1.4, 1.8, 1.8, 1.7, 1.6, 1.4))], n=22, sway=0.7)
        s.knot((CENTER[0] + 8.5 * math.sin(a), CENTER[1] + 8.5 * math.cos(a), tip + 2.6 + k % 2 * 2.4), 2.1, bias=0.3, sway=0.5)
    for x, start in ((-4.6, 50), (4.6, 50), (-1.6, 58), (1.6, 58)):
        s.comb([(x, start, -0.2, 1.6), (x, start + 24, 1.4, 1.9), (x, 124, 1.4, 1.9), (x, 160, 1.2, 1.7)], n=16)
    return s


def undercut():
    s = Style("male_undercut", sharp=True)
    s.shell((0.25, 0.25, 0.25), NATURAL, part="side", bias=-0.6)
    s.shell((0.5, 0.8, 1.0), [(0, 44), (50, 40), (70, 34), (180, 30)])
    for a0, a1, el, up in ((-30, 88, 22, 2.2), (-34, 62, 12, 1.9), (-38, 34, 14, 1.5)):
        s.lock([(-60, 54, 0.0, 1.9), (a0, 62, 1.2, 2.6), ((a0 + a1) / 2, 54, up, 2.8), (a1 - 8, el + 20, up, 2.2), (a1, el, up - 0.3, 0.5)], n=18, root=0.2)
    for az, el in ((120, 26), (160, 30), (-160, 34), (-120, 40)):
        s.lock([(-70, 62, 0.2, 2.2), (az * 0.9, 74, 1.2, 2.6), (az, 52, 1.1, 2.3), (az + 8, el, 0.7, 0.8)], root=0.3)
    return s


def mane():
    s = Style("male_mane", grain="comb", turns=4.5, depth=0.16, sharp=True)
    s.shell((0.7, 0.8, 0.8), HIGH)
    for x, start, long in ((-5.0, 48, 3.4), (5.0, 48, 3.4), (-2.6, 58, 4.4), (2.6, 58, 4.4), (0, 62, 5.0)):
        s.comb([(x, start, -0.8, 1.7), (x * 1.1, start + 26, 1.4, 2.6), (x * 1.2, 118, 2.0, 2.6), (x * 1.3, 146, long + 1.6, 0.5)], n=18)
    for az, el, down, long in ((70, 34, 6, 3.0), (96, 22, -10, 4.4), (124, 14, -20, 5.2), (152, 10, -26, 5.8), (180, 8, -30, 6.0)):
        for side in (1, -1) if az < 180 else (1,):
            s.lock([(side * (az - 24), el + 18, 0.4, 2.4), (side * az, el, 1.6, 2.7), (side * (az + 10), down, long, 0.5)], root=0.2)
            if az > 90:
                s.lock([(side * (az - 10), el - 16, 0.2, 2.3), (side * az, el - 34, 1.4, 2.0), (side * (az + 6), down - 30, long - 1, 0.4)], root=0.2)
    return s


def monk():
    s = Style("male_monk", depth=0.1)
    for k in range(24):
        az = k * 15 - 180
        low = between([(0, 22), (45, 18), (60, 4), (84, -6), (96, 4), (112, -20), (180, -34)], abs(az))
        s.lock([(az, 38, -0.9, 1.7), (az, max(low + 6, 22), 0.1, 2.0), (az, low, -0.1, 1.2)], root=1.1)
    return s


def braid():
    s = Style("male_braid", depth=0.05, crease=0.2)
    s.shell((0.2, 0.2, 0.2), HIGH, part="side", bias=-0.55)
    for k in range(7):
        turn, r = 58 + k * 20, 2.7 - k * 0.06
        a = math.radians(turn)
        y, z = CENTER[1] + (SKULL[1] + 0.2) * math.cos(a), CENTER[2] + (SKULL[2] + 0.2) * math.sin(a)
        s.knot((0.9 if k % 2 else -0.9, y, z), r, bias=0.1)
    for k in range(5):
        s.knot((0.5 if k % 2 else -0.5, -8.6 - 0.2 * k, 32.4 - k * 2.9), 2.3 - k * 0.14, bias=0.1, sway=0.2 + k * 0.15)
        s.knot((0, -8.6 - 0.2 * k, 31.0 - k * 2.9), 1.5, bias=-0.8, sway=0.2 + k * 0.15)
    s.strand([(0, -9.4, 17.8, 1.4), (0, -9.4, 15.6, 0.6)], n=3, sway=0.9)
    return s


def guile():
    s = Style("male_guile", grain="comb", depth=0.16, turns=4, sharp=True)
    s.shell((0.3, 0.3, 0.4), HIGH, part="side", bias=-0.5)
    for x, start in ((-5, 40), (-3, 54), (-1, 60), (1, 60), (3, 50), (5, 38)):
        s.comb([(x, start, -0.6, 1.7), (x - 0.8, 78, 0.7, 2.4), (x, 126, 0.6, 2.5), (x * 0.8, 184, 0.0, 1.6)], n=18)
    for k in range(3):
        s.lock([(-26, 62 + k * 6, 0.4, 1.6), (6, 56 + k * 6, 2.1, 2.6), (36 + k * 17, 38, 2.1, 2.5),
                (38 + k * 19, 27, 1.6, 1.7), (12 + k * 25, 20 - k * 8, 1.2, 0.6)], n=18, root=0.1)
    return s


def leaf():
    s = Style("male_leaf", depth=0.22, sharp=True)
    s.shell((0.9, 0.9, 1.0), HIGH)
    for az in (180, 146, -146, 114, -114):
        s.lock([(az, 64, 0.3, 2.8), (az, 20, 1.0, 2.9), (az, -16, 0.6, 2.4), (az, -50, 1.5, 0.9)])
    for side in (-1, 1):
        for k in range(3):
            s.lock([(side * 8, 72 + k * 5, 0.4, 2.1), (side * (22 + k * 17), 48, 1.8, 2.7),
                    (side * (42 + k * 20), 24 - k * 5, 1.4, 2.4), (side * (66 + k * 18), -8 - k * 9, 2.2, 1.8),
                    (side * (100 + k * 18), 4 - k * 14, 5.6, 0.5)], n=20, root=0.15)
    return s


def hightop():
    s = Style("male_hightop", depth=0.0, crease=0.12, cut=2)
    s.shell((0.25, 0.25, 0.3), NATURAL, bias=-0.55)
    for k, (z, radius) in enumerate(((41, 5.7), (43.6, 6.2), (46.2, 5.8), (47.0, 3.0))):
        count = 12 if k < 3 else 6
        for i in range(count):
            a = math.tau * (i + 0.5 * (k % 2)) / count
            s.knot((radius * math.sin(a), radius * math.cos(a), z + i % 2 * 0.5), 2.1 + i % 3 * 0.12)
    s.knot((0, 0, 47), 2.4)
    return s


def spiketail():
    s = Style("male_spiketail", sharp=True, depth=0.15)
    s.shell((0.6, 0.6, 0.6), HIGH)
    for side in (-1, 1):
        for k in range(3):
            s.lock([(side * (24 + 24 * k), 60 - k * 20, 0.2, 1.9), (side * (72 + k * 26), 55 - k * 24, 0.7, 2.3),
                    (side * 156, 54 - k * 8, 0.6, 2.2)], n=16, root=0.15)
        s.lock([(side * 6, 74, 0.6, 2.2), (side * 26, 48, 1.4, 2.4), (side * 46, 18, 1.4, 1.9),
                (side * 54, -20, 2.0, 0.5)], n=16, root=0.15)
    s.knot((0, -6.4, 43.6), 2.2, bias=-1.1)
    for x, y, z in ((-1, -9, 50), (5, -10, 49), (-6, -11, 48), (9, -10, 43), (-9, -10, 42), (0, -15, 42)):
        s.strand([(0, -7.2, 44.0, 1.6), (x * 0.45, -9.0, 44.0 + (z - 44.0) * 0.55, 1.9), (x, y, z, 0.6)], sway=0.6)
    return s


def comma():
    s = Style("male_comma")
    s.shell((0.9, 1.0, 1.1), HIGH)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 60, 0.2, 2.6), (az, 24, 0.4, 2.7), (az, -20 if abs(az) > 120 else -4, 0.0, 1.5)])
    for a1, el, lift in ((66, -4, 1.4), (50, 8, 2.1)):
        s.lock([(-26, 68, 0.4, 2.2), (-2, 62, lift, 2.5), (a1 - 14, el + 36, lift + 0.3, 2.4), (a1 + 2, el + 13, lift, 1.8), (a1 - 12, el, 0.8, 0.6)], n=18, root=0.2)
    for a0, a1, el in ((-50, -62, 8), (-62, -74, -8)):
        s.lock([(a0 * 0.7, 68, 0.2, 2.3), (a0, 44, 0.8, 2.4), (a1, el, 0.5, 0.6)], root=0.25)
    return s


def curtain():
    s = Style("male_curtain")
    s.shell((0.9, 1.0, 1.0), HIGH)
    for az in (180, 140, -140, 104, -104):
        s.lock([(az, 62, 0.3, 2.7), (az, 24, 0.7, 2.8), (az, -26 if abs(az) > 120 else -6, 0.3, 1.6)])
    for side in (1, -1):
        for k, az in enumerate((30, 50, 68)):
            s.lock([(side * 5, 78 - k * 5, 0.7, 2.1), (side * az * 0.6, 60 - k * 6, 1.6, 2.4), (side * (az + 6), 32 - k * 6, 1.5, 2.2),
                    (side * (az + 10), 6 - k * 8, 1.2, 1.6), (side * (az + 4), -8 - k * 8, 0.6, 0.6)], n=16, root=0.15)
    return s


def antenna():
    s = Style("male_antenna", sharp=True)
    s.shell((0.9, 1.0, 1.0), NATURAL)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 60, 0.2, 2.6), (az, 24, 0.5, 2.7), (az, -16 if abs(az) > 120 else -2, 0.0, 1.5)])
    for a0, a1, el in ((56, 72, -8), (34, 44, 14), (12, 18, 20), (-12, -14, 21), (-34, -40, 16), (-56, -72, -8)):
        s.lock([(a0 * 0.6, 72, 0.2, 2.4), (a0, 44, 0.8, 2.6), (a1, el + 12, 0.7, 2.0), (a1, el, 0.4, 0.6)])
    s.strand([(0.2, 0.6, 43.2, 1.5), (-0.4, 0.2, 46.4, 1.2), (0.8, 1.4, 49.2, 1.0), (2.6, 3.2, 49.6, 0.5)], n=14, sway=0.8, hat=False)
    return s


def ivy():
    s = Style("male_ivy", depth=0.12, turns=9, sharp=True)
    s.shell((0.35, 0.35, 0.3), NATURAL, part="side", bias=-0.45)
    s.shell((0.8, 1.0, 1.3), [(0, 50), (30, 46), (50, 34), (62, 24), (80, 26), (110, 28), (180, 14)], shift=(0, 0, 0.1))
    for k, az in enumerate((-40, -20, 0, 20, 40)):
        s.lock([(az, 48, -0.4, 2.4), (az + 6, 58, 2.0, 2.2), (az + 18, 70 + k % 2 * 4, 4.6 + k % 2 * 0.8, 0.5)], n=12, root=0.15, hat=False)
    return s


def fauxhawk():
    s = Style("male_fauxhawk", grain="comb", turns=4.5, depth=0.12, sharp=True)
    s.shell((0.4, 0.4, 0.4), NATURAL, part="side", bias=-0.4)
    for x in (-3.0, 0, 3.0):
        s.comb([(x, 38, -0.6, 1.8), (x, 60, 1.0, 2.4), (x, 120, 1.4, 2.5), (x, 176, 0.6, 2.2), (x, 208, 0, 1.2)], n=24)
    for turn, long in ((46, 4.2), (70, 5.2), (96, 5.0), (122, 4.2), (148, 3.2), (174, 2.4)):
        s.comb([(0, turn - 4, -0.5, 3.0), (0, turn + 2, long * 0.45, 2.3), (0, turn + 12, long, 0.4)], n=10)
    return s


def manbun():
    s = Style("male_manbun", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.5, 0.5, 0.5), HIGH, part="side", bias=-0.1)
    for x, start in ((-5.4, 44), (5.4, 44), (-3.0, 58), (3.0, 58), (0, 62)):
        s.comb([(x, start, -0.9, 1.6), (x, start + 28, 0.3, 2.2), (x * 0.9, 112, 0.3, 2.3), (x * 0.4, 140, 0.2, 2.2)], n=18)
        s.comb([(x, 206, -0.6, 1.5), (x * 0.9, 182, 0.3, 2.0), (x * 0.4, 158, 0.3, 2.0)], n=12)
    s.strand([(0, -6.0, 40.6, 2.0), (0, -5.0, 46.4, 2.0)], n=3, bias=-0.3)
    s.cinch(-6.6, 47.4, 3.5, 1.6, -0.7)
    s.knot((0, -6.6, 47.4), 3.4, 0.1)
    s.knot((1.5, -6.0, 47.0), 2.5, 0.1)
    s.knot((-1.5, -7.2, 46.8), 2.5, 0.1)
    return s


def cornrows():
    s = Style("male_cornrows", grain="comb", turns=6, depth=0.7)
    s.shell((0.4, 0.4, 0.4), NATURAL, bias=-0.2)
    for az in (180, 158, -158, 136, -136):
        x, y, z = on_head(az, -26, 0.2)
        s.strand([(x, y, z, 1.3), (x, y - 0.5, z - 3.0, 1.2), (x, y - 0.3, z - 6.0, 0.6)], n=8, sway=0.3)
    return s


def bedhead():
    s = Style("male_bedhead", sharp=True)
    s.shell((1.1, 1.2, 1.2), NATURAL)
    for az in (180, 138, -138, 102, -102):
        s.lock([(az, 60, 0.4, 2.8), (az, 24, 0.9, 2.9), (az, -18 if abs(az) > 120 else -2, 0.4, 1.6)])
    for az, el, a1, e1, long in ((150, 62, 168, 78, 6.0), (-120, 40, -146, 44, 5.4), (96, 30, 118, 22, 5.0), (-40, 70, -64, 84, 5.0),
                                 (60, 64, 84, 66, 4.2), (-168, 14, -176, -4, 4.4)):
        s.lock([(az, el, -0.8, 2.8), ((az + a1) / 2, (el + e1) / 2, long * 0.4, 2.2), (a1, e1, long, 0.4)], n=12, root=0.15)
    for a0, a1, el in ((58, 74, -6), (34, 50, 16), (10, 4, 12), (-14, -24, 20), (-40, -30, 10), (-64, -76, -10)):
        s.lock([(a0 * 0.6, 72, 0.3, 2.4), (a0, 44, 1.0, 2.6), ((a0 + a1) / 2, el + 14, 1.0, 2.0), (a1, el, 0.6, 0.5)])
    return s


def hippie():
    s = Style("male_hippie", depth=0.0, crease=0.12, cut=2)
    s.shell((0.8, 0.8, 0.8), HIGH)
    for el, n, turn in ((84, 1, 180), (56, 6, 0), (30, 10, 18), (4, 10, 0)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 54), (20, 52), (40, 30), (56, 16), (66, 0), (180, 0)], abs(az)):
                s.ball(az, el + (k % 2) * 6 - 3, 1.0 + k % 2 * 0.5, 2.7 + k % 3 * 0.2)
    for j, z in enumerate((31.4, 27.8, 24.6)):
        for k in range(9):
            a, q = math.radians(62 + 236 / 8 * k + (j % 2) * 12 - 6), 7.8 + (k + j) % 2 * 0.7
            s.knot((CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), z + (k % 2) * 1.2), 2.6 - j * 0.15, sway=0.15 + j * 0.15)
    return s


def hightail():
    s = Style("male_hightail", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.5, 0.5, 0.5), HIGH, part="side", bias=-0.1)
    for x, start in ((-5.4, 44), (5.4, 44), (-3.0, 58), (3.0, 58), (0, 62)):
        s.comb([(x, start, -0.9, 1.6), (x, start + 28, 0.3, 2.2), (x * 0.7, 108, 0.4, 2.2), (x * 0.2, 126, 0.3, 1.9)], n=18)
        s.comb([(x, 204, -0.8, 1.5), (x * 0.9, 176, 0.3, 2.1), (x * 0.3, 138, 0.4, 1.9)], n=14)
    s.strand([(0, -4.6, 44.0, 1.6), (0, -5.4, 45.2, 1.5)], n=2, bias=-1.2)
    s.strand([(0, -6.0, 46.2, 2.0), (0, -9.4, 46.0, 2.6), (0, -12.0, 41.0, 2.7), (0, -12.2, 34.0, 2.4), (0, -11.2, 27.0, 1.9), (0, -10.0, 21.0, 0.6)], n=24, sway=1.1)
    for side in (1, -1):
        s.lock([(side * 20, 58, 0.4, 1.4), (side * 48, 38, 1.2, 1.5), (side * 62, 10, 1.0, 1.3), (side * 62, -30, 1.0, 0.7)], root=0)
    return s


def bob():
    s = Style("male_bob")
    s.shell((0.8, 0.9, 0.9), HIGH)
    for az in (180, 140, -140, 104, -104):
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.8), (az, -10, 0.3, 2.2)])
    for az in (180, 152, -152, 124, -124, 98, -98, 76, -76):
        fall(s, az, [(39, 6.0, 2.4), (34, 6.6, 2.3), (30.4, 6.5, 2.1), (28.2, 5.6, 1.4)], n=12, sway=0.2, root=0.3)
    for side in (1, -1):
        for k, az in enumerate((40, 62)):
            s.lock([(side * 6, 78 - k * 6, 0.7, 2.1), (side * az * 0.6, 58 - k * 6, 1.4, 2.4), (side * (az + 8), 26, 1.1, 2.1), (side * (az + 20), -8, 0.9, 1.8)], n=14, root=0.15)
    return s


def broccoli():
    s = Style("male_broccoli", depth=0.0, crease=0.12, cut=2)
    s.shell((0.25, 0.25, 0.25), NATURAL, part="side", bias=-0.6)
    for el, n, turn in ((84, 1, 180), (58, 6, 0), (34, 10, 18)):
        for k in range(n):
            az = (360 / n * k + turn + 180) % 360 - 180
            if el >= between([(0, 26), (50, 26), (70, 40), (180, 44)], abs(az)):
                s.ball(az, el + (k % 2) * 6 - 3, 1.7 + k % 2 * 0.5, 2.8 + k % 3 * 0.2)
    return s


def halfup():
    s = Style("male_halfup", grain="comb", turns=4.5, depth=0.2)
    s.shell((0.6, 0.6, 0.6), HIGH, bias=-0.1)
    for x, start in ((-5.4, 44), (5.4, 44), (-3.0, 58), (3.0, 58), (0, 62)):
        s.comb([(x, start, -0.9, 1.6), (x, start + 28, 0.3, 2.2), (x * 0.7, 112, 0.4, 2.2), (x * 0.2, 132, 0.3, 1.9)], n=18)
    s.strand([(0, -5.0, 43.0, 1.7), (0, -4.4, 46.8, 1.7)], n=3, bias=-0.3)
    s.cinch(-5.4, 48.2, 3.0, 1.2, -0.6)
    s.knot((0, -5.4, 48.2), 2.7, 0.1)
    s.knot((1.3, -4.8, 47.8), 2.0, 0.1)
    s.knot((-1.3, -6.0, 47.6), 2.0, 0.1)
    for az, tip in ((180, 23.0), (154, 23.4), (-154, 23.4), (128, 24.2), (-128, 24.2), (102, 25.4), (-102, 25.4), (80, 26.6), (-80, 26.6)):
        fall(s, az, [(38, 6.4, 2.4), (33, 6.9, 2.2), (28, 6.8, 2.0), (tip, 6.6, 0.9)], n=16, sway=0.6, root=0.2)
    return s


def twinbraids():
    s = Style("male_twinbraids", crease=0.2)
    s.shell((0.7, 0.8, 0.8), HIGH)
    for az in (180, 140, -140, 104, -104):
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.7), (az, -22 if abs(az) > 120 else -14, 0.2, 1.9)])
    for side in (1, -1):
        for k, az in enumerate((40, 62)):
            s.lock([(side * 6, 76 - k * 6, 0.8, 2.1), (side * az * 0.6, 56 - k * 6, 1.4, 2.3), (side * (az + 4), 26 - k * 4, 1.0, 2.0), (side * (az + 26), -6 - k * 8, 0.7, 1.5)], n=14, root=0.15)
        for k in range(5):
            x, y, z, r = side * (6.6 - k * 0.3), (0.4, 2.6, 4.2, 5.2, 5.6)[k], 30.6 - k * 2.9, 2.0 - k * 0.05
            s.knot((x + (0.4 if k % 2 else -0.4), y, z), r, bias=0.1, sway=k * 0.1)
            s.knot((x, y, z - 1.45), math.sqrt(r * r - 1.45 ** 2) + 0.1, bias=-0.8, sway=k * 0.1)
        s.strand([(side * 5.3, 5.7, 16.2, 1.4), (side * 5.2, 5.5, 14.2, 0.7)], n=3, sway=0.6)
    return s


def flow():
    s = Style("male_flow", grain="comb", turns=4.5, depth=0.22, sharp=True)
    s.shell((0.5, 0.5, 0.5), HIGH, part="side", bias=-0.2)
    for x, start, lift in ((-5.2, 46, 0.6), (5.2, 46, 0.6), (-2.8, 58, 1.4), (2.8, 58, 1.4), (0, 62, 1.8)):
        s.comb([(x * 0.94, start, -0.5, 1.6), (x, start + 22, lift + 0.6, 2.6), (x, 112, lift, 2.8), (x, 150, lift * 0.7, 2.6), (x, 190, 0.6, 2.2),
                (x * 1.05, 222, 1.8, 1.2), (x * 1.1, 236, 3.4, 0.5)], n=26)
    for side in (1, -1):
        for az, el in ((58, 30), (72, 12)):
            s.lock([(side * (az - 24), el + 22, 0.4, 2.0), (side * az, el, 1.0, 2.2), (side * (az + 40), el - 22, 1.2, 2.0), (side * (az + 64), el - 40, 2.6, 0.5)], n=16, root=0.15)
    return s


def sideshave():
    s = Style("male_sideshave", sharp=True)
    s.shell((0.25, 0.25, 0.25), NATURAL, part="side", bias=-0.6)
    s.shell((0.5, 0.8, 1.0), [(-180, 40), (-120, 30), (-60, 30), (-30, 40), (0, 46), (30, 50), (90, 54), (150, 50), (180, 40)])
    for az, tip in ((-140, 30.6), (-116, 29.4), (-92, 28.4), (-68, 27.8), (-46, 28.6)):
        a = math.radians(az)
        spots = [on_head(46, 64, 0.3), on_head(az * 0.45, 74, 1.4), on_head(az, 46, 1.7), on_head(az, 16, 1.6)]
        spots += [(CENTER[0] + q * math.sin(a), CENTER[1] + q * math.cos(a), z) for z, q in ((33, 8.6), (tip, 8.2))]
        s.strand([q + (r,) for q, r in zip(spots, (1.9, 2.5, 2.6, 2.3, 2.0, 0.7))], n=20, sway=0.3, root=0.1)
    return s


def shortdreads():
    s = Style("male_shortdreads", depth=0.0, crease=0.1, cut=2)
    s.shell((0.5, 0.5, 0.5), NATURAL, bias=-0.6)
    for k, az in enumerate((180, 152, -152, 124, -124, 96, -96, 68, -68, 42, -42, 16, -14)):
        low = between([(0, 20), (40, 18), (60, -6), (90, -18), (120, -30), (180, -36)], abs(az)) + ((k % 3) * 4 - 4 if abs(az) > 50 else 0)
        s.lock([(az * 0.4, 80, 0.3, 1.5), (az * 0.9, 56, 1.2, 1.8), (az, 28, 1.6, 1.8), (az, (28 + low) / 2, 1.8, 1.7), (az, low, 2.0, 1.4)], n=18, root=0)
        s.ball(az, low, 2.0, 1.6, bias=0.3)
    return s


def frohawk():
    s = Style("male_frohawk", depth=0.0, crease=0.12, cut=2)
    s.shell((0.25, 0.25, 0.25), NATURAL, bias=-0.55)
    for k in range(10):
        a, rise = math.radians(40 + k * 18), 2.2 - abs(k - 4) * 0.15
        y, z = CENTER[1] + (SKULL[1] + rise) * math.cos(a), CENTER[2] + (SKULL[2] + rise) * math.sin(a)
        for x in (-1.7, 1.7):
            s.knot((x + (0.5 if k % 2 else -0.5), y, z), 2.6 + k % 3 * 0.15)
    return s


def lowpony():
    s = Style("male_lowpony", grain="comb", turns=4.5, depth=0.24)
    s.shell((0.5, 0.5, 0.5), HIGH, part="side", bias=-0.1)
    for x, start in ((-5.4, 44), (5.4, 44), (-3.0, 58), (3.0, 58), (0, 62)):
        s.comb([(x, start, -0.9, 1.6), (x, start + 28, 0.3, 2.2), (x * 0.95, 124, 0.3, 2.3), (x * 0.7, 172, 0.2, 2.3), (x * 0.3, 206, 0.2, 2.0)], n=20)
    s.strand([(0, -6.6, 31.6, 1.6), (0, -7.6, 31.0, 1.5)], n=2, bias=-1.2)
    s.strand([(0, -8.4, 30.6, 2.0), (0, -9.6, 27.0, 2.4), (0, -9.6, 21.0, 2.2), (0, -9.2, 14.6, 0.7)], n=18, sway=0.9)
    for side in (1, -1):
        s.lock([(side * 14, 62, 0.5, 1.5), (side * 44, 40, 1.3, 1.7), (side * 60, 12, 1.1, 1.5), (side * 62, -32, 1.0, 0.7)], root=0)
    return s


def straight():
    s = Style("male_straight")
    s.shell((0.9, 1.0, 1.0), NATURAL)
    for az in (180, 140, -140, 104, -104):
        s.lock([(az, 62, 0.2, 2.6), (az, 26, 0.5, 2.8), (az, -10, 0.3, 2.2)])
    for az, tip in ((180, 19.4), (156, 19.8), (-156, 19.8), (130, 20.8), (-130, 20.8), (106, 22.4), (-106, 22.4), (84, 24.0), (-84, 24.0)):
        fall(s, az, [(39, 6.0, 2.6), (33, 6.5, 2.3), (27, 6.3, 2.0), (tip, 6.2, 1.0)], n=18, sway=0.7, root=0.25)
    for a0, a1, el in ((50, 56, 8), (26, 32, 13), (2, 8, 15), (-22, -18, 15), (-46, -44, 10)):
        s.lock([(a0 * 0.6, 72, 0.2, 2.4), (a0, 44, 0.8, 2.5), (a1 - 2, el + 12, 0.8, 2.0), (a1 + 2, el + 3, 0.6, 0.7)])
    return s


def tuck(style):
    solids = []
    for (x, y, z), radii, part, line, bias, sway in style.solids:
        if part in style.shed:
            continue
        if line is None:
            wide = 8.9 + max(0, 39.5 - z) * 1.5
            r = min(radii[0], 2.6) if z > 39.5 else radii[0]
            far = math.hypot((x - CENTER[0]) / wide, (y - CENTER[1]) / wide, max(0, z - CENTER[2]) / 9.6)
            pull = min(1, max(0.1, 1 - r / wide) / far) if far else 1
            x, y, z = CENTER[0] + (x - CENTER[0]) * pull, CENTER[1] + (y - CENTER[1]) * pull, CENTER[2] + (z - CENTER[2]) * pull if z > CENTER[2] else z
            radii = (r, r, r)
        solids.append(((x, y, z), radii, part, line, bias, sway))
    style.solids = solids
    return style


STYLES = (crop, dandy, parted, spiky, curly, slick, wolf, tail, long, mohawk,
          buzz, bowl, afro, pompadour, topknot, dreads, undercut, mane, monk, braid,
          guile, leaf, hightop, spiketail, comma, curtain, antenna, ivy, fauxhawk, manbun,
          cornrows, bedhead, hippie, hightail, bob, broccoli, halfup, twinbraids, flow, sideshave,
          shortdreads, frohawk, lowpony, straight)


def build(styles=STYLES, figure=MALE):
    known = bodies(figure)
    out = []
    for make in styles:
        style = make()
        files = {"file": "out/characters/hair/%s.png" % style.name, "hat_file": "out/characters/hair_hat/%s.png" % style.name}
        out.append((sheet(style, known), sheet(tuck(make()), known), {"name": style.name, "body": figure["name"], **files}))
    return out
