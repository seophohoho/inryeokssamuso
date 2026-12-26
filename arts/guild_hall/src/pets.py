import json
from pathlib import Path

from PIL import Image

import character
import pets_bear
import pets_bird
import pets_bunny
import pets_cat
import pets_dog
import pets_seal
import pets_wild
from petkit import DIRECTIONS, FOOT, FPS, FRAMES, H, LOOPS, W, Pet, eyes, horn, rump, trunk

ROOT = Path(__file__).resolve().parent.parent


def puppy(pet):
    build = {"body": (5.0, 3.7, 3.0, 4.9), "coat": "gold", "bib": "cream", "sock": "cream", "half": 2, "thick": 1.4, "neck": 5.2}
    radii = (5.1, 4.5, 4.4)
    head = pets_dog.skull(pet, build, radii, "gold")
    pets_dog.muzzle(pet, head, (2.6, 2.4, 1.8), "cream", 3.8, 2.3 if pet.profile else 1.6)
    slant = pets_cat.slant(pet)
    pets_dog.stare(pet, head, radii, 0.5 if slant else 0.56, 0.1)
    pets_dog.flaps(pet, head, "brown", 4.3, 0.6 if slant else 1.8, 1.8, 0.4 if slant else 1.0, 1.3, 1.8, 2.0 if slant else 0.8)
    base = rump(pet, build)
    pet.rod(base, pets_dog.swish(pet, (pet.sway * 1.6, base[1] - 2, base[2] + 3.6), 5.8, -1.0), 1.2, 1.0, "gold", "tail")


def kitten(pet):
    build = {"body": (5.0, 3.3, 2.8, 4.9), "coat": "grey", "bib": "milk", "sock": "milk", "half": 2, "thick": 1.25, "neck": 5.0}
    head = pets_cat.poise(pet, build)
    radii = pets_cat.skull(pet, 5.2, 4.4, 4.2)
    pet.ball(head, radii, "grey", "head")
    pets_cat.brow(pet, head, "grey")
    pets_cat.snout(pet, head, radii, "milk", (2.4, 1.6, 1.5), 1.8)
    pets_cat.nose(pet, head, "R3")
    pets_cat.gaze(pet, head)
    pets_cat.tabby(pet, head, (-2, 0, 2), 0.8, "stripe", "S2")
    if not pet.sitting:
        for y in (-2.6, 0.2):
            pet.ball((0, y, 5.2 + pet.hop), (3.6, 0.75, 2.9), "stripe", "body")
    else:
        for z in (3.4, 6):
            pet.ball((0, -2.8 + z * 0.12, z), (3.2, 2.9, 0.6), "stripe", "body")
    pets_cat.ears(pet, head, ("grey", "grey"), "Q1")
    base = rump(pet, build)
    if pet.sitting:
        pets_cat.curl(pet, base, "grey", "stripe", 1.0, 1.1)
        return
    if pet.frontal:
        bent = (4.4 + pet.sway * 0.6, base[1] - 1, base[2] - 1.6)
        tip = (7 + pet.sway * 0.8, base[1] - 1, base[2] + 0.6)
    else:
        bent = (1.6 + pet.sway, base[1] - 2.2, base[2] + 2.4)
        tip = (3.6 + pet.sway * 1.4, base[1] - 2.2 - pets_cat.swing(pet), base[2] + 5)
    pet.rod(base, bent, 1.0, 1.0, "grey", "tail")
    pet.rod(bent, tip, 1.0, 1.0, "grey", "tail")
    pet.ball((tip[0] + 0.2, tip[1], tip[2] + 0.6), (1.1, 1.1, 1.0), "stripe", "tail")


def piglet(pet):
    build = {"body": (5.2, 4.0, 3.5, 4.8), "coat": "pink", "bib": "pink", "sock": "rose", "half": 2.9, "thick": 1.4, "neck": 4.2}
    head, radii = trunk(pet, build), (5.0, 4.15, 4.3) if pets_cat.slant(pet) else (5.3, 4.4, 4.3)
    pet.ball(head, radii, "pink", "head")
    snout = (0, head[1] + 4.2, head[2] - 1.4)
    pet.ball(snout, (2.4, 1.6, 1.7), "rose", "snout")
    if pet.profile:
        pet.fused.add("head")
    for side in (-1, 1):
        pet.dot((side * 1.0, snout[1] + 1.5, snout[2] + 0.5), (0, 1, 0), "R1", "snout")
        slim, back, lift = 1, -0.4, 0
        if pet.profile:
            near = side * pet.right[1] > 0
            slim, back, lift = (0.8, -2.2, 1.8) if near else (0.65, 0.8, 0)
            pet.fused.add("ear%d" % side)
            if not near:
                pet.far.add("ear%d" % side)
        for k in range(4):
            r = (1.8 - k * 0.35) * slim
            flap = pet.play * k * 0.6
            pet.ball((side * (3.4 + k * 0.4 + abs(flap) * 0.4), head[1] + back + k * 0.8 * slim, head[2] + (3.4, 4.0, 3.9, 3.2)[k] + lift + flap), (r + abs(flap) * 0.15, r + abs(flap) * 0.15, 0.9), "rose", "ear%d" % side)
    eyes(pet, head, radii, 0.78 if pet.profile else 0.66, 0.16)
    _, y, z = rump(pet, build)
    drift = pet.sway * 0.8 if pet.step is not None else 0
    for x, back, up in ((0, 0.4, 0.4), (0, 1.4, 0.4), (0.4, 2.2, 1.2), (0.6, 2.0, 2.2), (0.2, 1.2, 2.8)):
        up, drift = up + (pet.play * back * 0.6 if pet.profile else 0), drift if pet.step is not None else pet.play * back
        pet.ball((x + drift, y - 0.6 - back, z + up), (0.75, 0.75, 0.75), "rose", "tail")


def fox(pet, coat="rust", pale="cream", sock="dark", tip="dark", lining="F4", ear=(3.2, 2.0, 5), bushy=1.0):
    build = {"body": (5.0, 3.4, 2.8, 4.9), "coat": coat, "bib": pale, "sock": sock, "half": 2, "thick": 1.3, "neck": 5.0}
    head, radii = trunk(pet, build), (5.1, 4.2, 4.0)
    out, wide, tall = ear
    pet.ball(head, radii, coat, "head")
    for side in (-1, 1):
        pet.ball((side * 3.0, head[1] + 1.4, head[2] - 2.5), (2.3, 2.2, 1.6), pale, "head")
        horn(pet, (0, head[1] - (0.6 if pet.profile else 0), head[2] + 2.8), side, out, wide, tall, coat, tip, 1 if pet.profile else 2)
        pet.dot((side * (out + 0.2), head[1] + 1, head[2] + 4.0), (0, 1, 0), lining, "ear%d" % side, 2)
    pet.brow = radii[1]
    if pet.profile:
        pets_dog.muzzle(pet, head, None, pale, 0, 1.8, 2, 3)
    else:
        pet.rod((0, head[1] + 3, head[2] - 1.4), (0, head[1] + 5.0, head[2] - 1.7), 1.7, 1.3, pale, "head")
        pet.dot((0, head[1] + (6.0 if pet.frontal else 6.8), head[2] - 1.0), (0, 1, 0.3), "OUT", "head", 1, 2 if pet.frontal else 1)
    eyes(pet, head, radii, 0.52, 0.3 if pets_dog.slant(pet) else 0.12)
    base = rump(pet, build)
    if pet.sitting:
        mid, tuft, end = (5.0, base[1] + 1.4, 2.2), (5.3, base[1] + 2.6, 2.1), (5.0, base[1] + 5, 1.6)
        if pet.play and pets_dog.slant(pet) and pet.right[1] < 0 < pet.ahead[1]:
            side, rise = (2.0, 3.6) if pet.play > 0 else (0.2, 0)
            mid, tuft, end = (side, base[1] - 1.4, 2.6), (side, base[1] - 2.8, 3.0 + rise * 0.4), (side, base[1] - 4.4, 3.4 + rise)
        elif pet.play > 0:
            mid, tuft, end = (5.0, base[1] + 0.2, 3.0), (6.2, base[1] + 0.8, 4.4), (7.4, base[1] + 1.4, 7.0)
        elif pet.play < 0:
            mid, tuft, end = (4.0, base[1] - 0.6, 2.4), (5.6, base[1] - 1.2, 2.8), (8.0, base[1] - 1.8, 3.6)
        pet.rod(base, mid, 1.6 * bushy, 2.1 * bushy, coat, "tail")
        pet.rod(tuft, end, 1.9 * bushy, 1.1 * bushy, pale, "tail")
        return
    out, drop = (4.4, 2.6) if pet.frontal else (2.4, 0.4)
    mid = (out + pet.sway + pet.play * 1.2, base[1] - 2.8, base[2] - drop)
    pet.rod(base, mid, 1.3 * bushy, 2.3 * bushy, coat, "tail")
    pet.rod((mid[0] + 0.9, mid[1] - 1.0, mid[2] + 0.6), (mid[0] + 2.4 + pet.sway * 0.6 + pet.play * 1.2, mid[1] - 2.2, mid[2] + 2), 2.1 * bushy, 1.0 * bushy, pale, "tail")


def fox_arctic(pet):
    fox(pet, "white", "glare", "white", "silver", "C1", (3.1, 2.3, 4), 1.3)


KINDS = {
    **pets_bird.KINDS,
    **pets_bunny.KINDS,
    "piglet": piglet,
    "puppy": puppy,
    **pets_dog.KINDS,
    "kitten": kitten,
    **pets_cat.KINDS,
    "fox": fox,
    "fox_arctic": fox_arctic,
    **pets_bear.KINDS, **pets_seal.KINDS, **pets_wild.KINDS,
}
FLOATERS = pets_wild.FLOATERS
FLOAT = 10
LEAPERS = (*pets_bunny.LEAPERS, *pets_bear.LEAPERS, *pets_seal.LEAPERS, *pets_wild.LEAPERS)


def draw(kind, direction, frame):
    pet = Pet(direction, frame, kind in LEAPERS)
    KINDS[kind](pet)
    return pet.draw()


def sheet(kind):
    img = Image.new("RGBA", (W * len(FRAMES), H * len(DIRECTIONS)), (0, 0, 0, 0))
    for j, direction in enumerate(DIRECTIONS):
        for i, frame in enumerate(FRAMES):
            img.paste(draw(kind, direction, frame), (i * W, j * H))
    return img


def shape():
    n = len(FRAMES)
    spots = {kind: [FRAMES.index(f) for f in loop] for kind, loop in LOOPS.items()}
    return {
        "frame_width": W,
        "frame_height": H,
        "anchor": {"x": FOOT[0], "y": FOOT[1]},
        "directions": list(DIRECTIONS),
        "animations": {kind + "_" + d: {"frames": [j * n + i for i in at], "fps": FPS[kind]} for kind, at in spots.items() for j, d in enumerate(DIRECTIONS)},
    }


def meta(kind):
    return {"name": kind, "file": "out/characters/pet/%s.png" % kind, "bodies": [figure["name"] for figure in character.FIGURES], "lift": FLOAT if kind in FLOATERS else 0}


def save():
    folder = ROOT / "out" / "characters" / "pet"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    metas = [meta(kind) for kind in KINDS]
    for kind, each in zip(KINDS, metas):
        sheet(kind).save(ROOT / each["file"])
    return metas


def main():
    path = ROOT / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["pet"] = shape()
    manifest["pets"] = save()
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
