import math

from modern import BLACK, CAMEL, CREAM, GRAY, LIGHT, PINK, WHITE, hue
from shoes_male import canvas, clog, down, laced, mule, padded, panda, retro, santa, sole, suede
from wear import Shoe


def sneakers(s):
    if not s.foot:
        return "linen", 0
    return sole(s, "linen", 1, -0.6) or ("sky", 0)


def maryjanes(s):
    if not s.foot:
        return "linen", 0
    if s.rise > 0.3 and -0.9 < s.fore < 1.5:
        return ("red", 0) if 0.1 < s.fore < 0.9 else ("linen", 0)
    return sole(s, "red", -2, -1.1) or ("red", 1 if s.fore > 1.7 else 0)


def flats(s):
    if not s.foot:
        return None
    if s.rise > 0.5 and s.fore < 1.2:
        return None
    if s.rise > 0.2 and s.fore < 2 and abs(s.out) < 0.8:
        return "gold", 1
    return "navy", 1


def sandals(s):
    if not s.foot:
        return ("gold", 0) if s.along < 0.87 else None
    if s.rise < -0.8 or 1.1 < s.fore < 2 or abs(s.out) < 0.5 and s.fore > 0:
        return "gold", 0
    return None


def ankle(s):
    if s.foot:
        return sole(s, "bark", -2) or ("bark", 1 if s.fore > 1.6 else 0)
    if s.out > 0.9 and abs(s.fore) < 0.7:
        return "gold", 0
    return "bark", 0


def tall(s):
    if s.foot:
        return sole(s, "coal", -2) or ("coal", 1)
    if s.along < 0.57:
        return "coal", 2
    if s.fore > 0 and abs(s.out) < 0.6:
        return "linen", -1 if int(s.along * 20) % 2 else 0
    return "coal", 1


def fur(s):
    if s.foot:
        return sole(s, "bark", -1) or ("tan", 0)
    return ("linen", 0) if s.along < 0.79 else ("tan", 0)


def hightops(s):
    if s.foot:
        if s.rise < -0.8 or s.fore > 1.9:
            return "white", 0
        return "red", 0
    return laced(s, ("red", 0), "white")


def chunky(s):
    if not s.foot:
        return "white", 0
    if s.rise < -0.5:
        return "white", 1 if int(s.fore + 9) % 2 else -1
    if s.fore > 1.8:
        return "ash", 0
    return ("rose", 1) if abs(s.fore - 0.6) < 0.7 else ("white", 0)


def loafers(s):
    if not s.foot:
        return "white", 0
    if s.rise > 0.5 and s.fore < 0.8:
        return "white", -1
    if s.rise < -1:
        return "coal", -1
    return ("ash", 0) if 0.9 < s.fore < 1.7 and s.rise > 0 else ("coal", 1)


def heels(s):
    if not s.foot:
        return ("coal", 1) if s.along < 0.83 and abs(s.rise) < 0.6 else None
    if s.rise < -1:
        return "red", 0
    if s.fore > 1.9 or s.fore < -1.4:
        return "coal", 1
    return None


def slippers(s):
    if not s.foot:
        return None
    if s.rise < (-0.9 if s.fore > 0 else 0.1):
        return "rose", 0
    if s.fore > 0.4:
        return "white", -1 if (math.floor(s.out * 1.2) + math.floor(s.fore * 1.2) * 2) % 3 == 0 else 1
    return None


def rain(s):
    if s.foot:
        return ("bark", 0) if s.rise < -0.9 else ("gold", 0)
    if s.along < 0.6:
        return "gold", 1
    return "gold", -1 if 0.6 < s.along < 0.66 else 0


def combat(s):
    if s.foot and s.rise < -0.6:
        return "coal", 0
    return laced(s, ("red", -1), "white", 0.58)


def western(s):
    if s.foot:
        return ("bark", 0) if s.rise < -0.8 else ("camel", 1 if s.fore > 1.8 else 0)
    if s.along < 0.6:
        return "bark", 0
    return ("white", 0) if abs(abs(s.out) - (s.along - 0.6) * 5) < 0.5 and s.along < 0.88 else ("camel", 0)


def runners(s):
    if not s.foot:
        return "white", 0
    if s.rise < -0.5:
        return "white", 1
    if s.fore > 1.8:
        return "gold", 1
    return ("coal", 1) if abs(s.fore + s.rise - 0.3) < 0.6 else ("orange", 0)


def warmers(s):
    if not s.foot:
        return "ash", -1 if int(math.atan2(s.out, s.fore) * 2 + 20) % 2 else 1
    if s.rise > 0.4 and s.fore < 0.6:
        return "ash", 0
    return ("white", 0) if s.rise < -0.8 else ("navy", 1)


def kkotsin(s):
    if not s.foot or s.rise > 0.6 and s.fore < 0.6:
        return None
    if s.rise < -0.8:
        return "white", 0
    if s.fore > 2.8 and s.rise > 0 or s.fore < -1.6:
        return "leaf", 1
    return ("gold", 1) if abs(s.fore - 0.8) < 0.6 and abs(s.out) > 1.2 else ("red", 1)


def ballet(s):
    if not s.foot:
        return PINK if 0.74 < down(s) < 0.82 or down(s) > 0.92 else None
    if s.rise > 0.4 and s.fore < 1.3:
        return None
    return hue(PINK, -1) if s.rise < -1.1 else PINK


def gladiator(s):
    if not s.foot:
        return ("leather", 1) if int(down(s) * 12.5) % 2 == 0 or abs(s.out) < 0.6 and s.fore > 0 else None
    if s.rise < -0.9:
        return "leather", -1
    if 1 < s.fore < 1.9 or s.fore < -1.6 or abs(s.out) < 0.5 and s.fore > 0:
        return "leather", 1
    return None


def wedge(s):
    if not s.foot:
        return WHITE if down(s) < 0.92 else None
    if s.rise < -0.2:
        return "mustard", 0 if int(s.rise * 2.5 + 9) % 2 else 1
    return WHITE if 0.8 < s.fore else None


def pumps(color):
    def paint(s):
        if not s.foot:
            return color if down(s) < 0.92 else None
        if s.rise < -1.1:
            return hue(color, -2)
        return color if s.fore > 1.6 or s.fore < -1.5 else None
    return paint


def laceup(s):
    if s.foot and s.rise < -0.8:
        return "camel", -1
    return laced(s, ("white", 0), "bark", 0.56)


def bunny(s):
    if not s.foot:
        return None
    if s.along > 1:
        return PINK if s.fore > 0.2 and abs(s.out) < 0.3 else WHITE
    if s.rise > 0.5 and s.fore < 0.2:
        return None
    if s.rise < -1.3:
        return PINK
    return WHITE


SHOES = (
    Shoe("female_sneakers", sneakers, 0.82, 0.4),
    Shoe("female_maryjanes", maryjanes, 0.65, 0.3),
    Shoe("female_flats", flats, 0.95, 0.3),
    Shoe("female_sandals", sandals, 0.8, 0.25),
    Shoe("female_ankle", ankle, 0.75, 0.4, 0.2),
    Shoe("female_tall", tall, 0.5, 0.35, 0.3),
    Shoe("female_fur", fur, 0.65, 0.5, 0.6),
    Shoe("female_hightops", hightops, 0.7, 0.4),
    Shoe("female_chunky", chunky, 0.8, 0.6),
    Shoe("female_loafers", loafers, 0.74, 0.35),
    Shoe("female_heels", heels, 0.8, 0.3),
    Shoe("female_slippers", slippers, 0.95, 0.6),
    Shoe("female_rain", rain, 0.52, 0.45, 0.6),
    Shoe("female_combat", combat, 0.58, 0.45, 0.2),
    Shoe("female_western", western, 0.52, 0.4, 0.5),
    Shoe("female_runners", runners, 0.84, 0.4),
    Shoe("female_warmers", warmers, 0.54, 0.5, 0.7),
    Shoe("female_suede", suede(GRAY, WHITE), 0.76, 0.4),
    Shoe("female_suede_pink", suede(PINK, WHITE), 0.76, 0.4),
    Shoe("female_panda", panda(BLACK), 0.76, 0.4),
    Shoe("female_canvas", canvas(BLACK), 0.9, 0.3),
    Shoe("female_clog", clog(WHITE), 0.95, 0.55),
    Shoe("female_clog_pink", clog(PINK), 0.95, 0.55),
    Shoe("female_mule", mule(CAMEL, CREAM), 0.95, 0.5),
    Shoe("female_kkotsin", kkotsin, 0.95, 0.35),
    Shoe("female_ballet", ballet, 0.7, 0.3),
    Shoe("female_gladiator", gladiator, 0.6, 0.3),
    Shoe("female_wedge", wedge, 0.84, 0.6),
    Shoe("female_pumps", pumps(("red", 1)), 0.84, 0.3),
    Shoe("female_laceup", laceup, 0.54, 0.4, 0.2),
    Shoe("female_padded", padded(LIGHT, WHITE), 0.6, 0.6, 0.3),
    Shoe("female_bunny", bunny, 0.7, 0.6, toe=(((-0.9, 1.4, 2.2), (0.8, 0.8, 1.5)), ((0.9, 1.4, 2.2), (0.8, 0.8, 1.5)))),
    Shoe("female_santa", santa(("red", 1), BLACK), 0.6, 0.45, 0.6),
    Shoe("female_retro", retro(("violet", 1), WHITE, ("gold", 1)), 0.88, 0.45),
)
