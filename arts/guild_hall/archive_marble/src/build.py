import json
from pathlib import Path

import floor
import props
import walls
from palette import hexes

ROOT = Path(__file__).resolve().parent.parent


def main():
    out = ROOT / "out"
    (out / "props").mkdir(parents=True, exist_ok=True)
    floor_img, floor_meta = floor.build()
    floor_img.save(out / "floor.png")
    wall_img, wall_meta = walls.build()
    wall_img.save(out / "walls.png")
    prop_meta = []
    for img, meta in props.build():
        img.save(ROOT / meta["file"])
        prop_meta.append(meta)
    manifest = {
        "tile": {"width": 64, "height": 32},
        "palette": hexes(),
        "floor": {"file": "out/floor.png", "tile_width": floor.TW, "tile_height": floor.TH, "columns": floor.COLS,
                  "tiles": floor_meta},
        "walls": {"file": "out/walls.png", "tile_width": walls.TW, "tile_height": walls.TH, "columns": walls.COLS,
                  "wall_height": walls.WALL, "tiles": wall_meta},
        "props": prop_meta,
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
