"""Offline rawhide trial: larger individual hides, no synthetic shadow layer."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
R17_SCRIPT = HERE.parent / "r17/center_on_native_quarters.py"
spec = importlib.util.spec_from_file_location("rawhide_r17", R17_SCRIPT)
assert spec and spec.loader
r17 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r17)
r15 = r17.r15
layout = r17.layout

# Resize directly from the original high-resolution transparent hide sources.
# The earlier 44px sheets occupied only 69% of a 64px native tile. A 60px
# source failed the centered-tile bounds guard on the back pile. At 58px the
# source occupies 91%; the small layer stagger can bring a stack to 60px.
SOURCE_SIZE = (58, 29)
r15.SOURCE_SIZE = SOURCE_SIZE
COUNTS = (1, 4, 8, 12, 24, 48)
R17_CONTACT_TILE = r17.contact_tile


def contact_tile(role: str, art: Image.Image | None, amount: int) -> Image.Image:
    native_id, _global_left, global_bottom = layout.TILES[role]
    native = Image.open(layout.NATIVE / f"tile_goods {native_id:03}.png").convert("RGBA")
    if art is None:
        assert amount == 0
        return native
    assert amount >= 1
    left, ground, _offset = r17.placement(role, art)
    earliest = min(global_bottom - native.height, ground - art.height)
    tile = Image.new("RGBA", (64, global_bottom - earliest))
    tile.alpha_composite(native, (0, tile.height - native.height))
    tile.alpha_composite(art, (left, ground - earliest - art.height))
    return tile


# Keep r17's independently checked centering, 48-quantity traversal and native
# four-sprite assembly. Only the source size and tile composite change.
r17.contact_tile = contact_tile


def validate(sources: tuple[Image.Image, ...]) -> dict:
    baseline = r17.proof(sources)
    checked_tiles = 0
    for total in range(1, 49):
        actual = r17.quartet(total, sources)
        for index, role in enumerate(layout.ORDER):
            amount = total // 4 + int(index < total % 4)
            native_id, _x, bottom = layout.TILES[role]
            native = Image.open(layout.NATIVE / f"tile_goods {native_id:03}.png").convert("RGBA")
            if amount == 0:
                expected = native
            else:
                art = r15.stack_art(amount, index, sources)
                left, ground, _ = r17.placement(role, art)
                expected = Image.new("RGBA", actual[role].size)
                expected.alpha_composite(native, (0, expected.height - native.height))
                expected.alpha_composite(art, (left, ground - (bottom - expected.height) - art.height))
            if expected.tobytes() != actual[role].tobytes():
                raise AssertionError(f"added pixels beyond native floor + hide: {total} {role}")
            checked_tiles += 1
    return {
        "status": "offline r18 art candidate; author review pending",
        "base_r17_source_sha256": hashlib.sha256(R17_SCRIPT.read_bytes()).hexdigest(),
        "hide_source_sha256": baseline["hide_source_sha256"],
        "native_floor_sha256": baseline["native_floor_sha256"],
        "source_size_pixels": list(SOURCE_SIZE),
        "native_tile_width_pixels": 64,
        "individual_hide_width_fraction_of_tile": SOURCE_SIZE[0] / 64,
        "tile_centers_x": baseline["tile_centers_x"],
        "maximum_visible_centroid_offset_pixels": baseline["maximum_visible_centroid_offset_pixels"],
        "checked_quantities": 48,
        "checked_tile_composites": checked_tiles,
        "synthetic_shadow_pixels": 0,
        "game_integrated": False,
    }


def board(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1340, 1030), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    pale, muted = (244, 232, 213), (191, 209, 194)
    draw.text((16, 10), "RAWHIDE r18 | larger hides, no added shadow",
              font=r17.r16.font(24), fill=pale)
    draw.text((16, 43), "Visible mass centered on each native tile; original high-resolution hides resized to 58px. Offline review only.",
              font=r17.r16.font(16), fill=muted)
    for index, count in enumerate(COUNTS):
        col, row = index % 3, index // 3
        x, y = 15 + col * 440, 85 + row * 375
        draw.text((x + 8, y), f"{count} / 48", font=r17.r16.font(18), fill=pale)
        image = r17.crop_scene(r17.quartet(count, sources))
        panel.paste(image, (x + 156, y + 5), image)
        zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
        panel.paste(zoom, (x + 18, y + 105), zoom)
    draw.text((20, 817), "UNCHANGED NATIVE GOODS AT GAME SCALE", font=r17.r16.font(18), fill=pale)
    for index, (label, start) in enumerate((("WOOD", 137), ("STONE", 301),
                                           ("IRON", 713), ("PITCH", 201))):
        x = 24 + index * 330
        draw.text((x, 849), label, font=r17.r16.font(16), fill=muted)
        native = layout.native_composite(start)
        panel.paste(native, (x + 75, 870), native)
    panel.save(out / "full_quarters_1_to_48.png")


def comparison(sources: tuple[Image.Image, ...], out: Path) -> None:
    r15.SOURCE_SIZE = (44, 23)
    old_sources = tuple(r15.source_hide(name) for name in r15.NAMES)
    old_tiles = {}
    for count in (4, 48):
        tiles = {}
        for index, role in enumerate(layout.ORDER):
            amount = count // 4 + int(index < count % 4)
            art = r15.stack_art(amount, index, old_sources) if amount else None
            tiles[role] = R17_CONTACT_TILE(role, art, amount)
        old_tiles[count] = tiles
    r15.SOURCE_SIZE = SOURCE_SIZE
    panel = Image.new("RGB", (1040, 650), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    draw.text((18, 10), "RAWHIDE | r17 vs r18 at four and 48 hides",
              font=r17.r16.font(23), fill=(244, 232, 213))
    for row, count in enumerate((4, 48)):
        for col, (label, tiles) in enumerate((("r17: small + extra shadow", old_tiles[count]),
                                              ("r18: large + no extra shadow", r17.quartet(count, sources)))):
            x, y = 20 + col * 510, 65 + row * 290
            draw.text((x, y), f"{count} hides | {label}", font=r17.r16.font(17), fill=(225, 218, 203))
            image = r17.crop_scene(tiles)
            zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
            panel.paste(zoom, (x + 60, y + 30), zoom)
    panel.save(out / "larger_no_shadow_before_after.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=Path("C:/CodexArtReviews/shcde-byzantine-rawhide-full-r18"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sources = tuple(r15.source_hide(name) for name in r15.NAMES)
    receipt = validate(sources)
    board(sources, args.out)
    comparison(sources, args.out)
    (HERE / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(args.out / "full_quarters_1_to_48.png")


if __name__ == "__main__":
    main()
