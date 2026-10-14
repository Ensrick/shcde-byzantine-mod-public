"""Make isolated, count-labelled Stockpile art comparisons (no game writes).

The native tile_goods families are read from the local extraction and never copied
into this source folder. The resulting contact sheets belong in an ignored work
directory: they contain Firefly's native sprites and are for private review only.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
SAMPLES = (1, 2, 4, 8, 16, 24, 36, 48)
FAMILIES = {"Wood": 9, "Stone": 265, "Iron": 713}
PITCH_START = 201
MAX_STACK = 48  # Community-reported capacity; game count-to-frame mapping is pending QA.
RAW_HIDE_BINS = ((1, 2), (3, 5), (6, 10), (11, 20), (21, 40), (41, 48))


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def native_sprite(native: Path, resource: str, level: int) -> Image.Image:
    """Use the fourth image of a four-image native visual stage.

    Atlas order is visibly full-to-sparse. The one-stage-per-count interpretation
    for Wood/Stone/Iron is inferred from the 48 groups, not runtime-verified.
    """
    if resource == "Pitch":
        stage = max(1, min(15, math.ceil(level * 15 / MAX_STACK)))
        index = PITCH_START + 4 * (15 - stage) + 3
    else:
        index = FAMILIES[resource] + 4 * (MAX_STACK - level) + 3
    return Image.open(native / f"tile_goods {index:03}.png").convert("RGBA")


def rawhide_variants(source: Path) -> list[Image.Image]:
    image = Image.open(source).convert("RGBA")
    alpha = image.getchannel("A")
    intervals: list[tuple[int, int]] = []
    start: int | None = None
    for x in range(image.width + 1):
        active = x < image.width and sum(alpha.getpixel((x, y)) >= 12
                                           for y in range(image.height)) >= 5
        if active and start is None:
            start = x
        elif not active and start is not None:
            intervals.append((start, x))
            start = None
    if len(intervals) != 6:
        raise ValueError(f"Expected six separate hide piles, got {intervals!r}")
    variants = []
    for left, right in intervals:
        crop = image.crop((left, 0, right, image.height))
        visible_alpha = crop.getchannel("A").point(lambda value: 255 if value >= 12 else 0)
        bounds = visible_alpha.getbbox()
        if not bounds:
            raise ValueError("Empty rawhide progression stage")
        crop = crop.crop(bounds)
        crop.putalpha(crop.getchannel("A").point(lambda value: 0 if value < 12 else value))
        new_height = round(crop.height * 64 / crop.width)
        variants.append(crop.resize((64, new_height), Image.Resampling.LANCZOS))
    return variants


def hide_sprite(variants: list[Image.Image], amount: int) -> Image.Image:
    for index, (_lo, hi) in enumerate(RAW_HIDE_BINS):
        if amount <= hi:
            return variants[index]
    return variants[-1]


def draw_card(canvas: Image.Image, draw: ImageDraw.ImageDraw, sprite: Image.Image,
              x: int, y: int, amount: str, width: int = 156, height: int = 310) -> None:
    draw.rounded_rectangle((x, y, x + width - 1, y + height - 1), radius=8,
                           fill=(38, 43, 42), outline=(92, 99, 91), width=1)
    draw.text((x + 12, y + 8), amount, font=font(19), fill=(245, 238, 218))
    scaled = sprite.resize((sprite.width * 2, sprite.height * 2), Image.Resampling.NEAREST)
    if scaled.height > height - 34:
        raise ValueError(f"Sprite too tall for card: {sprite.size}")
    px = x + (width - scaled.width) // 2
    py = y + height - 11 - scaled.height
    canvas.paste(scaled, (px, py), scaled)


def overview(native: Path, variants: list[Image.Image], dest: Path) -> None:
    left, top, gap, row_height = 132, 86, 8, 338
    width = left + len(SAMPLES) * (156 + gap) + 16
    height = top + 5 * row_height + 64
    out = Image.new("RGB", (width, height), (23, 28, 28))
    draw = ImageDraw.Draw(out)
    draw.text((25, 18), "STOCKPILE PILE GROWTH  |  ISOLATED ART", font=font(27),
              fill=(245, 238, 218))
    draw.text((25, 54), "Amounts 1-48 shown as review samples; all art at 2x native pixel scale",
              font=font(16), fill=(180, 192, 181))
    for row, resource in enumerate(("Wood", "Stone", "Iron", "Pitch", "Rawhide")):
        y = top + row * row_height
        draw.text((20, y + 108), resource, font=font(22), fill=(237, 229, 209))
        if resource == "Rawhide":
            draw.text((20, y + 138), "PROPOSED", font=font(13), fill=(215, 179, 115))
        elif resource == "Pitch":
            draw.text((20, y + 138), "15 stages", font=font(14), fill=(176, 187, 176))
        for col, count in enumerate(SAMPLES):
            sprite = (hide_sprite(variants, count) if resource == "Rawhide" else
                      native_sprite(native, resource, count))
            draw_card(out, draw, sprite, left + col * (156 + gap), y,
                      f"{count} / {MAX_STACK}")
    footer = ("Native atlas levels are shown as inferred counts; game mapping pending. "
              "Pitch has 15 stages; Rawhide is a six-stage proposal, not in-game.")
    draw.text((25, height - 43), footer, font=font(15), fill=(180, 192, 181))
    out.save(dest)


def full_native_sheet(native: Path, resource: str, dest: Path) -> None:
    total = 15 if resource == "Pitch" else 48
    cols = 8
    rows = math.ceil(total / cols)
    width = 18 + cols * 164
    height = 77 + rows * 318 + 26
    out = Image.new("RGB", (width, height), (23, 28, 28))
    draw = ImageDraw.Draw(out)
    title = f"{resource.upper()}  |  {total} NATIVE ATLAS STAGES"
    draw.text((20, 16), title, font=font(24), fill=(245, 238, 218))
    draw.text((20, 49), "Sparse to full; fourth sprite of each four-sprite group, 2x native pixels",
              font=font(15), fill=(180, 192, 181))
    for i in range(total):
        level = i + 1
        x = 18 + (i % cols) * 164
        y = 77 + (i // cols) * 318
        if resource == "Pitch":
            index = PITCH_START + 4 * (15 - level) + 3
            sprite = Image.open(native / f"tile_goods {index:03}.png").convert("RGBA")
            label = f"stage {level:02d}"
        else:
            sprite = native_sprite(native, resource, level)
            label = f"level {level:02d}"
        draw_card(out, draw, sprite, x, y, label)
    out.save(dest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    variants = rawhide_variants(HERE / "rawhide_density_source.png")
    overview(args.native, variants, args.out / "quantity_overview.png")
    for resource in ("Wood", "Stone", "Iron", "Pitch"):
        full_native_sheet(args.native, resource, args.out / f"native_{resource.lower()}_stages.png")
    print(f"Wrote isolated review sheets to {args.out}")


if __name__ == "__main__":
    main()
