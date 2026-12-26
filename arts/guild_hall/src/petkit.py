import math

import character
from iso import Iso

W, H = 32, 32
FOOT = (16, 26)
DIRECTIONS = character.DIRECTIONS
FRAMES = ("idle", "walk_1", "walk_2", "walk_3", "walk_4", "sit", "idle_blink", "idle_play_1", "idle_play_2", "sit_blink", "sit_play_1", "sit_play_2")
WALKS = FRAMES[1:5]
FPS = {"idle": 8, "walk": 10, "sit": 8}
ACTS = {".": "", "b": "_blink", "1": "_play_1", "2": "_play_2"}
LOOPS = {
    "idle": ["idle" + ACTS[act] for act in "...b..1.2.1."],
    "walk": list(WALKS),
    "sit": ["sit" + ACTS[act] for act in "........b.......1.2.1.2.1.2.........b.b........1.2.1.2.......b..."],
}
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
FACES = ("head", "snout")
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
    "moss": ("V3", "V3", "V2", "V2", "V1"),
    "shell": ("W5", "W4", "W3", "W2", "W1"),
    "scute": ("W6", "W6", "W5", "W4", "W3"),
    "ember": ("H3", "H3", "H3", "H2", "H1"),
    "flame": ("F3", "F2", "F2", "F1", "F1"),
    "bone": ("F4", "F4", "P3", "P2", "P1"),
    "swamp": ("N1", "N1", "N1", "V1", "V1"),
    "ridge": ("P3", "P2", "P2", "P1", "P1"),
    "azure": ("L1", "B2", "B2", "B1", "B1"),
    "leaf": ("N2", "N2", "N2", "N1", "N1"),
    "spot": ("N1", "N1", "N1", "N1", "N1"),
    "glare": ("L3", "L3", "L3", "L3", "L3"),
    "yolk": ("F4", "F4", "F4", "F4", "F4"),
    "ink": ("S2", "S1", "S1", "S0", "OUT"),
    "ginger": ("F3", "F2", "F2", "F1", "R3"),
    "tiger": ("F1", "F1", "F1", "R3", "R3"),
    "slate": ("L2", "C1", "C1", "S2", "S1"),
    "seal": ("W3", "W2", "W2", "W1", "W0"),
    "snow": ("L3", "L3", "E2", "E1", "S4"),
    "silver": ("C2", "L2", "L2", "C1", "S2"),
    "smoke": ("C1", "C1", "C1", "S2", "S2"),
    "butter": ("F4", "P3", "P3", "O1", "G3"),
    "ivory": ("F4", "F4", "E3", "E2", "O1"),
    "wheat": ("O1", "G3", "G3", "G2", "G2"),
    "wolf": ("S4", "S2", "S2", "S1", "S0"),
    "frost": ("L3", "L3", "E3", "C2", "L2"),
    "auburn": ("R4", "R4", "R3", "R3", "R2"),
    "apricot": ("F3", "F2", "F2", "F1", "R3"),
    "puff": ("F4", "F3", "F3", "F2", "F2"),
    "choco": ("W5", "W3", "W3", "W2", "W1"),
    "bark": ("W3", "W2", "W2", "W1", "W0"),
    "fawn": ("O1", "T5", "T5", "T4", "T3"),
    "cocoa": ("K2", "K1", "K1", "R2", "K0"),
    "curl": ("K3", "K2", "K2", "K1", "R2"),
    "mocha": ("K3", "K2", "K2", "K1", "K1"),
    "silk": ("L3", "L3", "E3", "E2", "E1"),
    "skin": ("K4", "Q2", "Q2", "Q1", "R3"),
    "taupe": ("S4", "S3", "S3", "S2", "S1"),
    "custard": ("F4", "F4", "P3", "O1", "T5"),
    "timber": ("W5", "W4", "W4", "W3", "W2"),
    "paper": ("L3", "L3", "F4", "P3", "O1"),
    "tawny": ("W6", "W5", "W5", "W4", "W3"),
    "latte": ("P3", "P3", "O1", "P2", "P1"),
    "steel": ("S3", "S2", "S2", "S1", "S0"),
    "pepper": ("S4", "S3", "S3", "S2", "S1"),
    "almond": ("K4", "K3", "K3", "K2", "K1"),
    "linen": ("E3", "E3", "E2", "E1", "E1"),
    "caramel": ("G2", "W4", "W4", "W3", "W2"),
    "sesame": ("R3", "R2", "R2", "R1", "R0"),
    "cobalt": ("A3", "A2", "A2", "A1", "A1"),
    "sky": ("L3", "L2", "L2", "L1", "L1"),
    "violet": ("U2", "U2", "U2", "U1", "U1"),
    "ice": ("L2", "L1", "L1", "B2", "B2"),
    "peach": ("F4", "K4", "K4", "K3", "K2"),
    "sun": ("F4", "F3", "F3", "F3", "G3"),
    "jade": ("N2", "N1", "N1", "N1", "V1"),
    "gilt": ("F3", "F2", "F2", "G3", "G2"),
}


class Pet:
    def __init__(self, direction, frame, leaps=False):
        self.right, self.ahead = character.facing(direction)
        self.profile = abs(self.ahead[0]) > 0.9
        self.frontal = abs(self.ahead[1]) > 0.9
        self.step = WALKS.index(frame) if frame in WALKS else None
        self.sitting = frame.startswith("sit")
        self.blinking = frame.endswith("blink")
        self.play = {"1": 1, "2": -1}[frame[-1]] if "play" in frame else 0
        self.leaps = leaps
        self.hop = (LEAP if leaps else TROT)[self.step] if self.step is not None else 0
        self.sway = SWAY[self.step] if self.step is not None else self.play
        self.balls, self.dots, self.far, self.fused = [], [], set(), set()

    def ball(self, center, radii, coat, part):
        self.balls.append((center, radii, COATS[coat], part))

    def rod(self, a, b, ra, rb, coat, part, n=5):
        for center, radii, _ in character.chain(a, b, ra, rb, part, n):
            self.ball(center, radii, coat, part)

    def dot(self, center, normal, color, part, tall=1, wide=1, inset=0, skip=0):
        self.dots.append((center, normal, color, part, tall, wide, inset, skip))

    def eye(self, center, normal, color="OUT", inset=0, part="head"):
        self.dot(center, normal, color, part, 2, 1, inset, 1 if self.blinking else 0)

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
            if any(owner[q] != owner[x, y] and owner[q] not in self.fused and depth[q] - depth[x, y] > GAP for q in near):
                level[x, y] = len(LEVELS) + 1
            elif owner[x, y] in self.far:
                level[x, y] = len(LEVELS)
        return level

    def tip(self, owner, part, level):
        front = -1 if self.ahead[0] < 0 else 1
        spots = [q for q, each in owner.items() if each == part]
        reach = max(x * front for x, _ in spots)
        return min((q for q in spots if q[0] * front == reach), key=lambda q: abs(q[1] + 0.5 - level))

    def inked(self, color, owner):
        for center, way, name, part, tall, wide, inset, skip in self.dots:
            if self.profile and part in FACES and not center[0] and way[1] > 0:
                x, y = self.tip(owner, part, FOOT[1] - center[2])
                color[x, y] = name
                continue
            if self.facing(way) < 0.12:
                continue
            gx, gy = self.floor(center[0], center[1])
            if part in FACES and not self.profile:
                gy = self.floor(0, center[1])[1]
            x, y = math.floor(FOOT[0] + gx - (wide - 1) / 2), math.floor(FOOT[1] + gy * TILT - center[2])
            inward = 1 if self.ahead[0] < 0 else -1
            for _ in range(3 if abs(self.ahead[0]) > 0.1 else 0):
                if all(owner.get((x, y + k)) == part and all((x - inward * d, y + k) in owner for d in range(1, inset + 1)) for k in range(tall)):
                    break
                x += inward
            for i in range(wide):
                for k in range(skip, tall):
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


def eyes(pet, head, radii, x=0.5, z=0.0):
    for side in (-1, 1):
        spot, way = on(head, radii, side * x, z)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, "OUT", 2 if pet.profile else 1)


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
    part, back, lift, slim = "ear%d" % side, -0.4, 0, 1
    if pet.profile:
        near = side * pet.right[1] > 0
        back, lift, slim = (-1.5, 1.6, 0.85) if near else (1.3, -1.2, 0.75)
        pet.fused.add(part)
        if not near:
            pet.far.add(part)
    for k in range(rows):
        r = wide * slim * (1 - k / rows) + 0.35
        pet.ball((side * (at + k * 0.25), head[1] + back, head[2] + k + lift), (r, max(0.8, r * 1.1), 0.9), tip if tip and k >= rows - tips else coat, part)
