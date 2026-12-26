import math

from petkit import TILT, horn, rump, trunk


def patch(pet, center, radii, way, angle, coat, part, rise=0.05):
    size = math.sqrt(sum(p * p for p in way))
    k = (rise + rise * rise / 2) / (1 - math.cos(math.radians(angle)) + rise)
    spot = tuple(c + p / size * r * k for c, p, r in zip(center, way, radii))
    pet.ball(spot, tuple(r * (1 - k + rise) for r in radii), coat, part)


def frame(coat, bib, sock, plump=0.0, thick=1.25):
    return {"body": (5.0, 3.3 + plump, 2.8 + plump * 0.6, 4.9), "coat": coat, "bib": bib, "sock": sock, "half": 2 + plump * 0.5, "thick": thick, "neck": 5.0}


def poise(pet, build):
    x, y, z = trunk(pet, build)
    return x, y, z if pet.sitting else build["body"][3] + build["neck"] + pet.hop


def flank(pet, build):
    long, wide, deep, tall = build["body"]
    if pet.sitting:
        return (0, -2.2, wide + 0.2), (wide + 0.5, wide + 0.3, wide + 0.2)
    return (0, 0, tall + pet.hop), (wide, long, deep)


def bands(pet, build, coat):
    (_, y, z), (a, b, c) = flank(pet, build)
    if not pet.sitting:
        for along in (-3.4, -0.6, 2.0):
            pet.ball((0, along, z + 0.6), (a + 0.1, 0.7, c - 0.1), coat, "body")
        return
    for up in (-0.4, 1.8):
        r = math.sqrt(1 - (up / c) ** 2) + 0.06
        pet.ball((0, y, z + up), (a * r, b * r, 0.6), coat, "body")
    pet.ball((0, 0.2, z + 4.2), (a - 0.8, a - 0.8, 0.6), coat, "body")


def slant(pet):
    return not pet.profile and not pet.frontal and pet.ahead[1] > 0


def skull(pet, x, y, z):
    return (min(x, 5.1) if slant(pet) and x < 5.6 else x), (y + 0.5 if pet.profile else y), z


def gaze(pet, head, color="OUT", x=2.7, z=1.0, back=2.0):
    for side in (-1, 1):
        way = (side, 0, 0) if pet.profile else (0, 1, 0)
        if pet.profile:
            at = (side, head[1] + back, head[2] + z + side * pet.right[1] * TILT)
        elif slant(pet):
            at = (side * 2.2, head[1] + 2.0, head[2] + z)
        else:
            at = (side * x, head[1] + 3.5, head[2] + z)
        pet.eye(at, way, color)


def snout(pet, head, radii, coat, size=None, drop=1.8):
    if not pet.profile:
        if size:
            pet.ball((0, head[1] + 3.0, head[2] - drop - (0.9 if slant(pet) else 0.5 if pet.sitting else 0)), size, coat, "head")
        return
    front = head[1] + radii[1] - 0.1
    pet.rod((0, front, head[2] - 1.5), (0, front, head[2] - 2.2), 1.0, 1.0, coat, "head", 3)
    pet.ball((0, front - 1.0, head[2] - 2.6), (3.0, 1.5, 1.1), coat, "head")


def brow(pet, head, coat):
    if pet.profile:
        pet.ball((0, head[1] + 1.7, head[2] + 1.0), (2.0, 3.0, 3.5), coat, "head")


def nose(pet, head, color, y=4.3):
    if pet.profile:
        pet.dot((0, head[1] + y, head[2] - 0.4), (0, 1, 0.2), color, "head")
        return
    pet.dot((0, head[1] + y, head[2] - (1.7 if slant(pet) else 0.6)), (0, 1, 0.2), color, "head", 1, 2 if pet.frontal else 1)


def ears(pet, head, coats, lining, wide=1.7, rows=4, at=3.2):
    for side, coat in zip((-1, 1), coats):
        part, near = "ear%d" % side, side * pet.right[1]
        if not pet.profile:
            level = near * at * TILT * 0.45 if slant(pet) else 0
            if slant(pet):
                pet.fused.add(part)
            horn(pet, (0, head[1], head[2] + 3.0 + level), side, at, wide, rows, coat)
            pet.dot((side * (at + 0.2), head[1] + 1, head[2] + (4.5 if slant(pet) else 4.0) + level), (0, 1, 0), lining, part, 2)
            continue
        pet.fused.add(part)
        y, r, x = (-2.0, min(wide, 2.3) * 1.15, side * 1.2) if near > 0 else (1.1, min(wide, 2.3) * 0.8, side * 0.8)
        for k in range(rows):
            z = math.floor(head[2] + 3.6 + k) + 0.5
            pet.ball((x, head[1] + y - k * 0.22, z + near * abs(x) * TILT), (0.8, r * (1 - k / rows) + 0.2, 0.8), coat, part)
        if near > 0:
            pet.dot((x, head[1] + y + 0.3, math.floor(head[2] + 1.6 + rows) + 0.5 + abs(x) * TILT), (side, 0, 0), lining, part, rows // 2)
    perk(pet, head, rows)


def bend(pet, part, root, way):
    def moved(spot):
        rise = max(0, spot[2] - root)
        return tuple(p + q * rise for p, q in zip(spot, way))
    pet.balls = [(moved(each[0]), *each[1:]) if each[3] == part else each for each in pet.balls]
    pet.dots = [(moved(each[0]), *each[1:]) if each[3] == part else each for each in pet.dots]


def perk(pet, head, rows):
    if pet.play != 1:
        return
    side, lean = pet.right[1] if pet.profile else 1, 2.2 / rows
    bend(pet, "ear%d" % side, head[2] + 3.4, (0, -lean, -0.2) if pet.profile else (side * lean, 0, -0.25))


def tabby(pet, head, lanes, size, coat, color):
    if pet.profile:
        for side in (-1, 1):
            for y, z in ((-1.8, 0.4), (-1.4, -1.6)):
                pet.dot((side, head[1] + y, head[2] + z + TILT), (side, 0, 0), color, "head", 1, 2)
        return
    for x in lanes:
        pet.rod((x, head[1] + 1.8, head[2] + 3.2), (x, head[1] - 3.4, head[2] + 2.2), size, size, coat, "head", 4)


def near(pet):
    return 0.8 if pet.right[1] > 0 else -0.8


def curl(pet, base, coat, tip, thin, tuft):
    y = base[1]
    if not pet.play:
        pet.rod(base, (4.4, y + 1.6, 1.2), thin + 0.1, thin, coat, "tail")
        pet.ball((4.8, y + 3.2, 1.2), (tuft, tuft + 0.2, tuft - 0.1), tip, "tail")
        return
    if not pet.frontal:
        x, low = near(pet), max(1.2, tuft)
        if pet.ahead[1] < -0.1:
            low = max(2.0, tuft + 0.7) if x < 0 else 2.0
        mid, end = ((x, y - 2.0, low + 0.2), (x * 1.6, y - 3.2, low + 2.8)) if pet.play > 0 else ((x, y - 1.8, low), (x * 1.6, y - 3.8, low))
    else:
        mid, end = ((4.4, y + 1.0, 1.4), (5.6, y + 1.6, 4.0)) if pet.play > 0 else ((4.2, y + 0.4, 1.2), (6.4, y + 0.6, 1.2))
    pet.rod(base, mid, thin + 0.1, thin, coat, "tail")
    pet.rod(mid, end, thin, thin, coat, "tail", 4)
    pet.ball(end, (tuft, tuft + 0.2, tuft - 0.1), tip, "tail")


def swing(pet):
    return pet.play * 1.6 if pet.profile else 0


def tail(pet, build, coat, tip, thin=1.0, tuft=1.1):
    base = rump(pet, build)
    if pet.sitting:
        curl(pet, base, coat, tip, thin, tuft)
        return
    if pet.frontal:
        bent = (4.4 + pet.sway * 0.6, base[1] - 1, base[2] - 1.6)
        end = (7 + pet.sway * 0.8, base[1] - 1, base[2] + 0.6)
    else:
        bent = (1.6 + pet.sway, base[1] - 2.2, base[2] + 2.4)
        end = (3.6 + pet.sway * 1.4, base[1] - 2.2 - swing(pet), base[2] + 5)
    pet.rod(base, bent, thin, thin, coat, "tail")
    pet.rod(bent, end, thin, thin, coat, "tail")
    pet.ball((end[0] + 0.2, end[1], end[2] + 0.6), (tuft, tuft, tuft - 0.1), tip, "tail")


def black(pet):
    build = frame("ink", "ink", "ink")
    head, radii = poise(pet, build), skull(pet, 5.1, 4.2, 4.1)
    pet.ball(head, radii, "ink", "head")
    brow(pet, head, "ink")
    snout(pet, head, radii, "ink")
    nose(pet, head, "S3")
    gaze(pet, head, "F3")
    ears(pet, head, ("ink", "ink"), "S3")
    tail(pet, build, "ink", "ink")


def tuxedo(pet):
    build = frame("ink", "milk", "milk")
    head, radii = poise(pet, build), skull(pet, 5.1, 4.2, 4.1)
    pet.ball(head, radii, "ink", "head")
    brow(pet, head, "ink")
    snout(pet, head, radii, "milk", (2.8, 1.6, 1.6), 2.0)
    nose(pet, head, "Q1")
    gaze(pet, head, "F3")
    ears(pet, head, ("ink", "ink"), "Q1")
    tail(pet, build, "ink", "milk", 1.0, 1.2)


def cheese(pet):
    build = frame("ginger", "milk", "milk", 0.5, 1.35)
    head, radii = poise(pet, build), skull(pet, 5.4, 4.4, 4.2)
    pet.ball(head, radii, "ginger", "head")
    brow(pet, head, "ginger")
    snout(pet, head, radii, "milk", (2.8, 1.7, 1.6), 1.8)
    nose(pet, head, "Q1", 4.5)
    gaze(pet, head)
    tabby(pet, head, (-2, 0, 2), 0.8, "tiger", "F1")
    bands(pet, build, "tiger")
    ears(pet, head, ("ginger", "ginger"), "Q2")
    tail(pet, build, "ginger", "tiger", 1.2, 1.3)


def calico(pet):
    build = frame("milk", "milk", "milk")
    head, radii = poise(pet, build), skull(pet, 5.1, 4.2, 4.1)
    pet.ball(head, radii, "milk", "head")
    brow(pet, head, "milk")
    snout(pet, head, radii, "milk")
    fore = (-1.0 if pet.sitting else -0.8) if pet.profile else -0.9 if slant(pet) else -0.2
    back = not pet.profile and pet.ahead[1] < 0
    patch(pet, head, radii, (-0.9, 0.1, 0.7) if back else (-0.8, fore, 0.9), 48 if back else 46, "ginger", "head")
    patch(pet, head, radii, (0.9, 0.0, 0.7) if back else (0.8, fore, 0.9), 48 if back else 46, "ink", "head")
    nose(pet, head, "Q1")
    gaze(pet, head)
    center, size = flank(pet, build)
    patch(pet, center, size, (-0.9, -0.2, 0.6), 42, "ink", "body")
    patch(pet, center, size, (0.8, -0.4, 0.7), 46, "ginger", "body")
    ears(pet, head, ("ginger", "ink"), "Q2")
    tail(pet, build, "ginger", "ink", 1.0, 1.2)


def grey(pet):
    build = frame("slate", "slate", "slate")
    head, radii = poise(pet, build), skull(pet, 5.1, 4.2, 4.1)
    pet.ball(head, radii, "slate", "head")
    brow(pet, head, "slate")
    snout(pet, head, radii, "slate")
    nose(pet, head, "Q1")
    gaze(pet, head)
    ears(pet, head, ("slate", "slate"), "Q1", 1.9, 4)
    tail(pet, build, "slate", "slate")


def white(pet):
    build = frame("snow", "snow", "snow", 0.4)
    head, radii = poise(pet, build), skull(pet, 5.3, 4.3, 4.1)
    pet.ball(head, radii, "snow", "head")
    brow(pet, head, "snow")
    snout(pet, head, radii, "snow")
    for side in () if slant(pet) else (-1, 1):
        pet.ball((side * 3.8, head[1] + 0.6, head[2] - 1.8), (1.7, 1.8, 1.7), "snow", "head")
    nose(pet, head, "Q1", 4.4)
    gaze(pet, head)
    ears(pet, head, ("snow", "snow"), "Q2")
    tail(pet, build, "snow", "snow", 1.5, 2.0)


def siamese(pet):
    build = frame("cream", "cream", "seal", -0.2, 1.15)
    head, radii = poise(pet, build), skull(pet, 5.0, 4.2, 4.0)
    pet.ball(head, radii, "cream", "head")
    brow(pet, head, "cream")
    snout(pet, head, radii, "seal", (2.4, 1.7, 1.5), 2.2)
    nose(pet, head, "K1")
    gaze(pet, head)
    ears(pet, head, ("seal", "seal"), "W4", 1.9, 5)
    tail(pet, build, "seal", "seal", 0.9, 1.0)


def fold(pet):
    build = frame("silver", "milk", "milk", 0.5, 1.4)
    head, radii = poise(pet, build), skull(pet, 5.7, 4.6, 4.5)
    pet.ball(head, radii, "silver", "head")
    brow(pet, head, "silver")
    snout(pet, head, radii, "milk", (2.8, 1.8, 1.6), 1.8)
    nose(pet, head, "Q1", 4.7)
    gaze(pet, head)
    tabby(pet, head, (-1.2, 1.2), 0.8, "smoke", "C1")
    bands(pet, build, "smoke")
    for side in (-1, 1):
        part, near = "ear%d" % side, side * pet.right[1]
        if not pet.profile:
            root, end = ((3.2, 0.2, 4.2), (3.4, 1.8, 3.2)) if slant(pet) else ((3.6, 0.4, 3.6), (3.9, 3.2, 2.6))
            pet.rod(*((side * x, head[1] + y, head[2] + z) for x, y, z in (root, end)), 1.5, 0.6, "smoke", part, 4)
            continue
        pet.fused.add(part)
        if near > 0:
            pet.rod((side * 1.6, head[1] - 2.0, head[2] + 4.6), (side * 4.4, head[1] + 0.8, head[2] + 4.2), 1.4, 0.6, "smoke", part, 4)
        else:
            pet.ball((side, head[1] + 1.8, head[2] + 4.0), (0.8, 1.2, 1.2), "smoke", part)
    tail(pet, build, "silver", "smoke", 1.4, 1.5)


def path(pet, spots, sizes, coat, part, n=4):
    for a, b, ra, rb in zip(spots, spots[1:], sizes, sizes[1:]):
        pet.rod(a, b, ra, rb, coat, part, n)


def tufts(pet, center, spots, size, coat, part):
    for x, y, z in spots:
        for side in (-1, 1) if x else (1,):
            pet.ball((side * x, center[1] + y, center[2] + z), (size, size, size), coat, part)


def plume(pet, build, coat, tip, size=2.0):
    x, y, z = rump(pet, build)
    if pet.sitting:
        mid, root, end = (5.6, y + 2.6, size), (5.8, y + 3.2, size * 0.9), (5.0, y + 5.4, size * 0.7)
        if pet.play and not pet.frontal:
            x = near(pet)
            mid, root, end = ((x, y - 1.8, size), (x, y - 2.4, size + 1.0), (x * 1.6, y - 2.8, size + 3.6)) if pet.play > 0 else ((x, y - 1.4, size), (x, y - 2.2, size * 0.9), (x * 1.6, y - 4.4, size * 0.8))
        elif pet.play:
            mid, root, end = ((5.4, y + 1.8, size), (5.8, y + 2.2, size + 1.0), (6.4, y + 2.6, size + 3.4)) if pet.play > 0 else ((5.4, y + 1.0, size), (6.0, y + 1.0, size * 0.9), (7.6, y + 1.8, size * 0.8))
        path(pet, [(x, y, z), (3.6, y + 0.2, size) if mid[0] > 5 else (mid[0] / 2, y - 0.6, size), mid], (size * 0.7, size, size * 0.9), coat, "tail")
        pet.rod(root, end, size * 0.9, size * 0.5, tip, "tail", 3)
        return
    drift = pet.sway * 0.8
    if pet.frontal:
        spots = [(x, y, z), (4.4 + drift * 0.6, y - 1.4, z - 1.4), (6.8 + drift, y - 1.6, z + 0.6)]
        end = (7.8 + drift * 1.2, y - 1.6, z + 3.2)
    else:
        spots = [(x, y, z), (1.2 + drift * 0.6, y - 2.4, z + 1.8), (2.4 + drift, y - 3.0, z + 4.6)]
        spots[2] = (spots[2][0], spots[2][1] - swing(pet) * 0.5, spots[2][2])
        end = (2.8 + drift * 1.2, y - 2.4 - swing(pet) * 1.2, z + 6.8)
    path(pet, spots, (size * 0.6, size * 0.9, size), coat, "tail")
    pet.rod(spots[-1], end, size, size * 0.5, tip, "tail", 4)


def coated(coat, bib, sock, plump=0.6):
    return {**frame(coat, bib, sock, plump, 1.4), "neck": 5.2}


def persian(pet):
    build = {**coated("butter", "custard", "custard", 0.8), "body": (4.6, 4.1, 3.4, 4.4)}
    head, radii = poise(pet, build), skull(pet, 5.9, 4.3, 4.6)
    ruff = (0, head[1] - 0.8, head[2] - 3.8)
    pet.ball(ruff, (5.2, 3.6, 2.8), "custard", "ruff")
    tufts(pet, ruff, ((4.6, 0, -1.0), (2.6, 2.4, -1.6), (0, 3.0, -2.0)), 1.4, "custard", "ruff")
    pet.ball(head, radii, "custard", "head")
    tufts(pet, head, ((4.6, 0, -2.8),) if slant(pet) else ((5.0, 0, -1.4), (4.6, 0, -2.8), (5.2, 0, 0.4)), 1.3, "custard", "head")
    if pet.profile:
        pet.rod((0, head[1] + 3.9, head[2] - 0.4), (0, head[1] + 3.9, head[2] - 2.4), 1.0, 1.0, "custard", "head", 4)
    patch(pet, head, radii, (0, 0, 1), 44, "gold", "head")
    pet.ball((0, head[1] + 3.2, head[2] - 2.2), (2.4, 1.3, 1.3), "milk", "head")
    pet.dot((0, head[1] + 4.2, head[2] - (1.8 if slant(pet) else 0.8)), (0, 1, 0.2), "R3", "head")
    if pet.frontal:
        pet.dot((0, head[1] + 4.4, head[2] - 1.8), (0, 1, 0.2), "T5", "head")
    gaze(pet, head)
    ears(pet, head, ("gold", "gold"), "Q1", 1.4, 3, 3.9)
    plume(pet, build, "butter", "custard", 2.2)


def bengal(pet):
    build = frame("honey", "ivory", "honey", 0.1, 1.3)
    head, radii = poise(pet, build), skull(pet, 5.1, 4.2, 4.0)
    pet.ball(head, radii, "honey", "head")
    brow(pet, head, "honey")
    snout(pet, head, radii, "ivory", (2.6, 1.6, 1.5), 1.8)
    nose(pet, head, "R3")
    gaze(pet, head)
    tabby(pet, head, (-1.6, 1.6), 0.7, "bark", "W2")
    center, size = flank(pet, build)
    for side in (-1, 1):
        for y, z in ((-0.85, 0.4), (-0.3, 0.72), (0.4, 0.66), (-0.42, 0.0), (0.14, 0.12)):
            patch(pet, center, size, (side * math.sqrt(max(0.05, 1 - y * y - z * z)), y, z), 14, "bark", "body")
        if not pet.sitting:
            for n, y in enumerate((3.4, -3.4)):
                pet.ball((side * 3.0, y, 4.0 + pet.hop), (0.7, 0.8, 0.6), "bark", "leg%d%d" % (n, side))
    ears(pet, head, ("honey", "honey"), "Q2", 1.7, 4)
    tail(pet, build, "honey", "bark", 1.1, 1.3)


def munchkin(pet):
    pet.hop = min(pet.hop, 1)
    build = {"body": (5.6, 3.6, 2.7, 3.2), "coat": "cocoa", "bib": "milk", "sock": "milk", "half": 2.1, "thick": 1.3, "neck": 4.9}
    head, radii = poise(pet, build), skull(pet, 5.5, 4.0 if pet.profile else 4.4, 4.2)
    pet.ball(head, radii, "cocoa", "head")
    brow(pet, head, "cocoa")
    snout(pet, head, radii, "milk", (3.0, 1.7, 1.6), 1.9)
    nose(pet, head, "Q1", 4.5)
    gaze(pet, head)
    ears(pet, head, ("cocoa", "cocoa"), "Q2")
    tail(pet, build, "cocoa", "milk", 1.1, 1.3)


def sphynx(pet):
    build = frame("skin", "skin", "skin", -0.5, 1.05)
    head, radii = poise(pet, build), skull(pet, 4.9, 4.2, 3.9)
    pet.ball(head, radii, "skin", "head")
    brow(pet, head, "skin")
    snout(pet, head, radii, "skin", (2.3, 1.5, 1.3), 1.7)
    nose(pet, head, "R3")
    for z in (2.0, 3.2) if pet.frontal else (3.2,) if slant(pet) else ():
        r = math.sqrt(1 - (z / radii[2]) ** 2)
        pet.ball((0, head[1] + 0.3, head[2] + z), (radii[0] * r * 0.7, radii[1] * r, 0.4), "rose", "head")
    gaze(pet, head)
    ears(pet, head, ("skin", "skin"), "Q1", 2.5, 6, 3.7)
    for side in (-1, 1):
        if not pet.profile:
            pet.dot((side * 4.0, head[1] + 1, head[2] + 5.6), (0, 1, 0), "Q1", "ear%d" % side, 3, 2)
    if not pet.sitting:
        for y in (-3.0, 2.2):
            pet.ball((0, y, 5.2 + pet.hop), (2.9, 0.5, 2.5), "rose", "body")
    tail(pet, build, "skin", "skin", 0.6, 0.6)


def ragdoll(pet):
    build = coated("frost", "frost", "frost", 0.5)
    head, radii = poise(pet, build), skull(pet, 5.1, 4.3, 4.2)
    ruff = (0, head[1] - 0.4, head[2] - 3.8)
    pet.ball(ruff, (4.4, 3.4, 2.4), "frost", "ruff")
    tufts(pet, ruff, ((3.4, 0.6, -1.2), (0, 3.0, -1.6)), 1.4, "frost", "ruff")
    pet.ball(head, radii, "taupe", "head")
    brow(pet, head, "taupe")
    tufts(pet, head, ((4.4, 0, -2.0),), 1.6, "frost", "head")
    snout(pet, head, radii, "frost", (2.2, 1.7, 1.5) if pet.frontal else (3.0, 1.7, 1.7), 2.5 if pet.frontal else 2.2)
    nose(pet, head, "Q1", 4.5)
    gaze(pet, head)
    ears(pet, head, ("taupe", "taupe"), "Q2")
    plume(pet, build, "taupe", "taupe", 2.1)


def norway(pet):
    build = coated("timber", "cream", "cream", 0.6)
    head, radii = poise(pet, build), skull(pet, 5.3, 4.3, 4.1)
    ruff = (0, head[1] - 0.3, head[2] - (4.8 if pet.sitting else 4.0))
    pet.ball(ruff, (4.8, 3.6, 2.8), "cream", "ruff")
    tufts(pet, ruff, ((4.2, 0.4, -1.0), (2.2, 2.4, -1.8), (0, 2.8, -2.4)), 1.4, "cream", "ruff")
    pet.ball(head, radii, "timber", "head")
    brow(pet, head, "timber")
    tufts(pet, head, ((4.4, 0.2, -2.0),), 1.6, "timber", "head")
    snout(pet, head, radii, "cream", (2.2, 1.7, 1.5), 2.2)
    nose(pet, head, "R3", 4.5)
    gaze(pet, head)
    tabby(pet, head, (-2, 0, 2), 0.8, "bark", "W2")
    bands(pet, build, "bark")
    ears(pet, head, ("timber", "timber"), "E2", 1.8, 5)
    plume(pet, build, "timber", "bark", 2.3)


KINDS = {
    "cat_black": black,
    "cat_cheese": cheese,
    "cat_calico": calico,
    "cat_grey": grey,
    "cat_white": white,
    "cat_siamese": siamese,
    "cat_tuxedo": tuxedo,
    "cat_fold": fold,
    "cat_persian": persian,
    "cat_bengal": bengal,
    "cat_munchkin": munchkin,
    "cat_sphynx": sphynx,
    "cat_ragdoll": ragdoll,
    "cat_norway": norway,
}
