import math

from iso import h2

TAU = 2 * math.pi
ROOT = math.sqrt(2)
RISE = math.sqrt(3) / 2
SKULL = 1.2
LIGHT = (-0.46, 0.76, 0.46)
GLOSS = (-0.33, 0.3, 0.89)
STEPS = (-0.3, 0.12, 0.56, 0.9)
GLEAM = (0.4, 0.78, 1.1)
FIBRES = ((-0.5, -0.3), (0.5, -0.3), (0.34, -0.05), (-0.34, 0.12), (0.17, 0.3), (-0.17, 0.42), (0, 0.08))
LATE = {"front": (0.42, 0.56), "hind": (0, 0.12)}
STANCE = {"front": (-0.4, 3), "hind": (-1.6, 2.2)}
DUTY = 0.32
BEATS = (0, 0.25, 0.5)
HOLE = 5
SWEEPS = ((0.6, 0.8), (1.3, 0.3), (1.2, -0.3), (0.2, 1))
TRUNK = ((14.8, 23, 2.6, 4.2, 3.8), (12, 22.9, 3, 6.5, 5.3), (8, 23, 3, 7.1, 6), (3, 22.4, 3, 6.2, 6.2), (-3, 22.7, 3, 5.4, 6), (-8, 23.4, 3, 5.2, 6),
         (-13, 23.7, 3, 5.6, 6), (-17, 23.4, 2.8, 5, 5), (-19.4, 23.2, 2, 3.3, 3.4))


class Breed:
    def __init__(self, size, coat, sock, hoof, muzzle, hair, streak, cloth, trim, tack, rim=None, flow=1, stout=0, eye="F3", star=(), blaze=None, badge=(), horn=False, wings=None, seam=None):
        self.size, self.wide, self.tall = size, ROOT / size, RISE * size
        self.coat, self.sock, self.hoof, self.muzzle, self.hair, self.streak = coat, sock, hoof, muzzle, hair, streak
        self.cloth, self.trim, self.tack, self.rim, self.flow, self.stout = cloth, trim, tack, rim, flow, stout
        self.eye, self.star, self.blaze, self.badge, self.horn, self.wings, self.seam = eye, star, blaze, badge, horn, wings, seam


GILT = ("G2", "G2", "G3", "F3", "F4")
HIDE = ("OUT", "W0", "W1", "W2", "W3")
BLACK = ("OUT", "OUT", "S0", "S0", "S1")
BROWN = ("OUT", "OUT", "W0", "W0", "W1")
CROSS = (("F3", 0, 0), ("G3", 0, -1), ("G3", -1, 0), ("G3", 1, 0), ("G2", 0, 1))
STAR = (("F3", 0, 0), ("F4", -1, 0), ("F3", 0, 1), ("G3", -1, 1), ("G3", 0, 2))
MIST = ("L1", "L2", "C2", "L3", "L3")
WHITE = ("C1", "L2", "C2", "L3", "L3")
RED_HARE = Breed(1.13, ("R0", "H1", "H2", "H3", "H4"), BLACK, BLACK, BLACK, ("OUT", "S0", "S1", "S2"), ("OUT", "R0", "R1", "R2"),
                 ("OUT", "B0", "B0", "B0", "B1"), GILT, HIDE, star=STAR, badge=CROSS)
HORSE = Breed(0.92, ("W1", "W2", "W3", "W4", "W5"), BROWN, BLACK, BROWN, ("OUT", "W0", "W1", "W2"), ("OUT", "S0", "S1", "S2"),
              ("S4", "E1", "E2", "E2", "E3"), ("W0", "W0", "W1", "T1", "T2"), HIDE, flow=0.85, stout=0.2, eye="P2", blaze=("L2", "L2", "L3", "L3", "L3"))
UNICORN = Breed(1.05, MIST, MIST, GILT, ("Q1", "Q1", "Q2", "Q2", "Q2"), ("B0", "U1", "U2", "Q1"), ("U1", "U2", "Q1", "Q2"),
                ("B0", "U1", "U1", "U2", "U2"), GILT, GILT, "OUT", 1.12, 0.3, "U2", badge=CROSS, horn=True)
PEGASUS = Breed(1.05, WHITE, WHITE, GILT, ("L1", "L1", "L2", "L2", "C2"), ("L2", "C2", "L3", "L3"), ("C1", "L2", "L3", "L3"),
                ("B0", "B1", "B1", "B2", "B2"), GILT, GILT, "OUT", 1.05, 0.3, "B2", badge=CROSS, wings=("C1", "L2", "C2", "L3"), seam="C1")


def mix(a, b, k):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def ease(k):
    k = max(0, min(1, k))
    return k * k * (3 - 2 * k)


def unit(v):
    size = math.sqrt(sum(p * p for p in v)) or 1
    return tuple(p / size for p in v)


def along(stops, k):
    at = max(0, min(len(stops) - 1, k * (len(stops) - 1)))
    n = min(len(stops) - 2, int(at))
    k = at - n
    before, a, b, after = stops[max(0, n - 1)], stops[n], stops[n + 1], stops[min(len(stops) - 1, n + 2)]
    return tuple(0.5 * (2 * q + (r - p) * k + (2 * p - 5 * q + 4 * r - s) * k * k + (3 * q - p - 3 * r + s) * k ** 3) for p, q, r, s in zip(before, a, b, after))


def view(car, x, y, s):
    a, b = car.floor(x, s)
    right, close = (a - b) / ROOT, (a + b) / ROOT
    return right, RISE * y - close / 2, y / 2 + RISE * close


class Swell:
    def __init__(self, breed, at, size, skin, near):
        self.wide, self.tall, self.at, self.size, self.skin, self.near = breed.wide, breed.tall, at, size, skin, near
        self.corners = [((at[0] + i * size[0]) / self.wide, (at[2] + k * size[2]) / self.wide, (at[1] + j * size[1]) * self.tall) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]

    def hit(self, car, u, v):
        (cx, cy, cs), (rx, ry, rs) = self.at, self.size
        ox, oy, os = (u * self.wide - cx) / rx, -cy / ry, (v * self.wide - cs) / rs
        dx, dy, ds = car.du * self.wide / rx, 1 / self.tall / ry, car.dv * self.wide / rs
        a, b, c = dx * dx + dy * dy + ds * ds, ox * dx + oy * dy + os * ds, ox * ox + oy * oy + os * os - 1
        root = b * b - a * c
        if root <= 0:
            return None
        t = (math.sqrt(root) - b) / a
        px, py, ps = ox + dx * t, oy + dy * t, os + ds * t
        lit = sum(p * q for p, q in zip(view(car, *unit((px / rx, py / ry, ps / rs))), LIGHT))
        got = self.skin((cx + px * rx, cy + py * ry, cs + ps * rs), sum(lit > edge for edge in STEPS))
        return got and (t, got)


def ahead(car, x, s, near=None):
    return car.nearer(x / car.breed.wide, s / car.breed.wide, near)


def spot(car, x, y, s):
    return car.spot(x / car.breed.wide, s / car.breed.wide, y * car.breed.tall)


def swell(car, at, size, skin, near=None):
    car.parts.append(Swell(car.breed, at, size, skin, ahead(car, at[0], at[2], near)))


def limb(car, stops, skin, near=None, gap=0.5):
    for (x, y, s, r, flat), (x1, y1, s1, r1, flat1) in zip(stops, stops[1:]):
        count = max(1, math.ceil(math.dist((x, y, s), (x1, y1, s1)) / gap))
        for n in range(count + 1):
            px, py, ps, pr, pf = mix((x, y, s, r, flat), (x1, y1, s1, r1, flat1), n / count)
            swell(car, (px, py, ps), (pr, pr, pf), skin, near)


def coat(car):
    breed = car.breed

    def skin(point, tone):
        x, y, _ = point
        return breed.trim[min(3, tone)] if x > 4.2 and abs(y - 24.6 + (x - 5) * 0.4) < 0.85 else breed.coat[tone]

    return skin


def stocking(car, top):
    skin = coat(car)
    return lambda point, tone: car.breed.sock[tone] if point[1] < top else skin(point, tone)


def slim(car, stops):
    more = car.breed.stout
    return [(x, y, s, r + more, flat + more) for x, y, s, r, flat in stops]


def bent(hip, foot, upper, lower, way):
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    far = math.hypot(dx, dy)
    reach = min(far, (upper + lower) * 0.995)
    foot = (hip[0] + dx / far * reach, hip[1] + dy / far * reach)
    lead = (upper * upper - lower * lower + reach * reach) / (2 * reach)
    side = math.sqrt(max(0, upper * upper - lead * lead)) * way
    return (hip[0] + (dx * lead - dy * side) / far, hip[1] + (dy * lead + dx * side) / far), foot


def step(car, late, stance, reach, lift):
    if car.beat is None:
        return stance, 0, 0
    beat = (car.beat - late) % 1
    if beat < DUTY:
        return reach * (1 - 2 * beat / DUTY), 0, 0
    swing = (beat - DUTY) / (1 - DUTY)
    return -reach * math.cos(math.pi * swing), lift * math.sin(math.pi * swing) ** 0.8, math.sin(math.pi * swing / 0.8) if swing < 0.8 else 0


def footfalls(phases):
    return [round(beat * phases) for beat in BEATS]


def hoofed(car, fetlock, bend, s, near):
    turn = math.radians(-66 - 90 * bend)
    toe = (fetlock[0] + 2.8 * math.cos(turn), fetlock[1] + 2.8 * math.sin(turn))
    limb(car, slim(car, ((*fetlock, s, 1.6, 1.5), (*mix(fetlock, toe, 0.4), s, 1.45, 1.4), (*toe, s, 1.85, 1.75))), lambda point, tone: car.breed.hoof[tone], near)


def forelegs(car):
    for side, late, stance in zip((1, -1), LATE["front"], STANCE["front"]):
        s = side * 3.6
        go, rise, bend = step(car, late, stance, 10.5, 6.5)
        near = ahead(car, 10, s)
        elbow = (9.8 + go * 0.22, 18)
        knee, fetlock = bent(elbow, (10.2 + go, 3.8 + rise), 7.9, 6.7, 1)
        skin = stocking(car, max(6, knee[1] - 1.5))
        limb(car, ((elbow[0] + 1.4, elbow[1] + 5.5, s * 0.98, 4.2, 2.8), (*elbow, s, 3.2, 2.5), (*mix(elbow, knee, 0.6), s, 2.15, 1.9), (*knee, s, 1.85, 1.75)), skin, near)
        limb(car, slim(car, ((*knee, s, 1.85, 1.75), (*mix(knee, fetlock, 0.3), s, 1.4, 1.4), (*fetlock, s, 1.55, 1.5))), skin, near)
        hoofed(car, fetlock, bend, s, near)


def hindlegs(car):
    for side, late, stance in zip((1, -1), LATE["hind"], STANCE["hind"]):
        s = side * 3.5
        go, rise, bend = step(car, late, stance, 11, 5.5)
        near = ahead(car, -15, s)
        stifle = (-12.6 + go * 0.25, 18.6 + abs(go) * 0.04)
        hock, fetlock = bent(stifle, (-16.4 + go, 3.8 + rise), 9.6, 7.5, -1)
        skin = stocking(car, max(6, hock[1] - 2.5))
        limb(car, ((-14.8 + go * 0.05, 23.2, s * 0.9, 5.7, 3.3), (*stifle, s, 4.3, 3), (*mix(stifle, hock, 0.55), s, 2.6, 2.1), (*hock, s, 1.85, 1.7)), skin, near)
        limb(car, slim(car, ((*hock, s, 1.85, 1.7), (*mix(hock, fetlock, 0.3), s, 1.45, 1.45), (*fetlock, s, 1.6, 1.5))), skin, near)
        hoofed(car, fetlock, bend, s, near)


def trunk(car):
    breed, skin = car.breed, coat(car)

    def pad(point, tone):
        x, y, s = point
        hem = 19.7 + (x + 7.6) * 0.12
        if not -7.6 < x < 4.6 or y < hem:
            return None
        if x < -6.5 or x > 3.6 or y < hem + 1.1:
            return breed.trim[tone]
        return breed.cloth[tone]

    for n in range(71):
        x, y, rx, ry, rs = along(TRUNK, n / 70)
        swell(car, (x, y, 0), (rx, ry, rs), skin, False)
        if -9 < x < 6:
            swell(car, (x, y + 0.2, 0), (rx, ry + 0.7, rs + 0.7), pad, False)
    for side in (-1, 1):
        car.marks.append(((-2.6, 23.8, side * 6.7), (0, 0, side), 0.3, breed.badge))
    limb(car, ((-5.6, 29.2, -2.6, 1.3, 1.3), (-6.2, 30.2, 0, 1.4, 1.5), (-5.6, 29.2, 2.6, 1.3, 1.3)), lambda point, tone: breed.trim[tone] if point[1] > 30.3 else breed.tack[tone], False)
    limb(car, ((3.6, 29.2, -1.4, 1.1, 1.2), (4.2, 30.6, 0, 1.1, 1.2), (3.6, 29.2, 1.4, 1.1, 1.2)), lambda point, tone: breed.trim[tone], False)


def poise(car):
    if car.beat is None:
        return (7.4, 24.8), (13.2, 29.8), (17.2, 35.4), (19.2, 40), -50
    nod = math.cos(TAU * (car.beat - 0.45))
    return (7.4, 24.8), (13.6, 29 - 0.3 * nod), (18.2 + 0.3 * nod, 33.6 - 0.8 * nod), (21 + 0.5 * nod, 37.4 - 1.3 * nod), -40 - 4 * nod


def crest(car, k):
    a, b, c, d, _ = poise(car)
    spine = [(*a, 6.8, 4.6), (*b, 5.7, 3.6), (*c, 4.6, 3), (*d, 3.7, 2.7)]
    x, y, r, flat = along(spine, k)
    x1, y1, _, _ = along(spine, min(1, k + 0.02))
    x0, y0, _, _ = along(spine, max(0, k - 0.02))
    return x, y, r, flat, unit((x1 - x0, y1 - y0))


def neck(car):
    skin = coat(car)
    for n in range(41):
        x, y, r, flat, _ = crest(car, n / 40)
        swell(car, (x, y, 0), (r, r, flat), skin)


def head(car):
    breed = car.breed
    *_, poll, tilt = poise(car)
    turn = math.radians(tilt)
    fore, up = (math.cos(turn) * SKULL, math.sin(turn) * SKULL), (-math.sin(turn) * SKULL, math.cos(turn) * SKULL)

    def at(far, high, s=0):
        return poll[0] + fore[0] * far + up[0] * high, poll[1] + fore[1] * far + up[1] * high, s * SKULL

    def skin(point, tone):
        dx, dy = point[0] - poll[0], point[1] - poll[1]
        far, high = (dx * fore[0] + dy * fore[1]) / SKULL ** 2, (dx * up[0] + dy * up[1]) / SKULL ** 2
        if abs(far - 9) < 0.55:
            return breed.trim[tone]
        if far > 12.4:
            return breed.muzzle[min(4, tone + 1)]
        if breed.blaze and 1.5 < far and high > 0.6 and abs(point[2]) < 1.1:
            return breed.blaze[tone]
        return breed.coat[tone]

    limb(car, [(*at(far, high), r * SKULL, flat * SKULL) for far, high, r, flat in
               ((0, 0, 3.2, 2.5), (3.4, -0.9, 3.6, 2.4), (6.4, -0.1, 2.7, 2.05), (10, 0.3, 1.95, 1.7), (12.4, 0, 2.05, 1.75), (13.4, -0.5, 1.7, 1.6))], skin)
    for side in (-1, 1):
        limb(car, ((*at(-0.2, 2, side * 1.5), 1.9, 1.5), (*at(-0.9, 4.2, side * 1.9), 1.6, 1.3), (*at(-0.8, 6.4, side * 2), 0.7, 0.7)), lambda point, tone: breed.coat[tone])
        car.marks.append((at(4.9, 1, side * 2.3), (0, 0, side), -0.2, (("OUT", 0, 0), ("OUT", 1, 0), (breed.eye, 0, -1))))
        car.marks.append((at(12.9, 0.6, side * 1.7), (0, 0, side), -0.2, (("OUT", 0, 0),)))
    car.marks.append((at(3.4, 2.4), (*unit(up), 0), 0.6, breed.star))
    if breed.horn:
        horn(car, at(3.2, 2.4), unit((up[0] - fore[0] * 0.6, up[1] - fore[1] * 0.6)))
    return at


def horn(car, base, way):
    def twist(point, tone):
        far = (point[0] - base[0]) * way[0] + (point[1] - base[1]) * way[1]
        return GILT[min(4, tone + 1)] if (far + point[2] * 0.6) % 2.4 < 1.3 else GILT[max(0, tone - 1)]

    tip = tuple(p + q * 13 for p, q in zip(base, way))
    limb(car, ((*base[:2], 0, 2.1, 2.1), (*tip, 0, 0.8, 0.8)), twist)
    dots = [(base[0] + way[0] * far / 4, base[1] + way[1] * far / 4, 0, "F4" if far % 10 < 5 else "F3") for far in range(14, 54)]
    car.hair.append((float("inf"), dots, None, None))


def strand(car, root, out, pull, length, ramp, light, wave, whirl):
    x, y, s = root
    count = max(6, math.ceil(length / 0.35))
    gap, dots = length / count, []
    for n in range(count):
        k = n / count
        way = mix(unit(out), unit(pull), ease(k * 2.4))
        sway = wave[0] * (0.35 + k) * math.sin(TAU * (k * 0.85 + wave[1]) - whirl) - wave[2] * k
        way = unit((way[0] - way[1] * sway * 0.4, way[1] + way[0] * sway , way[2]))
        x, y, s = x + way[0] * gap, y + way[1] * gap, s + way[2] * gap
        slant = sum(p * q for p, q in zip(view(car, *way), GLOSS))
        glow = light + 0.7 * max(0, 1 - slant * slant) ** 3 - 0.4 * ease((k - 0.62) * 2.6) - 0.3 * (1 - ease(k * 6))
        dots.append((x, y, s, ramp[sum(glow > edge for edge in GLEAM)]))
    return dots


def lock(car, root, out, pull, length, spread, seed, wave=0.3, whirl=0, near=None, droop=0):
    ramp = car.breed.streak if h2(seed, 9, 3) < 0.3 else car.breed.hair
    turn, body, dots = h2(seed, 8, 3), 0.25 * h2(seed, 7, 3), []
    for k, light in FIBRES:
        start = tuple(p + q * k for p, q in zip(root, spread))
        aim = tuple(p - q * k * 1.6 / length for p, q in zip(unit(pull), spread))
        dots += strand(car, start, out, aim, length * (1 - 0.75 * abs(k)), ramp, light + body, (wave, turn, droop), whirl)
    x, y, s, _ = dots[-1]
    car.hair.append((view(car, *mix(root, (x, y, s), 0.5))[2], dots, near, True))


def mane(car, at):
    run = car.beat is not None
    whirl = TAU * car.beat if run else 0
    for n in range(12):
        k = 0.2 + 0.78 * n / 11
        x, y, r, flat, way = crest(car, k)
        top = (x - way[1] * r * 0.94, y + way[0] * r * 0.94)
        for side in (-1, 1):
            seed = n * 2 + (side > 0)
            wild = h2(seed, 2)
            length = (7 + 9 * math.sin(math.pi * k * 0.85)) * (0.85 + 0.35 * h2(seed, 1)) * car.breed.flow
            root = (*top, side * 0.15)
            spread = (way[0] * 3.8, way[1] * 3.8, 0)
            near = ahead(car, top[0], side * 3)
            if run:
                lock(car, root, (-way[1], way[0], side * 0.8), (-1, -0.28 - 0.4 * wild, side * 0.14), min(length * 1.3, top[0] * 1.35 - 5), spread, seed, 0.45 + 0.4 * h2(seed, 5), whirl, near, -0.45)
            else:
                lock(car, root, (-way[1] * 0.5, way[0] * 0.8, side), (-0.3 + 0.3 * wild, -1, side * 0.17), length, spread, seed, 0.35, near=near)
    fall = unit((at(1, 0)[0] - at(0, 0)[0], at(1, 0)[1] - at(0, 0)[1]))
    for n, side in enumerate((-1, 1)):
        pull = (fall[0] - 1.1, fall[1] + 0.7, side * 0.2) if run else (fall[0], fall[1] - 0.1, side * 0.2)
        lock(car, at(0.8, 2.9, side * 0.4), (fall[0], fall[1] + 0.9, side * 0.2), pull, 5.5, (0, 0, 1.2), 60 + n, 0.2, whirl)


def tail(car):
    run = car.beat is not None
    whirl = TAU * car.beat if run else 0
    for n in range(11):
        row, ring = n / 10 - 0.5, h2(n, 4)
        root = (-20 + 0.6 * ring, 25.6 + 1.2 * ring, row * 2.4)
        full = (1 - 0.6 * abs(row)) * (0.75 + 0.25 * h2(n, 6)) * car.breed.flow
        if run:
            lock(car, root, (-0.8, 1.1, row * 0.5), (-1, -0.45 + 0.7 * (ring - 0.5), row * 0.4), 21 * full, (0, 2.8, 0.8), 80 + n, 0.65, whirl)
        else:
            lock(car, root, (-1, 0.6, row * 0.6), (-0.3 * ring, -1, row * 0.18), 26 * full, (3, 0, 1), 80 + n, 0.35)


def feather(car, root, way, chord, length, width, edge, tint, key, near):
    ramp, dots = car.breed.wings, []
    across = max(3, math.ceil(width / 0.4))
    for n in range(math.ceil(length / 0.4)):
        k = n * 0.4 / length
        half = width / 2 * min(1, (1 - k) * 3) ** 0.7 * (0.75 + 0.25 * min(1, k * 4))
        for i in range(across + 1):
            w = i / across * 2 - 1
            tone = 0 if k > 0.9 else max(0, (edge if w < -0.45 else 3) - tint)
            dots.append((*(p + q * k * length + r * w * half for p, q, r in zip(root, way, chord)), ramp[tone]))
    car.hair.append((key, dots, near, False))


def folded(car, side, near, key):
    for n in range(4, -1, -1):
        root, way = (3.4 - 0.5 * n, 28.6 - 2.3 * n, side * 6.9), unit((-1, 0.17 - 0.035 * n, -side * 0.03))
        feather(car, root, way, (0, 1, 0), 27 - 4.7 * n, 3.6, 0, n > 2, key - n * 0.02, near)
    for n in range(4, -1, -1):
        feather(car, (4.8 - 0.3 * n, 28.4 - 2.2 * n, side * 7.2), unit((-1, -0.1, 0)), (0, 1, 0), 7.5 - 0.5 * n, 3.4, 2, 0, key + 0.3 - n * 0.02, near)


def flap(beat, side):
    lift = math.radians(30 + 28 * math.cos(TAU * beat))
    turn = lift + math.radians(8 - 26 * math.sin(TAU * beat))
    return lift, turn, (0.1, math.sin(lift), side * math.cos(lift)), (-0.15, math.sin(turn), side * math.cos(turn))


def trail(bone, turn, side, sweep, back, down):
    return unit((0.2 * sweep - back, bone[1] * sweep - math.cos(turn) * down, bone[2] * sweep + side * math.sin(turn) * down))


def facing_sweep(car, side):
    def shown(sweep):
        total = 0
        for n in range(car.cut.phases):
            _, turn, _, bone = flap(n / car.cut.phases, side)
            (x, y, _), (x1, y1, _) = view(car, *bone), view(car, *trail(bone, turn, side, 0.5, *sweep))
            total += min(0.6, abs(x * y1 - y * x1))
        return total

    return max(SWEEPS, key=shown)


def spread(car, side, near, key):
    lift, bend, inner, outer = flap(car.beat, side)
    root = (3.5, 28.5, side * 4.6)
    elbow = tuple(p + q * 8 for p, q in zip(root, inner))
    hang, sweeping = (lift + bend) / 2, facing_sweep(car, side)
    under = view(car, 0.4, math.cos(hang), -side * math.sin(hang))[2] < 0
    for layer, (count, long, width, edge) in enumerate(((10, 1, 4, 0), (7, 0.6, 4.6, 1), (5, 0.3, 5, 2))):
        for n in range(count - 1, -1, -1):
            q = n / (count - 1)
            fold = ease(q * 1.5 - 0.25)
            bone, turn = unit(mix(inner, outer, fold)), lift + (bend - lift) * fold
            start = mix(root, elbow, q * 2) if q < 0.5 else tuple(p + r * (q - 0.5) * 17 for p, r in zip(elbow, outer))
            way = trail(bone, turn, side, 1.5 * max(0, q - 0.25) ** 1.2, *sweeping)
            length = (10 + 7 * math.sin(math.pi * min(1, q * 0.62))) * long
            feather(car, start, way, tuple(-p for p in bone), length, width, edge, 1 if under else 0, key + layer * 0.3 - n * 0.02, near)


def wings(car):
    for side in (-1, 1):
        (folded if car.beat is None else spread)(car, side, ahead(car, 0, side * 4), view(car, -4, 28, side * 9)[2])


def drawn(breed):
    def draw(car):
        car.breed = breed
        trunk(car)
        forelegs(car)
        hindlegs(car)
        neck(car)
        mane(car, head(car))
        tail(car)
        if breed.wings:
            wings(car)

    return draw


red_hare, horse, unicorn, pegasus = drawn(RED_HARE), drawn(HORSE), drawn(UNICORN), drawn(PEGASUS)


def stamp(car, canvas):
    for (x, y, s), facing, least, dots in car.marks:
        if view(car, *facing)[2] < least:
            continue
        px, py = spot(car, x, y, s)
        for name, dx, dy in dots:
            i = (py + dy) * canvas.w + px + dx
            if canvas.col[i] is not None and canvas.zb[i] <= y * car.breed.tall + 2.5:
                canvas.col[i] = name


def brush(car, canvas):
    body, w, loose, tall, breed = canvas.zb[:], canvas.w, {}, car.breed.tall, car.breed
    for _, dots, near, thick in sorted(car.hair, key=lambda strands: strands[0]):
        for x, y, s, name in dots:
            px, py = spot(car, x, y, s)
            i = py * w + px
            if 0 <= px < w and 0 <= py < canvas.h and y * tall > body[i] - 0.5:
                canvas.col[i], canvas.zb[i], canvas.tag[i] = name, y * tall, ahead(car, x, s, near)
                loose[i] = thick
    if breed.rim:
        src = canvas.col[:]
        for i, thick in loose.items():
            around = (i - 1, i + 1, i - w, i + w)
            left, right, up, down = (not 0 <= j < len(src) or src[j] is None for j in around)
            slight = not thick and up and (i + w * 2 >= len(src) or src[i + w * 2] is None)
            if thick is not None and not slight and (left != right or up != down or thick and (left or up)):
                canvas.col[i] = breed.rim
            elif breed.seam and any(src[j] is not None and j not in loose for j in around if 0 <= j < len(src)):
                canvas.col[i] = breed.seam


def mend(car, canvas):
    w, src, seen = canvas.w, canvas.col, set()
    for i, name in enumerate(src):
        if name is not None or i in seen:
            continue
        gap, queue = {i}, [i]
        while queue:
            j = queue.pop()
            for k in (j - 1, j + 1, j - w, j + w):
                if 0 <= k < len(src) and src[k] is None and k not in gap:
                    gap.add(k)
                    queue.append(k)
        seen |= gap
        if len(gap) <= HOLE:
            for j in sorted(gap):
                src[j], canvas.zb[j], canvas.tag[j] = car.breed.coat[1], canvas.zb[j - w], canvas.tag[j - w]


def smooth(canvas, coat):
    w, src = canvas.w, canvas.col[:]
    for i, name in enumerate(src):
        if name in coat:
            around = [src[j] for j in (i - 1, i + 1, i - w, i + w) if 0 <= j < len(src)]
            most = max(set(around), key=around.count)
            if name not in around and most in coat and around.count(most) > 2:
                canvas.col[i] = most


def finish(car, canvas):
    smooth(canvas, car.breed.coat)
    stamp(car, canvas)
    brush(car, canvas)
