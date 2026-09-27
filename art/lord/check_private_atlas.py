"""Verify every Lord frame, trim, pivot, atlas pixel and packaged hash."""

import csv
import hashlib
import json
import os
import statistics
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
VARIANT = os.environ.get("LORD_ATLAS_VARIANT", "")
assert not VARIANT or (VARIANT.isidentifier() and VARIANT.isascii()), VARIANT
SOURCE_VARIANT = os.environ.get("LORD_ATLAS_SOURCE_VARIANT", VARIANT)
assert not SOURCE_VARIANT or (SOURCE_VARIANT.isidentifier() and SOURCE_VARIANT.isascii()), SOURCE_VARIANT
BLEND = (HERE / "Lord_Gilded_Lamellar_Candidate.blend" if SOURCE_VARIANT == "gilded_lamellar"
         else HERE / "Lord_Rough.blend")
PACKED = HERE.parents[1] / "runtime" / "preview" / "out" / VARIANT / "units" / "Lord" / "body_lord"
RAW = HERE / "out" / SOURCE_VARIANT / "raw"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


source = json.loads((RAW / "manifest.json").read_text(encoding="utf8"))
manifest = json.loads((PACKED / "manifest.json").read_text(encoding="utf8"))
assert source["counts"]["total"] == manifest["frames"] == 1936
assert (manifest["normal"], manifest["alternate"]) == (1680, 256)
assert manifest["source"]["blendSha256"] == digest(BLEND)
assert manifest["source"]["rawManifestSha256"] == digest(RAW / "manifest.json")
assert manifest["framesSha256"] == digest(PACKED / "frames.tsv")

pages = []
for page in manifest["pages"]:
    colour_path, mask_path = PACKED / page["name"], PACKED / page["mask"]
    assert digest(colour_path) == page["sha256"], colour_path
    assert digest(mask_path) == page["maskSha256"], mask_path
    colour = np.asarray(Image.open(colour_path).convert("RGBA"))
    mask = np.asarray(Image.open(mask_path).convert("RGBA"))
    assert colour.shape == mask.shape == (page["height"], page["width"], 4), page
    pages.append((colour, mask))

with (PACKED / "frames.tsv").open("r", encoding="utf8", newline="") as stream:
    table = list(csv.DictReader(stream, delimiter="\t"))
assert len(table) == len(source["frames"]) == 1936
index = {(int(row["slot"]), bool(int(row["alt"]))): row for row in table}
assert len(index) == 1936
assert set(index) == ({(i, False) for i in range(1680)} |
                      {(i, True) for i in range(256)})

min_pixels = 256 * 256
max_width = max_height = 0
walk_heights = []
death_heights, death_widths = [], []
for source_row in source["frames"]:
    key = (source_row["slot"], source_row["alternate"])
    row = index[key]
    original = np.asarray(Image.open(RAW / source_row["file"]).convert("RGBA"))
    assert original.shape == (256, 256, 4), key
    ys, xs = np.nonzero(original[:, :, 3])
    assert len(xs) >= 1000, (key, "missing or nearly empty Lord figure", len(xs))
    left, top = int(xs.min()), int(ys.min())
    right, bottom = int(xs.max()) + 1, int(ys.max()) + 1
    assert 1 < left < right < 255 and 1 < top < bottom < 255, key
    width, height = right - left, bottom - top
    assert (int(row["w"]), int(row["h"]), int(row["ppu"])) == (width, height, 64), key
    assert abs(float(row["pivot_x"]) - (128 - left) / width) < 1e-7, key
    assert abs(float(row["pivot_y"]) - (80 - (256 - bottom)) / height) < 1e-7, key
    page_index, px = int(row["page"]), int(row["x"])
    colour, mask = pages[page_index]
    py = colour.shape[0] - int(row["y"]) - height
    assert 0 <= px <= colour.shape[1] - width and 0 <= py <= colour.shape[0] - height, key
    part = colour[py:py + height, px:px + width]
    mask_part = mask[py:py + height, px:px + width]
    assert np.array_equal(part, original[top:bottom, left:right]), key
    assert np.array_equal(mask_part[:, :, 3], part[:, :, 3]), key
    assert np.count_nonzero(mask_part[:, :, (0, 2)]) == 0, key
    min_pixels = min(min_pixels, len(xs))
    max_width, max_height = max(max_width, width), max(max_height, height)
    if not source_row["alternate"] and 0 <= source_row["slot"] < 128:
        walk_heights.append(height)
    if 1216 <= source_row["slot"] < 1440:
        death_heights.append(height)
        death_widths.append(width)

print("LORD_PRIVATE_ATLAS_CHECK_OK", json.dumps({
    "frames": len(table), "pages": len(pages), "min_opaque_pixels": min_pixels,
    "largest_trimmed_frame": [max_width, max_height],
    "native_comparison_px": {
        "walk_median_height": {"byzantine": statistics.median(walk_heights), "native": 127},
        "death_median_height": {"byzantine": statistics.median(death_heights), "native": 130},
        "death_max_width": {"byzantine": max(death_widths), "native": 153}},
    "all_alpha_pivots_pixels_hashes": True,
}, sort_keys=True))
