import math

from PIL import Image

from iso import h2
from palette import PALETTE

FRAMES, MS = 6, 110
TONES = ((0.27, "F4"), (0.52, "F3"), (0.78, "F2"), (1, "F1"))
WIDE, TALL = 68, 21
BACK = {"c": -32, "r": 32}


def tongues(wide, tall, gap, seed, peak):
    count = round(wide / gap)
    for k in range(count):
        c = (k + 0.5) * wide / count + (h2(k, seed, 1) - 0.5) * gap * 0.5
        rise = 1 - peak + peak * math.sin(math.pi * c / wide)
        yield c, tall * rise * (0.78 + 0.22 * h2(k, seed, 2)), gap * (0.8 + 0.35 * h2(k, seed, 3)), h2(k, seed, 4)


def blaze(wide, tall, gap, seed, t, sparks, peak):
    beat = math.tau * t / FRAMES
    spots = {}
    for c, high, half, phase in tongues(wide, tall, gap, seed, peak):
        turn = beat + phase * math.tau
        h = high * (0.8 + 0.2 * math.sin(turn))
        for z in range(tall):
            bend = math.sin(turn - z * 0.42) * z / tall * gap * 0.42
            for l in range(wide):
                off = abs(l + 0.5 - c - bend)
                for n, (s, _) in enumerate(TONES):
                    if z < h * s and off < half * s * (1 - z / (h * s)) ** 0.8 and min(l, wide - 1 - l) >= z // 5:
                        spots[l, z] = min(n, spots.get((l, z), 9))
                        break
    for k in range(sparks):
        step = (t + int(h2(k, seed, 6) * FRAMES)) % FRAMES
        l = int(wide * (0.14 + 0.72 * (k + h2(k, seed, 5)) / sparks) + math.sin(step + k) * 1.5)
        z = int(tall * 0.5 + step * tall * 0.095)
        if step < FRAMES - 1 and z < tall:
            spots.setdefault((l, z), 2 if step < 3 else 3)
    return spots


def framed(shots):
    xs, ys = [x for s in shots for x, _ in s], [y for s in shots for _, y in s]
    half, top = max(-min(xs), max(xs) + 1) + 1, min(ys) - 1
    out = []
    for shot in shots:
        img = Image.new("RGBA", (half * 2, -top), (0, 0, 0, 0))
        for (x, y), n in shot.items():
            img.putpixel((x + half, y - top), PALETTE[TONES[n][1]] + (255,))
        out.append(img)
    return out


def hearth_fire(facing):
    def spot(l, z):
        if facing == "c":
            return l + 8 - 69 + 32, (103 - l) // 2 - 8 - z - 48
        return l + 8 - 15 - 32, (35 + l + 1) // 2 - 8 - z - 48

    return framed([{spot(l, z): n for (l, z), n in blaze(WIDE, TALL, 6.2, 3, t, 5, 0.38).items()} for t in range(FRAMES)])


def small_fire():
    return framed([{(l - 9, -2 - z): n for (l, z), n in blaze(18, 22, 6, 5, t, 2, 0.75).items()} for t in range(FRAMES)])


def build():
    out = []
    for name, facing, shots in (("item_fire", None, small_fire()), ("hearth_fire_c", "c", hearth_fire("c")), ("hearth_fire_r", "r", hearth_fire("r"))):
        names = [name] + ["%s_%d" % (name, k) for k in range(2, FRAMES + 1)]
        for k, (full, img) in enumerate(zip(names, shots)):
            out.append((img, {"name": full, "file": "out/props/%s.png" % full, "width": img.width, "height": img.height,
                              "footprint": {"c": 0, "r": 0}, "facing": facing, "mount": "table", "collidable": False, "tall": False,
                              "frames": names[k:] + names[:k], "ms": MS}))
    return out
