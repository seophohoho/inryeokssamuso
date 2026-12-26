import pets_cat
from petkit import COATS, TILT, rump, trunk


def cub(pet, coat, muzzle, lining=None, limb=None, ring=None):
    limb = limb or coat
    build = {"body": (4.9, 4.2, 3.7, 4.7), "coat": coat, "bib": coat, "sock": limb, "half": 2.6, "thick": 1.7, "neck": 4.4}
    trunk(pet, build)
    if limb != coat:
        clothe(pet, build, limb)
    head = pets_cat.poise(pet, build)
    radii = (5.0, 4.5, 4.5) if pets_cat.slant(pet) else (5.8, 4.7, 4.5)
    pet.ball(head, radii, coat, "head")
    pets_cat.brow(pet, head, coat)
    pets_cat.snout(pet, head, radii, muzzle, (2.1, 1.8, 1.7), 1.9)
    if pet.profile:
        pet.ball((0, head[1] + radii[1] + 0.3, head[2] - 1.5), (1.0, 1.2, 0.9), "dark", "head")
    else:
        pets_cat.nose(pet, head, "OUT", 4.7)
    for side in (-1, 1):
        spot, way = sight(pet, head, side)
        if ring:
            blot(pet, spot, way, side, ring)
        pet.eye(spot, way)
        lobe(pet, head, side, limb, lining)
    tilt(pet)
    base = rump(pet, build)
    pet.ball((0, base[1] - 0.6, base[2]), (1.4, 1.3, 1.3), coat, "tail")


def tilt(pet):
    if not pet.play:
        return
    drop = 0 if pet.profile else pet.play
    lift = {"head": 0, "ear1": -drop, "ear-1": drop}

    def moved(spot, part):
        return spot[0] + pet.play * pet.right[0], spot[1] + pet.play * pet.ahead[0], spot[2] + lift[part]
    pet.balls = [(moved(each[0], each[3]), *each[1:]) if each[3] in lift else each for each in pet.balls]
    pet.dots = [(moved(each[0], each[3]), *each[1:]) if each[3] in lift else each for each in pet.dots]


def blot(pet, spot, way, side, color):
    x, y, z = spot
    out, back = (0, -1) if pet.profile else (side * (1.42 if pets_cat.slant(pet) else 1), 0)
    pet.dot((x, y, z + 1), way, color, "head", 4)
    pet.dot(spot, way, color, "head", 2, 3)
    pet.dot((x + out, y + back, z - 2), way, color, "head")


def sight(pet, head, side):
    if pet.profile:
        return (side, head[1] + 2.0, head[2] + 1.2 + side * pet.right[1] * TILT), (side, 0, 0)
    if pets_cat.slant(pet):
        return (side * 2.8, head[1] + 1.6, head[2] + 1.1), (0, 1, 0)
    return (side * 2.8, head[1] + 3.5, head[2] + 1.2), (0, 1, 0)


def lobe(pet, head, side, coat, lining):
    part, near = "ear%d" % side, side * pet.right[1]
    spot, size, way = (side * 4.2, head[1] - 0.4, head[2] + 3.8), (1.8, 1.2, 1.8), (0, 1, 0)
    if pets_cat.slant(pet):
        pet.fused.add(part)
        spot, size = (side * 3.7, head[1] - 0.6, head[2] + 4.0 + near * 0.9), (1.8, 1.8, 1.8)
    if pet.profile:
        pet.fused.add(part)
        spot, size, way = (side * 1.4, head[1] - 1.8, head[2] + 4.6), (1.7, 1.7, 1.7), (side, 0, 0)
        if near < 0:
            pet.far.add(part)
            spot, size = (side * 0.8, head[1] + 1.8, head[2] + 4.4), (1.2, 1.2, 1.2)
    pet.ball(spot, size, coat, part)
    if lining and (near > 0 or not pet.profile):
        pet.dot((spot[0], spot[1] + 1, spot[2] + 0.4), way, lining, part)


def clothe(pet, build, coat):
    for n, (spot, radii, _, part) in enumerate(pet.balls):
        if part.startswith(("leg", "front", "hind")):
            pet.balls[n] = (spot, radii, COATS[coat], part)
    long, wide, deep, tall = build["body"]
    if pet.sitting:
        pet.rod((0, -0.4, tall + 2.6), (0, 1.6, tall + 2.0), wide * 0.92, wide * 0.8, coat, "body", 3)
        return
    pet.ball((0, long - 2.2, tall + 0.2 + pet.hop), (wide + 0.15, 1.7, deep + 0.15), coat, "body")


def panda(pet):
    cub(pet, "snow", "snow", None, "ink", "S2")


def bear(pet):
    cub(pet, "tawny", "latte", "P3")


def polar(pet):
    cub(pet, "frost", "linen", "C2")


KINDS = {"panda": panda, "bear": bear, "polar_bear": polar}
LEAPERS = ()
