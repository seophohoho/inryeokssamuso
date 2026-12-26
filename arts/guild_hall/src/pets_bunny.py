import pets_cat
from petkit import COATS, on, rump, trunk

HIDE = ("body", "leg1-1", "leg11")


def gaze(pet, head, radii, color):
    for side in (-1, 1):
        spot, way = on(head, radii, side * 0.56, 0.12)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, color, 2 if pet.profile else 1)


def rabbit(pet, coat="white", belly="white", tail="white", ear="white", eye="OUT", nose="R3", cheek="Q2", lining="Q2", saddle=None):
    build = {"body": (4.4, 3.8, 3.4, 4.4), "coat": coat, "bib": belly, "sock": coat, "half": 2.5, "thick": 1.4, "neck": 4.8}
    head, radii = trunk(pet, build), (4.4, 3.95, 4.0) if pets_cat.slant(pet) else (4.7, 4.2, 4.0)
    if saddle:
        dress(pet, build, saddle)
    pet.ball(head, radii, coat, "head")
    if saddle:
        mask(pet, head, radii, saddle)
    pet.dot((0, head[1] + 4.1, head[2] - (1.3 if pets_cat.slant(pet) else 1.0 if pet.profile else 0.3)), (0, 1, 0.2), nose, "head")
    for side in (-1, 1) if cheek and not pet.frontal else ():
        spot, way = on(head, radii, side * (0.93 if pet.profile else 0.72), -0.53 if pets_cat.slant(pet) else -0.28)
        pet.dot(spot, way, cheek, "head")
    gaze(pet, head, radii, eye)
    back = (0, 0.8, 2.2, 1.4)[pet.step] if pet.step is not None else 0
    for side in (-1, 1):
        ahead, thick = 0, 1.5
        if pet.profile:
            near = side * pet.right[1] > 0
            ahead, thick = (-1.6, 1.2) if near else (1.4, 0.9)
            pet.fused.add("ear%d" % side)
            if not near:
                pet.far.add("ear%d" % side)
        root, tip = (side * 1.9, head[1] - 0.8 + ahead, head[2] + 3), (side * 3.0, head[1] - 1.4 - back + ahead, head[2] + 7.6 - back * 0.7)
        pet.rod(root, tip, thick, thick - 0.1, ear, "ear%d" % side, 7)
        for t in (0.25, 0.5, 0.75, 1):
            pet.dot(tuple(a + (b - a) * t for a, b in zip(root, tip)), (0, 1, 0), lining, "ear%d" % side)
        if pet.play == side:
            pets_cat.bend(pet, "ear%d" % side, head[2] + 3.4, (0, -0.6 if near else 0.45, -0.25) if pet.profile else (side * 0.6, 0, -0.3))
    base = rump(pet, build)
    pet.ball((0, base[1] - 1.4, base[2] + 0.2), (2.0, 1.7, 1.9), tail, "tail")


def dress(pet, build, coat):
    center, size = pets_cat.flank(pet, build)
    foot = build["thick"] * 1.7 + pet.hop
    for n, (spot, radii, fur, part) in enumerate(pet.balls):
        rear = part in HIDE and spot[1] < -1 and (part == "body" or spot[2] > foot)
        if rear:
            pet.balls[n] = (spot, radii, COATS[coat], part)
    if not pet.sitting:
        pets_cat.patch(pet, center, size, (0, -1, 0), 84, coat, "body")


def mask(pet, head, radii, coat):
    if pet.profile:
        pets_cat.patch(pet, head, radii, (0, -0.6, 0.8), 62, coat, "head", 0.03)
    elif pet.ahead[1] < 0:
        pets_cat.patch(pet, head, radii, (0, -0.55, 0.8), 66, coat, "head", 0.03)
    else:
        pets_cat.patch(pet, head, radii, (0, -0.5, 0.85), 52, coat, "head", 0.02)


def bunny(pet):
    rabbit(pet)


def brown(pet):
    rabbit(pet, "timber", "ivory", "ivory", "timber", "OUT", "Q1", "R4", "Q2")


def grey(pet):
    rabbit(pet, "pepper", "snow", "snow", "pepper", "OUT", "Q1", "Q1", "Q2")


def black(pet):
    rabbit(pet, "ink", "ink", "ink", "ink", "F2", "Q1", None, "Q1")


def cream(pet):
    rabbit(pet, "peach", "ivory", "ivory", "peach", "OUT", "R2", "Q1", "Q1")


def dutch(pet):
    rabbit(pet, "white", "white", "ink", "ink", saddle="ink")


KINDS = {"bunny": bunny, "bunny_brown": brown, "bunny_grey": grey, "bunny_black": black, "bunny_cream": cream, "bunny_dutch": dutch}
LEAPERS = tuple(KINDS)
