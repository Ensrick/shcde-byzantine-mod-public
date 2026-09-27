"""Assemble untouched native 170px transparent renders into a review sheet."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
SIZE = 170
ROWS = ("idle", "walk", "canter", "gallop")
COLS = 8
HEADER = 32
ROW_GAP = 24
MARGIN = 20
width = 2 * MARGIN + COLS * SIZE
height = HEADER + len(ROWS) * (SIZE + ROW_GAP) + MARGIN
sheet = Image.new("RGB", (width, height), (31, 32, 35))
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default()
draw.text((MARGIN, 8), "Kenchoo body + Naminoff armor | registered Quaternius gaits | true 57.37 px/m | private proof", fill="white", font=font)
for row, label in enumerate(ROWS):
    y = HEADER + row * (SIZE + ROW_GAP)
    draw.text((MARGIN, y + 2), label.upper(), fill=(245, 245, 245), font=font)
    for facing in range(COLS):
        x = MARGIN + facing * SIZE
        original = Image.open(WORK / "native" / f"{label}_{facing}.png").convert("RGBA")
        tile = Image.new("RGBA", (SIZE, SIZE), (62, 62, 67, 255))
        tile.alpha_composite(original)
        sheet.paste(tile.convert("RGB"), (x, y + 17))
        draw.text((x + 6, y + 19), str(facing), fill="white", font=font)
output = WORK / "kenchoo_cc0_geared_native_sheet.png"
sheet.save(output)
print(output)
