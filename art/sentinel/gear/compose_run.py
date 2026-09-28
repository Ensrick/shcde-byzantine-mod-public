"""review/sentinel_look2_run.png: run frames from Sol's installed grounded-jog render beside look 2's, and the pixels that
differ (run_check.py's picture). System Python with Pillow and NumPy.

  py -3.13 art/sentinel/gear/compose_run.py <look 2 render folder>

The look 2 frames come from render_identity_sprites.py (--unit sentinel --blocks run --samples 64 --keys ...) into the
folder given; Sol's from his render of the installed jog, runtime/preview/out/sentinel_double_candidate/raw/run.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOL = REPO / "runtime" / "preview" / "out" / "sentinel_double_candidate" / "raw" / "run"
OUT = HERE.parent / "review" / "sentinel_look2_run.png"
SCALE = 3
BG = (236, 233, 226)
LIMIT = 12                 # a pixel differs when a premultiplied channel or alpha moves by more than this (of 255)


def flat(img):
    al = img[..., 3:4].astype(np.float32) / 255
    return (img[..., :3].astype(np.float32) * al + np.array(BG) * (1 - al)).astype(np.uint8)


def tile(key, mine):
    a = np.asarray(Image.open(SOL / f"{key}.png").convert("RGBA")).astype(np.int16)
    b = np.asarray(Image.open(mine / f"{key}.png").convert("RGBA")).astype(np.int16)
    pre = [np.concatenate([x[..., :3] * x[..., 3:] // 255, x[..., 3:]], axis=2) for x in (a, b)]
    diff = np.abs(pre[0] - pre[1]).max(axis=2) > LIMIT
    body = (a[..., 3] > 8) | (b[..., 3] > 8)
    ys, xs = np.nonzero(body)
    y0, y1, x0, x1 = ys.min() - 6, ys.max() + 7, xs.min() - 6, xs.max() + 7
    marks = np.full(a.shape[:2] + (3,), BG, np.uint8)
    marks[body] = (170, 170, 170)
    marks[diff] = (220, 30, 30)
    crops = [Image.fromarray(img[y0:y1, x0:x1]).resize(((x1 - x0) * SCALE, (y1 - y0) * SCALE), Image.NEAREST)
             for img in (flat(a), flat(b), marks)]
    w, h = crops[0].size
    out = Image.new("RGB", (3 * w + 20, h + 22), BG)
    for i, c in enumerate(crops):
        out.paste(c, (i * (w + 10), 22))
    ImageDraw.Draw(out).text((4, 4), f"{key}: Sol's installed | look 2 | differing pixels (red) {int(diff.sum())}",
                             fill=(20, 20, 20))
    return out, {"key": key, "differing_px": int(diff.sum()), "figure_px": int(body.sum())}


def main():
    mine = Path(sys.argv[1]) / "raw" / "run"
    keys = [f["key"] for f in json.loads((mine / "frames.json").read_text(encoding="utf-8"))["frames"]]
    tiles, stats = zip(*(tile(k, mine) for k in keys))
    w, h, cols = max(t.width for t in tiles), max(t.height for t in tiles), 2
    sheet = Image.new("RGB", (cols * w + 10, -(-len(tiles) // cols) * h + 10), BG)
    for i, t in enumerate(tiles):
        sheet.paste(t, (5 + (i % cols) * w, 5 + (i // cols) * h))
    sheet.save(OUT)
    print(json.dumps(stats, indent=1))
    print("wrote", OUT, sheet.size)


main()
