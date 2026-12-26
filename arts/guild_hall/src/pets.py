import json
import math
from pathlib import Path

from PIL import Image

import character
from iso import Iso
from palette import shift

ROOT = Path(__file__).resolve().parent.parent
W, H = 32, 32
FOOT = (16, 26)
DIRECTIONS = character.DIRECTIONS
FRAMES = ("idle", "walk_1", "walk_2", "walk_3", "walk_4", "sit")
WALKS = FRAMES[1:5]
FPS = {"idle": 1, "walk": 10, "sit": 1}
TILT = character.TILT
LIGHT = character.LIGHT
VIEW = character.VIEW
TROT = (0, 2, 0, 2)
LEAP = (0, 2, 4, 2)
REACH = (-0.6, 1.0, 0.2, -0.8)
SWAY = (1, 0, -1, 0)
STEP = 1.8
GAP = 1.2
SOFT = [(dx, dy, math.exp(-(dx * dx + dy * dy) / 2)) for dx in range(-2, 3) for dy in range(-2, 3)]
LEVELS = (0.8, 0.12, -0.45)
COATS = {
    "gold": ("P3", "O1", "T5", "P1", "T3"),
    "cream": ("F4", "E3", "E2", "E1", "P1"),
    "grey": ("E1", "S4", "S4", "S3", "S2"),
    "stripe": ("S2", "S2", "S2", "S1", "S1"),
    "milk": ("L3", "L3", "E3", "E2", "S4"),
    "white": ("L3", "L3", "C2", "L2", "C1"),
    "yellow": ("F4", "F3", "F3", "G3", "G2"),
    "honey": ("F3", "G3", "G3", "G2", "G2"),
    "pink": ("Q2", "Q2", "Q2", "Q1", "Q1"),
    "rose": ("Q1", "Q1", "Q1", "Q1", "R3"),
    "rust": ("F2", "F1", "F1", "R3", "R2"),
    "brown": ("W4", "W3", "W2", "W2", "W1"),
    "dark": ("S1", "S0", "S0", "S0", "S0"),
    "beak": ("F2", "F2", "F1", "F1", "R3"),
}


class Pet:
    def __init__(self, direction, frame, leaps=False):
        self.right, self.ahead = character.facing(direction)
        self.profile = abs(self.ahead[0]) > 0.9
        self.frontal = abs(self.ahead[1]) > 0.9
        self.step = WALKS.index(frame) if frame in WALKS else None
        self.sitting = frame == "sit"
        self.leaps = leaps
        self.hop = (LEAP if leaps else TROT)[self.step] if self.step is not None else 0
        self.sway = SWAY[self.step] if self.step is not None else 0
        self.balls, self.dots, self.far = [], [], set()

    def ball(self, center, radii, coat, part):
        self.balls.append((center, radii, COATS[coat], part))

    def rod(self, a, b, ra, rb, coat, part, n=5):
        for center, radii, _ in character.chain(a, b, ra, rb, part, n):
            self.ball(center, radii, coat, part)

    def dot(self, center, normal, color, part, tall=1, wide=1, inset=0):
        self.dots.append((center, normal, color, part, tall, wide, inset))

    def floor(self, x, y):
        return x * self.right[0] + y * self.ahead[0], x * self.right[1] + y * self.ahead[1]

    def facing(self, normal):
        size = math.sqrt(sum(p * p for p in normal))
        _, gy = self.floor(normal[0], normal[1])
        return (gy * VIEW[1] + normal[2] * VIEW[2]) / size

    def cast(self):
        depth, normal, owner, coats = {}, {}, {}, {}
        for (cx, cy, cz), (rx, ry, rz), coat, part in self.balls:
            gx, gy = self.floor(cx, cy)
            reach = max(rx, ry)
            mid, tall = FOOT[1] + gy * TILT - cz, rz + reach * TILT
            d = (self.right[1] / rx, self.ahead[1] / ry, TILT / rz)
            a = sum(q * q for q in d)
            for y in range(math.floor(mid - tall), math.ceil(mid + tall)):
                for x in range(math.floor(FOOT[0] + gx - reach), math.ceil(FOOT[0] + gx + reach)):
                    u, v = x + 0.5 - FOOT[0] - gx, y + 0.5 - mid
                    o = (u * self.right[0] / rx, u * self.ahead[0] / ry, -v / rz)
                    b, c = sum(p * q for p, q in zip(o, d)), sum(p * p for p in o) - 1
                    root = b * b - a * c
                    if root < 0:
                        continue
                    t = (-b + math.sqrt(root)) / a
                    if t + gy <= depth.get((x, y), -1e9):
                        continue
                    n = [(p + t * q) / r for p, q, r in zip(o, d, (rx, ry, rz))]
                    world = (*self.floor(n[0], n[1]), n[2])
                    size = math.sqrt(sum(p * p for p in world))
                    depth[x, y], owner[x, y], coats[x, y] = t + gy, part, coat
                    normal[x, y] = tuple(p / size for p in world)
        return depth, normal, owner, coats

    def shade(self, depth, normal, owner):
        level = {}
        for (x, y), part in owner.items():
            total = [0, 0, 0]
            for dx, dy, weight in SOFT:
                q = (x + dx, y + dy)
                if owner.get(q) == part and abs(depth[q] - depth[x, y]) < 3:
                    total = [a + b * weight for a, b in zip(total, normal[q])]
            light = sum(p * q for p, q in zip(total, LIGHT)) / math.sqrt(sum(p * p for p in total))
            level[x, y] = next((i for i, limit in enumerate(LEVELS) if light > limit), len(LEVELS))
        was = dict(level)
        for (x, y), value in was.items():
            near = [q for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if q in owner]
            same = [was[q] for q in near if owner[q] == owner[x, y]]
            if len(same) > 2 and value not in same:
                level[x, y] = max(sorted(set(same)), key=same.count)
            if any(owner[q] != owner[x, y] and depth[q] - depth[x, y] > GAP for q in near):
                level[x, y] = len(LEVELS) + 1
            elif owner[x, y] in self.far:
                level[x, y] = len(LEVELS)
        return level

    def inked(self, color, owner):
        for center, way, name, part, tall, wide, inset in self.dots:
            if self.facing(way) < 0.12:
                continue
            gx, gy = self.floor(center[0], center[1])
            x, y = math.floor(FOOT[0] + gx - (wide - 1) / 2), math.floor(FOOT[1] + gy * TILT - center[2])
            inward = 1 if self.ahead[0] < 0 else -1
            for _ in range(3 if abs(self.ahead[0]) > 0.1 else 0):
                if all(owner.get((x, y + k)) == part and all((x - inward * d, y + k) in owner for d in range(1, inset + 1)) for k in range(tall)):
                    break
                x += inward
            for i in range(wide):
                for k in range(tall):
                    if owner.get((x + i, y + k)) == part:
                        color[x + i, y + k] = name

    def draw(self):
        depth, normal, owner, coats = self.cast()
        level = self.shade(depth, normal, owner)
        color = {q: coat[level[q]] for q, coat in coats.items()}
        self.inked(color, owner)
        canvas = Iso(W, H, *FOOT)
        for (x, y), name in color.items():
            canvas.put(x, y, name)
        canvas.halo("OUT")
        return canvas.image()


def on(center, radii, x, z):
    y = math.sqrt(max(0, 1 - x * x - z * z))
    spot = (center[0] + x * radii[0], center[1] + y * radii[1], center[2] + z * radii[2])
    return spot, (x / radii[0], y / radii[1], z / radii[2])


def eyes(pet, head, radii, x=0.5, z=0.0, tall=2):
    for side in (-1, 1):
        spot, way = on(head, radii, side * x, z)
        pet.dot((spot[0], spot[1], spot[2] + tall / 2), way, "OUT", "head", tall, 1, 2 if pet.profile else 1)


def paws(pet, front, hind, half, tall, thick, coat, sock):
    for n, y in enumerate((front, hind)):
        for side in (-1, 1):
            lead = side * (1 if n == 0 else -1)
            swing, rise = 0, 0
            if pet.step is not None and pet.leaps:
                swing, rise = REACH[pet.step] * STEP * (1 if n == 0 else -1), pet.hop
            elif pet.step is not None:
                swing = lead * pet.sway * STEP
                rise = 1.2 if pet.hop and lead * (1 if pet.step == 1 else -1) > 0 else 0
            if swing * y < 0:
                swing *= 0.45
            top = (side * half, y, tall + pet.hop)
            foot = (side * half, y + swing, thick * 0.8 + rise)
            if side * pet.right[1] < -0.9:
                pet.far.add("leg%d%d" % (n, side))
            pet.rod(top, foot, thick, thick, coat, "leg%d%d" % (n, side), 4)
            pet.ball((foot[0], foot[1] + 0.4, foot[2]), (thick, thick + 0.4, thick * 0.8), sock, "leg%d%d" % (n, side))


def trunk(pet, build):
    long, wide, deep, tall = build["body"]
    if pet.sitting:
        pet.ball((0, -2.2, wide + 0.2), (wide + 0.5, wide + 0.3, wide + 0.2), build["coat"], "body")
        pet.rod((0, -1.4, wide + 0.8), (0, 1.4, tall + 1.6), wide, wide * 0.82, build["coat"], "body")
        pet.ball((0, 2.0, tall + 0.4), (wide * 0.72, wide * 0.72, deep), build["bib"], "body")
        for side in (-1, 1):
            pet.ball((side * (wide + 0.1), 0.6, 1.2), (1.4, 2.3, 1.2), build["sock"], "hind%d" % side)
            pet.rod((side * 1.5, 2.8, tall), (side * 1.5, 3.6, 1), 1.3, 1.2, build["coat"], "front%d" % side)
            pet.ball((side * 1.5, 4.0, 1), (1.3, 1.6, 1), build["sock"], "front%d" % side)
        return (0, 3.0, tall + build["neck"] + 1.2)
    lift = pet.hop
    paws(pet, long - 1.6, 1.6 - long, build["half"], tall - 1, build["thick"], build["coat"], build["sock"])
    pet.ball((0, 1.4 - long, tall + lift), (wide * 0.95, 2.8, deep), build["coat"], "body")
    pet.ball((0, 0, tall + lift), (wide, long, deep), build["coat"], "body")
    pet.ball((0, long - 2.4, tall + lift), (wide * 0.95, 2.8, deep), build["coat"], "body")
    pet.ball((0, long - 1.4, tall - 0.3 + lift), (wide * 0.8, 2.2, deep * 0.85), build["bib"], "body")
    return (0, long + 0.2, tall + build["neck"] + lift * 0.8)


def rump(pet, build):
    long, wide, _, tall = build["body"]
    return (0, -wide - 1.6, 2.2) if pet.sitting else (0, 0.4 - long, tall + 1 + pet.hop)


def horn(pet, head, side, at, wide, rows, coat, tip=None, tips=1):
    if pet.profile and side * pet.right[1] < 0:
        return
    lift = 2 if pet.profile else 0
    for k in range(rows):
        r = wide * (1 - k / rows) + 0.35
        pet.ball((side * (at + k * 0.25), head[1] - 0.4, head[2] + k + lift), (r, max(0.8, r * 1.1), 0.9), tip if tip and k >= rows - tips else coat, "ear%d" % side)


def puppy(pet):
    build = {"body": (5.0, 3.7, 3.0, 4.9), "coat": "gold", "bib": "cream", "sock": "cream", "half": 2, "thick": 1.4, "neck": 5.2}
    head, radii = trunk(pet, build), (5.1, 4.5, 4.4)
    pet.ball(head, radii, "gold", "head")
    snout = (0, head[1] + 3.8, head[2] - 1.6)
    pet.ball(snout, (2.3, 2.2, 1.7), "cream", "head")
    pet.dot((0, snout[1] + 2, snout[2] + 1.2), (0, 1, 0.4), "OUT", "head", 1, 2)
    eyes(pet, head, radii, 0.56, 0.1)
    flap = pet.hop * 0.5
    for side in (-1, 1):
        pet.rod((side * 4.3, head[1] - 0.8, head[2] + 2.4), (side * (5.5 + flap), head[1] - 0.6, head[2] - 1.8 + flap), 1.3, 1.8, "brown", "ear%d" % side)
    base = rump(pet, build)
    pet.rod(base, (pet.sway * 1.6, base[1] - 2, base[2] + 3.6), 1.2, 1.0, "gold", "tail")


def kitten(pet):
    build = {"body": (5.0, 3.3, 2.8, 4.9), "coat": "grey", "bib": "milk", "sock": "milk", "half": 2, "thick": 1.25, "neck": 5.0}
    head, radii = trunk(pet, build), (5.1, 4.2, 4.1)
    pet.ball(head, radii, "grey", "head")
    pet.ball((0, head[1] + 3.0, head[2] - 1.7), (2.2, 1.5, 1.4), "milk", "head")
    pet.dot((0, head[1] + 4.3, head[2] - 0.6), (0, 1, 0.2), "R3", "head")
    eyes(pet, head, radii, 0.54, 0.02)
    for x in (-2, 0, 2):
        pet.rod((x, head[1] + 1.6, head[2] + 3.2), (x, head[1] - 3.2, head[2] + 2.2), 0.8, 0.8, "stripe", "head", 4)
    if not pet.sitting:
        for y in (-2.6, 0.2):
            pet.ball((0, y, 5.2 + pet.hop), (3.6, 0.75, 2.9), "stripe", "body")
    else:
        for z in (3.4, 6):
            pet.ball((0, -2.8 + z * 0.12, z), (3.2, 2.9, 0.6), "stripe", "body")
    for side in (-1, 1):
        horn(pet, (0, head[1], head[2] + 3.0), side, 3.2, 1.7, 4, "grey")
        pet.dot((side * 3.4, head[1] + 1, head[2] + 4.0), (0, 1, 0), "Q1", "ear%d" % side, 2)
    base = rump(pet, build)
    if pet.sitting:
        pet.rod(base, (4.4, base[1] + 1.6, 1.2), 1.1, 1.0, "grey", "tail")
        pet.ball((4.8, base[1] + 3.2, 1.2), (1.1, 1.3, 1.0), "stripe", "tail")
        return
    if pet.frontal:
        bent = (4.4 + pet.sway * 0.6, base[1] - 1, base[2] - 1.6)
        tip = (7 + pet.sway * 0.8, base[1] - 1, base[2] + 0.6)
    else:
        bent = (1.6 + pet.sway, base[1] - 2.2, base[2] + 2.4)
        tip = (3.6 + pet.sway * 1.4, base[1] - 2.2, base[2] + 5)
    pet.rod(base, bent, 1.0, 1.0, "grey", "tail")
    pet.rod(bent, tip, 1.0, 1.0, "grey", "tail")
    pet.ball((tip[0] + 0.2, tip[1], tip[2] + 0.6), (1.1, 1.1, 1.0), "stripe", "tail")


def bunny(pet):
    build = {"body": (4.4, 3.8, 3.4, 4.4), "coat": "white", "bib": "white", "sock": "white", "half": 2.5, "thick": 1.4, "neck": 4.8}
    head, radii = trunk(pet, build), (4.7, 4.2, 4.0)
    pet.ball(head, radii, "white", "head")
    pet.dot((0, head[1] + 4.1, head[2] - 0.3), (0, 1, 0.2), "R3", "head")
    for side in (-1, 1):
        spot, way = on(head, radii, side * 0.72, -0.28)
        pet.dot(spot, way, "Q2", "head")
    eyes(pet, head, radii, 0.56, 0.12)
    back = (0, 0.8, 2.2, 1.4)[pet.step] if pet.step is not None else 0
    for side in (-1, 1):
        root, tip = (side * 1.9, head[1] - 0.8, head[2] + 3), (side * 3.0, head[1] - 1.4 - back, head[2] + 7.6 - back * 0.7)
        pet.rod(root, tip, 1.5, 1.4, "white", "ear%d" % side, 7)
        for t in (0.25, 0.5, 0.75, 1):
            pet.dot(tuple(a + (b - a) * t for a, b in zip(root, tip)), (0, 1, 0), "Q2", "ear%d" % side)
    base = rump(pet, build)
    pet.ball((0, base[1] - 1.4, base[2] + 0.2), (2.0, 1.7, 1.9), "white", "tail")


def chick(pet):
    lift = pet.hop
    low = 0.4 if pet.sitting else 2.2
    for side in (-1, 1):
        if pet.sitting:
            pet.ball((side * 1.7, 3.6, 0.6), (1.0, 1.5, 0.6), "beak", "leg%d" % side)
            continue
        swing = side * pet.sway * STEP if pet.step is not None else side * 0.7
        rise = 1 if lift and side * (1 if pet.step == 1 else -1) > 0 else 0
        pet.rod((side * 1.7, swing * 0.3, low + 1 + lift), (side * 1.7, swing, 0.6 + rise), 0.6, 0.6, "beak", "leg%d" % side)
        pet.ball((side * 1.7, swing + 0.7, 0.5 + rise), (1.0, 1.4, 0.6), "beak", "leg%d" % side)
    body = (0, -0.4, low + 3.6 + lift)
    pet.ball(body, (4.6, 4.6, 3.8), "yellow", "body")
    pet.rod((0, -3.6, body[2] + 1), (0, -5.6, body[2] + 2.4), 1.6, 0.8, "honey", "tail", 4)
    head, radii = (0, 0.9, body[2] + 4.8), (4.4, 4.2, 4.0)
    pet.ball(head, radii, "yellow", "head")
    pet.ball((0, head[1] + 4.4, head[2] - 0.8), (1.4, 1.6, 0.9), "beak", "beak")
    eyes(pet, head, radii, 0.6, 0.1)
    pet.rod((0, head[1] - 0.4, head[2] + 3.6), (pet.sway * 0.8, head[1] - 1.2, head[2] + 4.6), 0.8, 0.6, "honey", "tuft", 3)
    flap = 1.2 if lift else 0
    for side in (-1, 1):
        pet.ball((side * (4.0 + flap * 0.8), -1.0, body[2] + 0.3 + flap), (1.2, 2.6, 1.8), "honey", "wing%d" % side)


def piglet(pet):
    build = {"body": (5.2, 4.0, 3.5, 4.8), "coat": "pink", "bib": "pink", "sock": "rose", "half": 2.9, "thick": 1.4, "neck": 4.2}
    head, radii = trunk(pet, build), (5.3, 4.4, 4.3)
    pet.ball(head, radii, "pink", "head")
    snout = (0, head[1] + 4.2, head[2] - 1.4)
    pet.ball(snout, (2.4, 1.6, 1.7), "rose", "snout")
    for side in (-1, 1):
        pet.dot((side * 1.0, snout[1] + 1.5, snout[2] + 0.5), (0, 1, 0), "R1", "snout")
        if not pet.profile or side * pet.right[1] > 0:
            for k in range(4):
                r = 1.8 - k * 0.35
                pet.ball((side * (3.4 + k * 0.4), head[1] - 0.4 + k * 0.8, head[2] + (3.4, 4.0, 3.9, 3.2)[k] + (1.6 if pet.profile else 0)), (r, r, 0.9), "rose", "ear%d" % side)
    eyes(pet, head, radii, 0.66, 0.16)
    _, y, z = rump(pet, build)
    drift = pet.sway * 0.8
    for x, back, up in ((0, 0.4, 0.4), (0, 1.4, 0.4), (0.4, 2.2, 1.2), (0.6, 2.0, 2.2), (0.2, 1.2, 2.8)):
        pet.ball((x + drift, y - 0.6 - back, z + up), (0.75, 0.75, 0.75), "rose", "tail")


def fox(pet):
    build = {"body": (5.0, 3.4, 2.8, 4.9), "coat": "rust", "bib": "cream", "sock": "dark", "half": 2, "thick": 1.3, "neck": 5.0}
    head, radii = trunk(pet, build), (5.1, 4.2, 4.0)
    pet.ball(head, radii, "rust", "head")
    for side in (-1, 1):
        pet.ball((side * 3.0, head[1] + 1.4, head[2] - 2.0), (2.3, 2.2, 1.6), "cream", "head")
        horn(pet, (0, head[1], head[2] + 2.8), side, 3.2, 2.0, 5, "rust", "dark", 1 if pet.profile else 2)
        pet.dot((side * 3.4, head[1] + 1, head[2] + 4.0), (0, 1, 0), "F4", "ear%d" % side, 2)
    pet.rod((0, head[1] + 3, head[2] - 1.4), (0, head[1] + 5.6, head[2] - 1.8), 1.7, 0.9, "cream", "head")
    pet.dot((0, head[1] + 6.2, head[2] - 1.4), (0, 1, 0.3), "OUT", "head", 1, 2 if pet.frontal else 1)
    eyes(pet, head, radii, 0.52, 0.12)
    base = rump(pet, build)
    if pet.sitting:
        pet.rod(base, (5.0, base[1] + 1.4, 2.2), 1.6, 2.1, "rust", "tail")
        pet.rod((5.3, base[1] + 2.6, 2.1), (5.0, base[1] + 5, 1.6), 1.9, 1.1, "cream", "tail")
        return
    out, drop = (4.4, 2.6) if pet.frontal else (2.4, 0.4)
    mid = (out + pet.sway, base[1] - 2.8, base[2] - drop)
    pet.rod(base, mid, 1.3, 2.3, "rust", "tail")
    pet.rod((mid[0] + 0.9, mid[1] - 1.0, mid[2] + 0.6), (mid[0] + 2.4 + pet.sway * 0.6, mid[1] - 2.2, mid[2] + 2), 2.1, 1.0, "cream", "tail")


KINDS = {"chick": chick, "bunny": bunny, "piglet": piglet, "puppy": puppy, "kitten": kitten, "fox": fox}
LEAPERS = ("bunny",)


def draw(kind, direction, frame):
    pet = Pet(direction, frame, kind in LEAPERS)
    KINDS[kind](pet)
    return pet.draw()


def sheet(kind):
    img = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for j, direction in enumerate(DIRECTIONS):
        for i, frame in enumerate(FRAMES):
            img.paste(draw(kind, direction, frame), (i * W, j * H))
    return img


def shape():
    n = len(FRAMES)
    spots = {"idle": [0], "walk": [FRAMES.index(f) for f in WALKS], "sit": [FRAMES.index("sit")]}
    return {
        "frame_width": W,
        "frame_height": H,
        "anchor": {"x": FOOT[0], "y": FOOT[1]},
        "directions": list(DIRECTIONS),
        "animations": {kind + "_" + d: {"frames": [j * n + i for i in at], "fps": FPS[kind]} for kind, at in spots.items() for j, d in enumerate(DIRECTIONS)},
    }


def meta(kind):
    return {"name": kind, "file": "out/characters/pet/%s.png" % kind, "bodies": [figure["name"] for figure in character.FIGURES]}


def save():
    folder = ROOT / "out" / "characters" / "pet"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    metas = [meta(kind) for kind in KINDS]
    for kind, each in zip(KINDS, metas):
        sheet(kind).save(ROOT / each["file"])
    return metas


def main():
    path = ROOT / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["pet"] = shape()
    manifest["pets"] = save()
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
