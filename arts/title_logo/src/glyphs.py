def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)}


def ring(x, y, w, h, side, bar):
    body = rect(x, y, w, h) - rect(x + side, y + bar, w - side * 2, h - bar * 2)
    for cx, sx in ((x, 1), (x + w - 1, -1)):
        for cy, sy in ((y, 1), (y + h - 1, -1)):
            body -= {(cx, cy), (cx + sx, cy), (cx, cy + sy)}
    for cx, sx in ((x + side, 1), (x + w - side - 1, -1)):
        for cy, sy in ((y + bar, 1), (y + h - bar - 1, -1)):
            body.add((cx, cy))
    return body


def leg(x, y, steps, thick, side):
    return {p for k, off in enumerate(steps) for p in rect(x + side * off, y + k, thick, 1)}


def in_():
    return ring(0, 0, 16, 14, 5, 4) | rect(20, 0, 5, 17) | rect(3, 17, 5, 11) | rect(3, 24, 22, 4)


def ryeok():
    rieul = rect(0, 0, 14, 3) | rect(9, 3, 5, 3) | rect(0, 6, 14, 3) | rect(0, 9, 5, 3) | rect(0, 12, 14, 4)
    yeo = rect(21, 0, 5, 17) | rect(16, 3, 5, 3) | rect(16, 9, 5, 3)
    giyeok = rect(0, 19, 26, 4) | rect(21, 23, 5, 5)
    return rieul | yeo | giyeok


def ssa():
    steps = [0] * 10 + [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6, 6]
    pair = set().union(*(leg(x, 2, steps, 4, side) for x in (6, 18) for side in (-1, 1)))
    return pair | rect(30, 0, 5, 28) | rect(35, 11, 4, 5)


def mu():
    return rect(4, 0, 18, 13) - rect(9, 4, 8, 5) | rect(0, 16, 26, 4) | rect(10, 20, 6, 8)


def so():
    steps = [0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8]
    return leg(10, 0, steps, 6, -1) | leg(10, 0, steps, 6, 1) | rect(10, 14, 6, 10) | rect(0, 24, 26, 4)


TITLE = (("in", in_, "face"), ("ryeok", ryeok, "face"), ("ssa", ssa, "blue"), ("mu", mu, "face"), ("so", so, "face"))
