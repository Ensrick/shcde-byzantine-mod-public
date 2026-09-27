"""Compare original and shadowed Border Rider frames at their shared world pivot.

Uses raw frame images rather than a game launch. The horse and rider layers are
composited exactly once on a ground-coloured matte; living 256px and death 512px
sources align at the same 512px review pivot.
"""

from pathlib import Path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
RAW = HERE / "_work" / "private_frames"
SHADED = HERE / "_work" / "private_shadowed" / "horse"
OUT = HERE / "review" / "shadow_before_after.png"
SAMPLES = (
    ("Ride, facing 1", 5, 5),
    ("Idle, facing 3", 1307, 1307),
    ("Spear melee, facing 1", 185, 185),
    ("Arrow death, facing 3", 843, 843),
)


def sprite(folder, prefix, slot):
    with Image.open(folder / f"{prefix}-{slot}.png") as image:
        return image.convert("RGBA")


def main():
    width, height, title = 512, 512, 28
    sheet = Image.new("RGB", (len(SAMPLES) * width, 2 * (height + title)), (40, 38, 33))
    draw = ImageDraw.Draw(sheet)
    for col, (label, horse_slot, rider_slot) in enumerate(SAMPLES):
        rider = sprite(RAW / "rider", "body_horse_archer_top", rider_slot)
        original = sprite(RAW / "horse", "body_horse_archer", horse_slot)
        shaded = sprite(SHADED, "body_horse_archer", horse_slot)
        assert original.size == shaded.size == rider.size
        offset = (128, 128) if original.size == (256, 256) else (0, 0)
        for row, horse in enumerate((original, shaded)):
            content = Image.alpha_composite(horse, rider)
            matte = Image.new("RGBA", (width, height), (162, 147, 106, 255))
            matte.alpha_composite(content, offset)
            x, y = col * width, row * (height + title)
            sheet.paste(matte.convert("RGB"), (x, y + title))
            draw.text((x + 8, y + 7), f"{label}: {'before' if row == 0 else 'shadow'}",
                      fill=(240, 233, 213))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
