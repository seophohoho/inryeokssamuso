import math

from street import print_height


def printed(paint, pattern, *grounds):
    def wrapped(s):
        found = paint(s)
        return pattern(s) if found in grounds else found
    return wrapped


def cloth(s):
    if s.leg:
        return math.atan2(s.out, s.fore) * 2 + s.side * 3, s.along * 13
    if s.arm:
        return s.fore + math.copysign(7, s.x), s.z
    return s.turn * 4.4, print_height(s)


def bars(first, second, step=2.7, share=1.0, start=0.4):
    def pattern(s):
        return second if ((s.along * 13 if s.leg else s.z) + start) % step < share else first
    return pattern


def pins(color, line, every=3):
    return lambda s: line if s.px % every == 0 else color


def gingham(light, mid, dark, size=4):
    def pattern(s):
        u, v = cloth(s)
        return (light, mid, dark)[(u % size < size / 2) + (v % size < size / 2)]
    return pattern


def checker(first, second, size=3):
    def pattern(s):
        u, v = cloth(s)
        return second if (u // size + v // size) % 2 else first
    return pattern


def polka(ground, dot, gap=4):
    def pattern(s):
        u, v = cloth(s)
        return dot if v % (gap / 2) < 1 and (u + v // (gap / 2) % 2 * gap / 2) % gap < 1.2 else ground
    return pattern


def camo(first, second, third):
    def pattern(s):
        u, v, w = (s.out, s.fore, s.along * 13) if s.leg else (s.x, s.y, s.z)
        blot = math.sin(u * 1.5 + w * 0.8 + s.side) + math.sin(v * 1.3 - w * 1.2 + 1)
        return second if blot > 0.75 else third if blot < -0.75 else first
    return pattern


def leopard(ground, spot, ring):
    def pattern(s):
        u, v = cloth(s)
        blot = math.sin(u * 1.7 + v * 0.9) + math.sin(v * 1.6 - u * 0.7 + 2)
        return spot if blot > 1.45 else ring if blot > 0.9 else ground
    return pattern


def argyle(ground, diamond, line, size=6):
    def pattern(s):
        u, v = cloth(s)
        if (u + v) % size < 0.9 or (u - v) % size < 0.9:
            return line
        return diamond if ((u + v + size / 2) // size + (u - v + size / 2) // size) % 2 else ground
    return pattern


def dip(upper, lower, at, knee=0.5, elbow=0.63):
    def pattern(s):
        edge = (knee - s.along) * 13 if s.leg else (elbow - s.along) * 10.5 if s.arm else s.z - at
        if abs(edge) < 0.9:
            return upper if s.px % 2 else lower
        return upper if edge > 0 else lower
    return pattern


def halves(left, right):
    return lambda s: left if (s.side or s.x) > 0 else right


def speckle(ground, first, second):
    def pattern(s):
        mark = (s.px * 3 + int(s.along * 20 if s.leg else s.z) * 5) % 13
        return first if mark == 0 else second if mark == 6 else ground
    return pattern


def zigzag(ground, line, low=18.4, second=None, wide=4):
    def pattern(s):
        if s.leg:
            return ground
        rise = s.z - low - abs(cloth(s)[0] % wide - wide / 2)
        if 0 <= rise < 1:
            return line
        return second if second and 1.8 <= rise < 2.8 else ground
    return pattern


def ribbons(colors, low, step=1.0):
    def art(s):
        if s.part != "body" or not low <= s.z < low + step * len(colors):
            return None
        return colors[int((s.z - low) / step)]
    return art


HEART = (".##.##.", "#######", "#######", ".#####.", "..###..", "...#...")
STAR = ("...#...", "..###..", "#######", ".#####.", "..###..", ".##.##.", ".#...#.")


def emblem(color, rows, top=23.2, cell=0.85):
    def art(s):
        if s.part != "body" or not s.front:
            return None
        row, column = int((top - s.z) / cell), math.floor(s.x / cell + len(rows[0]) / 2)
        if s.z > top or row >= len(rows) or not 0 <= column < len(rows[0]):
            return None
        return color if rows[row][column] == "#" else None
    return art


def modest(paint, fill):
    def wrapped(s):
        found = paint(s)
        return fill if found is None and s.part == "body" and s.front and not s.collar(1.1) else found
    return wrapped
