import math
import sys

import numpy as np
from PIL import Image

from gacha_show import Art
from palette import PALETTE

W, H = 320, 400
OX, OY = 140, 255
FAR = 300.0
SHOULDER = np.array([76.0, -16.0, -2.0])
UPPER, FORE = 76.0, 66.0
PIVOT = np.array([0.0, 30.0, 0.0])
SKIN, HAIR, COAT, LINEN, HAND, PACK = range(6)
RAMPS = {
    "skin": ("K1", "K2", "K3", "K4"),
    "hair": ("W0", "W1", "W2", "W3"),
    "coat": ("V0", "V1", "V2", "V3"),
    "linen": ("L1", "L2", "L3", "L3"),
    "tie": ("K0", "K1", "F1", "F1"),
    "pack": ("W4", "W5", "W6", "O1"),
}
STEPS = (-0.06, 0.3, 0.68)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


CAM = rx(math.radians(-5)) @ ry(math.radians(-34))
SUN = unit((-0.6, 0.6, 0.53)) @ CAM
EYE = np.array([0.0, 0.0, 1.0]) @ CAM
RIM = unit((0.8, 0.25, -0.55)) @ CAM


def norm(v):
    return np.sqrt((v * v).sum(axis=1))


def ellipsoid(p, c, r):
    q = p - np.asarray(c, float)
    r = np.asarray(r, float)
    k0 = norm(q / r)
    k1 = norm(q / (r * r))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def capsule(p, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pa, ba = p - a, b - a
    h = np.clip(pa @ ba / (ba @ ba), 0, 1)
    return norm(pa - h[:, None] * ba) - (ra + ((ra if rb is None else rb) - ra) * h)


def slab(p, c, axes, half):
    q = np.abs((p - c) @ axes) - half
    return norm(np.maximum(q, 0)) + np.minimum(q.max(axis=1), 0)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def head(q):
    d = ellipsoid(q, (0, 96, 4), (45, 52, 50))
    d = smin(d, ellipsoid(q, (0, 66, 14), (38, 40, 40)), 12)
    d = smin(d, ellipsoid(q, (0, 41, 25), (20, 16, 18)), 10)
    d = smin(d, ellipsoid(q, (0, 72, 51), (8, 15, 12)), 5)
    d = smin(d, ellipsoid(q, (0, 94, 41), (34, 6, 10)), 6)
    ears = np.minimum(ellipsoid(q, (45, 78, 0), (6, 14, 9)), ellipsoid(q, (-45, 78, 0), (6, 14, 9)))
    return np.minimum(d, ears)


def hair(q):
    shell = ellipsoid(q, (0, 101, -3), (51, 57, 58))
    x, z = q[:, 0], q[:, 2]
    front = 99 + 15 * np.clip(z / 40, 0, 1) + 7 * x / 45 + 2.5 * np.sin(x * 0.55)
    line = np.where(z >= 0, front, np.maximum(54, 99 + 45 * z / 45))
    line = np.where((z > 6) & (z < 24) & (np.abs(x) > 34), 82, line)
    tuft = ellipsoid(q, (10, 121, 36), (30, 10, 15))
    return smin(np.maximum(shell, line - q[:, 1]), tuft, 5)


class Pose:
    def __init__(self, u, f, turn=(0, 0), hand=True, pack=None, bump=None, lift=0.0, gaze=(0, 0)):
        self.u, self.f = unit(u), unit(f)
        self.turn, self.hand, self.pack, self.bump, self.lift, self.gaze = turn, hand, pack, bump, lift, gaze
        self.skull = ry(math.radians(turn[0])) @ rx(math.radians(turn[1]))
        self.sh = SHOULDER + (0, lift, 0)
        self.el = self.sh + UPPER * self.u
        self.wr = self.el + FORE * self.f
        if pack is not None:
            up = unit(pack)
            out = unit(EYE - (EYE @ up) * up)
            self.axes = np.stack([np.cross(up, out), up, out], axis=1)
            self.at = self.wr + self.f * 14 + up * 30 + out * 4

    def parts(self, p):
        q = (p - PIVOT) @ self.skull + PIVOT
        face = head(q)
        neck = capsule(p, (0, 0, -4), (0, 46, 2), 21)
        chest = ellipsoid(p, (0, -80, 0), (84, 106, 50))
        yoke = capsule(p, (-72, -17, -4), (72, -17 + self.lift, -4), 30)
        torso = smin(smin(chest, yoke, 22), capsule(p, (-78, -22, -4), (-90, -150, 6), 27, 24), 10)
        flap = np.full(len(p), 1e3)
        if self.bump is not None:
            flap = ellipsoid(p, self.bump[:3], (33 * self.bump[3], 40, 17))
        reach = 10 if self.hand else -6
        sleeve = smin(capsule(p, self.sh, self.el, 27, 23), capsule(p, self.el, self.wr - self.f * reach, 23, 19), 5)
        collar = capsule(p, (0, -9, 1), (0, 10, 3), 26)
        far = np.full(len(p), 1e3)
        cuff, fist, pack = far, far, far
        if self.hand:
            cuff = capsule(p, self.wr - self.f * 12, self.wr - self.f * 2, 19.5)
            side = unit(np.cross(self.f, EYE))
            fist = np.minimum(capsule(p, self.wr, self.wr + self.f * 20, 12, 13), ellipsoid(p, self.wr + self.f * 12 + side * 11 + EYE * 5, (6, 9, 7)))
        if self.pack is not None:
            pack = slab(p, self.at, self.axes, (29, 41, 1.6))
        return {"face": face, "neck": neck, "hair": hair(q), "torso": torso, "flap": flap, "sleeve": sleeve, "collar": collar, "cuff": cuff, "fist": fist, "pack": pack, "q": q}

    def groups(self, p):
        d = self.parts(p)
        return np.stack([smin(d["face"], d["neck"], 6), d["hair"], np.minimum(np.minimum(d["torso"], d["flap"]), d["sleeve"]), np.minimum(d["collar"], d["cuff"]), d["fist"], d["pack"]])

    def near(self, p):
        return self.groups(p).min(axis=0)


def march(pose, o, d, far, steps, close):
    t = np.zeros(len(o))
    hit = np.zeros(len(o), bool)
    live = np.arange(len(o))
    for _ in range(steps):
        if not len(live):
            break
        dist = pose.near(o[live] + d * t[live, None])
        done = dist < close
        hit[live[done]] = True
        t[live] += np.maximum(dist, close) * 0.85
        live = live[~done & (t[live] < far)]
    return t, hit


def paint(pose, p, parts, lit):
    q = parts["q"]
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    group = pose.groups(p).argmin(axis=0)
    kind = np.array(["skin", "hair", "coat", "linen", "skin", "pack"], dtype=object)[group]
    mark = np.full(len(p), None, dtype=object)
    zone = group.astype(float)

    panel = (group == COAT) & (parts["flap"] < np.minimum(parts["torso"], parts["sleeve"]))
    chest = (group == COAT) & (parts["torso"] <= parts["sleeve"] + 0.5) & (z > 0) & ~panel
    vee = 30 * np.clip(1 + (y + 4) / 116, 0, 1)
    knot = np.where(y > -22, 8.5, 5 + 3.5 * np.clip((-22 - y) / 90, 0, 1))
    tie = chest & (np.abs(x) < np.minimum(knot, vee + 1)) & (y < -5)
    shirt = chest & (np.abs(x) < vee) & ~tie
    lapel = chest & ~shirt & ~tie & (np.abs(x) < vee + 17 * np.clip(1 + (y + 4) / 116, 0.3, 1)) & (y > -122)
    kind[tie], kind[shirt] = "tie", "linen"
    zone[tie], zone[shirt], zone[lapel] = 6.1, 6.2, 6.3
    zone[(group == COAT) & (parts["torso"] > parts["sleeve"] + 0.5)] = 6.4
    zone[panel] = 6.5
    stripe = tie & (np.mod(x * 1.2 + y, 10) < 2.4)
    seam = chest & (y <= -122) & (np.abs(x - 1) < 0.9)
    button = chest & ((x - 7) ** 2 + (y + 136) ** 2 < 9)
    mark[seam | button] = "V0"

    skull = (group == SKIN) & (parts["face"] <= parts["neck"]) & (q[:, 2] > 6)
    gx, gy = pose.gaze
    for side in (-1, 1):
        ex, ey = q[:, 0] - side * 17, q[:, 1] - 84
        white = skull & ((ex / 8.5) ** 2 + (ey / 3.4) ** 2 < 1)
        mark[white] = np.where(lit[white] > STEPS[0], "L3", "L2")
        mark[white & (((ex - gx) / 3.4) ** 2 + ((ey - gy) / 3.8) ** 2 < 1)] = "W0"
        mark[skull & (np.abs(ex) < 10) & (ey > 1.6) & (ey < 4.2 - np.abs(ex) * 0.12)] = "OUT"
        ax, ay, bx, by = side * 6.0, 90.5, side * 30.0, 96.5
        h = np.clip(((q[:, 0] - ax) * (bx - ax) + (q[:, 1] - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        mark[skull & (np.hypot(q[:, 0] - ax - h * (bx - ax), q[:, 1] - ay - h * (by - ay)) < 2.3)] = "W0"
    mark[skull & (np.abs(q[:, 0]) < 12) & (np.abs(q[:, 1] - 52 + q[:, 0] ** 2 * 0.012) < 1.1)] = "K0"

    if pose.pack is not None:
        a, b = (p - pose.at) @ pose.axes[:, 0], (p - pose.at) @ pose.axes[:, 1]
        face = group == PACK
        mark[face & (np.abs(b - 30 + np.abs(a) * 0.16) < 0.8)] = "W4"
        mark[face & (np.abs(a) < 20) & (b > -22) & (b < -2)] = "E3"
        mark[face & (np.hypot(a, b - 27) < 3.2)] = "R2"

    level = np.searchsorted(STEPS, lit)
    tone = np.array([RAMPS[name][step] for name, step in zip(kind, np.where(stripe, np.maximum(level - 1, 0), level))], dtype=object)
    return np.where(mark == None, tone, mark), zone, group


def render(pose):
    jj, ii = np.mgrid[0:H, 0:W]
    o = np.stack([ii.ravel() + 0.5 - OX, OY - jj.ravel() - 0.5, np.full(W * H, FAR)], axis=1) @ CAM
    d = np.array([0.0, 0.0, -1.0]) @ CAM
    t, hit = march(pose, o, d, FAR * 2, 90, 0.2)
    p = o[hit] + d * t[hit, None]
    e = 0.6
    n = np.stack([pose.near(p + s) - pose.near(p - s) for s in np.eye(3) * e], axis=1)
    n /= np.maximum(norm(n), 1e-6)[:, None]
    _, dark = march(pose, p + n * 2.0, SUN, 200, 40, 0.15)
    lit = np.where(dark, -1.0, n @ SUN)
    lit = np.where((lit < STEPS[0]) & (n @ RIM > 0.8), STEPS[0] + 0.01, lit)
    tone, zone, group = paint(pose, p, pose.parts(p), lit)

    ink = np.full(W * H, None, dtype=object)
    ink[hit] = tone
    ink = ink.reshape(H, W)
    depth = np.full(W * H, np.inf)
    depth[hit] = t[hit]
    depth = depth.reshape(H, W)
    area = np.full(W * H, -1.0)
    area[hit] = zone
    area = area.reshape(H, W)
    solid = hit.reshape(H, W)
    edge = np.zeros((H, W), bool)
    crease = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        other = np.roll(solid, (dy, dx), axis=(0, 1))
        gap = np.roll(depth, (dy, dx), axis=(0, 1)) - depth
        differs = np.roll(area, (dy, dx), axis=(0, 1)) != area
        edge |= solid & (~other | (differs & (gap > 5)))
        crease |= solid & other & ((~differs & (gap > 7)) | (differs & (np.abs(gap) <= 5) & (dy + dx > 0)))
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = False
    ink[crease & ~edge] = np.where(np.isin(area[crease & ~edge], (COAT, 6.3, 6.4, 6.5)), "V0", np.where(area[crease & ~edge] == HAIR, "W0", np.where(area[crease & ~edge] == PACK, "W3", "K0")))
    ink[edge] = "OUT"
    return Art(W, H, list(ink.ravel()))


def mix(a, b, s):
    return tuple(x + (y - x) * s for x, y in zip(a, b))


REACH = {"u": (-0.22, -0.86, 0.46), "f": (-0.95, 0.08, 0.12), "turn": (0, 13), "gaze": (-1.5, -1.6), "lift": 0, "up": (-0.6, 0.6, 0.5)}
PULL = {"u": (-0.1, -0.9, 0.42), "f": (-0.62, 0.5, 0.6), "turn": (4, 8), "gaze": (-1, -1), "lift": 1, "up": (-0.45, 0.85, 0.25)}
ABOVE = {"u": (0.34, 0.9, 0.26), "f": (-0.14, 0.98, 0.12), "turn": (16, -15), "gaze": (1.2, 1.4), "lift": 7, "up": (0.02, 1, 0)}
PAST = {"u": (0.24, 0.96, 0.16), "f": (-0.06, 1.0, 0.04), "turn": (18, -18), "gaze": (1.2, 1.6), "lift": 10, "up": (-0.03, 1, 0)}


def searching(n):
    turn = n * math.pi / 3
    f = (REACH["f"][0] - 0.03 * math.cos(turn), REACH["f"][1] + 0.07 * math.sin(turn), REACH["f"][2])
    bump = (-40 + 4 * math.cos(turn), -78 + 3 * math.sin(turn), 50, 1 + 0.08 * math.sin(turn * 2))
    return Pose(REACH["u"], f, REACH["turn"], False, None, bump, 0, REACH["gaze"])


def between(a, b, s, holding=True):
    blend = {key: mix(a[key], b[key], s) if isinstance(a[key], tuple) else a[key] + (b[key] - a[key]) * s for key in a}
    return Pose(blend["u"], blend["f"], blend["turn"], True, blend["up"] if holding else None, None, blend["lift"], blend["gaze"])


def swing(s):
    return between(REACH, PULL, s / 0.3) if s < 0.3 else between(PULL, ABOVE, (s - 0.3) / 0.7)


def plays():
    search = [(render(searching(n)), 105) for n in range(6)]
    dig = lambda deep, span: (render(Pose(REACH["u"], (REACH["f"][0], REACH["f"][1] - deep, REACH["f"][2]), (0, 13 + deep * 30), False, None, (-42, -80 - deep * 30, 50, 1.1), -deep * 14, REACH["gaze"])), span)
    rise = [dig(0.06, 80), dig(0.1, 90)]
    for n in range(1, 8):
        rise.append((render(swing(1 - (1 - n / 7) ** 3)), 40))
    rise.append((render(between(ABOVE, PAST, 1)), 50))
    rise.append((render(between(ABOVE, PAST, 0.35)), 60))
    rise.append((render(between(ABOVE, PAST, 0)), 520))
    return {"guide_search": search, "guide_raise": rise}


def main():
    picks = [searching(0), searching(2), swing(0.3), between(ABOVE, PAST, 0)]
    sheet = Image.new("RGB", (W * len(picks), H), PALETTE["OUT"])
    for n, pose in enumerate(picks):
        sheet.paste(render(pose).image().convert("RGB"), (n * W, 0))
    sheet.save(sys.argv[1])


if __name__ == "__main__":
    main()
