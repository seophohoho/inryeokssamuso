import json
import re
import sys
from pathlib import Path

from PIL import Image

from collision import HALF, Room, shapes, touches
from floor import emblem_color, plank_tone, rug_color
from hair import TONES, specks
from iso import in_diamond, texel
from palette import PALETTE, hexes
from wear import CLOTH

ROOT = Path(__file__).resolve().parent.parent
SIDES = ("UL", "UR", "DR", "DL")
OPPOSITE = {"UL": "DR", "DR": "UL", "UR": "DL", "DL": "UR"}
PAIRED = ("wood_a", "wood_b", "post", "end")
MOUNTED = {"wall_chart": 2, "wall_door": 2, "wall_window": 1, "wall_lantern": 1, "wall_banner": 1, "wall_shelf": 1, "wall_target": 1,
           "glow_wall": 1}
FRONT = {"rail_sw", "rail_se", "rail_post_sw", "rail_post_se", "rail_corner", "footing_sw", "footing_se"}
REQUIRED_WALLS = {"%s_%s" % (k, s) for k in PAIRED for s in ("nw", "ne")} | {"corner"} | FRONT
ONE, LONG = ("bar_counter_corner", "innkeeper", "guide_sign", "small_table", "stool", "pillar_wood", "potted_plant", "chest", "barrel",
             "crate_stack", "sack"), {"bar_counter": 3, "fireplace": 3, "long_table": 3, "bar_shelf": 2, "quest_board": 2, "bookshelf": 2,
                                     "desk": 2, "bench": 2, "weapon_rack": 2}
REQUIRED_PROPS = {n: (1, 1) for n in ONE}
REQUIRED_PROPS.update({n + "_c": (1, k) for n, k in {**LONG, **MOUNTED}.items()})
REQUIRED_PROPS.update({n + "_r": (k, 1) for n, k in {**LONG, **MOUNTED}.items()})
REQUIRED_PROPS.update({"glow_lantern": (0, 0), "glow_fire": (0, 0)})
REQUIRED_PROPS.update({"item_" + n: (0, 0) for n in ("mug", "beer", "bread", "candle", "bottle_green", "bottle_red", "inkwell", "bell", "fire")})
REQUIRED_PROPS.update({"item_%s_%s" % (n, f): (0, 0) for n in ("paper", "ledger", "book", "books_red", "books_blue", "box", "keg") for f in "cr"})
NAMES = {v: k for k, v in PALETTE.items()}
results = []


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


def check_outlines(m, props):
    wrong = sorted({f.name for f in (ROOT / "out/outlines").glob("*.png")} ^ {Path(p["outline"]).name for p in m["props"] if p["outline"]})
    for n, (p, img) in props.items():
        if bool(p["outline"]) == n.startswith("glow_"):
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
                if not box:
                    wrong.append(name + " is empty")
                    continue
                if min(box[0], box[1], w - box[2], h - box[3]) < 1 or box[2] - box[0] > 24 or box[3] - box[1] > 48:
                    wrong.append("%s does not fit the player size: %s" % (name, box))
                if max(c["anchor"]["x"] - box[0], box[2] - c["anchor"]["x"]) > 2 * c["body_half"]:
                    wrong.append("%s is wider than its body: %s" % (name, box))
                if not -1 <= box[3] - c["anchor"]["y"] <= 5:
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
                if key in seen:
                    wrong.append("%s equals %s" % (name, seen[key]))
                seen[key] = name
        planned = {"%s_%s" % (k, d) for k in ("idle", "walk") for d in c["directions"]}
        if set(c["animations"]) != planned:
            wrong.append("%s animations differ" % c["name"])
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
                if not box and d in blank:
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
                if d == "S" and h["name"] not in shades:
                    eyes = {(x, y) for y in range(18, 30) for x in range(18, 30) if b[x, y][:3] == PALETTE["OUT"] and b[x - 1, y][3] and b[x + 1, y][3]
                            and PALETTE["OUT"] not in (b[x - 1, y][:3], b[x + 1, y][:3])}
                    hidden = sum(sum(side(x) and not a[x, y] for x, y in eyes) < 2 for side in (lambda x: x < 24, lambda x: x >= 24))
                    if hidden != (h["name"] in patches):
                        wrong.append("%s hides %d eyes" % (name, hidden))
    check("%s sheets line up with the body and keep the eyes visible" % kind, wrong)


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
    check("tilesets point at real pictures of the right size", wrong)
    every = [t["name"] for t in m["floor"]["tiles"] + m["walls"]["tiles"] + m["props"]]
    check("every piece is in exactly one Tiled tileset", sorted(set(every) ^ set(seen)) + sorted(n for n in set(seen) if seen.count(n) > 1))

    maps, wrong = {n: json.loads((folder / ("guild_hall_%s.tmj" % n)).read_text(encoding="utf-8")) for n in ("empty", "example")}, []
    for n, data in maps.items():
        known = {s["firstgid"] + t["id"]: (s["source"], t) for s in data["tilesets"] for t in sets[s["source"]]["tiles"]}
        for layer in data["layers"]:
            used = [g for g in layer.get("data", []) if g] + [o["gid"] for o in layer.get("objects", [])]
            wrong += ["%s/%s uses unknown gid %d" % (n, layer["name"], g) for g in used if g not in known]
            for o in layer.get("objects", []):
                if not (-64 <= o["x"] <= data["width"] * 32 and -64 <= o["y"] <= data["height"] * 32):
                    wrong.append("%s/%s lies outside the map" % (n, o["name"]))
                if o["gid"] in known and Path(known[o["gid"]][1].get("image", o["name"])).stem != o["name"]:
                    wrong.append("%s/%s shows another picture" % (n, o["name"]))
    check("map cells and objects resolve to known pieces", wrong)
    empty, example = ({layer["name"]: layer for layer in maps[n]["layers"]} for n in ("empty", "example"))
    wrong = ["layers differ"] if list(empty) != list(example) else []
    wrong += ["empty map has things in " + n for n, v in empty.items() if v.get("objects") or n == "floor_deco" and any(v["data"])]
    wrong += ["room differs in " + n for n in ("floor", "footing", "walls", "front_walls") if empty[n]["data"] != example[n]["data"]]
    wrong += ["example has nothing in " + n for n, v in example.items() if v["type"] == "objectgroup" and not v["objects"]]
    check("empty and example maps share the room and differ only in contents", wrong)
    cells = {p["name"]: (p["footprint"]["c"] * 32, p["footprint"]["r"] * 32, p["width"], p["height"]) for p in m["props"]}
    spots, wrong = [], []
    for o in example["furniture"]["objects"]:
        fc, fr, w, h = cells[o["name"]]
        x, y = o["x"] - o["y"], (o["x"] + o["y"]) / 2
        spots.append((o["name"], o["x"] - fc, o["x"], o["y"] - fr, o["y"], (x - w / 2, y - h, x + w / 2, y)))
    for i, (n, a0, a1, b0, b1, s) in enumerate(spots):
        for k, c0, c1, d0, d1, t in spots[i + 1:]:
            if s[0] < t[2] and t[0] < s[2] and s[1] < t[3] and t[1] < s[3]:
                before, after = a1 <= c0 or b1 <= d0, c1 <= a0 or d1 <= b0
                if not before and not after:
                    wrong.append("%s and %s stand in the same place" % (n, k))
                elif before != after and (after and s[3] <= t[3] or before and s[3] >= t[3]):
                    wrong.append("%s and %s are drawn in the wrong order" % (n, k))
    check("example furniture does not collide and sorts by its anchor", wrong)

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
            if tuple(body) != (-c, -r, 0, 0):
                wrong.append("%s body is not its floor area" % n)
            if box[0] - p["width"] / 2 < -c or box[2] - p["width"] / 2 > r:
                wrong.append("%s is wider than its floor area" % n)
    check("collision shapes match and furniture blocks exactly its floor area", wrong)
    room = Room(maps["example"], sets)
    steps, met = room.walk(288, 480), {}
    for n, box in room.things:
        met.setdefault(n, []).append(any(touches(*q, box) for q in steps))
    must = ("quest_board_r", "wall_chart_c", "desk_r", "bookshelf_c", "fireplace_r", "wall_door_c", "wall_window_c", "wall_window_r", "wall_target_r",
            "wall_banner_c", "weapon_rack_r", "chest", "guide_sign", "bar_counter_c", "bar_counter_r", "bar_counter_corner")
    check("a player can walk in and bump into everything in front of the bar", [n for n in must if not all(met.get(n, [False]))])
    near = {p["name"]: p["near"] for p in m["props"]}
    keeper = next(box for n, box in room.things if n == "innkeeper")
    counter = [box for n, box in room.things if n.startswith("bar_counter")]
    silent = [q for q in steps if any(touches(*q, box) for box in counter) and not touches(*q, keeper, near["innkeeper"])]
    check("the innkeeper lights up wherever a player bumps into the bar", silent)
    check("the room does not leak", ["reached %s" % (q,) for q in steps if not (0 < q[0] < 576 and 0 < q[1] < 512)])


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
    for n, img in images:
        for _, (r, g, b, a) in img.getcolors(1 << 20):
            if a not in (0, 255):
                bad.append("%s alpha %d" % (n, a))
            if a:
                used.add((r, g, b))
    check("alpha is 0 or 255 (except glow overlays)", bad)
    soft = {n: {c for _, c in props[n][1].getcolors(1 << 20) if c[3]} for n in glows}
    check("glow overlays are only partly opaque", [n for n, cs in soft.items() if not cs or max(c[3] for c in cs) > 160])
    used |= {c[:3] for cs in soft.values() for c in cs}
    check("total colors %d <= 48" % len(used), [] if len(used) <= 48 else [len(used)])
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

    carpets = {tuple(t["connects"]): t["name"] for t in m["floor"]["tiles"] if t["group"] == "carpet"}
    seam = [] if len(carpets) == 16 else ["%d carpet tiles" % len(carpets)]
    for ca, na in carpets.items():
        for side in ("DR", "DL"):
            for cb, nb in carpets.items():
                if side in ca and OPPOSITE[side] in cb:
                    a, b = families(border(floors[na], side)), families(border(floors[nb], OPPOSITE[side]))
                    if not (follows(a, b) and follows(b, a)):
                        seam.append("%s -> %s across %s" % (na, nb, side))
        for side in SIDES:
            if (side in ca) != all(f == "R" for f in families(border(floors[na], side))[5:11]):
                seam.append("%s edge %s does not match connects" % (na, side))
    check("carpet tiles join on every connected side", seam)
    meta = m["floor"]["tiles"]
    check("emblem tiles rebuild one drawing",
          assemble(floors, meta, "emblem", 2, 2, lambda x, y, c, r: emblem_color(x + 32 + (c - r) * 32, y + (c + r) * 16)))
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
                if na.startswith("end"):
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
        reach = 24 if n == "innkeeper" else 10
        if p["mount"] == "floor" and not any(a[x, y] for x in range(img.width // 2 - 5, img.width // 2 + 5) for y in range(img.height - reach, img.height)):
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
    for n, (p, img) in props.items():
        if p["mount"] == "table":
            a, half = img.getchannel("A").load(), img.width // 2
            x0, y0, x1, y1 = img.getbbox()
            if img.width % 2 or (y0, img.height - y1, min(x0, img.width - x1)) != (1, 1, 1):
                loose.append("%s margin is not one pixel: %s in %s" % (n, img.getbbox(), img.size))
            if not any(a[x, y] for x in range(half - 4, half + 4) for y in range(img.height - 4, img.height)):
                loose.append("%s does not touch its anchor" % n)
    check("tabletop items are trimmed and stand on their anchor", loose)
    check_outlines(m, props)
    check_characters(m)
    dyes = {t for tones in CLOTH.values() for t in tones}
    check_worn(m, "hair", m["hairs"], TONES)
    check_worn(m, "hair_hat", [{**h, "file": h["hat_file"]} for h in m["hairs"]], TONES)
    check_worn(m, "top", m["tops"], dyes)
    check_worn(m, "bottom", m["bottoms"], dyes)
    check_worn(m, "shoe", m["shoes"], dyes)
    check_worn(m, "hat", shared(m["hats"]), dyes)
    check_worn(m, "glasses", shared(m["glasses"]), dyes, shades=("sun", "goggles"), blank=("W", "NW", "N", "NE"), patches=("eyepatch",))
    check_tucked(m)
    check_dye()
    check_tiled(m)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
