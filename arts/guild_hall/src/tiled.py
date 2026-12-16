import json
import sys
from pathlib import Path

from collision import outline
from iso import h2
from items import BOXED, foot

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tiled"
C, R = 18, 16
W, H = C + 1, R + 1
VERSION = {"tiledversion": "1.12.2", "version": "1.10"}
STEPS = {"UL": (-1, 0), "UR": (0, -1), "DR": (1, 0), "DL": (0, 1)}
MOUNTS = (("wall_objects", "wall"), ("furniture", "floor"), ("tabletop", "table"), ("lights", "overlay"))
FACILITY = {(5, 0, "quest_board_r"): "recruitment_board", (11, 0, "quest_board_r"): "student_board", (0, 5, "wall_chart_c"): "contest_board",
            (13, 0, "weapon_rack_r"): "wardrobe"}
TOPS = {"bar_counter": (96, 31), "bar_counter_corner": (32, 31), "bar_shelf": (64, 84), "bookshelf": (64, 82), "desk": (64, 26),
        "long_table": (96, 25), "small_table": (32, 23), "fireplace": (96, 54)}

WALL_OBJECTS = (
    (0, 3, "glow_wall_c"), (0, 3, "wall_lantern_c"), (0, 5, "wall_chart_c"), (0, 7, "wall_banner_c"), (0, 11, "wall_window_c"),
    (0, 12, "glow_wall_c"), (0, 12, "wall_lantern_c"), (0, 13, "wall_door_c"), (3, 0, "glow_wall_r"), (3, 0, "wall_lantern_r"),
    (14, 0, "glow_wall_r"), (14, 0, "wall_lantern_r"), (15, 0, "wall_target_r"), (16, 0, "wall_window_r"),
)
FURNITURE = (
    (0, 0, "barrel"), (1, 0, "bar_shelf_r"), (0, 1, "bar_shelf_c"), (3, 0, "barrel"), (0, 3, "crate_stack"),
    (1, 4, "bar_counter_r"), (4, 1, "bar_counter_c"), (4, 4, "bar_counter_corner"), (3, 3, "innkeeper"),
    (1.6875, 5.4375, "stool"), (3, 5, "stool"), (5.4375, 1.6875, "stool"), (5, 3, "stool"), (6, 5, "guide_sign"),
    (5, 0, "quest_board_r"), (7, 0, "sack"), (8, 0, "fireplace_r"), (11, 0, "quest_board_r"), (13, 0, "weapon_rack_r"),
    (16, 2, "chest"), (14, 4, "desk_r"), (14.75, 5.25, "stool"), (0, 9, "bookshelf_c"), (1, 12, "barrel"),
    (4, 8, "long_table_c"), (3, 8, "bench_c"), (5, 9, "bench_c"), (12, 6, "bench_r"), (12, 7, "long_table_r"), (13, 8, "bench_r"),
    (12, 12, "bench_r"), (12, 13, "long_table_r"),
    (4, 13, "small_table"), (3, 13, "stool"), (4, 14, "stool"), (16, 10, "small_table"), (16, 11, "stool"),
    (16, 14, "barrel"), (15, 14, "sack"), (7, 13, "potted_plant"), (17, 6, "potted_plant"),
)
SETTING = {
    "bar_counter_r": (("paper", 8, 12), ("mug", 24, 21), ("ledger", 35, 12), ("inkwell", 60, 12), ("candle", 80, 9), ("mug", 84, 24)),
    "bar_counter_c": (("mug", 16, 24), ("candle", 20, 9), ("bottle_red", 40, 12), ("bottle_green", 46, 10), ("bread", 60, 17), ("beer", 75, 23),
                      ("beer", 84, 20)),
    "bar_counter_corner": (("bell", 22, 22),),
    "bar_shelf_c": (("keg", 7, 6), ("keg", 23, 6)), "bar_shelf_r": (("keg", 7, 6), ("keg", 23, 6)),
    "bookshelf_c": (("box", 9, 8), ("books_blue", 40, 7)),
    "desk_c": (("books_red", 8, 8), ("paper", 20, 14), ("paper", 36, 8), ("candle", 57, 11), ("mug", 51, 23)),
    "desk_r": (("books_red", 8, 8), ("paper", 20, 14), ("paper", 36, 8), ("candle", 57, 11), ("mug", 51, 23)),
    "long_table_c": (("beer", 20, 21), ("bread", 33, 11), ("paper", 46, 13), ("candle", 66, 14), ("mug", 78, 22)),
    "long_table_r": (("beer", 20, 21), ("bread", 33, 11), ("paper", 46, 13), ("candle", 66, 14), ("mug", 78, 22)),
    "small_table": (("beer", 10, 17), ("candle", 19, 12)),
    "fireplace_r": (("mug", 12, 13), ("mug", 20, 18), ("candle", 70, 19), ("book", 78, 15), ("bottle_green", 82, 10)),
}
LIGHTS = ((3.5, 1.2, "glow_lantern"), (1.2, 3.5, "glow_lantern"), (1.4, 6.5, "glow_lantern"), (1.4, 12.5, "glow_lantern"),
          (14.5, 1.4, "glow_lantern"), (9.5, 2.2, "glow_fire"), (4.5, 9.5, "glow_lantern"), (13.5, 7.5, "glow_lantern"),
          (13.5, 13.5, "glow_lantern"), (3.6, 3.6, "glow_lantern"))


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def props_of(**values):
    kinds = {bool: "bool", int: "int", float: "float", str: "string"}
    return [{"name": k, "type": kinds[type(v)], "value": v} for k, v in sorted(values.items())]


def kind_of(name):
    return name[:-2] if name[-2:] in ("_c", "_r") else name


def solid(bodies, w, h):
    objects = []
    for i, body in enumerate(bodies):
        pts = outline(body, w, h)
        x, y = pts[0]
        objects.append({"id": i + 1, "name": "body", "type": "", "x": x, "y": y, "width": 0, "height": 0, "rotation": 0, "visible": True,
                        "polygon": [{"x": a - x, "y": b - y} for a, b in pts]})
    return {"objectgroup": {"type": "objectgroup", "name": "", "draworder": "index", "x": 0, "y": 0, "opacity": 1, "visible": True,
                            "objects": objects}} if objects else {}


def sheet_set(name, spec):
    rows = -(-len(spec["tiles"]) // spec["columns"])
    tiles = []
    for t in spec["tiles"]:
        bodies = t.get("bodies", [])
        info = {"side": t["side"], "collides": bool(bodies)} if "side" in t else {"group": t["group"] or "base"}
        tiles.append({"id": t["id"], "type": t["name"], "properties": props_of(**info), **solid(bodies, spec["tile_width"], spec["tile_height"])})
    return dict(VERSION, type="tileset", name=name, image="../" + spec["file"], columns=spec["columns"], tilecount=rows * spec["columns"],
                tilewidth=spec["tile_width"], tileheight=spec["tile_height"], margin=0, spacing=0, objectalignment="bottom",
                imagewidth=spec["tile_width"] * spec["columns"], imageheight=spec["tile_height"] * rows, tiles=tiles)


def image_set(name, props):
    path = OUT / (name + ".tsj")
    known = {}
    if path.exists():
        known = {Path(t["image"]).stem: t["id"] for t in json.loads(path.read_text(encoding="utf-8"))["tiles"]}
    fresh = max(known.values(), default=-1) + 1
    tiles = []
    for p in props:
        room = dict(zip(("body_x", "body_y", "body_w", "body_h"), (*p["body"][:2], p["body"][2] - p["body"][0], p["body"][3] - p["body"][1]))) if p["body"] else {}
        if p["near"]:
            room["near"] = p["near"]
        if p["outline"]:
            room["outline"] = Path(p["outline"]).stem
        if p["name"] not in known:
            known[p["name"]] = fresh
            fresh += 1
        tiles.append({"id": known[p["name"]], "type": kind_of(p["name"]), "image": "../" + p["file"], "imagewidth": p["width"], "imageheight": p["height"],
                      "properties": props_of(facing=p["facing"] or "", collides=bool(p["body"]), cells_c=p["footprint"]["c"], cells_r=p["footprint"]["r"], **room),
                      **solid([p["body"]] if p["body"] else [], p["width"], p["height"])})
    tiles.sort(key=lambda t: t["id"])
    return dict(VERSION, type="tileset", name=name, columns=0, tilecount=len(tiles), margin=0, spacing=0,
                tilewidth=max(p["width"] for p in props), tileheight=max(p["height"] for p in props),
                objectalignment="center" if name == "lights" else "bottom", tiles=tiles)


class Map:
    def __init__(self, sets):
        self.sets, self.gid, self.size, first = [], {}, {}, 1
        for name, data in sets.items():
            self.sets.append({"firstgid": first, "source": name + ".tsj"})
            for t in data["tiles"]:
                key = Path(t["image"]).stem if "image" in t else t["type"]
                self.gid[key] = first + t["id"]
                self.size[key] = (t.get("imagewidth", data["tilewidth"]), t.get("imageheight", data["tileheight"]))
            first += max(t["id"] for t in data["tiles"]) + 1
        self.layers, self.next = [], 1

    def tiles(self, name, cells):
        data = [0] * (W * H)
        for (c, r), tile in cells.items():
            data[r * W + c] = self.gid[tile]
        self.layers.append({"id": len(self.layers) + 1, "name": name, "type": "tilelayer", "x": 0, "y": 0, "width": W, "height": H,
                            "opacity": 1, "visible": True, "data": data})

    def objects(self, name, placed, order="topdown"):
        out = []
        for a, b, tile, *role in sorted(placed, key=lambda q: q[0] + q[1]) if order == "topdown" else placed:
            w, h = self.size[tile]
            out.append({"id": self.next, "name": tile, "type": "", "gid": self.gid[tile], "x": a, "y": b, "width": w, "height": h,
                        "rotation": 0, "visible": True, **({"properties": props_of(facility=role[0])} if role else {})})
            self.next += 1
        self.layers.append({"id": len(self.layers) + 1, "name": name, "type": "objectgroup", "x": 0, "y": 0, "opacity": 1, "visible": True,
                            "draworder": order, "objects": out})

    def data(self):
        return dict(VERSION, type="map", orientation="isometric", renderorder="right-down", infinite=False, compressionlevel=-1,
                    width=W, height=H, tilewidth=64, tileheight=32, backgroundcolor="#2e2e30", nextlayerid=len(self.layers) + 1,
                    nextobjectid=self.next, tilesets=self.sets, layers=self.layers)


def planks():
    plain, odd = ("plank_a", "plank_b", "plank_c"), ("plank_worn", "plank_nailed", "plank_split", "plank_patched")
    out = {}
    for r in range(R):
        for c in range(C):
            k = h2(c, r, 6)
            out[c, r] = plain[int(k * 60) % 3] if k < 0.88 else odd[int(k * 400) % 4]
    return out


def decoration(carpets):
    runner = {(c, r) for c in (8, 9) for r in range(12, R)}
    out = {cell: carpets[frozenset(n for n, (a, b) in STEPS.items() if (cell[0] + a, cell[1] + b) in runner)] for cell in runner}
    out.update({(8 + c, 2 + r): "rug_c%dr%d" % (c, r) for c in range(4) for r in range(3)})
    out.update({(8 + c, 9 + r): "emblem_c%dr%d" % (c, r) for c in range(2) for r in range(2)})
    for c, r in [(c, r) for c in range(2) for r in (13, 14)] + [(c, r) for c in range(8, 12) for r in range(2)]:
        out[c, r] = "flagstone_a" if h2(c, r, 6) < 0.5 else "flagstone_b"
    return out


def walls():
    ne = {4: "post", 7: "post", 8: "wood_a", 12: "post", 16: "wood_a", 17: "end"}
    nw = {4: "post", 8: "post", 14: "wood_a", 15: "end"}
    out = {(0, 0): "corner"}
    out.update({(c, 0): ne.get(c, "wood_b" if c % 5 == 1 else "wood_a") + "_ne" for c in range(1, C)})
    out.update({(0, r): nw.get(r, "wood_b" if r % 5 == 4 else "wood_a") + "_nw" for r in range(1, R)})
    return out


def rails():
    out = {(c, R - 1): ("rail_post_sw" if c % 4 == 3 or c in (7, 10) else "rail_sw") for c in range(C - 1) if c not in (8, 9)}
    out.update({(C - 1, r): ("rail_post_se" if r % 4 == 3 else "rail_se") for r in range(R - 1)})
    out[C - 1, R - 1] = "rail_corner"
    return out


def standing(manifest, placed):
    cells = {p["name"]: p["footprint"] for p in manifest["props"]}
    return [((c + cells[n]["c"]) * 32, (r + cells[n]["r"]) * 32, n, *([FACILITY[c, r, n]] if (c, r, n) in FACILITY else [])) for c, r, n in placed]


def settings():
    out = []
    for c, r, n in FURNITURE:
        facing = n[-1] if n[-2:] in ("_c", "_r") else None
        for item, l, d in SETTING.get(n, ()):
            length, z = TOPS[kind_of(n)]
            a, b = foot("item_" + item, facing, length, l, d, z)
            full = "item_%s" % item + ("_" + (facing or "r") if "item_" + item in BOXED else "")
            x, y = round((c - r) * 32 + a - b), round((c + r) * 16 + (a + b) / 2)
            out.append((y + x / 2, y - x / 2, full))
        if n == "fireplace_r":
            out.append((c * 32 + 41.5, r * 32 + 16.5, "item_fire"))
    return out


def build_map(manifest, sets, dressed):
    m = Map(sets)
    carpets = {frozenset(t["connects"]): t["name"] for t in manifest["floor"]["tiles"] if t["group"] == "carpet"}
    m.tiles("floor", planks())
    m.tiles("floor_deco", decoration(carpets) if dressed else {})
    m.tiles("footing", {**{(c, R): "footing_sw" for c in range(C)}, **{(C, r): "footing_se" for r in range(R)}})
    m.tiles("walls", walls())
    m.objects("wall_objects", standing(manifest, WALL_OBJECTS) if dressed else [], "index")
    m.objects("furniture", standing(manifest, FURNITURE) if dressed else [])
    m.objects("tabletop", settings() if dressed else [])
    m.tiles("front_walls", rails())
    m.objects("lights", [(c * 32, r * 32, n) for c, r, n in LIGHTS] if dressed else [], "index")
    return m.data()


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    sets = {"floor": sheet_set("floor", manifest["floor"]), "walls": sheet_set("walls", manifest["walls"])}
    sets.update({name: image_set(name, [p for p in manifest["props"] if p["mount"] == mount]) for name, mount in MOUNTS})
    for name, data in sets.items():
        dump(OUT / (name + ".tsj"), data)
    for name, dressed in (("guild_hall_empty", False), ("guild_hall_example", True)):
        path = OUT / (name + ".tmj")
        if path.exists() and "--maps" not in sys.argv:
            print("kept %s" % path.name)
        else:
            dump(path, build_map(manifest, sets, dressed))
            print("wrote %s" % path.name)


if __name__ == "__main__":
    main()
