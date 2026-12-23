import json
import math
import sys
from bisect import bisect
from pathlib import Path

from PIL import Image

from gacha_show import Art, film, lit, strip
from guide3d import H as GH, W as GW, plays as guide_plays
from iso import h2
from palette import PALETTE, shift

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "scout_show"
PREVIEW = ROOT / "preview"
NAME = "scout_show"

GUIDE = (205, 40)
SUN = (-0.52, -0.5, 0.69)
SKIN = (("K1", "K2", "K3", "K4"), (0.1, 0.34, 0.585))
CLOTH = (("V0", "V1", "V2", "V3"), (0.16, 0.52, 0.935))
LINEN = (("L1", "L2", "L3"), (0.3, 0.55))


class Mask:
    def __init__(self, w=GW, h=GH):
        self.w, self.h = w, h
        self.on = bytearray(w * h)

    def put(self, x, y, tone=1):
        if tone and 0 <= x < self.w and 0 <= y < self.h:
            self.on[y * self.w + x] = 1

    def has(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.on[y * self.w + x] == 1

    def box(self):
        xs = [i % self.w for i, v in enumerate(self.on) if v]
        ys = [i // self.w for i, v in enumerate(self.on) if v]
        return (min(xs), min(ys), max(xs) + 1, max(ys) + 1) if xs else None


def fill(art, points, tone=1):
    ys = [p[1] for p in points]
    for y in range(math.floor(min(ys)), math.ceil(max(ys))):
        cy = y + 0.5
        cuts = []
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if ay <= cy < by or by <= cy < ay:
                cuts.append(ax + (cy - ay) * (bx - ax) / (by - ay))
        cuts.sort()
        for left, right in zip(cuts[::2], cuts[1::2]):
            for x in range(math.ceil(left - 0.5), math.floor(right - 0.5) + 1):
                art.put(x, y, tone(x, y) if callable(tone) else tone)


def limb(art, a, b, ra, rb, tone=1):
    (ax, ay), (bx, by) = a, b
    long = (bx - ax) ** 2 + (by - ay) ** 2 or 1
    r = max(ra, rb)
    for y in range(math.floor(min(ay, by) - r), math.ceil(max(ay, by) + r)):
        for x in range(math.floor(min(ax, bx) - r), math.ceil(max(ax, bx) + r)):
            px, py = x + 0.5, y + 0.5
            t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / long))
            wide = ra + (rb - ra) * t
            if math.hypot(px - ax - (bx - ax) * t, py - ay - (by - ay) * t) < wide:
                art.put(x, y, tone(x, y) if callable(tone) else tone)


def oval(art, cx, cy, rx, ry, tone=1):
    for y in range(math.floor(cy - ry), math.ceil(cy + ry)):
        for x in range(math.floor(cx - rx), math.ceil(cx + rx)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 < 1:
                art.put(x, y, tone(x, y) if callable(tone) else tone)


def stroke(art, a, b, tone, wide=1.0):
    limb(art, a, b, wide / 2 + 0.01, wide / 2 + 0.01, tone)


def blur(row, r):
    n, win = len(row), 2 * r + 1
    out = [0.0] * n
    acc = sum(row[:r + 1])
    for i in range(n):
        out[i] = acc / win
        if i + r + 1 < n:
            acc += row[i + r + 1]
        if i - r >= 0:
            acc -= row[i - r]
    return out


def soften(mask, r):
    x0, y0, x1, y1 = mask.box()
    x0, y0, x1, y1 = max(0, x0 - 2), max(0, y0 - 2), min(mask.w, x1 + 2), min(mask.h, y1 + 2)
    pad = r * 2
    rows = [[0.0] * pad + [float(mask.on[y * mask.w + x]) for x in range(x0, x1)] + [0.0] * pad for y in range(y0, y1)]
    wide = len(rows[0])
    rows = [[0.0] * wide for _ in range(pad)] + rows + [[0.0] * wide for _ in range(pad)]
    for _ in range(3):
        rows = [blur(row, r) for row in rows]
        rows = [list(col) for col in zip(*[blur(list(col), r) for col in zip(*rows)])]
    return (x0 - pad, y0 - pad), rows


def glow(mask, r, depth, look, bump=None, sun=SUN):
    ramp, cuts = look
    art = Art(mask.w, mask.h)
    if not mask.box():
        return art
    (x0, y0), z = soften(mask, r)
    for j in range(1, len(z) - 1):
        y = y0 + j
        if not 0 <= y < mask.h:
            continue
        for i in range(1, len(z[0]) - 1):
            x = x0 + i
            if not mask.has(x, y):
                continue
            gx = (z[j][i + 1] - z[j][i - 1]) * 0.5 * depth
            gy = (z[j + 1][i] - z[j - 1][i]) * 0.5 * depth
            if bump:
                gx += (bump(x + 1, y) - bump(x - 1, y)) * 0.5
                gy += (bump(x, y + 1) - bump(x, y - 1)) * 0.5
            k = (-gx * sun[0] - gy * sun[1] + sun[2]) / math.sqrt(gx * gx + gy * gy + 1)
            art.put(x, y, ramp[bisect(cuts, k)])
    return art


def edge(art, tone="OUT", inside=None):
    src = art.ink[:]
    for y in range(art.h):
        for x in range(art.w):
            if not src[y * art.w + x]:
                continue
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if not (0 <= x + i < art.w and 0 <= y + j < art.h) or not src[(y + j) * art.w + x + i]:
                    if 0 <= x + i < art.w and 0 <= y + j < art.h or inside:
                        art.ink[y * art.w + x] = tone
                    break
    return art


def crease(art, a, b, tone, bow=2.0, steps=40):
    (ax, ay), (bx, by) = a, b
    for k in range(steps + 1):
        t = k / steps
        art.put(round(ax + (bx - ax) * t), round(ay + (by - ay) * t + math.sin(t * math.pi) * bow), tone)


def attach(art, part, mask, under, loose, seam="V0", rim="OUT"):
    art.over(part)
    for y in range(mask.h):
        for x in range(mask.w):
            if not mask.on[y * mask.w + x]:
                continue
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if mask.has(x + i, y + j) or not (0 <= x + i < mask.w and 0 <= y + j < mask.h):
                    continue
                if not under.has(x + i, y + j):
                    art.put(x, y, rim)
                elif not loose(x, y):
                    art.put(x, y, seam)
                break
    return art


def quad(art, origin, across, down, w, h, tone):
    (ox, oy), (ux, uy), (vx, vy) = origin, across, down
    det = ux * vy - uy * vx
    xs = (ox, ox + ux, ox + vx, ox + ux + vx)
    ys = (oy, oy + uy, oy + vy, oy + uy + vy)
    for y in range(math.floor(min(ys)), math.ceil(max(ys))):
        for x in range(math.floor(min(xs)), math.ceil(max(xs))):
            px, py = x + 0.5 - ox, y + 0.5 - oy
            a, b = (px * vy - py * vx) / det, (ux * py - uy * px) / det
            if 0 <= a < 1 and 0 <= b < 1:
                art.put(x, y, tone(int(a * w), int(b * h)))


def packet(w, h, sealed=True):
    strip, fold = round(h * 0.13), round(h * 0.31)
    dash = max(2, round(w / 30))
    knob = w * 0.1
    label = (round(w * 0.16), round(h * 0.52), round(w * 0.84), round(h * 0.76))
    stamp = (round(w * 0.56), round(h * 0.82), round(w * 0.88), round(h * 0.93))
    gap = max(2, round(h / 34))

    def tone(x, y):
        if x in (0, w - 1) or y in (0, h - 1):
            return "W3"
        if sealed and y == strip and (x // dash) % 2 == 0:
            return "W4"
        far = math.hypot(x + 0.5 - w / 2, y + 0.5 - fold)
        if far < knob:
            return "R1" if far > knob - 1.2 else "R3" if x + y < w / 2 + fold - knob * 0.3 else "R2"
        lip = fold - abs(x + 0.5 - w / 2) * 0.16
        if lip - 1 <= y < lip:
            return "W4"
        if lip <= y < lip + max(1, gap // 2):
            return "W5"
        if label[0] <= x < label[2] and label[1] <= y < label[3]:
            if x in (label[0], label[2] - 1) or y in (label[1], label[3] - 1):
                return "E1"
            row = (y - label[1] - gap) // gap
            if (y - label[1] - gap) % gap == 0 and 0 <= row < 5 and row % 2 == 0 and label[0] + gap < x < label[2] - gap - h2(row, 3, 9) * w * 0.3:
                return "S3"
            return "E3"
        if stamp[0] <= x < stamp[2] and stamp[1] <= y < stamp[3]:
            if x in (stamp[0], stamp[2] - 1) or y in (stamp[1], stamp[3] - 1) or (y == (stamp[1] + stamp[3]) // 2 and stamp[0] + 2 < x < stamp[2] - 2 and (x // dash) % 3):
                return "R2"
        if x > w - 1 - w * 0.1 or y > h - 1 - h * 0.05:
            return "W5"
        if y < lip:
            return "O1" if x < w * 0.7 else "W6"
        return "O1" if x < w * 0.12 else "W6"

    return tone


CW, CH = 240, 360
PACK = (45, 30, 150, 212)
STRIP = round(PACK[3] * 0.13)
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def sift(x, y, share):
    return (BAYER[y % 4][x % 4] + 0.5) / 16 < share


def jag(x):
    return round((h2(x // 3, 0, 21) - 0.5) * 4.4)


def packet_art(part):
    x0, y0, w, h = PACK
    tone = packet(w, h, part != "open")
    art = Art(CW, CH)
    for ty in range(h):
        for tx in range(w):
            cut = STRIP + jag(tx)
            if (part == "open" and ty <= cut) or (part == "top" and ty > cut):
                continue
            ink = tone(tx, ty)
            grain = h2(tx, ty, 33)
            if ink in ("W6", "O1") and grain < 0.05:
                ink = shift(ink, -1) if grain < 0.03 else "P3"
            art.put(x0 + tx, y0 + ty, ink)
    edge(art, "W2")
    if part == "open":
        back = Art(CW, CH)
        for tx in range(2, w - 2):
            cut = STRIP + jag(tx)
            for ty in range(STRIP - 7, cut + 1):
                back.put(x0 + tx, y0 + ty, "W3" if ty == STRIP - 7 else "F3" if ty < STRIP - 4 else "F4")
        back.over(art)
        return back
    return art


def rip_art():
    w = PACK[2]
    art = Art(w, 11)
    for tx in range(w):
        y = 5 + jag(tx)
        art.put(tx, y, "F4")
        art.put(tx, y - 1, "F4" if h2(tx, 1, 8) < 0.6 else "F3")
        art.put(tx, y + 1, "F3")
        if h2(tx, 2, 8) < 0.22:
            art.put(tx, y - 2, "F3")
        if h2(tx, 3, 8) < 0.08:
            art.put(tx, y - 3, "F4")
    return art


def grip_art():
    sleeve_mask = Mask(CW, CH)
    fill(sleeve_mask, [(80, 316), (160, 316), (164, CH), (76, CH)])
    arm = edge(glow(sleeve_mask, 9, 16, CLOTH), "OUT")
    crease(arm, (92, 330), (150, 334), "V1", 3)
    for y in (338, 350):
        oval(arm, 152, y, 3, 3, "W0")
        arm.put(151, y - 1, "S3")
    cuff = Mask(CW, CH)
    fill(cuff, [(88, 294), (152, 294), (154, 322), (86, 322)])
    band = edge(glow(cuff, 6, 9, LINEN), "S3")
    for x in range(88, 153):
        band.put(x, 297, "L2")
    oval(band, 142, 310, 2.6, 2.6, "L2")
    band.put(141, 309, "S4")
    palm = Mask(CW, CH)
    fill(palm, [(82, 236), (158, 236), (158, 272), (149, 298), (93, 298), (84, 284)])
    oval(palm, 98, 264, 24, 25)
    oval(palm, 134, 270, 25, 22)
    hand = glow(palm, 7, 12, SKIN)
    for a, b, bow in (((96, 288), (144, 290), 2), ((99, 293), (140, 294), 1)):
        crease(hand, a, b, "K2", bow)
    crease(hand, (112, 250), (120, 284), "K3", 0)
    edge(hand, "K1")
    return arm.over(hand).over(band), palm


def thumb_art(palm):
    mask = Mask(CW, CH)
    limb(mask, (88, 272), (113, 213), 14, 11.4)
    part = glow(mask, 5, 9, SKIN)
    oval(part, 113.5, 213, 7.2, 8.8, lambda x, y: "F4" if x < 111 and y < 211 else "Q2")
    for x in range(107, 121):
        part.put(x, round(222.5 - abs(x - 113.5) * 0.28), "K2")
    for a, b in (((97, 243), (113, 240)), ((98, 248), (113, 246)), ((92, 260), (106, 256))):
        crease(part, a, b, "K2", 1.2, 20)
    art = Art(CW, CH)
    return attach(art, part, mask, palm, lambda x, y: y > 246, "K2", "K1")


GLARE = (None, "F1", "F2", "F3", "F4", "L3")
BANDS = ((22, "F4"), (38, "F3"), (54, "F2"), (58, "F1"))
HOTTER = {"F1": "F2", "F2": "F3", "F3": "F4", "F4": "L3"}


def shade(light):
    return GLARE[min(len(GLARE) - 1, int(max(0.0, light) * (len(GLARE) - 1) + 0.5))]


def ripple(y, h, seed, reach):
    return sum(math.sin(y / h * math.tau * k + seed * 1.7 + k * 0.9) * reach / k for k in (1, 2, 3))


def column(x, y, w, h, keep=1.0):
    far = abs(x + 0.5 - w / 2)
    for n, (edge_at, ink) in enumerate(BANDS):
        if far < (edge_at + ripple(y, h, n * 2 + (x >= w / 2), 0.9 + n * 0.25)) * keep:
            return ink
    return None


def streaked(art, h, seed, lanes, wrap=True):
    for n in range(lanes):
        x, top = int(h2(n, 0, seed) * art.w), int(h2(n, 1, seed) * h)
        for step in range(9 + int(h2(n, 2, seed) * 20)):
            y = (top + step) % h if wrap else top + step
            if y < art.h and art.ink[y * art.w + x] in HOTTER:
                art.put(x, y, HOTTER[art.ink[y * art.w + x]])
    return art


def beam_art():
    w, h = 128, 64
    art = Art(w, h)
    for y in range(h):
        for x in range(w):
            art.put(x, y, column(x, y, w, h))
    return streaked(art, h, 52, 22)


def tail_art():
    w, h = 128, 96
    art = Art(w, h)
    for y in range(h):
        keep = (1 - y / h) ** 0.8
        for x in range(w):
            art.put(x, y, column(x, y % 64, w, 64, keep))
    return streaked(art, h, 53, 12, False)


def core_art(tall=64):
    w = 40
    art = Art(w, tall)
    for y in range(tall):
        keep = 1.0 if tall == 64 else (1 - y / tall) ** 0.7
        for x in range(w):
            if abs(x + 0.5 - w / 2) < (9.5 + ripple(y % 64, 64, 9 + (x >= w / 2), 1.1)) * keep:
                art.put(x, y, "L3")
    return art


def ray_art():
    art = Art(5, 44)
    for y in range(44):
        ends = min(y, 43 - y) / 21.5
        art.put(2, y, "F4" if ends > 0.3 else "F3")
        if ends > 0.6:
            art.put(1, y, "F3")
            art.put(3, y, "F3")
    return art


def twinkle_plays():
    frames = []
    for size, span in ((0, 70), (1, 70), (2, 80), (3, 90), (2, 80), (1, 70)):
        art = Art(15, 15)
        art.put(7, 7, "F4")
        for k in range(1, size * 2 + 2):
            tone = "F4" if k <= size else "F3"
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                art.put(7 + dx, 7 + dy, tone if size else None)
        if size >= 2:
            for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                art.put(7 + dx * (size - 1), 7 + dy * (size - 1), "F3")
        frames.append((art, span))
    return {"twinkle": frames}


def spike(across, along, reach, wide):
    if abs(along) >= reach:
        return 0.0
    left = 1 - abs(along) / reach
    return max(0.0, 1 - abs(across) / (wide * left + 0.4)) * left ** 0.5


def flare_plays():
    size, mid = 128, 64
    rays = [(h2(n, 0, 71) * math.tau, 0.5 + h2(n, 1, 71) * 0.5, 0.05 + h2(n, 2, 71) * 0.07) for n in range(18)]
    frames = []
    for core, reach, wide, heat, span in ((8, 0.3, 1.0, 1.0, 40), (15, 0.66, 1.2, 1.0, 45), (20, 1.0, 1.3, 1.0, 55), (15, 1.0, 1.0, 0.86, 60), (8, 0.94, 0.7, 0.62, 70), (3, 0.84, 0.45, 0.4, 80)):
        art = Art(size, size)
        for y in range(size):
            for x in range(size):
                dx, dy = x + 0.5 - mid, y + 0.5 - mid
                far = math.hypot(dx, dy)
                lean = math.atan2(dy, dx)
                light = max(0.0, 1 - far / core) ** 0.55 * 1.25
                light = max(light, spike(dy, dx, 63 * reach, 3.2 * wide), spike(dx, dy, 46 * reach, 2.6 * wide))
                light = max(light, 0.8 * spike((dx - dy) * 0.7071, (dx + dy) * 0.7071, 34 * reach, 2.0 * wide), 0.8 * spike((dx + dy) * 0.7071, (dx - dy) * 0.7071, 34 * reach, 2.0 * wide))
                for at_, long, half in rays:
                    off = abs((lean - at_ + math.pi) % math.tau - math.pi)
                    if off < half * wide:
                        light = max(light, (1 - off / (half * wide)) * max(0.0, 1 - far / (58 * long * reach)) * 0.66)
                art.put(x, y, shade(light * heat))
        frames.append((art, span))
    return {"flare": frames}


def ring_plays():
    w, h = 200, 68
    frames = []
    for rx, thick, heat, span in ((20, 8, 1.0, 45), (42, 7, 1.0, 45), (62, 5.5, 0.95, 55), (78, 4, 0.8, 60), (90, 2.8, 0.62, 70), (97, 1.8, 0.42, 80)):
        ry = rx * 0.3
        art = Art(w, h)
        for y in range(h):
            for x in range(w):
                dx, dy = x + 0.5 - w / 2, y + 0.5 - h / 2
                rho = math.hypot(dx / rx, dy / ry)
                art.put(x, y, shade(max(0.0, 1 - abs(rho - 1) * rx / thick) * (1.0 if dy > 0 else 0.72) * heat))
        frames.append((art, span))
    return {"ring": frames}


def fan_art(seed):
    w, h = 170, 200
    rays = []
    for n in range(7):
        mid = 0.14 + (n + h2(n, 0, seed) * 0.8) / 7 * 1.16
        half = 0.03 + h2(n, 1, seed) * 0.045
        rays.append((mid, half, min(112 + h2(n, 2, seed) * 116, (w - 2) / math.sin(mid + half), (h - 2) / math.cos(max(0.0, mid - half)))))
    art = Art(w, h)
    for y in range(h):
        for x in range(w):
            dx, up = x + 0.5, h - y - 0.5
            far, lean = math.hypot(dx, up), math.atan2(dx, up)
            for mid, half, reach in rays:
                wide = half * (1 - (far / reach) ** 2) if far < reach else 0
                if abs(lean - mid) < wide:
                    art.put(x, y, "F4" if abs(lean - mid) < wide * 0.35 and far < reach * 0.7 else "F3")
                    break
    return art


def bloom_art():
    w, h = 160, 110
    art = Art(w, h)
    for y in range(h):
        for x in range(w):
            far = math.hypot((x + 0.5) / w, (h - y - 0.5) / h)
            art.put(x, y, "F3" if far < 0.24 else "F2" if far < 0.58 else "F1" if far < 1 else None)
    return art


def glint_art():
    w, h = 130, 9
    art = Art(w, h)
    for x in range(w):
        left = 1 - x / (w - 1)
        half = 4.4 * left ** 1.5
        for y in range(h):
            off = abs(y - 4)
            if off <= half:
                art.put(x, y, shade(0.5 + left ** 0.7 * (1 - off / (half + 1)) * 0.5))
    return art


def shine_art():
    x0, y0, w, _ = PACK
    top = y0 + STRIP - 6
    back = packet_art("open")
    art = Art(w, 64)
    for y in range(64):
        for x in range(w):
            if back.ink[(top + y) * CW + x0 + x]:
                far = math.hypot((x + 0.5 - w / 2) / (w * 0.62), (y - 4) / 58)
                art.put(x, y, "F4" if far < 0.4 else "F3" if far < 0.75 else "F2" if far < 1 else None)
    return art


def mote_arts():
    made = []
    for reach in range(3):
        art = Art(5, 5)
        for y in range(5):
            for x in range(5):
                far = abs(x - 2) + abs(y - 2)
                if far <= reach:
                    art.put(x, y, ("L3", "F4", "F3")[far] if reach == 2 else ("L3", "F3")[far] if reach else "F4")
        made.append(art)
    return made


def halo_plays():
    w, h, cy = 200, 96, 40
    frames = []
    for rx, thick, fill, heat, span in ((40, 10, 1.0, 1.0, 60), (86, 8, 0.85, 1.0, 60), (130, 6.5, 0.62, 0.96, 70), (162, 5, 0.42, 0.86, 80), (183, 4, 0.27, 0.76, 90), (194, 3, 0.15, 0.64, 120)):
        ry = rx * 0.27
        art = Art(w, h)
        for y in range(h):
            for x in range(w):
                dx, dy = x + 0.5, y + 0.5 - cy
                rho = math.hypot(dx / rx, dy / ry)
                turn = math.atan2(dy / ry, dx / rx) / math.tau * 44
                light = max(0.0, 1 - abs(rho - 1) * rx / thick)
                light = max(light, max(0.0, 1 - abs(rho - 0.6) * rx / (thick * 0.6)) * 0.5)
                if rho < 1:
                    if (1 - rho) ** 1.5 * fill * heat >= 0.3:
                        light = max(light, (1 - rho) ** 1.5 * fill)
                elif abs(turn - round(turn)) < 0.09 and rho < 1.05 + 0.22 * h2(round(turn), 0, 91) * fill:
                    light = max(light, 0.34)
                art.put(x, y, shade(light * heat))
        frames.append((art, span))
    return {"halo": frames}


def shaft_art(kind):
    w, h = 72, 330
    start, end = ((7.0, 26.0), (4.0, 16.0))[kind]
    art = Art(w, h)
    for y in range(h):
        down = y / (h - 1)
        mid = 14 + down * 30
        half = start + (end - start) * down
        for x in range(w):
            off = abs(x + 0.5 - mid) / half
            if off < 1:
                art.put(x, y, "F4" if off < 0.3 else "F3")
    return art


def wake_art():
    w, h = 16, 128
    art = Art(w, h)
    for y in range(h):
        half = 0.7 + 7.3 * (y / (h - 1)) ** 0.8
        for x in range(w):
            off = abs(x + 0.5 - w / 2) / half
            if off < 1:
                art.put(x, y, "L3" if off < 0.4 else "F4")
    return art


def sky_art():
    w, h = 64, CH
    bands = ("OUT", "B0", "B1")
    art = Art(w, h)
    for y in range(h):
        t = y / (h - 1) * 2.0
        low = min(len(bands) - 2, int(t))
        for x in range(w):
            art.put(x, y, bands[low + 1] if sift(x, y, (t - low) ** 1.4) else bands[low])
    return art


def paper(front, w, h):
    def tone(x, y):
        if x in (0, w - 1) or y in (0, h - 1):
            return "S4"
        if not front:
            return "E2"
        box = w * 0.3
        if w * 0.12 <= x < w * 0.12 + box and h * 0.1 <= y < h * 0.1 + box * 1.25:
            return "S4"
        gap = max(2, round(h / 13))
        row = y // gap
        if y % gap == 0 and row > 1 and w * 0.12 <= x < w * (0.86 - h2(row, 5, 61) * 0.3) and (row > 5 or x > w * 0.5):
            return "S3" if row == 2 else "S4"
        return "E3"

    return tone


def sheet_art(size, w, h, pitch, yaw, roll, shadow=False):
    art = Art(size, size)
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))

    def spin(v):
        x, y, z = v
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return x * cr - y * sr, x * sr + y * cr, z

    ux, uy, _ = spin((w, 0, 0))
    vx, vy, _ = spin((0, h, 0))
    nx, ny, nz = spin((0, 0, 1))
    front = nz > 0
    facing = (nx * SUN[0] + ny * SUN[1]) * (1 if front else -1) + abs(nz) * SUN[2]
    dark = 0 if facing > 0.5 else 1 if facing > 0.2 else 2
    mid = size / 2
    if shadow:
        oval(art, mid + 2, mid + abs(vy) / 2 + 3, abs(ux) / 2 + 3, 4, "S0")
    if abs(ux * vy - uy * vx) < w * 2.2:
        ax, ay = (ux, uy) if math.hypot(ux, uy) > math.hypot(vx, vy) else (vx, vy)
        stroke(art, (mid - ax / 2, mid - ay / 2), (mid + ax / 2, mid + ay / 2), "E1", 1.6)
        return art
    look = paper(front, w, h)
    quad(art, (mid - ux / 2 - vx / 2, mid - uy / 2 - vy / 2), (ux, uy), (vx, vy), w, h, lambda x, y: shift(look(x, y), -dark) if look(x, y)[0] == "E" else look(x, y))
    return art


def sheet_plays():
    plays = {}
    for name, size, w, h in (("sheet", 44, 22, 30), ("page", 108, 56, 76)):
        frames = []
        for n in range(8):
            turn = n * math.pi / 4
            frames.append((sheet_art(size, w, h, 28 + 22 * math.sin(turn), 18 + n * 45, -10 + 12 * math.cos(turn)), 80))
        plays[name + "_fall"] = frames
    plays["page_land"] = [(sheet_art(108, 56, 76, pitch, 14, roll, True), span) for pitch, roll, span in ((52, -4, 60), (68, -10, 60), (74, -13, 80), (71, -12, 900))]
    return plays


def spot_art():
    w, h = 240, 330
    art = Art(w, h)
    for y in range(h - 56, h):
        for x in range(w):
            far = math.hypot((x + 0.5 - w / 2) / 106, (y + 0.5 - (h - 28)) / 24)
            if far < 1:
                art.put(x, y, "E1" if far < 0.36 else "S4" if far < 0.6 else "S3" if far < 0.8 else "S2" if far < 0.93 else "S1")
    return art


def cone_art():
    w, h = 240, 330
    art = Art(w, h)
    for y in range(h):
        half = 24 + (104 - 24) * y / h
        for x in range(w):
            far = abs(x + 0.5 - w / 2) / half
            if far < 1:
                art.put(x, y, "F4" if far < 0.42 else "E1")
    return art


def portrait_art():
    w, h = 288, 360
    art = Art(w, h)
    bands = ("B1", "B2", "L1", "L2")

    def wall(x, y):
        far = min(2.999, math.hypot((x + 0.5 - w / 2) / 150, (y + 0.5 - 128) / 190) * 2.6)
        low = int(far)
        return bands[3 - low - 1] if sift(x, y, (far - low) ** 1.3) and low < 3 else bands[3 - low]

    art.area(0, 0, w, h, wall)

    def body(x, y):
        head = math.hypot((x + 0.5 - w / 2) / 50, (y + 0.5 - 128) / 62)
        neck = abs(x + 0.5 - w / 2) < 22 and 170 <= y < 226
        chest = math.hypot((x + 0.5 - w / 2) / 128, (y + 0.5 - 372) / 152)
        return min(head, chest, 0.5 if neck else 9)

    for y in range(h):
        for x in range(w):
            far = body(x, y)
            if far >= 1:
                continue
            lit_side = x + 0.5 - w / 2 + (y - 200) * 0.2
            tone = "S1" if far > 0.9 and lit_side < 0 else "S0" if far > 0.82 and lit_side < 0 and sift(x, y, 0.5) else "OUT" if far > 0.93 else "S0"
            art.put(x, y, tone)
    art.area(w - 3, 0, w - 1, h, "W2")
    art.area(w - 1, 0, w, h, "OUT")
    return art


def dossier_art():
    w, h = 640, 360
    art = Art(w, h)

    def tone(x, y):
        near = min(x, y, w - 1 - x, h - 1 - y)
        if near < 1:
            return "S3"
        if near < 3:
            return "E1"
        grain = h2(x, y, 71)
        return "E2" if grain < 0.035 or (near < 5 and sift(x, y, 0.5)) else "E3"

    art.area(0, 0, w, h, tone)
    return art


def props():
    grip, palm = grip_art()
    stills = {"grip": grip, "thumb": thumb_art(palm), "packet": packet_art("shut"), "packet_open": packet_art("open"), "packet_top": packet_art("top"), "rip": rip_art(),
              "beam": beam_art(), "ray": ray_art(), "sky": sky_art(), "spot": spot_art(), "portrait": portrait_art(), "dossier": dossier_art(),
              "core": core_art(), "fan_0": fan_art(101), "fan_1": fan_art(102), "bloom": bloom_art(), "glint": glint_art(), "shine": shine_art(),
              "shaft_0": shaft_art(0), "shaft_1": shaft_art(1), "tail": tail_art(), "wick": core_art(56), "wake": wake_art(), "cone": cone_art()}
    stills.update({"mote_%d" % n: art for n, art in enumerate(mote_arts())})
    return {name: art.image() for name, art in stills.items()}


def build():
    plays = dict(guide_plays())
    plays.update(twinkle_plays())
    for more in (flare_plays(), ring_plays(), halo_plays()):
        plays.update(more)
    plays.update(sheet_plays())
    pictures, animations, known = props(), {}, {}
    for play, frames in plays.items():
        animations[play] = []
        for n, (art, span) in enumerate(frames):
            img = art.image()
            name = known.setdefault(img.tobytes() + repr(img.size).encode(), "%s_%d" % (play, n))
            pictures.setdefault(name, img)
            animations[play].append([name, span])
    return pictures, animations


def save(pictures):
    OUT.mkdir(parents=True, exist_ok=True)
    for path in OUT.glob("*.png"):
        path.unlink()
    for name, img in pictures.items():
        img.save(OUT / (name + ".png"))


def export(pack, dump, folder):
    pictures, animations = build()
    save(pictures)
    size = pack(NAME, pictures)
    packed = json.loads((folder / (NAME + ".json")).read_text(encoding="utf-8"))
    dump(NAME, {"frames": packed["frames"], "animations": animations, "meta": packed["meta"]})
    return size


SIZES = {"guide": (GW, GH), "grip": (CW, CH), "thumb": (CW, CH), "packet": (CW, CH), "rip": (PACK[2], 11), "beam": (128, 64), "ray": (5, 44), "sky": (64, CH),
         "spot": (240, 330), "portrait": (288, 360), "dossier": (640, 360), "twinkle": (15, 15), "sheet": (44, 44), "page": (108, 108),
         "flare": (128, 128), "ring": (200, 68), "core": (40, 64), "fan": (170, 200), "bloom": (160, 110), "glint": (130, 9),
         "shine": (150, 64), "mote": (5, 5), "halo": (200, 96), "shaft": (72, 330), "tail": (128, 96), "wick": (40, 56), "wake": (16, 128), "cone": (240, 330)}
PLAYS = ("guide_search", "guide_raise", "twinkle", "sheet_fall", "page_fall", "page_land", "flare", "ring", "halo")


def check(folder):
    data = json.loads((folder / (NAME + ".json")).read_text(encoding="utf-8"))
    sheet = Image.open(folder / (NAME + ".png")).convert("RGBA")
    frames, animations = data["frames"], data["animations"]
    cut = {name: sheet.crop((f["frame"]["x"], f["frame"]["y"], f["frame"]["x"] + f["frame"]["w"], f["frame"]["y"] + f["frame"]["h"])) for name, f in frames.items()}
    inks = set(PALETTE.values())
    used = {name for steps in animations.values() for name, _ in steps}
    stills = {name for name in frames if name.split("_")[0] in SIZES and name not in used}
    still = lambda box: {name: cut[name].crop(box).tobytes() for name, _ in animations.get("guide_search", []) if name in cut}
    legs, face = still((40, 200, 240, 280)), still((60, 95, 200, 200))
    tests = [
        ("animations are the ones that were asked for", sorted(set(PLAYS) ^ set(animations))),
        ("every animation step points at a frame and lasts a whole number of ms", sorted(
            "%s %s" % (play, step) for play, steps in animations.items() for step in steps
            if len(step) != 2 or step[0] not in frames or not isinstance(step[1], int) or step[1] <= 0)),
        ("every frame is a still or belongs to an animation", sorted(set(frames) - used - stills)),
        ("frames have their sizes", sorted(name for name, img in cut.items() if img.size != SIZES.get(name.split("_")[0]))),
        ("alpha is 0 or 255 and every color is in the palette", sorted(
            name for name, img in cut.items() if any(a not in (0, 255) or (a and (r, g, b) not in inks) for _, (r, g, b, a) in img.getcolors(1 << 18)))),
        ("no two frames are the same picture", sorted(
            name for name, img in cut.items() if sum(img.tobytes() == other.tobytes() and img.size == other.size for other in cut.values()) > 1)),
        ("the guide keeps his head and shoulders still while searching", sorted(
            name for part in (legs, face) for name in part if part[name] != part[animations["guide_search"][0][0]])),
        ("the envelope pieces fit back together", [] if set(cut) >= {"packet", "packet_open", "packet_top"} and all(
            cut["packet"].getpixel((x, y))[3] == 255 for x in range(PACK[0], PACK[0] + PACK[2]) for y in range(PACK[1], PACK[1] + PACK[3])
            if cut["packet_top"].getpixel((x, y))[3] or cut["packet_open"].getpixel((x, y))[3]) else ["packet"]),
        ("sheet matches the pictures in out", sorted(
            name for name in set(cut) | {p.stem for p in OUT.glob("*.png")}
            if name not in cut or not (OUT / (name + ".png")).exists() or Image.open(OUT / (name + ".png")).convert("RGBA").tobytes() != cut[name].tobytes())),
    ]
    failed = 0
    for title, wrong in tests:
        print("%s  %s%s" % ("ok  " if not wrong else "FAIL", title, "" if not wrong else ": " + ", ".join(str(w) for w in wrong[:8])))
        failed += bool(wrong)
    return failed


def layered(size, layers, back=None):
    sheet = Image.new("RGBA", size, back or (0, 0, 0, 0))
    for img, at in layers:
        box = (max(0, -at[0]), max(0, -at[1]), min(img.width, size[0] - at[0]), min(img.height, size[1] - at[1]))
        if box[2] > box[0] and box[3] > box[1]:
            sheet.alpha_composite(img.crop(box), (max(0, at[0]), max(0, at[1])))
    return sheet


def tiled(img, size, shift_y=0):
    sheet = Image.new("RGBA", size, (0, 0, 0, 0))
    for y in range(-img.height + shift_y % img.height, size[1], img.height):
        for x in range(0, size[0], img.width):
            sheet.alpha_composite(img, (x, y)) if y >= 0 else sheet.alpha_composite(img.crop((0, -y, img.width, img.height)), (x, 0))
    return sheet


def at(steps, now, loop=False):
    now = now % sum(ms for _, ms in steps) if loop else now
    for name, ms in steps:
        if now < ms:
            return name
        now -= ms
    return steps[-1][0]


def storyboard(pictures, animations, people=5):
    wide, tall, tick = 640, 360, 50
    dark = PALETTE["OUT"] + (255,)
    sky = tiled(pictures["sky"], (wide, tall))
    shots = []
    search, rise = animations["guide_search"], animations["guide_raise"]
    framed = lambda name, up: pictures[name].crop((0, up, GW, up + tall))
    for now in range(0, 2100, tick):
        shots.append(layered((wide, tall), [(framed(at(search, now, True), GUIDE[1]), (GUIDE[0], 0))], dark))
    for now in range(0, sum(ms for _, ms in rise) + 150, tick):
        kick = min(1.0, max(0.0, (now - 170) / 300))
        shots.append(layered((wide, tall), [(framed(at(rise, now), round(GUIDE[1] * (1 - kick) ** 3)), (GUIDE[0], 0))], dark))
    left = (wide - CW) // 2
    held = lambda dy, front: [(pictures["grip"], (left, dy)), (pictures[front], (left, dy)), (pictures["thumb"], (left, dy))]
    for now in range(0, 900, tick):
        dy = round(90 * max(0.0, 1 - now / 350) ** 2)
        shots.append(layered((wide, tall), [(sky, (0, 0))] + held(dy, "packet")))
    for now in range(0, 1000, tick):
        cut = round(PACK[2] * min(1.0, now / 700))
        layers = [(sky, (0, 0))] + held(0, "packet")
        if cut:
            layers.append((pictures["rip"].crop((0, 0, cut, 11)), (left + PACK[0], PACK[1] + STRIP - 5)))
            layers.append((pictures[at(animations["twinkle"], now, True)], (left + PACK[0] + cut - 7, PACK[1] + STRIP - 7)))
        shots.append(layered((wide, tall), layers))
    for now in range(0, 1700, tick):
        pan = round(max(0.0, (now - 900) / 800) ** 2 * 420)
        beam = tiled(pictures["beam"], (128, tall + 64), -now // 3 * 4).crop((0, 0, 128, max(1, PACK[1] + STRIP - 4 + pan)))
        fly = now / 500
        layers = [(sky, (0, 0)), (beam, (wide // 2 - 64, 0))] + held(pan, "packet_open")
        if fly < 1.6:
            layers.append((pictures["packet_top"], (left + round(fly * 150), pan - round(fly * 70 - fly * fly * 40))))
        shots.append(layered((wide, tall), layers))
    shots.append(Image.new("RGBA", (wide, tall), PALETTE["F4"] + (255,)))
    fall = animations["sheet_fall"]
    for now in range(0, 2200, tick):
        layers = [(sky, (0, 0))]
        for n in range(people):
            x = round(wide * (0.18 + 0.64 * n / max(1, people - 1)) + math.sin(now / 260 + n * 1.9) * 16) - 22
            y = round((now - n * 170) * (0.21 + h2(n, 0, 5) * 0.06)) - 60
            layers.append((pictures[at(fall, now + n * 130, True)], (x, y)))
        shots.append(layered((wide, tall), layers))
    drop, land = animations["page_fall"], animations["page_land"]
    floor = (wide // 2 - 54, 30 + 330 - 28 - 76)
    for now in range(0, 2300, tick):
        layers = [(pictures["spot"], (wide // 2 - 120, 30))]
        if now < 900:
            layers.append((pictures[at(drop, now, True)], (floor[0], round(-120 + (floor[1] + 120) * (now / 900) ** 1.6))))
        else:
            layers.append((pictures[at(land, now - 900)], floor))
        shots.append(layered((wide, tall), layers, dark))
    return [(shot.resize((wide * 2, tall * 2), Image.NEAREST).convert("RGB"), tick) for shot in shots]


def preview(pictures, animations):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for path in PREVIEW.glob(NAME + "*"):
        path.unlink()
    names = [name for name in pictures if name.startswith("guide")]
    strip([[lit(pictures[name], 2) for name in names[i:i + 5]] for i in range(0, len(names), 5)]).save(PREVIEW / (NAME + "_guide_2x.png"), optimize=True)
    shut = layered((CW, CH), [(pictures[name], (0, 0)) for name in ("grip", "packet", "thumb")])
    torn = layered((CW, CH), [(pictures["grip"], (0, 0)), (pictures["packet_open"], (0, 0)), (pictures["thumb"], (0, 0)), (pictures["packet_top"], (18, -26))])
    strip([[lit(shut), lit(torn)]]).save(PREVIEW / (NAME + "_grip_3x.png"), optimize=True)
    rows = [[lit(pictures[name]) for name, _ in animations[play]] for play in ("sheet_fall", "page_fall", "page_land", "twinkle")]
    rows.append([lit(pictures[name]) for name in ("beam", "ray", "rip")])
    rows.append([lit(pictures["spot"], 2), lit(pictures["sky"], 2), lit(pictures["portrait"], 1), lit(pictures["dossier"], 1)])
    strip(rows).save(PREVIEW / (NAME + "_parts_3x.png"), optimize=True)
    glare = [[lit(pictures[name], 2) for name, _ in animations[play]] for play in ("flare", "ring", "halo")]
    glare.append([lit(pictures[name], 2) for name in ("beam", "tail", "core", "wick", "fan_0", "fan_1", "bloom")] + [lit(pictures["cone"], 1)])
    glare.append([lit(pictures[name]) for name in ("glint", "shine", "mote_0", "mote_1", "mote_2", "ray", "wake")] + [lit(pictures[name], 1) for name in ("shaft_0", "shaft_1")])
    strip(glare).save(PREVIEW / (NAME + "_light_2x.png"), optimize=True)
    film(PREVIEW / (NAME + "_guide.gif"), [(lit(pictures[name]), ms) for name, ms in animations["guide_search"] * 3 + animations["guide_raise"]])
    film(PREVIEW / (NAME + "_storyboard.gif"), storyboard(pictures, animations))


def main():
    import export as bundle
    size = export(bundle.pack, bundle.dump, bundle.CLIENT)
    print(NAME, size)
    pictures = {path.stem: Image.open(path).convert("RGBA") for path in sorted(OUT.glob("*.png"))}
    animations = json.loads((bundle.CLIENT / (NAME + ".json")).read_text(encoding="utf-8"))["animations"]
    preview(pictures, animations)
    return check(bundle.CLIENT)


if __name__ == "__main__":
    sys.exit(main())
