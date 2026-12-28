import json
import re
import shutil
from pathlib import Path

from PIL import Image

import clockwork
import drinks
import gacha_show
import hud
import modern_study
import panel
import park
import scout_show
import seasons
import views
import window

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
CLIENT = ROOT.parent.parent / "src" / "client" / "public" / "game"
SHOP = ROOT.parent.parent / "src" / "shared" / "config" / "items.json"
DRINKS = ROOT.parent.parent / "src" / "shared" / "config" / "drinks.json"
SEATS = ROOT.parent.parent / "src" / "shared" / "config" / "seats.json"
DYE = ROOT.parent.parent / "src" / "client" / "src" / "game" / "character" / "dye.ts"
REALTIME = ROOT.parent.parent / "src" / "shared" / "config" / "realtime.json"
ROOMS_FILE = SEATS.with_name("rooms.json")

ROOMS = ("guild_hall_example", "reading_room", "cafe", "park")
WIDE, GAP = 2048, 2
DOORSTEP = 2
FLIP, GID = 0x80000000, 0x1FFFFFFF
CROP = {"body": (8, 0, 32), "hair": (8, 1, 32), "hat": (8, 0, 32), "glasses": (8, 4, 32), "top": (8, 19, 32), "bottom": (8, 31, 32), "shoes": (16, 43, 16)}
LISTS = {"body": "characters", "hair": "hairs", "hat": "hats", "glasses": "glasses", "top": "tops", "bottom": "bottoms", "shoes": "shoes", "laptop": "laptops",
         "vehicle": "vehicles", "pet": "pets"}
THUMB = 32
PARKED = 64
PERCHED = 24
PARKED_FACING = "SE"
VIEWS = {"laptop": ("open", False), "laptop_screen": ("open_3", True)}
STANDS = {"hair": "cloth", "hat": "cloth", "glasses": "cloth", "top": "wood", "bottom": "wood", "shoes": "wood"}
STARTER = ("shoes", "bottom", "top", "hair")
OLD = {"frame", "planks", "paper", "paper_b", "paper_old", "nail", "mirror", "cubby", "cubby_hover", "cubby_on"}


def load(path):
    return Image.open(path).convert("RGBA")


def dump(name, data, path=None):
    (path or CLIENT / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def pack(name, pictures):
    spots, x, y, tall = {}, GAP, GAP, 0
    for key, img in sorted(pictures.items(), key=lambda kv: (-kv[1].height, -kv[1].width, kv[0])):
        if x + img.width + GAP > WIDE:
            x, y, tall = GAP, y + tall + GAP, 0
        spots[key] = (x, y)
        x += img.width + GAP
        tall = max(tall, img.height)
    used = max(spots[key][0] + img.width for key, img in pictures.items()) + GAP
    sheet = Image.new("RGBA", (used, y + tall + GAP), (0, 0, 0, 0))
    frames = {}
    for key, img in pictures.items():
        sheet.paste(img, spots[key])
        box = {"x": spots[key][0], "y": spots[key][1], "w": img.width, "h": img.height}
        size = {"w": img.width, "h": img.height}
        frames[key] = {"frame": box, "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, **size}, "sourceSize": size}
    sheet.save(CLIENT / (name + ".png"), optimize=True)
    dump(name, {"frames": frames, "meta": {"image": name + ".png", "size": {"w": sheet.width, "h": sheet.height}, "scale": "1"}})
    return sheet.size


def cells(path, w, h):
    sheet = load(path)
    return [sheet.crop((x, y, x + w, y + h)) for y in range(0, sheet.height, h) for x in range(0, sheet.width, w)]


def extras(item):
    return {p["name"]: p["value"] for p in item.get("properties", [])}


def bodies_of(tile, w, h):
    found = []
    for shape in tile.get("objectgroup", {}).get("objects", []):
        if "polygon" not in shape:
            continue
        spots = []
        for p in shape["polygon"]:
            side = (shape["x"] + p["x"] - w / 2) / 2
            down = shape["y"] + p["y"] - h
            spots.append((down + side, down - side))
        a, b = [s[0] for s in spots], [s[1] for s in spots]
        found.append([min(a), min(b), max(a), max(b)])
    return found


def crown(img):
    return img.getchannel("A").getbbox()[1] if img.getchannel("A").getbbox() else 0


def pieces_of(source, pictures):
    tiles = json.loads((ROOT / "tiled" / source).read_text(encoding="utf-8"))
    sheet = [] if "image" not in tiles else cells((ROOT / "tiled" / tiles["image"]).resolve(), tiles["tilewidth"], tiles["tileheight"])
    pieces = {}
    pictured = {tile["id"]: Path(tile["image"]).stem for tile in tiles.get("tiles", []) if "image" in tile}
    for tile in tiles.get("tiles", []):
        extra = extras(tile)
        if "image" in tile:
            key = Path(tile["image"]).stem
            name, img = key, load((ROOT / "tiled" / tile["image"]).resolve())
        else:
            key = "%s_%d" % (Path(tiles["image"]).stem, tile["id"])
            name, img = tile["type"], sheet[tile["id"]]
        pictures[key] = img
        outline = extra.get("outline")
        if outline:
            pictures[outline] = load(OUT / "outlines" / (outline + ".png"))
        lit = json.loads(extra.get("lit", "null"))
        if lit:
            pictures[lit[0]] = load((ROOT / "tiled" / tile["image"]).resolve().with_name(lit[0] + ".png"))
        leaves = json.loads(extra.get("leaves", "null"))
        if leaves:
            pictures.update({part: load((ROOT / "tiled" / tile["image"]).resolve().with_name(part + ".png")) for part in (extra["trunk"], *(name for name, *_ in leaves))})
        pieces[tile["id"]] = key, {
            "name": name, "w": img.width, "h": img.height, "centered": tiles.get("objectalignment") == "center",
            "outline": outline, "near": extra.get("near"), "crown": crown(img), "bodies": bodies_of(tile, img.width, img.height),
            **({"frames": [[pictured[f["tileid"]], f["duration"]] for f in tile["animation"]]} if tile.get("animation") else {}),
            **({"span": json.loads(extra["span"])} if "span" in extra else {}),
            **({"veil": True} if extra.get("veil") else {}),
            **({"lit": lit} if lit else {}),
            **({"shadow": True} if extra.get("shadow") else {}),
            **({"rim": extra["trunk"], "leaves": leaves} if leaves else {}),
            **({"light": json.loads(extra["light"])} if "light" in extra else {}),
        }
    return pieces


def whole(v):
    return int(v) if v == int(v) else v


def boxes_of(thing, pieces):
    x, y = thing["x"], thing["y"]
    return [(x + b, y + a, x + d, y + c) if thing.get("flip") else (x + a, y + b, x + c, y + d) for a, b, c, d in pieces[thing["piece"]]["bodies"]]


def doorstep(room, pieces, half, origin):
    things = [thing for layer in room["layers"] for thing in layer["things"]]
    solids = [box for thing in things for box in boxes_of(thing, pieces)]
    door = next((boxes_of(thing, pieces)[0] for thing in things if thing.get("to") == origin and pieces[thing["piece"]]["bodies"]), None)
    if not door:
        return None
    x0, y0, x1, y1 = door
    x, y, step = (x0 + x1) / 2, (y0 + y1) / 2, half + DOORSTEP
    sides = [(x1 + step, y, "SE"), (x0 - step, y, "NW")] if x1 - x0 < y1 - y0 else [(x, y1 + step, "SW"), (x, y0 - step, "NE")]

    def free(x, y):
        c, r = int(x // room["cell"]), int(y // room["cell"])
        if not (0 <= c < room["cols"] and 0 <= r < room["rows"] and room["ground"][r * room["cols"] + c]):
            return False
        return not any(a < x + half and c > x - half and b < y + half and d > y - half for a, b, c, d in solids)

    return next(({"x": whole(x), "y": whole(y), "facing": facing} for x, y, facing in sides if free(x, y)), None)


def link(rooms, pieces, half):
    keys = {}
    for key, room in rooms.items():
        if room["name"] in keys:
            raise SystemExit("%s and %s share the name %s" % (keys[room["name"]], key, room["name"]))
        keys[room["name"]] = key
    for key, room in rooms.items():
        for thing in (thing for layer in room["layers"] for thing in layer["things"] if thing.get("to") in keys):
            target = keys[thing["to"]]
            spot = None if target == key else doorstep(rooms[target], pieces, half, room["name"])
            if not spot:
                raise SystemExit("%s has a door to %s, but %s has no free door back to %s" % (key, thing["to"], target, room["name"]))
            thing["trip"] = {"room": target, **spot}


def seat_ids(number, count):
    return [str(number)] if count == 1 else ["%d-%d" % (number, k + 1) for k in range(count)]


def seat_order(seat):
    return tuple(int(part) for part in seat.split("-"))


def sittable(manifest):
    return {**{p["name"]: p["seats"] for p in manifest["props"] if "seats" in p}, **park.SEATS}


def export_rooms(manifest):
    pictures, pieces, rooms = {}, {}, {}
    scenes = views.build()
    seats = sittable(manifest)
    for room in ROOMS:
        tmj = json.loads((ROOT / "tiled" / (room + ".tmj")).read_text(encoding="utf-8"))
        cell = tmj["tileheight"]
        name = extras(tmj).get("name")
        if not name:
            raise SystemExit("%s.tmj has no name property" % room)
        known = {}
        for ref in tmj["tilesets"]:
            for n, (key, piece) in pieces_of(ref["source"], pictures).items():
                known[ref["firstgid"] + n] = key
                pieces[key] = piece
        layers = []
        for layer in tmj["layers"]:
            if not layer["visible"]:
                continue
            if layer["type"] == "tilelayer":
                spots = [(gid, (i % tmj["width"] + 1) * cell, (i // tmj["width"] + 1) * cell, {}, None) for i, gid in enumerate(layer["data"])]
            else:
                spots = [(o["gid"], o["x"], o["y"], extras(o), o["id"]) for o in layer["objects"] if o.get("gid") and o["visible"]]
            things = []
            for gid, x, y, props, number in spots:
                if gid:
                    thing = {"piece": known[gid & GID], "x": x, "y": y}
                    if gid >= FLIP:
                        thing["flip"] = True
                    if thing["piece"] in seats:
                        if number is None:
                            raise SystemExit("%s: %s must be an object, not a tile" % (room, thing["piece"]))
                        thing["seat_ids"] = seat_ids(number, len(seats[thing["piece"]]))
                    for key in ("facility", "to"):
                        if props.get(key):
                            thing[key] = props[key]
                    things.append(thing)
            layers.append({"name": layer["name"], "sorted": layer.get("draworder") == "topdown", "things": things})
        ground = next(layer["data"] for layer in tmj["layers"] if layer["name"] == "floor")
        rooms[room] = {"name": name, "cols": tmj["width"], "rows": tmj["height"], "cell": cell, **({"outdoor": True} if extras(tmj).get("outdoor") else {}), "ground": [int(gid > 0) for gid in ground], "layers": layers}
    used = {thing["piece"] for room in rooms.values() for layer in room["layers"] for thing in layer["things"]}
    pieces = {key: {**piece, **({"seats": seats[key]} if key in seats else {}), **({"views": scenes[key]} if key in scenes else {}), **({"rim": views.RIMS[key]} if key in views.RIMS else {})} for key, piece in pieces.items() if key in used}
    keep = {key for key in used if "leaves" not in pieces[key]} | {piece["outline"] for piece in pieces.values() if piece["outline"]}
    keep |= {part for piece in pieces.values() if "leaves" in piece for part in (piece["rim"], *(name for name, *_ in piece["leaves"]))}
    keep |= {piece["lit"][0] for piece in pieces.values() if "lit" in piece}
    seen = {name for piece in pieces.values() for name, _, _ in piece.get("views", {}).values()} | {rim for key, rim in views.RIMS.items() if key in pieces}
    pictures.update({name: load(views.OUT / (name + ".png")) for name in seen})
    keep |= seen
    keep |= {key for piece in pieces.values() for key, _ in piece.get("frames", [])}
    keep |= {key for piece in pieces.values() for seat in piece.get("seats", []) if "laptop" in seat for frames in seat["laptop"]["kinds"].values() for stage in ("opening", "typing") for key in frames[stage]}
    half = manifest["characters"][0]["body_half"]
    link(rooms, pieces, half)
    dump("rooms", {"half": half, "pieces": pieces, "rooms": rooms}, ROOMS_FILE)
    listed = [{"map_key": key, "seat_ids": sorted((seat for layer in room["layers"] for thing in layer["things"] for seat in thing.get("seat_ids", [])), key=seat_order)}
              for key, room in rooms.items()]
    SEATS.write_text(json.dumps({"maps": listed}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return pack("hall", {key: img for key, img in pictures.items() if key in keep})


def stem(path):
    return path.removeprefix("out/").removesuffix(".png")


def export_closet(manifest):
    shape = manifest["characters"][0]
    smoke = manifest["ride"]["smoke"]
    ride = {**manifest["ride"], "smoke": {**smoke, "file": stem(smoke["file"])}}
    closet = {
        "shape": {"frame_width": shape["frame_width"], "frame_height": shape["frame_height"], "anchor": shape["anchor"], "directions": shape["directions"],
                  "animations": shape["animations"], "half": shape["body_half"], "ride": ride, "steed": manifest["steed"], "pet": manifest["pet"]},
        "items": {},
    }
    bodies = [c["name"] for c in manifest["characters"]]
    for slot, name in LISTS.items():
        closet["items"][slot] = [{
            "name": item["name"],
            "bodies": [item["name"]] if slot == "body" else item.get("bodies") or [item["body"]],
            **{key: stem(item[key]) for key in ("file", "hat_file") if key in item},
            **{key: item[key] for key in ("lift", "pose", "steed", "slim", "mid", "smoke", "hooves", "shadow") if key in item},
        } for item in manifest[name]]
    folder = CLIENT / "characters"
    shutil.rmtree(folder, ignore_errors=True)
    for items in closet["items"].values():
        for item in items:
            for key in ("file", "hat_file"):
                if key in item:
                    target = CLIENT / (item[key] + ".png")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(OUT / (item[key] + ".png"), target)
    target = CLIENT / (ride["smoke"]["file"] + ".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / smoke["file"], target)
    dump("closet", closet)
    check_shop(closet["items"])
    check_paint(ride["paint"])
    check_rides(closet["items"]["vehicle"])

    def cut(img, slot):
        x, y, size = CROP[slot]
        return img.crop((x, y, x + size, y + size))

    def centered(img, side=THUMB):
        out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        out.alpha_composite(img, ((side - img.width) // 2, (side - img.height) // 2))
        return out

    def parked(img, steed):
        cut = manifest["steed" if steed else "ride"]
        w, h = cut["frame_width"], cut["frame_height"]
        top = manifest["ride"]["directions"].index(PARKED_FACING) * h
        car = img.crop((0, top, w, top + h))
        car.alpha_composite(img.crop((w, top, w * 2, top + h)))
        return centered(car.crop(car.getbbox()), PARKED)

    def perched(img):
        w, h = manifest["pet"]["frame_width"], manifest["pet"]["frame_height"]
        top = manifest["pet"]["directions"].index(PARKED_FACING) * h
        pet = img.crop((0, top, w, top + h))
        return centered(pet.crop(pet.getbbox()), PERCHED)

    shelf, hairs, cars = {}, {}, {}
    for item in closet["items"]["laptop"]:
        for view, (stage, away) in VIEWS.items():
            shelf["%s/%s" % (view, item["name"])] = centered(load(OUT / "props" / (modern_study.laptop_name(item["name"], stage, away, "c") + ".png")))
    for slot, items in closet["items"].items():
        for item in items:
            if "file" not in item:
                continue
            img = load(OUT / (item["file"] + ".png"))
            if slot == "vehicle":
                cars["%s/%s" % (slot, item["name"])] = parked(img, item["steed"])
                continue
            if slot == "pet":
                shelf["%s/%s" % (slot, item["name"])] = perched(img)
                continue
            if slot == "body":
                for part in STARTER:
                    first = next(i for i in closet["items"][part] if item["name"] in i["bodies"])
                    img.alpha_composite(load(OUT / (first["file"] + ".png")))
            (hairs if slot == "hair" else shelf)["%s/%s" % (slot, item["name"])] = cut(img, slot)
    for slot, stuff in STANDS.items():
        for body in bodies:
            shelf["stand/%s/%s" % (slot, body)] = cut(load(OUT / "ui" / ("%s_%s.png" % (stuff, body))), slot)
    return pack("shelf", shelf), pack("shelf_hair", hairs), pack("shelf_vehicle", cars)


def check_shop(closet):
    sold = {item["item_key"]: item["avatar_keys"] for item in json.loads(SHOP.read_text(encoding="utf-8"))["items"]}
    drawn = {"%s/%s" % (slot, item["name"]): item["bodies"] for slot, items in closet.items() if slot != "body" for item in items}
    wrong = sorted(key for key in sold.keys() | drawn.keys() if sold.get(key) != drawn.get(key))
    if wrong:
        raise SystemExit("items.json does not match the clothes: " + ", ".join(wrong))


def check_drinks():
    sold = {"drink_" + drink["drink_key"] for drink in json.loads(DRINKS.read_text(encoding="utf-8"))["drinks"]}
    drawn = {path.stem for path in (OUT / "drinks").glob("*.png")}
    if sold != drawn:
        raise SystemExit("drinks.json does not match the drink pictures: " + ", ".join(sorted(sold ^ drawn)))


def check_rides(vehicles):
    rules = json.loads(REALTIME.read_text(encoding="utf-8"))
    paced = sorted(rules["ride_speeds_px_per_s"])
    for size in ("slim", "mid"):
        listed, drawn = rules["ride_%s_vehicles" % size], [item["name"] for item in vehicles if item[size]]
        if sorted(listed) != sorted(drawn):
            raise SystemExit("realtime.json does not list the %s vehicles: %s is not %s" % (size, listed, drawn))
    if paced != sorted(item["name"] for item in vehicles):
        raise SystemExit("realtime.json does not give every vehicle a speed: %s" % paced)


def check_paint(inks):
    found = re.search(r'PAINT = stepped\(\[([^\]]*)\], "(#[0-9a-f]{6})"\)', DYE.read_text(encoding="utf-8"))
    dyed = (re.findall(r"#[0-9a-f]{6}", found.group(1)), found.group(2)) if found else None
    if dyed != (inks, inks[-1]):
        raise SystemExit("dye.ts does not dye the vehicle paint: %s is not %s" % (dyed, (inks, inks[-1])))


def export_ui():
    check_drinks()
    stands = {"%s_%s" % (stuff, body) for stuff in ("wood", "cloth") for body in ("base", "base_female")}
    pictures = {path.stem: load(path) for folder in ("ui", "hud", "window", "drinks", "clockwork") for path in sorted((OUT / folder).glob("*.png")) if path.stem not in stands | OLD}
    return pack("ui", pictures)


def main():
    window.build()
    panel.build()
    hud.build()
    drinks.build()
    clockwork.build()
    CLIENT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    print("hall", export_rooms(manifest))
    dump("seasons", seasons.rules())
    print("shelf", export_closet(manifest))
    print("ui", export_ui())
    print(gacha_show.NAME, gacha_show.export(pack, dump, CLIENT))
    print(scout_show.NAME, scout_show.export(pack, dump, CLIENT))


if __name__ == "__main__":
    main()
