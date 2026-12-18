import json
import sys
from pathlib import Path

from collision import outline
from iso import h2
from items import BOXED, foot

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tiled"
C, R = 18, 16
VERSION = {"tiledversion": "1.12.2", "version": "1.10"}
MOUNTS = (("wall_objects", "wall"), ("furniture", "floor"), ("tabletop", "table"), ("lights", "overlay"))
ROLES = {(7, 0, "wall_grand_board_r"): {"facility": "contest_board"}, (4, 0, "display_red_r"): {"facility": "recruitment_board"},
         (12, 0, "display_blue_r"): {"facility": "student_board"}, (8.5, 1, "receptionist"): {"facility": "reception"}}
TOPS = {"reception_desk": (128, 31), "hearth": (96, 54), "grand_table": (96, 25), "tea_table": (32, 23), "bookcase": (64, 94)}

WALL_OBJECTS = ((7, 0, "wall_grand_board_r"),)
FURNITURE = (
    (7, 2, "reception_desk_r"), (7, 1, "reception_wing_left"), (10, 1, "reception_wing_right"), (8.5, 1, "receptionist"),
    (4, 0, "display_red_r"), (12, 0, "display_blue_r"), (3, 0, "indoor_tree"), (14, 0, "indoor_tree"),
)
SETTING = {
    "reception_desk_r": (("books_blue", 8, 8), ("lamp", 26, 10), ("laptop", 48, 11), ("pen_cup", 70, 11), ("bell", 80, 19), ("paper", 92, 12),
                         ("vase", 112, 10)),
    "hearth_c": (("lamp", 10, 15), ("vase", 78, 15)),
    "grand_table_r": (("books_red", 8, 8), ("paper", 24, 14), ("lamp", 42, 11), ("laptop", 54, 10), ("pen_cup", 76, 9), ("cup", 82, 18)),
    "grand_table_c": (("vase", 10, 11), ("cup", 26, 18), ("fruit", 36, 11), ("lamp", 52, 11), ("cup", 66, 8), ("fruit", 74, 15)),
    "tea_table": (("cup", 9, 17), ("vase", 15, 10)),
}
LIGHTS = ((9, 1, "glow_lantern"),)
NAME = "로비"

STUDY = "열람실"
STUDY_C, STUDY_R = 12, 24
DESKS = (3, 8)
BAYS = (2, 6, 10, 14, 18)
DOOR = (5, 6)
STUDY_ROLES = {(DOOR[0], STUDY_R - 1, "front_glass_door_r"): {"to": NAME}}
STUDY_WALL_OBJECTS = (
    (0, 2, "wall_city_window_c"), (0, 10, "wall_city_window_c"), (0, 18, "wall_city_window_c"), (0, 12, "wall_clock_c"),
    (0, 4, "wall_uplight_c"), (0, 8, "wall_uplight_c"), (0, 16, "wall_uplight_c"), (0, 20, "wall_uplight_c"), (5, 0, "wall_canvas_r"),
)
STUDY_FURNITURE = (
    (0, 1, "indoor_tree"), (0, 6, "bookcase_c"), (0, 14, "bookcase_c"), (0, 23, "indoor_tree"),
    (1, 0, "locker_r"), (3, 0, "locker_r"), (7, 0, "water_purifier"), (11, 0, "planter"),
    (DOOR[0], 23, "front_glass_door_r"),
)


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
    for t, p in zip(tiles, props):
        if p.get("frames"):
            t["animation"] = [{"duration": p["ms"], "tileid": known[n]} for n in p["frames"]]
    tiles.sort(key=lambda t: t["id"])
    return dict(VERSION, type="tileset", name=name, columns=0, tilecount=len(tiles), margin=0, spacing=0,
                tilewidth=max(p["width"] for p in props), tileheight=max(p["height"] for p in props),
                objectalignment="center" if name == "lights" else "bottom", tiles=tiles)


class Map:
    def __init__(self, sets, cols, rows, title):
        self.w, self.h, self.title = cols + 1, rows + 1, title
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
        data = [0] * (self.w * self.h)
        for (c, r), tile in cells.items():
            data[r * self.w + c] = self.gid[tile]
        self.layers.append({"id": len(self.layers) + 1, "name": name, "type": "tilelayer", "x": 0, "y": 0, "width": self.w, "height": self.h,
                            "opacity": 1, "visible": True, "data": data})

    def objects(self, name, placed, order="topdown"):
        out = []
        for a, b, tile, *role in sorted(placed, key=lambda q: q[0] + q[1]) if order == "topdown" else placed:
            w, h = self.size[tile]
            out.append({"id": self.next, "name": tile, "type": "", "gid": self.gid[tile], "x": a, "y": b, "width": w, "height": h,
                        "rotation": 0, "visible": True, **({"properties": props_of(**role[0])} if role else {})})
            self.next += 1
        self.layers.append({"id": len(self.layers) + 1, "name": name, "type": "objectgroup", "x": 0, "y": 0, "opacity": 1, "visible": True,
                            "draworder": order, "objects": out})

    def data(self):
        return dict(VERSION, type="map", orientation="isometric", renderorder="right-down", infinite=False, compressionlevel=-1,
                    width=self.w, height=self.h, tilewidth=64, tileheight=32, backgroundcolor="#2e2e30", nextlayerid=len(self.layers) + 1,
                    nextobjectid=self.next, properties=props_of(name=self.title), tilesets=self.sets, layers=self.layers)


def is_hall(c):
    return 4 <= c <= 13


def ground():
    def stone(c, r):
        k = int(h2(c, r, 6) * 3)
        return "marble_white_" + "abcdefghi"[k + (3 * ((c + r + 1) % 2) if is_hall(c) else 6)]

    return {(c, r): stone(c, r) for r in range(R) for c in range(C)}


def walls():
    ne, nw = {3: "pilaster", 14: "pilaster", 17: "panel_end"}, {5: "pilaster", 15: "panel_end"}
    out = {(0, 0): "panel_corner"}
    out.update({(c, 0): ne.get(c, "panel_b" if c % 5 == 1 else "panel_a") + "_ne" for c in range(1, C)})
    out.update({(0, r): nw.get(r, "panel_b" if r % 5 == 4 else "panel_a") + "_nw" for r in range(1, R)})
    return out


def rails():
    out = {(c, R - 1): ("balustrade_post_sw" if c % 4 == 3 or c in (7, 10) else "balustrade_sw") for c in range(C - 1) if c not in (8, 9)}
    out.update({(C - 1, r): ("balustrade_post_se" if r % 4 == 3 else "balustrade_se") for r in range(R - 1)})
    out[C - 1, R - 1] = "balustrade_corner"
    return out


def footing(cols, rows):
    return {**{(c, rows): "footing_sw" for c in range(cols)}, **{(cols, r): "footing_se" for r in range(rows)}}


def standing(manifest, placed, roles=ROLES):
    cells = {p["name"]: p["footprint"] for p in manifest["props"]}
    return [((c + cells[n]["c"]) * 32, (r + cells[n]["r"]) * 32, n, *([roles[c, r, n]] if (c, r, n) in roles else [])) for c, r, n in placed]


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
        if n == "hearth_r":
            out.append((c * 32 + 64, r * 32 + 32, "hearth_fire_r"))
        if n == "hearth_c":
            out.append((c * 32 + 32, r * 32 + 64, "hearth_fire_c"))
    return out


def build_map(manifest, sets, dressed):
    m = Map(sets, C, R, NAME)
    m.tiles("floor", ground())
    m.tiles("floor_deco", {})
    m.tiles("footing", footing(C, R))
    m.tiles("walls", walls())
    m.objects("wall_objects", standing(manifest, WALL_OBJECTS) if dressed else [], "index")
    m.objects("furniture", standing(manifest, FURNITURE) if dressed else [])
    m.objects("tabletop", settings() if dressed else [])
    m.tiles("front_walls", rails())
    m.objects("lights", [(c * 32, r * 32, n) for c, r, n in LIGHTS] if dressed else [], "index")
    return m.data()


def is_bay(c, r):
    return BAYS[0] <= r < BAYS[-1] + 3 and any(abs(c - col) < 2 for col in DESKS)


def study_ground():
    def tile(c, r):
        k = int(h2(c, r, 6) * 3)
        return "felt_" + "abc"[k] if is_bay(c, r) else "marble_white_" + "abcdef"[k + 3 * ((c + r) % 2)]

    return {(c, r): tile(c, r) for r in range(STUDY_R) for c in range(STUDY_C)}


def study_walls():
    out = {(0, 0): "panel_corner"}
    out.update({(c, 0): ("pilaster" if c in (4, 7) else "panel_a" if c < STUDY_C - 1 else "panel_end") + "_ne" for c in range(1, STUDY_C)})
    out.update({(0, r): ("pilaster" if r in (5, 9, 13, 17, 21) else "panel_a" if r < STUDY_R - 1 else "panel_end") + "_nw" for r in range(1, STUDY_R)})
    return out


def study_rails():
    posts = (1, DOOR[0] - 1, DOOR[1] + 1, STUDY_C - 2)
    out = {(c, STUDY_R - 1): "balustrade_post_sw" if c in posts else "balustrade_sw" for c in range(STUDY_C - 1) if c not in DOOR}
    out.update({(STUDY_C - 1, r): "balustrade_post_se" if r % 4 == 3 else "balustrade_se" for r in range(STUDY_R - 1)})
    out[STUDY_C - 1, STUDY_R - 1] = "balustrade_corner"
    return out


def study_furniture():
    out = list(STUDY_FURNITURE)
    for col in DESKS:
        for r in BAYS:
            out.append((col, r, "reading_desk_c"))
            out += [(col - 1, r + k, "reading_chair_c") for k in range(3)]
            out += [(col + 1, r + k, "reading_chair_back_c") for k in range(3)]
        out += [(col - 1, r + 3, "long_planter_r") for r in BAYS[:-1]]
    return out


def build_study(manifest, sets):
    m = Map(sets, STUDY_C, STUDY_R, STUDY)
    m.tiles("floor", study_ground())
    m.tiles("floor_deco", {})
    m.tiles("footing", footing(STUDY_C, STUDY_R))
    m.tiles("walls", study_walls())
    m.objects("wall_objects", standing(manifest, STUDY_WALL_OBJECTS, STUDY_ROLES), "index")
    m.objects("furniture", standing(manifest, study_furniture(), STUDY_ROLES))
    m.objects("tabletop", [])
    m.tiles("front_walls", study_rails())
    m.objects("lights", [], "index")
    return m.data()


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    sets = {"floor": sheet_set("floor", manifest["floor"]), "walls": sheet_set("walls", manifest["walls"])}
    sets.update({name: image_set(name, [p for p in manifest["props"] if p["mount"] == mount]) for name, mount in MOUNTS})
    for name, data in sets.items():
        dump(OUT / (name + ".tsj"), data)
    plans = {"guild_hall_empty": lambda: build_map(manifest, sets, False), "guild_hall_example": lambda: build_map(manifest, sets, True),
             "reading_room": lambda: build_study(manifest, sets)}
    for name, build in plans.items():
        path = OUT / (name + ".tmj")
        if path.exists() and "--maps" not in sys.argv:
            print("kept %s" % path.name)
        else:
            dump(path, build())
            print("wrote %s" % path.name)


if __name__ == "__main__":
    main()
