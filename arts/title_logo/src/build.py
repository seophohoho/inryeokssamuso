from pathlib import Path

from PIL import Image

from glyphs import TITLE

ROOT = Path(__file__).resolve().parent.parent

INK = (22, 26, 46)
TONES = {
    "face": {"light": (255, 255, 255), "base": (246, 248, 252), "low": (214, 222, 238), "side": (122, 136, 170)},
    "blue": {"light": (156, 198, 255), "base": (72, 130, 255), "low": (47, 91, 234), "side": (28, 50, 150)},
}
GAP, DEPTH, EDGE, NEAR, NOTCH = 4, 3, 2, 7, 6


def place():
    pen, spots = 0, []
    tall = max(max(y for _, y in draw()) for _, draw, _ in TITLE) + 1
    for _, draw, tone in TITLE:
        body = draw()
        drop = tall - 1 - max(y for _, y in body)
        left = min(x for x, _ in body)
        spots.append(({(x - left + pen, y + drop) for x, y in body}, tone))
        pen += max(x for x, _ in body) - left + 1 + GAP
    return spots


def grow(body, n):
    return {(x + i, y + j) for x, y in body for i in range(-n, n + 1) for j in range(-n, n + 1) if abs(i) + abs(j) <= n + (n > 1)}


def holes(shape):
    x0, x1 = min(x for x, _ in shape) - 1, max(x for x, _ in shape) + 1
    y0, y1 = min(y for _, y in shape) - 1, max(y for _, y in shape) + 1
    outside, queue = {(x0, y0)}, [(x0, y0)]
    while queue:
        x, y = queue.pop()
        for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and p not in shape and p not in outside:
                outside.add(p)
                queue.append(p)
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} - outside - shape


def notched(body, x, y):
    return all(any((x + side * d, y) in body for d in range(1, NOTCH + 1)) for side in (-1, 1))


def paint():
    spots = place()
    solid = {}
    for body, tone in spots:
        for x, y in body:
            if any((x, y + k) in body for k in range(1, NEAR + 1)):
                continue
            for k in range(1, DEPTH + 1):
                if not notched(body, x, y + k):
                    solid[x, y + k] = TONES[tone]["side"]
    for body, tone in spots:
        shade = TONES[tone]
        bottom = max(y for _, y in body)
        top = min(y for _, y in body)
        line = top + (bottom - top) * 0.58
        for x, y in body:
            color = shade["base"] if y < line else shade["low"]
            if (x, y - 1) not in body:
                color = shade["light"]
            solid[x, y] = color
    rim = grow(set(solid), EDGE) - set(solid)
    rim |= holes(rim | set(solid))
    return {**{p: INK for p in rim}, **solid}


def render(pixels, pad=0):
    x0, y0 = min(x for x, _ in pixels) - pad, min(y for _, y in pixels) - pad
    x1, y1 = max(x for x, _ in pixels) + pad, max(y for _, y in pixels) + pad
    img = Image.new("RGBA", (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
    for (x, y), color in pixels.items():
        img.putpixel((x - x0, y - y0), color + (255,))
    return img


def scaled(img, n):
    return img.resize((img.width * n, img.height * n), Image.NEAREST)


def preview(logo):
    sizes = (6, 3, 2, 1)
    width = logo.width * sizes[0] + 80
    height = sum(logo.height * n + 24 for n in sizes) + 24
    sheet = Image.new("RGB", (width, height * 2), (245, 246, 248))
    sheet.paste((46, 46, 48), (0, height, width, height * 2))
    for top in (0, height):
        y = top + 24
        for n in sizes:
            big = scaled(logo, n)
            sheet.paste(big, ((width - big.width) // 2, y), big)
            y += big.height + 24
    return sheet


def main():
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "preview").mkdir(exist_ok=True)
    logo = render(paint())
    logo.save(ROOT / "out" / "title_logo.png")
    scaled(logo, 4).save(ROOT / "out" / "title_logo_4x.png")
    preview(logo).save(ROOT / "preview" / "title_logo.png")


if __name__ == "__main__":
    main()
