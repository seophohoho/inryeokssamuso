from iso import h2

LIT = ("P3", "O1", "P2")
DIM = ("O1", "W6", "T5")
DARK_LIT = ("W3", "W2", "W1")
DARK_DIM = ("W2", "W1", "W0")
CHERRY_LIT = ("R3", "K1", "R2")
CHERRY_DIM = ("R2", "R1", "R0")


def grained(bright, dull):
    def wood(lit, seed=1, vertical=False, seams=(), cross=()):
        base, low, deep = bright if lit else dull

        def fn(l, z):
            if l in seams or z in cross:
                return "!" + deep
            p, q = (z, l) if vertical else (l, z)
            q += sum(l > s for s in seams) * 41 + sum(z > c for c in cross) * 67
            run = int((p + h2(q, seed) * 40) // (9 + int(h2(q, seed, 2) * 12)))
            return "!" + (low if h2(q, run, seed) < 0.22 else base)

        return fn

    return wood


oak = grained(LIT, DIM)
walnut = grained(DARK_LIT, DARK_DIM)
cherry = grained(CHERRY_LIT, CHERRY_DIM)


def slats(lit, step=4):
    base, low, deep = LIT if lit else DIM
    return lambda l, z: "!" + (deep if l % step == 0 else (low if l % step == step - 1 else base))


def lit_face(p, front=True):
    return (p.facing == "c") != front
