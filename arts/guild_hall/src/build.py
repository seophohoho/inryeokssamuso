import json
from pathlib import Path

from palette import hexes
import bottom_female
import bottom_male
import cafe_floor
import cafe_shop
import cafe_walls
import character
import collision
import floor
import gacha
import glasses
import hair
import hair_female
import hats
import headbands
import items
import modern_fire
import modern_floor
import modern_lounge
import modern_props
import modern_reading
import modern_study
import modern_wallprops
import modern_walls
import modern_xmas
import outlines
import pets
import props
import shoes_female
import shoes_male
import top_female
import top_male
import vehicles
import wallprops
import walls
import wear

ROOT = Path(__file__).resolve().parent.parent


def main():
    out = ROOT / "out"
    for name in ("props", "walls", "outlines", "characters", "characters/hair", "characters/top", "characters/bottom",
                 "characters/hair_hat", "characters/hat", "characters/glasses", "characters/shoe"):
        (out / name).mkdir(parents=True, exist_ok=True)
    floor_img, floor_meta = floor.build(modern_floor.catalog() + cafe_floor.catalog())
    floor_img.save(out / "floor.png")
    wall_img, wall_meta, pieces = walls.build(modern_walls.catalog() + cafe_walls.catalog())
    wall_img.save(out / "walls.png")
    for img, meta in zip(pieces, wall_meta):
        img.save(ROOT / meta["file"])
        meta["bodies"] = collision.wall_bodies(meta)
    prop_meta = []
    for img, meta in (props.build() + props.build(modern_props.CATALOG) + props.build(modern_xmas.CATALOG) + props.build(modern_study.CATALOG)
                      + props.build(modern_reading.CATALOG) + props.build(gacha.CATALOG) + wallprops.build() + wallprops.build(modern_wallprops.PIECES)
                      + wallprops.build(modern_reading.PIECES) + items.build() + modern_study.laptops() + modern_fire.build()
                      + props.build(cafe_shop.CATALOG) + wallprops.build(cafe_shop.PIECES) + items.build(cafe_shop.ROUND, cafe_shop.BOXED)
                      + props.build(modern_lounge.CATALOG) + items.build(modern_lounge.ROUND, modern_lounge.BOXED)):
        img.save(ROOT / meta["file"])
        body = collision.prop_body(meta)
        near = collision.NEAR_OVER_BAR.get(meta["name"], collision.NEAR) if body else None
        line = "out/outlines/%s_outline.png" % meta["name"] if outlines.wanted(meta) else None
        if line:
            outlines.trace(img).save(ROOT / line)
        prop_meta.append({**meta, "body": body, "near": near, "outline": line})
    body_metas = []
    for figure in character.FIGURES:
        body_img, body_meta = character.build(figure)
        body_meta["body_half"] = collision.HALF
        body_img.save(ROOT / body_meta["file"])
        body_metas.append(body_meta)
    hair_meta = []
    for img, tucked, meta in hair.build() + hair.build(hair_female.STYLES, character.FEMALE):
        img.save(ROOT / meta["file"])
        tucked.save(ROOT / meta["hat_file"])
        hair_meta.append(meta)
    top_meta = []
    for img, meta in wear.build("top", top_male.GARMENTS, character.MALE) + wear.build("top", top_female.GARMENTS, character.FEMALE):
        img.save(ROOT / meta["file"])
        top_meta.append(meta)
    bottom_meta = []
    for img, meta in wear.build("bottom", bottom_male.GARMENTS, character.MALE) + wear.build("bottom", bottom_female.GARMENTS, character.FEMALE):
        img.save(ROOT / meta["file"])
        bottom_meta.append(meta)
    shoe_meta = []
    for img, meta in wear.build("shoe", shoes_male.SHOES, character.MALE) + wear.build("shoe", shoes_female.SHOES, character.FEMALE):
        img.save(ROOT / meta["file"])
        shoe_meta.append(meta)
    hat_meta, glasses_meta = [], []
    for made, metas in ((hats.build() + headbands.build(), hat_meta), (glasses.build(), glasses_meta)):
        for img, meta in made:
            img.save(ROOT / meta["file"])
            metas.append(meta)
    manifest = {
        "tile": {"width": 64, "height": 32},
        "palette": hexes(),
        "floor": {"file": "out/floor.png", "tile_width": floor.TW, "tile_height": floor.TH, "columns": floor.COLS,
                  "tiles": floor_meta},
        "walls": {"file": "out/walls.png", "tile_width": walls.TW, "tile_height": walls.TH, "columns": walls.COLS,
                  "wall_height": walls.WALL, "tiles": wall_meta},
        "props": prop_meta,
        "characters": body_metas,
        "hairs": hair_meta,
        "tops": top_meta,
        "bottoms": bottom_meta,
        "shoes": shoe_meta,
        "hats": hat_meta,
        "glasses": glasses_meta,
        "laptops": [{"name": kind, "bodies": [meta["name"] for meta in body_metas]} for kind in modern_study.LAPTOPS],
        "ride": vehicles.shape(),
        "steed": vehicles.STEEDS.shape(),
        "vehicles": vehicles.save(),
        "pet": pets.shape(),
        "pets": pets.save(),
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
