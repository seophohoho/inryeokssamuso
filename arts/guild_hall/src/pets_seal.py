from petkit import on

ARCH = (0, 1, 2, 1)
PUSH = (1, 0.4, -1, -0.4)
FLICK = (0, 1.6, 0.8, 0)


def seal(pet):
    arch, push, flick = (each[pet.step] if pet.step is not None else 0 for each in (ARCH, PUSH, FLICK))
    pet.fused.update(("body", "fin-1", "fin1"))
    if not pet.frontal:
        pet.fused.add("head")
    if pet.sitting:
        rear, head = (0, -7.0, 3.4), (0, 2.8, 11.6)
        pet.ball((0, -1.4, 3.6), (5.4, 4.8, 3.6), "frost", "body")
        pet.rod((0, 0.0, 4.2), (0, 1.8, 8.0), 4.6, 3.8, "frost", "body")
    else:
        rear, head = (0, -7.0 - push * 0.6, 1.8), (0, 4.0 + (round(push) if pet.profile else 0), 8.6 + arch)
        pet.ball((0, -1.2, 3.8 + arch), (5.4, 5.2, 3.7), "frost", "body")
        pet.ball((0, 2.0, 3.9 + arch), (4.8, 3.8, 3.7), "frost", "body")
    pet.rod((0, -3.6, 3.2 + arch * 0.6), rear, 3.0, 1.3, "frost", "body")
    for side in (-1, 1):
        near = side * pet.right[1] > 0
        fork = (0.4 if near else 1.8) if pet.profile else 0.4
        lift = 1.4 if pet.sitting else flick
        kick = 0 if pet.play >= 0 else 2.4 if pet.sitting or pet.ahead[1] > -0.5 or pet.frontal else 1.0
        pet.rod((side * 0.8, rear[1] - 0.8, rear[2]), (side * (2.6 + kick * 0.6), rear[1] - 3.0 + kick * 0.4, rear[2] + fork + lift - 0.6 + kick), 1.0, 0.9, "silver", "fin%d" % side, 4)
        flat = 2.4 if pet.profile else 1.2
        reach, back, flat = ((6.4, 0.6 + push * 1.6, flat), (7.4, 0.2, flat + 3.6), (7.8, 1.4, flat + 0.4))[pet.play] if not pet.profile else ((5.4, 0.6 + push * 1.6, flat), (6.6, -1.4, 6.4), (5.6, 4.4, 2.6))[pet.play]
        pet.rod((side * 4.2, 2.8, 3.4 + arch), (side * reach, back, flat), 1.3, 0.9, "silver", "arm%d" % side, 5)
    radii = (5.2, 4.6, 4.4)
    pet.ball(head, radii, "frost", "head")
    slant = not (pet.profile or pet.frontal)
    if pet.profile:
        pet.ball((0, head[1] + 3.8, head[2] - 1.8), (1.8, 2.0, 1.6), "frost", "head")
        pet.dot((0, head[1] + 5.8, head[2] - 0.8), (0, 1, 0), "OUT", "head")
    else:
        pet.ball((0, head[1] + 3.7, head[2] - 2.0), (2.4, 2.2, 1.6), "frost", "head")
        pet.dot((0, head[1] + 5.7, head[2] + (0.2 if slant else -0.8)), (0, 1, 0.4), "OUT", "head", 1, 2)
    for side in (-1, 1):
        spot, way = on(head, radii, side * (0.84 if pet.profile else 0.56), 0.34 if slant else 0.1)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, "OUT", 2 if pet.profile else 1)


KINDS = {"seal": seal}
LEAPERS = ()
