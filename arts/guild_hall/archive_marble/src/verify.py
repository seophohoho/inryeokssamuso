import json
import sys
from pathlib import Path

from PIL import Image

from floor import emblem_color
from iso import in_diamond, texel
from palette import PALETTE, hexes

ROOT = Path(__file__).resolve().parent.parent
STEP = {"UL": (-1, 0), "UR": (0, -1), "DR": (1, 0), "DL": (0, 1)}
OPPOSITE = {"UL": "DR", "DR": "UL", "UR": "DL", "DL": "UR"}
REQUIRED_WALLS = {"%s_%s" % (k, s) for k in ("stone_a", "stone_b", "window", "banner", "torch") for s in ("nw", "ne")} | {"corner"}
REQUIRED_PROPS = {
    "pillar_marble": (1, 1), "pillar_gold": (1, 1), "quest_board_c": (1, 2), "quest_board_r": (2, 1),
    "reception_counter_c": (1, 3), "reception_counter_r": (3, 1), "long_table_c": (1, 3), "long_table_r": (3, 1),
    "bench_c": (1, 2), "bench_r": (2, 1), "bookshelf_c": (1, 2), "bookshelf_r": (2, 1), "candelabra": (1, 1),
    "potted_fern": (1, 1), "altar": (3, 2), "guardian_statue": (1, 1), "chest": (1, 1), "barrel": (1, 1),
    "crate_stack": (1, 1), "light_beam": (0, 0),
}
MIN_HEIGHT = {"pillar_marble": 160, "pillar_gold": 160, "guardian_statue": 160}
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
    if sheet.width != w * n:
        yield "width %d != %d" % (sheet.width, w * n)
    if sheet.height != -(-count // n) * h:
        yield "height %d does not hold %d tiles" % (sheet.height, count)
    if [t["id"] for t in spec["tiles"]] != list(range(count)):
        yield "tile ids are not sequential"
    if len({t["name"] for t in spec["tiles"]}) != count:
        yield "duplicate tile names"
    for i in range(sheet.height // h * n):
        blank = tile_at(sheet, spec, i).getbbox() is None
        if blank == (i < count):
            yield "cell %d is %s" % (i, "blank" if blank else "not in the manifest")


def border(tile, side):
    px = tile.load()
    line = {}
    for y in range(32):
        for x in range(64):
            if in_diamond(x, y):
                u, v = texel(x, y)
                on, along = {"UL": (u == 0, v), "DR": (u == 31, v), "UR": (v == 0, u), "DL": (v == 31, u)}[side]
                if on:
                    line[along // 2] = px[x, y][:3]
    return [line[k] for k in sorted(line)]


def luma(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def families(seq):
    return [NAMES[c][0] for c in seq]


def follows(a, b):
    return all(a[i] in b[i - 1:i + 2] for i in range(2, 14))


def main():
    m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    floor_sheet, wall_sheet = load(m["floor"]["file"]), load(m["walls"]["file"])
    props = {p["name"]: (p, load(p["file"])) for p in m["props"]}
    floors = {t["name"]: tile_at(floor_sheet, m["floor"], t["id"]) for t in m["floor"]["tiles"]}
    walls = {t["name"]: tile_at(wall_sheet, m["walls"], t["id"]) for t in m["walls"]["tiles"]}

    check("floor.png size and cells match manifest", sheet_problems(floor_sheet, m["floor"]))
    check("walls.png size and cells match manifest", sheet_problems(wall_sheet, m["walls"]))
    check("prop sizes match manifest", ("%s %s" % (n, i.size) for n, (p, i) in props.items() if i.size != (p["width"], p["height"])))
    on_disk = {f.name for f in (ROOT / "out/props").glob("*.png")}
    listed = {Path(p["file"]).name for p in m["props"]}
    check("out/props and manifest list the same files", sorted(on_disk ^ listed))
    missing = ["wall " + n for n in REQUIRED_WALLS - set(walls)] + ["prop " + n for n in set(REQUIRED_PROPS) - set(props)]
    missing += ["footprint " + n for n, (c, r) in REQUIRED_PROPS.items()
                if n in props and props[n][0]["footprint"] != {"c": c, "r": r}]
    missing += ["height " + n for n, h in MIN_HEIGHT.items() if props[n][1].height < h]
    if props["light_beam"][1].size != (128, 192):
        missing.append("light_beam size")
    if len([n for n in floors if n.startswith("marble")]) < 4 or "flagstone" not in floors or "marble_gold_trim" not in floors:
        missing.append("floor kinds")
    check("every required picture exists", missing)

    images = [("floor", floor_sheet), ("walls", wall_sheet)] + [(n, i) for n, (p, i) in props.items() if n != "light_beam"]
    bad, used = [], set()
    for n, img in images:
        for count, (r, g, b, a) in img.getcolors(1 << 20):
            if a not in (0, 255):
                bad.append("%s alpha %d" % (n, a))
            if a:
                used.add((r, g, b))
    check("alpha is 0 or 255 (except light_beam)", bad)
    beam = {(r, g, b) for _, (r, g, b, a) in props["light_beam"][1].getcolors(1 << 20) if a}
    check("light_beam uses partial alpha", [] if any(0 < a < 255 for _, (_, _, _, a) in props["light_beam"][1].getcolors(1 << 20)) else ["no partial alpha"])
    check("total opaque colors %d <= 48" % len(used | beam), [] if len(used | beam) <= 48 else ["%d colors" % len(used | beam)])
    hexed = {"#%02x%02x%02x" % c for c in used | beam}
    check("every color is in the manifest palette", sorted(hexed - set(m["palette"])) + ([] if m["palette"] == hexes() else ["palette differs from source"]))

    shape = []
    for n, t in floors.items():
        a = t.getchannel("A").load()
        for y in range(32):
            for x in range(64):
                if (a[x, y] == 255) != in_diamond(x, y):
                    shape.append("%s (%d,%d)" % (n, x, y))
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
          ["%s covered %d" % (k, cover.get(k, 0)) for k in ((x, y) for x in range(64) for y in range(32)) if cover.get(k, 0) != 1])

    plain = [n for n in floors if not n.startswith(("carpet", "emblem"))]
    ref = {s: border(floors[plain[0]], s) for s in ("UL", "UR")}
    seam = ["%s %s joint differs" % (n, s) for n in plain for s in ("UL", "UR") if border(floors[n], s) != ref[s]]
    check("all marble and flagstone tiles share one joint line", seam)

    carpets = {tuple(t["connects"]): t["name"] for t in m["floor"]["tiles"] if t["group"] == "carpet"}
    seam = [] if len(carpets) == 16 else ["%d carpet tiles" % len(carpets)]
    for ca, na in carpets.items():
        for side in ("DR", "DL"):
            for cb, nb in carpets.items():
                if (side in ca) != (OPPOSITE[side] in cb) or side not in ca:
                    continue
                a, b = families(border(floors[na], side)), families(border(floors[nb], OPPOSITE[side]))
                if not (follows(a, b) and follows(b, a)):
                    seam.append("%s -> %s across %s" % (na, nb, side))
        for side in STEP:
            mid = families(border(floors[na], side))[5:11]
            if (side in ca) != all(f == "R" for f in mid):
                seam.append("%s edge %s does not match connects" % (na, side))
    check("carpet tiles join on every connected side", seam)

    emblem = {(t["dc"], t["dr"]): floors[t["name"]] for t in m["floor"]["tiles"] if t["group"] == "emblem"}
    board = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    for (dc, dr), t in emblem.items():
        board.paste(t, (32 + (dc - dr) * 32, (dc + dr) * 16), t)
    px = board.load()
    broken = [] if len(emblem) == 4 else ["emblem tile count"]
    for y in range(64):
        for x in range(128):
            if px[x, y][3] and px[x, y][:3] != PALETTE[emblem_color(x, y)]:
                broken.append("(%d,%d)" % (x, y))
    check("4 emblem tiles rebuild the single 128x64 drawing", broken)

    gaps = []
    for n, t in walls.items():
        a = t.getchannel("A").load()
        side = next(q["side"] for q in m["walls"]["tiles"] if q["name"] == n)
        for k in range(32):
            for s in (("NW", "NE") if side == "CORNER" else (side,)):
                x = 32 + k if s == "NE" else 31 - k
                top = (k + 1) // 2
                for y in range(top, top + 96):
                    if a[x, y] != 255:
                        gaps.append("%s (%d,%d)" % (n, x, y))
    check("wall faces are 96px high without holes", gaps)
    seam = []
    for side in ("nw", "ne"):
        names = [n for n in walls if n.endswith("_" + side) and not n.startswith("door")]
        for na in names:
            for nb in names:
                pa, pb = walls[na].load(), walls[nb].load()
                xa, xb = (63, 32) if side == "ne" else (0, 31)
                diff = 0
                for z in range(12, 82):
                    diff += abs(luma(pa[xa, 16 + 96 - 1 - z]) - luma(pb[xb, 96 - 1 - z])) > 70
                if diff > 4:
                    seam.append("%s -> %s: %d rough rows" % (na, nb, diff))
    check("wall tiles join without visible breaks", seam)

    anchor, width = [], []
    for n, (p, img) in props.items():
        if n == "light_beam":
            continue
        c, r = p["footprint"]["c"], p["footprint"]["r"]
        if img.width < max((c + r) * 32, 64 * max(c, r)):
            width.append("%s width %d" % (n, img.width))
        a = img.getchannel("A").load()
        if not any(a[x, y] for x in range(img.width // 2 - 4, img.width // 2 + 4) for y in range(img.height - 8, img.height)):
            anchor.append(n)
    check("prop width holds the footprint around the anchor", width)
    check("opaque pixels near the anchor (W/2, H-1)", anchor)
    outside = []
    for n, (p, img) in props.items():
        if n == "light_beam":
            continue
        a = img.getchannel("A").load()
        c, r = p["footprint"]["c"], p["footprint"]["r"]
        for x in range(img.width):
            d = x + 0.5 - img.width / 2
            lowest = img.height - (abs(d) / 2)
            for y in range(img.height):
                if a[x, y] and y + 0.5 > lowest + 1:
                    outside.append("%s (%d,%d)" % (n, x, y))
    check("no prop pixel falls below its footprint edges", outside)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
