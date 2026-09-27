"""Compose the Border Rider's fixed-pivot layer proof after headless Blender."""

from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE / "_work" / "layer_proof"
OUT = HERE / "review" / "layer_proof_sheet.png"


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
    cols = ("horse", "rider", "composite", "full")
    sheet = Image.new("RGBA", (256 * len(cols), 286 * 2), (32, 32, 34, 255))
    draw = ImageDraw.Draw(sheet)
    for row, facing in enumerate((1, 3)):
        images = {k: Image.open(ROOT / f"facing_{facing}_{k}.png").convert("RGBA")
                  for k in ("horse", "rider", "full")}
        composite = Image.alpha_composite(images["horse"], images["rider"])
        difference = ImageChops.difference(composite, images["full"])
        changed = sum(any(pixel) for pixel in difference.getdata())
        print(f"facing {facing}: {changed}/{256 * 256} pixels differ from the full render")
        for col, key in enumerate(cols):
            x, y = 256 * col, 286 * row
            img = composite if key == "composite" else images[key]
            matte = Image.new("RGBA", (256, 256), (112, 100, 77, 255))
            matte.alpha_composite(img)
            sheet.alpha_composite(matte, (x, y + 24))
            draw.text((x + 8, y + 3), f"Facing {facing}: {key}", font=font, fill="white")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
