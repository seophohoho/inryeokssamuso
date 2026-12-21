from PIL import Image

WHITE = (255, 255, 255, 255)
SMALL_HOLE = 24
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def wanted(meta):
    return meta["mount"] != "overlay" and not meta["name"].startswith("glow_") and not meta.get("frames")


def gaps(img):
    w, h, a = img.width, img.height, img.getchannel("A").load()
    seen = set()
    for y in range(h):
        for x in range(w):
            if a[x, y] or (x, y) in seen:
                continue
            todo, area, open_air = [(x, y)], set(), False
            while todo:
                p = todo.pop()
                if p in area:
                    continue
                area.add(p)
                for dx, dy in SIDES:
                    u, v = p[0] + dx, p[1] + dy
                    if not (0 <= u < w and 0 <= v < h):
                        open_air = True
                    elif not a[u, v]:
                        todo.append((u, v))
            seen |= area
            yield area, open_air


def trace(img):
    w, h, a = img.width, img.height, img.getchannel("A").load()
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    px = out.load()
    for area, open_air in gaps(img):
        if not open_air and len(area) < SMALL_HOLE:
            continue
        for x, y in area:
            if any(0 <= x + dx < w and 0 <= y + dy < h and a[x + dx, y + dy] for dx, dy in SIDES):
                px[x, y] = WHITE
    return out
