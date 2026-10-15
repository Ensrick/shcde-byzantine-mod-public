"""Build a grounded 1–48 rawhide pile, cut into four native Stockpile tiles.

The underlying Firefly base sprites are read locally. All raster outputs go
to ignored _work; no game or installed asset is modified.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont


HERE = Path(__file__).resolve().parent
PROGRESSION = HERE.parent
WORLD = PROGRESSION.parent
ROOT = HERE.parents[6]
NATIVE = ROOT / "art/medium_armor/_native/armory"
OUT = ROOT / "_work/rawhide-stockpile-r12"
APPROVED = PROGRESSION / "r8/approved_hide.png"
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
PARCEL = PROGRESSION / "r4/four_hide_parcel_tan.png"
LOOSE_STACKS = [APPROVED, PROGRESSION / "r8/two_hides_flush.png",
                PROGRESSION / "r8/three_hides_flush.png"]
SINGLE_VARIANTS = [APPROVED,
                   PROGRESSION / "r8/hide_2_equal_footprint.png",
                   PROGRESSION / "r8/hide_3_equal_footprint.png"]

# Native quartet order, verified by assembling both empty bases and stone/iron
# 1- and 48-unit families. The first three tiles contain cropped pile columns;
# the front tile carries the exposed lip of the shared platform.
TILES = {"back": (8, 32, 150),
         "left": (6, 0, 166),
         "right": (7, 64, 166),
         "front": (5, 32, 182)}
TILE_ORDER = ("back", "left", "right", "front")
SCENE_W, SCENE_H = 128, 190
TILE_H = 150

# Match the 3x3 back-to-front occupancy seen in the native stone count 1-9.
# One location holds 1-3 loose hides, then becomes one four-hide parcel.
GRID = [(row, col) for row in range(3) for col in range(3)]
SINGLE_W, PARCEL_W = 29, 31
SAMPLE_COUNTS = (1, 2, 3, 4, 5, 8, 12, 16, 24, 32, 36, 40, 44, 48)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def trim(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    bounds = rgba.getchannel("A").point(lambda a: 255 if a >= 12 else 0).getbbox()
    if bounds is None:
        raise ValueError("Empty source art")
    return rgba.crop(bounds)


def shrink(path: Path, width: int, height: int) -> Image.Image:
    # Lanczos retains broad folds; increased midtone contrast and post-resize
    # sharpening make them readable at the native 29-31px widths. Keep the
    # source alpha/frayed silhouette separate so the edge is not haloed.
    rgba = trim(Image.open(path)).resize((width, height), Image.Resampling.LANCZOS)
    rgb = ImageEnhance.Contrast(rgba.convert("RGB")).enhance(1.18)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=0.55, percent=255, threshold=1))
    if path == PARCEL:
        # Keep light-tan highlights, but deepen folds and lower sidewalls. At
        # native scale the prior parcel blended into the stone platform.
        pixels = rgb.load()
        for y in range(height):
            for x in range(width):
                r, g, b = pixels[x, y]
                luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
                fold = min(1.0, max(0.0, (210 - luminance) / 95)) * 0.35
                side = max(0.0, (y - 12) / 8) * 0.14
                factor = 1.0 - min(0.48, fold + side)
                pixels[x, y] = (round(r * factor), round(g * factor), round(b * factor))
        rgb = ImageEnhance.Brightness(rgb).enhance(0.82)
        rgb = ImageEnhance.Color(rgb).enhance(1.30)
    rgb.putalpha(rgba.getchannel("A"))
    return rgb


def art() -> tuple[list[Image.Image], list[Image.Image], Image.Image]:
    if hashlib.sha256(APPROVED.read_bytes()).hexdigest() != APPROVED_SHA256:
        raise AssertionError("Approved first hide was changed")
    stacks = [shrink(path, SINGLE_W, height)
              for path, height in zip(LOOSE_STACKS, (15, 18, 21))]
    singles = [shrink(path, SINGLE_W, 15) for path in SINGLE_VARIANTS]
    parcel = shrink(PARCEL, PARCEL_W, 20)
    return stacks, singles, parcel


def location(row: int, col: int) -> tuple[int, int]:
    return 64 + (col - row) * 20, 138 + (row + col) * 8


def goods(count: int, images: tuple) -> Image.Image:
    if not 1 <= count <= 48:
        raise ValueError(count)
    stacks, singles, parcel = images
    canvas = Image.new("RGBA", (SCENE_W, SCENE_H))
    parcels = min(count // 4, 9)
    remainder = count % 4 if count <= 36 else count - 36
    objects: list[tuple[int, int, int, Image.Image]] = []

    for row, col in GRID[:parcels]:
        x, bottom = location(row, col)
        objects.append((0, bottom, x, parcel))
    if count <= 36 and remainder:
        row, col = GRID[parcels]
        x, bottom = location(row, col)
        objects.append((0, bottom, x, stacks[remainder - 1]))
    if count > 36:
        # Loose hides must be *above* the nine packages in paint order. Their
        # bottom edge settles into the package tops; the last three settle on
        # the earlier hides. In r11 they were sorted by their higher y and
        # partially painted behind the packages, making them seem airborne.
        for index in range(remainder):
            row, col = GRID[index % 9]
            x, bottom = location(row, col)
            if index < 9:
                x += (-2, 1, 2, -1, 0, 2, -1, 1, -2)[index]
                bottom -= 4
            else:
                x += (-1, 0, 2)[index - 9]
                bottom -= 11
            objects.append((1, bottom, x, singles[index % 3]))

    # Isometric back-to-front painter order. All objects are rendered in the
    # complete 128px-wide composition *before* tile cutting.
    for layer, bottom, x, image in sorted(objects, key=lambda item: (item[0], item[1])):
        left, top = x - image.width // 2, bottom - image.height
        if layer:
            # A loose hide must touch the existing pile with actual opaque
            # pixels. Bounding-box overlap alone allowed the r11 silhouettes
            # to hover over transparent corners.
            prior = canvas.getchannel("A").crop((left, top, left + image.width, top + image.height))
            contact = sum(a >= 128 and b >= 128
                          for a, b in zip(prior.tobytes(), image.getchannel("A").tobytes()))
            if contact < 10:
                raise AssertionError(f"Loose hide has only {contact} supporting pixels")
        shadow = Image.new("RGBA", image.size, (50, 34, 21, 0))
        soft_alpha = image.getchannel("A").filter(ImageFilter.GaussianBlur(0.7))
        shadow.putalpha(soft_alpha.point(lambda value: round(value * (0.52 if layer else 0.40))))
        canvas.alpha_composite(shadow, (left, top + (2 if layer else 1)))
        canvas.alpha_composite(image, (left, top))
    if canvas.getchannel("A").getbbox() is None:
        raise AssertionError("Empty quantity")
    return canvas


def native_base(base_id: int) -> Image.Image:
    image = Image.open(NATIVE / f"tile_goods {base_id:03}.png").convert("RGBA")
    if image.width != 64 or not 32 <= image.height <= 48:
        raise AssertionError((base_id, image.size))
    return image


def split_goods(whole: Image.Image) -> dict[str, Image.Image]:
    """Cut the entire rendered pile into seam-matching 64px tile columns.

    The native stone 48 quartet has a middle 64px back column, left/right
    outer 32px columns, and a front 64px lip. This partition reproduces that
    ownership pattern. The central column passes to the front tile below the
    back tile's ground pivot; otherwise pixels below that pivot would be lost.
    """
    pieces = {name: Image.new("RGBA", (64, TILE_H)) for name in TILE_ORDER}
    for name in ("back", "left", "right", "front"):
        _base_id, global_x, bottom = TILES[name]
        origin_y = bottom - TILE_H
        if name == "back":
            segment = whole.crop((32, origin_y, 96, bottom))
            pieces[name].alpha_composite(segment, (0, 0))
        elif name == "left":
            segment = whole.crop((0, origin_y, 32, origin_y + TILE_H))
            pieces[name].alpha_composite(segment, (0, 0))
        elif name == "right":
            segment = whole.crop((96, origin_y, 128, origin_y + TILE_H))
            pieces[name].alpha_composite(segment, (32, 0))
        else:
            segment = whole.crop((32, 150, 96, 182))
            pieces[name].alpha_composite(segment, (0, 150 - origin_y))
    # Every source pixel should belong to exactly one of the three columns.
    joined = Image.new("RGBA", whole.size)
    for name in TILE_ORDER:
        _base_id, global_x, bottom = TILES[name]
        joined.alpha_composite(pieces[name], (global_x, bottom - TILE_H))
    color_diff = ImageChops.difference(joined.convert("RGB"), whole.convert("RGB"))
    alpha_diff = ImageChops.difference(joined.getchannel("A"), whole.getchannel("A"))
    if color_diff.getbbox() or alpha_diff.getbbox():
        raise AssertionError("Four-tile split lost or duplicated pile pixels")
    return pieces


def quartet(count: int, images: tuple) -> dict[str, Image.Image]:
    cut = split_goods(goods(count, images))
    for name in TILE_ORDER:
        base_id, _global_x, _bottom = TILES[name]
        sprite = Image.new("RGBA", (64, TILE_H))
        base = native_base(base_id)
        sprite.alpha_composite(base, (0, TILE_H - base.height))
        sprite.alpha_composite(cut[name])
        bbox = sprite.getchannel("A").getbbox()
        if bbox is None:
            raise AssertionError((count, name))
        cut[name] = sprite.crop((0, bbox[1], 64, TILE_H))
    return cut


def assemble(pieces: dict[str, Image.Image]) -> Image.Image:
    assembled = Image.new("RGBA", (SCENE_W, SCENE_H))
    for name in TILE_ORDER:
        _base_id, global_x, bottom = TILES[name]
        sprite = pieces[name]
        assembled.alpha_composite(sprite, (global_x, bottom - sprite.height))
    bounds = assembled.getchannel("A").getbbox()
    if bounds is None:
        raise AssertionError("Empty assembled quartet")
    return assembled.crop((0, bounds[1], SCENE_W, bounds[3]))


def contact_sheet(start: int, end: int, images: tuple) -> Image.Image:
    cols, rows = 6, 4
    card_w, card_h = 278, 330
    out = Image.new("RGB", (cols * card_w, rows * card_h + 70), (20, 26, 26))
    draw = ImageDraw.Draw(out)
    draw.text((18, 12), f"RAWHIDE {start:02d}-{end:02d} | FOUR-TILE STOCKPILE STACK",
              font=font(23), fill=(243, 232, 211))
    draw.text((18, 43), "Full pile composed first, then cut into four 64px resource sprites. Top 1x, bottom 2x.",
              font=font(14), fill=(184, 199, 185))
    for offset, count in enumerate(range(start, end + 1)):
        row, col = divmod(offset, cols)
        x, y = col * card_w, 70 + row * card_h
        draw.rectangle((x + 2, y + 2, x + card_w - 3, y + card_h - 3),
                       fill=(33, 39, 37), outline=(80, 93, 83))
        draw.text((x + 13, y + 10), f"{count:02d} / 48", font=font(18),
                  fill=(242, 230, 208))
        scene = assemble(quartet(count, images))
        out.paste(scene, (x + (card_w - scene.width) // 2, y + 38), scene)
        zoom = scene.resize((scene.width * 2, scene.height * 2),
                            Image.Resampling.NEAREST)
        out.paste(zoom, (x + (card_w - zoom.width) // 2,
                         y + card_h - 8 - zoom.height), zoom)
    return out


def split_board(count: int, images: tuple) -> Image.Image:
    pieces = quartet(count, images)
    scene = assemble(pieces)
    out = Image.new("RGB", (1100, 390), (22, 27, 27))
    draw = ImageDraw.Draw(out)
    draw.text((18, 14), f"RAWHIDE {count:02d}: FOUR CROPPED TILES -> COMPLETE STACK",
              font=font(23), fill=(244, 231, 209))
    for col, name in enumerate(TILE_ORDER):
        x = 20 + col * 150
        draw.text((x, 56), name.upper(), font=font(16), fill=(189, 203, 187))
        piece = pieces[name]
        scaled = piece.resize((128, piece.height * 2), Image.Resampling.NEAREST)
        out.paste(scaled, (x, 336 - scaled.height), scaled)
    draw.text((680, 56), "REASSEMBLED", font=font(16), fill=(189, 203, 187))
    scaled = scene.resize((256, scene.height * 2), Image.Resampling.NEAREST)
    out.paste(scaled, (698, 336 - scaled.height), scaled)
    return out


def animation(images: tuple) -> None:
    frames: list[Image.Image] = []
    for count in range(1, 49):
        scene = assemble(quartet(count, images))
        frame = Image.new("RGB", (510, 350), (23, 29, 28))
        draw = ImageDraw.Draw(frame)
        draw.text((17, 14), f"RAWHIDE {count:02d} / 48", font=font(25),
                  fill=(243, 231, 210))
        draw.text((17, 48), "Four Stockpile squares, one joined pile", font=font(15),
                  fill=(184, 199, 185))
        frame.paste(scene, (358, 290 - scene.height), scene)
        scaled = scene.resize((scene.width * 2, scene.height * 2),
                              Image.Resampling.NEAREST)
        frame.paste(scaled, (21, 338 - scaled.height), scaled)
        draw.text((345, 301), "1x size", font=font(13), fill=(184, 199, 185))
        frames.append(frame)
    frames[0].save(OUT / "rawhide_1_to_48_four_tile.gif", save_all=True,
                   append_images=frames[1:], duration=320, loop=0,
                   optimize=True, disposal=2)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    images = art()
    previous: bytes | None = None
    for count in range(1, 49):
        pieces = quartet(count, images)
        if any(piece.width != 64 for piece in pieces.values()):
            raise AssertionError(f"Quantity {count} has a non-native tile width")
        scene = assemble(pieces)
        normalized = Image.new("RGBA", (SCENE_W, SCENE_H))
        normalized.alpha_composite(scene, (0, SCENE_H - scene.height))
        visible = normalized.tobytes()
        if previous == visible:
            raise AssertionError(f"Quantity {count} is visually identical to {count - 1}")
        previous = visible
    contact_sheet(1, 24, images).save(OUT / "four_tile_counts_01_24.png")
    contact_sheet(25, 48, images).save(OUT / "four_tile_counts_25_48.png")
    for count in (1, 4, 36, 48):
        split_board(count, images).save(OUT / f"cut_and_join_{count:02d}.png")
        pieces = quartet(count, images)
        for name in TILE_ORDER:
            pieces[name].save(OUT / f"count_{count:02d}_{name}.png")
    animation(images)
    print(f"Rendered four-tile stack previews to {OUT}")


if __name__ == "__main__":
    main()
