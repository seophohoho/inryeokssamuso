import math
from functools import partial

from petkit import STEP, TILT, on


def gaze(pet, head, radii, x, z, look):
    for side in (-1, 1):
        spot, way = on(head, radii, side * x, z)
        pet.eye((spot[0], spot[1], spot[2] + 1), way, look, 2 if pet.profile else 1)


def flutter(pet, root, side, span, wing, high):
    if pet.profile:
        tip = (root[0] + side, root[1] - 4.2, root[2] + (high if pet.play > 0 else -2.4))
    else:
        tip = (root[0] + side * span, root[1] - 1.2, root[2] + (2.6 if pet.play > 0 else -1.4))
    pet.rod(root, tip, 1.5, 1.0, wing, "wing%d" % side)


def chick(pet, coat="yellow", wing="honey", belly=None, stripe=None, look="OUT"):
    lift = pet.hop
    low = 0.4 if pet.sitting else 2.2
    for side in (-1, 1):
        if pet.sitting:
            pet.ball((side * 1.7, 3.6, 0.6), (1.0, 1.5, 0.6), "beak", "leg%d" % side)
            continue
        swing = side * pet.sway * STEP if pet.step is not None else side * 0.7
        rise = 1 if lift and side * (1 if pet.step == 1 else -1) > 0 else 0
        pet.rod((side * 1.7, swing * 0.3, low + 1 + lift), (side * 1.7, swing, 0.6 + rise), 0.6, 0.6, "beak", "leg%d" % side)
        pet.ball((side * 1.7, swing + 0.7, 0.5 + rise), (1.0, 1.4, 0.6), "beak", "leg%d" % side)
    body = (0, -0.4, low + 3.6 + lift)
    pet.ball(body, (4.6, 4.6, 3.8), coat, "body")
    pet.rod((0, -3.6, body[2] + 1), (0, -5.6, body[2] + 2.4), 1.6, 0.8, wing, "tail", 4)
    head, radii = (0, 0.9, body[2] + 4.8), (4.4, 4.2, 4.0)
    pet.ball(head, radii, coat, "head")
    if pet.profile:
        pet.fused.add("head")
    elif not pet.frontal:
        pet.fused.add("beak")
    if belly:
        pet.ball((0, body[1] + 1.4, body[2] - 0.7), (3.9, 3.3, 3.1), belly, "body")
        pet.ball((0, head[1] + 1.2, head[2] - (3.0 if pet.sitting else 2.6)), (3.5, 3.1, 1.8), belly, "head")
    if stripe:
        for side in (-1, 1):
            pet.rod((side * 2.9, body[1] + 0.6, body[2] + 2.6), (side * 2.2, body[1] - 3.2, body[2] + 1.8), 1.0, 0.8, stripe, "body")
        pet.rod((0, head[1] + 0.8, head[2] + 3.1), (0, head[1] - 3.0, head[2] + 1.4), 1.0, 1.3, stripe, "head")
        pet.rod((0, head[1] - 3.4, head[2] + 0.6), (0, body[1] - 3.6, body[2] + 1.6), 1.2, 1.2, stripe, "body")
    pet.ball((0, head[1] + 4.4, head[2] - 0.8), (1.4, 1.6, 1.0), "beak", "beak")
    gaze(pet, head, radii, 0.9 if pet.profile else 0.6, 0.1 if pet.profile or pet.frontal else 0.36, look)
    pet.rod((0, head[1] - 0.4, head[2] + 3.6), (0 if pet.play else pet.sway * 0.8, head[1] - 1.2, head[2] + 4.6), 0.8, 0.6, stripe or wing, "tuft", 3)
    flap = 1.2 if lift else 0
    for side in (-1, 1):
        if pet.play:
            flutter(pet, (side * 3.8, -1.0, body[2] + 1.2), side, 3.0, wing, 3.6)
        else:
            pet.ball((side * (4.0 + flap * 0.8), -1.0, body[2] + 0.3 + flap), (1.2, 2.6, 1.8), wing, "wing%d" % side)


def duck(pet, coat="yellow", wing="yellow", back=None, line=None, look="OUT"):
    lift = pet.hop / 2
    low = 0.6 if pet.sitting else 1.6
    sway = 0 if pet.play else pet.sway
    lean = (sway * pet.right[0], sway * pet.ahead[0])
    for side in (-1, 1):
        part = "leg%d" % side
        if pet.sitting:
            pet.ball((side * 2.2, 4.4, 0.6), (1.5, 1.4, 0.6), "beak", part)
            continue
        swing = side * pet.sway * 1.4 if pet.step is not None else side * 0.5
        rise = 1 if lift and side * (1 if pet.step == 1 else -1) > 0 else 0
        pet.rod((side * 1.9, swing * 0.3, low + 1 + lift), (side * 2.0, swing - 0.4, 0.6 + rise), 0.7, 0.7, "beak", part)
        pet.ball((side * 2.1, swing + 1.1, 0.5 + rise), (1.7, 1.5, 0.6), "beak", part)
    roll = (0, 0) if pet.profile else lean
    body = (roll[0], roll[1] - 1.2, low + 3.2 + lift)
    pet.ball(body, (5.0, 5.6, 3.3), coat, "body")
    pet.ball((body[0], body[1] + 2.6, body[2] + 0.3), (4.5, 3.6, 3.3), coat, "body")
    wag = 0 if pet.ahead[1] > 0.9 else pet.play
    pet.rod((body[0], body[1] - 3.8, body[2] + 0.8), (body[0] + wag * 2.4, body[1] - 6.6, body[2] + 3.0 + abs(wag) * 0.8), 2.2, 0.9, back or coat, "tail")
    head, radii = (lean[0], lean[1] + 2.2, body[2] + 5.0), (4.3, 4.1, 3.9)
    pet.ball(head, radii, coat, "head")
    pet.fused.add("beak")
    if pet.ahead[1] > -0.5:
        pet.fused.update(("tail", "body"))
    if not pet.frontal:
        pet.fused.add("head")
    if back:
        pet.ball((body[0], body[1] - 1.2, body[2] + 0.9), (4.8, 5.0, 3.0), back, "body")
        pet.ball((head[0], head[1] - 1.2, head[2] + 2.6), (3.3, 3.2, 1.6), back, "head")
        pet.ball((head[0], head[1] - 2.6, head[2] - 0.6), (2.0, 1.8, 3.0), back, "head")
    if line:
        for side in (-1, 1):
            for turn in (100, 114, 128) if pet.profile else (76, 90):
                across, along = math.sin(math.radians(turn)), math.cos(math.radians(turn))
                pet.dot((head[0] + side * across * radii[0], head[1] + along * radii[1], head[2] + (1.1 if pet.profile else 0.4)), (side * across, along, 0.1), line, "head")
    if pet.profile:
        front, foot = round(head[1] + radii[1]), math.floor(head[2]) - 3
        pet.rod((0, front - 1.5, foot + 1), (0, front + 1.5, foot + 1), 1.0, 1.0, "beak", "beak", 6)
    else:
        for reach, wide in ((3.8, 2.4), (5.0, 2.8)):
            pet.ball((head[0], head[1] + reach, head[2] - (2.6 if pet.frontal else 3.1) + reach * abs(pet.ahead[1]) * TILT), (wide, 1.4, 0.9), "beak", "beak")
    gaze(pet, head, radii, 0.8 if pet.profile else 0.62, 0.2, look)
    for side in (-1, 1):
        if pet.play:
            flutter(pet, (side * 4.4, body[1] + 0.4, body[2] + 1.0), side, 3.2, wing, 6.4)
            continue
        tip = pet.sway * side * 0.6 + (0.6 if lift else 0)
        pet.ball((body[0] + side * 4.4, body[1] - 0.8, body[2] + 0.5 + tip), (1.2, 3.4, 1.9), wing, "wing%d" % side)


KINDS = {
    "chick": chick,
    "chick_brown": partial(chick, coat="tawny", wing="timber", stripe="bark"),
    "chick_black": partial(chick, coat="ink", wing="steel", belly="custard", look="F3"),
    "duck": duck,
    "duck_white": partial(duck, coat="silk", wing="linen"),
    "duck_mallard": partial(duck, coat="yellow", wing="timber", back="timber", line="W2"),
}
