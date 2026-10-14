"""Visualize a proposed 1–48 rawhide pile in a real SHCDE screenshot.

No game files are written. Native Stockpile count-to-sprite placement for a
new good is not implemented yet; these are screenshot composites for art QA.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


HERE = Path(__file__).resolve().parent
PROGRESSION = HERE.parent
WORLD = PROGRESSION.parent
SCREENSHOT = WORLD / "actual_shcde_stockpile_reference_20260924.png"
APPROVED = PROGRESSION / "r8" / "approved_hide.png"
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
SOURCES = [APPROVED,
           PROGRESSION / "r8" / "hide_2_equal_footprint.png",
           PROGRESSION / "r8" / "hide_3_equal_footprint.png"]
PARCEL = PROGRESSION / "r4" / "four_hide_parcel_tan.png"

# Empty dirt at upper right of the screenshot, beside the native stone,
# barrels, and pitch stacks. Every preview uses the same 1:1 placement.
ANCHOR_X = 678
GROUND_Y = 92
SCREEN_Y_SHIFT = -36
PARCEL_WIDTH = 24
SINGLE_WIDTH = 16

# Fill a projected 3x3 base from the front towards the back. These are
# candidate positions on four 64x32 native resource cells (128x64 footprint).
FILL_ORDER = ((2, 2), (1, 2), (2, 1), (1, 1), (0, 2),
              (2, 0), (0, 1), (1, 0), (0, 0))

# After 36, the next twelve hides remain loose and form an irregular mound.
TOP_OFFSETS = ((-18, 88), (2, 92), (19, 87),
               (-12, 79), (10, 82), (0, 75),
               (-20, 69), (17, 70), (1, 66),
               (-10, 60), (12, 61), (0, 54))


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def trim(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    box = rgba.getchannel("A").point(lambda a: 255 if a >= 12 else 0).getbbox()
    if not box:
        raise ValueError("Empty art source")
    return rgba.crop(box)


def scaled(image: Image.Image, width: int) -> Image.Image:
    width = int(width)
    height = max(1, round(image.height * width / image.width))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def load_art() -> tuple[list[Image.Image], list[Image.Image], Image.Image]:
    if hashlib.sha256(APPROVED.read_bytes()).hexdigest() != APPROVED_SHA256:
        raise AssertionError("Locked-in approved single hide changed")
    singles = [scaled(trim(Image.open(path)), SINGLE_WIDTH) for path in SOURCES]
    loose_stacks = [scaled(trim(Image.open(path)), SINGLE_WIDTH) for path in
                    (SOURCES[0],
                     PROGRESSION / "r8" / "two_hides_flush.png",
                     PROGRESSION / "r8" / "three_hides_flush.png")]
    parcel = scaled(trim(Image.open(PARCEL)), PARCEL_WIDTH)
    return singles, loose_stacks, parcel


def slot(row: int, col: int) -> tuple[int, int]:
    return ANCHOR_X + (col - row) * 22, 88 + (row + col) * 10 + SCREEN_Y_SHIFT


def pile(amount: int, art: tuple[list[Image.Image], list[Image.Image], Image.Image]) -> Image.Image:
    if not 1 <= amount <= 48:
        raise ValueError(amount)
    singles, loose_stacks, parcel = art
    layer = Image.new("RGBA", (740, 420))
    complete = min(amount // 4, 9)
    remainder = amount % 4 if amount <= 36 else amount - 36
    things: list[tuple[int, int, Image.Image]] = []

    for row, col in FILL_ORDER[:complete]:
        cx, bottom = slot(row, col)
        things.append((bottom, cx, parcel))
    if amount <= 36 and remainder:
        row, col = FILL_ORDER[complete]
        cx, bottom = slot(row, col)
        things.append((bottom, cx, loose_stacks[remainder - 1]))

    # Back-to-front placement, as the game does for isometric scenery.
    for bottom, cx, image in sorted(things, key=lambda item: item[0]):
        layer.alpha_composite(image, (cx - image.width // 2,
                                      bottom - image.height))
    if amount > 36:
        for index in range(remainder):
            dx, bottom = TOP_OFFSETS[index]
            image = singles[index % 3]
            layer.alpha_composite(image, (ANCHOR_X + dx - image.width // 2,
                                          bottom + SCREEN_Y_SHIFT - image.height))
    return layer


def shadow(amount: int) -> Image.Image:
    shadow_layer = Image.new("RGBA", (740, 420))
    draw = ImageDraw.Draw(shadow_layer)
    radius_x = min(52, 8 + (amount // 4) * 5)
    radius_y = min(18, 4 + (amount // 4) * 2)
    draw.ellipse((ANCHOR_X - radius_x, GROUND_Y - radius_y // 2,
                  ANCHOR_X + radius_x, GROUND_Y + radius_y // 2),
                 fill=(46, 32, 21, 55))
    return shadow_layer.filter(ImageFilter.GaussianBlur(3))


def scene(amount: int, base: Image.Image,
          art: tuple[list[Image.Image], list[Image.Image], Image.Image]) -> Image.Image:
    image = base.copy().convert("RGBA")
    image.alpha_composite(shadow(amount))
    image.alpha_composite(pile(amount, art))
    return image.convert("RGB")


def animation_frame(amount: int, frame: Image.Image) -> Image.Image:
    # Use real screenshot pixels at 1x, with a small label outside the crop.
    out = Image.new("RGB", (900, 420), (25, 30, 29))
    out.paste(frame, (0, 0))
    draw = ImageDraw.Draw(out)
    draw.text((757, 24), "RAWHIDE", font=font(23), fill=(245, 237, 219))
    draw.text((757, 62), f"{amount:02d} / 48", font=font(32), fill=(245, 205, 137))
    phase = ("loose" if amount < 4 else
             "parcels + loose" if amount < 36 and amount % 4 else
             "nine parcels" if amount == 36 else
             "loose mound" if amount > 36 else "parcels")
    draw.text((757, 116), phase, font=font(15), fill=(197, 207, 196))
    draw.text((757, 350), "ART MOCKUP", font=font(15), fill=(245, 205, 137))
    draw.text((757, 374), "Not installed", font=font(13), fill=(197, 207, 196))
    return out


def closeup_frame(amount: int, frame: Image.Image) -> Image.Image:
    # Four-times enlarged native pixels make the 1–3 and 37–48 transitions
    # inspectable without implying a different in-game sprite size.
    crop = frame.crop((604, 0, 740, 115))
    zoom = crop.resize((544, 460), Image.Resampling.NEAREST)
    out = Image.new("RGB", (720, 460), (25, 30, 29))
    out.paste(zoom, (0, 0))
    draw = ImageDraw.Draw(out)
    draw.text((558, 28), "RAWHIDE", font=font(22), fill=(245, 237, 219))
    draw.text((558, 68), f"{amount:02d} / 48", font=font(31), fill=(245, 205, 137))
    draw.text((558, 344), "4× VIEW", font=font(14), fill=(245, 205, 137))
    draw.text((558, 372), "1× game art", font=font(13), fill=(197, 207, 196))
    draw.text((558, 396), "Mockup only", font=font(13), fill=(197, 207, 196))
    return out


def contact_page(start: int, end: int, scenes: list[Image.Image], name: str) -> None:
    cols, rows = 6, 4
    card_w, card_h = 300, 270
    out = Image.new("RGB", (cols * card_w, rows * card_h + 72), (22, 27, 27))
    draw = ImageDraw.Draw(out)
    draw.text((18, 13), f"RAWHIDE {start}–{end} · SHCDE screenshot composite at 2×",
              font=font(23), fill=(239, 232, 215))
    draw.text((18, 43), "Art/count proposal; native Stockpile mapping and pivots are not implemented.",
              font=font(14), fill=(181, 193, 183))
    for index, amount in enumerate(range(start, end + 1)):
        row, col = divmod(index, cols)
        x, y = col * card_w, 72 + row * card_h
        draw.rectangle((x + 7, y + 5, x + card_w - 8, y + card_h - 8),
                       fill=(37, 43, 40), outline=(82, 99, 88))
        draw.text((x + 16, y + 12), f"{amount:02d} / 48", font=font(18),
                  fill=(243, 225, 190))
        # Real screenshot region, 1:1 at source then enlarged 2x for review.
        crop = scenes[amount - 1].crop((590, 0, 740, 115))
        zoom = crop.resize((300, 230), Image.Resampling.NEAREST)
        out.paste(zoom, (x, y + 35))
    out.save(HERE / name)


def main() -> None:
    base = Image.open(SCREENSHOT).convert("RGB")
    if base.size != (740, 420):
        raise AssertionError(f"Unexpected screenshot size {base.size}")
    art = load_art()
    scenes = [scene(amount, base, art) for amount in range(1, 49)]
    for amount in (1, 2, 3, 4, 8, 16, 24, 36, 40, 48):
        scenes[amount - 1].save(HERE / f"game_mockup_{amount:02d}.png")
    frames = [animation_frame(amount, scenes[amount - 1])
              for amount in range(1, 49)]
    frames[0].save(HERE / "rawhide_1_to_48_game_mockup.gif", save_all=True,
                   append_images=frames[1:], duration=320, loop=0,
                   optimize=True, disposal=2)
    closeups = [closeup_frame(amount, scenes[amount - 1])
                for amount in range(1, 49)]
    closeups[0].save(HERE / "rawhide_1_to_48_closeup.gif", save_all=True,
                     append_images=closeups[1:], duration=320, loop=0,
                     optimize=True, disposal=2)
    contact_page(1, 24, scenes, "counts_01_to_24.png")
    contact_page(25, 48, scenes, "counts_25_to_48.png")
    print(f"Rendered {len(scenes)} proposed game-scale counts in real screenshot context")


if __name__ == "__main__":
    main()
