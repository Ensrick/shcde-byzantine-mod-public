"""Make a native-pixel side-by-side of the approved B3 scale and 90% candidate.

Only the pixel-per-metre render scale differs. This script does not rescale the
finished sprites, so the comparison preserves their actual game pixel sizes.
"""

from pathlib import Path
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
SPRITES = HERE.parent.parent
BASE = SPRITES / "out" / "frames"
CANDIDATE = HERE / "out" / "frames" / "lighting" / "hoplite-b"
NAMES = [
    ("idle", "idle", "idle_p01_f3.png"),
    ("walk", "walk", "walk_p00_f3.png"),
    ("thrust", "melee_level", "melee_level_p04_f3.png"),
    ("walk side", "walk", "walk_p00_f5.png"),
    ("thrust side", "melee_level", "melee_level_p04_f5.png"),
]

TILE_W, TILE_H = 200, 280
CANVAS_W, CANVAS_H = 384, 384
CROP = (92, 43, 292, 303)  # same world-anchored crop for every frame
assert CROP[2] - CROP[0] == TILE_W
assert CROP[3] - CROP[1] == TILE_H - 20

sheet = Image.new("RGB", (TILE_W * len(NAMES), TILE_H * 2), "#9e9685")
draw = ImageDraw.Draw(sheet)
for row, (root, label) in enumerate(((BASE, "B3 current 100%"), (CANDIDATE, "Candidate 90%"))):
    for col, (action, block, filename) in enumerate(NAMES):
        path = root / block / filename if root == BASE else root / filename
        source = Image.open(path).convert("RGBA")
        assert source.size == (CANVAS_W, CANVAS_H), (filename, source.size)
        crop = source.crop(CROP)
        x, y = col * TILE_W, row * TILE_H + 20
        sheet.paste(crop, (x, y), crop)
        draw.text((x + 3, row * TILE_H + 3), f"{label} · {action}", fill="#151515")
        draw.rectangle((x, row * TILE_H, x + TILE_W - 1, row * TILE_H + TILE_H - 1), outline="#554d42")

out = HERE / "scale_90_review.png"
sheet.save(out)
print(out)
