"""Show one shared rider shot layer against five horse phases at native scale."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE / "_work" / "shared_shot_proof"
OUT = HERE / "review" / "shared_shot_layer_proof.png"
CASES = ("rider_shared", "standing_horse", "gallop_00_horse", "gallop_08_horse",
         "gallop_16_horse", "gallop_24_horse")


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
    panel = 256
    canvas = Image.new("RGBA", (len(CASES) * panel, 2 * (panel + 28)), (28, 28, 30, 255))
    draw = ImageDraw.Draw(canvas)
    for row, facing in enumerate((1, 3)):
        upper = Image.open(ROOT / f"facing_{facing}_rider_shared.png").convert("RGBA")
        for col, case in enumerate(CASES):
            x, y = col * panel, row * (panel + 28)
            if col == 0:
                image = upper
            else:
                horse = Image.open(ROOT / f"facing_{facing}_{case}.png").convert("RGBA")
                image = Image.alpha_composite(horse, upper)
            matte = Image.new("RGBA", (panel, panel), (128, 112, 80, 255))
            matte.alpha_composite(image)
            canvas.alpha_composite(matte, (x, y + 28))
            draw.text((x + 7, y + 5), f"f{facing} {case}", font=font, fill="white")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
