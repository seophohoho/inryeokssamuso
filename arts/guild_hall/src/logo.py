INK = "B0"
TONES = {"face": ("L3", "L3", "C2", "C1"), "blue": ("C2", "A3", "A2", "A1")}


def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)}


def ring(x, y, w, h, side, bar):
    body = rect(x, y, w, h) - rect(x + side, y + bar, w - side * 2, h - bar * 2)
    for cx, sx in ((x, 1), (x + w - 1, -1)):
        for cy, sy in ((y, 1), (y + h - 1, -1)):
            body -= {(cx, cy), (cx + sx, cy), (cx, cy + sy)}
    return body | {(a, b) for a in (x + side, x + w - side - 1) for b in (y + bar, y + h - bar - 1)}


def leg(x, y, steps, thick, side):
    return {p for k, off in enumerate(steps) for p in rect(x + side * off, y + k, thick, 1)}


def legs(spots, y, steps, thick):
    return set().union(*(leg(x, y, steps, thick, side) for x in spots for side in (-1, 1)))


LARGE = (
    (ring(0, 0, 16, 14, 5, 4) | rect(20, 0, 5, 17) | rect(3, 17, 5, 11) | rect(3, 24, 22, 4), "face"),
    (rect(0, 0, 14, 3) | rect(9, 3, 5, 3) | rect(0, 6, 14, 3) | rect(0, 9, 5, 3) | rect(0, 12, 14, 4) | rect(21, 0, 5, 17)
     | rect(16, 3, 5, 3) | rect(16, 9, 5, 3) | rect(0, 19, 26, 4) | rect(21, 23, 5, 5), "face"),
    (legs((6, 18), 2, [0] * 10 + [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 6, 6], 4) | rect(30, 0, 5, 28) | rect(35, 11, 4, 5), "blue"),
    ((rect(4, 0, 18, 13) - rect(9, 4, 8, 5)) | rect(0, 16, 26, 4) | rect(10, 20, 6, 8), "face"),
    (legs((10,), 0, [0] * 6 + [1, 2, 3, 4, 5, 6, 7, 8], 6) | rect(10, 14, 6, 10) | rect(0, 24, 26, 4), "face"),
)
SMALL = (
    ((rect(0, 0, 8, 7) - rect(2, 2, 4, 3) - {(0, 0), (7, 0), (0, 6), (7, 6)}) | rect(10, 0, 2, 8) | rect(2, 9, 2, 5) | rect(2, 12, 10, 2), "face"),
    (rect(0, 0, 7, 2) | rect(5, 2, 2, 1) | rect(0, 3, 7, 2) | rect(0, 5, 2, 1) | rect(0, 6, 7, 2) | rect(11, 0, 2, 9) | rect(8, 1, 3, 2)
     | rect(8, 5, 3, 2) | rect(0, 10, 13, 2) | rect(11, 12, 2, 2), "face"),
    (legs((3, 9), 1, [0] * 5 + [1, 1, 2, 2, 3, 3, 3, 3], 2) | rect(15, 0, 2, 14) | rect(17, 5, 2, 3), "blue"),
    ((rect(2, 0, 9, 7) - rect(4, 2, 5, 3)) | rect(0, 8, 13, 2) | rect(5, 10, 3, 4), "face"),
    (legs((5,), 0, [0, 0, 0, 1, 2, 3, 4], 3) | rect(5, 7, 3, 5) | rect(0, 12, 13, 2), "face"),
)


def doubled(body):
    out = set()
    for x, y in {(x + i, y + j) for x, y in body for i in (-1, 0, 1) for j in (-1, 0, 1)}:
        mid, up, down, left, right = ((x + i, y + j) in body for i, j in ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)))
        quad = (left if left == up and left != down and up != right else mid, right if up == right and up != left and right != down else mid,
                left if left == down and left != up and down != right else mid, right if down == right and down != left and right != up else mid)
        out |= {(x * 2 + k % 2, y * 2 + k // 2) for k, on in enumerate(quad) if on}
    return out


def grow(body, n):
    return {(x + i, y + j) for x, y in body for i in range(-n, n + 1) for j in range(-n, n + 1) if abs(i) + abs(j) <= n + (n > 1)}


def filled(shape):
    xs, ys = [x for x, _ in shape], [y for _, y in shape]
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    outside, todo = {(x0, y0)}, [(x0, y0)]
    while todo:
        x, y = todo.pop()
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and p not in shape and p not in outside:
                outside.add(p)
                todo.append(p)
    return rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1) - outside


def paint(glyphs, gap, drop, edge, near, notch):
    pen, spots = 0, []
    for body, tone in glyphs:
        left = min(x for x, _ in body)
        spots.append(({(x - left + pen, y) for x, y in body}, TONES[tone]))
        pen += max(x for x, _ in body) - left + 1 + gap
    solid = {}
    for body, tones in spots:
        for x, y in body:
            if any((x, y + k) in body for k in range(1, near + 1)):
                continue
            for k in range(1, drop + 1):
                if not all(any((x + side * d, y + k) in body for d in range(1, notch + 1)) for side in (-1, 1)):
                    solid[x, y + k] = tones[3]
    for body, (light, base, low, _) in spots:
        tall = max(y for _, y in body) + 1
        for x, y in body:
            solid[x, y] = light if (x, y - 1) not in body else (base if y < tall * 0.58 else low)
    whole = filled(grow(set(solid), edge))
    x0, y0 = min(x for x, _ in whole), min(y for _, y in whole)
    return {(x - x0, y - y0): solid.get((x, y), INK) for x, y in whole}


def size(art):
    return max(x for x, _ in art) + 1, max(y for _, y in art) + 1


SIGN = paint([(doubled(body), tone) for body, tone in LARGE], 8, 6, 3, 14, 18)
MAT = paint([({(x, y * 2 + k) for x, y in body for k in (0, 1)}, tone) for body, tone in LARGE], 4, 5, 2, 14, 9)
PLATE = paint(SMALL, 2, 1, 1, 3, 3)
