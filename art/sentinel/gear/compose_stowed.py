"""review/sentinel_look2_stowed.png: the shared motions' frames as installed (look 1) beside look 2's (look2_stowed.py).
System Python with Pillow and NumPy.

  py -3.13 art/sentinel/gear/compose_stowed.py <look 2 render folder>

The look 2 frames come from render_identity_sprites.py (--unit sentinel_motions --blocks ladder_climb ladder_fall /
dig --samples 64 --keys ...) into the folder given; the installed ones from the Sentinel's atlas render,
runtime/preview/out/sentinel/raw.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
NOW = REPO / "runtime" / "preview" / "out" / "sentinel" / "raw"
OUT = HERE.parent / "review" / "sentinel_look2_stowed.png"
BLOCKS = ("ladder_climb", "ladder_fall", "dig")
SCALE, COLS = 3, 3
BG = (236, 233, 226)


def flat(path):
    a = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    al = a[..., 3:4] / 255
    return (a[..., :3] * al + np.array(BG) * (1 - al)).astype(np.uint8), a[..., 3] > 8


def tile(block, key, new):
    (a, ma), (b, mb) = flat(NOW / block / f"{key}.png"), flat(new / block / f"{key}.png")
    ys, xs = np.nonzero(ma | mb)
    y0, y1, x0, x1 = ys.min() - 6, ys.max() + 7, xs.min() - 6, xs.max() + 7
    crops = [Image.fromarray(img[y0:y1, x0:x1]).resize(((x1 - x0) * SCALE, (y1 - y0) * SCALE), Image.NEAREST)
             for img in (a, b)]
    w, h = crops[0].size
    out = Image.new("RGB", (2 * w + 10, h + 22), BG)
    for i, c in enumerate(crops):
        out.paste(c, (i * (w + 10), 22))
    ImageDraw.Draw(out).text((4, 4), f"{key}: installed (look 1) | look 2", fill=(20, 20, 20))
    return out


def main():
    new = Path(sys.argv[1]) / "raw"
    tiles = []
    for block in BLOCKS:
        man = new / block / "frames.json"
        if man.exists():
            tiles += [tile(block, f["key"], new) for f in json.loads(man.read_text(encoding="utf-8"))["frames"]]
    w, h = max(t.width for t in tiles), max(t.height for t in tiles)
    sheet = Image.new("RGB", (COLS * w + 10, -(-len(tiles) // COLS) * h + 10), BG)
    for i, t in enumerate(tiles):
        sheet.paste(t, (5 + (i % COLS) * w, 5 + (i // COLS) * h))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size, len(tiles), "frames")


main()
