import math

from petkit import TILT, on, rump, trunk


def hop(pet, most):
    return min(pet.hop, most)


def stubs(pet, front, hind, half, splay, tall, thick, coat, sock, lift, stride):
    for n, y in enumerate((front, hind)):
        for side in (-1, 1):
            lead = side * (1 if n == 0 else -1)
            swing = lead * pet.sway * stride if pet.step is not None else 0
            rise = 1 if lift and lead * (1 if pet.step == 1 else -1) > 0 else 0
            part = "leg%d%d" % (n, side)
            if side * pet.right[1] < -0.9:
                pet.far.add(part)
            foot = (side * (half + splay), y + swing, thick * 0.8 + rise)
            pet.rod((side * half, y, tall + lift), foot, thick, thick, coat, part, 4)
            pet.ball((foot[0] + side * 0.2, foot[1] + 0.6, foot[2]), (thick, thick + 0.5, thick * 0.8), sock, part)


def swing(pet, spots, turns, rises=(0, 0), floor=0.8):
    if not pet.play:
        return spots
    pick = 0 if pet.play > 0 else 1
    (ox, oy, _), last = spots[0], len(spots) - 1
    bent = []
    for k, (x, y, z) in enumerate(spots):
        turn = math.radians(turns[pick]) * k / last
        dx, dy = x - ox, y - oy
        bent.append((ox + dx * math.cos(turn) - dy * math.sin(turn), oy + dx * math.sin(turn) + dy * math.cos(turn), max(min(z, floor), z + rises[pick] * k / last)))
    return tuple(bent)


def rear(pet):
    return pet.ahead[1] < -0.1


def slanted(pet):
    return not pet.frontal and not pet.profile and not rear(pet)


def stare(pet, head, radii, x, z, color="OUT", back=0, up=0):
    if not pet.profile:
        back = up = 0
    for side in (-1, 1):
        spot, way = on(head, radii, side * x, z)
        pet.eye((spot[0], spot[1] - back, spot[2] + 1 + up), way, color, 2 if pet.profile else 1)


def near(pet, side):
    return not pet.profile or side * pet.right[1] > 0


def blush(pet, head, radii, front, slant, flank):
    x, z = front if pet.frontal else flank if pet.profile else slant
    for side in (-1, 1):
        spot, way = on(head, radii, side * x, z)
        if pet.facing(way) > 0.4:
            pet.dot(spot, way, "Q1", "head")


def turtle(pet):
    lift = hop(pet, 1)
    roll = pet.sway * 0.5 if pet.step is not None else 0
    low = 0 if pet.sitting else 2
    if pet.sitting:
        for side in (-1, 1):
            pet.ball((side * 4.8, 3.6, 1), (1.7, 2.2, 1), "moss", "front%d" % side)
            pet.ball((side * 4.6, -4.8, 1), (1.6, 1.8, 1), "moss", "hind%d" % side)
    else:
        stubs(pet, 3.4, -4.4, 3.4, 0.6, 3, 1.6, "moss", "moss", lift, 1.3)
    mid = (roll, -1.2, low + 2.6 + lift)
    pet.ball(mid, (6.7, 6.6, 1.6), "cream", "rim")
    pet.ball((roll, mid[1], mid[2] + 0.8), (5.8, 6, 5.4), "shell", "shell")
    for x, y, r in ((0, 0.2, 2.0), (0, -3.9, 1.5), (0, 4.2, 1.4), (3.3, 2.0, 1.4), (-3.3, 2.0, 1.4), (3.3, -1.9, 1.4), (-3.3, -1.9, 1.4)):
        rise = (1 - (x / 5.8) ** 2 - (y / 6) ** 2) ** 0.5 * 5.4
        pet.ball((roll + x * 0.94, mid[1] + y * 0.94, mid[2] + 0.8 + rise * 0.9), (r, r, r * 0.75), "scute", "shell")
    tail = swing(pet, ((roll, -6.6, low + 1.8 + lift), (roll * 2, -8.8, low + 1)), (50, -50), (1.4, -1.4))
    pet.rod(*tail, 1.1, 0.6, "moss", "tail", 4)
    head, radii = (0 if slanted(pet) else roll * 0.5, 6.4 + (pet.play if pet.profile else 0), low + 5.4 + lift + (0 if pet.profile else pet.play)), (4.3, 3.9, 3.9)
    pet.rod((roll, 3, low + 2.8 + lift), (head[0], 5.4, head[2] - 1.6), 2.4, 2.4, "moss", "head", 3)
    pet.ball(head, radii, "moss", "head")
    for side in (-1, 1):
        spot, way = on(head, radii, side * (0.7 if slanted(pet) and side * pet.right[1] > 0 else 0.58), 0.08)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, "OUT", 1 if pet.frontal else 2)
    blush(pet, head, radii, (0.7, -0.62), (0.7, -0.62), (0.88, -0.45))


def wings(pet, root, beat, hide, skin):
    wide = 2.4 if pet.frontal else 0
    for side in (-1, 1):
        part = "wing%d" % side
        base = (side * 2.2, root[1], root[2])
        tips = ((side * (6.4 + wide + beat[0]), root[1] - 2.0, root[2] + beat[1]), (side * (7.6 + wide + beat[0]), root[1] - 4.6, root[2] + beat[1] * 0.45), (side * (5.4 + wide * 0.5 + beat[0] * 0.5), root[1] - 5.6, root[2] + beat[1] * 0.05 - 0.6))
        for a, b in zip(tips, tips[1:]):
            for t in (0, 0.2, 0.4, 0.6, 0.8, 1):
                end = tuple(p + (q - p) * t for p, q in zip(a, b))
                pet.rod(base, tuple(p + (q - p) * 0.88 for p, q in zip(base, end)), 0.8, 0.7, skin, part, 9)
        pet.rod(base, tips[0], 1.1, 0.7, hide, part, 7)


def dragon(pet, hide="ember", skin="flame", horn="bone", nostril="H1", scale="F1", look="OUT"):
    build = {"body": (4.8, 3.7, 3.3, 4.9), "coat": hide, "bib": skin, "sock": hide, "half": 2.2, "thick": 1.5, "neck": 5.2}
    head, radii = trunk(pet, build), (4.9, 4.3, 4.2)
    long, _, deep, tall = build["body"]
    chest = (0, 2.0, tall + 0.4) if pet.sitting else (0, long - 1.0, tall - 0.4 + pet.hop)
    pet.ball(chest, (3.0, 2.7, deep), skin, "body")
    if not pet.sitting:
        pet.ball((0, 0, tall - 1.5 + pet.hop), (2.9, long - 0.4, 2.1), skin, "body")
    for rise, wide in ((-0.9, 3), (0.6, 3)) if pet.sitting else ((-2.2, 2), (-0.2, 3)):
        pet.dot((0, chest[1] + 2.7, chest[2] + rise + 0.5), (0, 1, 0), scale, "body", 1, wide)
    pet.ball(head, radii, hide, "head")
    snout = (0, head[1] + 3.8, head[2] - 1.6)
    if not pet.frontal and not rear(pet):
        pet.rod((0, head[1] + 2.0, head[2] - 1.5), (0, head[1] + (4.6 if pet.profile else 5.4), head[2] - 1.6), 2.2, 1.9, hide, "head")
    else:
        pet.ball(snout, (2.8, 2.2, 1.7), hide, "head")
    for side in (-1, 1):
        pet.dot((side * 1.2, snout[1] + 1.8, snout[2] + 0.4), (side * 0.5, 1, 0.3), nostril, "head")
        back, up = (0, 0) if not pet.profile else (-1.4, 0.8) if near(pet, side) else (1.6, -0.8)
        pet.fused.add("horn%d" % side)
        if not near(pet, side):
            pet.far.add("horn%d" % side)
        pet.rod((side * 2.6, head[1] - 0.6 + back, head[2] + 3 + up), (side * 3.6, head[1] - (1.4 if pet.profile else 2.2) + back, head[2] + 6.4 + up), 0.9 if pet.profile else 1.2, 0.6, horn, "horn%d" % side, 5)
    stare(pet, head, radii, 0.56, 0.12, look)
    beat = {None: (0, 4.5), 0: (0.4, 6.4), 1: (1.0, 2.6), 2: (0.4, 6.4), 3: (1.0, 2.6)}[pet.step]
    if pet.play:
        beat = (0.4, 7.0) if pet.play > 0 else (1.2, 2.0)
    wings(pet, (0, -1.6, 7.6) if pet.sitting else (0, 0.4, 7 + pet.hop), beat, hide, skin)
    base = rump(pet, build)
    if pet.sitting:
        base, end, tuft = swing(pet, (base, (5, base[1] + 1.4, 1.4), (5.4, base[1] + 3.6, 1.6)), (30, -16 if rear(pet) else -30), (1, -1))
        pet.rod(base, end, 1.7, 1.0, hide, "tail")
        pet.ball(tuft, (1.6, 1.8, 1.2), skin, "tail")
        return
    bend = (pet.sway, base[1] - 3.2, base[2] - 1.6)
    tip = (pet.sway * 2 + 1, base[1] - 6, base[2] + 0.8)
    pet.rod(base, bend, 1.9, 1.3, hide, "tail")
    pet.rod(bend, tip, 1.3, 0.8, hide, "tail")
    pet.ball((tip[0], tip[1] - 0.6, tip[2] + 1), (1.7, 1.4, 1.7), skin, "tail")


def scaled(draw, *colors):
    return lambda pet: draw(pet, *colors)


def crocodile(pet):
    lift = hop(pet, 1)
    low = 0 if pet.sitting else 1.4
    if pet.sitting:
        for side in (-1, 1):
            pet.ball((side * 4.2, 3.0, 0.9), (1.5, 2.2, 0.9), "swamp", "front%d" % side)
            pet.ball((side * 4.0, -4.0, 1.4), (1.6, 2.2, 1.4), "swamp", "hind%d" % side)
    else:
        stubs(pet, 2.4, -4.4, 2.9, 0.9, 3, 1.5, "swamp", "swamp", lift, 1.6)
    mid = low + 2.9 + lift
    pet.ball((0, -1.2, mid), (3.8, 5.6, 2.9), "swamp", "body")
    pet.ball((0, -0.8, mid - 1.2), (3.6, 5.4, 1.8), "cream", "body")
    wave = pet.sway * 1.2 if pet.step is not None else 0
    if pet.sitting:
        path = ((0, -5, 2.4), (2.8, -8.2, 1.8), (7, -7.4, 1.3))
    elif pet.frontal:
        path = ((0, -5.4, mid), (4.4 + wave * 0.5, -7.4, 2.2), (9 + wave, -6.6, 1.4))
    else:
        path = ((0, -5.4, mid), (-wave, -9.2, mid - 1.2), (wave, -12.6, mid - 1.2))
    if pet.sitting and pet.right[1] < -0.1 and slanted(pet):
        path = swing(pet, path, (-95, -65), (2.4, 0.6))
    elif pet.sitting and pet.frontal and not rear(pet):
        path = swing(pet, path, (0, 24), (3.2, 0))
    else:
        path = swing(pet, path, (28, -14 if rear(pet) and pet.frontal else -28), (1.6, -1.6))
    pet.rod(path[0], path[1], 2.4, 1.6, "swamp", "tail")
    pet.rod(path[1], path[2], 1.6, 0.8, "swamp", "tail")
    for y in (0.6, -1.8, -4.2):
        pet.ball((0, y, mid + 2.9 - (y + 1.2) ** 2 * 0.05), (0.8, 0.8, 1.3), "ridge", "ridge")
    for t in () if pet.ahead[1] > 0.9 else (0.55, 1.2):
        a, b = path[int(t):int(t) + 2]
        spot = [p + (q - p) * (t % 1) for p, q in zip(a, b)]
        pet.ball((spot[0], spot[1], spot[2] + 2.3 - t * 0.5), (0.7, 0.7, 1.1), "ridge", "ridge")
    head, radii = (0, 4.4, mid + 3), (4.7, 3.9, 3.4)
    pet.ball(head, radii, "swamp", "head")
    blunt = pet.frontal or rear(pet)
    if blunt:
        pet.ball((0, head[1] + 2.4, head[2] - 2.2), (3.6, 3.2, 1.6), "cream", "jaw")
        pet.ball((0, head[1] + 5.4, head[2] - 2.6), (3.2, 3.6, 1.5), "cream", "jaw")
        pet.ball((0, head[1] + 3.0, head[2] - 0.6), (3.6, 3.2, 2.2), "swamp", "snout")
        pet.ball((0, head[1] + 5.8, head[2] - 0.9), (3.2, 3.6, 1.8), "swamp", "snout")
    else:
        for along in (2.4, 4.0, 5.4, 6.8):
            pet.ball((0, head[1] + along, head[2] - 2.4), (3.1, 2.0, 1.5), "cream", "jaw")
            pet.ball((0, head[1] + along + 0.2, head[2] - 0.8), (3.2, 2.1, 1.9), "swamp", "snout")
    for side in (-1, 1):
        if blunt:
            pet.ball((side * 1.4, head[1] + 7.8, head[2] + 0.7), (1.0, 1.0, 0.9), "swamp", "snout")
        pet.dot((side * 1.4, head[1] + (8.8 if blunt else 7.8), head[2] + (0.9 if blunt else 0.7)), (side * 0.4, 1, 0.3), "V0", "snout")
        gaze(pet, (side * 2.8, head[1] + 0.8, head[2] + (2.7 if blunt or pet.profile else 2.8 if pet.sitting else 3.4)), 2.1, side, "swamp")


def gaze(pet, center, r, side, coat):
    if pet.profile and side * pet.right[1] < 0:
        return
    part = "eye%d" % side
    if slanted(pet):
        center = (center[0], center[1], center[2] + max(0, center[0] * pet.right[1]) * 2 * TILT)
    pet.ball(center, (r, r, r), coat, part)
    if rear(pet):
        return
    out, fore = pet.right[1] * 0.7, max(0, pet.ahead[1]) * 0.7
    pet.eye((center[0] + r * out, center[1] + r * fore, center[2] + 0.4 + r * 0.7 * TILT), (out, fore, 0.1), "OUT", 1, part)


def lizard(pet, hide="azure", stripe="yellow", jaw="cream", look="OUT"):
    lift = hop(pet, 1)
    wave = pet.sway if pet.step is not None else 0
    if pet.sitting:
        for side in (-1, 1):
            pet.rod((side * 1.6, 2.6, 3), (side * 3.0, 3.4, 0.8), 1.0, 1.0, hide, "front%d" % side, 4)
            pet.ball((side * 3.2, 4.0, 0.7), (1.1, 1.5, 0.7), hide, "front%d" % side)
            pet.ball((side * 2.8, -3.6, 1), (1.6, 1.9, 1), hide, "hind%d" % side)
        spine = ((0, 3, 4.4), (0, -4.6, 1.9))
        curl = -1 if pet.right[0] * pet.right[1] > 0.1 else 1
        if pet.frontal:
            path = ((0, -4.6, 1.8), (3.6, -5.8, 1.1), (7.4, -4.4, 0.9), (9.6, -2, 0.9))
        else:
            path = ((0, -4.8, 1.8), (curl * 1.8, -8.4, 1.2), (curl * 4.8, -10, 1.1), (curl * 7.4, -8.8, 1.6))
    else:
        stubs(pet, 2.6, -3.4, 1.8, 2.0, 2.6, 0.95, hide, hide, lift, 2)
        mid = 3.5 + lift
        spine = ((0, 3.6, mid + 0.4), (wave * 0.6, -4.4, mid))
        if pet.frontal:
            path = ((0, -4.6, mid), (3.4 + wave * 0.5, -7, mid - 0.4), (7.2 + wave, -7.4, mid + 1), (8 + wave * 1.4, -7, mid + 4.6))
        else:
            path = ((0, -4.6, mid), (-wave * 1.4, -8.8, mid - 0.8), (wave, -12.2, mid + 1), (wave * 1.4, -12, mid + 4.4))
    neck, hip = spine
    pet.rod(neck, hip, 2.3, 1.8, hide, "body", 7)
    pet.rod((neck[0], neck[1] + 0.2, neck[2] + 1.3), (hip[0], hip[1] - 0.2, hip[2] + 1.2), 1.25, 1.2, stripe, "body", 9)
    head, radii = (0, neck[1] + 2.2, neck[2] + 3.6), (4.2, 3.9, 3.3)
    pet.rod((0, neck[1] - 0.2, neck[2] + 0.2), (0, head[1] - 1, head[2] - 0.8), 2.1, 2.2, hide, "head", 3)
    pet.ball(head, radii, hide, "head")
    if pet.profile:
        pet.rod((0, head[1] + 2.0, head[2] - 0.8), (0, head[1] + 4.8, head[2] - 1.0), 2.2, 1.7, hide, "head")
        pet.rod((0, head[1] + 1.4, head[2] - 2.2), (0, head[1] + 4.6, head[2] - 2.0), 1.7, 1.4, jaw, "head")
    else:
        pet.ball((0, head[1] + 3.4, head[2] - 0.9), (2.5, 2.9, 1.5), hide, "head")
        pet.ball((0, head[1] + 2.9, head[2] - 2.1), (3.1, 2.9, 1.5), jaw, "head")
    pet.rod((0, head[1] + (0.6 if slanted(pet) else 1.8), head[2] + (2.6 if slanted(pet) else 2.3)), (0, head[1] - 3, head[2] + 1.4), 1.0, 1.15, stripe, "head", 8)
    stare(pet, head, radii, 0.52, 0.2, look, 1 if pet.sitting else 0)
    path = swing(pet, path, (28, -36 if slanted(pet) else -28), (1.6, -1.6))
    for a, b, ra, rb, coat in zip(path, path[1:], (1.6, 1.1, 0.8), (1.1, 0.8, 0.6), (hide, hide, stripe)):
        pet.rod(a, b, ra, rb, coat, "tail")


def frog(pet):
    lift = pet.hop
    step = pet.step
    push = (0, 2.6, 3.4, 0.6)[step] if step is not None else 0
    fore = (-0.8, 0.6, 1.6, 1.6)[step] if step is not None else 0
    low = 0 if pet.sitting or step == 0 else 0.8
    splay = 6.2 if pet.sitting else 5.2
    for side in (-1, 1):
        if side * pet.right[1] < -0.9:
            pet.far.update(("hind%d" % side, "front%d" % side))
        pet.ball((side * 4.3, -2.4 - push * 0.5, low + 2.4 + lift), (1.9, 3.0, 2.3), "leaf", "hind%d" % side)
        if side * pet.right[1] > -0.9:
            pet.ball((side * 4.3, -3.6 - push * 0.5, low + 4.2 + lift), (1.3, 1.2, 0.9), "spot", "hind%d" % side)
        pet.ball((side * splay, -0.4 - push * 1.6, 0.8 + lift * 0.8), (1.4, 2.6, 0.8), "leaf", "hind%d" % side)
        pet.rod((side * 2.8, 2.8, low + 2.8 + lift), (side * 3.0, 3.8 + fore, 0.8 + lift), 1.1, 1.0, "leaf", "front%d" % side, 4)
        pet.ball((side * 3.2, 4.4 + fore, 0.7 + lift), (1.2, 1.4, 0.7), "leaf", "front%d" % side)
    body = (0, -1.2, low + 3.4 + lift)
    puff = {0: 0, 1: 1.0, -1: 0.4}[pet.play]
    pet.ball(body, (4.3 + puff, 5, 3.4 + puff * 0.8), "leaf", "body")
    if pet.ahead[1] > -0.5:
        pet.ball((0, 1.6, low + 2.8 + lift), (3.6, 3.2, 2.6), "cream", "body")
    for x, y, z, r in ((0, -4.6, 2.2, 1.2), (1.8, -3.2, 2.8, 1.0), (-1.8, -3.2, 2.8, 1.0)):
        pet.ball((x * (1 + puff * 0.2), (body[1] + y * 0.8) - puff * 0.4, body[2] + z * 0.8 + puff * 0.7), (r, r, r), "spot", "body")
    head, radii = (0, 2, low + 6.6 + lift + (1 if pet.play < 0 else 0)), (5.7, 4.4, 3.3)
    pet.ball(head, radii, "leaf", "head")
    pet.ball((0, head[1] + 0.5, head[2] - 1.5), (5.1, 4.1, 2.1), "cream", "head")
    if puff:
        pet.ball((0, head[1] + 2.4 + puff, head[2] - 2.8), (2.6 + puff * 1.6, 1.8 + puff, 1.4 + puff), "cream", "throat")
    for x, y, z, r in () if pet.ahead[1] > 0.5 else ((0, -3.4, 1.6, 1.3), (-3, -2.6, 1.6, 0.9), (3, -2.6, 1.6, 0.9)):
        pet.ball((x, head[1] + y, head[2] + z), (r, r, r), "spot", "head")
    for side in (-1, 1):
        gaze(pet, (side * 3.3, head[1] + 0.8, head[2] + 3.0), 2.2, side, "leaf")
    blush(pet, head, radii, (0.7, 0), (0.7, 0), (0.92, 0.1))


MARKS = ((0, 0.92, 3, 2), (-0.42, 0.8, 2, 1), (0.42, 0.8, 2, 1))


def white_tiger(pet):
    build = {"body": (5.2, 4.5, 3.5, 5.0), "coat": "frost", "bib": "frost", "sock": "frost", "half": 2.5 if pet.profile else 2.7, "thick": 2.0, "neck": 5.0}
    x, y, z = trunk(pet, build)
    head, radii = (x, y, z if pet.sitting else 10 + pet.hop), (5.5, 4.4, 4.3)
    pet.ball(head, radii, "frost", "head")
    if pet.profile:
        pet.rod((0, head[1] + 2.0, head[2] - 1.7), (0, head[1] + 4.0, head[2] - 1.8), 2.2, 1.9, "frost", "head")
    for side in (-1, 1):
        part, back, up = "ear%d" % side, 0, 0
        pet.ball((side * 3.6, head[1] + 0.8, head[2] - 1.8), (2.2, 2.0, 1.9), "frost", "head")
        pet.ball((side * 1.2, head[1] + 3.6, head[2] - 1.7), (1.7, 1.5, 1.3), "frost", "head")
        if pet.profile:
            back, up = (-1.6, 1.8) if near(pet, side) else (2.0, -1.4)
            pet.fused.add(part)
            if not near(pet, side):
                pet.far.add(part)
            pet.ball((side * 4.0, head[1] - 0.6 + back, head[2] + 3.4 + up), (1.4, 1.7, 1.8), "dark", part)
            if near(pet, side):
                pet.ball((side * 5.0, head[1] - 0.2 + back, head[2] + 3.4 + up), (0.9, 0.9, 1.1), "pink", part)
        else:
            pet.ball((side * 4.2, head[1] - 1.2, head[2] + 3.6), (2.0, 1.7, 2.0), "dark", part)
            pet.ball((side * 4.1, head[1] + 0.1, head[2] + 3.4), (1.5, 0.9, 1.5), "frost", part)
            pet.ball((side * 4.0, head[1] + 0.7, head[2] + 3.2), (0.9, 0.7, 1.0), "pink", part)
            pet.ball((side * 4.4, head[1] - 2.5, head[2] + 3.6), (0.9, 0.9, 0.9), "frost", part)
        for up in (0.4, -1.8):
            pet.ball((side * 4.9, head[1] + (-1.6 if pet.profile else 0.5), head[2] + up), (1.1, 1.5, 0.5), "dark", "head")
    crown = ((-3.4, 2.2),) if pet.profile else ((-0.4, 1.3), (-4.1, 1.8)) if pet.ahead[1] < -0.9 else ((-0.4, 1.3), (-3.0, 2.6), (-4.1, 1.8)) if pet.ahead[1] < 0 else ()
    for along, wide in crown:
        rise = (1 - (along / radii[1]) ** 2) ** 0.5 * radii[2]
        pet.ball((0, head[1] + along, head[2] + rise - 0.1), (wide, 0.6, 0.6), "dark", "head")
    if not pet.profile:
        for x, up, tall, across in MARKS:
            spot, way = on(head, radii, x, up)
            pet.dot((spot[0], spot[1], spot[2] + tall / 2), way, "S0", "head", tall, across if pet.frontal else 1)
    if not pet.frontal and not pet.profile:
        pet.ball((0, head[1] + 4.4, head[2] - 1.7), (1.8, 1.7, 1.6), "frost", "head")
    pet.dot((0, head[1] + (4.8 if pet.frontal or pet.profile else 5.8), head[2] - (0.5 if pet.frontal or pet.profile else 1.8)), (0, 1, 0.2), "R3", "head", 1, 2 if pet.frontal else 1)
    inset = 1 if pet.frontal else 2
    for side in (-1, 1):
        spot, way = on(head, radii, side * 0.5, 0.04)
        if pet.profile:
            spot = (spot[0], spot[1], spot[2] + 1)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, "OUT", inset)
    long, wide, deep, tall = build["body"]
    base = rump(pet, build)
    if pet.sitting:
        for up in (-0.6, 1.6):
            r = (1 - (up / (wide + 0.2)) ** 2) ** 0.5
            pet.ball((0, -2.2, wide + 0.2 + up), ((wide + 0.5) * r + 0.15, (wide + 0.3) * r + 0.15, 0.55), "dark", "body")
        pet.ball((0, -0.3, 7.8), (wide - 0.4, wide - 0.4, 0.55), "dark", "body")
        spots = (base, (4.4, base[1] + 0.6, 1.6), (6.6, base[1] + 4.0, 1.5))
    else:
        rear = pet.ahead[1] < -0.9
        for side, up, out in ((-1, 2.4, 2.6), (1, 2.4, 2.6), (-1, 0.6, 3.4), (1, 0.6, 3.4), (-1, -1.2, 3.2), (1, -1.2, 3.2)) if rear else ():
            pet.ball((side * out, -5.2, tall + up + pet.hop), (1.5, 1.4, 0.5), "dark", "body")
        slim = pet.profile or pet.frontal
        for along in () if rear else (-3.5, -1.5, 0.5) if slim else (-4.6, -1.7, 1.2) if pet.ahead[1] > 0 else (-3.2, 0.2):
            swell = 0.1 if slim else 0.4
            pet.ball((0, along, tall + 0.8 + pet.hop), (wide + swell, 0.65 if slim else 0.85, deep - 0.4 + swell), "dark", "body")
        drift = pet.sway * 0.8 if pet.step is not None else 0
        spots = (base, (1.6 + drift, base[1] - 2.8, base[2] - 0.6), (3.2 + drift * 1.4, base[1] - 4.0, base[2] + 3.4))
        if pet.frontal:
            spots = (base, (5.6 + drift * 0.5, base[1] - 1.0, base[2] - 2.0), (8.2 + drift, base[1] - 1.0, base[2] + 2.4))
    if not pet.sitting:
        spots = swing(pet, spots, (-14, 14) if pet.frontal else (24, -24), (2.4, -2.4) if pet.frontal else (1, -1), 1.5)
    elif pet.right[1] < -0.1 and pet.ahead[1] > -0.1:
        spots = swing(pet, spots, (-60, -60) if pet.profile else (-110, -110), (5.4, 1.4), 1.5)
    else:
        turns, rises = (-45, 0), (0, 3.6)
        if pet.ahead[1] < -0.1 and not pet.frontal:
            turns, rises = ((-30, 14), (0, 0.9)) if pet.right[1] > 0 else ((-45, -45), (0, 4))
        spots = swing(pet, spots, turns, rises, 1.5)
    for n, (a, b) in enumerate(zip(spots, spots[1:])):
        pet.rod(a, b, 1.4, 1.4, "frost", "tail")
        for t in (0.55, 1.0) if n else (0.8,):
            pet.ball(tuple(p + (q - p) * t for p, q in zip(a, b)), (1.5, 1.5, 0.7) if n else (1.5, 0.7, 1.5), "dark", "tail")
    pet.ball(spots[-1], (1.5, 1.5, 1.4), "dark", "tail")


def meerkat(pet):
    lift = pet.hop
    if pet.step is not None:
        build = {"body": (5.2, 2.7, 2.4, 4.6), "coat": "fawn", "bib": "ivory", "sock": "fawn", "half": 1.6, "thick": 1.05, "neck": 4.0}
        trunk(pet, build)
        head = (0, 5.0, 9.4 + lift)
        pet.rod((0, 3.6, 5.4 + lift), (0, head[1] - 0.6, head[2] - 1.4), 2.0, 1.9, "fawn", "body", 4)
        for along in (-3.6, -1.6, 0.4):
            pet.ball((0, along, 5.5 + lift), (2.4, 0.5, 1.8), "bark", "body")
        base = (0, -5.0, 5.2 + lift)
        drift = pet.sway
        spots = (base, (drift, -8.0, 5.0 + lift), (drift * 1.6, -10.4, 7.6 + lift * 0.6))
    else:
        tall, girth = (4.4, 3.4) if pet.sitting else (8.6, 2.6)
        for side in (-1, 1):
            if pet.sitting:
                pet.ball((side * 2.6, 1.2, 1.5), (1.5, 2.6, 1.5), "fawn", "hind%d" % side)
                pet.ball((side * 2.9, 4.0, 1.0), (1.0, 1.1, 1.2), "fawn", "hind%d" % side)
            else:
                pet.rod((side * 1.5, -0.4, 4), (side * 1.7, 0, 1), 1.5, 1.0, "fawn", "hind%d" % side)
                pet.ball((side * 1.7, 1.2, 0.7), (1.0, 1.9, 0.7), "fawn", "hind%d" % side)
        pet.rod((0, -0.6, girth), (0, 0, tall + 1.4), girth, 2.2, "fawn", "body", 7)
        pet.rod((0, 1.0, girth + 0.4), (0, 1.0, tall + 0.4), girth * 0.72, 1.5, "ivory", "body", 7)
        head = (0, 1.0, tall + 5.1)
        for side in (-1, 1):
            elbow = (side * 2.9, 1.4, tall - 1.4)
            pet.rod((side * 2.1, 0.4, tall + 1.0), elbow, 0.9, 0.9, "fawn", "arm%d" % side, 4)
            pet.rod(elbow, (side * 0.8, 3.0, tall - 1.2), 0.9, 0.9, "fawn", "arm%d" % side, 4)
            pet.ball((side * 0.7, 3.6, tall - 1.4), (0.8, 0.7, 0.8), "bark", "arm%d" % side)
        spots = ((0, -2.2, 1.6), (1.4, -5.2, 1.0), (4.0, -7.0, 1.0))
    turn, look = 0, 0
    if pet.profile:
        head = (head[0], head[1] + pet.play, head[2])
    elif rear(pet):
        turn = pet.play
    else:
        look = pet.play / abs(pet.right[0])
    head = (turn, head[1], head[2])
    spots = swing(pet, spots, (24, -35) if rear(pet) else (0, -35), (0.4 if rear(pet) else 2.8, 0)) if pet.step is None else spots
    radii = (4.1, 3.7, 3.5)
    pet.ball(head, radii, "fawn", "head")
    if pet.profile:
        pet.ball((0, head[1] + 1.6, head[2] - 2.0), (3.4, 2.4, 1.5), "ivory", "head")
        pet.rod((0, head[1] + 2.4, head[2] - 1.5), (0, head[1] + 4.8, head[2] - 1.6), 1.7, 1.4, "ivory", "head", 4)
    else:
        pet.ball((turn + look, head[1] + (1.6 if look else 1.2), head[2] + 0.1), (3.7, 2.9, 3.2), "ivory", "head")
        pet.rod((turn + look, head[1] + 2.8, head[2] - 1.0), (turn + look, head[1] + 4.6, head[2] - 1.2), 1.6, 1.3, "ivory", "head", 4)
    pet.dot((look, head[1] + (6.2 if slanted(pet) else 5.6), head[2] - (1.0 if pet.profile else 0.6)), (0, 1, 0.3), "OUT", "head", 1, 1, 1 if pet.profile or rear(pet) else 0)
    for side in (-1, 1):
        spot, way = on(head, radii, side * (0.8 if pet.profile else 0.38 if pet.frontal else 0.56), 0.1)
        spot = (spot[0] + look, spot[1], spot[2])
        pet.ball((turn + side * 4.1, head[1] - (2.4 if pet.profile else 1.0), head[2] + 0.7), (0.9, 0.9, 1.1), "bark", "ear%d" % side)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, "OUT", 2 if pet.profile else 1)
        if pet.frontal:
            pet.ball((side * 3.7, head[1] + 1.6, head[2] + 0.2), (0.6, 1.4, 1.3), "bark", "head")
        elif side * pet.right[1] > 0:
            away = (3 if pet.profile else 2) * (1 if pet.ahead[0] < 0 else -1)
            pet.dot((spot[0] + pet.right[0] * away, spot[1] + pet.ahead[0] * away, spot[2]), way, "W3", "head", 1 if pet.profile else 2, 2 if pet.profile else 1)
    for n, (a, b) in enumerate(zip(spots, spots[1:])):
        pet.rod(a, b, (1.2, 0.9)[n], (0.9, 0.8)[n], ("fawn", "bark")[n], "tail", 5)
    pet.ball(spots[-1], (0.9, 0.9, 0.9), "dark", "tail")


def chain(pet, spots, radii, coat, part, n=4):
    for a, b, ra, rb in zip(spots, spots[1:], radii, radii[1:]):
        pet.rod(a, b, ra, rb, coat, part, n)


def ring(size, y, z, start=0.0, turns=1.0, count=16):
    return [(size * math.sin(start + 2 * math.pi * turns * k / count), y + size * math.cos(start + 2 * math.pi * turns * k / count), z) for k in range(count + 1)]


def banded(pet, spots, radii, coats, part, every):
    for k in range(len(spots) - 1):
        chain(pet, spots[k:k + 2], radii[k:k + 2], coats[k % every == every - 1], part, 3)


def snake(pet, hide="ivory", band="ember", jaw="milk", look="OUT"):
    coats = (hide, band)
    if pet.sitting:
        for n, (size, z, thick) in enumerate(((5.2, 1.9, 2.1), (2.5, 5.2, 1.8))):
            loop = ring(size, -1.4, z, (-0.42, -0.7)[n], 1.0, (15, 9)[n])
            banded(pet, loop, [thick] * len(loop), coats, "coil%d" % n, 3)
        chain(pet, swing(pet, ((4.6, 0.4, 1.4), (6.4, 3.0, 1.0), (5.6, 5.4, 0.9)), (-100, -66 if pet.right[1] > -0.1 else -110) if rear(pet) else (-70, -30), (1.0 if slanted(pet) else 2.6, 5.4 if rear(pet) and pet.right[1] < -0.1 else 1.0)), (1.6, 1.1, 0.7), hide, "tail")
        head = (0, 1.8, 12.4)
        root = (0, -0.8, 5.6)
    else:
        turn = 0.7 if pet.step is None else pet.step * math.pi / 2
        wide = 6.4 if pet.frontal else 7.0 if pet.profile else 5.2
        spots, thick = [], []
        for k in range(17):
            s = k / 16
            thick.append(2.1 - 1.3 * s ** 1.6)
            spots.append((wide * math.sin(2 * math.pi * 1.25 * s + turn) * min(1, s * 3), 2.6 - 13.8 * s, thick[-1]))
        spots[11:] = swing(pet, spots[11:], (30, -20 if pet.profile or pet.frontal else -44), (1.0 if rear(pet) else 2.0, 0.6))
        banded(pet, spots, thick, coats, "body", 3)
        head = (0, 4.6, 10.6 + hop(pet, 1))
        root = spots[0]
    radii = (4.2, 3.9, 3.3)
    top = (0, head[1] - 1.0, head[2] - 1.6)
    spine = [tuple(a + (b - a) * s for a, b in zip(root, top)) for s in (0, 0.3, 0.55, 1)]
    banded(pet, spine, (2.1, 2.0, 1.9, 1.9), (hide, band), "neck", 2)
    pet.ball(head, radii, hide, "head")
    pet.rod((0, head[1] + 2.0, head[2] - 0.9), (0, head[1] + 3.6, head[2] - 1.0), 2.4, 2.1, hide, "head")
    pet.ball((0, head[1] + 2.4, head[2] - 2.2), (2.9, 2.7, 1.1), jaw, "head")
    pet.ball((0, head[1] - 1.5, head[2] + 0.9), (2.4, 2.5, 2.5), band, "head")
    tongue = [(5.0, -2.2), (5.4, -4.2)] if pet.frontal else [(5.2, -2.6), (6.4, -3.0), (6.8, -4.6)]
    if pet.play > 0:
        tongue = [(5.4, -2.2), (6.0, -6.2)] if pet.frontal else [(5.0, -2.8), (7.4, -2.9), (8.8, -3.6)]
    elif pet.play:
        tongue = [(5.0, -2.2), (5.2, -3.0)] if pet.frontal else [(5.0, -2.6), (5.8, -2.8)]
    chain(pet, [(0.5 if pet.frontal and pet.play > 0 else 0, head[1] + y, head[2] + z) for y, z in tongue], [0.6 if pet.play else 0.45] * len(tongue), "ember", "tongue", 6)
    stare(pet, head, radii, 0.54, 0.16, look)


def swim(pet, beat, top):
    reach = 15.0 if pet.profile else 17.4
    long = 12.6 if pet.profile else 15.0
    front = pet.frontal and not rear(pet)
    spots, girth = [], []
    for k in range(19):
        s = k / 18
        r = (1.9 if front else 2.2) - (0.9 if front else 1.2) * s ** 1.8
        turn = 2 * math.pi * s * reach / long - beat
        blend = min(1, s / (0.16 if front else 0.28))
        ease = blend * blend * (3 - 2 * blend)
        if front:
            x, z = 5.8 * ease * math.sin(turn), 12.4 - 16.6 * s
        elif pet.frontal:
            x, z = 5.6 * ease * math.sin(turn), r + 2.2 + 1.6 * s + 0.8 * math.cos(turn)
        else:
            x, z = 0, r + (0 if pet.profile else 3.2 * s if rear(pet) else -3.0 * s) + 2.9 * (1 + math.sin(turn))
        spots.append((x, 5.0 - reach * s, top * (1 - ease) + z * ease))
        girth.append(r)
    return spots, girth


def dragon_east(pet, hide="jade", mane="gilt", belly="cream", antler="sun", tip="ember", cheek="leaf"):
    if pet.sitting:
        flow = 1 if pet.ahead[0] < 0.1 else -1
        mid = 0 if pet.frontal else 2.6 * flow

        def place(h, near, z):
            return h * pet.right[0] + near * pet.right[1], h * pet.ahead[0] + near * pet.ahead[1], z

        head = (0, 2.4, 14.4)
        loop, bend = [], []
        for k in range(25):
            turn = math.pi * (0.3 + 1.42 * k / 24)
            bend.append((-flow * math.sin(turn), math.cos(turn)))
            wide = 6.2 + pet.play * (2.4 if pet.play > 0 else 0.9) * max(0, (k - 13) / 11) ** 1.5
            loop.append(place(mid + wide * bend[-1][0], -1.0, 8.2 + wide * bend[-1][1]))
        spine = [(0, head[1] - 0.6, head[2] - 2.0), *loop]
        girth = [2.1, *(2.1 - 1.1 * (k / 24) ** 1.6 for k in range(25))]
        tail, thin = spine[-2:], girth[-2:]
        ridge, paws = [], []
        for (h, z), (x, y, up), r in zip(bend, loop, girth[1:]):
            dx, dy, _ = place(h * r, 0, 0)
            pet.ball((x + dx, y + dy, up + z * r), (0.8, 0.8, 0.8), mane, "body")
        for n, k in enumerate((4, 15)):
            for side in (-1, 1):
                limb = [tuple(p + q for p, q in zip(loop[k + m], place(-bend[k + m][0], side * (1.6 + m * 0.2), -bend[k + m][1]))) for m in range(4)]
                chain(pet, limb[:3], (1.0, 0.9, 0.8), hide, "leg%d%d" % (n, side))
                pet.ball(limb[3], (0.9, 0.9, 0.9), mane, "leg%d%d" % (n, side))
    else:
        head = (0, 6.6, 9.2 if rear(pet) else 10.2 if pet.profile else 15.2 if pet.frontal else 11.2)
        spine, girth = swim(pet, math.pi * (0.25 + 0.36 * pet.play) if pet.step is None else pet.step * math.pi / 2, head[2] - 1.6)
        ridge = list(zip(spine, girth))[3:]
        tail = spine[-2:]
        thin = girth[-2:]
        paws = [spine[5:9], spine[12:16]]
    chain(pet, spine, girth, hide, "body", 4)
    chain(pet, tail, thin, hide, "tail")
    (ax, ay, az), (bx, by, bz) = tail[-2:]
    span = math.dist((ax, ay, az), (bx, by, bz))
    out = tuple((q - p) / span for p, q in ((ax, bx), (ay, by), (az, bz)))
    pet.ball(tuple(p + q * 1.0 for p, q in zip((bx, by, bz), out)), (1.6, 1.6, 1.6), mane, "tail")
    pet.ball(tuple(p + q * 2.8 for p, q in zip((bx, by, bz), out)), (1.2, 1.2, 1.1), tip, "tail")
    for (a, r), (b, _) in zip(ridge, ridge[1:]):
        size = math.dist(a, b)
        fall, run = (b[2] - a[2]) / size, (b[1] - a[1]) / size
        pet.ball((a[0], a[1] + fall * r, a[2] - run * r + 0.3), (0.8, 0.9, 0.8), mane, "body")
    for n, bones in enumerate(paws):
        for side in (-1, 1):
            part = "leg%d%d" % (n, side)
            if side * pet.right[1] < -0.9:
                pet.far.add(part)
            hang = 0.2 if pet.frontal else -0.9
            limb = [(x + side * (1.7 + k * 0.3), y, max(1.0, z + hang)) for k, (x, y, z) in enumerate(bones)]
            chain(pet, limb[:3], (1.1, 1.0, 0.9), hide, part)
            pet.ball(limb[3], (0.9, 1.1, 0.8), mane, part)
    radii = (4.4, 3.9, 3.7)
    out = 4.3 if pet.frontal else 3.0
    for x, y, z, r in ((out, -2.2, 1.0, 1.7), (out, -2.8, -1.4, 1.7), (2.0, -3.0, 1.9, 1.7), (1.6, -4.0, -0.4, 1.7), (1.4, -4.6, -2.8, 1.5)):
        for side in (-1, 1):
            pet.ball((side * x, head[1] + y, head[2] + z), (r, r, r), mane, "mane")
    pet.ball(head, radii, hide, "head")
    pet.rod((0, head[1] + 2.0, head[2] - 1.3), (0, head[1] + 4.8, head[2] - 1.4), 2.3, 2.0, hide, "head")
    if pet.profile:
        pet.ball((0, head[1] + 0.6, head[2] + 0.5), (4.6, 3.4, 3.3), cheek, "head")
    pet.ball((0, head[1] + 3.0, head[2] - 2.7), (2.4, 2.6, 1.0), belly, "head")
    for side in (-1, 1):
        part, back = "horn%d" % side, 0
        if pet.profile:
            pet.fused.add(part)
            back = -0.4 if near(pet, side) else 2.2
            if not near(pet, side):
                pet.far.add(part)
        x, y, z = side * 1.9, head[1] - 0.6 + back, head[2] + 3.0
        fork = (x + side * 0.9, y - 0.6, z + 2.0)
        pet.rod((x, y, z), fork, 0.75, 0.65, antler, part, 4)
        pet.rod(fork, (x + side * 2.5, y - (2.4 if pet.profile else 1.0), z + 3.6), 0.65, 0.55, antler, part, 4)
        if near(pet, side):
            pet.rod(fork, (x + side * 0.5, y + 0.4, z + 4.0), 0.65, 0.55, antler, part, 4)
        if pet.frontal:
            droop = [(2.2, 4.6, -1.8), (4.4, 4.8, -3.4), (6.6, 3.8, -4.4), (8.2, 2.0, -4.2)]
        elif pet.profile:
            droop = [(1.6, 6.4, -1.6), (1.6, 6.5, -3.6), (1.6, 4.8, -5.4), (1.6, 1.8, -6.0)]
        else:
            droop = [(1.9, 5.2, -1.6), (3.0, 5.2, -3.6), (3.4, 3.2, -5.2), (3.6, 0.6, -5.8)]
        if pet.profile and not near(pet, side):
            continue
        droop = [(a, b + (pet.play * k * 0.6 if pet.profile else 0), c + pet.play * k * 0.7) for k, (a, b, c) in enumerate(droop)]
        chain(pet, [(side * a, head[1] + b, head[2] + c) for a, b, c in droop], [0.55] * len(droop), tip, "whisker%d" % side, 6)
    stare(pet, head, radii, 0.54, 0.16, "OUT", *((0, 0) if pet.sitting else (1, 1)))


DRAGONS = {
    "dragon_blue": scaled(dragon, "cobalt", "sky", "bone", "A1", "L1"),
    "dragon_green": scaled(dragon, "leaf", "yellow", "bone", "W2", "G3"),
    "dragon_purple": scaled(dragon, "violet", "pink", "bone", "U1", "Q1"),
    "dragon_black": scaled(dragon, "ink", "ember", "bone", "W0", "H2", "F3"),
    "dragon_white": scaled(dragon, "white", "ice", "slate", "C1", "B2"),
    "dragon_gold": scaled(dragon, "honey", "ivory", "choco", "W3", "O1"),
}
LIZARDS = {
    "lizard_green": scaled(lizard, "leaf", "sun", "cream"),
    "lizard_red": scaled(lizard, "ember", "dark", "cream"),
    "lizard_yellow": scaled(lizard, "yellow", "tawny", "milk"),
    "lizard_purple": scaled(lizard, "violet", "pink", "milk"),
    "lizard_black": scaled(lizard, "ink", "flame", "taupe", "F3"),
}
SNAKES = {
    "snake_green": scaled(snake, "leaf", "sun", "cream"),
    "snake_red": scaled(snake, "ember", "ink", "sun"),
    "snake_yellow": scaled(snake, "sun", "flame", "milk"),
    "snake_blue": scaled(snake, "azure", "sky", "milk"),
    "snake_purple": scaled(snake, "violet", "pink", "milk"),
    "snake_pink": scaled(snake, "pink", "rose", "milk"),
    "snake_brown": scaled(snake, "latte", "bark", "milk"),
    "snake_black": scaled(snake, "ink", "glare", "taupe", "F3"),
}
KINDS = {"turtle": turtle, "dragon": dragon, **DRAGONS, "crocodile": crocodile, "lizard": lizard, **LIZARDS, "frog": frog, "white_tiger": white_tiger, "meerkat": meerkat, "snake": snake, **SNAKES, "dragon_east": dragon_east}
LEAPERS = ("frog",)
FLOATERS = ("dragon_east",)
