"""Compose deterministic QA contact sheets from headless Blender proof frames."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FRAMES = HERE / "_work" / "review"
ROWS = (("Horse_Idle", 0), ("Horse_Walk", 8), ("Horse_Canter", 8))
COLUMNS = (
    ("CC0 base", "cc0"),
    ("Full new body", "full_armored"),
    ("All gear on CC0", "gear_on_cc0"),
    ("Rump tack omitted", "trimmed_gear_on_cc0"),
)

for view in ("3q", "side"):
    cell = 430
    top = 40
    sheet = Image.new("RGB", (cell * len(COLUMNS), top + cell * len(ROWS)), (235, 235, 235))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    for j, (label, variant) in enumerate(COLUMNS):
        draw.text((j * cell + 10, 8), label, fill=(20, 20, 20), font=font)
        for i, (action, frame) in enumerate(ROWS):
            p = FRAMES / f"{action}_{frame:02d}_{view}_{variant}.png"
            tile = Image.open(p).convert("RGBA")
            tile.thumbnail((cell, cell), Image.Resampling.LANCZOS)
            x, y = j * cell + (cell - tile.width) // 2, top + i * cell + (cell - tile.height) // 2
            sheet.paste(tile, (x, y), tile)
            if j == 0:
                draw.text((j * cell + 10, top + i * cell + 10), action.removeprefix("Horse_"),
                          fill=(18, 18, 18), font=font)
    p = FRAMES / f"comparison_{view}.png"
    sheet.save(p)
    print(p)
