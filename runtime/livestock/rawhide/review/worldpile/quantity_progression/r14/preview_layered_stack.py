"""Offline animal-shaped Rawhide/canvas layering on untouched native tiles.

Four stacks share the four native Stockpile tile roles. Each has up to twelve
flat hide/canvas sheets, for 48 hides total. No installed sprite, resource
count hook or approved source is changed.
"""

from __future__ import annotations

import importlib.util
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
OUT = ROOT / "_work/rawhide-stockpile-r14"
SOURCE = HERE / "whole_hide_on_canvas_source.png"
PREVIOUS = HERE.parent / "r13/render_depth_tiles.py"
spec = importlib.util.spec_from_file_location("rawhide_r13_layout", PREVIOUS)
assert spec and spec.loader
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def one_hide() -> Image.Image:
    source = Image.open(SOURCE).convert("RGBA")
    alpha = source.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value >= 12 else 0).getbbox()
    if bounds is None:
        raise AssertionError("Empty source art")
    source = source.crop(bounds)
    source.putalpha(source.getchannel("A").point(lambda value: value if value >= 12 else 0))
    # The native stone platform is pale beige. Grade ONLY this foreground
    # layer to separate both reddish hide and grey canvas at native 1x size.
    alpha = source.getchannel("A")
    color = ImageEnhance.Contrast(source.convert("RGB")).enhance(1.18)
    color = ImageEnhance.Brightness(color).enhance(0.84)
    color = ImageEnhance.Color(color).enhance(1.12)
    # Native stockpile goods have a clear upper-left key and substantially
    # darker near/right edges. Apply that on the foreground alone.
    rgb = np.asarray(color, dtype=np.float32)
    x = np.linspace(0.0, 1.0, color.width, dtype=np.float32)[None, :, None]
    y = np.linspace(0.0, 1.0, color.height, dtype=np.float32)[:, None, None]
    shade = 1.04 - 0.12 * x - 0.26 * y
    color = Image.fromarray(np.uint8(np.clip(rgb * shade, 0, 255)), "RGB")
    color.putalpha(alpha)
    # The source is a hide lying flat; flatten the vertical projection so
    # twelve physical sheets do not become a tower at native sprite scale.
    return color.resize((46, 24), Image.Resampling.LANCZOS)


def hide_stack(amount: int, hide: Image.Image) -> Image.Image:
    if not 1 <= amount <= 12:
        raise ValueError(amount)
    # Every stack is one hide wide. Each sheet adds one native pixel of height,
    # so 4, 8 and 12 visually differ. Drawing the top hide last retains its
    # animal-shaped silhouette; the side faces stay much darker than the top.
    offsets = list(range(amount))
    image = Image.new("RGBA", (hide.width + 2, hide.height + offsets[-1]))
    for index in reversed(range(amount)):
        # One-pixel left/centre/right changes break up a sheer canvas wall
        # without shifting the stack off its tile or changing its footprint.
        x = (0, 1, 2)[index % 3]
        image.alpha_composite(hide, (x, offsets[index]))
    bounds = image.getchannel("A").getbbox()
    if bounds is None:
        raise AssertionError("Layered stack is empty")
    return image.crop(bounds)


def on_native_platform(total: int, hide: Image.Image) -> tuple[dict[str, Image.Image], Image.Image]:
    if not 1 <= total <= 48:
        raise ValueError(total)
    objects = {role: [] for role in layout.ORDER}
    positions = {"back": (64, 143), "left": (32, 159),
                 "right": (96, 159), "front": (64, 175)}
    for index, role in enumerate(layout.ORDER):
        amount = total // 4 + int(index < total % 4)
        if amount:
            x, bottom = positions[role]
            objects[role].append((x, bottom, hide_stack(amount, hide)))
    tiles = {role: layout.tile_sprite(role, objects[role]) for role in layout.ORDER}
    return tiles, layout.joined(tiles)


def review_board(hide: Image.Image) -> None:
    counts = (1, 4, 8, 12, 24, 48)
    board = Image.new("RGB", (1632, 610), (24, 30, 29))
    draw = ImageDraw.Draw(board)
    draw.text((20, 12), "ANIMAL-SHAPED HIDES + CANVAS | FOUR NATIVE TILE STACKS", font=font(24),
              fill=(246, 233, 212))
    draw.text((20, 48), "Native platform unchanged. One flat hide added to each stack per layer; four stacks hold 12 each (48 total).",
              font=font(16), fill=(195, 211, 195))
    for index, count in enumerate(counts):
        x = 8 + index * 272
        _tiles, scene = on_native_platform(count, hide)
        layer = (count + 3) // 4
        draw.text((x, 88), f"{count} HIDE{'S' if count != 1 else ''} | {layer} PER STACK",
                  font=font(17), fill=(240, 224, 203))
        board.paste(scene, (x + 70, 132), scene)
        zoom = scene.resize((scene.width * 2, scene.height * 2), Image.Resampling.NEAREST)
        board.paste(zoom, (x + 5, 322), zoom)
    draw.text((20, 536), "SINGLE HIDE ON CANVAS, NATIVE 46px WIDTH (TRANSPARENT FOREGROUND):",
              font=font(16), fill=(195, 211, 195))
    board.paste(hide, (650, 530), hide)
    large = hide.resize((hide.width * 3, hide.height * 3), Image.Resampling.NEAREST)
    board.paste(large, (730, 515), large)
    board.save(OUT / "four_stacks_1_to_48.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hide = one_hide()
    hide.save(OUT / "one_hide_canvas_46px.png")
    prior = None
    for count in range(1, 49):
        tiles, scene = on_native_platform(count, hide)
        if any(tile.width != 64 for tile in tiles.values()):
            raise AssertionError(f"Non-native tile width at {count}")
        if prior == scene.tobytes():
            raise AssertionError(f"Quantity {count} has no pixel change")
        prior = scene.tobytes()
    for count in (1, 4, 8, 12, 24, 48):
        _tiles, scene = on_native_platform(count, hide)
        scene.save(OUT / f"native_platform_stack_{count:02}.png")
    review_board(hide)
    (OUT / "receipt.json").write_text(json.dumps({
        "status": "offline art preview; author approved whole-hide concept",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "source_generated_by": "built-in image_gen; native stockpile sprites used as style reference",
        "stockpile_platform_edited": False,
        "stockpile_platform_sha256": {
            role: hashlib.sha256((layout.NATIVE / f"tile_goods {layout.TILES[role][0]:03}.png").read_bytes()).hexdigest()
            for role in layout.ORDER
        },
        "counts_reviewed": [1, 4, 8, 12, 24, 48],
        "pixel_distinct_counts_checked": 48,
        "stack_rule": "four native tile stacks; each fills from one to twelve hides; total max forty-eight",
        "game_integration": False,
    }, indent=2) + "\n", encoding="utf-8")
    print(OUT / "four_stacks_1_to_48.png")


if __name__ == "__main__":
    main()
