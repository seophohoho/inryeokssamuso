import math

from modern import BLACK, CAMEL, CREAM, GRAY, NAVY, WHITE, hue
from wear import Shoe


def sole(s, cloth, shift=0, high=-0.9):
    return (cloth, shift) if s.foot and s.rise < high else None


def sneakers(s):
    if not s.foot:
        return "linen", 0
    return sole(s, "linen", 1, -0.6) or ("red", 1 if s.fore > 1.6 else 0)


def hightops(s):
    if s.foot and s.fore > 2.5:
        return "linen", 0
    if not s.foot and s.fore > 0 and abs(s.out) < 0.6:
        return "linen", 0
    return sole(s, "linen") or ("coal", 0)


def oxfords(s):
    if not s.foot:
        return "coal", 1
    if 1.2 < s.fore < 1.9 and s.rise > 0:
        return "coal", -2
    return sole(s, "bark", -1) or ("bark", 1 if s.fore > 1.9 else 0)


def sandals(s):
    if not s.foot:
        return ("leather", 0) if s.along < 0.92 else None
    if s.rise < -0.8 or 0.9 < s.fore < 2.2 or -1.4 < s.fore < -0.4:
        return "leather", 0
    return None


def work(s):
    if s.foot:
        return sole(s, "bark", -1) or ("tan", 1 if s.fore > 1.8 else 0)
    if s.fore > 0 and abs(s.out) < 0.6:
        return "bark", 0
    return "tan", -1 if s.along < 0.76 else 0


def laced(s, cloth, lace, low=0.0):
    if abs(s.out) < 1 and (s.foot and 0 < s.fore < 1.8 or not s.foot and s.fore > 0.6 and s.along > low):
        return (lace, 0) if int(s.z * 1.05 + 9) % 2 else (cloth[0], cloth[1] - 1)
    return cloth


def runners(s):
    if not s.foot:
        return "navy", 1
    if s.rise < -0.5:
        return "white", 1
    if s.fore > 2 or s.fore < -1.8:
        return "orange", 0
    return ("white", 0) if abs(s.fore + s.rise - 0.4) < 0.6 else ("navy", 1)


def whites(s):
    if not s.foot:
        return None if s.along < 0.9 else ("white", 0)
    if s.rise < -0.9:
        return "linen", -1
    return ("green", 0) if s.fore < -1.5 else ("white", 1 if s.fore > 1.4 else 0)


def slipon(s):
    if not s.foot:
        return None
    if s.rise < -0.7:
        return "white", 0
    if s.rise > 0.7 and s.fore < 0.6:
        return "coal", 0
    return ("coal", 1) if (math.floor(s.out / 1.1) + math.floor(s.fore / 1.1)) % 2 else ("white", 0)


def loafers(s):
    if not s.foot or s.rise > 0.5 and s.fore < 1:
        return None
    if s.rise < -1:
        return "coal", 0
    return ("gold", 0) if 1 < s.fore < 2 and s.rise > 0 else ("red", -1)


def dress(s):
    if not s.foot:
        return "navy", 0
    if s.rise < -1:
        return "coal", -1
    return "coal", 2 if s.fore > 2 and s.rise > 0 else 0


def slides(s):
    if not s.foot:
        return None
    if s.rise < (-1.3 if s.fore > 0 else 0.1):
        return "coal", 1
    if s.fore > 0.4 and s.rise > -0.7:
        return ("white", 0) if 0 < s.rise < 1.1 else ("coal", 1)
    return None


def chelsea(s):
    if s.foot:
        return ("bark", -1) if s.rise < -0.9 else ("camel", 0)
    if abs(s.fore) < 0.9:
        return "bark", 0
    return "camel", 1 if s.along < 0.78 else 0


def combat(s):
    if s.foot and s.rise < -0.8:
        return "coal", -1
    return laced(s, ("coal", 1), "ash", 0.6)


def rain(s):
    if s.foot:
        return ("linen", 0) if s.rise < -0.8 else ("green", 1)
    if s.along < 0.6:
        return "linen", 0
    return "green", 1


def hoops(s):
    if s.foot:
        if s.rise < -0.7:
            return "white", 0
        return ("coal", 1) if s.fore > 1.8 else ("red", 0)
    if s.along < 0.74:
        return "coal", 1
    return laced(s, ("red", 1), "white", 0.74)


def suede(color, trim):
    def paint(s):
        if not s.foot:
            return WHITE
        if s.rise < -0.9:
            return WHITE
        if abs(s.out) > 1 and abs(s.fore - 0.2) < 0.5:
            return trim
        return color
    return paint


def panda(color):
    def paint(s):
        if not s.foot:
            return WHITE if s.along < 0.88 else color
        if s.rise < -0.7:
            return WHITE
        if s.fore > 2 or s.fore < -0.9 or abs(s.out) > 1 and abs(s.fore - 0.4) < 0.6:
            return color
        return WHITE
    return paint


def canvas(color):
    def paint(s):
        if not s.foot:
            return None
        if s.rise < -0.6 or s.fore > 2.1:
            return WHITE
        return laced(s, color, "snow")
    return paint


def chunky(color, trim):
    def paint(s):
        if not s.foot:
            return WHITE
        if s.rise < -0.4:
            return hue(WHITE, 0 if int(s.fore + 9) % 2 else -1)
        return trim if abs(s.fore - 0.6) < 0.7 or s.fore < -1.6 else color
    return paint


def clog(color):
    def paint(s):
        if not s.foot or s.fore < -0.2 and s.rise > 0:
            return None
        if s.rise < -1:
            return hue(color, -2)
        return hue(color, -1 if s.fore > 0.4 and s.rise > 0 and (math.floor(s.out * 1.1) + math.floor(s.fore * 1.1)) % 2 else 0)
    return paint


def mule(color, fur):
    def paint(s):
        if not s.foot or s.fore < -0.4 and s.rise > 0.2:
            return None
        if s.rise < -0.9:
            return "bark", 0
        return fur if s.fore < 0.9 and s.rise > -0.2 else color
    return paint


SHOES = (
    Shoe("male_sneakers", sneakers, 0.8, 0.4),
    Shoe("male_hightops", hightops, 0.75, 0.4),
    Shoe("male_oxfords", oxfords, 0.85, 0.3),
    Shoe("male_sandals", sandals, 0.85, 0.25),
    Shoe("male_work", work, 0.7, 0.5, 0.2),
    Shoe("male_runners", runners, 0.88, 0.45),
    Shoe("male_whites", whites, 0.84, 0.4),
    Shoe("male_slipon", slipon, 0.9, 0.35),
    Shoe("male_loafers", loafers, 0.95, 0.35),
    Shoe("male_dress", dress, 0.82, 0.3),
    Shoe("male_slides", slides, 0.95, 0.55),
    Shoe("male_chelsea", chelsea, 0.72, 0.4),
    Shoe("male_combat", combat, 0.6, 0.45, 0.2),
    Shoe("male_rain", rain, 0.52, 0.45, 0.7),
    Shoe("male_hoops", hoops, 0.66, 0.5, 0.2),
    Shoe("male_suede", suede(GRAY, WHITE), 0.8, 0.45),
    Shoe("male_suede_navy", suede(NAVY, WHITE), 0.8, 0.45),
    Shoe("male_panda", panda(BLACK), 0.8, 0.45),
    Shoe("male_canvas", canvas(BLACK), 0.9, 0.35),
    Shoe("male_chunky", chunky(GRAY, BLACK), 0.8, 0.65),
    Shoe("male_clog", clog(CREAM), 0.95, 0.6),
    Shoe("male_clog_black", clog(BLACK), 0.95, 0.6),
    Shoe("male_mule", mule(CAMEL, CREAM), 0.95, 0.55),
)
