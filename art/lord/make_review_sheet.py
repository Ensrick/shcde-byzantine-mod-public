"""Arrange the eight native-slot Lord proof renders into one review sheet."""

import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REVIEW = HERE / "review" / os.environ.get("LORD_REVIEW_SUBDIR", "")
rows = json.loads((REVIEW / "manifest.json").read_text(encoding="utf8"))
assert len(rows) == 8

cell_w, cell_h = 320, 382
sheet = Image.new("RGB", (cell_w * 4, cell_h * 2), (37, 38, 46))
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=16)
for i, row in enumerate(rows):
    x, y = (i % 4) * cell_w, (i // 4) * cell_h
    frame = Image.open(HERE / row["png"]).convert("RGBA")
    assert frame.size == (300, 340)
    background = Image.new("RGBA", frame.size, (54, 57, 65, 255))
    background.alpha_composite(frame)
    sheet.paste(background.convert("RGB"), (x + 10, y + 10))
    draw.text((x + 10, y + 354), f"{row['label']}  ·  slot {row['native_slot']}",
              fill=(244, 229, 192), font=font)

path = REVIEW / "sheet.png"
sheet.save(path)

native_cell_w, native_cell_h = 276, 290
native_sheet = Image.new("RGB", (native_cell_w * 4, native_cell_h * 2), (37, 38, 46))
native_draw = ImageDraw.Draw(native_sheet)
for i, row in enumerate(rows):
    x, y = (i % 4) * native_cell_w, (i // 4) * native_cell_h
    frame = Image.open(HERE / row["native_png"]).convert("RGBA")
    assert frame.size == (256, 256)
    background = Image.new("RGBA", frame.size, (54, 57, 65, 255))
    background.alpha_composite(frame)
    native_sheet.paste(background.convert("RGB"), (x + 10, y + 10))
    native_draw.text((x + 10, y + 270), f"{row['label']} · {row['native_slot']}",
                     fill=(244, 229, 192), font=font)
native_path = REVIEW / "native_sheet.png"
native_sheet.save(native_path)
print("LORD_REVIEW_SHEET_OK", path, native_path)
