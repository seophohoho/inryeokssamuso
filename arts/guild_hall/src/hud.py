import math
from pathlib import Path

from PIL import Image

from palette import PALETTE, shift

OUT = Path(__file__).resolve().parent.parent / "out" / "hud"

TABS = {
    "tab_body": ({"h": "E2", "H": "E3", "s": "E1", "d": "T5"}, [
        "................",
        "......oooo......",
        ".....oHHhho.....",
        "....oHhhhhso....",
        "....oHhhhhso....",
        "....ohhhhsso....",
        ".....ohhsso.....",
        "...oooddddooo...",
        "..oHHhhhhhhsso..",
        "..oHohhhhhsoso..",
        "..ohohhhhhsoso..",
        "..ohohhhhssoso..",
        "..ohohhhhssoso..",
        "...oohhsohsso...",
        "....ohhsohsso...",
        "....oooooooo....",
    ]),
    "tab_hair": ({"a": "W5", "b": "W4", "c": "W3", "d": "W2", "h": "K3", "s": "K2", "e": "OUT"}, [
        "................",
        ".....oooooo.....",
        "...oobaaabbo....",
        "..obaaabbbbco...",
        ".obaabbbbbbcco..",
        ".obabbbbbbbcco..",
        ".obbbcbbbcbccdo.",
        ".obbchcbchccddo.",
        ".obcohhhhhsocdo.",
        ".obcohehehsocdo.",
        ".obcohhhhhsocdo.",
        ".obccohhhsoccdo.",
        ".obcdoooooocddo.",
        "..oddo....oddo..",
        "...oo......oo...",
        "................",
    ]),
    "tab_hat": ({"a": "C2", "b": "A3", "c": "A2", "d": "A1", "w": "L3", "W": "C2"}, [
        "................",
        "................",
        "......ooo.......",
        "....oocccoo.....",
        "...obbbccccoo...",
        "..obabbccccddo..",
        "..obabwwwccddo..",
        ".obabbwcwcccddo.",
        ".obbbbwcwcccddo.",
        ".obbbbwwwcccddo.",
        ".occcccccccccdo.",
        "oooooooooooooodo",
        "obbbccccccddoooo",
        ".oddddddddoo....",
        "..oooooooo......",
        "................",
    ]),
    "tab_glasses": ({"g": "G3", "G": "F3", "l": "L2", "L": "L3", "m": "L1"}, [
        "................",
        "................",
        "................",
        "..oooo....oooo..",
        ".oGggGo..oGggGo.",
        "oGollogooGollogo",
        "ogoLllogggoLllgo",
        "ogLlllmggLlllmgo",
        "ogllllmoogllllmo",
        "ogollmgoogollmgo",
        ".ogmmgo..ogmmgo.",
        "..oooo....oooo..",
        "................",
        "................",
        "................",
        "................",
    ]),
    "tab_top": ({"a": "L3", "b": "L2", "c": "L1", "n": "B1"}, [
        "................",
        "....ooo..ooo....",
        "..ooaaonnoaboo..",
        ".oaaaaaooaaabbo.",
        "oaaaaaaaaaaabbbo",
        "oaaaaaaaaaaabbbo",
        "obaaoaaaaaabobco",
        ".oboaaaaaaabboco",
        "..ooaaaaaaabboo.",
        "...oaaaaaaabbo..",
        "...oaaaaaaabbo..",
        "...oaaaaaaabbo..",
        "...oaaaaaabbbo..",
        "...obbbbbbbcco..",
        "...ooooooooooo..",
        "................",
    ]),
    "tab_bottom": ({"a": "L1", "b": "B2", "c": "B1", "d": "B0", "g": "F3"}, [
        "................",
        "...oooooooooo...",
        "...occccgcccd...",
        "...oooooooooo...",
        "..oabbbbocbbco..",
        "..oabbbbocbbco..",
        "..oabbbbocbbco..",
        "..oabbbcocbbco..",
        "..oabbco.ocbbco.",
        "..oabbco.ocbbco.",
        "..oabbco.ocbbco.",
        "..oabbco.ocbbco.",
        "..oabbco.ocbbco.",
        "..occcdo.occcdo.",
        "..oooooo.oooooo.",
        "................",
    ]),
    "tab_shoes": ({"a": "L3", "b": "L2", "c": "L1", "r": "A2", "R": "A3", "s": "E2"}, [
        "................",
        "................",
        "................",
        "..oooooo........",
        ".orRRrao........",
        ".orrrraao.......",
        ".oaaaaoaaoo.....",
        ".oaaRaaoaaaoo...",
        ".oaaRRaaoaabbo..",
        ".oaaaRRaaaabbbo.",
        ".obaaaRRaabbbbco",
        ".obbbbbRbbbbbcco",
        ".osssssssssssso.",
        ".oooooooooooooo.",
        "................",
        "................",
    ]),
    "tab_laptop": ({"a": "S4", "b": "S3", "c": "S2", "k": "L2", "s": "B1", "t": "B2", "q": "L3"}, [
        "................",
        "................",
        "..oooooooooooo..",
        "..oaaaaaaaaaao..",
        "..oattttttttbo..",
        "..oatqqqttttbo..",
        "..oattqqqqqtbo..",
        "..oatqqttttsbo..",
        "..oatttttsssbo..",
        "..oabbbbbbbbbo..",
        "..oooooooooooo..",
        ".oaaaaaaaaaaaao.",
        "oakckckckckckabo",
        "oabbbbccccbbbbco",
        "oooooooooooooooo",
        "................",
    ]),
    "tab_vehicle": ({"a": "R3", "b": "R2", "G": "L3", "g": "L1", "k": "S1", "s": "S4", "l": "F3"}, [
        "................",
        "................",
        "................",
        ".....ooooooo....",
        "....oaGgggao....",
        "...oaoGggoaaoo..",
        ".ooaaaooooaaaao.",
        "oaaaaaaaaaaaaalo",
        "obbbbbbbbbbbbbbo",
        "obokkobbbokkobbo",
        ".oksskoooksskoo.",
        "..okko...okko...",
        "...oo.....oo....",
        "................",
        "................",
        "................",
    ]),
    "tab_pet": ({"a": "P3", "b": "O1", "c": "T5", "e": "W4", "E": "W3", "w": "E3", "W": "E2", "n": "OUT", "t": "Q1"}, [
        "................",
        "................",
        "....oooooooo....",
        "..ooaaaaabbboo..",
        ".oeeaaaabbbbEEo.",
        "oeeoaaabbbbboEEo",
        "oeeoaaabbbbboEEo",
        "oeeoanabbbnboEEo",
        "oeEoanabbbnboEEo",
        "oeEoabwwwwbcoEEo",
        "oEEobwwnnwWcoEEo",
        ".oo.owwwwwWo.oo.",
        "....obwttWco....",
        ".....oooooo.....",
        "................",
        "................",
    ]),
    "tab_keys": ({"a": "S4", "b": "S3", "c": "S2", "k": "L3", "l": "L2"}, [
        "................",
        "................",
        ".oooooooooooooo.",
        "oaaaaaaaaaaaaabo",
        "oakkakkaakkakkbo",
        "oallallaallallbo",
        "oabbbbbbbbbbbbbo",
        "oakkakkaakkakkbo",
        "oallallaallallbo",
        "oabbbbbbbbbbbbbo",
        "oakkakkkkkkakkbo",
        "oallallllllallbo",
        "obbbbbbbbbbbbbco",
        "occcccccccccccco",
        ".oooooooooooooo.",
        "................",
    ]),
    "tab_account": ({"h": "W4", "H": "W5", "d": "W3", "k": "K3", "s": "K2", "t": "B2", "T": "L1", "u": "B1", "g": "G3", "G": "F3", "e": "G2", "l": "S4"}, [
        "................",
        "....ooooo.......",
        "...oHHhhho......",
        "..oHhhhhhdo.....",
        "..ohkkkkkdo.....",
        "..ohkokokso.....",
        "..oskkkkkso.....",
        "...oskkkso.ooo..",
        "...oosssooolllo.",
        "..oTTtsttuolo.lo",
        ".oTttttttooooooo",
        ".oTtttttuoGGggeo",
        ".oTtttttuoGgogeo",
        ".oTtttttuoggoeeo",
        ".oooooooooeeeeeo",
        "..........ooooo.",
    ]),
    "tab_display": ({"a": "S4", "b": "S3", "c": "S2", "q": "L2", "r": "L1", "s": "B2", "t": "B1"}, [
        "................",
        ".oooooooooooooo.",
        "oaaaaaaaaaaaaabo",
        "oaoooooooooooobo",
        "oaorqqrrrrrrsobo",
        "oaoqqrrrrrrssobo",
        "oaoqrrrrrrsssobo",
        "oaorrrrrrssssobo",
        "oaorrrrrssssqobo",
        "oaorrrrssssqqobo",
        "oaoooooooooooobo",
        "obbbbbbbbbbbbbco",
        ".ooooooccoooooo.",
        "......obco......",
        "....oabbbcco....",
        "....oooooooo....",
    ]),
    "tab_sound": ({"a": "S4", "b": "S3", "c": "S2", "w": "A2", "v": "A1"}, [
        "................",
        ".......oo.......",
        "......oao....w..",
        ".....oabo.....w.",
        "....oabbo..w..w.",
        "oooooabbo..ww..w",
        "oaaaoabbo...w..w",
        "oabboabbo...w..w",
        "oabboabbo...w..w",
        "oabboabbo...w..w",
        "obbcoabbo..vv..v",
        "ooooobbco..v..v.",
        "....obbco.....v.",
        ".....obco....v..",
        "......oco.......",
        ".......oo.......",
    ]),
}

MENU = {
    "menu_chat": ({"p": "L3", "q": "L3", "m": "C2", "r": "A2", "d": "A1"}, [
        "....................",
        "..oooooooooooooooo..",
        ".oqqqqqqqqqqqqqqqpo.",
        "oqqppppppppppppppppo",
        "oqpppppppppppppppppo",
        "oqpppppppppppppppppo",
        "oqpprrppprrppprrpppo",
        "oqpprrppprrppprrpppo",
        "oqppddpppddpppddpppo",
        "oqpppppppppppppppppo",
        "oqpppppppppppppppppo",
        "oqppppppppppppppppmo",
        ".opmmmmmmmmmmmmmmmo.",
        "..ooooppmoooooooooo.",
        "....oppmo...........",
        "....opmo............",
        "....omo.............",
        "....oo..............",
        "....................",
        "....................",
    ]),
    "menu_run": ({"a": "L3", "b": "C2", "c": "C1", "r": "A2", "R": "A3", "w": "L3", "s": "E2"}, [
        "....................",
        "....................",
        "....................",
        "......ooooo.........",
        ".ooo.orRRrao........",
        "owwwoorRRraao.......",
        ".ooo.orrraaaoo......",
        ".....oaaaaoaaao.....",
        "oooo.oaaaaaoaaaoo...",
        "wwwwooaaRRaaoaaaao..",
        "oooo.oaaaRRaaaaaabo.",
        ".....oaaaaRRaaaaabbo",
        ".ooo.obaaaaRRaaabbbo",
        "owwwoobbbbbbRRbbbbco",
        ".ooo.occccccccccccco",
        ".....ossssssssssssso",
        "......ooooooooooooo.",
        "....................",
        "....................",
        "....................",
    ]),
    "menu_ride": ({"a": "A3", "b": "A2", "c": "A1", "g": "L1", "s": "T5", "t": "S0", "h": "S4", "y": "F3", "r": "R3"}, [
        "....................",
        "....................",
        "....................",
        "....................",
        "........oo..........",
        ".......oggo.........",
        "......oggoooo.......",
        ".....oggoossoo......",
        "..ooooooossssoooo...",
        ".oaaaaaaoossooaaaoo.",
        "oyaaaaaaaooooaaaaaro",
        "oybbbbbbbbbbbbbbbbro",
        "obbooobbbbbbbbooobbo",
        "obotttoccccccotttobo",
        ".oothtoccccccothtoo.",
        "..otttooooooootttoo.",
        "...ooo........ooo...",
        "....................",
        "....................",
        "....................",
    ]),
    "menu_profile": ({"p": "E3", "q": "L3", "m": "E1", "l": "C1", "c": "B2", "C": "L1", "h": "W4", "k": "K3", "s": "K2", "t": "A2", "T": "A3", "g": "S3", "G": "S4"}, [
        "........oooo........",
        "........oGgo........",
        ".ooooooooGgoooooooo.",
        "oTTTTTTTooooTTTTTTto",
        "otttttttttttttttttto",
        "oooooooooooooooooooo",
        "oqqqqqqqqqqqqqqqqqpo",
        "oqpohhhopppppppppppo",
        "oqohhhhhopllllllllpo",
        "oqohhhhhoppppppppppo",
        "oqohkkkhopllllllpppo",
        "oqokkkkkoppppppppppo",
        "oqpokksopplllllllppo",
        "oqoocCcooppppppppppo",
        "oqoccCccopllllllpppo",
        "oqocccccoppppppppppo",
        "oqpppppppppppppppppo",
        "ommmmmmmmmmmmmmmmmmo",
        ".oooooooooooooooooo.",
        "....................",
    ]),
    "menu_shop": ({"r": "A2", "R": "A3", "d": "A1", "w": "L3", "W": "C2", "v": "C1", "b": "P3", "c": "O1", "e": "T5", "k": "W4", "t": "L3", "T": "C2"}, [
        "....................",
        "..oooooooooooooooo..",
        ".oRRRwwwRRRwwwRRRwo.",
        ".oRRRwwwRRRwwwRRRwo.",
        "oRRRRwwwRRRwwwRRRRwo",
        "orrrrWWWrrrWWWrrrrWo",
        "orrrrWWWrrrWWWrrrrWo",
        "oddddvvvdddvvvddddvo",
        ".oooooooooooooooooo.",
        "..obokttkkkkttkoco..",
        "..obotttttttttToco..",
        "..obottkttttkTToco..",
        "..obokkkttttkkkoco..",
        "..obokkkttTTkkkoco..",
        ".oooooooooooooooooo.",
        ".obbbbbbbbbbbbbbbbo.",
        ".occceccccecccceceo.",
        ".occceccccecccceceo.",
        ".oeeeeeeeeeeeeeeeeo.",
        ".oooooooooooooooooo.",
    ]),
    "menu_channel": ({"a": "P3", "b": "O1", "c": "P2", "d": "T5", "k": "W3", "x": "A3", "y": "A2", "z": "A1", "w": "L3", "g": "N2", "G": "N1"}, [
        "........oooo........",
        "........obdo........",
        "..oooooooooooooo....",
        "..oxxxxxxxxxxxxyo...",
        "..oywwywwwywwyyyyo..",
        "..oyyyyyyyyyyyyyyzo.",
        "..oywwwywwywwwyyzo..",
        "..ozzzzzzzzzzzzzo...",
        "..oooooooooooooo....",
        "........obdo........",
        "....oooooooooooooo..",
        "...oaaaaaaaaaaaaao..",
        "..obbkkbkkkbkkbbco..",
        ".obbbbbbbbbbbbbbco..",
        "..obbkkkbkkbkkbbco..",
        "...oddddddddddddco..",
        "....oooooooooooooo..",
        "........obdo........",
        "....ooggobdoggoo....",
        "...oGGGGGGGGGGGGo...",
    ]),
    "menu_home": ({"a": "E3", "b": "P3", "c": "P2", "d": "T5", "r": "A2", "R": "A3", "z": "A1", "k": "W3", "K": "W5", "g": "F3", "w": "F4"}, [
        ".........oo.........",
        "........oRRo.oooo...",
        ".......oRrrRookKo...",
        "......oRrrrrRokKo...",
        ".....oRrrzzrrRoko...",
        "....oRrrzoozrrRoo...",
        "...oRrrzoaaozrrRo...",
        "..oRrrzoawwaozrrRo..",
        ".oRrrzoawggwaozrrRo.",
        "oRrrzoaaawwaaaozrrro",
        "oRRzoaaaaaaaaaaozzzo",
        ".oooaaaaooooaaacooo.",
        "..oaooooKkkKooooco..",
        "..oaowgoKkkKogwoco..",
        "..oaoggoKkkKoggoco..",
        "..obooooKkgKooooco..",
        "..obbbboKkkKobbbco..",
        "..occccokkkkocccdo..",
        ".okkkkkobbbbokkkkko.",
        ".oooooooooooooooooo.",
    ]),
    "menu_notes": ({"a": "E3", "b": "E2", "r": "P2", "R": "P3", "d": "T5", "l": "C1", "s": "A2"}, [
        "....................",
        "..oooooooooooooooo..",
        ".oRRRRRRRRRRRRRRRRo.",
        "oRrrrrrrrrrrrrrrrrdo",
        "ordddddddddddddddddo",
        ".oooooooooooooooooo.",
        "..oaaaaaaaaaaaaabo..",
        "..oasssssaaaaaaabo..",
        "..oasssssaallllabo..",
        "..oaaaaaaaaaaaaabo..",
        "..oallallllllllabo..",
        "..oaaaaaaaaaaaaabo..",
        "..oallallllllaaabo..",
        "..oaaaaaaaaaaaaabo..",
        "..obbbbbbbbbbbbbbo..",
        ".oooooooooooooooooo.",
        "oRRRRRRRRRRRRRRRRRdo",
        "orrrrrrrrrrrrrrrrrdo",
        ".oddddddddddddddddo.",
        "..oooooooooooooooo..",
    ]),
    "menu_github": ({"w": "L3", "m": "C2"}, [
        "......oooooooo......",
        "....oooooooooooo....",
        "...oooooooooooooo...",
        "..oooooooooooooooo..",
        ".ooowwoooooooowwooo.",
        ".ooowwwwwwwwwwwwooo.",
        "oooowwwwwwwwwwwwoooo",
        "ooowwwwwwwwwwwwwwooo",
        "ooowwwwwwwwwwwwwwooo",
        "ooowwwwwwwwwwwwwwooo",
        "ooowwwwwwwwwwwwwwooo",
        "ooomwwwwwwwwwwwwmooo",
        "oooommwwwwwwwwmmoooo",
        "oooooommmmmmmmoooooo",
        ".oowwoowwwwwwoooooo.",
        "..ooowwwwwwwwooooo..",
        "..oooomwwwwwwooooo..",
        "...oooowwwwwwoooo...",
        "....ooowwwwwwooo....",
        "......owwwwwwo......",
    ]),
    "menu_wardrobe": ({"a": "E3", "b": "P3", "c": "O1", "d": "T5", "e": "W5", "g": "S4", "G": "S2"}, [
        "..oooooooooooooooo..",
        ".oaaaaaaaaaaaaaabbo.",
        ".obbbbbbbbbbbbbbcco.",
        ".oooooooooooooooooo.",
        "..obcccccoocccccdo..",
        "..oboooocoocoooodo..",
        "..obodddaoocodddao..",
        "..obodddaoocodddao..",
        "..obodddaoocodddao..",
        "..obodddaoocodddao..",
        "..obodddagGcodddao..",
        "..obodddagGcodddao..",
        "..obodddaoocodddao..",
        "..obodddaoocodddao..",
        "..obaaaacoocaaaado..",
        "..occcccdoodcccceo..",
        ".oooooooooooooooooo.",
        ".oddddddddddddddeeo.",
        ".oooooooooooooooooo.",
        "..oo............oo..",
    ]),
}

BADGES = {
    "badge_new": ({"h": "F2", "a": "F1", "d": "R2", "w": "L3"}, [
        "...oooooo...",
        ".oohhhhhaoo.",
        ".ohaawwaaao.",
        "ohaaawwaaado",
        "ohaaawwaaado",
        "ohaaawwaaado",
        "ohaaawwaaado",
        "ohaaaaaaaado",
        "oaaaawwaaado",
        ".oaaawwaado.",
        ".ooadddddoo.",
        "...oooooo...",
    ]),
}


class Plate:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.dots = {}

    def put(self, x, y, name):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.dots[x, y] = name

    def save(self, name):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for spot, color in self.dots.items():
            img.putpixel(spot, PALETTE[color] + (255,))
        img.save(OUT / (name + ".png"))


def stamp(name, size, key, rows):
    assert len(rows) == size and all(len(row) == size for row in rows), (name, len(rows), [len(row) for row in rows])
    plate = Plate(size, size)
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            if mark != ".":
                plate.put(x, y, "OUT" if mark == "o" else key[mark])
    plate.save(name)


def gear():
    size, teeth = 20, 8
    mid = (size - 1) / 2

    def solid(x, y):
        dx, dy = x - mid, y - mid
        far = math.hypot(dx, dy)
        if far < 2.8:
            return False
        if far < 7.2:
            return True
        for k in range(teeth):
            turn = k * 2 * math.pi / teeth
            along = dx * math.cos(turn) + dy * math.sin(turn)
            across = dy * math.cos(turn) - dx * math.sin(turn)
            if 0 < along < 9.6 and abs(across) < 2.2:
                return True
        return False

    plate = Plate(size, size)
    for y in range(size):
        for x in range(size):
            if not solid(x, y):
                continue
            if not all(solid(x + i, y + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                plate.put(x, y, "OUT")
                continue
            lean = (x - mid) + (y - mid)
            plate.put(x, y, shift("S4", -1 if lean > -3 else 0) if lean < 6 else "S2")
    plate.save("menu_settings")


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (key, rows) in TABS.items():
        stamp(name, 16, key, rows)
    for name, (key, rows) in MENU.items():
        stamp(name, 20, key, rows)
    for name, (key, rows) in BADGES.items():
        stamp(name, 12, key, rows)
    gear()


if __name__ == "__main__":
    build()
