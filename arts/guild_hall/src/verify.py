import json
import math
import re
import sys
from pathlib import Path

from PIL import Image

from collision import HALF, NEAR, Room, shapes, touches
from export import seat_ids, seat_order, sittable
from modern_floor import CREST_C, CREST_R, crest_color
from modern_study import FACES, LAPTOPS, laptop_frames
from floor import emblem_color, plank_tone, rug_color
from hair import TONES, specks
from iso import in_diamond, texel
from palette import PALETTE, hexes
from wear import CLOTH
import horses
import park
import park_ray
import pets
import seasons
import vehicles
import views

ROOT = Path(__file__).resolve().parent.parent
SIDES = ("UL", "UR", "DR", "DL")
OPPOSITE = {"UL": "DR", "DR": "UL", "UR": "DL", "DL": "UR"}
PAIRED = ("wood_a", "wood_b", "post", "end", "panel_a", "panel_b", "pilaster", "panel_end", "cafe_a", "cafe_b", "cafe_post", "cafe_end", "cafe_wood")
STYLES = (("cafe_wood",), ("cafe",), ("panel", "pilaster"))
MOUNTED = {"wall_chart": 2, "wall_door": 2, "wall_window": 1, "wall_lantern": 1, "wall_banner": 1, "wall_shelf": 1, "wall_target": 1,
           "glow_wall": 1, "wall_grand_board": 4, "wall_canvas": 2, "wall_city_window": 2, "wall_painting": 2, "wall_glass_door": 2, "wall_uplight": 1,
           "wall_clock": 1, "wall_cafe_door": 2, "wall_menu_board": 2, "wall_cafe_window": 3, "wall_cafe_shelf": 2, "wall_cafe_clock": 1,
           "wall_cafe_lamp": 1, "wall_cafe_mirror": 1, "wall_cafe_rack": 2, "wall_cafe_ivy": 1}
FRONT = {"rail_sw", "rail_se", "rail_post_sw", "rail_post_se", "rail_corner", "footing_sw", "footing_se",
         "balustrade_sw", "balustrade_se", "balustrade_post_sw", "balustrade_post_se", "balustrade_corner",
         "cafe_rail_sw", "cafe_rail_se", "cafe_rail_post_sw", "cafe_rail_post_se", "cafe_rail_corner"}
REQUIRED_WALLS = {"%s_%s" % (k, s) for k in PAIRED for s in ("nw", "ne")} | {"corner", "panel_corner", "cafe_corner"} | FRONT
ONE, LONG = ("bar_counter_corner", "innkeeper", "guide_sign", "small_table", "stool", "pillar_wood", "potted_plant", "chest", "barrel",
             "crate_stack", "sack", "reception_wing_left", "reception_wing_right", "receptionist", "tea_table", "low_tea_table", "globe", "indoor_tree",
             "globe_lamp", "planter", "gift_red", "gift_blue", "gift_green", "water_purifier", "cafe_table", "cafe_plant", "cafe_counter_corner", "cafe_palm", "cafe_snake_plant", "cafe_olive", "cafe_cashier",
             "cafe_barista", "cafe_barista_2", "cafe_barista_3", "cafe_barista_4"), {"bar_counter": 3, "fireplace": 3, "long_table": 3, "bar_shelf": 2, "quest_board": 2, "bookshelf": 2,
                                     "desk": 2, "bench": 2, "weapon_rack": 2, "reception_desk": 4, "display_red": 2,
                                     "display_blue": 2, "bookcase": 2, "hearth": 3, "wardrobe": 2, "grand_table": 3,
                                     "velvet_bench": 2, "logo_sign": 11, "gift_pile": 2, "sofa": 2, "armchair": 1, "armchair_back": 1, "tall_clock": 1,
                                     "reading_desk": 3, "reading_chair": 1, "reading_chair_back": 1, "long_planter": 3, "locker": 2, "front_glass_door": 2,
                                     "front_cafe_door": 2, "cafe_counter": 3, "cafe_table_long": 3, "cafe_chair": 1, "cafe_chair_back": 1,
                                     "cafe_showcase": 2, "cafe_backbar": 3, "cafe_bar": 3, "cafe_bentwood": 1, "cafe_bentwood_back": 1, "cafe_stool": 1,
                                     "cafe_table_rect": 2, "cafe_partition": 2, "cafe_partition_low": 2, "cafe_sofa": 1, "cafe_sofa_back": 1,
                                     "cafe_counter_one": 1, "cafe_backbar_one": 1, "cafe_sink": 1, "cafe_fridge": 1, "cafe_display": 2,
                                     "cafe_display_low": 2, "cafe_planter": 2, "brochure_stand": 1, "lounge_planter": 2}
REQUIRED_PROPS = {n: (1, 1) for n in ONE}
REQUIRED_PROPS.update({n + "_c": (1, k) for n, k in {**LONG, **MOUNTED}.items()})
REQUIRED_PROPS.update({n + "_r": (k, 1) for n, k in {**LONG, **MOUNTED}.items()})
REQUIRED_PROPS["christmas_tree"] = 2, 2
REQUIRED_PROPS["lounge_table"] = 2, 2
REQUIRED_PROPS.update({"glow_lantern": (0, 0), "glow_fire": (0, 0), "glow_candle": (0, 0)})
REQUIRED_PROPS.update({"item_" + n: (0, 0) for n in ("mug", "beer", "bread", "candle", "bottle_green", "bottle_red", "inkwell", "bell",
                                                  "lamp", "cup", "pen_cup", "fruit", "vase", "cake", "cafe_cup", "cafe_grinder", "cafe_sprig", "cafe_blender", "cafe_dispenser",
                                                  "cafe_tower", "cafe_cups", "cafe_dripper", "cafe_kettle", "cafe_jar", "cafe_tumbler", "succulent")})
REQUIRED_PROPS.update({"item_%s_%s" % (n, f): (0, 0) for n in ("paper", "ledger", "laptop", "book", "books_red", "books_blue", "box", "keg", "logo", "espresso", "cafe_register", "espresso_back", "cafe_brewer", "cafe_syrups", "cafe_stand", "magazines") for f in "cr"})
REQUIRED_PROPS.update({"laptop_%s_%s%s_%s" % (kind, turn, stage, f): (0, 0) for kind in LAPTOPS for turn in ("", "back_") for stage in ("closed", "half", "open") for f in "cr"})
REQUIRED_PROPS.update({"laptop_%s_back_open_%d_%s" % (kind, k, f): (0, 0) for kind in LAPTOPS for k in (2, 3) for f in "cr"})
SEATED = ("SW", "NW", "NE", "SE")
KEEPERS = ("innkeeper", "receptionist", "cafe_cashier", "cafe_barista", "cafe_barista_2", "cafe_barista_3", "cafe_barista_4")
FIRES = {n: [n] + ["%s_%d" % (n, k) for k in range(2, 7)] for n in ("item_fire", "hearth_fire_c", "hearth_fire_r")}
REQUIRED_PROPS.update({n: (0, 0) for names in FIRES.values() for n in names})
REQUIRED_PROPS.update({"gacha_machine%s_%s" % (turn, f): (1, 1) for turn in ("", "_back") for f in "cr"})
NAMES = {v: k for k, v in PALETTE.items()}
results = []


def drawn(direction, frame):
    return frame not in ("sit_2", "sit_3") or direction in SEATED


EMPTY, LOBBY, STUDY, CAFE, PARK = "guild_hall_empty", "guild_hall_example", "reading_room", "cafe", "park"
ENTRANCE = (288, 480)
CAFE_DOOR = (440, 224)
SEATING = {LOBBY: ("lobby", 12, ("grand_table", "lounge_table", "low_tea_table")), STUDY: ("reading room", 60, "reading_desk"), CAFE: ("cafe", 42, ("cafe_table", "cafe_bar"))}
GAME = ROOT.parent.parent / "src" / "client" / "public" / "game"
SEATS = ROOT.parent.parent / "src" / "shared" / "config" / "seats.json"


def check(label, problems):
    problems = list(problems)
    results.append(not problems)
    print("[%s] %s" % ("PASS" if not problems else "FAIL", label))
    for p in problems[:8]:
        print("       - %s" % p)


def load(rel):
    return Image.open(ROOT / rel).convert("RGBA")


def tile_at(sheet, spec, i):
    w, h, n = spec["tile_width"], spec["tile_height"], spec["columns"]
    return sheet.crop((i % n * w, i // n * h, i % n * w + w, i // n * h + h))


def sheet_problems(sheet, spec):
    w, h, n, count = spec["tile_width"], spec["tile_height"], spec["columns"], len(spec["tiles"])
    if sheet.size != (w * n, -(-count // n) * h):
        yield "size %s does not hold %d tiles" % (sheet.size, count)
    if [t["id"] for t in spec["tiles"]] != list(range(count)):
        yield "tile ids are not sequential"
    if len({t["name"] for t in spec["tiles"]}) != count:
        yield "duplicate tile names"
    for i in range(sheet.height // h * n):
        blank = tile_at(sheet, spec, i).getbbox() is None
        if blank == (i < count):
            yield "cell %d is %s" % (i, "blank" if blank else "not in the manifest")


def border(tile, side):
    px, seq = tile.load(), {}
    for y in range(32):
        for x in range(64):
            if in_diamond(x, y):
                u, v = texel(x, y)
                on, along = {"UL": (u == 0, v), "DR": (u == 31, v), "UR": (v == 0, u), "DL": (v == 31, u)}[side]
                if on:
                    seq[along // 2] = px[x, y][:3]
    return [seq[k] for k in sorted(seq)]


def style(name):
    return next((k for k, starts in enumerate(STYLES) if name.startswith(starts)), len(STYLES))


def luma(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def families(seq):
    return [NAMES[c][0] for c in seq]


def follows(a, b):
    return all(a[i] in b[i - 1:i + 2] for i in range(2, 14))


def joint_line(tile, side):
    return [c == PALETTE["T1"] for c in border(tile, side)]


def assemble(floors, meta, group, cols, rows, expect):
    tiles = {(t["dc"], t["dr"]): floors[t["name"]] for t in meta if t["group"] == group}
    if set(tiles) != {(c, r) for c in range(cols) for r in range(rows)}:
        yield "missing tiles"
        return
    for (dc, dr), t in tiles.items():
        px = t.load()
        for y in range(32):
            for x in range(64):
                if in_diamond(x, y) and px[x, y][:3] != PALETTE[expect(x, y, dc, dr)]:
                    yield "(%d,%d) pixel (%d,%d)" % (dc, dr, x, y)


def rug_expect(x, y, dc, dr):
    u, v = texel(x, y)
    return rug_color(u + dc * 32, v + dr * 32) or plank_tone(u, v, 1)


def crest_expect(x, y, dc, dr):
    u, v = texel(x, y)
    return crest_color(u + dc * 32, v + dr * 32)


def check_outlines(m, props):
    wrong = sorted({f.name for f in (ROOT / "out/outlines").glob("*.png") if not f.name.startswith("park_")} ^ {Path(p["outline"]).name for p in m["props"] if p["outline"]})
    for n, (p, img) in props.items():
        if bool(p["outline"]) == (n.startswith("glow_") or "frames" in p):
            wrong.append("%s should%s have an outline" % (n, " not" if p["outline"] else ""))
        if not p["outline"]:
            continue
        line, w, h = load(p["outline"]), img.width, img.height
        if line.size != img.size:
            wrong.append("%s outline has another size" % n)
            continue
        a, b = img.getchannel("A").load(), line.load()
        box = img.getbbox()
        if min(box[0], box[1], w - box[2], h - box[3]) < 1:
            wrong.append("%s has no room for its outline" % n)
        for y in range(h):
            for x in range(w):
                beside = any(0 <= u < w and 0 <= v < h and a[u, v] for u, v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
                if b[x, y][3] and (b[x, y] != (255, 255, 255, 255) or a[x, y] or not beside):
                    wrong.append("%s outline is off at %s" % (n, (x, y)))
        for y in range(h):
            row = [x for x in range(w) if a[x, y]]
            if row and not (b[row[0] - 1, y][3] and b[row[-1] + 1, y][3]):
                wrong.append("%s outline is open in row %d" % (n, y))
    check("every object has a closed white outline of the same size", wrong)


def check_characters(m):
    wrong = sorted({f.name for f in (ROOT / "out/characters").glob("*.png")} ^ {Path(c["file"]).name for c in m["characters"]})
    skin = {v for n, v in PALETTE.items() if n[0] == "K"} | {PALETTE["OUT"]}
    for c in m["characters"]:
        if c["body_half"] != HALF:
            wrong.append("%s body differs from the collision rules" % c["name"])
        sheet, w, h, n = load(c["file"]), c["frame_width"], c["frame_height"], c["columns"]
        if sheet.size != (w * n, h * len(c["directions"])) or n != len(c["frames"]):
            wrong.append("%s sheet is %s" % (c["name"], sheet.size))
            continue
        seen = {}
        for j, d in enumerate(c["directions"]):
            for i, f in enumerate(c["frames"]):
                name = "%s %s %s" % (c["name"], d, f)
                img = sheet.crop((i * w, j * h, i * w + w, j * h + h))
                box, a = img.getbbox(), img.getchannel("A").load()
                if not drawn(d, f):
                    wrong += [name + " should be empty"] if box else []
                    continue
                if not box:
                    wrong.append(name + " is empty")
                    continue
                if min(box[0], box[1], w - box[2], h - box[3]) < 1 or box[2] - box[0] > 24 or box[3] - box[1] > 48:
                    wrong.append("%s does not fit the player size: %s" % (name, box))
                if max(c["anchor"]["x"] - box[0], box[2] - c["anchor"]["x"]) > 2 * c["body_half"]:
                    wrong.append("%s is wider than its body: %s" % (name, box))
                if not (-2 if f.startswith("sit") else -1) <= box[3] - c["anchor"]["y"] <= 5:
                    wrong.append("%s feet are off the anchor: %d" % (name, box[3]))
                if any(q[3] and q[:3] not in skin for _, q in img.getcolors(1 << 16)):
                    wrong.append(name + " has a color that is not skin or outline")
                filled = {(x, y) for x in range(w) for y in range(h) if a[x, y]}
                todo, joined = [next(iter(filled))], set()
                while todo:
                    x, y = todo.pop()
                    if (x, y) in filled and (x, y) not in joined:
                        joined.add((x, y))
                        todo += [(x + u, y + v) for u in (-1, 0, 1) for v in (-1, 0, 1)]
                if joined != filled:
                    wrong.append(name + " has loose pixels")
                key = img.tobytes()
                if key in seen and not (f.startswith("sit") and seen[key].startswith("%s %s sit" % (c["name"], d))):
                    wrong.append("%s equals %s" % (name, seen[key]))
                seen[key] = name
        planned = {"%s_%s" % (k, d) for k in ("idle", "walk", "sit", "grip") for d in c["directions"]}
        if set(c["animations"]) != planned:
            wrong.append("%s animations differ" % c["name"])
        wrong += ["%s points at an empty frame" % key for key, anim in c["animations"].items() if not all(drawn(key.split("_")[1], c["frames"][q % n]) for q in anim["frames"])]
        for key, anim in c["animations"].items():
            row = c["directions"].index(key.split("_")[1])
            if any(q // n != row or not c["frames"][q % n].startswith(key.split("_")[0]) for q in anim["frames"]):
                wrong.append("%s points at the wrong frames" % key)
    check("character frames are whole, distinct, skin only and stand on the anchor", wrong)


def opaque(img):
    a = img.getchannel("A").load()
    return {(x, y) for x in range(img.width) for y in range(img.height) if a[x, y]}


def check_worn(m, kind, items, tones, shades=(), blank=(), patches=()):
    wrong = sorted({f.name for f in (ROOT / "out/characters" / kind).glob("*.png")} ^ {Path(h["file"]).name for h in items})
    bodies, inks, seen = {c["name"]: c for c in m["characters"]}, {PALETTE[t] for t in tones} | {PALETTE["OUT"]}, {}
    for h in items:
        c, sheet = bodies[h["body"]], load(h["file"])
        style = h["name"].partition("_")[0]
        expected_hidden = 2 if style in shades else int(style in patches)
        body, w, hh = load(c["file"]), c["frame_width"], c["frame_height"]
        if sheet.size != body.size:
            wrong.append("%s does not match the body sheet" % h["name"])
            continue
        if any(q[3] and q[:3] not in inks for _, q in sheet.getcolors(1 << 16)):
            wrong.append("%s has a color that is not its own or outline" % h["name"])
        if seen.get(sheet.tobytes(), h["name"]) != h["name"]:
            wrong.append("%s equals %s" % (h["name"], seen[sheet.tobytes()]))
        seen[sheet.tobytes()] = h["name"]
        for j, d in enumerate(c["directions"]):
            for i, f in enumerate(c["frames"]):
                name, cell = "%s %s %s" % (h["name"], d, f), (i * w, j * hh, i * w + w, j * hh + hh)
                img, under = sheet.crop(cell), body.crop(cell)
                box = img.getbbox()
                if not drawn(d, f):
                    wrong += [name + " should be empty"] if box else []
                    continue
                if not box and (d in blank or (d, f.split("_")[0]) in blank):
                    continue
                if not box or min(box[0], box[1], w - box[2], hh - box[3]) < 1:
                    wrong.append("%s does not fit its frame: %s" % (name, box))
                    continue
                worn = under.copy()
                worn.alpha_composite(img)
                gap = specks(opaque(worn)) - specks(opaque(under))
                if gap:
                    wrong.append("%s leaves a gap against the body: %s" % (name, sorted(gap)))
                a, b = img.getchannel("A").load(), under.load()
                if d == "S":
                    eyes = {(x, y) for y in range(18, 30) for x in range(18, 30) if b[x, y][:3] == PALETTE["OUT"] and b[x - 1, y][3] and b[x + 1, y][3]
                            and PALETTE["OUT"] not in (b[x - 1, y][:3], b[x + 1, y][:3])}
                    hidden = sum(sum(side(x) and not a[x, y] for x, y in eyes) < 2 for side in (lambda x: x < 24, lambda x: x >= 24))
                    if hidden != expected_hidden:
                        wrong.append("%s hides %d eyes" % (name, hidden))
    check("%s sheets line up with the body and keep the eyes visible" % kind, wrong)


def check_vehicles(m):
    ride, inks, paint = m["ride"], set(PALETTE.values()), {PALETTE[t] for t in vehicles.PAINT}
    turns = ride["directions"]
    wrong = sorted({f.name for f in (ROOT / "out/characters/vehicle").glob("*.png")} ^ {Path(v["file"]).name for v in m["vehicles"]})
    seen = {}
    for v in m["vehicles"]:
        sheet, alive = load(v["file"]), v["name"] in vehicles.ANIMALS
        shape = m["steed"] if v["steed"] else ride
        w, h, steps = shape["frame_width"], shape["frame_height"], shape["rest"] + shape["phases"]
        if sheet.size != (w * steps * 2, h * len(turns)):
            wrong.append("%s sheet is %s" % (v["name"], sheet.size))
            continue
        if alive != v["steed"]:
            wrong.append(v["name"] + " is cut like the wrong kind of ride")
        aloft = [n for n in v["hooves"] if not any((n / shape["phases"] - late) % 1 < horses.DUTY for lates in horses.LATE.values() for late in lates)]
        if len(v["hooves"]) != (len(horses.BEATS) if v["name"] in vehicles.HORSES else 0) or aloft:
            wrong.append("%s sounds its hooves off the ground: %s" % (v["name"], v["hooves"]))
        if v["slim"] and v["mid"]:
            wrong.append(v["name"] + " has two sizes")
        if set(v["bodies"]) != {c["name"] for c in m["characters"]}:
            wrong.append(v["name"] + " does not fit every body")
        if any("%s_%s" % (v["pose"], d) not in c["animations"] for c in m["characters"] for d in turns):
            wrong.append("%s seats its rider in an unknown pose: %s" % (v["name"], v["pose"]))
        if v["shadow"]["ahead"] and not v["slim"]:
            wrong.append(v["name"] + " shifts its shadow without being slim")
        if any(q[3] not in (0, 255) or (q[3] and q[:3] not in inks) for _, q in sheet.getcolors(1 << 16)):
            wrong.append(v["name"] + " has a color outside the palette")
        if sheet.tobytes() in seen:
            wrong.append("%s equals %s" % (v["name"], seen[sheet.tobytes()]))
        seen[sheet.tobytes()] = v["name"]
        for j, d in enumerate(turns):
            cells = [sheet.crop((i * w, j * h, i * w + w, j * h + h)) for i in range(steps * 2)]
            cut = [opaque(cell) for cell in cells]
            name = "%s %s" % (v["name"], d)
            if not all(cut):
                wrong.append(name + " has an empty layer")
            if any(cut[k * 2] & cut[k * 2 + 1] for k in range(steps)):
                wrong.append(name + " layers overlap")
            if alive != any(cut[k * 2] | cut[k * 2 + 1] != cut[0] | cut[1] for k in range(steps)):
                wrong.append(name + (" keeps its legs still" if alive else " changes its outline as the wheels turn"))
            if any(x in (0, w - 1) or y in (0, h - 1) for x, y in set().union(*cut)):
                wrong.append(name + " touches the frame edge")
            if len({cells[k * 2].tobytes() + cells[k * 2 + 1].tobytes() for k in range(steps)}) != steps:
                wrong.append(name + " wheels do not turn")
            if any(opaque(cell) != opaque(other) or any((cell.getpixel(q)[:3] in paint) != (cell.getpixel(q) != other.getpixel(q)) for q in opaque(cell))
                   for cell, other in zip(cells, vehicles.frames(v["name"], d, vehicles.PROBE))):
                wrong.append(name + " has a paint tone off the paint, or paint in another tone")
        used = paint & {q[:3] for _, q in sheet.getcolors(1 << 16)}
        if used != (set() if alive else paint):
            wrong.append(v["name"] + (" is an animal with paint" if alive else " does not use every paint tone"))
    if ride["paint"] != ["#%02x%02x%02x" % PALETTE[t] for t in reversed(vehicles.PAINT)]:
        wrong.append("manifest paint is %s" % ride["paint"])
    check("vehicles are whole, in palette, split in two layers, turn their wheels or move their legs and keep the paint tones to the paint", wrong)


def check_smoke(m):
    smoke, inks, wrong = m["ride"]["smoke"], set(PALETTE.values()), []
    w, h, frames, kinds, layers = smoke["frame_width"], smoke["frame_height"], smoke["frames"], smoke["kinds"], smoke["layers"]
    sheet = load(smoke["file"])
    if sheet.size != (w * frames, h * kinds * layers):
        wrong.append("sheet is %s" % (sheet.size,))
    elif any(q[3] not in (0, 255) or (q[3] and q[:3] not in inks) for _, q in sheet.getcolors(1 << 16)):
        wrong.append("has a color outside the palette")
    else:
        cells = {(k, l, i): sheet.crop((i * w, (k * layers + l) * h, i * w + w, (k * layers + l) * h + h)) for k in range(kinds) for l in range(layers) for i in range(frames)}
        spots = {key: set(opaque(cell)) for key, cell in cells.items()}
        wrong += ["kind %d layer %d frame %d touches the frame edge" % key for key, here in spots.items() if any(x in (0, w - 1) or y in (0, h - 1) for x, y in here)]
        wrong += ["kind %d layer %d frame %d has more than one color" % key for key, cell in cells.items() if len(cell.getcolors()) > 2]
        wrong += ["kind %d frame %d has no body" % (k, i) for (k, l, i), here in spots.items() if l == 1 and not here]
        wrong += ["kind %d layer %d frame %d sticks out of the layer under it" % (k, l, i) for (k, l, i), here in spots.items() if l > 1 and here - spots[k, l - 1, i]]
        wrong += ["kind %d frame %d has an outline away from its body" % (k, i) for (k, l, i), here in spots.items()
                  if l == 0 and any(not {(x + u, y + v) for u in (-1, 0, 1) for v in (-1, 0, 1)} & spots[k, 1, i] for x, y in here)]
        wrong += ["kind %d has two equal body frames" % k for k in range(kinds) if len({cells[k, 1, i].tobytes() for i in range(frames)}) != frames]
    check("ride smoke layers are in palette, stacked and inside their cells", wrong)


def check_pets(m):
    shape, inks, seen = m["pet"], set(PALETTE.values()), {}
    w, h, (x0, y0), turns, n = shape["frame_width"], shape["frame_height"], shape["anchor"].values(), shape["directions"], len(pets.FRAMES)
    wrong = sorted({f.name for f in (ROOT / "out/characters/pet").glob("*.png")} ^ {Path(p["file"]).name for p in m["pets"]})
    if shape != pets.shape():
        wrong.append("manifest shape differs from source")
    if turns != m["characters"][0]["directions"]:
        wrong.append("turns are %s" % turns)
    if set(shape["animations"]) != {"%s_%s" % (kind, d) for kind in ("idle", "walk", "sit") for d in turns}:
        wrong.append("animations are %s" % sorted(shape["animations"]))
    for p in m["pets"]:
        sheet = load(p["file"])
        if sheet.size != (w * n, h * len(turns)):
            wrong.append("%s sheet is %s" % (p["name"], sheet.size))
            continue
        if set(p["bodies"]) != {c["name"] for c in m["characters"]}:
            wrong.append(p["name"] + " does not follow every body")
        if p != pets.meta(p["name"]):
            wrong.append(p["name"] + " manifest differs from source")
        if any(q[3] not in (0, 255) or (q[3] and q[:3] not in inks) for _, q in sheet.getcolors(1 << 16)):
            wrong.append(p["name"] + " has a color outside the palette")
        for j, d in enumerate(turns):
            for i, f in enumerate(pets.FRAMES):
                cell = sheet.crop((i * w, j * h, i * w + w, j * h + h))
                spots, name = set(opaque(cell)), "%s %s %s" % (p["name"], d, f)
                if not spots:
                    wrong.append(name + " is empty")
                    continue
                if any(x in (0, w - 1) or y in (0, h - 1) for x, y in spots):
                    wrong.append(name + " touches the frame edge")
                if f.startswith(("idle", "sit")) and not (y0 <= max(y for _, y in spots) <= y0 + 4 and any(abs(x - x0) < 4 and y >= y0 - 4 for x, y in spots)):
                    wrong.append(name + " does not stand on the anchor")
                if f.endswith("blink") and d.startswith("N"):
                    still = pets.FRAMES.index(f.removesuffix("_blink")) * w
                    if cell.tobytes() != sheet.crop((still, j * h, still + w, j * h + h)).tobytes():
                        wrong.append(name + " blinks from behind")
                    continue
                if cell.tobytes() in seen:
                    wrong.append("%s equals %s" % (name, seen[cell.tobytes()]))
                seen[cell.tobytes()] = name
    check("pets are whole, distinct, in palette and stand on the anchor", wrong)


def check_tucked(m):
    c, wrong = m["characters"][0], []
    w, hh = c["frame_width"], c["frame_height"]
    hats, hairs = [(q["name"], load(q["file"])) for q in m["hats"]], [(q["name"], load(q["hat_file"])) for q in m["hairs"]]
    for j, d in enumerate(c["directions"]):
        for i, f in enumerate(c["frames"]):
            cell = (i * w, j * hh, i * w + w, j * hh + hh)
            under = [(name, opaque(sheet.crop(cell))) for name, sheet in hairs]
            for hat, sheet in hats:
                on = opaque(sheet.crop(cell))
                roof = {}
                for x, y in on:
                    roof[x] = min(y, roof.get(x, hh))
                for name, hair in under:
                    out = [(x, y) for x, y in hair if x in roof and y < roof[x] and y < 14]
                    if out:
                        wrong.append("%s comes out above %s in %s %s: %s" % (name, hat, d, f, sorted(out)))
    check("tucked hair stays under every hat", wrong)


def check_dye():
    source = (ROOT / "web/wardrobe/dye.js").read_text(encoding="utf-8")
    browns = re.findall(r"#[0-9a-f]{6}", re.search(r"const BROWNS = \[(.*?)\]", source, re.S).group(1))
    tones = ["#%02x%02x%02x" % PALETTE[t] for t in TONES]
    check("the wardrobe dyes exactly the hair tones", [] if browns == tones else ["%s is not %s" % (browns, tones)])


def check_laid(m, floors):
    data = json.loads((ROOT / "tiled/guild_hall_example.tmj").read_text(encoding="utf-8"))
    names = {t["id"]: t["name"] for t in m["floor"]["tiles"]}
    first = next(s["firstgid"] for s in data["tilesets"] if s["source"] == "floor.tsj")
    deco = next(layer["data"] for layer in data["layers"] if layer["name"] == "floor_deco")
    laid = {(i % data["width"], i // data["width"]): names[g - first] for i, g in enumerate(deco) if g}
    rug = {cell: n for cell, n in laid.items() if n.startswith(("royal", "crest"))}
    wrong = []
    for (c, r), n in rug.items():
        for side, cell in (("DR", (c + 1, r)), ("DL", (c, r + 1))):
            if cell in rug and not (n.startswith("crest") and rug[cell].startswith("crest")):
                a, b = families(border(floors[n], side)), families(border(floors[rug[cell]], OPPOSITE[side]))
                if not (follows(a, b) and follows(b, a)):
                    wrong.append("%s at %s breaks toward %s" % (n, (c, r), side))
    check("the carpet is laid without a broken seam", wrong)


def shared(items):
    return [{**q, "body": body} for body in items[0]["bodies"] for q in items]


def check_tiled(m):
    folder = ROOT / "tiled"
    sets = {f.name: json.loads(f.read_text(encoding="utf-8")) for f in folder.glob("*.tsj")}
    wrong, seen = [], []
    for name, data in sets.items():
        files = [(data, data["image"])] if "image" in data else [(t, t["image"]) for t in data["tiles"]]
        for spec, rel in files:
            path = folder / rel
            if not path.exists() or Image.open(path).size != (spec["imagewidth"], spec["imageheight"]):
                wrong.append("%s: %s" % (name, rel))
        ids = [t["id"] for t in data["tiles"]]
        if len(set(ids)) != len(ids):
            wrong.append("%s repeats ids" % name)
        seen += [Path(t["image"]).stem for t in data["tiles"]] if "image" not in data else [t["type"] for t in data["tiles"]]
        seen += [json.loads(q["value"])[0] for t in data["tiles"] for q in t.get("properties", []) if q["name"] == "lit"]
        seen += [part for t in data["tiles"] for q in t.get("properties", []) if q["name"] == "leaves" for part, *_ in json.loads(q["value"])]
        seen += [q["value"] for t in data["tiles"] for q in t.get("properties", []) if q["name"] == "trunk"]
    check("tilesets point at real pictures of the right size", wrong)
    every = [t["name"] for t in m["floor"]["tiles"] + m["walls"]["tiles"] + m["props"]] + [f.stem for f in park.OUT.glob("*.png")]
    check("every piece is in exactly one Tiled tileset", sorted(set(every) ^ set(seen)) + sorted(n for n in set(seen) if seen.count(n) > 1))

    maps, wrong = {n: json.loads((folder / (n + ".tmj")).read_text(encoding="utf-8")) for n in (EMPTY, LOBBY, STUDY, CAFE, PARK)}, []
    for n, data in maps.items():
        known = {s["firstgid"] + t["id"]: Path(t["image"]).stem if "image" in t else t["type"] for s in data["tilesets"] for t in sets[s["source"]]["tiles"]}
        for layer in data["layers"]:
            if "objects" in layer:
                layer["objects"] = [{**o, "name": known.get(o["gid"], o["name"])} for o in layer["objects"] if o.get("gid") and o["visible"]]
            used = [g for g in layer.get("data", []) if g] + [o["gid"] for o in layer.get("objects", [])]
            wrong += ["%s/%s uses unknown gid %d" % (n, layer["name"], g) for g in used if g not in known]
            for o in layer.get("objects", []):
                if not (-64 <= o["x"] <= data["width"] * 32 and -64 <= o["y"] <= data["height"] * 32):
                    wrong.append("%s/%s lies outside the map" % (n, o["name"]))
            layer["drawn"] = [known.get(g) for g in layer.get("data", [])]
    check("map cells and objects resolve to known pieces", wrong)
    empty, example, study, cafe = ({layer["name"]: layer for layer in maps[n]["layers"]} for n in (EMPTY, LOBBY, STUDY, CAFE))
    wrong = ["layers differ"] if list(empty) != list(example) else []
    wrong += ["empty map has things in " + n for n, v in empty.items() if v.get("objects") or n == "floor_deco" and any(v["data"])]
    wrong += ["room differs in " + n for n in ("floor", "footing", "walls", "front_walls") if empty[n]["drawn"] != example[n]["drawn"]]
    wrong += ["example has nothing in " + n for n, v in example.items() if v["type"] == "objectgroup" and not v["objects"]]
    check("empty and example maps share the room and differ only in contents", wrong)
    cells = {p["name"]: (p["footprint"]["c"] * 32, p["footprint"]["r"] * 32, p["width"], p["height"]) for p in m["props"]}
    cells["park_front_gate_r"] = 64, 32, *load("out/park/park_front_gate_r.png").size
    seats = {p["name"] for p in m["props"] if "seats" in p}
    wrong = []
    for layers in (example, study, cafe):
        spots = []
        for o in layers["furniture"]["objects"]:
            fc, fr, w, h = cells[o["name"]]
            x, y = o["x"] - o["y"], (o["x"] + o["y"]) / 2
            spots.append((o["name"], o["x"] - fc, o["x"], o["y"] - fr, o["y"], (x - w / 2, y - h, x + w / 2, y)))
        for i, (n, a0, a1, b0, b1, s) in enumerate(spots):
            for k, c0, c1, d0, d1, t in spots[i + 1:]:
                if s[0] < t[2] and t[0] < s[2] and s[1] < t[3] and t[1] < s[3]:
                    before, after = a1 <= c0 or b1 <= d0, c1 <= a0 or d1 <= b0
                    if not before and not after:
                        wrong.append("%s and %s stand in the same place" % (n, k))
                    elif before != after and (after and s[3] <= t[3] or before and s[3] >= t[3]) and not {n, k} & seats:
                        wrong.append("%s and %s are drawn in the wrong order" % (n, k))
    check("furniture does not collide and sorts by its anchor", wrong)

    wrong, carried = [], {}
    for data in sets.values():
        for t in data["tiles"]:
            size = t.get("imagewidth", data["tilewidth"]), t.get("imageheight", data["tileheight"])
            name = Path(t["image"]).stem if "image" in t else t["type"]
            carried[name] = {q["name"]: q["value"] for q in t["properties"]}, [tuple(b) for b in shapes(t, *size)]
    for t in m["walls"]["tiles"]:
        info, drawn = carried[t["name"]]
        if drawn != [tuple(b) for b in t["bodies"]] or info["collides"] != bool(drawn) or bool(drawn) == t["name"].startswith("footing"):
            wrong.append("%s has the wrong collision shape" % t["name"])
    for p in m["props"]:
        n, body, (info, drawn) = p["name"], p["body"], carried[p["name"]]
        if bool(body) != (p["mount"] == "floor" or n.startswith("wall_")) or info["collides"] != bool(body) or drawn != ([tuple(body)] if body else []):
            wrong.append("%s has the wrong collision shape" % n)
        if body and (info["body_x"], info["body_y"], info["body_x"] + info["body_w"], info["body_y"] + info["body_h"]) != tuple(body):
            wrong.append("%s body values differ from its shape" % n)
        if info.get("outline") != (Path(p["outline"]).stem if p["outline"] else None) or info.get("near") != p["near"] or bool(body) != bool(p["near"]):
            wrong.append("%s carries the wrong outline or near value" % n)
        if p["mount"] == "floor" and body:
            c, r = p["footprint"]["c"] * 32, p["footprint"]["r"] * 32
            box = load(p["file"]).getbbox()
            if not (-c <= body[0] < body[2] <= 0 and -r <= body[1] < body[3] <= 0) if "seats" in p else tuple(body) != (-c, -r, 0, 0):
                wrong.append("%s body is not its floor area" % n)
            if box[0] - p["width"] / 2 < -c or box[2] - p["width"] / 2 > r:
                wrong.append("%s is wider than its floor area" % n)
    check("collision shapes match and furniture blocks exactly its floor area", wrong)
    room = Room(maps[LOBBY], sets)
    steps, met = room.walk(*ENTRANCE), {}
    for n, box in room.things:
        met.setdefault(n, []).append(any(touches(*q, box) for q in steps))
    must = ("wall_grand_board_r", "display_red_r", "display_blue_r", "reception_desk_r")
    machines = [n for n in met if n.startswith("gacha_machine")] or ["gacha_machine"]
    check("a player can walk in and bump into every board and piece of furniture", [n for n in (*must, *machines) if not all(met.get(n, [False]))])
    near = {p["name"]: p["near"] for p in m["props"]}
    keepers = [box for n, box in room.things if n == "receptionist"]
    counter = [box for n, box in room.things if n == "reception_desk_r"]
    silent = [q for q in steps if any(touches(*q, box) for box in counter) and not any(touches(*q, box, near["receptionist"]) for box in keepers)]
    check("the receptionist lights up wherever a player bumps into the desk", silent)
    used = sorted(q["value"] for layer in example.values() for o in layer.get("objects", []) for q in o.get("properties", []) if q["name"] == "facility")
    needed = {"contest_board", "recruitment_board", "student_board", "reception", "gacha"}
    check("each facility stands in the room exactly once", [] if len(set(used)) == len(used) and needed <= set(used) <= needed | {"wardrobe"} else used or ["none"])
    cafe = Room(maps[CAFE], sets)
    bar = [box for n, box in cafe.things if n.startswith("cafe_counter_one")]
    cashiers = [box for n, box in cafe.things if n == "cafe_cashier"]
    orders = [o["name"] for layer in maps[CAFE]["layers"] for o in layer.get("objects", []) for q in o.get("properties", []) if q["name"] == "facility"]
    front = [box for box in bar for c in cashiers if box[0] == c[0] and box[1] == c[3]]
    stands = [q for q in cafe.walk(*CAFE_DOOR) if any(touches(*q, box, 4) for box in front)]
    unlit = [q for q in stands if not any(touches(*q, box, near["cafe_cashier"]) for box in cashiers)]
    check("the cashier takes orders in front of the counter", unlit if orders == ["cafe_cashier"] and stands else orders or ["none"])
    check("the room does not leak", ["reached %s" % (q,) for q in steps if not (0 < q[0] < 576 and 0 < q[1] < 512)])
    check_travel(m, maps, sets)
    check_park(maps[PARK], sets)
    check_views()
    check_seasons()
    check_trees()


TINT = ROOT.parent.parent / "src" / "client" / "src" / "game" / "world" / "tint.ts"


def crowded():
    most = int(re.search(r"const LAMPS = (\d+);", TINT.read_text(encoding="utf-8")).group(1))
    lamps = {tile["type"] for tile in json.loads((ROOT / "tiled" / "park.tsj").read_text(encoding="utf-8"))["tiles"] if any(q["name"] == "light" for q in tile["properties"])}
    stand = [o["name"] for layer in json.loads((ROOT / "tiled" / "park.tmj").read_text(encoding="utf-8"))["layers"] for o in layer.get("objects", []) if o["name"] in lamps]
    return [] if 0 < len(stand) <= most else ["%d lights, %d allowed" % (len(stand), most)]


def overlit():
    wrong = []
    for tile in json.loads((ROOT / "tiled" / "park.tsj").read_text(encoding="utf-8"))["tiles"]:
        lit = next((json.loads(q["value"]) for q in tile["properties"] if q["name"] == "lit"), None)
        if not lit:
            continue
        name, x, y = lit
        base, over = (Image.open(park.OUT / (n + ".png")).convert("RGBA").getchannel("A") for n in (tile["type"], name))
        seen = base.crop((x, y, x + over.width, y + over.height))
        if any(a and not b for a, b in zip(over.getdata(), seen.getdata())):
            wrong.append(name)
    return wrong


def check_views():
    rooms = json.loads((ROOT.parent.parent / "src" / "shared" / "config" / "rooms.json").read_text(encoding="utf-8"))
    wrong, inks = [], set(PALETTE.values()) | set(park_ray.COLORS.values())
    for name, scenes in views.build().items():
        rim = views.RIMS.get(name)
        day = load("out/%s/%s.png" % ("park" if rim else "props", name))
        times, tones = (("day", *views.TIMES), set(park_ray.COLORS.values())) if rim else (views.TIMES, inks)
        if name in rooms["pieces"] and rooms["pieces"][name].get("views") != scenes:
            wrong.append("%s is not exported with its views" % name)
        if rooms["pieces"].get(name, {}).get("rim") != rim and name in rooms["pieces"]:
            wrong.append("%s is not exported with its rim" % name)
        if tuple(scenes) != times:
            wrong.append("%s has views for %s" % (name, list(scenes)))
        for time, (key, x, y) in scenes.items():
            over = load("out/views/%s.png" % key)
            under = day.crop((x, y, x + over.width, y + over.height))
            if any(a[3] and (b[3] != 255 or a[:3] not in tones) for a, b in zip(over.getdata(), under.getdata())):
                wrong.append("%s leaves the glass or the palette" % key)
            if rim:
                whole, hole = load("out/views/%s.png" % rim), day.copy()
                hole.paste((0, 0, 0, 0), (x, y), over.getchannel("A"))
                if hole.tobytes() != whole.tobytes():
                    wrong.append("%s does not fill the glass of %s" % (key, rim))
                whole.alpha_composite(over, (x, y))
                if time == "day" and whole.tobytes() != day.tobytes():
                    wrong.append("%s does not make up %s" % (key, name))
    check("every window has a sunrise, sunset and night view that stays on the glass", wrong)


def check_seasons():
    game = ROOT.parent.parent / "src" / "client" / "public" / "game"
    frames = json.loads((game / "hall.json").read_text(encoding="utf-8"))["frames"]
    looks, wrong = seasons.rules(), []
    if json.loads((game / "seasons.json").read_text(encoding="utf-8")) != looks:
        wrong.append("seasons.json is not exported")
    if set(looks) != {"spring", "summer", "autumn", "winter", "snow", "winter_snow"}:
        wrong.append("looks are %s" % sorted(looks))
    fixed = {"%02x%02x%02x" % rgb for rgb in PALETTE.values()}
    for look, rules in looks.items():
        for rule in rules:
            touched = [name for name in frames if re.search(rule["frames"], name)]
            if not touched:
                wrong.append("%s changes no picture for %s" % (look, rule["frames"]))
            if any(name.startswith("wall_") for name in touched):
                wrong += ["%s changes the indoor color %s" % (look, old) for old in set(rule.get("colors", {})) & fixed]
            wrong += ["%s paints %s" % (look, new) for new in rule.get("colors", {}).values() if new is not None and not re.fullmatch("[0-9a-f]{6}", new)]
    check("every season recolors park and window plants only, without touching indoor colors", wrong)


def check_trees():
    drawn = {tile["type"]: {q["name"]: q["value"] for q in tile["properties"]} for tile in json.loads((ROOT / "tiled" / "park.tsj").read_text(encoding="utf-8"))["tiles"]}
    wrong, looks = [], seasons.rules()
    for name, extra in drawn.items():
        kind = name.removeprefix("park_").rsplit("_", 1)[0]
        if kind in {key.rsplit("_", 1)[0] for key in park.trees.TREES} and ("leaves" in extra) != (kind != "pine"):
            wrong.append("%s %s its leaves" % (name, "keeps apart" if kind == "pine" else "does not keep apart"))
        if ("shadow" in extra) != (name.removeprefix("park_") in park.SHADED):
            wrong.append("%s %s a shadow" % (name, "casts" if "shadow" in extra else "lacks"))
        if "leaves" not in extra:
            continue
        parts = json.loads(extra["leaves"])
        whole = load("out/park/%s.png" % name)
        layers = {extra["trunk"]: load("out/park/%s.png" % extra["trunk"])}
        for part, x, y in parts:
            layers[part] = Image.new("RGBA", whole.size)
            layers[part].paste(load("out/park/%s.png" % part), (x, y))
        for look, rules in looks.items():
            shown = {part for part in layers if not any(rule.get("hidden") and re.search(rule["frames"], part) for rule in rules)}
            if shown != {extra["trunk"], name + ("_twigs" if look.startswith("winter") else "_leaves")}:
                wrong.append("%s shows %s in %s" % (name, sorted(shown), look))
            if any(sum(a > 0 for a in pixel) > 1 for pixel in zip(*(layers[part].getchannel("A").getdata() for part in shown))):
                wrong.append("%s overlaps itself in %s" % (name, look))
        put = layers[extra["trunk"]].copy()
        put.alpha_composite(layers[name + "_leaves"])
        if put.tobytes() != whole.tobytes():
            wrong.append("%s changes when its leaves are put back" % name)
    check("trees except pines drop their leaves only in winter, look whole otherwise and never overlap themselves", wrong)


def check_park(data, sets):
    wrong, tones = [], set(park_ray.COLORS.values())
    for path in sorted(park.OUT.glob("*.png")):
        img = Image.open(path).convert("RGBA")
        for _, (r, g, b, a) in img.getcolors(1 << 20):
            if a and (r, g, b) not in tones or a not in (0, 255):
                wrong.append("%s has %s" % (path.stem, (r, g, b, a)))
                break
    check("park pictures keep to the park palette and are never half clear", wrong)
    layers = {layer["name"]: layer for layer in data["layers"]}
    wide, room = data["width"], Room(data, sets)
    wrong = [] if list(layers) == list(park.ORDER) else ["layers are %s" % list(layers)]
    for i in range(wide * data["height"]):
        c, r = i % wide, i // wide
        if c < park.SIZE and r < park.SIZE and not layers["floor"]["data"][i] and not layers["water"]["data"][i]:
            wrong.append("nothing lies at %d,%d" % (c, r))
    check("the park is covered with ground or water", wrong)
    start = next(((o["x"] - 32, o["y"] + 17) for o in layers["furniture"]["objects"] for q in o.get("properties", []) if q["name"] == "to"), None)
    steps = room.walk(*start) if start else set()
    goals = {"the pavilion": (32, 32), "the north bridge": (32, 20), "the south bridge": (32, 44), "the south shore": (32, 53)}
    goals.update({"rest %d" % (n + 1): (c + 1.5, r + 1.5) for n, (c, r) in enumerate(park.RESTS)})
    goals.update({"the trail at %d" % turn: (32 + math.cos(math.radians(turn)) * park.LANE, 32 + math.sin(math.radians(turn)) * park.LANE) for turn in range(15, 360, 30)})
    wrong = ["cannot reach %s" % name for name, (c, r) in goals.items() if not any(abs(x - c * 32) < 14 and abs(y - r * 32) < 14 for x, y in steps)]
    check("a walk from the door reaches the trail, both bridges, the pavilion and every rest", wrong)
    wrong = ["left the park at %s" % (q,) for q in steps if not (0 < q[0] < park.SIZE * 32 and 0 < q[1] < park.SIZE * 32)]
    wrong += ["stands too close to the water at %s" % (q,) for q in steps if park.shore(q[0] / 32, q[1] / 32) > -0.3 and not (park.is_stage(q[0] // 32, q[1] // 32) or park.is_deck(q[0] // 32, q[1] // 32))]
    check("nobody walks out of the park or up against the water", wrong)
    boxes = [((x0 + x1) / 2, (y0 + y1) / 2, box) for name, box in room.things for x0, y0, x1, y1 in [box] if name in park.SEATS]
    wrong = ["the bench at %d, %d cannot be reached" % (x, y) for x, y, box in boxes if not any(touches(*q, box, NEAR) for q in steps)]
    check("every bench in the park can be walked up to", wrong or ([] if boxes else ["no benches"]))
    ring = [(name, math.hypot((x0 + x1) / 64 - park.MID, (y0 + y1) / 64 - park.MID)) for name, (x0, y0, x1, y1) in room.things]
    wrong = ["%s stands %.1f cells from the water" % (name, far - park.LAKE_R) for name, far in ring if 0.8 < far - park.LAKE_R < park.LANE + park.THICK - park.LAKE_R and not name.startswith("park_rail")]
    check("nothing stands between the lake and the far side of the trail", wrong)
    around = [(name, math.degrees(math.atan2((y0 + y1) / 64 - park.MID, (x0 + x1) / 64 - park.MID)) % 360, math.hypot((x0 + x1) / 64 - park.MID, (y0 + y1) / 64 - park.MID)) for name, (x0, y0, x1, y1) in room.things]
    turns = sorted(turn for name, turn, _ in around if name == "park_lamp")
    gaps = [(b - a) % 360 for a, b in zip(turns, turns[1:] + turns[:1])]
    check("the park keeps within the lights the screen can show at once", crowded())
    check("lit pictures stay inside the picture they light up", overlit())
    check("the lamps stand evenly around the trail", ["%.1f degrees apart" % gap for gap in gaps if abs(gap - 360 / park.LAMPS) > 0.5] + ["%d lamps" % len(turns)] * (len(turns) != park.LAMPS))
    step = 360 / park.LAMPS
    turns = sorted(turn for name, turn, far in around if name.startswith("park_bench") and abs(far - park.BENCH_R) < 0.5)
    want = [k * step for k in range(park.LAMPS) if k not in park.GAPS]
    check("a bench stands midway between the lamps wherever no path leaves the trail", [] if len(turns) == len(want) and all(abs(a - b) < 0.5 for a, b in zip(turns, want)) else ["benches at %s" % [round(t, 1) for t in turns]])
    yard = sorted((name, (x0 + x1) / 64 - park.MID) for name, (x0, y0, x1, y1) in room.things if name.startswith(("park_bush", "park_azalea")) and abs((y0 + y1) / 64 - park.OFFICE_R - 1.5) < 0.5 and abs((x0 + x1) / 64 - park.MID) < 6)
    kinds = {ref["firstgid"] + t["id"]: Path(t["image"]).stem for ref in data["tilesets"] for t in sets[ref["source"]]["tiles"] if "image" in t}
    wrong = []
    for o in layers["furniture"]["objects"]:
        name, c, r = kinds[o["gid"]], round(o["x"] / 32) - 1, round(o["y"] / 32) - 1
        under = kinds.get(layers["floor"]["data"][r * wide + c], "nothing")
        if name.startswith(("park_bush", "park_azalea")) and not under.startswith("park_grass"):
            wrong.append("%s at %d,%d stands on %s" % (name, c, r, under))
    check("shrubs only grow on grass", wrong)
    check("the shrubs by the front door mirror each other", [] if len(yard) == 2 * len(park.YARD) and all(any(n == m and abs(a + b) < 0.1 for m, b in yard) for n, a in yard) else ["shrubs at %s" % yard])


def placed(data, names):
    return [o for layer in data["layers"] for o in layer.get("objects", []) if o["name"] in names]


def shows(o, img, x, y):
    u = int(x // 1) - int((o["x"] - o["y"] - img.width / 2) // 1)
    v = int(y // 1) - int(((o["x"] + o["y"]) / 2 - img.height) // 1)
    return 0 <= u < img.width and 0 <= v < img.height and img.getpixel((u, v))[3] > 0


def check_travel(m, maps, sets):
    game = json.loads(SEATS.with_name("rooms.json").read_text(encoding="utf-8"))
    made, pieces = game["rooms"], game["pieces"]
    listed = {q["map_key"]: q["seat_ids"] for q in json.loads(SEATS.read_text(encoding="utf-8"))["maps"]}
    seats, places = {p["name"]: p for p in m["props"] if "seats" in p}, sittable(m)
    keys, wrong = {}, sorted(set(made) ^ {LOBBY, STUDY, CAFE, PARK})
    for key, room in made.items():
        wrong += ["%s and %s share a name" % (keys[room["name"]], key)] if room["name"] in keys else []
        keys[room["name"]] = key
    built = {key: Room(maps[key], sets) for key in made if key in maps}
    doors = [(key, thing) for key, room in made.items() for layer in room["layers"] for thing in layer["things"] if thing.get("to")]
    for key, door in doors:
        target, trip = keys.get(door["to"]), door.get("trip")
        if (trip or {}).get("room") != target:
            wrong.append("%s door to %s goes to %s" % (key, door["to"], trip and trip["room"]))
        elif trip:
            back = [(t["x"] + a, t["y"] + b, t["x"] + c, t["y"] + d) for k, t in doors if k == target and t["to"] == made[key]["name"] for a, b, c, d in pieces[t["piece"]]["bodies"]]
            if not built[target].free(trip["x"], trip["y"]) or not any(touches(trip["x"], trip["y"], box) for box in back):
                wrong.append("%s door to %s does not land in front of a door" % (key, door["to"]))
    check("every door to a drawn room lands in front of the door back", wrong or ([] if len(built) == 4 else ["rooms.json is stale"]))
    wrong = []
    for key, room in built.items():
        ids = [seat for layer in maps[key]["layers"] for o in layer.get("objects", []) if o["name"] in places for seat in seat_ids(o["id"], len(places[o["name"]]))]
        wrong += [] if listed.get(key) == sorted(ids, key=seat_order) else ["%s lists %d seats for %d places to sit" % (key, len(listed.get(key, [])), len(ids))]
    check("seats.json lists exactly the chairs of each drawn room", wrong + sorted(set(listed) ^ set(built)))

    for room, (title, count, tables) in SEATING.items():
        start = ENTRANCE if room == LOBBY else next(((thing["trip"]["x"], thing["trip"]["y"]) for key, thing in doors if key == LOBBY and thing.get("trip", {}).get("room") == room), None)
        chairs = placed(maps[room], seats)
        desks = [(o, load(p["file"])) for p in m["props"] if p["name"].startswith(tables) for o in placed(maps[room], {p["name"]})]
        steps = built[room].walk(*start) if start and room in built else set()
        sits = sum(len(seats[o["name"]]["seats"]) for o in chairs)
        wrong = [] if sits == count else ["%d chairs" % sits]
        for o in chairs:
            a, b, c, d = seats[o["name"]]["body"]
            box = (o["x"] + a, o["y"] + b, o["x"] + c, o["y"] + d)
            for seat in seats[o["name"]]["seats"]:
                x, y = o["x"] + seat["laptop"]["x"], o["y"] + seat["laptop"]["y"]
                if not any(shows(desk, img, x - y, (x + y) / 2 - 2) for desk, img in desks):
                    wrong.append("chair %d has no desk under its laptop" % o["id"])
            if not any(touches(*q, box, seats[o["name"]]["near"]) for q in steps):
                wrong.append("chair %d cannot be reached from the door" % o["id"])
        cols, rows = (maps[room]["width"] - 1) * 32, (maps[room]["height"] - 1) * 32
        wrong += ["reached %s" % (q,) for q in steps if not (0 < q[0] < cols and 0 < q[1] < rows)]
        check("the %s seats %d and every chair has a desk and a way in" % (title, count), wrong)


def check_laptops(m, props):
    catalog = json.loads((SEATS.parent / "items.json").read_text(encoding="utf-8"))
    items = {item["item_key"] for item in catalog["items"] if item["slot"] == "laptop"}
    wrong = sorted(items ^ {"laptop/" + kind for kind in LAPTOPS})
    wrong += sorted({item["name"] for item in m["laptops"]} ^ set(LAPTOPS))
    frames = {direction: laptop_frames(away, facing) for (facing, away), direction in FACES.items()}
    for p in m["props"]:
        for seat in p.get("seats", []):
            if seat["laptop"]["kinds"] != frames[seat["facing"]]:
                wrong.append(p["name"])
    check("laptop catalog and seat animations match every model", wrong)
    still = []
    for direction in ("NW", "NE"):
        for kind, stages in frames[direction].items():
            images = {props[key][1].tobytes() for key in stages["typing"] if key in props}
            if len(images) != 3:
                still.append("%s %s" % (kind, direction))
    check("each visible laptop screen has three different typing frames", still)


def check_fires(props):
    wrong = []
    sets = json.loads((ROOT / "tiled/tabletop.tsj").read_text(encoding="utf-8"))["tiles"]
    ids = {t["id"]: Path(t["image"]).stem for t in sets}
    played = {Path(t["image"]).stem: [ids[f["tileid"]] for f in t["animation"]] for t in sets if t.get("animation")}
    wrong += ["%s is not a fire" % n for n in set(played) - {n for names in FIRES.values() for n in names}]
    for name, names in FIRES.items():
        shots = [props[n][1] for n in names]
        if len({i.size for i in shots}) != 1 or len({i.tobytes() for i in shots}) != len(shots):
            wrong.append("%s frames differ in size or repeat" % name)
        wrong += ["%s does not play the whole loop" % n for k, n in enumerate(names) if played.get(n) != names[k:] + names[:k]]
        if name == "item_fire":
            continue
        hearth = props["hearth_" + name[-1]][1]
        left = hearth.width // 2 + (32 if name[-1] == "c" else -32) - shots[0].width // 2
        top = hearth.height - 16 - shots[0].height
        inside = {PALETTE[k] for k in ("OUT", "R0", "W1", "F1", "F2", "F3")}
        for n, img in zip(names, shots):
            px = img.load()
            spill = [(x, y) for x in range(img.width) for y in range(img.height) if px[x, y][3] and hearth.getpixel((left + x, top + y))[:3] not in inside]
            wrong += ["%s leaves the hearth at %s" % (n, spill[0])] if spill else []
        if not hearth.getpixel((left + shots[0].width // 2, hearth.height - 18))[3]:
            wrong.append("%s does not stand on the hearth" % name)
    check("fires loop through their frames and stay inside the hearth", wrong)


def main():
    m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    floor_sheet, wall_sheet = load(m["floor"]["file"]), load(m["walls"]["file"])
    props = {p["name"]: (p, load(p["file"])) for p in m["props"]}
    glows = {n for n in props if n.startswith("glow_")}
    floors = {t["name"]: tile_at(floor_sheet, m["floor"], t["id"]) for t in m["floor"]["tiles"]}
    walls = {t["name"]: (t, tile_at(wall_sheet, m["walls"], t["id"])) for t in m["walls"]["tiles"]}

    check("floor.png size and cells match manifest", sheet_problems(floor_sheet, m["floor"]))
    check("walls.png size and cells match manifest", sheet_problems(wall_sheet, m["walls"]))
    check("prop sizes match manifest", ("%s %s" % (n, i.size) for n, (p, i) in props.items() if i.size != (p["width"], p["height"])))
    on_disk = {f.name for f in (ROOT / "out/props").glob("*.png")}
    check("out/props and manifest list the same files", sorted(on_disk ^ {Path(p["file"]).name for p in m["props"]}))
    cut = ["%s differs" % n for n, (t, img) in walls.items() if load(t["file"]).tobytes() != img.tobytes()]
    cut += sorted({f.name for f in (ROOT / "out/walls").glob("*.png")} ^ {Path(t["file"]).name for t, _ in walls.values()})
    check("every wall piece has its own picture equal to the sheet", cut)
    missing = ["wall " + n for n in REQUIRED_WALLS ^ set(walls)] + ["prop " + n for n in set(REQUIRED_PROPS) ^ set(props)]
    missing += ["footprint " + n for n, (c, r) in REQUIRED_PROPS.items() if n in props and props[n][0]["footprint"] != {"c": c, "r": r}]
    check("every planned picture exists with its footprint", missing)

    images = [("floor", floor_sheet), ("walls", wall_sheet)] + [(n, i) for n, (p, i) in props.items() if n not in glows]
    images += [(c["name"], load(c["file"])) for c in m["characters"] + m["hairs"] + m["tops"] + m["bottoms"] + m["shoes"] + m["hats"] + m["glasses"]]
    images += [(h["name"] + " under a hat", load(h["hat_file"])) for h in m["hairs"]]
    bad, used = [], set()
    plants = set(park_ray.COLORS.values()) - set(PALETTE.values())
    for n, img in images:
        outside = plants if n.startswith(("wall_city_window_", "wall_cafe_window_")) else ()
        for _, (r, g, b, a) in img.getcolors(1 << 20):
            if a not in (0, 255):
                bad.append("%s alpha %d" % (n, a))
            if a and (r, g, b) not in outside:
                used.add((r, g, b))
    check("alpha is 0 or 255 (except glow overlays)", bad)
    soft = {n: {c for _, c in props[n][1].getcolors(1 << 20) if c[3]} for n in glows}
    check("glow overlays are only partly opaque", [n for n, cs in soft.items() if not cs or max(c[3] for c in cs) > 160])
    used |= {c[:3] for cs in soft.values() for c in cs}
    check("total colors %d <= 61" % len(used), [] if len(used) <= 61 else [len(used)])
    stray = {"#%02x%02x%02x" % c for c in used} - set(m["palette"])
    check("every color is in the manifest palette", sorted(stray) + ([] if m["palette"] == hexes() else ["palette differs from source"]))

    shape = []
    for n, t in floors.items():
        a = t.getchannel("A").load()
        shape += ["%s (%d,%d)" % (n, x, y) for y in range(32) for x in range(64) if (a[x, y] == 255) != in_diamond(x, y)]
    check("floor tiles are opaque inside the diamond and clear outside", shape)
    cover = {}
    for c in range(-2, 3):
        for r in range(-2, 3):
            for y in range(32):
                for x in range(64):
                    if in_diamond(x, y):
                        k = (x + (c - r) * 32, y + (c + r) * 16)
                        cover[k] = cover.get(k, 0) + 1
    check("neighbouring diamonds cover each pixel exactly once",
          ["%d,%d" % (x, y) for x in range(64) for y in range(32) if cover.get((x, y), 0) != 1])

    seam = []
    planks = [n for n in floors if n.startswith("plank")]
    stones = [n for n in floors if n.startswith("flagstone")]
    for n in planks:
        seam += ["%s %s" % (n, s) for s in SIDES if joint_line(floors[n], s) != joint_line(floors[planks[0]], s)]
        a, b = border(floors[n], "DR"), border(floors[planks[0]], "UL")
        if any(abs(luma(p) - luma(q)) > 24 for p, q in zip(a[1:], b[1:]) if PALETTE["T1"] not in (p, q)):
            seam.append("%s tone jumps on a shared board" % n)
    for n in stones:
        seam += ["%s %s" % (n, s) for s in ("UL", "UR") if border(floors[n], s) != border(floors[stones[0]], s)]
    check("plank and flagstone tiles share joint lines", seam)

    seam = []
    for n in floors:
        for kind in ("marble_white",):
            if n.startswith(kind):
                seam += ["%s %s" % (n, s) for s in ("UL", "UR") if border(floors[n], s) != border(floors[kind + "_a"], s)]
    check("white marble tiles share joint lines", seam)

    seam = []
    for group in ("carpet", "royal"):
        carpets = {tuple(t["connects"]): t["name"] for t in m["floor"]["tiles"] if t["group"] == group}
        seam += [] if len(carpets) == 16 else ["%d %s tiles" % (len(carpets), group)]
        for ca, na in carpets.items():
            for side in ("DR", "DL"):
                for cb, nb in carpets.items():
                    if side in ca and OPPOSITE[side] in cb and (group == "carpet" or all((s in ca) == (s in cb) for s in SIDES if s not in (side, OPPOSITE[side]))):
                        a, b = families(border(floors[na], side)), families(border(floors[nb], OPPOSITE[side]))
                        if not (follows(a, b) and follows(b, a)):
                            seam.append("%s -> %s across %s" % (na, nb, side))
            for side in SIDES:
                if (side in ca) != all(f == ("R" if group == "carpet" else "A") for f in families(border(floors[na], side))[5:11]):
                    seam.append("%s edge %s does not match connects" % (na, side))
    check("carpet tiles join on every connected side", seam)
    meta = m["floor"]["tiles"]
    check("emblem tiles rebuild one drawing",
          assemble(floors, meta, "emblem", 2, 2, lambda x, y, c, r: emblem_color(x + 32 + (c - r) * 32, y + (c + r) * 16)))
    check("crest tiles rebuild one drawing",
          assemble(floors, meta, "crest", CREST_C, CREST_R, crest_expect))
    check("rug tiles rebuild one drawing", assemble(floors, meta, "rug", 4, 3, rug_expect))

    gaps = []
    back = {n: v for n, v in walls.items() if v[0]["side"] in ("NW", "NE", "CORNER")}
    for n, (t, img) in back.items():
        a = img.getchannel("A").load()
        for k in range(32):
            for s in (("NW", "NE") if t["side"] == "CORNER" else (t["side"],)):
                x, top = 32 + k if s == "NE" else 31 - k, (k + 1) // 2
                gaps += ["%s (%d,%d)" % (n, x, y) for y in range(top, top + 96) if a[x, y] != 255]
    check("back walls are 96px high without holes", gaps)
    seam = []
    for side, dx, x in (("NE", 32, 63), ("NW", -32, 32)):
        names = [n for n, (t, _) in back.items() if t["side"] == side]
        for na in names:
            for nb in names:
                if "end" in na or style(na) != style(nb):
                    continue
                pair = Image.new("RGBA", (96, 144), (0, 0, 0, 0))
                left = 0 if side == "NE" else 32
                pair.alpha_composite(walls[na][1], (left, 0))
                pair.alpha_composite(walls[nb][1], (left + dx, 16))
                px = pair.load()
                rough = sum(abs(luma(px[x, y]) - luma(px[x + (1 if side == "NE" else -1), y])) > 46 for y in range(30, 102))
                if rough > 6:
                    seam.append("%s -> %s: %d rough rows" % (na, nb, rough))
    check("wall tiles join without visible breaks", seam)

    solid = {n: v for n, v in props.items() if n not in glows and v[0]["mount"] != "table"}
    check("prop width holds the footprint around the anchor",
          (n for n, (p, i) in solid.items() if i.width < 64 * max(p["footprint"].values())))
    anchor, outside = [], []
    for n, (p, img) in solid.items():
        a = img.getchannel("A").load()
        reach = 24 if n in KEEPERS else 10
        if p["mount"] == "floor" and "seats" not in p and not any(a[x, y] for x in range(img.width // 2 - 5, img.width // 2 + 5) for y in range(img.height - reach, img.height)):
            anchor.append(n)
        for x in range(img.width):
            lowest = img.height - abs(x + 0.5 - img.width / 2) / 2
            outside += ["%s (%d,%d)" % (n, x, y) for y in range(img.height) if a[x, y] and y + 0.5 > lowest + 1]
    check("opaque pixels near the anchor (W/2, H-1)", anchor)
    check("no prop pixel falls below its footprint edges", outside)

    cling = []
    for n, (p, img) in props.items():
        if (p["mount"] == "wall") != (n.rsplit("_", 1)[0] in MOUNTED):
            cling.append("%s mount %s" % (n, p["mount"]))
        if p["mount"] != "wall":
            continue
        a = img.getchannel("A").load()
        cells = max(p["footprint"].values())
        if img.height != 96 + 16 * (cells + 1) or p["collidable"]:
            cling.append("%s does not line up with the wall tile" % n)
        box = img.getbbox()
        if box[0] == 0 or box[1] == 0 or box[2] == img.width or box[3] == img.height:
            cling.append("%s is cut by its canvas %s" % (n, box))
        foot = 32 if p["facing"] == "r" else img.width - 33
        step = 1 if p["facing"] == "r" else -1
        for k in range(32 * cells):
            if any(a[foot + step * k, y] for y in range(0, (k + 1) // 2)):
                cling.append("%s rises above the wall top" % n)
                break
    check("wall objects are separate and fit the wall", cling)

    loose = []
    frames = {n for names in FIRES.values() for n in names}
    for n, (p, img) in props.items():
        if p["mount"] == "table" and n not in frames:
            a, half = img.getchannel("A").load(), img.width // 2
            x0, y0, x1, y1 = img.getbbox()
            if img.width % 2 or (y0, img.height - y1, min(x0, img.width - x1)) != (1, 1, 1):
                loose.append("%s margin is not one pixel: %s in %s" % (n, img.getbbox(), img.size))
            if not any(a[x, y] for x in range(half - 4, half + 4) for y in range(img.height - 4, img.height)):
                loose.append("%s does not touch its anchor" % n)
    check("tabletop items are trimmed and stand on their anchor", loose)
    check_laptops(m, props)
    check_fires(props)
    check_outlines(m, props)
    check_characters(m)
    dyes = {t for tones in CLOTH.values() for t in tones}
    check_worn(m, "hair", m["hairs"], TONES)
    check_worn(m, "hair_hat", [{**h, "file": h["hat_file"]} for h in m["hairs"]], TONES)
    check_worn(m, "top", m["tops"], dyes)
    check_worn(m, "bottom", m["bottoms"], dyes)
    check_worn(m, "shoe", m["shoes"], dyes, blank=(("N", "sit"),))
    check_worn(m, "hat", shared(m["hats"]), dyes)
    check_worn(m, "glasses", shared(m["glasses"]), dyes, shades=("sun", "goggles", "slim", "cinema", "heart", "shutter", "visor"),
               blank=("W", "NW", "N", "NE"), patches=("eyepatch",))
    check_vehicles(m)
    check_smoke(m)
    check_pets(m)
    check_tucked(m)
    check_dye()
    check_tiled(m)
    check_laid(m, floors)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
