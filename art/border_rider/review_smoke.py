"""Show the two-layer Border Rider smoke at its actual 256 px carrier scale."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "_work" / "private_smoke_final" / "mounted"
TARGET = HERE / "review" / "private_smoke_native_scale.png"
SIZE = 256


def load(layer, slot):
    stem = "body_horse_archer" + ("_top" if layer == "rider" else "")
    path = SOURCE / layer / f"{stem}-{slot}.png"
    image = Image.open(path).convert("RGBA")
    assert image.size == (SIZE, SIZE) and image.getchannel("A").getbbox(), path
    return image


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
    sheet = Image.new("RGBA", (SIZE * 2, (SIZE + 28) * 2), (28, 28, 30, 255))
    draw = ImageDraw.Draw(sheet)
    for col, facing in enumerate((0, 1)):
        horse = load("horse", facing)
        moving = load("horse", 272 + facing)
        rider = load("rider", facing)
        assert horse.tobytes() == moving.tobytes(), "ride and moving-shot horse use the same gait"
        for row, label, picture in ((0, "horse/lower layer", horse),
                                    (1, "horse + upper rider", Image.alpha_composite(horse, rider))):
            matte = Image.new("RGBA", (SIZE, SIZE), (128, 112, 80, 255))
            matte.alpha_composite(picture)
            x, y = col * SIZE, row * (SIZE + 28)
            sheet.alpha_composite(matte, (x, y + 28))
            draw.text((x + 8, y + 6), f"{label}; facing {facing}", font=font, fill="white")
            draw.line((x + 124, y + 28 + 185, x + 132, y + 28 + 185), fill=(25, 24, 21, 255))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(TARGET)
    print(TARGET)


if __name__ == "__main__":
    main()
