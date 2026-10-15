"""Review-only rawhide quantity sprites on native Stockpile-square bases.

The extracted Firefly base sprites are read locally and remain in _work output.
No game or installed asset is modified. Quantity-to-atlas mapping is a proposal.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


HERE = Path(__file__).resolve().parent
PROGRESSION = HERE.parent
WORLD = PROGRESSION.parent
ROOT = HERE.parents[6]
NATIVE = ROOT / "art/medium_armor/_native/armory"
SCREENSHOT = WORLD / "actual_shcde_stockpile_reference_20260924.png"
OUT = ROOT / "_work/rawhide-stockpile-r10"
APPROVED = PROGRESSION / "r8/approved_hide.png"
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
SINGLE_SOURCES = [APPROVED,
                  PROGRESSION / "r8/hide_2_equal_footprint.png",
                  PROGRESSION / "r8/hide_3_equal_footprint.png"]
LOOSE_STACKS = [APPROVED,
                PROGRESSION / "r8/two_hides_flush.png",
                PROGRESSION / "r8/three_hides_flush.png"]
PARCEL_SOURCE = PROGRESSION / "r4/four_hide_parcel_tan.png"
BASE_IDS = (5, 6, 7, 8)
SINGLE_WIDTH = 32
PARCEL_WIDTH = 38
CANVAS_H = 136
SAMPLES = (1, 2, 3, 4, 5, 8, 12, 16, 24, 32, 36, 40, 44, 48)

# Nine complete bundles of four build up within one 64x32 Stockpile square.
# The first is central; subsequent bundles interleave and climb, like native
# resource stacks. Offsets are relative to the front layer's baseline.
PACK_SLOTS = ((32, 0), (23, -2), (41, -2),
              (32, -12), (23, -14), (41, -14),
              (32, -24), (23, -26), (41, -26))
LOOSE_TOP = ((25, -37), (39, -37), (32, -40),
             (24, -43), (40, -43), (32, -46),
             (25, -49), (39, -49), (32, -52),
             (24, -55), (40, -55), (32, -58))


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def crop_alpha(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    bounds = rgba.getchannel("A").point(lambda v: 255 if v >= 12 else 0).getbbox()
    if bounds is None:
        raise ValueError("Empty source art")
    return rgba.crop(bounds)


def game_size(path: Path, width: int, height: int) -> Image.Image:
    source = crop_alpha(Image.open(path))
    rgba = source.resize((width, height), Image.Resampling.LANCZOS)
    # Sharpen the *color* after reduction without hardening transparent frays.
    rgb = rgba.convert("RGB").filter(ImageFilter.UnsharpMask(
        radius=0.65, percent=185, threshold=1))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.07)
    rgb.putalpha(rgba.getchannel("A"))
    return rgb


def native_base(base_id: int) -> Image.Image:
    result = Image.open(NATIVE / f"tile_goods {base_id:03}.png").convert("RGBA")
    if result.width != 64 or not 32 <= result.height <= 48:
        raise AssertionError((base_id, result.size))
    return result


def load_art() -> tuple[list[Image.Image], list[Image.Image], Image.Image]:
    if hashlib.sha256(APPROVED.read_bytes()).hexdigest() != APPROVED_SHA256:
        raise AssertionError("Approved single-hide source changed")
    singles = [game_size(path, SINGLE_WIDTH, 16) for path in SINGLE_SOURCES]
    stacks = [game_size(path, SINGLE_WIDTH, height)
              for path, height in zip(LOOSE_STACKS, (16, 19, 22))]
    parcel = game_size(PARCEL_SOURCE, PARCEL_WIDTH, 23)
    return singles, stacks, parcel


def stockpile_sprite(count: int, base_id: int,
                     art: tuple[list[Image.Image], list[Image.Image], Image.Image]) -> Image.Image:
    if not 1 <= count <= 48:
        raise ValueError(count)
    singles, stacks, parcel = art
    tile = Image.new("RGBA", (64, CANVAS_H))
    base = native_base(base_id)
    tile.alpha_composite(base, (0, CANVAS_H - base.height))
    baseline = CANVAS_H - 12
    packages = min(count // 4, 9)
    if count <= 36:
        remainder = count % 4
    else:
        remainder = count - 36

    objects: list[tuple[int, int, Image.Image]] = []
    for x, rise in PACK_SLOTS[:packages]:
        objects.append((baseline + rise, x, parcel))
    if count <= 36 and remainder:
        if packages == 0:
            x, rise = 32, 0
        else:
            x, rise = PACK_SLOTS[packages]
        objects.append((baseline + rise, x, stacks[remainder - 1]))
    if count > 36:
        for index in range(remainder):
            x, rise = LOOSE_TOP[index]
            objects.append((baseline + rise, x, singles[index % 3]))

    # Draw back to front so distinct layers have natural occlusion.
    for bottom, center, image in sorted(objects, key=lambda entry: entry[0]):
        tile.alpha_composite(image, (center - image.width // 2,
                                     bottom - image.height))
    bbox = tile.getchannel("A").getbbox()
    if bbox is None or bbox[0] < 0 or bbox[2] > 64:
        raise AssertionError((count, bbox))
    return tile.crop((0, bbox[1], 64, CANVAS_H))


def card_image(count: int, sprite: Image.Image) -> Image.Image:
    card = Image.new("RGB", (188, 224), (33, 38, 37))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((2, 2, 185, 221), radius=4,
                           outline=(81, 93, 85), width=1)
    draw.text((13, 12), f"{count:02d} / 48", font=font(20), fill=(244, 231, 206))
    # Native sprite size, then pixel-perfect 2x comparison beneath it.
    card.paste(sprite, (62, 48), sprite)
    enlarged = sprite.resize((sprite.width * 2, sprite.height * 2),
                             Image.Resampling.NEAREST)
    card.paste(enlarged, (30, 215 - enlarged.height), enlarged)
    return card


def contact_sheet(start: int, end: int, art: tuple) -> Image.Image:
    cols = 8
    rows = (end - start + 1 + cols - 1) // cols
    out = Image.new("RGB", (cols * 188, 72 + rows * 224), (21, 26, 26))
    draw = ImageDraw.Draw(out)
    draw.text((17, 12), f"RAWHIDE {start:02d}-{end:02d} | ONE STOCKPILE SQUARE EACH",
              font=font(23), fill=(243, 232, 211))
    draw.text((17, 43), "Native base under every sprite; top = 1x, bottom = 2x pixel view.",
              font=font(15), fill=(186, 200, 187))
    for offset, count in enumerate(range(start, end + 1)):
        row, col = divmod(offset, cols)
        card = card_image(count, stockpile_sprite(count, 5, art))
        out.paste(card, (col * 188, 72 + row * 224))
    return out


def variant_board(art: tuple) -> Image.Image:
    out = Image.new("RGB", (4 * 180, 4 * 226 + 76), (21, 26, 26))
    draw = ImageDraw.Draw(out)
    draw.text((17, 13), "FOUR NATIVE STOCKPILE BASE VARIANTS",
              font=font(22), fill=(243, 232, 211))
    draw.text((17, 43), "Rawhide art on tile_goods 005-008; proposed, not installed.",
              font=font(14), fill=(186, 200, 187))
    for row, count in enumerate((1, 4, 36, 48)):
        for col, base_id in enumerate(BASE_IDS):
            sprite = stockpile_sprite(count, base_id, art)
            tile = Image.new("RGB", (180, 226), (33, 38, 37))
            tile.paste(sprite, (58, 190 - sprite.height), sprite)
            enlarged = sprite.resize((128, sprite.height * 2), Image.Resampling.NEAREST)
            tile.paste(enlarged, (26, 220 - enlarged.height), enlarged)
            ImageDraw.Draw(tile).text((9, 8), f"{count:02d} / base {base_id:03d}",
                                      font=font(16), fill=(244, 231, 206))
            out.paste(tile, (col * 180, 76 + row * 226))
    return out


def screenshot_sample(count: int, art: tuple) -> Image.Image:
    screenshot = Image.open(SCREENSHOT).convert("RGBA")
    sprite = stockpile_sprite(count, 5, art)
    # This is a visual context placement near the existing goods, *not* a
    # claim that the game would choose this exact tile/pivot in this location.
    screenshot.alpha_composite(sprite, (646, 92 - sprite.height))
    return screenshot.convert("RGB")


def animation(art: tuple) -> None:
    frames: list[Image.Image] = []
    for count in range(1, 49):
        frame = Image.new("RGB", (420, 330), (23, 29, 28))
        draw = ImageDraw.Draw(frame)
        draw.text((18, 15), f"RAWHIDE  {count:02d} / 48", font=font(22),
                  fill=(244, 232, 210))
        draw.text((232, 52), "One Stockpile square", font=font(14),
                  fill=(184, 201, 188))
        sprite = stockpile_sprite(count, 5, art)
        frame.paste(sprite, (322, 260 - sprite.height), sprite)
        enlarged = sprite.resize((192, sprite.height * 3), Image.Resampling.NEAREST)
        frame.paste(enlarged, (18, 320 - enlarged.height), enlarged)
        draw.text((232, 74), "3x detail", font=font(13), fill=(184, 201, 188))
        draw.text((310, 267), "1x game size", font=font(13), fill=(184, 201, 188))
        frames.append(frame)
    frames[0].save(OUT / "rawhide_stockpile_1_to_48.gif", save_all=True,
                   append_images=frames[1:], duration=300, loop=0,
                   optimize=True, disposal=2)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    art = load_art()
    for start, end in ((1, 24), (25, 48)):
        contact_sheet(start, end, art).save(OUT / f"stockpile_counts_{start:02d}_{end:02d}.png")
    variant_board(art).save(OUT / "native_base_variants.png")
    animation(art)
    for count in SAMPLES:
        sprite = stockpile_sprite(count, 5, art)
        sprite.save(OUT / f"rawhide_tile_{count:02d}.png")
        if count in (1, 4, 36, 48):
            screenshot_sample(count, art).save(OUT / f"screenshot_mockup_{count:02d}.png")
    print(f"Rendered {len(SAMPLES)} sample sprites and full 1-48 contact sheets to {OUT}")


if __name__ == "__main__":
    main()
