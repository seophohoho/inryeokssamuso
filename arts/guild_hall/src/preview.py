import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from collision import Room, touches
from palette import PALETTE

ROOT = Path(__file__).resolve().parent.parent
BACK = (46, 46, 48, 255)
SHEET = PALETTE["S1"] + (255,)
INK = PALETTE["P3"]
ENTRANCE = (288, 480)
M = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))


def load(rel):
    return Image.open(ROOT / rel).convert("RGBA")


def zoom(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def sheet(spec, k, gap):
    src = load(spec["file"])
    w, h, n = spec["tile_width"], spec["tile_height"], spec["columns"]
    rows, label = src.height // h, 5
    out = Image.new("RGBA", (n * (w + gap) + gap, rows * (h + gap + label) + gap), SHEET)
    for t in spec["tiles"]:
        i = t["id"]
        tile = src.crop((i % n * w, i // n * h, i % n * w + w, i // n * h + h))
        out.alpha_composite(tile, (gap + i % n * (w + gap), gap + i // n * (h + gap + label)))
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for t in spec["tiles"]:
        i = t["id"]
        d.text(((gap + i % n * (w + gap)) * k, (gap + i // n * (h + gap + label) + h) * k + 2), "%d %s" % (i, t["name"]), fill=INK)
    return out


def lit(p):
    img = load(p["file"])
    img.alpha_composite(load(p["outline"]))
    return img


def props_sheet(k, lined=False):
    items = [(p, lit(p) if lined else load(p["file"])) for p in M["props"] if p["outline"] or not lined]
    rows, row, w = [], [], 0
    for p, img in items:
        slot = max(img.width, 52) + 12
        if w + slot > 632 and row:
            rows.append(row)
            row, w = [], 0
        row.append((p, img))
        w += slot
    rows.append(row)
    H = sum(max(i.height for _, i in r) + 16 for r in rows) + 8
    out = Image.new("RGBA", (640, H), SHEET)
    labels, y = [], 4
    for r in rows:
        h, x = max(i.height for _, i in r), 8
        for p, img in r:
            out.alpha_composite(img, (x, y + h - img.height))
            labels.append((x, y + h + 2, "%s %dx%d" % (p["name"], p["footprint"]["c"], p["footprint"]["r"])))
            x += max(img.width, 52) + 12
        y += h + 16
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for x, y, s in labels:
        d.text((x * k, y * k), s, fill=INK)
    return out


def cell(ch, sheet, j, i):
    w, h = ch["frame_width"], ch["frame_height"]
    return sheet.crop((i * w, j * h, i * w + w, j * h + h))


def character_sheet(ch, k):
    src, w, h = load(ch["file"]), ch["frame_width"], ch["frame_height"]
    out = Image.new("RGBA", (w * len(ch["directions"]) + 40, (h + 2) * len(ch["frames"]) + 12), SHEET)
    for j in range(len(ch["directions"])):
        for i in range(len(ch["frames"])):
            out.alpha_composite(cell(ch, src, j, i), (40 + j * w, 10 + i * (h + 2)))
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for j, n in enumerate(ch["directions"]):
        d.text(((40 + j * w + w // 2 - 2) * k, 3 * k), n, fill=INK)
    for i, n in enumerate(ch["frames"]):
        d.text((4 * k, (10 + i * (h + 2) + h // 2) * k), n, fill=INK)
    return out


def walk_gif(ch, k, path):
    src, w, h, n = load(ch["file"]), ch["frame_width"], ch["frame_height"], ch["columns"]
    walks = [ch["animations"]["walk_" + d] for d in ch["directions"]]
    shots = []
    for t in range(len(walks[0]["frames"])):
        out = Image.new("RGBA", (w * 4, h * 2), SHEET)
        for j, a in enumerate(walks):
            f = a["frames"][t]
            out.alpha_composite(cell(ch, src, f // n, f % n), (j % 4 * w, j // 4 * h))
        shots.append(zoom(out, k).convert("RGB").quantize(64, dither=Image.Dither.NONE))
    shots[0].save(path, save_all=True, append_images=shots[1:], duration=1000 // walks[0]["fps"], loop=0)


def wearing(ch, j, i, *items):
    out = cell(ch, load(ch["file"]), j, i)
    for item in items:
        out.alpha_composite(cell(ch, load(item["file"]), j, i))
    return out


def worn_sheet(items, ch, k, tall, i=0, dress=lambda n, item: (item,)):
    w, left = 34, 46
    out = Image.new("RGBA", (w * len(ch["directions"]) + left, tall * len(items) + 10), SHEET)
    for r, item in enumerate(items):
        for j in range(len(ch["directions"])):
            out.alpha_composite(wearing(ch, j, i, *dress(r, item)).crop((7, 0, 7 + w, tall)), (left + j * w, 10 + r * tall))
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for j, n in enumerate(ch["directions"]):
        d.text(((left + j * w + w // 2 - 1) * k, 3 * k), n, fill=INK)
    for r, item in enumerate(items):
        d.text((3 * k, (10 + r * tall + tall // 2) * k), item["name"], fill=INK)
    return out


def worn_gif(outfits, ch, k, path):
    w, h, n = ch["frame_width"], ch["frame_height"], ch["columns"]
    shots = []
    for d in ("S", "SW", "W", "NW", "N", "NE", "E", "SE"):
        for f in ch["animations"]["walk_" + d]["frames"]:
            out = Image.new("RGBA", (w * 5, h * -(-len(outfits) // 5)), SHEET)
            for q, items in enumerate(outfits):
                out.alpha_composite(wearing(ch, f // n, f % n, *items), (q % 5 * w, q // 5 * h))
            shots.append(zoom(out, k).convert("RGB").quantize(64, dither=Image.Dither.NONE))
    shots[0].save(path, save_all=True, append_images=shots[1:], duration=1000 // ch["animations"]["walk_S"]["fps"], loop=0)


def palette_sheet():
    groups = {}
    for n, c in PALETTE.items():
        groups.setdefault("O" if n == "OUT" else n[0], []).append((n, c))
    size = 56
    out = Image.new("RGBA", (size * max(len(g) for g in groups.values()), size * len(groups)), BACK)
    d = ImageDraw.Draw(out)
    for j, g in enumerate(groups.values()):
        for i, (n, c) in enumerate(g):
            d.rectangle((i * size, j * size, i * size + size - 1, j * size + size - 1), fill=c + (255,))
            ink = PALETTE["OUT"] if sum(c) > 330 else PALETTE["P3"]
            d.text((i * size + 4, j * size + 4), n, fill=ink)
            d.text((i * size + 4, j * size + 40), "%02x%02x%02x" % c, fill=ink)
    return out


def tileset(entry):
    data = json.loads((ROOT / "tiled" / entry["source"]).read_text(encoding="utf-8"))
    out, first = {}, entry["firstgid"]
    if "image" in data:
        src, w, h = load("tiled/" + data["image"]), data["tilewidth"], data["tileheight"]
        for t in data["tiles"]:
            x, y = t["id"] % data["columns"] * w, t["id"] // data["columns"] * h
            out[first + t["id"]] = (src.crop((x, y, x + w, y + h)), data["objectalignment"])
    else:
        for t in data["tiles"]:
            out[first + t["id"]] = (load("tiled/" + t["image"]), data["objectalignment"])
    return out


def render(name, pad=28, top=112, under=None):
    m = json.loads((ROOT / "tiled" / (name + ".tmj")).read_text(encoding="utf-8"))
    art = {}
    for entry in m["tilesets"]:
        art.update(tileset(entry))
    w, h = m["width"], m["height"]
    ox, oy = h * 32 + pad, top + pad
    out = Image.new("RGBA", ((w + h) * 32 + pad * 2, (w + h) * 16 + oy + pad), BACK)

    def stamp(gid, x, y, center=False):
        img = art[gid][0]
        layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
        layer.paste(img, (math.floor(x - img.width / 2), math.floor(y - (img.height / 2 if center else img.height))))
        out.alpha_composite(layer)

    for layer in m["layers"]:
        if layer["name"] == "wall_objects" and under:
            out.alpha_composite(under(m, out.size, ox, oy))
        if layer["type"] == "tilelayer":
            for i, gid in enumerate(layer["data"]):
                if gid:
                    c, r = i % w, i // w
                    stamp(gid, ox + (c - r) * 32, oy + (c + r + 2) * 16)
        else:
            spots = [(ox + o["x"] - o["y"], oy + (o["x"] + o["y"]) / 2, o["gid"]) for o in layer["objects"]]
            for x, y, gid in sorted(spots, key=lambda q: q[1]) if layer["draworder"] == "topdown" else spots:
                stamp(gid, x, y, art[gid][1] == "center")
    return out


def collision_layer(m, size, ox, oy):
    sets = {e["source"]: json.loads((ROOT / "tiled" / e["source"]).read_text(encoding="utf-8")) for e in m["tilesets"]}
    room = Room(m, sets)
    bumps = {q for q in room.walk(*ENTRANCE) if any(touches(*q, box) for _, box in room.things)}
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    px = img.load()
    for y in range(size[1]):
        for x in range(size[0]):
            t, d = y + 0.5 - oy, (x + 0.5 - ox) / 2
            a, b = t + d, t - d
            if any(x0 <= a < x1 and y0 <= b < y1 for x0, y0, x1, y1 in room.solid):
                px[x, y] = (210, 60, 50, 150)
            elif (round(a / 4) * 4, round(b / 4) * 4) in bumps:
                px[x, y] = (80, 220, 130, 190)
    return img


def main():
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    sheet(M["floor"], 4, 4).save(out / "floor_sheet_4x.png")
    sheet(M["walls"], 4, 4).save(out / "walls_sheet_4x.png")
    props_sheet(3).save(out / "props_sheet_3x.png")
    props_sheet(3, True).save(out / "outlines_sheet_3x.png")
    for ch in M["characters"]:
        character_sheet(ch, 4).save(out / ("character_%s_4x.png" % ch["name"]))
        walk_gif(ch, 5, out / ("character_%s_walk.gif" % ch["name"]))
    for ch in M["characters"]:
        hairs, tops, bottoms, shoes = ([q for q in M[kind] if q["body"] == ch["name"]] for kind in ("hairs", "tops", "bottoms", "shoes"))
        who = hairs[0]["name"].split("_")[0]
        worn_sheet(hairs, ch, 6, 50).save(out / ("hair_%s_6x.png" % who))
        worn_gif([(q,) for q in hairs], ch, 4, out / ("hair_%s_walk.gif" % who))
        worn_sheet(tops, ch, 6, 62).save(out / ("top_%s_6x.png" % who))
        worn_gif([(q, hairs[n % len(hairs)]) for n, q in enumerate(tops)], ch, 4, out / ("top_%s_walk.gif" % who))
        plain = [q for q in tops if q["name"] in ("male_tee", "female_croptee")]
        worn_sheet(bottoms, ch, 6, 62, dress=lambda n, q: (q, *plain)).save(out / ("bottom_%s_6x.png" % who))
        worn_gif([(q, tops[n % len(tops)], hairs[n % len(hairs)]) for n, q in enumerate(bottoms)], ch, 4, out / ("bottom_%s_walk.gif" % who))
        short = [q for q in bottoms if q["name"].endswith("_shorts")]
        worn_sheet(shoes, ch, 6, 62, dress=lambda n, q: (q, *short, *plain)).save(out / ("shoe_%s_6x.png" % who))
        worn_gif([(q, (short + bottoms)[n % len(bottoms)], tops[n % len(tops)], hairs[n % len(hairs)]) for n, q in enumerate(shoes)], ch, 4, out / ("shoe_%s_walk.gif" % who))
        capped = lambda n, hat: ({"file": hairs[n % len(hairs)]["hat_file"]}, hat)
        worn_sheet(M["hats"], ch, 6, 44, dress=lambda n, q: (*plain, *capped(n, q))).save(out / ("hat_%s_6x.png" % who))
        worn_sheet(M["glasses"], ch, 6, 44, dress=lambda n, q: (*plain, q, hairs[n % len(hairs)])).save(out / ("glasses_%s_6x.png" % who))
        worn_gif([(bottoms[n % len(bottoms)], tops[n % len(tops)], M["glasses"][n % len(M["glasses"])], *capped(n + 3, q)) for n, q in enumerate(M["hats"])], ch, 4, out / ("accessory_%s_walk.gif" % who))
    palette_sheet().save(out / "palette.png")
    zoom(render("guild_hall_example", under=collision_layer), 2).save(out / "scene_collision.png")
    for name, room in (("empty", "guild_hall_empty"), ("example", "guild_hall_example"), ("reading_room", "reading_room"), ("cafe", "cafe")):
        zoom(render(room), 2).save(out / ("scene_%s.png" % name))


if __name__ == "__main__":
    main()
