import math

from PIL import Image

from palette import PALETTE, shift

W, H = 48, 64
FOOT = (24, 56)
TILT = 0.38
DIRECTIONS = ("S", "SW", "W", "NW", "N", "NE", "E", "SE")
FRAMES = ("idle", "walk_1", "walk_2", "walk_3", "walk_4", "sit_1", "sit_2", "sit_3", "grip_1")
WALKS = FRAMES[1:5]
SITS = FRAMES[5:8]
GRIPS = FRAMES[8:]
SEATED = ("SW", "NW", "NE", "SE")
SIT = 5.0
TYPING = (0, 1, 0, 2)
REACH = (36, 104, 126, 92)
HOLD = (24, 72, -2.2)
STANCE = 10
LIGHT = (-0.52, 0.50, 0.69)
SOFT = [(dx, dy, math.exp(-(dx * dx + dy * dy) / 5)) for dx in range(-3, 4) for dy in range(-3, 4)]
VIEW = (0.0, 1 / math.hypot(1, TILT), TILT / math.hypot(1, TILT))
HEAD = ((0, 0.2, 36.4), (7.1, 6.9, 7.2))
MALE = {
    "name": "base",
    "torso": ((13.6, 4.6, 3.8), (15.5, 5.2, 4.3), (18.5, 4.9, 4.1), (21, 5.1, 4.1), (24, 5.9, 4.3), (26.2, 5.3, 3.7), (27.4, 3.6, 3.0)),
    "bust": (),
    "neck": 2.5,
    "hip": 2.75,
    "leg": (2.75, 2.35, 1.9),
    "foot": (2.2, 3.3, 1.6),
    "shoulder": (6.3, 25.2),
    "flare": 0.9,
    "splay": 0.0,
    "drape": (0, 0),
    "arm": (2.15, 1.8, 1.55),
    "hand": (1.8, 1.9, 2.1),
    "lash": False,
}
FEMALE = {
    "name": "base_female",
    "torso": ((13.6, 5.2, 3.9), (15.4, 5.7, 4.2), (17.6, 4.8, 3.9), (20.2, 3.2, 3.2), (21.6, 3.5, 3.2), (23.8, 4.4, 3.6), (25.8, 4.2, 3.2), (27.2, 2.9, 2.6)),
    "bust": ((-2.1, 2.7, 23.8, 2.2, 2.4, 1.8), (2.1, 2.7, 23.8, 2.2, 2.4, 1.8)),
    "neck": 2.0,
    "hip": 2.9,
    "leg": (2.9, 2.2, 1.6),
    "foot": (1.9, 3.0, 1.5),
    "shoulder": (5.2, 25.0),
    "flare": 1.1,
    "splay": 0.6,
    "drape": (4.4, 3.7),
    "arm": (1.65, 1.5, 1.4),
    "hand": (1.5, 1.55, 1.85),
    "lash": True,
}
FIGURES = (MALE, FEMALE)


def facing(name):
    turn = math.radians(45 * DIRECTIONS.index(name))
    ahead = (-math.sin(turn), math.cos(turn))
    return (-ahead[1], ahead[0]), ahead


def chain(a, b, ra, rb, part, n=9):
    for i in range(n + 1):
        t = i / n
        r = ra + (rb - ra) * t
        yield tuple(p + (q - p) * t for p, q in zip(a, b)), (r, r, r), part


def bend(top, length, angle):
    return top[0], top[1] + math.sin(angle) * length, top[2] - math.cos(angle) * length


def drawn(direction, frame):
    return frame not in SITS[1:] or direction in SEATED


def cells():
    return [(i, j, d, f) for j, d in enumerate(DIRECTIONS) for i, f in enumerate(FRAMES) if drawn(d, f)]


def shown(direction, spots):
    kept = [i for i in spots if drawn(direction, FRAMES[i])]
    return kept if len(kept) == len(spots) else list(dict.fromkeys(kept))


def bounce(frame):
    return 1.0 if frame in WALKS[::2] else 0.0


def lowered(frame):
    return SIT if frame in SITS else bounce(frame)


def pose(frame, figure=MALE):
    seated = frame in SITS
    held = frame in GRIPS
    step = FRAMES.index(frame) - 1
    phase = step * math.pi / 2
    walking = frame in WALKS
    drop = lowered(frame)
    tap = SITS.index(frame) if seated else 0
    parts = []

    def add(center, radii, part):
        parts.append(((center[0], center[1], center[2] - drop), radii, part))

    add(*HEAD, "head")
    add((0, 0.9, 33.4), (6.3, 5.8, 4.9), "head")
    add((0, 7.2, 34.2), (1.0, 1.0, 1.0), "head")
    for side in (-1, 1):
        add((side * 7.0, -0.4, 35.0), (1.4, 1.9, 2.4), "ear%d" % side)
    for c, r, part in chain((0, -0.2, 26), (0, 0, 30), figure["neck"], figure["neck"], "body", 4):
        add(c, r, part)
    for (z0, w0, d0), (z1, w1, d1) in zip(figure["torso"], figure["torso"][1:]):
        for k in range(5):
            t = k / 4
            add((0, 0, z0 + (z1 - z0) * t), (w0 + (w1 - w0) * t, d0 + (d1 - d0) * t, 2.2), "body")
    for x, y, z, *radii in figure["bust"]:
        add((x, y, z), tuple(radii), "body")
    for side in (-1, 1):
        swing = math.cos(phase) * side if walking else 0
        lifted = walking and math.sin(phase) * side < -0.5
        thigh = math.radians(82 if seated else 16 if lifted else -STANCE * side if held else 27 * swing)
        knee = math.radians(78 if seated else 72 if lifted else (6 if swing >= 0 else 20) if walking else 0)
        hip = (side * figure["hip"], 0, 14.4)
        joint = bend(hip, 6.2, thigh)
        ankle = bend(joint, 6.2, thigh - knee)
        for c, r, part in list(chain(hip, joint, *figure["leg"][:2], "leg%d" % side)) + list(chain(joint, ankle, *figure["leg"][1:], "leg%d" % side)):
            add(c, r, part)
        add((ankle[0] + side * 0.2, ankle[1] + (0.4 if lifted else 1.2), max(1.5 + drop, ankle[2] - 0.4)), figure["foot"], "leg%d" % side)
        arm = math.radians(REACH[0] if seated else HOLD[0] if held else -26 * swing)
        shoulder = (side * figure["shoulder"][0], 0, figure["shoulder"][1])
        elbow = bend(shoulder, 5.2, arm)
        elbow = (elbow[0] + side * figure["flare"], elbow[1], elbow[2])
        raised = tap and (tap == 1) == (side < 0)
        wrist = bend(elbow, 4.8, math.radians(REACH[2 if raised else 3 if tap else 1]) if seated else math.radians(HOLD[1]) if held else arm + math.radians(22 if walking else 8))
        wrist = (wrist[0] + side * (-2.4 if seated else HOLD[2] if held else figure["splay"]), wrist[1], wrist[2])
        for c, r, part in list(chain(shoulder, elbow, *figure["arm"][:2], "arm%d" % side)) + list(chain(elbow, wrist, *figure["arm"][1:], "arm%d" % side)):
            add(c, r, part)
        add((wrist[0], wrist[1] + 1.0, wrist[2] - 0.2) if seated or held else (wrist[0], wrist[1], wrist[2] - 1.0), figure["hand"], "arm%d" % side)
    return parts, drop


def tone(light):
    for limit, name in ((0.88, "K4"), (0.34, "K3"), (-0.08, "K2")):
        if light > limit:
            return name
    return "K1"


def cast(parts, right, ahead):
    depth, normal, owner, swell = {}, {}, {}, {}
    for (cx, cy, cz), (rx, ry, rz), part in parts:
        gx, gy = cx * right[0] + cy * ahead[0], cx * right[1] + cy * ahead[1]
        reach = max(rx, ry)
        x0, x1 = math.floor(FOOT[0] + gx - reach), math.ceil(FOOT[0] + gx + reach)
        mid, tall = FOOT[1] + gy * TILT - cz, rz + reach * TILT
        for y in range(math.floor(mid - tall), math.ceil(mid + tall)):
            for x in range(x0, x1):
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
                n = [(p + t * q) / r for p, q, r in zip(o, d, (rx, ry, rz))]
                world = (n[0] * right[0] + n[1] * ahead[0], n[0] * right[1] + n[1] * ahead[1], n[2])
                size = math.sqrt(sum(p * p for p in world))
                depth[x, y], owner[x, y] = t + gy, part
                swell[x, y] = abs(u) if part == "body" and cx else None
                normal[x, y] = tuple(p / size for p in world)
    spurs = True
    while spurs:
        spurs = [(x, y) for x, y in owner if sum(q in owner for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))) < 2]
        for q in spurs:
            del owner[q], depth[q], normal[q]
    color = {}
    for (x, y), part in owner.items():
        total = [0, 0, 0]
        for dx, dy, weight in SOFT:
            q = (x + dx, y + dy)
            if owner.get(q) == part and abs(depth[q] - depth[x, y]) < 4:
                total = [a + b * weight for a, b in zip(total, normal[q])]
        size = math.sqrt(sum(p * p for p in total))
        color[x, y] = tone(sum(p * q for p, q in zip(total, LIGHT)) / size)
    for _ in range(2):
        was = dict(color)
        for (x, y), name in was.items():
            around = [was[q] for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if owner.get(q) == owner[x, y]]
            if len(around) > 2 and around.count(name) < 2:
                best = max(sorted(set(around)), key=around.count)
                if around.count(best) > around.count(name) + 1:
                    color[x, y] = best
    for (x, y), side in swell.items():
        if side is not None and side < 2 and owner.get((x, y + 1)) == "body" and swell[x, y + 1] is None:
            color[x, y + 1] = shift(color[x, y + 1], -1)
    return depth, color, owner


def spot(x, z, right, ahead, drop):
    (_, cy, cz), (rx, ry, rz) = HEAD
    y = ry * math.sqrt(1 - (x / rx) ** 2 - (z / rz) ** 2)
    n = (x / rx ** 2, y / ry ** 2, z / rz ** 2)
    size = math.sqrt(sum(p * p for p in n))
    toward = (n[0] * right[1] + n[1] * ahead[1]) / size * VIEW[1] + n[2] / size * VIEW[2]
    gx, gy = x * right[0] + (y * 0.94 + cy) * ahead[0], x * right[1] + (y * 0.94 + cy) * ahead[1]
    return toward, math.floor(FOOT[0] + gx), math.floor(FOOT[1] + gy * TILT - cz - z + drop)


def face(color, owner, right, ahead, drop, lash=False):
    for side in (-1, 1):
        toward, x, y = spot(side * 2.9, 0.4, right, ahead, drop)
        if toward > 0.15:
            rim = spot(side * 4.8, 0.4, right, ahead, drop)[1]
            outer = (rim > x) - (rim < x)
            inward = 1 if x < FOOT[0] else -1
            for _ in range(3):
                if all(owner.get((x - inward * d, y + 1)) == "head" for d in ((1, 2) if abs(ahead[0]) > 0.9 else (1,))):
                    break
                x += inward
            for k in (0, 1, 2):
                if owner.get((x, y + k)) == "head":
                    color[x, y + k] = "OUT"
            if lash and outer and all(owner.get((x + outer * d, y - 1)) == "head" for d in (1, 2)):
                color[x + outer, y - 1] = "OUT"


def draw(direction, frame, figure=MALE):
    right, ahead = facing(direction)
    parts, drop = pose(frame, figure)
    depth, color, owner = cast(parts, right, ahead)
    flat = dict(color)
    for (x, y), d in depth.items():
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in depth and owner[q] != owner[x, y] and depth[q] - d > 0.7:
                color[x, y] = shift(flat[x, y], -1) if flat[x, y] != "K1" else "K1"
                break
    face(color, owner, right, ahead, drop, figure["lash"])
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for (x, y) in color:
        for u, v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (u, v) not in color:
                hole = all(q in color for q in ((u + 1, v), (u - 1, v), (u, v + 1), (u, v - 1)))
                px[u, v] = PALETTE[color[x, y] if hole else "OUT"] + (255,)
    for (x, y), name in color.items():
        px[x, y] = PALETTE[name] + (255,)
    return img


def build(figure=MALE):
    sheet = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for i, j, direction, frame in cells():
        sheet.paste(draw(direction, frame, figure), (i * W, j * H))
    n = len(FRAMES)
    first = FRAMES.index(SITS[0])
    meta = {
        "name": figure["name"],
        "file": "out/characters/%s.png" % figure["name"],
        "frame_width": W,
        "frame_height": H,
        "columns": n,
        "anchor": {"x": FOOT[0], "y": FOOT[1]},
        "directions": list(DIRECTIONS),
        "frames": list(FRAMES),
        "animations": {
            kind + "_" + d: {"frames": [j * n + i for i in shown(d, spots)], "fps": fps}
            for kind, spots, fps in (("idle", [0], 1), ("walk", [FRAMES.index(f) for f in WALKS], 8), ("sit", [first + k for k in TYPING], 10), ("grip", [FRAMES.index(f) for f in GRIPS], 1))
            for j, d in enumerate(DIRECTIONS)
        },
    }
    return sheet, meta
