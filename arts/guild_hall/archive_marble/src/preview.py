import json
from pathlib import Path

from PIL import Image, ImageDraw

from iso import h2
from palette import PALETTE

ROOT = Path(__file__).resolve().parent.parent
BACK = (84, 88, 130, 255)
DARK = PALETTE["OUT"] + (255,)
M = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))


def load(rel):
    return Image.open(ROOT / rel).convert("RGBA")


def zoom(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def sheet(spec, k, gap):
    src = load(spec["file"])
    w, h, n = spec["tile_width"], spec["tile_height"], spec["columns"]
    rows = src.height // h
    label = 5
    out = Image.new("RGBA", (n * (w + gap) + gap, rows * (h + gap + label) + gap), BACK)
    for t in spec["tiles"]:
        i = t["id"]
        tile = src.crop((i % n * w, i // n * h, i % n * w + w, i // n * h + h))
        out.alpha_composite(tile, (gap + i % n * (w + gap), gap + i // n * (h + gap + label)))
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for t in spec["tiles"]:
        i = t["id"]
        d.text(((gap + i % n * (w + gap)) * k, (gap + i // n * (h + gap + label) + h) * k + 2), "%d %s" % (i, t["name"]),
               fill=PALETTE["M6"])
    return out


def props_sheet(k):
    items = [(p, load(p["file"])) for p in M["props"]]
    rows, row, w = [], [], 0
    for p, img in sorted(items, key=lambda q: -q[1].height):
        if w + img.width > 620 and row:
            rows.append(row)
            row, w = [], 0
        row.append((p, img))
        w += img.width + 12
    rows.append(row)
    H = sum(max(i.height for _, i in r) + 16 for r in rows) + 8
    out = Image.new("RGBA", (640, H), BACK)
    labels, y = [], 4
    for r in rows:
        h = max(i.height for _, i in r)
        x = 8
        for p, img in r:
            out.alpha_composite(img, (x, y + h - img.height))
            labels.append((x, y + h + 2, "%s %dx%d" % (p["name"], p["footprint"]["c"], p["footprint"]["r"])))
            x += img.width + 12
        y += h + 16
    out = zoom(out, k)
    d = ImageDraw.Draw(out)
    for x, y, s in labels:
        d.text((x * k, y * k), s, fill=PALETTE["M6"])
    return out


def palette_sheet():
    groups = {}
    for n, c in PALETTE.items():
        groups.setdefault("O" if n == "OUT" else n[0], []).append((n, c))
    size = 56
    out = Image.new("RGBA", (size * max(len(g) for g in groups.values()), size * len(groups)), DARK)
    d = ImageDraw.Draw(out)
    for j, g in enumerate(groups.values()):
        for i, (n, c) in enumerate(g):
            d.rectangle((i * size, j * size, i * size + size - 1, j * size + size - 1), fill=c + (255,))
            ink = PALETTE["OUT"] if sum(c) > 360 else PALETTE["M6"]
            d.text((i * size + 4, j * size + 4), n, fill=ink)
            d.text((i * size + 4, j * size + 40), "%02x%02x%02x" % c, fill=ink)
    return out


class Scene:
    def __init__(self, cols, rows, top=150, pad=24):
        self.cols, self.rows = cols, rows
        self.ox, self.oy = rows * 32 + pad, 96 + top - 96 + pad
        self.img = Image.new("RGBA", ((cols + rows) * 32 + pad * 2, (cols + rows) * 16 + self.oy + pad), DARK)
        self.floor, self.walls = load(M["floor"]["file"]), load(M["walls"]["file"])
        self.fid = {t["name"]: t["id"] for t in M["floor"]["tiles"]}
        self.wid = {t["name"]: t["id"] for t in M["walls"]["tiles"]}
        self.carpet = {frozenset(t["connects"]): t["name"] for t in M["floor"]["tiles"] if t["group"] == "carpet"}
        self.props = {p["name"]: p for p in M["props"]}
        self.queue = []

    def tile(self, sheet, i, w, h):
        return sheet.crop((i % 8 * w, i // 8 * h, i % 8 * w + w, i // 8 * h + h))

    def put_floor(self, c, r, name):
        t = self.tile(self.floor, self.fid[name], 64, 32)
        self.img.alpha_composite(t, (self.ox + (c - r) * 32 - 32, self.oy + (c + r) * 16))

    def put_wall(self, c, r, name):
        t = self.tile(self.walls, self.wid[name], 64, 128)
        self.img.alpha_composite(t, (self.ox + (c - r) * 32 - 32, self.oy + (c + r) * 16 - 96))

    def put_prop(self, c, r, name):
        p = self.props[name]
        fc, fr = p["footprint"]["c"], p["footprint"]["r"]
        if fc == 0:
            fc = fr = 1
        x = self.ox + ((c + fc) - (r + fr)) * 32
        y = self.oy + ((c + fc) + (r + fr)) * 16
        self.queue.append((y, len(self.queue), x, name))

    def flush(self):
        for y, _, x, name in sorted(self.queue):
            img = load(self.props[name]["file"])
            layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            layer.paste(img, (int(x - img.width // 2), int(y - img.height)))
            self.img = Image.alpha_composite(self.img, layer)
        self.queue = []


def scene():
    C, R = 13, 15
    s = Scene(C, R)
    mid = C // 2
    carpet = {(c, r) for c in (mid - 1, mid, mid + 1) for r in range(2, R)} | {(c, r) for c in range(2, C - 2) for r in (9, 10)}
    emblem = {(c, r): "emblem_c%dr%d" % (c - 2, r - 12) for c in (2, 3) for r in (12, 13)}
    light = ["marble_light_a", "marble_light_b", "marble_light_c"]
    dark = ["marble_dark_a", "marble_dark_b"]
    for r in range(R):
        for c in range(C):
            k = h2(c, r, 6)
            if (c, r) in carpet:
                con = frozenset(n for n, (dc, dr) in {"UL": (-1, 0), "UR": (0, -1), "DR": (1, 0), "DL": (0, 1)}.items()
                                if (c + dc, r + dr) in carpet)
                name = s.carpet[con]
            elif (c, r) in emblem:
                name = emblem[(c, r)]
            elif c in (mid - 2, mid + 2) and r >= 2:
                name = "marble_gold_trim"
            elif r == R - 1 or c == C - 1:
                name = "flagstone_mossy" if k > 0.72 else "flagstone"
            elif (c + r) % 2:
                name = "marble_star" if k > 0.93 else ("marble_mossy" if k > 0.84 else ("marble_cracked" if k > 0.74 else light[int(k * 30) % 3]))
            else:
                name = "marble_dark_cracked" if k > 0.86 else dark[int(k * 30) % 2]
            s.put_floor(c, r, name)
    ne = {3: "banner", 5: "window", 7: "window", 9: "stone_b", 11: "window"}
    nw = {3: "pilaster", 4: "window", 6: "stone_b", 7: "pilaster", 8: "torch", 9: "door_a", 10: "door_b", 11: "torch", 12: "pilaster",
          13: "window", 14: "banner"}
    s.put_wall(0, 0, "corner")
    for c in range(1, C):
        s.put_wall(c, 0, ne.get(c, "stone_a") + "_ne")
    for r in range(1, R):
        s.put_wall(0, r, nw.get(r, "stone_a") + "_nw")
    for c, r, n in (
        (mid - 1, 0, "altar"), (mid - 2, 0, "guardian_statue"), (mid + 2, 0, "guardian_statue"),
        (mid - 2, 3, "candelabra"), (mid + 2, 3, "candelabra"),
        (mid - 2, 7, "pillar_gold"), (mid + 2, 7, "pillar_gold"),
        (mid - 2, 12, "pillar_marble"), (mid + 2, 12, "pillar_marble"),
        (0, 1, "bookshelf_c"), (1, 0, "bookshelf_r"), (9, 0, "quest_board_r"), (0, 5, "quest_board_c"),
        (12, 0, "potted_fern"), (0, 3, "potted_fern"), (1, 7, "barrel"), (0, 11, "crate_stack"), (0, 12, "chest"),
        (10, 2, "reception_counter_c"), (9, 7, "reception_counter_r"),
        (2, 4, "bench_c"), (3, 4, "long_table_c"), (9, 11, "bench_r"), (9, 12, "long_table_r"), (12, 10, "barrel"),
        (1, 4, "light_beam"), (1, 13, "light_beam"),
    ):
        s.put_prop(c, r, n)
    s.flush()
    return s.img


def main():
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    sheet(M["floor"], 4, 4).save(out / "floor_sheet_4x.png")
    sheet(M["walls"], 4, 4).save(out / "walls_sheet_4x.png")
    props_sheet(3).save(out / "props_sheet_3x.png")
    palette_sheet().save(out / "palette.png")
    img = scene()
    zoom(img, 2).save(out / "scene_test.png")


if __name__ == "__main__":
    main()
