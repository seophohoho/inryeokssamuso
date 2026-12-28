import math
from pathlib import Path

from PIL import Image

from palette import PALETTE

OUT = Path(__file__).resolve().parent.parent / "out" / "clockwork"

HOURS = {"sunrise": 5, "day": 8, "sunset": 17, "night": 20}
DAWN = HOURS["sunrise"]
STEPS = 48

RIM = 25
FACE = 21
DIAL = (RIM + 1, RIM * 2 + 1)
JOINT = ("T5", "P3")
PIVOT = (RIM, RIM)

LIT = ("W3", "E3", "P3", "T5")
DIM = ("W3", "T5", "O1", "T5")
SKY = {
    "sunrise": ("F3", "Q2", "Q1"),
    "day": ("L2", "L1", "B2"),
    "sunset": ("F2", "H4", "U1"),
    "night": ("B1", "B0", "B0"),
}
STARS = ((9, 12), (12, 8), (20, 5), (23, 9), (21, 16), (10, 16))

SUN = [
    "...o...",
    ".ohhao.",
    ".hhaab.",
    "ohaaabo",
    ".aaabb.",
    ".oabbo.",
    "...o...",
]
SUN_KEY = {"o": "F2", "h": "F4", "a": "F3", "b": "F2"}

MOON = [
    "..hhh..",
    ".hhb...",
    "hhb....",
    "hhb....",
    "hhhb..h",
    ".hhhhhb",
    "..bbb..",
]
MOON_KEY = {"h": "L3", "b": "L2"}

FACE_W, FACE_H = 18, 11

ORB = [
    "..ooo..",
    ".ohhao.",
    "ohhaaao",
    "ohaaaao",
    "oaaaaao",
    ".oaaao.",
    "..ooo..",
]
ORB_KEY = {"o": "F1", "h": "F4", "a": "F3"}
DUSK_KEY = {"o": "F1", "h": "F3", "a": "F2"}
RAYS = [
    ".....r.....",
    ".r.......r.",
    "...........",
    "...........",
    "...........",
    "r.........r",
    "...........",
    "...........",
    "...........",
    ".r.......r.",
    ".....r.....",
]
CLOUD = [
    "....www.....",
    "..wwwwwww...",
    ".wwwwwwwwww.",
    "wwwwwwwwwwww",
    "cccccccccccc",
    ".cccccccccc.",
]
LIGHT = {"w": "L3", "c": "L2"}
GREY = {"w": "L2", "c": "C1"}
DARK = {"w": "S4", "c": "S3"}
TREE = [
    "...hhhh....",
    ".hhhhhaaa..",
    "hhhhaaaaaa.",
    "hhaaaaaaaab",
    "haaaaaaaabb",
    ".aabbaabbb.",
    "...bkkb....",
    "....kk.....",
    "....kk.....",
]
PINE = [
    ".....w.....",
    "....wwW....",
    "....wtt....",
    "...wwwWW...",
    "....ttt....",
    "..wwwwwWW..",
    "...ttttt...",
    ".wwwwwwWWW.",
    ".....k.....",
]
BOLT = [
    "..ff",
    ".ff.",
    "ffff",
    ".ff.",
    "ff..",
]
ASK = [
    ".qqq.",
    "q...q",
    "...qq",
    "..q..",
    ".....",
    "..q..",
]

SUNNY = ("L1",) * 11
STARRY = ("B0",) * 11


def dots(name, *spots):
    return [(["x"], {"x": name}, x, y) for x, y in spots]


NIGHT_STARS = dots("F3", (2, 1), (15, 2), (4, 6), (13, 8), (16, 6), (8, 9))
DRIPS = dots("A3", (3, 8), (7, 8), (11, 8), (15, 8), (2, 9), (6, 9), (10, 9), (14, 9), (5, 10), (9, 10), (13, 10))
FLAKES = dots("L3", (3, 8), (7, 9), (11, 8), (15, 9), (5, 10), (9, 7), (13, 10), (1, 9))

PICTURES = {
    "time_sunrise": (("Q2",) * 5 + ("Q1",) * 3 + ("N2", "N1", "N1"), [(RAYS[:6], {"r": "F1"}, 3, 1), (ORB[:5], ORB_KEY, 5, 3)]),
    "time_day": (("L1",) * 7 + ("N2", "N2", "N1", "N1"), [(["....nnnn....", "..nnnnnnnn..", "nnnnnnnnnnnn"], {"n": "N2"}, 7, 5), (ORB, ORB_KEY, 2, 0)]),
    "time_sunset": (("U1", "U1", "Q1", "Q1", "H4", "H4", "H4", "F1", "B1", "B1", "B1"), [(ORB[:5], DUSK_KEY, 5, 3), (["ggggg", ".ggg.", "..g.."], {"g": "F3"}, 6, 8)]),
    "time_night": (("B0",) * 8 + ("B1",) * 3, [*NIGHT_STARS[:5], (MOON, MOON_KEY, 6, 0)]),
    "weather_clear": (SUNNY, [(RAYS, {"r": "F2"}, 3, 0), (ORB, ORB_KEY, 5, 2)]),
    "weather_clear_night": (STARRY, dots("F4", (2, 2), (6, 1), (10, 3), (15, 1), (4, 6), (8, 7), (13, 6), (16, 8), (2, 9), (11, 9)) + [(["..s..", ".sss.", "..s.."], {"s": "F3"}, 11, 4)]),
    "weather_cloudy": (SUNNY, [(ORB, ORB_KEY, 1, 0), (CLOUD, LIGHT, 5, 4)]),
    "weather_cloudy_night": (STARRY, [*NIGHT_STARS, (MOON, MOON_KEY, 2, 1), (CLOUD, GREY, 5, 4)]),
    "weather_overcast": (("C1",) * 11, [(CLOUD, LIGHT, 0, 1), (CLOUD, GREY, 6, 4)]),
    "weather_fog": (("L1",) * 3 + ("L2",) * 8, [(["wwwwwwwwwwww"], {"w": "L3"}, x, y) for x, y in ((3, 2), (0, 4), (6, 6), (2, 8))]),
    "weather_rain": (("B1",) * 11, [(CLOUD, GREY, 3, 1), *DRIPS]),
    "weather_snow": (("B2",) * 11, [(CLOUD, LIGHT, 3, 0), *FLAKES]),
    "weather_storm": (("B0",) * 11, [(CLOUD, DARK, 3, 0), (BOLT, {"f": "F3"}, 7, 6), *dots("A3", (3, 8), (14, 8), (5, 10), (12, 10))]),
    "weather_unknown": (("E2",) * 11, [(ASK, {"q": "W5"}, 6, 2)]),
    "season_spring": (("L2",) * 9 + ("N2", "N1"), [(TREE, {"h": "Q2", "a": "Q1", "b": "R4", "k": "W3"}, 4, 1), *dots("Q1", (1, 6), (16, 8), (2, 9), (13, 9))]),
    "season_summer": (("L1",) * 9 + ("N2", "N1"), [(ORB[2:], ORB_KEY, 13, 0), (TREE, {"h": "N2", "a": "N1", "b": "V1", "k": "W3"}, 2, 1)]),
    "season_autumn": (("L2",) * 9 + ("T5", "T4"), [(TREE, {"h": "F2", "a": "F1", "b": "R2", "k": "W2"}, 4, 1), *dots("F1", (1, 7), (16, 7), (3, 9), (14, 9), (12, 10))]),
    "season_winter": (("L1",) * 9 + ("L3", "L2"), [(PINE, {"w": "L3", "W": "L2", "t": "N1", "k": "W3"}, 4, 1), *dots("L3", (2, 2), (15, 3), (1, 6), (16, 7))]),
}


def canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def dot(img, x, y, name):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), PALETTE[name] + (255,))


def save(name, img):
    img.save(OUT / (name + ".png"))


def stamp(img, left, top, rows, key):
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            if mark in key:
                dot(img, left + x, top + y, key[mark])


def turn(hour):
    return math.pi / 2 + ((hour - DAWN) % 24) / 24 * math.pi


def toward(hour, far):
    angle = turn(hour)
    return PIVOT[0] + math.cos(angle) * far, PIVOT[1] + math.sin(angle) * far


def time_at(x, y):
    angle = math.atan2(y - PIVOT[1], x - PIVOT[0]) % (2 * math.pi)
    hour = ((angle - math.pi / 2) / math.pi * 24) % 48
    hour = (min(hour, 23.999) + DAWN) % 24
    return next((name for name, start in reversed(HOURS.items()) if hour >= start), "night")


def dial():
    img = canvas(*DIAL)
    for y in range(img.height):
        for x in range(img.width):
            far = math.hypot(x - PIVOT[0], y - PIVOT[1])
            if far > RIM + 0.3:
                continue
            if far > FACE + 0.3:
                near = (x - PIVOT[0]) * 0.4 + (y - PIVOT[1]) < 0
                dot(img, x, y, (LIT if near else DIM)[min(3, int(RIM + 0.3 - far))])
                continue
            inner, middle, outer = SKY[time_at(x, y)]
            band = far / FACE
            dot(img, x, y, inner if band < 0.55 else middle if band < 0.85 else outer)
    for x, y in STARS:
        if math.hypot(x - PIVOT[0], y - PIVOT[1]) < FACE and time_at(x, y) == "night":
            dot(img, x, y, "F4")
    x, y = toward(12.5, 14)
    stamp(img, round(x) - 3, round(y) - 3, SUN, SUN_KEY)
    x, y = toward(0.5, 13)
    stamp(img, round(x) - 3, round(y) - 3, MOON, MOON_KEY)
    save("dial", joined(img))


def joined(img):
    wide, deep = canvas(img.width + len(JOINT), img.height), len(LIT) - 1
    wide.paste(img, (0, 0))
    for x, name in enumerate(JOINT, img.width):
        for y in range(img.height):
            if deep <= y < img.height - deep:
                dot(wide, x, y, name)
            else:
                wide.putpixel((x, y), img.getpixel((img.width - 1, y)))
    return wide


def hand(step):
    img = canvas(DIAL[0] + 3, DIAL[1])
    angle = turn(DAWN + (step + 0.5) * 24 / STEPS)
    dx, dy = math.cos(angle), math.sin(angle)
    marks = {}
    for y in range(img.height):
        for x in range(img.width):
            along = (x - PIVOT[0]) * dx + (y - PIVOT[1]) * dy
            across = (y - PIVOT[1]) * dx - (x - PIVOT[0]) * dy
            wide = 0.75 if along < 11 else max(0, (18.5 - along) * 0.42)
            if -1 < along < 18.5 and abs(across) <= wide or math.hypot(x - PIVOT[0], y - PIVOT[1]) < 2.4:
                marks[x, y] = "F3" if across * (1 if dx < 0 else -1) > 0.2 else "G3"
    for x, y in list(marks):
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in marks:
                dot(img, x + i, y + j, "W0")
    for (x, y), name in marks.items():
        dot(img, x, y, name)
    dot(img, *PIVOT, "W2")
    save("hand_%d" % step, img)


def board():
    size = 16
    img = canvas(size, size)
    for y in range(size):
        for x in range(size):
            across, down = min(x, size - 1 - x), min(y, size - 1 - y)
            if across + down < 2:
                continue
            near = y < size / 2 if down <= across else x < size / 2
            deep = min(across, down, across + down - 2)
            dot(img, x, y, (LIT if near else DIM)[deep] if deep < 3 else "P3")
    save("board", img)


def chain():
    img = canvas(5, 8)
    for y in range(8):
        for x in range(5):
            dot(img, x, y, "W3" if x in (0, 4) else ("E3", "P3", "T5")[x - 1] if y % 4 != 3 else "W5")
    save("chain", img)


def pictures():
    for name, (sky, stamps) in PICTURES.items():
        view = canvas(FACE_W, FACE_H)
        for y, tone in enumerate(sky):
            for x in range(FACE_W):
                dot(view, x, y, tone)
        for rows, key, x, y in stamps:
            stamp(view, x, y, rows, key)
        img = canvas(FACE_W + 2, FACE_H + 2)
        for y in range(img.height):
            for x in range(img.width):
                dot(img, x, y, "T5")
        img.paste(view, (1, 1))
        save(name, img)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    dial()
    for step in range(STEPS):
        hand(step)
    board()
    chain()
    pictures()


if __name__ == "__main__":
    build()
