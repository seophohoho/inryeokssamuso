import math
from pathlib import Path

from PIL import Image

from iso import h2
from palette import PALETTE

ROOT = Path(__file__).resolve().parent.parent
FILE = "out/effects/ride_smoke.png"
W, H = 32, 32
SPOT = (16, 25)
FRAMES, KINDS, MS = 7, 3, 70
LOBES = 3
SIZE = (0.35, 0.55, 0.8, 1.0, 0.9, 0.68, 0.45)
CORE = (0.7, 0.82, 0.95, 1.0, 0.55, 0, 0)
APART = (0.1, 0.3, 0.6, 0.95, 1.3, 1.6, 1.85)
LIFT = (0, 1, 2, 4, 5, 7, 8)
LAYERS = ("S4", "L2", "L3")
LIT = 1.4
THIN, RIMMED = 1.2, 2.0


def lobes(kind, frame):
    yield 0, 0, 4.6 * CORE[frame]
    for k in range(LOBES):
        turn = math.tau * (k + 0.25 + h2(k, kind, 1) * 0.5) / LOBES
        far = (3.0 + 2.0 * h2(k, kind, 2)) * APART[frame]
        yield math.cos(turn) * far * 1.25, math.sin(turn) * far * 0.75, (3.0 + 1.6 * h2(k, kind, 3)) * SIZE[frame]


def body(kind, frame, least, lit=0):
    cx, cy = SPOT[0] - 0.5, SPOT[1] - 4.5 - LIFT[frame]
    blobs = [(a - lit * 0.5, b - lit * 0.5, r - lit) for a, b, r in lobes(kind, frame) if r >= least and r - lit > 0.6]
    return {(x, y) for y in range(H) for x in range(W) if any(math.hypot(x - cx - a, y - cy - b) <= r for a, b, r in blobs)}


def puff(kind, frame, layer):
    spots = body(kind, frame, RIMMED if layer == 0 else THIN, LIT if layer == 2 else 0)
    if layer == 0:
        spots |= {(x + u, y + v) for x, y in spots for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for spot in spots:
        img.putpixel(spot, PALETTE[LAYERS[layer]] + (255,))
    return img


def shape():
    return {"file": FILE, "frame_width": W, "frame_height": H, "anchor": {"x": SPOT[0], "y": SPOT[1]}, "frames": FRAMES, "kinds": KINDS, "layers": len(LAYERS),
            "frame_ms": MS}


def build():
    sheet = Image.new("RGBA", (W * FRAMES, H * KINDS * len(LAYERS)), (0, 0, 0, 0))
    for kind in range(KINDS):
        for layer in range(len(LAYERS)):
            for frame in range(FRAMES):
                sheet.paste(puff(kind, frame, layer), (frame * W, (kind * len(LAYERS) + layer) * H))
    return sheet


def save():
    path = ROOT / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    build().save(path)
