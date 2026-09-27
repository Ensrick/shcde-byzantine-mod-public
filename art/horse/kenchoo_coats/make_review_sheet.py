"""Arrange two native camera facings of the four private Kenchoo coats."""

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
COATS = ("Bay", "Black", "IronGrey", "Chestnut")
FRAMES = HERE / "review/frames"
OUT = HERE / "review/kenchoo_four_coats.png"
size = 340
sheet = Image.new("RGB", (size * 4, (size + 27) * 2), (45, 46, 48))
draw = ImageDraw.Draw(sheet)
for row, facing in enumerate((1, 3)):
    for column, coat in enumerate(COATS):
        with Image.open(FRAMES / f"{coat}_f{facing}.png") as image:
            sprite = image.convert("RGBA")
            x, y = column * size, row * (size + 27) + 27
            sheet.paste(sprite, (x, y), sprite)
        draw.text((x + 9, y - 20), f"{coat} / facing {facing}", fill="white")
OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT)
print(OUT)
