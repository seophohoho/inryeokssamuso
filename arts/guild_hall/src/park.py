import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from PIL import Image

import park_built as built
import park_ground as ground
import park_trees as trees
from collision import NEAR, outline as corners
from modern_study import lounge
from outlines import trace
from park_ray import noise, smooth

ROOT = Path(__file__).resolve().parent.parent
TILED = ROOT / "tiled"
OUT = ROOT / "out" / "park"
LINES = ROOT / "out" / "outlines"
NAME, HOME = "공원", "로비"
SIZE, MID, C32 = 64, 32, 32
VERSION = {"tiledversion": "1.12.2", "version": "1.10"}
DECK = (31, 32)
STAGE = (27, 36)
OFFICE_C, OFFICE_R = 24, built.BUILD_R
RESTS = ((10.5, 10.5), (53.5, 10.5), (10.5, 53.5), (53.5, 53.5))
ROUND, SOFT = 3.7, 2.2
LAKE_R, THICK = 17.3, 1.6
LANE = LAKE_R + 4.2
LAMPS, LAMP_R, BENCH_R = 16, LANE + THICK + 0.9, LANE + THICK + 1.3
GAPS = 2, 4, 6, 10, 12, 14
YARD = "azalea_0", "bush_0", "bush_1"
BED = 2.8, 7.3


def shore(c, r):
    return LAKE_R - math.hypot(c - MID, r - MID)


def join(a, b):
    return max(a, b) + max(SOFT - abs(a - b), 0) ** 2 / (4 * SOFT)


def segment(c, r, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((c - a[0]) * dx + (r - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(c - a[0] - dx * t, r - a[1] - dy * t)


def landing(way):
    r = MID
    while shore(MID, r) > 0:
        r += way
    return r


NORTH, SOUTH = landing(-1) - 2, landing(1) + 2


def trail(c, r):
    far = math.hypot(c - MID, r - MID)
    way = THICK - abs(LANE - far)
    if LANE > far:
        return join(way, min(1.1 - abs(c - MID), max(NORTH + 1.5 - r, r - SOUTH + 1.5)))
    way = join(way, -join(abs(c - MID) - 6.5, r - 12))
    way = -join(-way, min(abs(c - MID) - BED[0], BED[1] - r))
    for c0, r0 in RESTS:
        away = math.hypot(c0 - MID, r0 - MID)
        spoke = 1.15 - segment(c, r, (c0, r0), (MID + (c0 - MID) / away * LANE, MID + (r0 - MID) / away * LANE))
        way = join(way, join(ROUND - math.hypot(c - c0, r - r0), spoke))
    return way


def around(fn, c, r):
    return [fn(c + i, r + j) for j in (0, 1) for i in (0, 1)]


LIGHTS = {
    "lamp": {"reach": 150, "base": 16, "height": 82, "spread": 22, "halo": 34},
    "lantern": {"reach": 96, "base": 16, "height": 41, "spread": 0, "halo": 28},
    "gate_r": {"reach": 110, "base": 0, "height": 40, "spread": 0, "halo": 44},
}


def front_gate(view):
    return built.gate("r", 23, 84, view)


def split(full, bare):
    clear, parts = (0, 0, 0, 0), [Image.new("RGBA", full.size) for _ in range(3)]
    pairs = [(a, b) for a, b in zip(full.getdata(), bare.getdata())]
    for part, pixels in zip(parts, ([b if a == b else clear for a, b in pairs], [b if a != b else clear for a, b in pairs], [a if a != b else clear for a, b in pairs])):
        part.putdata(pixels)
    trunk, twigs, leaves = parts
    box = leaves.getchannel("A").getbbox()
    return {"trunk": trunk, "twigs": twigs.crop(box), "leaves": leaves.crop(box)}, box[:2]


def dark(lit):
    box = lit.getchannel("A").getbbox()
    return lit.crop(box), box[:2]


def trim(img):
    x0, y0, x1, _ = img.getchannel("A").getbbox()
    mid = img.width // 2
    half = min(mid, max(mid - x0, x1 - mid) + 2)
    return mid - half, max(0, y0 - 2), mid + half, img.height


class Kit:
    def __init__(self):
        self.pieces = {}

    def tile(self, name, img, bodies=()):
        top = (img.getchannel("A").getbbox() or (0, 0, 0, 0))[1]
        self.keep(name, img.crop((0, top, img.width, img.height)), bodies)

    def thing(self, name, img, bodies=(), span=None, near=None, veil=False, lit=None, bare=None):
        cut = trim(img)
        self.keep(name, img.crop(cut), bodies, span, near, veil, lit and lit.crop(cut))
        self.pieces[name]["bare"] = bare and bare.crop(cut)

    def free(self, name, img, cols, rows, bodies=(), span=None, veil=False, lit=None, below=0):
        x0, y0, x1, y1 = img.getchannel("A").getbbox()
        wide = x1 - x0 + (x1 - x0) % 2
        area = (x0, y0, x0 + wide, y1)
        x, y = x0 + wide / 2 - img.width / 2 + (cols - rows) * 32, y1 - img.height + below + (cols + rows) * 16
        a, b = y + x / 2, y - x / 2
        moved = [[p - q for p, q in zip(box, (a, b, a, b))] for box in bodies]
        self.keep(name, img.crop(area), moved, span and [p - q for p, q in zip(span, (a, b, a, b))], None, veil, lit and lit.crop(area))
        self.pieces[name]["at"] = a, b

    def keep(self, name, img, bodies, span=None, near=None, veil=False, lit=None):
        self.pieces[name] = {"name": "park_" + name, "img": img, "bodies": [list(b) for b in bodies], "span": span, "near": near, "veil": veil, "lit": lit and dark(lit), "bare": None}


def perches(facing, away):
    return [{k: seat[k] for k in ("x", "y", "facing")} for seat in lounge(facing, 2, (20, 44), 22, 15, 0, away)["seats"]]


SEATS = {"park_bench_%s%s" % ("back_" if away else "", facing): perches(facing, away) for facing in "cr" for away in (False, True)}


def middle(half):
    return [-16 - half, -16 - half, -16 + half, -16 + half]


def sides(k):
    (a0, b0), (a1, b1) = built.corner(k, built.SPREAD), built.corner(k + 1, built.SPREAD)
    a0, b0, a1, b1 = (v + 160 for v in (a0, b0, a1, b1))
    span = [min(a0, a1) - 3, min(b0, b1) - 3, max(a0, a1) + 3, max(b0, b1) + 3]
    if k in (1, 5):
        return [], span
    if span[2] - span[0] < 12 or span[3] - span[1] < 12:
        return [span], span
    return [[a0 + (a1 - a0) * t / 12 - 5, b0 + (b1 - b0) * t / 12 - 5, a0 + (a1 - a0) * t / 12 + 5, b0 + (b1 - b0) * t / 12 + 5] for t in range(1, 12)], span


SHADED = {*trees.TREES, *(name for name in trees.PLANTS if name.startswith(("bush", "azalea")))}
HEAVY = {**{name: make for name, (make, _) in trees.TREES.items()}, **trees.PLANTS, "roof": built.pavilion_roof, "office": built.office, "office_lit": partial(built.office, True), "stage": built.pavilion_stage}


def render(name):
    return HEAVY[name]()


def draw():
    kit = Kit()
    with ProcessPoolExecutor() as pool:
        ready = dict(zip(HEAVY, pool.map(render, HEAVY)))
    for name, img in ground.base().items():
        kit.tile(name, img)
    for name, (_, reach) in trees.TREES.items():
        full, bare = ready[name] if isinstance(ready[name], tuple) else (ready[name], None)
        kit.thing(name, full, [middle(7)], middle(reach), None, True, bare=bare)
    for name in trees.PLANTS:
        wet = name.startswith(("reeds", "irises"))
        kit.thing(name, ready[name], [] if wet else [middle(10 if name.startswith("boulder") else 11)], middle(9) if wet else None)
    for logs in ((), (8,), (24,)):
        kit.tile("pier%s" % "".join("_%d" % l for l in logs), built.pier(logs))
    kit.thing("sunk", built.sunk())
    for facing in "cr":
        for where, d in (("near", 4), ("far", 28)):
            body = [d - 35, -32, d - 29, 0]
            for end in ("", "head", *(["tail"] if (facing, where) != ("c", "far") else [])):
                kit.thing("balustrade_%s_%s%s" % (facing, where, end and "_" + end), built.balustrade(facing, d, end == "head", end == "tail", 16 if facing == "r" and where == "far" else 28),
                          [body if facing == "c" else [body[1], body[0], body[3], body[2]]])
        kit.thing("bench_%s" % facing, built.bench(facing), [[-26, -62, -6, -2] if facing == "c" else [-62, -26, -2, -6]], None, NEAR)
        kit.thing("bench_back_%s" % facing, built.bench_back(facing), [[-26, -62, -6, -2] if facing == "c" else [-62, -26, -2, -6]], None, NEAR)
        kit.tile("hedge_%s" % facing, built.hedge(facing), [[-15, -32, 0, 0] if facing == "c" else [-32, -15, 0, 0]])
    kit.thing("balustrade_r_far_corner", built.balustrade_corner("r"), [[-32, -7, 0, -1]])
    kit.thing("balustrade_c_far_corner", built.balustrade_corner("c"), [[-7, -32, -1, 0]])
    kit.tile("hedge_corner", built.hedge_corner(), [[-15, -32, 0, 0], [-32, -15, -15, 0]])
    kit.tile("wall_ne", built.wall("ne"), [[-32, -32, 0, -20]])
    kit.tile("wall_nw", built.wall("nw"), [[-32, -32, -20, 0]])
    kit.tile("wall_corner", built.wall("corner"), [[-32, -32, 0, -20], [-32, -20, -20, 0]])
    kit.thing("lamp", built.lamp(), [middle(5)], lit=built.lamp(True))
    kit.thing("lantern", built.lantern(), [middle(11)], lit=built.lantern(True))
    kit.thing("column", built.pavilion_column(), [middle(8)])
    kit.free("stage", ready["stage"], 10, 10)
    for k in range(built.COLUMNS):
        bodies, span = sides(k)
        kit.free("side_%d" % k, built.pavilion_side(k, bool(bodies)), 10, 10, bodies, span)
    kit.free("roof", ready["roof"], 10, 10, (), [14, 14, 306, 306], True)
    wide, deep = built.BUILD_C * 32, built.BUILD_R * 32
    kit.free("office", ready["office"], built.BUILD_C, built.BUILD_R, [[0, 0, wide, deep]], [0, 0, wide, deep], False, ready["office_lit"], built.EAVES)
    kit.thing("gate_r", built.gate("r", 2, 64), [[-64, -32, 0, -23]], None, 16, False, built.gate("r", 2, 64, None, True))
    kit.thing("front_gate_r", front_gate(built.garden), [[-64, -6, 0, 0]], None, 16, True)
    return kit


class Plan:
    def __init__(self, kit):
        self.kit = kit
        self.cells = {name: {} for name in ("water", "footing", "floor", "floor_deco", "walls", "front_walls")}
        self.things = {name: [] for name in ("sunken", "water_deco", "floor_things", "furniture", "roofs")}
        self.used = set()
        self.shown = set()
        self.grown = []

    def put(self, layer, name, c, r, cols=1, rows=1, **role):
        self.things[layer].append((name, (c + cols) * C32, (r + rows) * C32, role))

    def stand(self, name, c, r, cols=1, rows=1, **role):
        cells = {(math.floor(c) + i, math.floor(r) + j) for i in range(cols) for j in range(rows)}
        self.used |= cells
        if name.startswith("bench"):
            self.shown |= cells
        self.put("furniture", name, c, r, cols, rows, **role)

    def settle(self, name, x, y, cols=1, rows=1):
        cells = {(math.floor(x + i * (cols / 2 - 0.1)), math.floor(y + j * (rows / 2 - 0.1))) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        self.used |= cells
        self.shown |= cells
        self.things["furniture"].append((name, round((x + cols / 2) * C32), round((y + rows / 2) * C32), {}))

    def rest(self, layer, name, c, r):
        a, b = self.kit.pieces[name]["at"]
        self.things[layer].append((name, c * C32 + a, r * C32 + b, {}))

    def is_free(self, c, r, gap=0):
        return all((c + i, r + j) not in self.used for i in range(-gap, gap + 1) for j in range(-gap, gap + 1))

    def kind(self, c, r):
        return self.cells["floor"].get((c, r), "")


def is_deck(c, r):
    return c in DECK and (NORTH <= r < STAGE[0] or STAGE[1] < r < SOUTH)


def is_stage(c, r):
    return STAGE[0] <= c <= STAGE[1] and STAGE[0] <= r <= STAGE[1]


LAKE, WALK = ground.field(shore), ground.field(trail)


def lay(plan):
    kit, floor = plan.kit, plan.cells["floor"]
    pick = lambda c, r, n, s=0: int(noise(c, r, s) * n)
    for r in range(SIZE):
        for c in range(SIZE):
            wet = around(shore, c, r)
            if any(v > 0 for v in wet) and not is_stage(c, r):
                plan.cells["water"][c, r] = "water_%d" % pick(c, r, ground.WATERS, 3)
            if is_deck(c, r):
                floor[c, r] = "deck_%s_%d" % ("l" if c == DECK[0] else "r", pick(c, r, ground.DECKS))
                continue
            if is_stage(c, r):
                floor[c, r] = "slab_%d" % pick(c, r, ground.STONES)
                continue
            cut = ground.cut_of(LAKE(c, r), (c, r))
            if cut:
                name = "shore_" + cut.key
                if name not in kit.pieces:
                    kit.tile(name, ground.shore(cut), ground.boxes(cut))
                    kit.tile("bank_" + cut.key, ground.bank(cut))
                floor[c, r] = name
                plan.cells["footing"][c + 1, r + 1] = "bank_" + cut.key
                continue
            if wet[0] > 0:
                continue
            guard = ground.boxes(ground.Rim(LAKE(c, r), (c, r)))
            cut = ground.cut_of(WALK(c, r), (c, r))
            bank, curb = ground.rim_of(LAKE(c, r), (c, r), -ground.CAP - 3, 0), ground.rim_of(WALK(c, r), (c, r), -2, 3.4)
            if cut:
                name = "brink_" + cut.key
                if name not in kit.pieces:
                    kit.tile(name, ground.brink(cut), guard)
                floor[c, r] = name
            elif trail(c, r) > 0:
                floor[c, r] = "pave_%d" % pick(c, r, ground.PAVES)
            else:
                floor[c, r] = "grass_%d" % pick(c, r, ground.GRASSES)
            if not cut and (bank or curb):
                name = "%s_rim_%d_%d" % (floor[c, r].split("_")[0], c, r)
                kit.tile(name, ground.shore(bank) if bank else ground.brink(curb), guard)
                floor[c, r] = name
    for r in range(SIZE):
        for c in range(SIZE):
            if is_deck(c, r):
                if c == DECK[1]:
                    under(plan, c, r)
                continue
            if not is_stage(c, r):
                continue
            open_c, open_r = ((c + i, r + j) in plan.cells["water"] and not is_deck(c + i, r + j) and not is_stage(c + i, r + j) for i, j in ((1, 0), (0, 1)))
            if open_c or open_r:
                plan.cells["footing"][c + 1, r + 1] = "skirt_%s%s" % ("se" if open_c else "", "sw" if open_r else "")
    for k in range(SIZE):
        plan.cells["footing"][k, SIZE] = "edge_sw"
        plan.cells["footing"][SIZE, k] = "edge_se"
        if not OFFICE_C <= k < OFFICE_C + built.BUILD_C:
            plan.cells["walls"][k, 0] = "wall_ne"
        plan.cells["walls"][0, k] = "wall_nw"
        plan.cells["front_walls"][k, SIZE - 1] = "hedge_r"
        plan.cells["front_walls"][SIZE - 1, k] = "hedge_c"
    plan.cells["walls"][0, 0], plan.cells["front_walls"][SIZE - 1, SIZE - 1] = "wall_corner", "hedge_corner"
    plan.used |= {(k, r) for k in range(SIZE) for r in (0, SIZE - 1)} | {(c, k) for k in range(SIZE) for c in (0, SIZE - 1)}


def stretch(r):
    return (NORTH, STAGE[0]) if r < MID else (STAGE[1] + 1, SOUTH)


def props(r, gap):
    start, stop = stretch(r)
    size = (stop - start) * C32
    return [l - (r - start) * C32 for l in (*(l for l in range(8, size, gap) if l < size - 8 - gap / 2), size - 8)]


def under(plan, c, r):
    kit, wet = plan.kit, around(shore, c + 1, r)
    cut, logs = ground.cut_of(LAKE(c, r), (c, r)), [l for l in props(r, 64) if 0 <= l < 32 and min(wet) > 0]
    name = "pier%s" % "".join("_%d" % l for l in logs) if (c + 1, r) in plan.cells["water"] else ""
    if cut:
        img = ground.bank(cut)
        if name:
            img.alpha_composite(built.pier(logs))
        name = "pier_bank_%s%s" % (cut.key, "" if name else "_dry")
        kit.tile(name, img)
    if name:
        plan.cells["footing"][c + 1, r + 1] = name
    for l in logs:
        plan.things["sunken"].append(("sunk", round(c * C32 + built.LOG + built.SUNK + 32), round(r * C32 + l + built.SUNK + 32), {}))


def fence(plan, r):
    start, stop = stretch(r)
    posts = tuple(l for l in props(r, 128) if -12 < l < 44)
    ends = (r == start) * "_first" + (r == stop - 1) * "_last"
    for side, d, c in (("l", 4, DECK[0]), ("r", 28, DECK[1])):
        name = "rail_%s%s%s" % (side, "".join("_%d" % (l + 8) for l in posts), ends)
        if name not in plan.kit.pieces:
            plan.kit.thing(name, built.rail(side, posts, r == start, r == stop - 1), [[d - 35, -32, d - 29, 0]])
        plan.stand(name, c, r)


def build(plan):
    plan.rest("furniture", "office", OFFICE_C, 0)
    plan.used |= {(c, r) for c in range(OFFICE_C - 1, OFFICE_C + built.BUILD_C + 1) for r in range(OFFICE_R + 1)}
    plan.stand("gate_r", MID - 1, OFFICE_R, 2, 1, to=HOME)
    for r in range(NORTH, SOUTH):
        if not is_stage(MID, r):
            fence(plan, r)
    low, high = STAGE
    for k in range(low, high + 1):
        end = {low: "_head", high: "_tail"}.get(k, "")
        if k not in DECK:
            stop = {DECK[0] - 1: "_tail", DECK[1] + 1: "_head"}.get(k, end)
            plan.stand("balustrade_r_near" + stop, k, low)
            plan.stand("balustrade_r_far" + ("_corner" if k == high else stop), k, high)
        plan.stand("balustrade_c_near" + end, low, k)
        plan.stand("balustrade_c_far" + ("_corner" if k == high else end), high, k)
    for c, r in ((low + 1, low + 1), (high - 1, low + 1), (low + 1, high - 1), (high - 1, high - 1)):
        plan.stand("lantern", c, r)
    plan.rest("floor_things", "stage", low, low)
    for k in range(built.COLUMNS):
        a, b = built.corner(k, built.SPREAD)
        plan.things["furniture"].append(("column", round(MID * C32 + a + 16), round(MID * C32 + b + 16), {}))
        plan.rest("furniture", "side_%d" % k, low, low)
    plan.rest("roofs", "roof", low, low)
    for k, name in enumerate(YARD):
        for c in (MID - 4 - k, MID + 3 + k):
            plan.stand(name, c, OFFICE_R + 1)
            plan.shown.add((c, OFFICE_R + 1))
    for k in range(LAMPS):
        ang = (k + 0.5) * math.tau / LAMPS
        plan.settle("lamp", MID + math.cos(ang) * LAMP_R, MID + math.sin(ang) * LAMP_R)
        if k in GAPS:
            continue
        ang = k * math.tau / LAMPS
        x, y = math.cos(ang), math.sin(ang)
        wide = abs(x) < abs(y)
        back = "back_" if (y if wide else x) > 0 else ""
        plan.settle("bench_%s%s" % (back, "r" if wide else "c"), MID + x * BENCH_R, MID + y * BENCH_R, 1 + wide, 2 - wide)
    for c0, r0 in RESTS:
        c, r = math.floor(c0), math.floor(r0)
        plan.stand("lantern", c, r)
        plan.stand("bench_r", c - 1, r - 5, 2, 1)
        plan.stand("bench_c", c - 5, r - 1, 1, 2)
    for c in (*range(18, 24), *range(40, 46)):
        plan.stand("bush_%d" % (c % 2), c, 4 if c in (23, 40) else 1)


def lawn(plan, c, r):
    return 0 < c < SIZE - 1 and 0 < r < SIZE - 1 and plan.kind(c, r).startswith("grass")


def hides(plan, c, r):
    if any(abs((u - c) - (v - r)) <= 2 and -6 <= (u - c) + (v - r) <= 0 for u, v in plan.shown):
        return True
    return any(not plan.kind(c - k + i, r - k + j).startswith("grass") for k in (1, 2, 3) for i, j in ((0, 0), (1, 0), (0, 1)) if c - k + i > 0 and r - k + j > 0)


def along(offset, step, start=0.0):
    ang, far, spots = start, LAKE_R + offset, []
    while ang < start + math.tau:
        spots.append((ang % math.tau, MID + math.cos(ang) * far, MID + math.sin(ang) * far))
        ang += step / far
    return spots


def furnish(plan):
    for ang, x, y in along(8.6, 9.0, 3.3):
        c, r = math.floor(x), math.floor(y)
        if c + r < 60 and lawn(plan, c, r) and plan.is_free(c, r, 1) and not hides(plan, c, r):
            plan.grown.append((c, r, 3.6))
            plan.stand("willow_%d" % (len(plan.grown) % 2), c, r)
    for n, (ang, x, y) in enumerate(along(7.7, 4.3, 0.1)):
        c, r = math.floor(x), math.floor(y)
        if lawn(plan, c, r) and plan.is_free(c, r, 1) and not hides(plan, c, r) and all(math.hypot(c - u, r - v) > gap for u, v, gap in plan.grown):
            plan.stand("cherry_%d" % (n % 3), c, r)
    shrubs = [(x / C32 - 1, y / C32 - 1) for name, x, y, _ in plan.things["furniture"] if name.startswith(("azalea", "bush"))]
    for n, (ang, x, y) in enumerate(along(6.8, 2.3, 0.9)):
        c, r = math.floor(x), math.floor(y)
        if lawn(plan, c, r) and plan.is_free(c, r, 1) and all(math.hypot(c - u, r - v) > 6 for u, v in shrubs):
            shrubs.append((c, r))
            plan.stand(("azalea_0", "bush_0", "azalea_1", "bush_1")[int(noise(n, 5, 2) * 4)], c, r)
    woods = []
    for r in range(1, SIZE - 1):
        for c in range(1, SIZE - 1):
            rim = min(c, r, SIZE - 1 - c, SIZE - 1 - r)
            woods.append((noise(c, r, 41) + (0 if rim < 4 else 0.35), c, r, rim))
    for score, c, r, rim in sorted(woods):
        if score > (0.9 if rim < 4 else 0.86) or not lawn(plan, c, r) or shore(c, r) > -7 or hides(plan, c, r) or trail(c + 0.5, r + 0.5) > -1:
            continue
        if any(math.hypot(c - u, r - v) < gap for u, v, gap in plan.grown) or not plan.is_free(c, r, 1):
            continue
        dice = noise(c, r, 43)
        name = "zelkova_%d" % (c % 2) if dice < 0.3 else "linden_%d" % (r % 2) if dice < 0.58 else "pine_%d" % (c % 2) if dice < 0.82 else "maple_0" if dice < 0.88 else "cherry_%d" % (c % 3)
        plan.grown.append((c, r, 3.6 if name.startswith(("zelkova", "cherry")) else 3.0))
        plan.stand(name, c, r)
    for r in range(1, SIZE - 1):
        for c in range(1, SIZE - 1):
            if lawn(plan, c, r) and plan.is_free(c, r) and shore(c, r) < -4 and trail(c + 0.5, r + 0.5) < -1 and noise(c, r, 47) < 0.05:
                plan.stand(("bush_0", "azalea_0", "boulder_0", "azalea_1", "bush_1", "boulder_2")[int(noise(c, r, 48) * 6)], c, r)


def adorn(plan):
    kinds = ("clover", "daisy", "violet", "tulip", "canola")
    pinks = [(x / C32 - 0.5, y / C32 - 0.5) for name, x, y, _ in plan.things["furniture"] if name.startswith("cherry")]
    for r in range(1, SIZE - 1):
        for c in range(1, SIZE - 1):
            if not plan.kind(c, r).startswith("grass"):
                if plan.kind(c, r).startswith("pave") and any(math.hypot(c - a, r - b) < 2.4 for a, b in pinks) and noise(c, r, 55) < 0.6:
                    plan.cells["floor_deco"][c, r] = "bloom_petal_%d" % (c % 2)
                continue
            if any(math.hypot(c - a, r - b) < 2.5 for a, b in pinks) and noise(c, r, 51) < 0.75:
                plan.cells["floor_deco"][c, r] = "bloom_petal_%d" % ((c + r) % 2)
                continue
            field = smooth(c / 5.5, r / 5.5, 61)
            if field > 0.6 and noise(c, r, 52) < 0.72:
                plan.cells["floor_deco"][c, r] = "bloom_%s_%d" % (kinds[int(smooth(c / 9, r / 9, 62) * 4.99)], c % 2)
            elif noise(c, r, 53) < 0.1:
                plan.cells["floor_deco"][c, r] = "bloom_clover_%d" % (c % 2)
    for n, (ang, x, y) in enumerate(along(-1.35, 1.5, 0.0)):
        c, r = x - 0.5, y - 0.5
        if abs(x - MID) < 2.6 or noise(n // 3, 1, 73) < 0.42:
            continue
        name = ("reeds_0", "reeds_1", "irises_0", "reeds_2", "irises_1")[int(noise(n, 2, 73) * 5)]
        plan.things["water_deco"].append((name, round((c + 1.5) * C32), round((r + 1.5) * C32), {}))
    spots = []
    for k in range(400):
        ang, far = noise(k, 1, 75) * math.tau, 0.36 + noise(k, 2, 75) * 0.5
        c, r = MID + math.cos(ang) * 17 * far, MID + math.sin(ang) * 17 * far
        if shore(c, r) < 2.4 or abs(c - MID) < 2.4 or max(abs(c - MID), abs(r - MID)) < 6.6 or smooth(c / 4, r / 4, 76) < 0.52:
            continue
        if all(math.hypot(c - u, r - v) > 1.25 for u, v in spots):
            spots.append((c, r))
    for k, (c, r) in enumerate(spots[:34]):
        plan.things["water_deco"].append(("pads_%d" % (k % 6), round((c + 1) * C32), round((r + 1) * C32), {}))


def solid(bodies, w, h):
    objects = []
    for i, body in enumerate(bodies):
        pts = corners(body, w, h)
        x, y = pts[0]
        objects.append({"id": i + 1, "name": "body", "type": "", "x": x, "y": y, "width": 0, "height": 0, "rotation": 0, "visible": True,
                        "polygon": [{"x": a - x, "y": b - y} for a, b in pts]})
    return {"objectgroup": {"type": "objectgroup", "name": "", "draworder": "index", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects}} if objects else {}


def listed(**values):
    kinds = {bool: "bool", int: "int", str: "string"}
    return [{"name": k, "type": kinds[type(v)], "value": v} for k, v in sorted(values.items()) if v is not None]


def tileset(kit):
    path = TILED / "park.tsj"
    known = {Path(t["image"]).stem: t["id"] for t in json.loads(path.read_text(encoding="utf-8"))["tiles"]} if path.exists() else {}
    fresh, tiles = max(known.values(), default=-1) + 1, []
    for piece in kit.pieces.values():
        name, img = piece["name"], piece["img"]
        if name not in known:
            known[name], fresh = fresh, fresh + 1
        outline = name + "_outline" if piece["near"] else None
        lit = [name + "_lit", *piece["lit"][1]] if piece["lit"] else None
        light = LIGHTS.get(name.removeprefix("park_"))
        leaves = [[name + part, *split(img, piece["bare"])[1]] for part in ("_twigs", "_leaves")] if piece["bare"] else None
        tiles.append({"id": known[name], "type": name, "image": "../out/park/%s.png" % name, "imagewidth": img.width, "imageheight": img.height,
                      "properties": listed(collides=bool(piece["bodies"]), near=piece["near"], outline=outline, lit=json.dumps(lit) if lit else None, trunk=name + "_trunk" if leaves else None, leaves=json.dumps(leaves) if leaves else None, light=json.dumps(light) if light else None, span=json.dumps(piece["span"]) if piece["span"] else None, veil=piece["veil"] or None, shadow=name.removeprefix("park_") in SHADED or None),
                      **solid(piece["bodies"], img.width, img.height)})
    tiles.sort(key=lambda t: t["id"])
    return dict(VERSION, type="tileset", name="park", columns=0, tilecount=len(tiles), margin=0, spacing=0, tilewidth=max(t["imagewidth"] for t in tiles),
                tileheight=max(t["imageheight"] for t in tiles), objectalignment="bottom", tiles=tiles), {name: k + 1 for name, k in known.items()}


ORDER = ("water", "sunken", "footing", "water_deco", "floor", "floor_deco", "floor_things", "walls", "furniture", "front_walls", "roofs")


def tiled(plan, gids):
    wide, layers, fresh = SIZE + 1, [], 1
    for n, name in enumerate(ORDER):
        layer = {"id": n + 1, "name": name, "x": 0, "y": 0, "opacity": 1, "visible": True}
        if name in plan.cells:
            data = [0] * (wide * wide)
            for (c, r), piece in plan.cells[name].items():
                data[r * wide + c] = gids["park_" + piece]
            layers.append({**layer, "type": "tilelayer", "width": wide, "height": wide, "data": data})
            continue
        sort, objects = name == "furniture", []
        for piece, x, y, role in sorted(plan.things[name], key=lambda q: q[1] + q[2]) if name != "floor_things" else plan.things[name]:
            img = plan.kit.pieces[piece]["img"]
            objects.append({"id": fresh, "name": "park_" + piece, "type": "", "gid": gids["park_" + piece], "x": x, "y": y, "width": img.width, "height": img.height,
                            "rotation": 0, "visible": True, **({"properties": listed(**role)} if role else {})})
            fresh += 1
        layers.append({**layer, "type": "objectgroup", "draworder": "topdown" if sort else "index", "objects": objects})
    return dict(VERSION, type="map", orientation="isometric", renderorder="right-down", infinite=False, compressionlevel=-1, width=wide, height=wide, tilewidth=64, tileheight=32,
                backgroundcolor="#2e2e30", nextlayerid=len(layers) + 1, nextobjectid=fresh, properties=listed(name=NAME, outdoor=True), tilesets=[{"firstgid": 1, "source": "park.tsj"}], layers=layers)


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace('{"id":', '\n{"id":') + "\n", encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    kit = draw()
    plan = Plan(kit)
    lay(plan)
    build(plan)
    furnish(plan)
    adorn(plan)
    for old in OUT.glob("*.png"):
        old.unlink()
    for piece in kit.pieces.values():
        piece["img"].save(OUT / (piece["name"] + ".png"))
        if piece["lit"]:
            piece["lit"][0].save(OUT / (piece["name"] + "_lit.png"))
        if piece["bare"]:
            for part, img in split(piece["img"], piece["bare"])[0].items():
                img.save(OUT / ("%s_%s.png" % (piece["name"], part)))
        if piece["near"]:
            trace(piece["img"]).save(LINES / (piece["name"] + "_outline.png"))
    data, gids = tileset(kit)
    dump(TILED / "park.tsj", data)
    path = TILED / "park.tmj"
    if path.exists() and "--map" not in sys.argv:
        print("kept %s" % path.name)
    else:
        dump(path, tiled(plan, gids))
        print("wrote %s" % path.name)
    print(len(kit.pieces), "pieces", {k: len(v) for k, v in {**plan.cells, **plan.things}.items()}, "bridge", NORTH, SOUTH)


if __name__ == "__main__":
    main()
