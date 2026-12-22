import cafe_shop
from items import box_item, round_item
from kit import Prop, books
from modern_props import BOARD, GRAND_TOP, slab_leg, steps, tea_table
from modern_study import DESK_TOP
from modern_wood import lit_face, oak

SIDE = 64
STAND = 46
TIERS = (6, 19, 32)
TIMBER = (("O1", "P2"), ("P3", "O1"))
LEAFLETS = (("R3", "B2", "G3"), ("N1", "O1", "B1"), ("B2", "R3", "N1"))


def leaflets(tones):
    def fn(l, z):
        k, x = divmod(l, 6)
        if x == 5 or k >= len(tones):
            return None
        if z >= 6:
            return "!" + tones[k]
        if z == 4 and 1 <= x < 4:
            return "!S1"
        return "!E1" if z == 2 and 1 <= x < 3 else "!L3"

    return fn


def brochure_stand(facing):
    p = Prop(1, 1, 88, facing)
    ahead, flank = lit_face(p), lit_face(p, False)
    p.box(5, 27, 9, 25, 0, 3, "!P3", *steps(p, *BOARD))
    p.box(6, 26, 9, 13, 3, STAND, "!P3", oak(ahead, 33, True), oak(flank, 34, True))
    for z0, tones in zip(TIERS, LEAFLETS):
        p.box(6, 26, 13, 17, z0, z0 + 2, "!P3", *steps(p, *TIMBER))
        p.front(15, 7, 25, z0 + 2, z0 + 12, leaflets(tones))
    p.box(5, 27, 8, 14, STAND, STAND + 2, "!P3", *steps(p, *TIMBER))
    return p.finish(ink="W3")


def lounge_table():
    p = Prop(2, 2, 104)
    for l in (5, SIDE - 9):
        slab_leg(p, l, 5, SIDE - 5, GRAND_TOP - 4)
    p.box(2, SIDE - 2, 2, SIDE - 2, GRAND_TOP - 4, GRAND_TOP, oak(True, 4, False, (), (12, 24, 36, 48)), *steps(p, ("P2", "T5"), ("P2", "T5"), ("O1", "P2"), ("O1", "P2")))
    return p.finish(ink="W3")


def low_tea_table():
    return tea_table(DESK_TOP)


def pale(lit, tall):
    glint, base, groove = ("P3", "O1", "T5") if lit else ("O1", "P2", "P1")
    return lambda l, z: "!" + (glint if z >= tall - 2 else (groove, glint, base, base)[l % 4])


def lounge_planter(facing):
    return cafe_shop.planter(facing, pale, oak, "P3", "W3")


def magazines(p, l, d):
    books(p, l, d, 0, [(12, 9, 1, "B1"), (11, 8, 1, "R2"), (11, 8, 1, "E1")])


def succulent(p, m):
    p.lathe(m, m, 0, 5, lambda q: 2.4 + q * 0.25, lambda nx, q, w: "E3" if nx < -0.2 else ("E2" if nx < 0.5 else "E1"), "W1")
    x, y = p.at(m, m, 5)
    for dx, dy, tone in ((-3, -1, "N1"), (3, -1, "V2"), (-2, -3, "N2"), (2, -3, "N1"), (0, -2, "N2"), (0, -5, "N2"), (-1, -4, "N1"), (1, -4, "V3")):
        p.c.put(x + dx, y + dy, tone, 70 - dy)
        p.c.put(x + dx, y + dy + 1, tone, 70 - dy)


CATALOG = [("brochure_stand_c", brochure_stand, "c", 1, 1, False), ("brochure_stand_r", brochure_stand, "r", 1, 1, False),
           ("lounge_table", lounge_table, None, 2, 2, False),
           ("lounge_planter_c", lounge_planter, "c", 1, 2, False), ("lounge_planter_r", lounge_planter, "r", 2, 1, False),
           ("low_tea_table", low_tea_table, None, 1, 1, False)]
ROUND = {"item_succulent": round_item(2.4, succulent)}
BOXED = {"item_magazines": box_item(12, 9, magazines)}
