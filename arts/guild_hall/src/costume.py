import math

from modern import (BLACK, CAMEL, CHARCOAL, GOLD, NAVY, ORANGE, RED, STONE, WHITE, ZIP,
                    band, belt, chest, crease, fly, fold, hue, lapel, outer, ribbed, skin, tie)
from street import BUTTER, daisy, print_height


def labcoat(inner, knot=None, bare=True):
    def paint(s):
        if s.arm:
            return hue(WHITE, -1 if s.along > 0.86 else 0)
        if bare and s.notch(24.6, 0.5):
            return None
        found = knot and s.z > 19.8 and tie(s, knot, 20)
        if found:
            return found
        if s.notch(19.6, 0.44) or s.collar(0.8):
            return inner
        if s.front and s.band(19.4, 24.4) and abs(abs(s.x) - 2.9) < 0.55:
            return ZIP if s.z < 20.4 and s.x < 0 else CHARCOAL
        if s.notch(17.8, 0.68) or s.collar(1.9):
            return hue(WHITE, -1)
        if s.line():
            return hue(WHITE, -2)
        if s.front and 2.4 < abs(s.x) < 4.6 and s.band(13.4, 14.4):
            return hue(WHITE, -1)
        return WHITE
    return paint


def scrubs(color, inner=None):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.44 else 0)
        if s.notch(22.4, 0.62):
            return None if inner is None or skin(s) else inner
        if s.notch(21.2, 0.62) or s.collar(1.9):
            return hue(color, -1)
        if s.front and 1.6 < s.x < 4 and s.band(19.4, 21.4):
            return WHITE if s.z > 20.2 else NAVY
        if s.front and 1.8 < abs(s.x) < 4.4 and s.band(14, 15):
            return hue(color, -1)
        return color
    return paint


def chef(color, stud, scarf=RED):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.8 else 0)
        if s.collar(2.1) or s.notch(22.8, 0.55):
            return hue(scarf, -1 if s.notch(24.4, 0.5) else 0)
        if s.front and 1 < abs(s.x) < 2.1 and s.band(14.4, 22.2) and (s.z - 14.4) % 2.6 < 1.1:
            return stud
        if s.front and 3.1 < s.x < 3.8 and s.z < 22.8:
            return hue(color, -1)
        return color
    return paint


def apron(shirt, color, mark=WHITE, bare=True):
    def paint(s):
        if s.arm:
            return hue(shirt, -1 if s.along > 0.86 else 0)
        if s.front and s.z < 22.4 and abs(s.x) < (2.9 if s.z > 18.6 else 5.2):
            if abs(s.x) < 2 and s.band(13.6, 16.2):
                return hue(color, 1 if s.z < 15.4 else -1)
            return mark if 0.5 < s.x < 2 and s.band(20, 21.1) else color
        if s.z < 12.8:
            return None
        if s.band(17.6, 18.6) or s.front and s.z >= 22.4 and abs(abs(s.x) - 2.3) < 0.6:
            return hue(color, -1)
        if bare and s.notch(24.4, 0.5):
            return None
        return hue(shirt, 1 if s.notch(22.8, 0.75) or s.collar(1.7) else 0)
    return paint


def pilot(color, inner=WHITE, knot=BLACK):
    def paint(s):
        if s.arm:
            return hue(GOLD, 1) if s.along in (0.75, 0.85) else color
        found = s.z > 19.6 and tie(s, knot, 19.8) or lapel(s, color, 17.8, inner=inner)
        if found:
            return found
        if s.z > 25 and abs(s.x) > 3.4:
            return hue(GOLD, 1) if abs(s.y) < 1 else color
        if s.front and 1 < abs(s.x) < 2.1 and s.band(13.6, 17.6) and (s.z - 13.6) % 2.4 < 1.1:
            return hue(GOLD, 1)
        if s.front and -4 < s.x < -1.8 and s.band(20.4, 21.4):
            return hue(GOLD, 1)
        return color
    return paint


def attendant(color, scarf):
    def paint(s):
        if s.arm:
            return hue(color, 1 if s.along > 0.84 else 0)
        if s.collar(2) or s.front and s.band(21.6, 24.8) and abs(s.x - 1.1) < (s.z - 20.6) * 0.42:
            return hue(scarf, -1 if s.band(23, 23.9) else 0)
        if s.notch(22.6, 0.55):
            return WHITE
        if s.line():
            return hue(GOLD, 1) if s.z < 21 and s.z % 2.6 < 1 else hue(color, -1)
        if s.front and -3.6 < s.x < -1.6 and s.band(20.4, 21.4):
            return hue(GOLD, 1)
        return hue(color, -1 if s.z < 14.6 else 0)
    return paint


def dobok(color, sash, trim=None, inner=False):
    edge = trim or hue(color, -1)

    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.7 else 0)
        if s.band(16.6, 18):
            return hue(sash, 1 if s.front and abs(s.x) < 1.1 else 0)
        if s.front and 0.3 < abs(s.x) < 1.5 and s.band(14.2, 16.6):
            return sash
        gap = (s.z - 18.6) * 0.46
        if s.front and abs(s.x) < gap + 0.2:
            if abs(s.x) > gap - 0.9:
                return edge
            return None if (skin(s) if inner else s.z > 22.6) else WHITE
        if s.collar(1.9):
            return edge
        return hue(color, -1 if s.z < 13.6 else 0)
    return paint


def tank(color, trim, mark=WHITE):
    def paint(s):
        hole = 4.7 - (s.z - 23.2) * 0.3
        if skin(s, 1.1, 1.7) or s.z > 23.2 and abs(s.x) > hole:
            return None
        if s.collar(2.4) or s.z > 22.4 and abs(s.x) > hole - 0.9 or s.z < 13.2:
            return trim
        if abs(s.y) < 1 and s.z < 22:
            return trim
        if chest(s, 2.3, 16.6, 20.6) and abs(abs(s.x) - 1.2) < 0.6:
            return mark
        if not s.front and abs(s.x) < 2.2 and s.band(21.4, 22.6):
            return mark
        return color
    return paint


def cheer(color, trim, mark=WHITE):
    def paint(s):
        hole = 4 - (s.z - 23.4) * 0.3
        if skin(s, 1.0, 1.0) or s.z > 23.4 and abs(s.x) > hole:
            return None
        if s.notch(22.6, 0.6) and not s.notch(23.8, 0.6) or s.collar(2.2) or s.z > 22.8 and abs(s.x) > hole - 0.8:
            return trim
        if s.z < 17.8:
            return trim
        slope = s.z - abs(s.x) * 0.45
        if s.front and 18.4 < slope < 20.2:
            return mark if slope < 19.3 else trim
        return color
    return paint


def rashguard(color, sleeve, mark=WHITE):
    def paint(s):
        if s.arm:
            return hue(sleeve, -1 if s.along > 0.84 else 0)
        if skin(s, 0.3, 0.5):
            return None
        if s.collar(1.9) or s.z > 21 and abs(s.x) > 2.8 + (26.4 - s.z) * 0.42:
            return sleeve
        if abs(s.y) < 1.2 and s.z < 21:
            return sleeve
        if s.front and abs(s.x) < 3.4 and abs(s.z - 19.4 - s.x * 0.32) < 0.6:
            return mark
        return color
    return paint


def hanbok(color, vest, ribbon):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.86 else 0)
        gap = (s.z - 19.6) * 0.5
        if s.front and abs(s.x) < gap:
            return WHITE if abs(s.x) > gap - 1 else None if s.z > 23.4 else color
        if s.collar(1.7):
            return WHITE
        if s.front and 0.2 < s.x < 2.8 and s.band(14.6, 19.6):
            if s.z > 18.4 or abs(s.x - 1.5) > 0.45:
                return hue(ribbon, -1 if s.z > 18.4 and 1.1 < s.x < 1.9 else 0)
        return hue(vest, -1 if s.z < 13.6 or s.line() else 0)
    return paint


def jeogori(color, trim, ribbon):
    def paint(s):
        if s.part == "tie":
            return hue(ribbon, -1 if s.z > 19 else 0)
        if s.arm:
            return trim if s.along > 0.8 else color
        gap = (s.z - 22.2) * 0.55
        if s.front and abs(s.x) < gap:
            return WHITE if abs(s.x) > gap - 0.9 or not skin(s) else None
        if s.collar(1.6):
            return WHITE
        if s.front and 0.2 < s.x < 2.4 and s.z < 21:
            return ribbon
        return hue(color, -1 if s.z < 19.4 else 0)
    return paint


def tuxedo(color, satin, bow=BLACK):
    def paint(s):
        if s.arm:
            return WHITE if s.along > 0.89 else color
        if s.front and abs(s.x) < 1.9 and abs(s.z - 25.5) < 0.3 + abs(s.x) * 0.45:
            return bow
        if s.notch(19.4, 0.42) or s.collar(0.7):
            return hue(WHITE, -2 if s.line() and s.z % 2.2 < 1 else 0)
        if s.notch(17.6, 0.68) or s.collar(1.9):
            return satin
        if s.front and -4.2 < s.x < -2.2 and s.band(20.6, 21.5):
            return WHITE
        if s.line():
            return satin if s.band(15.6, 16.6) else hue(color, -1)
        return color
    return paint


def gown(color, sash):
    def paint(s):
        hole = 4 - (s.z - 23.4) * 0.3
        if skin(s, 1.0, 1.0) or s.z > 23.4 and abs(s.x) > hole:
            return None
        if s.band(18.2, 19.4) or s.collar(2.2):
            return sash
        if s.z < 18.2:
            shine = (s.px * 5 + int(s.z * 0.8) * 7) % 19 == 0
            return hue(color, 1 if shine or s.z < 6.2 else -1 if fold(s, 2.4, 0.3) else 0)
        return hue(color, 1 if s.z > 22.4 else 0)
    return paint


def rudolph(color, trim, face=CAMEL):
    def paint(s):
        edge = ribbed(s, trim)
        if edge:
            return edge
        if s.arm:
            return WHITE if 0.25 <= s.along <= 0.3 else color
        if skin(s, 0.8, 0.8):
            return None
        if s.collar(1.8):
            return trim
        if s.front:
            if math.hypot(s.x, (s.z - 17) * 1.4) < 0.95:
                return hue(RED, 1)
            if math.hypot(s.x, s.z - 18.4) < 2.5:
                return BLACK if abs(abs(s.x) - 1.1) < 0.45 and s.band(19, 20) else face
            if s.band(20.2, 23) and abs(abs(s.x) - 1.3 - (s.z - 20.2) * 0.6) < 0.55:
                return hue(face, -1)
        if s.band(23.2, 24.4) or s.band(14.6, 15.6):
            return WHITE if s.px % 2 else color
        return color
    return paint


def raincoat(color, snap=WHITE, bare=True):
    def paint(s):
        if s.part == "hood":
            return hue(color, -1 if s.y > 1 and abs(s.x) < 2.4 else 0)
        if s.arm:
            return hue(color, -1 if s.along > 0.84 else 0)
        if bare and s.notch(24.8, 0.5):
            return None
        if s.line():
            return snap if s.z % 3 < 1 else hue(color, -1)
        if s.front and 2.2 < abs(s.x) < 4.6 and s.band(14.2, 15.2):
            return hue(color, -1)
        return hue(color, -1 if s.z < 10.4 else 0)
    return paint


def turtleneck(color):
    def paint(s):
        if s.part == "roll":
            return hue(color, -1 if s.px % 2 else 0)
        return ribbed(s, color) or hue(color, -1 if not s.arm and s.collar(2.2) else 0)
    return paint


def bowling(color, panel):
    def paint(s):
        if s.arm:
            return panel if s.along > 0.38 else color
        if s.notch(23.6, 0.6):
            return None
        if s.notch(22, 0.78) or s.collar(1.8):
            return panel
        if s.line():
            return hue(color, -2 if s.z % 2.8 < 1 else -1)
        if s.front and 1.9 < abs(s.x) < 3.7:
            return panel
        if not s.front and abs(s.x) < 3 and s.band(19.6, 22):
            return panel
        return color
    return paint


def floral(color, petal, sash):
    def paint(s):
        if s.arm:
            return hue(color, -1 if s.along > 0.38 else 0)
        if skin(s, 0.8, 0.8):
            return None
        if s.collar(2.1):
            return sash
        if s.band(18.4, 19.4):
            return sash
        return daisy(s.turn * 6.4 - 0.5, print_height(s) - 1.5, color, petal)
    return paint


def tiedye(first, second, third):
    def paint(s):
        if skin(s):
            return None
        if s.collar(1.9):
            return hue(first, -1)
        if s.arm:
            return (first, second, third)[int(s.along * 20) // 3 % 3]
        swirl = math.hypot(s.x, s.z - 19) * 0.75 + math.atan2(s.z - 19, s.x if s.front else -s.x) / math.pi * 1.5
        return (first, second, third)[int(swirl + 6) % 3]
    return paint


def scrubpants(color):
    def paint(s):
        if s.leg:
            return hue(color, -1 if s.along > 0.86 or outer(s, 1.5) and 0.12 < s.along < 0.3 else 0)
        return band(s, color) or color
    return paint


def chefpants(dark, light):
    def paint(s):
        row = int(s.along * 20) // 2 if s.leg else int(s.z / 1.4)
        return belt(s, "coal") or (light if (s.px // 2 + row) % 2 else dark)
    return paint


def apronpants(color, apron):
    def paint(s):
        if s.part == "skirt":
            if s.y < 1.4 or s.fore < 0:
                return None
            if abs(s.x) < 2.4 and s.band(11.6, 14.2):
                return hue(apron, -1 if s.z > 13.4 else 1)
            return apron
        if not s.leg and s.z >= 16.9:
            return hue(apron, -1)
        return hue(color, 1 if crease(s) else -1 if fly(s) else 0)
    return paint


def uniform(color, stripe):
    def paint(s):
        if outer(s, 0.7):
            return stripe
        return belt(s, "coal") or hue(color, 1 if crease(s) else -1 if fly(s) else 0)
    return paint


def dobokpants(color):
    def paint(s):
        if s.leg:
            return hue(color, -1 if s.along > 0.88 or outer(s, 0.5) else 0)
        return hue(color, -1 if s.z > 16.9 or fly(s) else 0)
    return paint


def mesh(color, trim, mark=WHITE):
    def paint(s):
        if s.leg and s.along >= 0.55:
            return mark if s.along == 0.55 else trim
        if outer(s, 0.4 + s.along * 2.6):
            return trim
        return band(s, color, mark) or color
    return paint


def runner(color, tights=BLACK):
    def paint(s):
        if s.leg and s.along > 0.42:
            return STONE if outer(s, 0.5) and s.along < 0.7 else tights
        if outer(s, 0.9) and s.along > 0.2:
            return hue(color, -1)
        return band(s, color) or color
    return paint


def board(color, petal, cord=WHITE):
    def paint(s):
        found = band(s, color, cord)
        if found:
            return found
        if s.leg:
            return hue(color, -1) if s.along >= 0.6 else daisy((s.out + s.side) * 1.5 + 1, s.along * 13, color, petal)
        return daisy(s.x + 1, s.z, color, petal)
    return paint


def hanbokpants(color, knot):
    def paint(s):
        if s.leg:
            if 0.8 <= s.along <= 0.85:
                return knot
            return hue(color, -1 if s.along > 0.85 or outer(s, 0.5) else 1 if crease(s) else 0)
        return hue(color, -1 if s.z > 16.9 else 0)
    return paint


def pajama(color, line, cord=WHITE):
    def paint(s):
        found = band(s, color, cord)
        if found:
            return found
        if s.leg:
            across, down = int(s.along * 20) % 3 == 1, int(math.atan2(s.out, s.fore) * 1.9 + 20) % 2 == 0
        else:
            across, down = s.z % 3 < 1, fold(s, 3, 0.5)
        return BLACK if across and down else line if across or down else color
    return paint


def snow(color, trim=BLACK):
    def paint(s):
        if s.leg:
            if s.along > 0.8:
                return trim
            if outer(s, 0.5):
                return ZIP
            return hue(color, -1 if s.fore > 0 and 0.36 < s.along < 0.6 or int(s.along * 20) % 5 == 4 else 0)
        return belt(s, "coal") or color
    return paint


def pinstripe(color, line):
    def paint(s):
        return belt(s, "coal") or (line if s.px % 3 == 0 else hue(color, -1 if fly(s) else 0))
    return paint


def twotone(left, right):
    def paint(s):
        half = left if (s.side or (1 if s.x > 0 else -1)) > 0 else right
        return belt(s, "leather") or hue(half, -1 if fly(s) or outer(s, 0.5) else 1 if crease(s) else 0)
    return paint


def patchwork(first, second, third):
    tones = (first, second, third)

    def paint(s):
        if s.leg:
            return tones[(int(s.along * 20) // 4 + (s.side > 0) + 2 * (s.fore > 0)) % 3]
        return belt(s, "leather") or tones[(s.x > 0) + (s.y > 0)]
    return paint


def flame(color, fire=ORANGE, core=BUTTER):
    def paint(s):
        if s.leg:
            lick = 0.6 + 0.1 * math.sin(math.atan2(s.out, s.fore) * 3 + s.side)
            if s.along > lick:
                return core if s.along > lick + 0.16 else fire
        return belt(s, "coal") or hue(color, -1 if fly(s) else 0)
    return paint


def uniformskirt(color, trim, low=6.8):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        if s.z < low + 1.4:
            return trim
        return hue(color, -2 if not s.front and abs(s.x) < 0.6 and s.z < 10.8 else 1 if s.line() else 0)
    return paint


def cheerskirt(color, trim, mark=WHITE, low=7.6):
    def paint(s):
        if s.z > 16.9 or s.z < low + 1:
            return trim
        if s.z < low + 1.9:
            return mark
        return trim if fold(s, 4.4, 0.5) else color
    return paint


def chima(color, hem=GOLD):
    def paint(s):
        if s.z > 19.2:
            return WHITE
        if s.z < 5.4:
            return hue(hem, 1 if s.px % 2 else 0)
        return hue(color, -1 if fold(s, 2.6, 0.4) else 1 if fold(s, 2.6, 0.3, 1) else 0)
    return paint


def tulle(color, shine=WHITE):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        if (s.z - 9.4) % 2.6 < 0.9:
            return hue(color, 1)
        return shine if (s.px * 5 + int(s.z) * 3) % 13 == 0 else hue(color, -1 if fold(s, 5, 0.5) else 0)
    return paint


def dots(color, dot):
    def paint(s):
        if s.z > 16.9:
            return hue(color, -1)
        u, v = s.turn * 6.4, print_height(s)
        return dot if math.hypot((u + v // 2.6 * 1.6) % 3.2 - 1.6, v % 2.6 - 1.3) < 0.75 else color
    return paint


def stripeskirt(color, line):
    def paint(s):
        if s.z > 16.9:
            return hue(line, -1)
        return line if print_height(s) % 3 < 1.3 else color
    return paint
