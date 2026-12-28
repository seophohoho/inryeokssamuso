HALF = 6
TOUCH = 4
NEAR = 16
NEAR_OVER_BAR = {"innkeeper": 68, "receptionist": 60, "cafe_cashier": 44}
EDGES = {"NE": [(-32, -32, 0, -28)], "NW": [(-32, -32, -28, 0)], "SW": [(-32, -6, 0, 0)], "SE": [(-6, -32, 0, 0)]}
EDGES.update({"CORNER": EDGES["NW"] + EDGES["NE"], "FRONT": EDGES["SW"] + EDGES["SE"]})


def prop_body(meta):
    if meta.get("body"):
        return tuple(meta["body"])
    c, r = meta["footprint"]["c"] * 32, meta["footprint"]["r"] * 32
    if meta["mount"] == "floor":
        return -c, -r, 0, 0
    if meta["name"].startswith("wall_"):
        return (-c, -r, -c + 8, 0) if meta["facing"] == "c" else (-c, -r, 0, -r + 8)
    return None


def wall_bodies(meta):
    return [] if meta["name"].startswith("footing") else EDGES[meta["side"]]


def outline(body, w, h):
    x0, y0, x1, y1 = body
    return [(w / 2 + a - b, h + (a + b) / 2) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def unproject(points, w, h):
    spots = [((y - h) + (x - w / 2) / 2, (y - h) - (x - w / 2) / 2) for x, y in points]
    return min(a for a, _ in spots), min(b for _, b in spots), max(a for a, _ in spots), max(b for _, b in spots)


def shapes(tile, w, h):
    for o in tile.get("objectgroup", {}).get("objects", []):
        yield unproject([(o["x"] + p["x"], o["y"] + p["y"]) for p in o["polygon"]], w, h)


class Room:
    def __init__(self, data, sets):
        self.cols, self.rows, self.solid, self.things, self.nearby = data["width"], data["height"], [], [], {}
        tiles = {}
        for entry in data["tilesets"]:
            s = sets[entry["source"]]
            for t in s["tiles"]:
                size = t.get("imagewidth", s["tilewidth"]), t.get("imageheight", s["tileheight"])
                tiles[entry["firstgid"] + t["id"]] = list(shapes(t, *size))
        for layer in data["layers"]:
            if layer["name"] == "floor":
                self.ground = layer["data"]
            spots = [(None, g, (i % self.cols + 1) * 32, (i // self.cols + 1) * 32) for i, g in enumerate(layer.get("data", [])) if g]
            spots += [(o["name"], o["gid"], o["x"], o["y"]) for o in layer.get("objects", [])]
            for name, gid, x, y in spots:
                for a, b, c, d in tiles[gid]:
                    box = (x + a, y + b, x + c, y + d)
                    self.solid.append(box)
                    for c in range(int((box[0] - HALF) // 32), int((box[2] + HALF) // 32) + 1):
                        for r in range(int((box[1] - HALF) // 32), int((box[3] + HALF) // 32) + 1):
                            self.nearby.setdefault((c, r), []).append(box)
                    if name:
                        self.things.append((name, box))

    def free(self, x, y):
        c, r = int(x // 32), int(y // 32)
        if not (0 <= c < self.cols and 0 <= r < self.rows and self.ground[r * self.cols + c]):
            return False
        return not any(touches(x, y, box, 0) for box in self.nearby.get((c, r), ()))

    def walk(self, x, y, step=4):
        todo, seen = [(x, y)], set()
        while todo:
            x, y = todo.pop()
            if (x, y) in seen or not self.free(x, y):
                continue
            seen.add((x, y))
            todo += [(x + step, y), (x - step, y), (x, y + step), (x, y - step)]
        return seen


def touches(x, y, box, gap=TOUCH):
    m = HALF + gap
    return box[0] < x + m and box[2] > x - m and box[1] < y + m and box[3] > y - m
