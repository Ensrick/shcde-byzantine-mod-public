"""Crop the project's own native-size Lord sprite for the ninth Options tile.

Run after render_atlas.py. The saved PNG is both reviewable source art and the
optional private portrait copied by install.ps1; no game UI pixels are used.
"""

import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--proof", action="store_true",
                    help="crop the approved 72 px/m native greeting proof before full export")
args = parser.parse_args()
VARIANT = os.environ.get("LORD_ATLAS_VARIANT", "")
assert not VARIANT or (VARIANT.isidentifier() and VARIANT.isascii()), VARIANT
SOURCE = (HERE / "review" / VARIANT / "native" / "greeting.png" if args.proof else
          HERE / "out" / VARIANT / "raw" / "body_lord-307.png")
REVIEW = HERE / "review" / VARIANT / "options_portrait.png"
PACKAGE = REPO / "runtime" / "preview" / "out" / VARIANT / "units" / "Lord" / "portrait.png"

sprite = Image.open(SOURCE).convert("RGBA")
assert sprite.size == (256, 256), sprite.size
bbox = sprite.getbbox()
if bbox is None:
    raise ValueError("The native Lord greeting frame is empty")
left, top, right, bottom = bbox
height = bottom - top
# Show the circlet, face, mantle clasp and sword shoulder; the full figure
# would be illegible at the stock selector's 60x60 size.
crop_height = round(height * 0.64)
side = max(right - left, crop_height)
cx = (left + right) // 2
crop = sprite.crop((cx - side // 2, top, cx - side // 2 + side, top + side))
crop.thumbnail((52, 52), Image.Resampling.LANCZOS)

portrait = Image.new("RGBA", (60, 60), (48, 32, 59, 255))
draw = ImageDraw.Draw(portrait)
draw.rectangle((0, 0, 59, 59), outline=(200, 162, 82, 255), width=2)
draw.rectangle((3, 3, 56, 56), outline=(104, 72, 103, 255), width=1)
portrait.alpha_composite(crop, ((60 - crop.width) // 2, (60 - crop.height) // 2))

REVIEW.parent.mkdir(parents=True, exist_ok=True)
PACKAGE.parent.mkdir(parents=True, exist_ok=True)
portrait.save(REVIEW)
portrait.save(PACKAGE)
print("LORD_PORTRAIT_OK", str(REVIEW), str(PACKAGE))
