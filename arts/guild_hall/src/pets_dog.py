import math
from functools import partial

from petkit import TILT, eyes, horn, on, rump, trunk


def mark(pet, center, radii, way, size, coat, part):
    length = math.sqrt(sum(p * p for p in way))
    spot = tuple(c + r * p / length for c, r, p in zip(center, radii, way))
    pet.ball(spot, size if isinstance(size, tuple) else (size, size, size), coat, part)


def fluff(pet, center, radii, count, size, coat, part, low=-1.0, curl=None):
    for i in range(count):
        z = 1 - (i + 0.5) / count * (1 - low)
        turn, flat = i * 2.399963, math.sqrt(1 - z * z)
        spot = (center[0] + radii[0] * flat * math.cos(turn), center[1] + radii[1] * flat * math.sin(turn), center[2] + radii[2] * z)
        pet.ball(spot, (size, size, size), curl if curl and i % 3 == 0 else coat, part)


def path(pet, spots, radii, coat, part, n=4):
    for a, b, ra, rb in zip(spots, spots[1:], radii, radii[1:]):
        pet.rod(a, b, ra, rb, coat, part, n)


def poise(pet, build):
    x, y, z = trunk(pet, build)
    long, _, _, tall = build["body"]
    rest, level = long + 0.2, tall + build["neck"]
    if not pet.sitting:
        return x, rest, level + pet.hop
    across, along = pet.ahead
    if abs(across) > 0.1:
        y = rest - round((rest - y) * across) / across
    slope = (y - rest) * along * TILT
    return x, y, level + slope + round(z - level - slope)


def slant(pet):
    return not (pet.profile or pet.frontal)


def base(head):
    return math.floor(head[2] + 0.2)


def brink(pet, head):
    return round(head[1] + pet.brow)


def muzzle(pet, head, radii, coat, out, drop, reach=2, rows=4, chin=None, wide=2, back=2):
    x, y, z = head
    if not pet.profile:
        spot = (x, y + out, z - drop)
        pet.ball(spot, radii, coat, "head")
        pet.dot((x, spot[1] + radii[1] * 0.9, spot[2] + radii[2] * 0.5 + 0.4), (0, 1, 0.4), "OUT", "head", 1, wide)
        return
    front, foot = brink(pet, head), base(head) - 4
    tip, half = front + reach, max(0, rows / 2 - 1.4)
    for up in (-half, half):
        pet.rod((x, front - back + 1.2, foot + rows / 2 + up), (x, tip - 1.2, foot + rows / 2 + up), 1.2, 1.2, coat, "head", 6)
    if chin:
        pet.rod((x, front - back, foot + 0.5), (x, tip - 0.55, foot + 0.5), 0.55, 0.55, chin, "head", 9)
        pet.ball((x, tip - 2.4, foot + 0.5), (3.6, 2.2, 0.6), chin, "head")
    pet.dot((x, tip, foot + rows - 0.5), (0, 1, 0), "OUT", "head")
    for side in (-1, 1):
        pet.dot((side, tip - 1.5, foot + rows - 0.5 + side * pet.right[1] * TILT), (side, 0, 0), "S0", "head")


def blaze(pet, head, radii, coat, spots, wide):
    for z in spots:
        size = (2.4, 0.6, 0.9) if pet.profile else (wide, 0.7, 0.9)
        mark(pet, head, radii, (0, math.sqrt(1 - z * z), z), size, coat, "head")


def stare(pet, head, radii, x, z, look="OUT"):
    for side in (-1, 1):
        if not pet.profile:
            spot, way = on(head, radii, side * x, z)
            pet.eye((spot[0], spot[1], spot[2] + 1), way, look, 1)
        elif side * pet.right[1] > 0:
            pet.eye((side * 3.0, brink(pet, head) - 2.5, base(head) + 1.5 + 3.0 * TILT), (side, 0, 0), look)


def skull(pet, build, radii, coat):
    head = poise(pet, build)
    pet.brow = radii[1]
    pet.ball(head, radii, coat, "head")
    return head


def pricks(pet, head, coat, lining, at, rows, wide, splay=0.2, tip=None, top=3.0, tips=2):
    for side in (-1, 1):
        part, back, lift, slim = "ear%d" % side, -0.4, 0, 1
        pet.fused.add(part)
        if pet.profile:
            near = side * pet.right[1] > 0
            back, lift, slim = (-1.7, 1.6, 0.85) if near else (1.1, -1.4, 0.7)
            if not near:
                pet.far.add(part)
        for k in range(rows):
            r = wide * slim * (1 - (k / rows) ** 1.6) + 0.35
            pet.ball((side * (at + k * splay), head[1] + back, head[2] + top + k + lift), (r, max(0.8, r * 0.9), 0.9), tip if tip and k >= rows - tips else coat, part)
        if lining and pet.profile and near:
            pet.dot((side * (at + 1), head[1] + back + 0.5, head[2] + top + 2.0 + lift), (side, 0, 0), lining, part, 2)
        elif lining and not pet.profile:
            pet.dot((side * (at + splay * 2), head[1] + 1, head[2] + top + 2.3), (0, 1, 0), lining, part, 2, 1 if wide < 2 else 2)


def flaps(pet, head, coat, at, top, drop, flare, thin, thick, back=0.8, bounce=0.5):
    lift = pet.hop * bounce
    if pet.profile:
        back, top, drop = 1.9, top + 1.4, drop - 1.0
    for side in (-1, 1):
        part = "ear%d" % side
        pet.fused.add(part)
        if side * pet.right[1] < -0.9:
            continue
        root = (side * at, head[1] - back, head[2] + top)
        pet.rod(root, (side * (at + flare + lift), head[1] - back + 0.2, head[2] - drop + lift), thin, thick, coat, part)


def curl(pet, base, size, coat, tip):
    side = 2.0 if pet.frontal else 0.5
    drift = pet.sway * 0.7
    x, y, z = base
    if pet.sitting:
        spots = [(x, y + 0.6, z - 0.6), (x + side * 0.3, y - 2.0, z + 0.2), (x + side * 0.6, y - 3.2, z + 2.6), (x + side, y - 2.0, z + 4.8)]
        spots = [swish(pet, spot, k * 1.6) for k, spot in enumerate(spots)]
        path(pet, spots, (size * 0.8, size * 0.85, size * 0.85, size * 0.8), coat, "tail")
        pet.rod(spots[-1], swish(pet, (x + side, y - 0.4, z + 4.6), 5.4), size * 0.85, size * 0.7, tip, "tail", 3)
        return
    spots = [(x, y, z), (x + drift * 0.4, y - 1.8, z + 2.2), (x + side * 0.6 + drift, y - 1.0, z + 4.4), (x + side + drift, y + 1.0, z + 4.8)]
    spots = [swish(pet, spot, k * 1.4) for k, spot in enumerate(spots)]
    path(pet, spots, (size * 0.8, size, size, size * 0.9), coat, "tail")
    pet.rod(spots[-1], swish(pet, (x + side * 1.4 + drift, y + 2.0, z + 3.4), 4.4), size * 0.9, size * 0.7, tip, "tail", 3)


def swish(pet, spot, reach, rise=0, back=0):
    if not pet.play:
        return spot
    x = pet.play * (abs(spot[0]) + reach)
    if back and slant(pet) and x * pet.right[1] < 0 < pet.ahead[1]:
        x, back = 0, back + 1
    return x, spot[1] - back, spot[2] + rise


def flick(pet, side):
    return 1 if pet.play == side else 0


def low(pet):
    return 0.3 if pet.ahead[1] > 0.9 else 1


def torso(pet, build, at=0.5):
    long, wide, deep, tall = build["body"]
    if pet.sitting:
        low, high = wide + 0.8, tall + 1.6
        thick = wide * (1 - 0.18 * at)
        return (0, 2.8 * at - 1.4, low + (high - low) * at), (thick, thick, thick)
    return (0, 0, tall + pet.hop), (wide, long, deep)


def retriever(pet, coat="butter", pale="ivory", ear="wheat", look="OUT"):
    build = {"body": (5.2, 3.9, 3.1, 5.1), "coat": coat, "bib": pale, "sock": pale, "half": 2.1, "thick": 1.5, "neck": 5.2}
    slant = not (pet.profile or pet.frontal)
    radii = (4.8, 4.4, 4.4) if slant else (5.0, 4.6, 4.5)
    head = skull(pet, build, radii, coat)
    muzzle(pet, head, (2.3, 2.4, 1.8) if slant else (2.7, 2.4, 1.8), pale, 3.8, 1.7)
    if not pet.profile:
        pet.dot((0, head[1] + 6.0, head[2] - 1.8), (0, 1, 0), "Q1", "head", 1, 2)
    stare(pet, head, radii, 0.56, 0.12, look)
    flaps(pet, head, ear, 4.2, 1.6, 1.6, 0.6, 1.3, 1.7)
    base = rump(pet, build)
    if pet.sitting:
        path(pet, [base, swish(pet, (2.4, base[1] - 0.8, 1.8), -1.8, 0.6, 1.0), swish(pet, (5.4, base[1] + 0.8, 1.8), 1.2, 3.2, 2.6)], (1.4, 2.0, 1.2), coat, "tail")
        return
    drift = pet.sway * 1.4
    path(pet, [base, swish(pet, (drift * 0.6, base[1] - 2.4, base[2] + 1.6), 2.0), swish(pet, (drift, base[1] - 4.2, base[2] + 3.6 * low(pet)), 4.6)], (1.2, 1.9, 0.9), coat, "tail")
    for k in range(3):
        pet.ball(swish(pet, (drift * (0.5 + k * 0.2), base[1] - 2.0 - k * 1.1, base[2] - 0.6 + k * 1.2 * low(pet)), 1.6 + k * 1.2), (1.0, 1.1, 1.4), pale, "tail")


def husky(pet):
    build = {"body": (5.1, 3.6, 3.0, 5.1), "coat": "wolf", "bib": "frost", "sock": "frost", "half": 2, "thick": 1.4, "neck": 5.0}
    radii = (5.1, 4.3, 4.2)
    head = skull(pet, build, radii, "wolf")
    if not pet.profile:
        pet.ball((0, head[1] + 0.7, head[2] - (0.3 if slant(pet) else 0.8)), radii, "frost", "head")
    for side in (-1, 1):
        pet.ball((side * 2.7, head[1] + 1.6, head[2] - 1.8), (2.5, 2.5, 2.2), "frost", "head")
        if not pet.profile:
            pet.ball((side * 2.5, head[1] + 1.8, head[2] + (1.3 if slant(pet) else 0.7)), (2.5, 2.4, 2.8), "frost", "head")
        elif side * pet.right[1] > 0:
            pet.ball((side * 3.4, brink(pet, head) - 2.8, base(head) + 1 + 3.4 * TILT), (2.0, 2.8, 2.6), "frost", "head")
        horn(pet, (0, head[1], head[2] + 3.0), side, 3.0, 1.8, 5, "wolf")
        if not pet.profile:
            pet.dot((side * 3.2, head[1] + 1, head[2] + 4.3), (0, 1, 0), "E2", "ear%d" % side, 2)
    muzzle(pet, head, (2.0, 2.2, 1.5), "frost", 3.9, 1.6)
    stare(pet, head, radii, 0.52, 0.26 if slant(pet) else 0.02)
    curl(pet, rump(pet, build), 1.6, "wolf", "frost")


def shiba(pet, coat="auburn", pale="ivory", brow=None, look="OUT", arch=False, cape=None):
    build = {"body": (4.8, 3.5, 2.9, 4.9), "coat": coat, "bib": pale, "sock": pale, "half": 2, "thick": 1.3, "neck": 5.0}
    radii = (5.1, 4.3, 4.2)
    head = skull(pet, build, radii, coat)
    for side in (-1, 1):
        pet.ball((side * 2.7, head[1] + 1.4, head[2] - 2.6), (2.4, 2.4, 1.6), pale, "head")
        horn(pet, (0, head[1], head[2] + 3.0), side, 3.0, 1.8 if pet.profile or pet.frontal else 1.5, 4, cape or coat)
        if not pet.profile:
            pet.dot((side * 3.2, head[1] + 1, head[2] + 4.3), (0, 1, 0), "Q2", "ear%d" % side, 2)
            if brow:
                spot, way = on(head, radii, side * 0.42, 0.8)
                pet.dot(spot, way, brow, "head")
        elif arch:
            pet.dot((side * 3.0, brink(pet, head) - 2, base(head) + 3.5 + 3.0 * TILT), (side, 0, 0), brow, "head", 1, 2)
    muzzle(pet, head, (2.0, 2.2, 1.5), pale, 3.9, 1.9)
    stare(pet, head, radii, 0.5, 0.26, look)
    curl(pet, rump(pet, build), 1.8, cape or coat, pale)
    if cape:
        saddle(pet, build, cape, 1.5)
        pet.ball((0, head[1] - 1.2, head[2] + 2.6), (3.2, 2.8, 2.0), cape, "head")
        flank = ((-3.4, 3.6), (-2.0, 5.4), (-0.6, 7.2)) if pet.sitting else ((-3.8, 6.8), (-2.2, 5.0), (-0.6, 6.8), (1.0, 5.0))
        for side in (-1, 1):
            for y, z in flank:
                pet.dot((side * 3.3, y, z + pet.hop + 1.3), (side, 0, 0.2), "S0", "body")
            pet.dot((side * 1.6, head[1] - 0.6 - side * 0.8, head[2] + 4.0), (0, 0, 1), "S0", "head")


def pomeranian(pet, coat="apricot", pale="puff", mask="cream", look="OUT"):
    build = {"body": (3.8, 3.8, 3.2, 4.2), "coat": coat, "bib": coat, "sock": pale, "half": 1.8, "thick": 1.1, "neck": 5.2}
    radii = (4.9, 4.2, 4.2)
    head = skull(pet, build, radii, coat)
    center, _ = torso(pet, build)
    if not pet.sitting:
        fluff(pet, center, (3.8, 4.0, 2.6), 24, 1.4, coat, "body")
    ruff = (0, head[1] - 2.2, head[2] - 1.8)
    pet.fused.update(("ruff", "head"))
    pet.ball(ruff, (6.0, 3.4, 4.8), coat, "ruff")
    fluff(pet, ruff, (5.4, 3.2, 4.8), 30, 1.0, coat, "ruff")
    for x in (-3.0, 0, 3.0):
        pet.ball((x, head[1] + 0.8, head[2] - 4.0 - (1.0 if x == 0 else 0)), (1.9, 1.8, 1.7), pale, "ruff")
    for x, z in ((-4.4, 0.8), (4.4, 0.8), (-4.8, -1.4), (4.8, -1.4), (-4.0, -3.4), (4.0, -3.4)):
        pet.ball((x, head[1] - 0.4, head[2] + z), (1.2, 1.2, 1.0), coat, "head")
    if not pet.profile:
        pet.ball((0, head[1] + 2.4, head[2] - 2.4), (3.0, 2.2, 1.6), mask, "head")
    muzzle(pet, head, (1.7, 1.6, 1.3), mask, 3.8, 1.6, 1, 3, None, 1)
    stare(pet, head, radii, 0.5, 0.3 if slant(pet) else 0.1, look)
    for side in (-1, 1):
        dip = flick(pet, side)
        horn(pet, (0, head[1], head[2] + 3.4 - dip * 1.2), side, 2.7 + dip * 1.4, 1.3, 3, coat)
    x, y, z = rump(pet, build)
    tail = swish(pet, (pet.sway * 0.6, y - 0.4, z + 2.2), 1.6)
    pet.ball(tail, (2.4, 2.0, 2.6), pale, "tail")
    fluff(pet, tail, (2.4, 2.0, 2.6), 12, 0.9, pale, "tail", -0.4)
    pet.ball((0, y + 1.8, z + 1.8), (2.2, 2.0, 2.4), coat, "body")


def corgi(pet):
    build = {"body": (6.0, 3.7, 2.9, 3.6), "coat": "honey", "bib": "frost", "sock": "frost", "half": 2.2, "thick": 1.3, "neck": 5.0}
    radii = (5.0, 4.2, 4.0)
    head = skull(pet, build, radii, "honey")
    blaze(pet, head, radii, "frost", (0.98,) if slant(pet) else (0.8, 0.95), 0.9)
    muzzle(pet, head, (2.3, 2.2, 1.6), "frost", 3.8, 1.8)
    stare(pet, head, radii, 0.56, 0.36 if slant(pet) else 0.06)
    for side in (-1, 1):
        dip = flick(pet, side)
        horn(pet, (0, head[1], head[2] + 2.8 - dip), side, 3.4 + dip, 2.3, 6, "honey")
        if not pet.profile:
            pet.dot((side * (3.7 + dip), head[1] + 1.2, head[2] + (5.4 if slant(pet) else 3.8) - dip), (0, 1, 0), "Q2", "ear%d" % side, 2, 2)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.ball((pet.play * 1.8, y + 1.6, 2.4), (3.6, 2.4, 2.4), "frost", "body")
        return
    wag = pet.play * 1.8 if pet.play else pet.sway * 0.7
    for side in (-1, 1):
        pet.ball((side * 1.6 + wag, y + 0.6, z - 1.4), (2.2, 2.4, 2.4), "frost", "rump%d" % side)
    pet.ball((wag * 1.6, y - 1.4, z + 1.4), (1.1, 1.0, 1.0), "honey", "tail")


def dachshund(pet):
    build = {"body": (7.2, 3.0, 2.6, 3.7), "coat": "choco", "bib": "fawn", "sock": "fawn", "half": 1.8, "thick": 1.2, "neck": 4.6}
    radii = (4.4, 4.0, 3.7)
    head = skull(pet, build, radii, "timber")
    if pet.profile:
        muzzle(pet, head, None, "timber", 0, 0, 3, 4, "fawn")
    else:
        tip = (0, head[1] + 5.4, head[2] - 1.6)
        pet.rod((0, head[1] + 2.4, head[2] - 0.8), tip, 2.0, 1.4, "timber", "head")
        pet.rod((0, head[1] + 3.2, head[2] - 1.9), (0, tip[1], tip[2] - 0.5), 1.9, 1.2, "fawn", "head")
        pet.dot((0, tip[1] + 1.3, tip[2] + 1.0), (0, 1, 0.4), "OUT", "head", 1, 2)
    stare(pet, head, radii, 0.56, 0.1)
    flaps(pet, head, "bark", 3.6, 1.2, 2.8, 0.6, 1.2, 1.7, 0.8, 0.5 if pet.frontal else 0)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.rod((x, y, z - 0.8), swish(pet, (3.6, y - 1.6, 1.0), 3.6, 4.4, 1.6), 1.0, 0.7, "choco", "tail")
        return
    pet.rod((x, y, z), swish(pet, (pet.sway * 1.4, y - 3.0, z + 1.8 * low(pet)), 4.0, 0.6), 1.0, 0.7, "choco", "tail")


def poodle(pet):
    build = {"body": (4.6, 3.0, 2.7, 5.4), "coat": "cocoa", "bib": "cocoa", "sock": "cocoa", "half": 2, "thick": 1.2, "neck": 5.0}
    radii = (4.7, 4.2, 3.9) if slant(pet) and pet.ahead[1] > 0 else (4.2, 4.0, 3.9)
    head = skull(pet, build, radii, "mocha")
    muzzle(pet, head, (1.7, 2.6, 1.4), "mocha", 4.0, 1.6)
    stare(pet, head, radii, 0.52, 0.0)
    if pet.profile:
        pet.ball((0, head[1] + 1.2, base(head) - 3.4), (2.4, 2.0, 1.2), "mocha", "head")
    knot = (0, head[1] - (1.6 if pet.profile else 0.8), head[2] + 3.4)
    pet.fused.update(("knot", "ear-1", "ear1"))
    pet.ball(knot, (3.8, 3.4, 2.4), "cocoa", "knot")
    fluff(pet, knot, (3.3, 2.9, 1.8), 20, 1.1, "cocoa", "knot", 0.0, "curl")
    for side in (-1, 1):
        puff = (side * (4.6 + pet.hop * 0.2), head[1] - (2.2 if pet.profile or slant(pet) and pet.ahead[1] > 0 else 0.8), head[2] - 1.0 + pet.hop * 0.3)
        pet.ball(puff, (2.2, 2.0, 2.7), "cocoa", "ear%d" % side)
        fluff(pet, puff, (1.4, 1.5, 2.2), 11, 0.9, "cocoa", "ear%d" % side, -1.0, None if pet.profile else "curl")
    center, size = torso(pet, build)
    if pet.sitting:
        fluff(pet, center, size, 24, 1.1, "cocoa", "body", -1.0, "curl")
    else:
        chest = (0, 1.8, center[2] + 0.2)
        fluff(pet, chest, (3.4, 3.0, 2.8), 22, 1.2, "cocoa", "body", -1.0, "curl")
    x, y, z = rump(pet, build)
    drift = pet.sway * 1.2
    end = swish(pet, (3.6, y - 0.6, 2.0), -2.4 if slant(pet) else 3.0, 0.4, 2.4) if pet.sitting else swish(pet, (drift, y - 2.0, z + 3.8), 4.4)
    pet.rod((x, y, z), end, 0.8, 0.8, "mocha", "tail")
    pet.ball(end, (1.7, 1.7, 1.7), "cocoa", "tail")
    fluff(pet, end, (1.5, 1.5, 1.5), 8, 0.9, "cocoa", "tail", -1.0, "curl")


def maltese(pet):
    build = {"body": (4.6, 3.6, 3.0, 4.4), "coat": "silk", "bib": "silk", "sock": "silk", "half": 2, "thick": 1.3, "neck": 5.0}
    radii = (4.7, 4.2, 4.1)
    head = skull(pet, build, radii, "silk")
    lift = pet.hop
    if not pet.sitting:
        for side in (-1, 1):
            for k, y in enumerate((-4.0, -2.0, 0.0, 2.0)):
                sweep = pet.sway * 0.5
                pet.rod((side * 2.6, y, 5.4 + lift), (side * (3.6 + (k % 2) * 0.5), y - 0.3 + sweep, 2.6 - (k % 2) * 1.2 + lift * 0.7), 1.3, 1.0, "silk", "lock%d%d" % (side, k))
    muzzle(pet, head, (2.0, 1.8, 1.5), "silk", 3.6, 1.7, 2)
    stare(pet, head, radii, 0.5, 0.1 if pet.frontal else 0.36)
    back = 1.9 if pet.profile else -0.2
    pet.fused.update(("ear-1", "ear1"))
    for side in (-1, 1):
        root = (side * 1.6, head[1] - back, head[2] + 3.4)
        bend = (side * 4.6, head[1] - back, head[2] + 0.6)
        end = (side * (5.2 + lift * 0.2), head[1] - back, head[2] - 4.0 + lift * 0.4)
        path(pet, [root, bend, end], (1.2, 1.5, 1.2), "linen", "ear%d" % side)
        pet.ball((side * 1.1, head[1] + 0.7, head[2] + 4.3), (1.1, 1.0, 0.9), "rose", "bow")
        if not pet.profile:
            pet.rod((0, head[1] - 0.2, head[2] + 4.6), (side * 1.7, head[1] - 0.6, head[2] + 6.2), 1.0, 1.0, "silk", "knot", 3)
    if pet.profile:
        pet.ball((0, head[1] + 0.2, head[2] + 4.2), (1.4, 1.4, 0.8), "rose", "bow")
        pet.ball((0, head[1] - 0.4, head[2] + 5.6), (1.7, 1.9, 1.2), "silk", "knot")
        pet.ball((0, head[1] - 0.8, head[2] - 5.0), (3.4, 2.8, 2.6), "silk", "body")
    x, y, z = rump(pet, build)
    drift = pet.sway * 0.8
    if pet.sitting:
        path(pet, [(x, y, z), swish(pet, (2.6, y - 0.8, 1.6), -1.8, 0.2, 1.0), swish(pet, (5.0, y + 1.2, 1.4), 2.0, 3.6, 3.0)], (1.4, 1.7, 1.1), "silk", "tail")
        return
    path(pet, [(x, y + 0.6, z), swish(pet, (drift, y - 0.6, z + 3.0), 2.4), swish(pet, (drift + 0.6, y - 2.6, z + 2.2), 3.6), swish(pet, (drift + 0.8, y - 3.2, z - 0.4), 4.4)], (1.2, 1.5, 1.5, 1.0), "silk", "tail")


def dalmatian(pet):
    build = {"body": (5.2, 3.3, 2.7, 5.4), "coat": "frost", "bib": "frost", "sock": "frost", "half": 1.9, "thick": 1.25, "neck": 5.0}
    radii = (4.8, 4.4, 4.3)
    head = skull(pet, build, radii, "frost")
    muzzle(pet, head, (2.3, 2.4, 1.7), "frost", 3.9, 1.7)
    stare(pet, head, radii, 0.56, 0.08)
    spot = 1.8 if pet.profile else 0.8
    pet.dot((0.6 if pet.right[0] > 0 else -0.6, head[1] - spot, head[2] + 4.2), (0, 0, 1), "S0", "head", 2, 2)
    long, wide, deep, tall = build["body"]
    slant = not (pet.profile or pet.frontal)
    if pet.sitting:
        flank, spine = ((-3.8, 2.6), (-1.6, 5.2), (0.6, 2.8)), ((-1.0, 3.0), (1.2, 5.4), (-0.6, 8.0))
    elif slant and pet.ahead[1] > 0:
        flank, spine = ((-1.2, 5.4),), ()
    elif slant:
        flank, spine = ((-4.4, 5.2), (0.6, 5.0)), ()
    else:
        flank, spine = ((-4.6, 5.8), (-2.2, 4.0), (0.0, 6.2), (2.4, 4.4)), ((1.0, 7.0),)
    for side in (-1, 1):
        for y, z in flank:
            pet.dot((side * wide * 0.9, y, z + pet.hop + 1.6), (side, 0, 0.2), "S0", "body", 2, 2)
    for x, z in spine:
        pet.dot((x, -long - 1.0, z + pet.hop - 1.0), (0, -1, 0.2), "S0", "body", 2, 2)
    if pet.profile:
        pet.ball((0, 0.6 - long, tall + 0.4 + pet.hop), (2.2, 1.4, 1.8), "frost", "body")
    flaps(pet, head, "dark", 4.0, 0.6 if pet.profile else 1.8, 1.8 if pet.profile else 1.2, 0.6, 1.1, 1.5, 0.8, 0.5 if pet.frontal else 0)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.rod((x, y, z - 0.8), swish(pet, (4.4, y - 0.4, 1.0), 2.6, 4.2, 2.4), 1.0, 0.8, "frost", "tail")
        return
    pet.rod((x, y, z), swish(pet, (pet.sway * 1.6, y - 2.8, z + 3.4 * low(pet)), 5.0), 1.0, 0.8, "frost", "tail")
    if pet.profile or pet.ahead[1] < 0:
        pet.ball(swish(pet, (pet.sway * 0.8, y - 1.5, z + 1.8), 2.0), (1.0, 0.9, 0.9), "dark", "tail")


def saddle(pet, build, coat, rise=0.7):
    long, wide, deep, tall = build["body"]
    if pet.sitting:
        pet.ball((0, -2.7, wide + 0.9), (wide + 0.3, wide + 0.2, wide), coat, "body")
        pet.rod((0, -2.0, wide + 1.2), (0, 0.6, tall + 1.8), wide, wide * 0.84, coat, "body")
        return
    for y, reach in ((1.3 - long, 2.8), (-0.4, long * 0.85)):
        pet.ball((0, y, tall + rise + pet.hop), (wide * 0.98, reach, deep * 0.92), coat, "body")


def jindo(pet):
    build = {"body": (4.9, 3.2, 2.7, 5.5), "coat": "paper", "bib": "paper", "sock": "paper", "half": 1.9, "thick": 1.3, "neck": 5.0}
    radii = (4.9, 4.3, 4.0)
    head = skull(pet, build, radii, "paper")
    muzzle(pet, head, (2.0, 2.1, 1.7), "paper", 3.8, 1.7)
    stare(pet, head, radii, 0.5, 0.06 if pet.frontal else 0.3)
    pricks(pet, head, "ivory", "Q2", 3.0, 4, 1.8)
    curl(pet, rump(pet, build), 1.6, "paper", "butter")


def beagle(pet):
    build = {"body": (5.1, 3.5, 2.9, 5.0), "coat": "frost", "bib": "frost", "sock": "frost", "half": 2, "thick": 1.35, "neck": 5.0}
    radii = (4.9, 4.4, 4.3)
    head = skull(pet, build, radii, "auburn")
    blaze(pet, head, radii, "frost", (0.8, 0.95), 0.8)
    muzzle(pet, head, (2.4, 2.4, 1.8), "frost", 3.8, 1.8)
    stare(pet, head, radii, 0.56, 0.1)
    flaps(pet, head, "mocha", 4.1, 1.8, 2.2, 0.5, 1.3, 1.9, 0.8, 0.5 if pet.frontal else 0)
    saddle(pet, build, "ink", 0.8)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.rod((x, y, z - 0.6), swish(pet, (3.8, y - 0.8, 1.2), 2.0, 3.0, 2.0), 1.1, 0.9, "ink", "tail")
        pet.ball(swish(pet, (4.6, y - 0.4, 1.4), 2.2, 3.8, 2.6), (1.2, 1.2, 1.1), "frost", "tail")
        return
    drift = pet.sway * 1.4
    pet.rod((x, y, z), swish(pet, (drift, y - 1.8, z + 3.2 * low(pet)), 3.2), 1.1, 1.0, "ink", "tail")
    pet.rod(swish(pet, (drift, y - 1.9, z + 3.8 * low(pet)), 3.8), swish(pet, (drift * 1.2, y - 2.0, z + 5.2 * low(pet)), 4.8), 1.0, 0.8, "frost", "tail", 3)


def pug(pet):
    build = {"body": (4.6, 4.2, 3.5, 4.9), "coat": "latte", "bib": "latte", "sock": "latte", "half": 2.6, "thick": 1.4, "neck": 4.6}
    radii = (5.3, 4.4, 4.3)
    head = skull(pet, build, radii, "latte")
    muzzle(pet, head, (2.9, 2.5, 1.9), "dark", 2.6, 2.5, 1, 4)
    stare(pet, head, radii, 0.56, 0.3 if slant(pet) else 0.12)
    if pet.frontal:
        for x in (-0.6, 0.6):
            pet.dot((x, head[1] + 3.8, head[2] + 2.8), (0, 1, 0.4), "P1", "head")
    for side in (-1, 1):
        part = "ear%d" % side
        pet.fused.add(part)
        if pet.profile:
            if side * pet.right[1] > 0:
                path(pet, [(side * 3.0, head[1] - 1.6, head[2] + 4.0), (side * 5.0, head[1] - 1.2, head[2] + 3.0)], (1.6, 0.9), "dark", part, 3)
        else:
            perk = flick(pet, side)
            path(pet, [(side * 3.0, head[1] - 0.4, head[2] + 3.8), (side * (4.6 + perk * 0.4), head[1] + 0.4, head[2] + 3.2 + perk * 0.8), (side * (5.4 + perk * 1.4), head[1] + 0.8, head[2] + 2.4 + perk * 1.8)], (1.1, 1.3, 0.8), "dark", part, 3)
    x, y, z = rump(pet, build)
    y -= 1.4 if pet.sitting else 0
    drift = pet.sway * 0.4
    for a, b, c in ((0, 0.0, 1.4), (0.2, -1.2, 2.2), (1.0, -1.4, 3.6), (0.4, -0.2, 4.6), (-0.6, 0.4, 3.6)):
        pet.ball((x + a + (pet.play * 2.2 if pet.play else drift), y + b, z + c), (1.0, 1.0, 1.0), "latte", "tail")


def frenchie(pet):
    build = {"body": (4.5, 4.0, 3.2, 4.7), "coat": "steel", "bib": "frost", "sock": "steel", "half": 2.7, "thick": 1.5, "neck": 4.6}
    radii = (5.4, 4.3, 4.1)
    head = skull(pet, build, radii, "pepper")
    if not pet.profile:
        for side in (-1, 1):
            pet.ball((side * 1.5, head[1] + 2.5, head[2] - 2.1), (2.0, 1.9, 1.8), "grey", "head")
    muzzle(pet, head, (1.6, 2.0, 1.6), "grey", 2.7, 2.1, 1, 4)
    stare(pet, head, radii, 0.6, 0.14)
    for side in (-1, 1):
        part = "ear%d" % side
        pet.fused.add(part)
        near = side * pet.right[1] > 0
        back, lift = (0.5, 0) if not pet.profile else (2.0, 2.2) if near else (-1.0, -0.6)
        if pet.profile and not near:
            pet.far.add(part)
        dip = flick(pet, side)
        pet.rod((side * 3.5, head[1] - back, head[2] + 2.8 + lift), (side * (4.3 + dip * 1.8), head[1] - back, head[2] + 5.4 + lift - dip * (2.4 if pet.profile else 1.6)), 1.8 if pet.profile else 2.1, 1.4 if pet.profile else 1.6, "steel", part)
        if not pet.profile:
            pet.dot((side * (4.0 + dip), head[1] + 1.2, head[2] + 5.3 - dip), (0, 1, 0), "Q1", part, 2, 2)
        elif near:
            pet.dot((side * 4.0, head[1] - 1.5, head[2] + 7.0 - dip), (side, 0, 0), "Q1", part, 2)
    x, y, z = rump(pet, build)
    pet.ball((pet.play * 1.8, y - 0.6, z + 0.8), (1.0, 0.9, 0.9), "steel", "tail")


def schnauzer(pet):
    build = {"body": (4.6, 3.4, 2.8, 5.2), "coat": "pepper", "bib": "frost", "sock": "frost", "half": 2, "thick": 1.45, "neck": 5.0}
    radii = (4.7, 4.3, 4.2)
    head = skull(pet, build, radii, "pepper")
    muzzle(pet, head, (2.3, 2.6, 1.5), "frost", 4.0, 2.4 if slant(pet) else 1.8, 2, 4)
    if pet.profile:
        front = brink(pet, head) + 2
        pet.rod((0, front - 1.4, base(head) - 4), (0, front - 1.5, base(head) - 5), 1.4, 1.4, "frost", "head", 3)
    else:
        for x in (-1.6, 0, 1.6):
            pet.rod((x, head[1] + 4.2, head[2] - 2.4), (x, head[1] + 4.4, head[2] - 4.4), 1.3, 1.0, "frost", "head", 3)
    stare(pet, head, radii, 0.56, 0.04)
    for side in (-1, 1):
        part = "ear%d" % side
        pet.fused.add(part)
        if pet.profile:
            pet.dot((side * 3.0, brink(pet, head) - 2, base(head) + 3.5 + 3.0 * TILT), (side, 0, 0), "L3", "head", 1, 2)
            if side * pet.right[1] > 0:
                path(pet, [(side * 2.8, head[1] - 2.0, head[2] + 4.3), (side * 4.6, head[1] - 1.0, head[2] + 3.2)], (1.6, 0.9), "wolf", part, 3)
            continue
        rise = 0.8 if slant(pet) else 0
        pet.rod((side * 1.5, head[1] + 3.0 - rise, head[2] + 3.2 + rise), (side * 3.4, head[1] + 2.4 - rise, head[2] + 2.9 + rise), 0.7, 0.7, "frost", "head", 3)
        perk = flick(pet, side)
        path(pet, [(side * 2.8, head[1] - 0.4, head[2] + 3.4), (side * (3.8 + perk * 0.4), head[1], head[2] + 4.6 + perk), (side * (4.8 + perk * 0.8), head[1] + 0.9, head[2] + 3.0 + perk * 2.8)], (1.3, 1.2, 0.9), "wolf", part, 3)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.rod((x, y, z), swish(pet, (x, y - 1.2, z + 1.6), 2.8, 1.2, 0.8), 1.1, 0.9, "pepper", "tail", 3)
        return
    pet.rod((x, y, z), swish(pet, (pet.sway * 0.9, y - 1.4, z + 2.8), 1.8), 1.1, 0.9, "pepper", "tail")


def border_collie(pet):
    build = {"body": (5.3, 3.5, 2.9, 5.2), "coat": "ink", "bib": "frost", "sock": "frost", "half": 2, "thick": 1.35, "neck": 5.0}
    radii = (4.9, 4.3, 4.2)
    head = skull(pet, build, radii, "ink")
    chest = (0, 0.6, build["body"][3] + 2.0) if pet.sitting else (0, 2.6, build["body"][3] + 0.4 + pet.hop)
    pet.ball(chest, (4.2, 2.6, 3.4), "frost", "ruff")
    blaze(pet, head, radii, "frost", (0.8, 0.95), 1.0)
    muzzle(pet, head, (2.0, 2.4, 1.6), "frost", 3.9, 1.8)
    stare(pet, head, radii, 0.56, 0.06, "F2")
    for side in (-1, 1):
        part = "ear%d" % side
        pet.fused.add(part)
        near = side * pet.right[1] > 0
        if pet.profile:
            back, lift = (2.4, 2.4) if near else (-0.6, -0.4)
            if not near:
                pet.far.add(part)
            path(pet, [(side * 3.0, head[1] - back, head[2] + 2.8 + lift), (side * 3.4, head[1] - back, head[2] + 5.0 + lift), (side * 3.8, head[1] - back + 1.5, head[2] + 4.2 + lift)], (1.6, 1.1, 0.7), "steel", part, 4)
        else:
            path(pet, [(side * 3.0, head[1] - 0.6, head[2] + 3.0), (side * 4.0, head[1] - 0.4, head[2] + 5.4), (side * 5.6, head[1] + 0.4, head[2] + 4.4)], (1.6, 1.1, 0.8), "steel", part, 4)
    x, y, z = rump(pet, build)
    if pet.sitting:
        path(pet, [(x, y, z), swish(pet, (2.6, y - 1.0, 1.9), -1.8, 0.6, 1.0)], (1.4, 1.9), "ink", "tail")
        pet.rod(swish(pet, (3.8, y - 0.6, 1.9), 1.0, 1.6, 1.8), swish(pet, (5.6, y + 0.8, 1.7), 1.4, 4.0, 2.8), 1.7, 1.0, "frost", "tail")
        return
    drift = pet.sway * 1.2
    path(pet, [(x, y, z), swish(pet, (drift * 0.6, y - 2.4, z - 0.4), 1.6), swish(pet, (drift, y - 4.0, z + 0.6), 3.4)], (1.2, 1.9, 1.9), "ink", "tail")
    pet.rod(swish(pet, (drift, y - 4.6, z + 1.2), 4.0), swish(pet, (drift * 1.2, y - 5.6, z + 2.8 * low(pet)), 5.2), 1.6, 0.8, "frost", "tail")


def chihuahua(pet):
    build = {"body": (3.7, 2.6, 2.2, 4.3), "coat": "almond", "bib": "cream", "sock": "cream", "half": 1.5, "thick": 1.0, "neck": 4.6}
    radii = (4.7, 4.0, 3.9)
    head = skull(pet, build, radii, "almond")
    muzzle(pet, head, (1.6, 1.7, 1.2), "cream", 3.5, 1.9, 1, 2, None, 1)
    stare(pet, head, radii, 0.54, 0.06)
    pricks(pet, head, "almond", "Q2", 3.4, 6, 2.5, 0.6, None, 2.4)
    x, y, z = rump(pet, build)
    if pet.sitting:
        pet.rod((x, y, z - 0.8), swish(pet, (3.4, y - 0.4, 1.0), 2.6, 4.4, 2.0), 0.9, 0.7, "almond", "tail")
        return
    drift = pet.sway * 1.2
    path(pet, [(x, y, z), swish(pet, (drift * 0.6, y - 2.0, z + 1.8), 3.0, -0.8), swish(pet, (drift, y - 1.6, z + 4.0), 5.8, -1.6)], (0.8, 0.8, 0.7), "almond", "tail")


def shepherd(pet):
    build = {"body": (5.6, 3.5, 2.9, 5.4), "coat": "tawny", "bib": "tawny", "sock": "tawny", "half": 2, "thick": 1.4, "neck": 5.0}
    radii = (4.9, 4.3, 4.1) if pet.profile or pet.frontal else (4.6, 4.1, 4.1)
    head = skull(pet, build, radii, "tawny")
    muzzle(pet, head, (2.0, 2.6, 1.6), "dark", 4.2, 2.3 if slant(pet) else 1.9)
    stare(pet, head, radii, 0.52, 0.26 if slant(pet) else 0.12)
    pricks(pet, head, "tawny", None if pet.profile else "S1", 3.0, 5, 2.0, 0.2, "dark")
    saddle(pet, build, "ink", 0.8)
    x, y, z = rump(pet, build)
    if pet.sitting:
        path(pet, [(x, y, z), swish(pet, (2.8, y - 0.8, 1.6), -1.8, 0.2, 1.0), swish(pet, (5.4, y + 0.8, 1.5), 1.4, 3.6, 2.6)], (1.3, 1.7, 1.0), "ink", "tail")
        return
    drift = pet.sway * 1.0
    path(pet, [(x, y, z), swish(pet, (drift * 0.6, y - 2.2, z - 1.0), 2.2, 0.6), swish(pet, (drift, y - 3.2, z - 3.0), 5.4, 2.4)], (1.2, 1.7, 1.1), "ink", "tail")


KINDS = {
    "retriever": retriever,
    "retriever_gold": partial(retriever, coat="honey", pale="yellow", ear="caramel"),
    "retriever_brown": partial(retriever, coat="timber", pale="tawny", ear="choco"),
    "retriever_black": partial(retriever, coat="ink", pale="steel", ear="dark", look="F3"),
    "husky": husky,
    "pomeranian": pomeranian,
    "pomeranian_white": partial(pomeranian, coat="silk", pale="linen", mask="silk"),
    "pomeranian_black": partial(pomeranian, coat="ink", pale="steel", mask="tawny", look="F3"),
    "pomeranian_brown": partial(pomeranian, coat="timber", pale="tawny", mask="fawn"),
    "shiba": shiba,
    "shiba_black": partial(shiba, coat="ink", pale="ivory", brow="W6", look="F3", arch=True),
    "shiba_white": partial(shiba, coat="ivory", pale="silk"),
    "shiba_sesame": partial(shiba, coat="auburn", pale="ivory", cape="sesame"),
    "corgi": corgi,
    "dachshund": dachshund,
    "poodle": poodle,
    "maltese": maltese,
    "dalmatian": dalmatian,
    "jindo": jindo,
    "beagle": beagle,
    "pug": pug,
    "frenchie": frenchie,
    "schnauzer": schnauzer,
    "border_collie": border_collie,
    "chihuahua": chihuahua,
    "shepherd": shepherd,
}
