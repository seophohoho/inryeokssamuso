from iso import h2, texel

STRIP, RUN = 4, 4
BOARDS = ("W2", "W3", "W2", "T1")
GRAIN = {"W2": ("W1", "W3"), "W3": ("W2", "W4"), "T1": ("W1", "T2")}
CHIPS = ((0.07, "S4"), (0.115, "E1"), (0.15, "S2"), (0.158, "E2"), (0.166, "S1"))


def plank(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        i, j = iu // STRIP, iv // STRIP
        turn, lane = (i + j) % (2 * RUN), (i + j) // (2 * RUN)
        flat = turn < RUN
        along, across, row = (iu, iv % STRIP, j) if flat else (iv, iu % STRIP, i)
        if across == 0 or turn == (0 if flat else RUN) and along % STRIP == 0:
            return "W1"
        tone = BOARDS[int(h2(row % 8 * 3 + flat, lane % 4, seed) * len(BOARDS))]
        low, high = GRAIN[tone]
        k = h2(along // 5 + row, across + lane * 7, seed + 3)
        if k < 0.14:
            return low
        return high if k > 0.95 else tone

    return fn


def terrazzo(seed):
    def fn(x, y):
        iu, iv = texel(x, y)
        if iu == 0 or iv == 0:
            return "S2"
        k = h2((x + y % 2) // 2, y, seed)
        for edge, tone in CHIPS:
            if k < edge:
                return tone
        return "S3"

    return fn


def catalog():
    tiles = [("cafe_terrazzo_" + n, terrazzo(s)) for n, s in zip("ab", (83, 97))]
    tiles += [("cafe_plank_" + n, plank(s)) for n, s in zip("ab", (5, 19))]
    return [{"name": n, "fn": f, "connects": [], "group": None, "dc": 0, "dr": 0} for n, f in tiles]
