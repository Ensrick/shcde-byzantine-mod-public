"""Offline centering trial from the frozen r16 sources; writes no game files."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
R16_SCRIPT = HERE.parent / "r16/contact_on_native_floor.py"
spec = importlib.util.spec_from_file_location("rawhide_r16", R16_SCRIPT)
assert spec and spec.loader
r16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r16)
r15 = r16.r15
layout = r16.layout

COUNTS = (1, 4, 8, 12, 24, 48)
TILE_CENTERS = {role: left + 32 for role, (_id, left, _bottom) in layout.TILES.items()}
GROUNDS = {role: r16.POSITIONS[role][1] for role in layout.ORDER}


def visual_centroid_x(art: Image.Image) -> float:
    """Use visible alpha mass, rather than the cropped image rectangle."""
    alpha = np.asarray(art.getchannel("A"), dtype=np.float64)
    mass = alpha.sum()
    if mass <= 0:
        raise AssertionError("empty hide art")
    return float((alpha * np.arange(art.width, dtype=np.float64)).sum() / mass)


def placement(role: str, art: Image.Image) -> tuple[int, int, float]:
    _id, global_left, global_bottom = layout.TILES[role]
    center_local = TILE_CENTERS[role] - global_left
    alpha_center = visual_centroid_x(art)
    left = round(center_local - alpha_center)
    if not 0 <= left <= 64 - art.width:
        raise AssertionError(f"{role}: centered hide crosses its tile")
    offset = left + alpha_center - center_local
    if abs(offset) > 0.5:
        raise AssertionError(f"{role}: visible hide is {offset:.2f}px off-center")
    ground = GROUNDS[role]
    if not 3 <= global_bottom - ground <= 7:
        raise AssertionError(f"{role}: invalid native-lip clearance")
    return left, ground, offset


def contact_tile(role: str, art: Image.Image | None, amount: int) -> Image.Image:
    native_id, _global_left, global_bottom = layout.TILES[role]
    native_path = layout.NATIVE / f"tile_goods {native_id:03}.png"
    native = Image.open(native_path).convert("RGBA")
    if art is None:
        assert amount == 0
        return native
    assert amount >= 1
    left, ground, _offset = placement(role, art)
    earliest = min(global_bottom - native.height, ground - art.height - 3)
    tile = Image.new("RGBA", (64, global_bottom - earliest))
    tile.alpha_composite(native, (0, tile.height - native.height))
    top = ground - earliest - art.height

    # A single flat hide has no detached cast/contact shadow. Keep the r16
    # silhouette contact treatment only beneath stacked hides.
    if amount > 1:
        alpha = art.getchannel("A")
        soft = alpha.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.8))
        shadow = Image.new("RGBA", art.size, (38, 30, 22, 0))
        shadow.putalpha(soft.point(lambda value: round(value * 0.57)))
        tile.alpha_composite(shadow, (left, top + 2))
        core = Image.new("RGBA", art.size, (36, 27, 19, 0))
        core.putalpha(alpha.filter(ImageFilter.MaxFilter(3)).point(lambda value: round(value * 0.25)))
        tile.alpha_composite(core, (left, top + 1))
    tile.alpha_composite(art, (left, top))
    return tile


def quartet(total: int, sources: tuple[Image.Image, ...]) -> dict[str, Image.Image]:
    if not 1 <= total <= 48:
        raise ValueError(total)
    tiles = {}
    for index, role in enumerate(layout.ORDER):
        amount = total // 4 + int(index < total % 4)
        art = r15.stack_art(amount, index, sources) if amount else None
        tiles[role] = contact_tile(role, art, amount)
    return tiles


def scene(tiles: dict[str, Image.Image]) -> Image.Image:
    return r16.scene(tiles)


def crop_scene(tiles: dict[str, Image.Image]) -> Image.Image:
    image = scene(tiles)
    bounds = image.getchannel("A").getbbox()
    assert bounds
    return image.crop(bounds)


def proof(sources: tuple[Image.Image, ...]) -> dict:
    previous = None
    max_offset = 0.0
    for total in range(1, 49):
        tiles = quartet(total, sources)
        if any(tile.width != 64 for tile in tiles.values()):
            raise AssertionError(f"non-native tile width at quantity {total}")
        current = scene(tiles).tobytes()
        if current == previous:
            raise AssertionError(f"no appearance change at quantity {total}")
        previous = current
        for index, role in enumerate(layout.ORDER):
            amount = total // 4 + int(index < total % 4)
            if amount:
                art = r15.stack_art(amount, index, sources)
                max_offset = max(max_offset, abs(placement(role, art)[2]))
    # Direct independent check: for quantities 1..4, each one-hide tile is
    # exactly native floor plus art. Any cast-shadow pixels fail this equality.
    for total in range(1, 5):
        for index, role in enumerate(layout.ORDER):
            amount = total // 4 + int(index < total % 4)
            if amount != 1:
                continue
            art = r15.stack_art(1, index, sources)
            native_id, _x, bottom = layout.TILES[role]
            native = Image.open(layout.NATIVE / f"tile_goods {native_id:03}.png").convert("RGBA")
            left, ground, _ = placement(role, art)
            actual = quartet(total, sources)[role]
            expected = Image.new("RGBA", actual.size)
            expected.alpha_composite(native, (0, actual.height - native.height))
            expected.alpha_composite(art, (left, ground - (bottom - actual.height) - art.height))
            if expected.tobytes() != actual.tobytes():
                raise AssertionError(f"unexpected shadow beneath single hide on {role}")
    return {
        "status": "offline r17 art candidate; author review pending",
        "base_r16_source_sha256": hashlib.sha256(R16_SCRIPT.read_bytes()).hexdigest(),
        "hide_source_sha256": {name: hashlib.sha256((r15.HERE / name).read_bytes()).hexdigest()
                               for name in r15.NAMES},
        "native_floor_sha256": {role: hashlib.sha256((layout.NATIVE / f"tile_goods {layout.TILES[role][0]:03}.png").read_bytes()).hexdigest()
                                for role in layout.ORDER},
        "tile_centers_x": TILE_CENTERS,
        "r16_centers_x": {role: r16.POSITIONS[role][0] for role in layout.ORDER},
        "maximum_visible_centroid_offset_pixels": round(max_offset, 4),
        "checked_quantities": 48,
        "single_hide_shadows": False,
        "tile_width": 64,
        "game_integrated": False,
    }


def board(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1340, 1030), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    pale, muted = (244, 232, 213), (191, 209, 194)
    draw.text((16, 10), "RAWHIDE r17 | hides centered on their native Stockpile quarters",
              font=r16.font(24), fill=pale)
    draw.text((16, 43), "Each visible hide is centered within its own tile. Single hides have no added shadow. Offline preview only.",
              font=r16.font(16), fill=muted)
    for index, count in enumerate(COUNTS):
        col, row = index % 3, index // 3
        x, y = 15 + col * 440, 85 + row * 375
        draw.text((x + 8, y), f"{count} / 48", font=r16.font(18), fill=pale)
        image = crop_scene(quartet(count, sources))
        panel.paste(image, (x + 156, y + 5), image)
        zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
        panel.paste(zoom, (x + 18, y + 105), zoom)
    draw.text((20, 817), "UNCHANGED NATIVE GOODS AT GAME SCALE", font=r16.font(18), fill=pale)
    for index, (label, start) in enumerate((("WOOD", 137), ("STONE", 301),
                                           ("IRON", 713), ("PITCH", 201))):
        x = 24 + index * 330
        draw.text((x, 849), label, font=r16.font(16), fill=muted)
        native = layout.native_composite(start)
        panel.paste(native, (x + 75, 870), native)
    panel.save(out / "centered_1_to_48.png")


def comparison(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1040, 650), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    draw.text((18, 10), "PLACEMENT | r16 rejected offset vs r17 native tile centers",
              font=r16.font(23), fill=(244, 232, 213))
    for row, count in enumerate((4, 48)):
        for col, (label, tiles) in enumerate((("r16: sides shifted inward", r16.quartet(count, sources)),
                                              ("r17: centered quarters", quartet(count, sources)))):
            x, y = 20 + col * 510, 65 + row * 290
            draw.text((x, y), f"{count} hides | {label}", font=r16.font(17), fill=(225, 218, 203))
            image = crop_scene(tiles)
            zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
            panel.paste(zoom, (x + 60, y + 30), zoom)
    panel.save(out / "placement_before_after.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=Path("C:/CodexArtReviews/shcde-byzantine-rawhide-centered-r17"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    sources = tuple(r15.source_hide(name) for name in r15.NAMES)
    receipt = proof(sources)
    board(sources, args.out)
    comparison(sources, args.out)
    (HERE / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(args.out / "centered_1_to_48.png")


if __name__ == "__main__":
    main()
