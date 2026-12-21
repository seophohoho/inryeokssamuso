import math

from PIL import Image

from character import DIRECTIONS, FOOT, FRAMES, H, LIGHT, SOFT, TILT, W, cells, facing, pose
from hair import around, between, bodies, joined, specks, tidy
from palette import PALETTE

CLOTH = {
    "cobalt": ("B0", "A1", "A2", "A3"),
    "violet": ("B0", "U1", "U2", "C2"),
    "leaf": ("V0", "V1", "N1", "N2"),
    "oat": ("S3", "E1", "E2", "E3"),
    "butter": ("G2", "G3", "F3", "F4"),
    "ink": ("B0", "B1", "C1", "C2"),
    "linen": ("P1", "P2", "P3", "F4"),
    "tan": ("T1", "T3", "T4", "T5"),
    "leather": ("W0", "W2", "W3", "W4"),
    "bark": ("W0", "W1", "W2", "W3"),
    "red": ("R0", "R1", "R2", "R3"),
    "rose": ("R1", "R2", "R3", "R4"),
    "navy": ("B0", "B0", "B1", "B2"),
    "sky": ("B0", "B1", "B2", "B2"),
    "green": ("V0", "V1", "V2", "V3"),
    "steel": ("S1", "S2", "S3", "S4"),
    "ash": ("S2", "S3", "S4", "S4"),
    "plate": ("S1", "S2", "S4", "P3"),
    "mustard": ("W3", "G2", "G3", "G3"),
    "coal": ("OUT", "S0", "S1", "S2"),
    "gold": ("W3", "G2", "G3", "F3"),
    "white": ("P2", "P3", "F4", "F4"),
    "orange": ("R2", "F1", "F2", "F2"),
    "light": ("B1", "B2", "L1", "L2"),
    "pink": ("Q1", "Q1", "Q2", "Q2"),
    "snow": ("L1", "L2", "L3", "L3"),
    "camel": ("T2", "T4", "T5", "W6"),
}
LIMB = 20
CUT = 0.5
LIFT = {"cape": 1.2}


class Spot:
    def __init__(self, part, x, y, z, along, px, neck, core):
        self.part, self.x, self.y, self.z, self.along, self.px = part, x, y, z, along, px
        self.rim = math.hypot(x, y * 1.1) - neck
        self.turn = math.atan2(x, y)
        self.front = y > 0
        self.arm = part[:3] == "arm"
        self.leg = part[:3] == "leg"
        self.side = int(part[3:]) if self.leg else 0
        self.foot = self.leg and along >= 1
        self.out, self.fore, self.rise = (x - core[0]) * self.side, y - core[1], z - core[2]

    def band(self, low, high):
        return low <= self.z < high

    def collar(self, wide):
        return self.z > 24.6 and self.rim < wide

    def notch(self, bottom, slope):
        return self.front and abs(self.x) < (self.z - bottom) * slope

    def line(self):
        return self.front and 0 < self.x < 1.05


class Garment:
    smooth = False

    def __init__(self, name, paint, grow=0.6, sleeve=1.0, cuff=((0, 0.6), (1, 0.6)), hem=(12.8, 0.6, 0.6), top=0, extra=(), shaped=True):
        self.name, self.paint = name, paint
        self.grow, self.sleeve, self.cuff, self.hem, self.top, self.extra = grow, sleeve, cuff, hem, top, extra
        self.shaped = shaped

    def solids(self, frame, figure):
        parts, drop = pose(frame, figure)
        out, count = [], {}
        slack = min(1, max(0, (self.grow - 0.6) / 0.6))
        for (x, y, z), radii, part in parts:
            at = count[part] = count.get(part, -1) + 1
            if part == "body":
                if not x and z + drop < 23.8:
                    radii = tuple(r + max(0, full - r) * slack for r, full in zip(radii, figure["drape"])) + radii[2:]
                out.append(((x, y, z + drop), tuple(r + self.grow for r in radii), part, 0))
            elif part[:3] == "arm" and at / LIMB <= self.sleeve:
                grow = between(self.cuff, at / LIMB)
                out.append(((x, y, z + drop), tuple(r + grow for r in radii), part, at / LIMB))
        low, wide, deep = self.hem
        _, w, d = figure["torso"][0]
        w0, d0 = figure["torso"][1][1:]
        steps = max(2, math.ceil((16 - low) / 0.6))
        for k in range(steps + 1):
            t = k / steps
            out.append(((0, 0, 16 + (low + 0.5 - 16) * t), (max(w, w0) + self.grow + (wide - self.grow) * t, max(d, d0) + self.grow + (deep - self.grow) * t, 1.4), "body", 0))
        return out + [(c, r, part, 0) for c, r, part in self.extra], drop, {}

    def look(self, spot):
        if spot.part == "body" and (spot.z < self.hem[0] or spot.z > 26.4 + self.top and spot.rim < 0.5):
            return None
        return self.paint(spot)


class Bottom(Garment):
    def __init__(self, name, paint, waist=18.2, grow=0.35, leg=0.94, cuff=((0, 0.35), (1, 0.5)), skirt=()):
        super().__init__(name, paint, grow=grow)
        self.waist, self.leg, self.cuff, self.skirt = waist, leg, cuff, skirt

    def solids(self, frame, figure):
        parts, drop = pose(frame, figure)
        out, limbs, count, ends, last = [], [], {}, {}, {}
        for (x, y, z), radii, part in parts:
            at = count[part] = count.get(part, -1) + 1
            z += drop
            if part == "body" and z < self.waist + 3:
                out.append(((x, y, z), tuple(r + self.grow for r in radii), part, 0))
            elif part[:3] == "leg" and at < LIMB:
                limbs.append(((x, y, z), radii[0]))
                if at / LIMB <= self.leg:
                    grow = between(self.cuff, at / LIMB)
                    out.append(((x, y, z), tuple(r + grow for r in radii), part, at / LIMB))
                    if (x, y, z) != last.get(part):
                        ends[part] = (x, y, z), tuple(p - q for p, q in zip((x, y, z), last.get(part, (x, y, z + 1))))
                        last[part] = x, y, z
        if self.skirt:
            hem, back, front, z = self.skirt[0][0], 0, 0, self.waist
            while z > hem:
                wide, deep = (between([(row[0], row[k]) for row in self.skirt], z) for k in (1, 2))
                near = [(y - r - 0.8, y + r + 0.8) for (_, y, high), r in limbs if abs(high - z) < 1]
                back, front = min([back, -deep] + [a for a, _ in near]), max([front, deep] + [b for _, b in near])
                out.append(((0, (back + front) / 2, z), (wide, (front - back) / 2, 1.4), "skirt", 0))
                z -= 0.5
            out += [(c, (r + 0.6,) * 3, "skirt", 0) for c, r in limbs if c[2] > hem]
        return out, drop, ends

    def look(self, spot):
        if spot.z > self.waist or spot.part == "skirt" and spot.z < self.skirt[0][0]:
            return None
        return self.paint(spot)


class Shoe(Garment):
    smooth = True

    def __init__(self, name, paint, shaft=0.9, grow=0.35, flare=0.0, toe=()):
        super().__init__(name, paint, grow=grow)
        self.shaft, self.flare, self.toe = shaft, flare, toe

    def solids(self, frame, figure):
        parts, drop = pose(frame, figure)
        out, count, ends, last = [], {}, {}, {}
        for (x, y, z), radii, part in parts:
            at = count[part] = count.get(part, -1) + 1
            along, spot = at / LIMB, (x, y, z + drop)
            if part[:3] != "leg" or along < self.shaft:
                last[part] = spot
                continue
            if at < LIMB:
                grow = self.grow + self.flare * (1 - along) / (1 - self.shaft)
                out.append((spot, tuple(r + grow for r in radii), part, along))
                if part not in ends:
                    ends[part] = spot, tuple(p - q for p, q in zip(last[part], spot))
            else:
                out.append((spot, tuple(r + self.grow for r in radii), part, 1))
                out += [((x + dx * int(part[3:]), y + dy, z + drop + dz), r, part, 1) for (dx, dy, dz), r in self.toe]
        return out, drop, ends

    def look(self, spot):
        return self.paint(spot)


def past(end, point):
    spot, way = end
    return sum((p - q) * w for p, q, w in zip(point, spot, way)) > CUT * math.hypot(*way)


def trace(garment, solids, right, ahead, drop, neck, ends):
    depth, normal, owner, cloth, swell = {}, {}, {}, {}, {}
    for (cx, cy, cz), (rx, ry, rz), part, along in solids:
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
                near = t + gy + LIFT.get(part, 0)
                if near <= depth.get((x, y), -1e9):
                    continue
                n = [p + t * q for p, q in zip(o, d)]
                point = cx + n[0] * rx, cy + n[1] * ry, cz + n[2] * rz
                found = garment.look(Spot(part, *point, along, x, neck, (cx, cy, cz)))
                if not found or part in ends and past(ends[part], point):
                    continue
                n = [p / r for p, r in zip(n, (rx, ry, rz))]
                world = (n[0] * right[0] + n[1] * ahead[0], n[0] * right[1] + n[1] * ahead[1], n[2])
                size = math.sqrt(sum(p * p for p in world))
                depth[x, y], owner[x, y], cloth[x, y] = near, part, found
                normal[x, y] = tuple(p / size for p in world)
                swell[x, y] = abs(u) if part == "body" and cx else None
    return depth, normal, owner, cloth, swell


def draw(garment, figure, body, direction, frame):
    right, ahead = facing(direction)
    solids, drop, ends = garment.solids(frame, figure)
    depth, normal, owner, cloth, swell = trace(garment, solids, right, ahead, drop, figure["neck"], ends)
    skin, limbs = body
    seen = {q for q, d in depth.items() if d > skin.get(q, -1e9) - 0.2 or owner[q] == "skirt" and limbs[q][:3] == "leg"}
    if garment.smooth:
        seen -= {(x, y) for x, y in seen - set(skin) if sum(q in seen or q in skin for q in around(x, y)) < 2}
    left = set(seen)
    while left:
        patch = joined(left, min(left))
        left -= patch
        if len(patch) < 3:
            seen -= patch
    level = {}
    for x, y in seen:
        total = [0, 0, 0]
        for dx, dy, weight in SOFT:
            q = (x + dx, y + dy)
            if q in seen and owner[q] == owner[x, y] and abs(depth[q] - depth[x, y]) < 4:
                total = [a + b * weight for a, b in zip(total, normal[q])]
        light = sum(p * q for p, q in zip(total, LIGHT)) / math.sqrt(sum(p * p for p in total))
        level[x, y] = sum(light > step for step in (-0.08, 0.34, 0.88))
    level = tidy(level)
    crease = {(x, y) for x, y in seen if any(q in seen and owner[q] != owner[x, y] and depth[q] - depth[x, y] > 0.7 for q in around(x, y))}
    crease = {(x, y) for x, y in crease if any((x + u, y + v) in crease for u in (-1, 0, 1) for v in (-1, 0, 1) if u or v)}
    hem = {(x, y) for x, y in seen if (x, y + 1) not in seen and (x, y + 1) in skin}
    seam = {(x, y) for x, y in seen if owner[x, y][:3] == "leg" and owner.get((x - 1, y), "")[:3] == "leg" and (x - 1, y) in seen and owner[x - 1, y] != owner[x, y]}
    under = {(x, y + 1) for (x, y), side in swell.items() if garment.shaped and side is not None and side < 1.5 and owner.get((x, y + 1)) == "body" and swell[x, y + 1] is None} & seen
    for q in crease | hem | under:
        level[q] -= 1
    for q in seam:
        level[q] = -9
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    rim = {p for q in seen for p in around(*q)}
    solid = set(skin)
    edge = solid | {p for q in solid for p in around(*q)}
    for q in (rim - seen - solid) | (specks(edge | seen | rim) - specks(edge)):
        px[q] = PALETTE["OUT"] + (255,)
    for q in seen:
        name, shift = cloth[q]
        px[q] = PALETTE[CLOTH[name][max(0, min(3, level[q] + shift))]] + (255,)
    return img


def sheet(garment, figure, known):
    out = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for i, j, d, f in cells():
        out.paste(draw(garment, figure, known[d, f][0], d, f), (i * W, j * H))
    return out


def build(kind, garments, figure):
    known = bodies(figure)
    return [(sheet(g, figure, known), {"name": g.name, "body": figure["name"], "file": "out/characters/%s/%s.png" % (kind, g.name)}) for g in garments]
