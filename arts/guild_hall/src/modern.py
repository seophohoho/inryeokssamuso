import math

LONG = 0.94
WHITE, CREAM, GRAY, STONE = ("snow", 0), ("linen", 0), ("ash", 0), ("steel", 0)
BLACK, CHARCOAL, NAVY, BLUE, LIGHT = ("coal", 0), ("coal", 1), ("navy", 0), ("sky", 0), ("light", 0)
PINK, RED, WINE, ORANGE, GOLD = ("pink", 0), ("rose", 0), ("red", 0), ("orange", 0), ("gold", 0)
KHAKI, CAMEL, BEIGE, BROWN = ("green", 0), ("camel", 0), ("tan", 1), ("leather", 0)
ZIP = ("plate", 1)


def hue(color, n):
    return color[0], color[1] + n


def ribbed(s, color, low=14.2):
    if s.arm and s.along > 0.84 or s.part == "roll":
        return hue(color, -1)
    if s.part == "body" and s.z < low:
        return hue(color, -1 if s.px % 2 else 0)
    return None


def tie(s, color, low, stripe=0):
    if s.arm or not s.front or abs(s.x) > 1.05 or s.z < low + abs(s.x):
        return None
    return hue(color, stripe if stripe and (s.z + s.x * 0.8) % 2.6 < 1 else 0)


def lapel(s, color, low, shirt=0.4, wide=0.66, inner=WHITE):
    if s.arm:
        return None
    if s.notch(low + 2, shirt) or s.collar(0.7):
        return inner
    return hue(color, 1) if s.notch(low, wide) or s.collar(1.9) else None


def skin(s, back=0.5, front=1.1):
    return s.part == "body" and s.collar(front if s.front else back)


def chest(s, wide, low, high):
    return s.part == "body" and s.front and abs(s.x) < wide and s.band(low, high)


def badge(s, low=20, high=21.6):
    return s.part == "body" and s.front and 1.8 < s.x < 3.6 and s.band(low, high)


def tee(color, trim=None, inner=None, art=None):
    edge = trim or hue(color, -1)

    def paint(s):
        if s.arm:
            if inner and s.along > 0.52:
                return hue(inner, -1 if s.along > 0.86 else 0)
            return edge if s.along > 0.44 else color
        if skin(s):
            return None
        if s.collar(1.9):
            return edge
        if inner and s.z < 13.4:
            return inner
        return art and art(s) or color
    return paint


def letters(color, low=21.2, wide=3):
    return lambda s: color if chest(s, wide, low, low + 1.1) and s.px % 4 else None


def poster(back, shape):
    def art(s):
        if not chest(s, 3.1, 16.2, 21.4):
            return None
        return shape if math.hypot(s.x, s.z - 19) < 1.8 else back
    return art


def stripe(color, line, step=2.7):
    def paint(s):
        if skin(s, 0.6, 1):
            return None
        if not s.arm and s.collar(1.7):
            return hue(color, -1)
        return line if (s.z + 0.4) % step < 1 else color
    return paint


def raglan(color, sleeve):
    def paint(s):
        if s.arm:
            return hue(sleeve, -1 if s.along > 0.6 else 0)
        if skin(s, 0.9, 0.9):
            return None
        return sleeve if s.collar(1.7) or s.z > 21 and abs(s.x) > 2.8 + (26.4 - s.z) * 0.42 else color
    return paint


def polo(color, trim):
    def paint(s):
        if s.arm:
            return trim if s.along > 0.4 else color
        if s.notch(24, 0.5):
            return None
        if s.notch(22.6, 0.75) or s.collar(1.9):
            return trim
        if s.line() and s.z > 19.8:
            return hue(color, -1)
        return hue(color, -1 if s.z < 13.8 else 0)
    return paint


def shirt(color, line=None):
    def paint(s):
        if s.arm:
            return hue(color, -1) if s.along > 0.86 else line if line and s.px % 3 == 0 else color
        if s.notch(24.4, 0.5):
            return None
        if s.notch(22.8, 0.75) or s.collar(1.7):
            return hue(color, 1)
        if s.line():
            return hue(color, -2 if s.z % 2.6 < 1 else -1)
        if s.front and 1.8 < s.x < 4.2 and s.band(21, 21.9):
            return hue(color, -1)
        return line if line and s.px % 3 == 0 else color
    return paint


def check(color, line=-1, inner=WHITE):
    def paint(s):
        if s.arm:
            return hue(color, line * ((s.z % 3.4 < 1) + (abs(s.fore) < 0.6)))
        if s.front and abs(s.x) < 1.5 + max(0, s.z - 21) * 0.2:
            return None if s.collar(0.9) else inner
        if s.collar(1.8) or s.front and abs(s.x) < 2.4:
            return hue(color, 1)
        return hue(color, line * ((s.z % 3.4 < 1) + ((s.turn * 5.2 + 1.4) % 3.2 < 1)))
    return paint


def sweat(color, art=None):
    def paint(s):
        if skin(s, 0.8, 0.8):
            return None
        if not s.arm and s.collar(1.7):
            return hue(color, -1)
        return art and art(s) or ribbed(s, color) or color
    return paint


def hoodie(color, cord=WHITE, art=None):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.82 else 0)
        if s.part == "hood":
            return hue(color, -1 if s.y > 1 and abs(s.x) < 2.6 else 0)
        if s.notch(24.6, 0.8):
            return hue(color, -2)
        if s.front and 0.9 < abs(s.x) < 1.8 and s.z > 21.4:
            return cord
        if s.front and s.band(14.8, 18.2) and abs(s.x) < 3.6:
            return hue(color, -1 if s.z > 17.2 or abs(s.x) > 2.6 else 0)
        return art and art(s) or hue(color, -1 if s.z < 13.8 else 0)
    return paint


def ziphood(color, inner=WHITE, cord=WHITE):
    def paint(s):
        if s.part == "hood":
            return hue(color, -1 if s.y > 1 and abs(s.x) < 2.6 else 0)
        if not s.arm and s.front:
            if s.notch(21.4, 0.55):
                return None if s.collar(0.7) else inner
            if s.line():
                return ZIP
            if 1.6 < abs(s.x) < 2.7 and s.band(19.4, 23.4):
                return cord
            if s.band(14.2, 17.4) and abs(abs(s.x) - 2 - (s.z - 14.2) * 0.6) < 0.6:
                return hue(color, -1)
        return ribbed(s, color) or color
    return paint


def halfzip(color, trim):
    def paint(s):
        if s.part == "roll":
            return trim
        if s.arm:
            return hue(color, -1 if s.along > 0.84 else 0)
        if s.front and abs(s.x) < 0.6 and s.z > 20.4:
            return ZIP
        if s.notch(22, 0.5) or s.collar(1.9):
            return trim
        return ribbed(s, color) or color
    return paint


def knit(color):
    def paint(s):
        if skin(s, 0.8, 0.8):
            return None
        if not s.arm and s.collar(1.7):
            return hue(color, -1)
        if s.arm and s.along < 0.84 and abs(s.fore) < 0.7 and s.along * 13 % 2 < 1:
            return hue(color, -1)
        if s.part == "body" and s.front and s.z > 14.6 and (1.2 < abs(s.x) < 2.1 or 3.2 < abs(s.x) < 4.1) and (s.z + (abs(s.x) > 3)) % 2 < 1:
            return hue(color, -1)
        return ribbed(s, color) or color
    return paint


def knitvest(color, inner=WHITE, wide=5.6):
    def paint(s):
        if s.arm:
            return hue(inner, -1 if s.along > 0.84 else 0)
        if s.notch(24.4, 0.5):
            return None
        if s.notch(20.6, 0.5) or s.collar(1.6) or s.z > 22 and abs(s.x) > wide:
            return inner
        if s.notch(18.8, 0.56) or s.z < 14.2:
            return hue(color, -1)
        return hue(color, -1 if s.front and 1.4 < abs(s.x) < 2.4 and s.z % 2 < 1 else 0)
    return paint


def cardigan(color, inner=WHITE, button=WHITE):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.84 else 0)
        if s.notch(24.6, 0.5):
            return None
        if s.notch(19, 0.42) or s.collar(1.1):
            return inner
        if s.notch(17.4, 0.56) or s.front and abs(s.x) < 1.2:
            return button if s.x > 0 and s.z < 18 and s.z % 2.4 < 1 else hue(color, -1)
        if s.front and 2 < abs(s.x) < 4.2 and s.band(15.4, 16.4):
            return hue(color, -1)
        return hue(color, -1 if s.z < 13.8 else 0)
    return paint


def buttoned(color, button=WHITE, low=12.8):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.84 else 0)
        if s.notch(23.2, 0.55) or skin(s):
            return None
        if s.notch(21.8, 0.7) or s.collar(1.8):
            return hue(color, -1)
        if s.line():
            return button if s.z % 2.2 < 1 else hue(color, -1)
        return hue(color, -1 if s.z < low + 1.4 and s.px % 2 else 0)
    return paint


def puffer(color, cuff=None, step=3.3):
    def paint(s):
        if s.arm and s.along > 0.88:
            return cuff or hue(color, -1)
        if s.part == "roll":
            return hue(color, 0 if s.z > 27 else -1)
        if s.line() and not s.arm:
            return hue(color, -2)
        return hue(color, -1 if (s.z + 0.5) % step < 1 else 0)
    return paint


def fleece(color, trim):
    def paint(s):
        curl = -1 if (s.px * 2 + int(s.z * 1.1) * 3) % 5 < 2 else 0
        if s.arm:
            return trim if s.along > 0.86 else hue(color, curl)
        if s.part == "roll":
            return color
        if s.line():
            return hue(trim, -1)
        if s.z < 14.2 or s.front and 1.6 < s.x < 4.2 and s.band(19.2, 22):
            return trim
        return hue(color, curl)
    return paint


def windbreaker(upper, lower, line=WHITE):
    def paint(s):
        if s.part == "hood":
            return hue(upper, -1 if s.y > 1 and abs(s.x) < 2.4 else 0)
        if s.arm:
            return upper if s.along < 0.34 else line if s.along < 0.42 else lower if s.along < 0.86 else upper
        if s.line():
            return ZIP
        slope = s.z - abs(s.x) * 0.5
        return upper if slope > 20.4 or s.z < 14 else line if slope > 19.2 else lower
    return paint


def varsity(color, sleeve=CREAM, letter=GOLD):
    def paint(s):
        if s.arm:
            return hue(color, 1) if s.along > 0.84 else sleeve
        if s.part == "roll":
            return sleeve if s.z > 27.2 else color
        if s.z < 15.2:
            return sleeve if s.band(13.6, 14.6) else color
        if s.line():
            return WHITE if s.z % 2.6 < 1 else hue(color, -1)
        if s.front and -4.1 < s.x < -1 and s.band(18.8, 22.4):
            return color if s.x < -2 and s.band(20, 21.2) else hue(letter, 1)
        return color
    return paint


def bomber(color, inner=WHITE, lining=ORANGE):
    def paint(s):
        if s.notch(24, 0.5):
            return inner
        if s.notch(22.2, 0.6):
            return lining
        if s.line():
            return ZIP
        if s.front and s.band(15.6, 18.4) and abs(abs(s.x) - 1.6 - (s.z - 15.6) * 0.5) < 0.5:
            return hue(color, -1)
        return ribbed(s, color) or color
    return paint


def trucker(color, inner=WHITE, low=14.4):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.84 else 0)
        if s.notch(24.8, 0.6):
            return None
        if s.notch(21.4, 0.4) or s.collar(0.7):
            return inner
        if s.collar(2) or s.notch(20.4, 0.62):
            return hue(color, 1)
        if s.line():
            return GOLD if s.z % 2.6 < 1 else hue(color, -1)
        if s.front and (1.6 < abs(s.x) < 4 and s.band(20.6, 21.6) or 2 < abs(s.x) < 2.9 and s.z < 20):
            return hue(color, -1)
        return hue(color, -1 if s.z < low + 1.2 else 0)
    return paint


def coat(color, inner=WHITE, button=("bark", 0)):
    def paint(s):
        if s.arm:
            return hue(color, -1 if 0.8 < s.along < 0.87 else 0)
        if s.notch(24.8, 0.5) and inner[0] != "coal":
            return None
        if s.notch(20.4, 0.42) or s.collar(0.7):
            return inner
        if s.notch(18.2, 0.68) or s.collar(2):
            return hue(color, 1)
        if s.line() or not s.front and abs(s.x) < 0.55 and s.z < 14.6:
            return hue(color, -2)
        if s.front and 1.2 < s.x < 2.3 and (s.band(16, 17) or s.band(12.8, 13.8)):
            return button
        if s.front and 2.6 < abs(s.x) < 4.6 and s.band(14.4, 15.4):
            return hue(color, -1)
        return color
    return paint


def trench(color, inner=WHITE):
    def paint(s):
        if s.arm:
            return hue(color, -2 if 0.78 < s.along < 0.85 else 0)
        if s.notch(21.4, 0.4) or s.collar(0.6):
            return None if s.notch(24.8, 0.5) else inner
        if s.notch(19.4, 0.7) or s.collar(2):
            return hue(color, 1)
        if s.band(16.8, 18.3):
            return GOLD if s.front and abs(s.x) < 1.1 else hue(color, -1)
        if not s.front and s.band(20.4, 21.5):
            return hue(color, -1)
        if s.front and 1.5 < abs(s.x) < 2.6 and s.z % 3 < 1 and s.z > 12:
            return "bark", 0
        return hue(color, -2 if s.line() else 0)
    return paint


def jacket(color, inner=WHITE, button=None):
    def paint(s):
        if s.arm:
            return hue(color, -1 if 0.84 < s.along < 0.89 else 0)
        if s.notch(24.6, 0.5):
            return None
        found = lapel(s, color, 17.8, inner=inner)
        if found:
            return found
        if s.line():
            return button or hue(color, -2) if s.band(16, 17) else hue(color, -1)
        return hue(color, -1 if s.front and 2 < abs(s.x) < 4.4 and s.band(14.8, 15.8) else 0)
    return paint


def rider(color=BLACK, inner=WHITE):
    def paint(s):
        if s.arm:
            return ZIP if 0.7 < s.along < 0.92 and abs(s.fore) < 0.8 else color
        if s.notch(20.6, 0.36) or s.collar(0.6):
            return inner
        if s.notch(18.6, 0.66) or s.collar(1.8):
            return ZIP if s.front and 2.2 < abs(s.x) < 3.2 and s.band(22, 23.1) else hue(color, 2)
        if s.front and abs(s.x - 0.5 - (s.z - 14) * 0.3) < 0.6:
            return ZIP
        if s.front and -4.4 < s.x < -1.6 and abs(s.z - 18 - (s.x + 3) * 0.5) < 0.6:
            return ZIP
        return hue(color, -1 if s.z < 14.2 else 0)
    return paint


def football(color, line, trim=WHITE):
    def paint(s):
        if s.arm:
            return trim if s.along > 0.42 else line if s.px % 4 < 2 else color
        if s.notch(24.2, 0.5) or skin(s, 0.6, 0.6):
            return None
        if s.notch(22.8, 0.7) or s.collar(1.7):
            return trim
        if badge(s, 20.6, 22):
            return GOLD
        if not s.front and s.band(17, 22.6) and 0.8 < abs(s.x) < 2.2:
            return trim
        return line if (s.turn * 4.4 + 41) % 2 < 1 else color
    return paint


def tracktop(color, line=WHITE):
    def paint(s):
        if s.arm:
            return line if abs(s.fore) < 0.8 else hue(color, -1 if s.along > 0.86 else 0)
        if s.part == "roll":
            return line if s.z > 27.2 else color
        if s.line():
            return ZIP
        if badge(s):
            return line
        return hue(color, -1 if s.z < 14 else 0)
    return paint


def tweed(color, fleck, trim, low=14.4):
    def paint(s):
        if not s.arm:
            if s.collar(0.6):
                return WHITE
            if s.line():
                return hue(GOLD, 1) if s.z % 2.8 < 1 else hue(trim, -1)
            if s.collar(1.6) or s.z < low + 1 or s.front and (abs(s.x) < 1.2 or 2 < abs(s.x) < 4.2 and s.band(17.6, 18.7)):
                return trim
        elif s.along > 0.86:
            return trim
        return fleck if (s.px * 3 + int(s.z) * 5) % 7 == 0 else hue(color, -1 if (s.px * 3 + int(s.z) * 5) % 7 == 3 else 0)
    return paint


def blouse(color):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.38 else 0)
        if s.notch(23.6, 0.6) or skin(s):
            return None
        if s.notch(22.4, 0.8) or s.collar(1.8):
            return hue(color, 1)
        if s.line():
            return hue(color, -2 if s.z % 2.2 < 1 else -1)
        return hue(color, -1 if s.band(17, 17.9) else 0)
    return paint


def fur(s):
    return "white", -1 if (s.px + int(s.z) * 2) % 4 == 0 else 0


def santa(hem, waist):
    def paint(s):
        if s.part == "roll" or s.arm and s.along > 0.8:
            return fur(s)
        if s.arm:
            return WINE
        if s.z < hem + 1.9 or s.collar(2.3):
            return fur(s)
        if s.band(waist, waist + 2.4):
            return hue(GOLD, 1) if s.front and abs(s.x) < 1.6 and not (abs(s.x) < 0.6 and s.band(waist + 0.7, waist + 1.7)) else BLACK
        return fur(s) if s.front and abs(s.x) < 1.2 else hue(WINE, -1 if s.line() else 0)
    return paint


def santapants(s):
    return belt(s, "coal") or (fur(s) if s.leg and s.along > 0.76 else hue(WINE, -1 if fly(s) or outer(s, 0.5) else 0))


def santaskirt(low):
    def paint(s):
        if s.z > 16.9:
            return BLACK
        return fur(s) if s.z < low + 1.9 else hue(WINE, -1 if fold(s, 3.2, 0.5) else 0)
    return paint


def belt(s, name, low=16.9, buckle=GOLD):
    if s.leg or s.z < low:
        return None
    return hue(buckle, 1) if s.front and abs(s.x) < 1.1 else (name, 0)


def band(s, color, cord=WHITE):
    if s.leg or s.z < 17.2:
        return None
    return cord if s.front and abs(s.x) < 1.1 else hue(color, -1)


def fly(s):
    return not s.leg and s.line() and s.z > 12.6


def outer(s, wide):
    return s.leg and s.out > 0 and abs(s.fore) < wide


def crease(s):
    return s.leg and s.fore > 0 and abs(s.out) < 0.55


def fold(s, count, share, start=0.0):
    return (s.turn * count + start + 40) % 2 < share


def denim(color, hem=None, ripped=False, last=0.84):
    def paint(s):
        if s.leg and hem and s.along > last:
            return hem
        if ripped and s.leg and s.fore > 0 and abs(s.out) < 1.5:
            low, high = (0.34, 0.52) if s.side > 0 else (0.5, 0.64)
            if low < s.along < high:
                return None if low + 0.05 < s.along < high - 0.05 else WHITE
        if s.leg and s.fore > 0 and abs(s.out) < 1.2 and 0.1 < s.along < 0.6:
            return hue(color, 1)
        return belt(s, "leather") or hue(color, -1 if fly(s) or outer(s, 0.5) else 0)
    return paint


def slacks(color):
    return lambda s: belt(s, "bark") or hue(color, 1 if crease(s) else -1 if fly(s) else 0)


def cargo(color):
    def paint(s):
        if outer(s, 1.8) and 0.28 < s.along < 0.56:
            return hue(color, -2 if s.along < 0.35 else 1)
        if s.leg and 0.62 < s.along < 0.69:
            return hue(color, -1)
        return belt(s, "coal") or hue(color, -1 if fly(s) else 0)
    return paint


def logo(s):
    return s.leg and s.side > 0 and s.fore > 0 and abs(s.out) < 1.2 and 0.3 < s.along < 0.38


def jogger(color, cord=WHITE, mark=WHITE):
    return lambda s: band(s, color, cord) or (mark if logo(s) else hue(color, -1 if s.leg and s.along > 0.82 else 0))


def track(color, line=WHITE):
    return lambda s: band(s, color, line) or (line if outer(s, 0.9) else hue(color, -1 if s.leg and s.along > 0.88 else 0))


def parachute(color):
    def paint(s):
        if s.leg and (0.44 < s.along < 0.5 and s.fore > -0.5 or s.along > 0.9):
            return hue(color, -1)
        if outer(s, 0.6) and s.along > 0.78:
            return WHITE
        if s.leg and s.fore > 0 and 0.5 < s.along < 0.62 and abs(s.out) < 0.6:
            return hue(color, 1)
        return band(s, color) or hue(color, -1 if outer(s, 0.5) else 0)
    return paint


def chino(color):
    return lambda s: belt(s, "leather") or hue(color, -1 if fly(s) or outer(s, 0.5) or s.leg and s.along > 0.88 else 0)


def corduroy(color):
    return lambda s: belt(s, "bark") or hue(color, -1 if s.leg and int(math.atan2(s.out, s.fore) * 2.1 + 20) % 2 or fly(s) else 0)


def camo():
    def paint(s):
        u, v, w = (s.out, s.fore, s.along * 13) if s.leg else (s.x, s.y, s.z)
        blot = math.sin(u * 1.5 + w * 0.8 + s.side) + math.sin(v * 1.3 - w * 1.2 + 1)
        return belt(s, "coal") or (("tan", 0) if blot > 0.75 else ("bark", 0) if blot < -0.75 else KHAKI)
    return paint


def shorts(color, line=None, last=0.9):
    return lambda s: band(s, color) or (line if line and outer(s, 0.9) else hue(color, -1 if s.leg and s.along > last else 0))


def leggings(color):
    return lambda s: hue(color, -1 if outer(s, 0.5) or s.z > 16.9 and not s.leg else 0)


def pleats(color, line=None, hem=7.6):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        if line and s.part == "skirt" and hem + 1 <= s.z < hem + 1.9:
            return line
        return hue(color, -1 if fold(s, 4.4, 0.7) else 1 if fold(s, 4.4, 0.7, -0.7) else 0)
    return paint


def plaid(color, line, step=1):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        lines = fold(s, 3.6, 0.5) + (s.band(8.4, 9.4) or s.band(11.4, 12.4) or s.band(14.4, 15.4))
        return line if lines > 1 else hue(color, step * lines)
    return paint


def skirt(color, low, slit=False):
    def paint(s):
        if s.z > 16.9:
            return "leather", 0
        if s.front and abs(s.x) < 0.6:
            if slit and s.z < 9:
                return hue(color, -2)
            return hue(GOLD, 1) if s.band(15, 16) else hue(color, -1)
        if s.z < low + 1:
            return hue(color, 1)
        return hue(color, -1 if s.front and 2.2 < abs(s.x) < 4.4 and s.band(14, 14.9) else 0)
    return paint


def cargoskirt(color):
    def paint(s):
        if s.z > 16.9:
            return "coal", 0
        if abs(abs(s.turn) - 1.2) < 0.45 and s.band(9.6, 13.4):
            return hue(color, -2 if s.z > 12.4 else 1)
        return hue(color, -1 if s.line() else 0)
    return paint


def satin(color):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        return hue(color, 1 if fold(s, 1.6, 0.4, 0.3) else -1 if fold(s, 1.6, 0.4, -0.5) and s.z < 13 else 0)
    return paint


def office(color):
    return lambda s: hue(color, -1 if s.z > 16.9 or not s.front and abs(s.x) < 0.6 and s.z < 10.4 else 1)
