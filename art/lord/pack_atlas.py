"""Pack transparent Lord proof frames into the preview plugin's private atlas."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VARIANT = os.environ.get("LORD_ATLAS_VARIANT", "")
assert not VARIANT or (VARIANT.isidentifier() and VARIANT.isascii()), VARIANT
BLEND = (HERE / "Lord_Gilded_Lamellar_Candidate.blend" if VARIANT == "gilded_lamellar"
         else HERE / "Lord_Rough.blend")
RAW = HERE / "out" / VARIANT / "raw"
OUT = ROOT / "runtime" / "preview" / "out" / VARIANT / "units" / "Lord" / "body_lord"
SIZE = 4096
GUTTER = 2

raw_manifest = json.loads((RAW / "manifest.json").read_text(encoding="utf8"))
camera = raw_manifest["camera"]
assert camera["canvas"] == [256, 256] and camera["pivot_px_bottom_left"] == [128, 80]
assert camera["pixels_per_m"] == 72
assert len(raw_manifest["frames"]) == 1936
keys = {(r["slot"], r["alternate"]) for r in raw_manifest["frames"]}
assert len(keys) == 1936 and keys == ({(i, False) for i in range(1680)} |
                                      {(i, True) for i in range(256)})

frames = []
for row in raw_manifest["frames"]:
    source = np.asarray(Image.open(RAW / row["file"]).convert("RGBA"))
    assert source.shape == (256, 256, 4), row
    alpha = source[:, :, 3]
    yy, xx = np.nonzero(alpha)
    if len(xx) == 0:
        raise ValueError("Empty Lord frame " + row["file"])
    left, top, right, bottom = int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1
    if left <= 1 or top <= 1 or right >= 255 or bottom >= 255:
        raise ValueError(f"Lord frame touches canvas: {row['file']} {(left, top, right, bottom)}")
    colour = source[top:bottom, left:right].copy()
    rows = np.arange(top, bottom, dtype=np.float64)[:, None]
    green = np.clip(np.rint(189.84 + 2.23457 * (rows - 176)), 0, 255).astype(np.uint8)
    mask = np.zeros_like(colour)
    mask[:, :, 1] = np.broadcast_to(green, colour.shape[:2])
    mask[:, :, 3] = colour[:, :, 3]
    mask[colour[:, :, 3] == 0] = 0
    h, w = colour.shape[:2]
    frames.append(dict(row, colour=colour, mask=mask, w=w, h=h,
                       pivot_x=(128 - left) / w, pivot_y=(80 - (256 - bottom)) / h))

# Tallest-first shelves, like build_preview_assets.py, with 2px gutters.
order = sorted(range(len(frames)), key=lambda i: (-frames[i]["h"], -frames[i]["w"], i))
placed = {}
page = x = y = shelf = 0
for i in order:
    frame = frames[i]
    w, h = frame["w"], frame["h"]
    if w + GUTTER > SIZE or h + GUTTER > SIZE:
        raise ValueError("Frame exceeds atlas page")
    if x + w + GUTTER > SIZE:
        x, y, shelf = 0, y + shelf, 0
    if y + h + GUTTER > SIZE:
        page, x, y, shelf = page + 1, 0, 0, 0
    placed[i] = (page, x, y)
    x += w + GUTTER
    shelf = max(shelf, h + GUTTER)
page_count = page + 1
page_heights = [0] * page_count
for i, (p, px, py) in placed.items():
    page_heights[p] = max(page_heights[p], py + frames[i]["h"])
page_heights = [(h + 3) // 4 * 4 for h in page_heights]
colours = [np.zeros((h, SIZE, 4), np.uint8) for h in page_heights]
masks = [np.zeros((h, SIZE, 4), np.uint8) for h in page_heights]
table = []
for i, frame in enumerate(frames):
    p, px, py = placed[i]
    w, h = frame["w"], frame["h"]
    colours[p][py:py+h, px:px+w] = frame["colour"]
    masks[p][py:py+h, px:px+w] = frame["mask"]
    table.append((frame["slot"], int(frame["alternate"]), p, px,
                  page_heights[p] - py - h, w, h,
                  frame["pivot_x"], frame["pivot_y"], 64))

OUT.mkdir(parents=True, exist_ok=True)
for i in range(page_count):
    Image.fromarray(colours[i], "RGBA").save(OUT / f"page{i}.png")
    Image.fromarray(masks[i], "RGBA").save(OUT / f"page{i}_m.png")
with (OUT / "frames.tsv").open("w", encoding="utf8", newline="\n") as stream:
    stream.write("slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n")
    for slot, alt, p, px, py, w, h, pivx, pivy, ppu in sorted(table):
        stream.write(f"{slot}\t{alt}\t{p}\t{px}\t{py}\t{w}\t{h}\t{pivx:.9g}\t{pivy:.9g}\t{ppu}\n")
manifest = {
    "schema": "byzantine_preview_assets/1",
    "unit": "Lord", "file": "body_lord",
    "normal": 1680, "alternate": 256, "frames": 1936,
    "pages": [{"name": f"page{i}.png", "mask": f"page{i}_m.png",
               "width": SIZE, "height": page_heights[i],
               "sha256": hashlib.sha256((OUT / f"page{i}.png").read_bytes()).hexdigest().upper(),
               "maskSha256": hashlib.sha256((OUT / f"page{i}_m.png").read_bytes()).hexdigest().upper()}
              for i in range(page_count)],
    "framesSha256": hashlib.sha256((OUT / "frames.tsv").read_bytes()).hexdigest().upper(),
    "teamColour": "none (mask red zeroed)",
    "source": {
        "blend": "art/lord/" + BLEND.name,
        "blendSha256": hashlib.sha256(BLEND.read_bytes()).hexdigest().upper(),
        "rawManifestSha256": hashlib.sha256((RAW / "manifest.json").read_bytes()).hexdigest().upper(),
    },
    "camera": camera,
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
print("LORD_ATLAS_PACK_OK", len(table), page_count, str(OUT))
