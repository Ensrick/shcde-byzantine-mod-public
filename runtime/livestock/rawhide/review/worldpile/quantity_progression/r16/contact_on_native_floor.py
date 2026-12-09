"""Offline Rawhide contact trial, reusing the r15 source hides without edits."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
R15_SCRIPT = HERE.parent / "r15/preview_varied_stacks.py"
spec = importlib.util.spec_from_file_location("rawhide_r15", R15_SCRIPT)
assert spec and spec.loader
r15 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r15)
layout = r15.layout

# The previous sheet tips ended 8, 10 and 13 pixels above their tile pivots.
# Visual inspection puts the platform front lip around the final 5-6 pixels.
# The new tips
# meet that lip instead of hanging in the open surface above it.
POSITIONS = {"back": (64, 145), "left": (41, 161),
             "right": (87, 161), "front": (64, 176)}
COUNTS = (1, 4, 8, 12, 24, 48)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def contact_tile(role: str, art: Image.Image | None,
                 positions: dict[str, tuple[int, int]] = POSITIONS) -> Image.Image:
    native_id, global_left, global_bottom = layout.TILES[role]
    native = Image.open(layout.NATIVE / f"tile_goods {native_id:03}.png").convert("RGBA")
    if art is None:
        return native
    centre, ground = positions[role]
    # Allow a two-pixel shadow below the foreground while preserving the
    # game's bottom pivot and exact original floor pixels under the overlay.
    earliest = min(global_bottom - native.height, ground - art.height - 3)
    tile = Image.new("RGBA", (64, global_bottom - earliest))
    tile.alpha_composite(native, (0, tile.height - native.height))
    left = centre - global_left - art.width // 2
    top = ground - earliest - art.height
    if left < 0 or left + art.width > 64:
        raise AssertionError(f"{role}: hide crosses its own tile")
    if not 3 <= global_bottom - ground <= 7:
        raise AssertionError(f"{role}: hide does not touch the top of the native front lip")

    # A one-pixel displacement of the actual canvas silhouette makes the
    # dark edge adhere to every frayed corner. The old centred ellipse left a
    # gap and was mostly concealed by the opaque canvas.
    alpha = art.getchannel("A")
    soft = alpha.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.8))
    shadow = Image.new("RGBA", art.size, (38, 30, 22, 0))
    shadow.putalpha(soft.point(lambda value: round(value * 0.57)))
    tile.alpha_composite(shadow, (left, top + 2))
    # Small dense line exactly at the front contact, especially visible under
    # a one-hide sheet. The line follows the object, not a separate oval.
    core = Image.new("RGBA", art.size, (36, 27, 19, 0))
    core.putalpha(alpha.filter(ImageFilter.MaxFilter(3)).point(lambda value: round(value * 0.25)))
    tile.alpha_composite(core, (left, top + 1))
    tile.alpha_composite(art, (left, top))
    return tile


def quartet(total: int, sources: tuple[Image.Image, ...],
            positions: dict[str, tuple[int, int]] = POSITIONS) -> dict[str, Image.Image]:
    if not 1 <= total <= 48:
        raise ValueError(total)
    tiles = {}
    for index, role in enumerate(layout.ORDER):
        amount = total // 4 + int(index < total % 4)
        art = r15.stack_art(amount, index, sources) if amount else None
        tiles[role] = contact_tile(role, art, positions)
    return tiles


def scene(tiles: dict[str, Image.Image]) -> Image.Image:
    canvas = Image.new("RGBA", layout.SCENE_SIZE)
    for role in layout.ORDER:
        _native_id, left, bottom = layout.TILES[role]
        image = tiles[role]
        canvas.alpha_composite(image, (left, bottom - image.height))
    return canvas


def proof(sources: tuple[Image.Image, ...]) -> dict:
    old_clearance = {role: layout.TILES[role][2] - r15.POSITIONS[role][1]
                     for role in layout.ORDER}
    new_clearance = {role: layout.TILES[role][2] - POSITIONS[role][1]
                     for role in layout.ORDER}
    if not all(value > 7 for value in old_clearance.values()):
        raise AssertionError("Expected r15 high placement was not reproduced")
    if not all(3 <= value <= 7 for value in new_clearance.values()):
        raise AssertionError("Candidate failed native-lip contact range")
    previous = None
    for quantity in range(1, 49):
        tiles = quartet(quantity, sources)
        if any(image.width != 64 for image in tiles.values()):
            raise AssertionError(f"Non-native tile width: {quantity}")
        current = scene(tiles).tobytes()
        if current == previous:
            raise AssertionError(f"No visual progression: {quantity}")
        previous = current
    return {
        "source_sha256": {name: hashlib.sha256((r15.HERE / name).read_bytes()).hexdigest()
                          for name in r15.NAMES},
        "native_floor_sha256": {role: hashlib.sha256(
            (layout.NATIVE / f"tile_goods {layout.TILES[role][0]:03}.png").read_bytes()).hexdigest()
            for role in layout.ORDER},
        "checked_quantities": 48,
        "tile_width": 64,
        "r15_bottom_clearance_pixels": old_clearance,
        "r16_bottom_clearance_pixels": new_clearance,
        "contact_positions": POSITIONS,
        "native_floor_files_modified": False,
        "game_integrated": False,
    }


def board(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1340, 1030), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    pale = (244, 232, 213)
    muted = (191, 209, 194)
    draw.text((16, 10), "RAWHIDE r16 | contact on the four native Stockpile tiles",
              font=font(24), fill=pale)
    draw.text((16, 43), "Same four hide sources and 4 x 12 rule. The canvas tips meet the native tile lip; silhouette shadows touch the canvas.",
              font=font(16), fill=muted)
    for index, count in enumerate(COUNTS):
        col, row = index % 3, index // 3
        x, y = 15 + col * 440, 85 + row * 375
        draw.text((x + 8, y), f"{count} / 48", font=font(18), fill=pale)
        image = scene(quartet(count, sources))
        bounds = image.getchannel("A").getbbox()
        assert bounds
        image = image.crop(bounds)
        panel.paste(image, (x + 156, y + 5), image)
        zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
        panel.paste(zoom, (x + 18, y + 105), zoom)
    draw.text((20, 817), "UNCHANGED NATIVE GOODS AT GAME SCALE", font=font(18), fill=pale)
    for index, (label, start) in enumerate((("WOOD", 137), ("STONE", 301),
                                           ("IRON", 713), ("PITCH", 201))):
        x = 24 + index * 330
        draw.text((x, 849), label, font=font(16), fill=muted)
        native = layout.native_composite(start)
        panel.paste(native, (x + 75, 870), native)
    panel.save(out / "contact_1_to_48.png")


def comparison(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1040, 650), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    draw.text((18, 10), "CONTACT CHECK | r15 rejected placement vs r16 candidate",
              font=font(23), fill=(244, 232, 213))
    for row, count in enumerate((4, 48)):
        for col, (label, tiles) in enumerate((
            ("r15: raised", r15.four_tiles(count, sources)),
            ("r16: lip contact", quartet(count, sources)),
        )):
            x, y = 20 + col * 510, 65 + row * 290
            draw.text((x, y), f"{count} hides  |  {label}", font=font(17),
                      fill=(225, 218, 203))
            image = scene(tiles)
            bounds = image.getchannel("A").getbbox()
            assert bounds
            image = image.crop(bounds)
            zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
            panel.paste(zoom, (x + 60, y + 30), zoom)
    panel.save(out / "contact_before_after.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=Path("C:/CodexArtReviews/shcde-byzantine-rawhide-contact-r16"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sources = tuple(r15.source_hide(name) for name in r15.NAMES)
    receipt = proof(sources)
    board(sources, args.out)
    comparison(sources, args.out)
    (HERE / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(args.out / "contact_1_to_48.png")


if __name__ == "__main__":
    main()
