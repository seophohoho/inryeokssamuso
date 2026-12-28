import math
from pathlib import Path

from PIL import Image

import cafe
import modern_wallprops
import park
from iso import h2, vnoise
from modern_wallprops import TOWERS, bush
from park_built import garden
from park_ray import noise, tone

OUT = Path(__file__).resolve().parent.parent / "out" / "views"
GRAIN = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
SUN = {"sunrise": ("F4", "F3"), "sunset": ("F4", "F3")}


def sky(x, z, bands):
    for (low, under), (high, over) in zip(bands, bands[1:]):
        if z < high:
            return over if (z - low) / (high - low) > (GRAIN[z % 4][x % 4] + 0.5) / 16 else under
    return bands[-1][1]


def disc(x, z, cx, cz, r):
    return (x - cx) ** 2 + (z - cz) ** 2 < r * r


def star(x, z, seed):
    return h2(x, z, seed) > 0.982


CITY = {
    "sunrise": {"sky": ((20, "F4"), (32, "Q2"), (43, "C2"), (54, "L2")), "walls": ("Q2", "E2", "Q1"), "edge": "Q1", "panes": ("F4", "C2", 0.4), "bush": ("leaf4", "leaf2")},
    "sunset": {"sky": ((20, "F3"), (30, "F2"), (39, "Q1"), (48, "U2"), (57, "U1")), "walls": ("R1", "S1", "R2"), "edge": "R0", "panes": ("F3", "R3", 0.4), "bush": ("leaf2", "leaf1")},
    "night": {"sky": ((20, "B1"), (42, "B0")), "walls": ("S0", "S1", "S0"), "edge": "OUT", "panes": ("F3", "S2", 0.42), "bush": ("leaf1", "leaf0")},
}
STREET = {
    "sunrise": {"sky": ((34, "F4"), (46, "Q2"), (58, "C2"), (70, "L2")), "wall": "Q2", "panes": ("F4", "Q1", 0.55), "ground": ("path3", "path1"), "trunk": "W2",
                "leaves": ("bloom5", "bloom4", "bloom3"), "green": ("leaf4", "leaf3"), "hedge": ("leaf2", "leaf1")},
    "sunset": {"sky": ((34, "F3"), (44, "F2"), (54, "Q1"), (66, "U2"), (76, "U1")), "wall": "R4", "panes": ("F3", "R2", 0.6), "ground": ("path1", "path0"), "trunk": "W1",
               "leaves": ("bloom3", "bloom2", "bloom1"), "green": ("leaf2", "leaf1"), "hedge": ("leaf1", "leaf0")},
    "night": {"sky": ((34, "B1"), (62, "B0")), "wall": "S1", "panes": ("F3", "S0", 1), "ground": ("S1", "S0"), "trunk": "OUT",
              "leaves": ("bloom2", "bloom1", "bloom0"), "green": ("leaf1", "leaf0"), "hedge": ("leaf0", "OUT")},
}


PARK = {
    "sunrise": {"sky": ((26, ("ember", 4)), (38, ("lotus", 3)), (50, ("lotus", 2)), (64, ("glass", 3))), "leaf": 3, "bloom": ("bloom", 4)},
    "sunset": {"sky": ((26, ("ember", 2)), (38, ("ember", 1)), (48, ("red", 5)), (58, ("iris", 2)), (68, ("iris", 1))), "leaf": 1, "bloom": ("azalea", 1)},
    "night": {"sky": ((26, ("water", 0)), (52, ("tile", 1)), (70, ("tile", 0))), "leaf": 0, "bloom": ("bloom", 0)},
}
FLIES = ((6, 22), (14, 15), (17, 31), (29, 12), (33, 25), (43, 34))


def city(time):
    look = CITY[time]

    def view(l, z):
        if z < bush(l):
            return "!" + look["bush"][z <= bush(l) - 3 and h2(l // 2, z // 2, 5) >= 0.28]
        for k, (a, b, top) in enumerate(TOWERS):
            if a <= l < b and z < top:
                if l == b - 1:
                    return "!" + look["edge"]
                on, off, share = look["panes"]
                if (l - a) % 2 == 1 and z % 3 < 2:
                    return "!" + (on if h2(k * 31 + (l - a) // 2, z // 3, 13) < share else off)
                return "!" + look["walls"][k % 3]
        if time in SUN and disc(l, z, 40, 37, 6):
            return "!" + SUN[time][not disc(l, z, 40, 37, 4.5)]
        if time == "night":
            if disc(l, z, 43, 50, 5) and not disc(l, z, 40.5, 51.5, 4.6):
                return "!F4"
            if star(l, z, 6) and z > 30:
                return "!L3" if h2(l, z, 7) > 0.4 else "!L1"
        return "!" + sky(l, z, look["sky"])

    return view


def lamplight(x, z):
    if x in (46, 47) and 6 <= z < 29:
        return "!S0"
    if disc(x, z, 46.5, 30.5, 3):
        return "!F4"
    return "!F3" if disc(x, z, 46.5, 30.5, 4.4) else None


def street(time):
    look = STREET[time]

    def view(x, z):
        lamp = lamplight(x, z) if time == "night" else None
        if lamp:
            return lamp
        near = time == "night" and abs(x - 46.5) / 17 + abs(z - 4) / 7 < 1 + h2(x, z, 9) * 0.25
        if z < 6:
            return "!G3" if near else "!" + look["ground"][(x + z) % 7 == 0]
        trunk = min(abs(x - 21), abs(x - 59)) < 1.5 and z < 36
        crown = vnoise(x, z, 8, 11) + (0.16 if 26 <= z < 58 else -0.1)
        if crown > 0.56 and z > 16:
            if vnoise(x, z, 11, 2) > 0.62:
                return "!" + look["green"][h2(x, z, 4) >= 0.6]
            shade = vnoise(x, z, 3, 5)
            return "!" + look["leaves"][0 if shade > 0.6 else 1 if shade > 0.36 else 2]
        if trunk:
            return "!" + look["trunk"]
        if z < 12:
            return "!leaf2" if near else "!" + look["hedge"][h2(x // 2, z, 8) >= 0.7]
        if z < 34:
            if 14 <= z < 28 and x % 12 in (4, 5, 6, 7) and z % 8 > 2:
                on, off, share = look["panes"]
                return "!" + (on if h2(x // 12, z // 8, 14) < share else off)
            return "!" + look["wall"]
        if time == "night" and disc(x, z, 34, 66, 5.5) and not disc(x, z, 31, 67.5, 5):
            return "!F4"
        if time == "night" and star(x, z, 6):
            return "!L3" if h2(x, z, 7) > 0.4 else "!L1"
        return "!" + sky(x, z, look["sky"])

    return view


def park_view(time):
    look = PARK[time]

    def view(u, v, k):
        x, z = int(u), int(v)
        near = 0
        if time == "night":
            if disc(x, z, 38, 50, 3.6):
                return tone("ember", 5 if disc(x, z, 37.5, 50.5, 2.4) else 3)
            if x in (38, 39) and z < 47:
                return tone("stone", 5 if x == 38 else 3)
            if (x, z) in FLIES:
                return tone("ember", 3)
            near = 1.6 * max(0, 1 - math.hypot(x - 38, (z - 34) * 0.8) / 17)
        if v < 24 + 5 * math.sin(u * 0.4):
            return tone("leaf", look["leaf"] + near + (noise(u // 2, v // 2, 5) > 0.55) - (noise(u // 3, v // 3, 6) < 0.3) + k)
        if v < 30 + 4 * math.sin(u * 0.4 + 1):
            ramp, step = look["bloom"]
            return tone(ramp, step + near + (noise(u // 2, v // 2, 7) > 0.5) + k)
        if time in SUN and disc(x, z, 34, 39, 6):
            return tone("ember", 5 if disc(x, z, 34, 39, 4.5) else 3)
        if time == "night":
            if disc(x, z, 11, 57, 5) and not disc(x, z, 8.5, 58.5, 4.6):
                return tone("ember", 4)
            if star(x, z, 6):
                return tone("glass", 4 if h2(x, z, 7) > 0.4 else 2)
        return sky(x, z, look["sky"])

    return view


WINDOWS = {"wall_city_window": (modern_wallprops.window, city), "wall_cafe_window": (cafe.window, street)}
TIMES = tuple(CITY)
VIEWS = {}
GATE = "park_front_gate_r"
RIMS = {GATE: GATE + "_rim"}


def cut(name, seen, on):
    over = Image.new("RGBA", seen.size, (0, 0, 0, 0))
    over.paste(seen, (0, 0), on)
    box = on.getbbox()
    over.crop(box).save(OUT / (name + ".png"))
    return [name, box[0], box[1]]


def changed(a, b):
    on = Image.new("L", a.size, 0)
    on.putdata([255 * (p != q) for p, q in zip(a.getdata(), b.getdata())])
    return on


def through(view):
    img = park.front_gate(view)
    return img.crop(park.trim(img))


def front_gate():
    glass = changed(through(lambda *_: tone("ink", 0)), through(lambda *_: tone("plaster", 5)))
    day = through(garden)
    rim = day.copy()
    rim.paste((0, 0, 0, 0), (0, 0), glass)
    rim.save(OUT / (RIMS[GATE] + ".png"))
    seen = {"day": day, **{time: through(park_view(time)) for time in TIMES}}
    return {time: cut("%s_%s" % (GATE, time), img, glass) for time, img in seen.items()}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    VIEWS[GATE] = front_gate()
    for name, (draw, scene) in WINDOWS.items():
        for facing in "cr":
            full = "%s_%s" % (name, facing)
            day, VIEWS[full] = draw(facing).c.image(), {}
            for time in TIMES:
                seen = draw(facing, scene(time)).c.image()
                VIEWS[full][time] = cut("%s_%s" % (full, time), seen, changed(day, seen))
    return VIEWS


if __name__ == "__main__":
    print(build())
