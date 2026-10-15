"""Offline four-tile Rawhide review, preserving the native Stockpile floor."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
OUT = ROOT / "_work/rawhide-stockpile-r15"
NAMES = ("hide_a.png", "hide_b.png", "hide_c.png", "hide_d.png")
PRIOR = HERE.parent / "r13/render_depth_tiles.py"
spec = importlib.util.spec_from_file_location("rawhide_native_layout", PRIOR)
assert spec and spec.loader
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)

# These centres stay inside their respective independent 64px sprite. Bringing
# left/right inward makes the four piles read as one connected cluster.
POSITIONS = {"back": (64, 142), "left": (41, 156),
             "right": (87, 156), "front": (64, 169)}
SOURCE_SIZE = (44, 23)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def source_hide(name: str) -> Image.Image:
    image = Image.open(HERE / name).convert("RGBA")
    alpha = image.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value >= 12 else 0).getbbox()
    if bounds is None:
        raise AssertionError(f"Empty source: {name}")
    image = image.crop(bounds)
    alpha = image.getchannel("A").point(lambda value: value if value >= 12 else 0)
    color = ImageEnhance.Contrast(image.convert("RGB")).enhance(1.05)
    color = ImageEnhance.Brightness(color).enhance(1.08)
    color = ImageEnhance.Color(color).enhance(0.94)
    rgb = np.asarray(color, dtype=np.float32)
    # Natural hide tones help the four contours stay legible at only 44px.
    # The warm-only mask leaves the common grey canvas nearly unchanged.
    tint = {
        "hide_a.png": (1.00, 1.00, 1.00),
        "hide_b.png": (1.07, 1.03, 0.88),
        "hide_c.png": (0.95, 1.03, 1.04),
        "hide_d.png": (1.08, 0.96, 0.91),
    }[name]
    warm_mask = np.clip((rgb[:, :, 0] - rgb[:, :, 1] - 8.0) / 30.0, 0, 1)[:, :, None]
    rgb = rgb * (1.0 + warm_mask * (np.asarray(tint, dtype=np.float32) - 1.0))
    x = np.linspace(0.0, 1.0, color.width, dtype=np.float32)[None, :, None]
    y = np.linspace(0.0, 1.0, color.height, dtype=np.float32)[:, None, None]
    shade = 1.04 - 0.04 * x - 0.08 * y
    graded = Image.fromarray(np.uint8(np.clip(rgb * shade, 0, 255)), "RGB")
    graded.putalpha(alpha)
    small = graded.resize(SOURCE_SIZE, Image.Resampling.LANCZOS)
    crisp = small.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.6, percent=85, threshold=1))
    crisp.putalpha(small.getchannel("A"))
    return crisp


def stack_art(amount: int, stack_index: int, sources: tuple[Image.Image, ...]) -> Image.Image:
    if not 1 <= amount <= 12:
        raise ValueError(amount)
    # Different source contours rotate through the layers; the topmost source
    # remains different across the four piles at each equal-count stage.
    art = Image.new("RGBA", (SOURCE_SIZE[0] + 2, SOURCE_SIZE[1] + amount - 1))
    for layer in reversed(range(amount)):
        sheet = sources[(stack_index + layer) % len(sources)]
        art.alpha_composite(sheet, (layer % 3, layer))
    bounds = art.getchannel("A").getbbox()
    assert bounds
    return art.crop(bounds)


def tile_sprite(role: str, art: Image.Image | None) -> Image.Image:
    base_id, global_left, global_bottom = layout.TILES[role]
    native_path = layout.NATIVE / f"tile_goods {base_id:03}.png"
    base = Image.open(native_path).convert("RGBA")
    if base.width != 64:
        raise AssertionError(native_path)
    if art is None:
        return base
    centre, ground = POSITIONS[role]
    earliest = min(global_bottom - base.height, ground - art.height - 3)
    tile = Image.new("RGBA", (64, global_bottom - earliest))
    tile.alpha_composite(base, (0, tile.height - base.height))
    left = centre - global_left - art.width // 2
    top = ground - earliest - art.height
    if left < 0 or left + art.width > 64:
        raise AssertionError(f"{role}: art crosses native tile bounds")
    # Wider diffuse contact under the canvas plus a dark thin contact core.
    # Both are separate from the native floor and applied before the goods.
    shadow = Image.new("RGBA", tile.size)
    draw = ImageDraw.Draw(shadow)
    centre_local = centre - global_left
    y = ground - earliest
    draw.ellipse((centre_local - 22, y - 7, centre_local + 22, y + 3),
                 fill=(40, 31, 22, 142))
    shadow = shadow.filter(ImageFilter.GaussianBlur(1.3))
    tile.alpha_composite(shadow)
    core = Image.new("RGBA", tile.size)
    ImageDraw.Draw(core).ellipse((centre_local - 19, y - 4,
                                  centre_local + 19, y + 2), fill=(37, 28, 19, 68))
    tile.alpha_composite(core)
    tile.alpha_composite(art, (left, top))
    return tile


def four_tiles(total: int, sources: tuple[Image.Image, ...]) -> dict[str, Image.Image]:
    if not 1 <= total <= 48:
        raise ValueError(total)
    tiles = {}
    for index, role in enumerate(layout.ORDER):
        amount = total // 4 + int(index < total % 4)
        art = stack_art(amount, index, sources) if amount else None
        tiles[role] = tile_sprite(role, art)
    return tiles


def review_board(sources: tuple[Image.Image, ...]) -> None:
    counts = (1, 4, 8, 12, 24, 48)
    board = Image.new("RGB", (1610, 910), (24, 30, 29))
    draw = ImageDraw.Draw(board)
    pale = (244, 232, 214)
    muted = (191, 210, 194)
    draw.text((18, 10), "RAWHIDE R15  |  FOUR VARIED STACKS ON NATIVE STOCKPILE TILES",
              font=font(23), fill=pale)
    draw.text((18, 46), "Brighter hide/canvas, upper-left light, contact shadows, compact four-pile arrangement. Offline art review only.",
              font=font(16), fill=muted)
    for index, count in enumerate(counts):
        x = 6 + index * 267
        joined = layout.joined(four_tiles(count, sources))
        draw.text((x + 7, 91), f"{count} / 48  ({(count + 3) // 4} per stack)",
                  font=font(17), fill=pale)
        board.paste(joined, (x + 65, 130), joined)
        zoom = joined.resize((joined.width * 2, joined.height * 2), Image.Resampling.NEAREST)
        board.paste(zoom, (x + 2, 327), zoom)
        joined.save(OUT / f"rawhide_{count:02}.png")
    draw.text((18, 558), "NATIVE GOODS, UNCHANGED, AT GAME SCALE", font=font(18), fill=pale)
    for index, (label, start) in enumerate((("WOOD", 137), ("STONE", 301),
                                           ("IRON", 713), ("PITCH", 201))):
        joined = layout.native_composite(start)
        x = 30 + index * 394
        draw.text((x, 594), label, font=font(16), fill=muted)
        board.paste(joined, (x + 110, 611), joined)
    draw.text((18, 792), "FOUR DIFFERENT HIDE/EDGE SOURCES AT NATIVE SCALE AND 3X", font=font(17), fill=pale)
    for index, source in enumerate(sources):
        x = 50 + index * 390
        draw.text((x, 828), f"VARIANT {index + 1}", font=font(14), fill=muted)
        board.paste(source, (x + 105, 831), source)
        zoom = source.resize((source.width * 3, source.height * 3), Image.Resampling.NEAREST)
        board.paste(zoom, (x + 165, 818), zoom)
    board.save(OUT / "four_stacks_1_to_48.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sources = tuple(source_hide(name) for name in NAMES)
    for index, source in enumerate(sources):
        source.save(OUT / f"hide_{index + 1}_game_scale.png")
    previous = None
    for total in range(1, 49):
        tiles = four_tiles(total, sources)
        if any(image.width != 64 for image in tiles.values()):
            raise AssertionError(f"Non-native tile width at {total}")
        scene = Image.new("RGBA", layout.SCENE_SIZE)
        for role in layout.ORDER:
            _id, x, bottom = layout.TILES[role]
            image = tiles[role]
            scene.alpha_composite(image, (x, bottom - image.height))
        current = scene.tobytes()
        if current == previous:
            raise AssertionError(f"No visible change at count {total}")
        previous = current
    review_board(sources)
    (OUT / "receipt.json").write_text(json.dumps({
        "status": "offline art review, awaiting author approval",
        "source_sha256": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in NAMES},
        "native_floor_sha256": {
            role: hashlib.sha256((layout.NATIVE / f"tile_goods {layout.TILES[role][0]:03}.png").read_bytes()).hexdigest()
            for role in layout.ORDER
        },
        "stack_rule": "four tiles, twelve flat hide/canvas sheets each, forty-eight total",
        "tested_distinct_counts": 48,
        "game_integrated": False,
    }, indent=2) + "\n", encoding="utf-8")
    print(OUT / "four_stacks_1_to_48.png")


if __name__ == "__main__":
    main()
