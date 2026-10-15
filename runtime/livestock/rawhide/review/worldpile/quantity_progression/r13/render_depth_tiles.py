"""Offline Rawhide trial using four independent SHCDE Stockpile tile layers.

The approved source hides are not changed. Output contains native Firefly floor
pixels and stays in ignored _work; nothing is installed in the game.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


HERE = Path(__file__).resolve().parent
PROGRESSION = HERE.parent
ROOT = HERE.parents[6]
NATIVE = ROOT / "art/medium_armor/_native/armory"
OUT = ROOT / "_work/rawhide-stockpile-r13"
FIRST = PROGRESSION / "r8/approved_hide.png"
FIRST_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
LOOSE_STACKS = [FIRST, PROGRESSION / "r8/two_hides_flush.png",
                PROGRESSION / "r8/three_hides_flush.png"]
SINGLE_FORMS = [FIRST, PROGRESSION / "r8/hide_2_equal_footprint.png",
                PROGRESSION / "r8/hide_3_equal_footprint.png"]
PARCEL_SOURCE = PROGRESSION / "r4/four_hide_parcel_tan.png"

# Independent tile sprites and exact native pixel anchors, verified against
# the screenshot by native_four_tile_method/reconstruct_native.py.
TILES = {"back": (8, 32, 150), "left": (6, 0, 166),
         "right": (7, 64, 166), "front": (5, 32, 182)}
ORDER = ("back", "left", "right", "front")
SCENE_SIZE = (128, 200)

# Each location belongs to a single 64px tile sprite. Back-to-front positions
# form one connected pile; this is not a four-way crop of a flat image.
# Role, global x of object centre, global bottom of object.
PARCEL_SPOTS = (
    ("back", 64, 143),
    ("left", 44, 151), ("right", 84, 151),
    ("left", 34, 166), ("right", 94, 166),
    ("front", 55, 176), ("front", 73, 176),
    ("back", 54, 134), ("back", 74, 134),
)
LOOSE_SPOTS = (
    ("back", 56, 128), ("back", 72, 128),
    ("left", 44, 145), ("right", 84, 145),
    ("left", 34, 160), ("right", 94, 160),
    ("front", 55, 171), ("front", 73, 171),
    ("back", 64, 121), ("left", 46, 139),
    ("right", 84, 139), ("back", 64, 114),
)
SAMPLES = (1, 2, 3, 4, 8, 12, 24, 36, 40, 44, 48)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def crop_visible(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    bounds = image.getchannel("A").point(lambda a: 255 if a >= 12 else 0).getbbox()
    if bounds is None:
        raise AssertionError(f"Empty source: {path}")
    return image.crop(bounds)


def scale_source(path: Path, width: int, height: int, parcel: bool = False) -> Image.Image:
    image = crop_visible(path).resize((width, height), Image.Resampling.LANCZOS)
    color = ImageEnhance.Contrast(image.convert("RGB")).enhance(1.17)
    color = color.filter(ImageFilter.UnsharpMask(radius=0.5, percent=220, threshold=1))
    if parcel:
        # Keep approved tan surfaces, deepen the twine/fold and lower edges so
        # four-hide parcels remain distinct against the stone Stockpile tile.
        color = ImageEnhance.Brightness(color).enhance(0.83)
        color = ImageEnhance.Color(color).enhance(1.20)
    color.putalpha(image.getchannel("A"))
    return color


def artwork() -> tuple[list[Image.Image], list[Image.Image], Image.Image]:
    if hashlib.sha256(FIRST.read_bytes()).hexdigest() != FIRST_SHA256:
        raise AssertionError("Approved first hide was changed")
    stacks = [scale_source(path, 33, h) for path, h in zip(LOOSE_STACKS, (16, 19, 22))]
    singles = [scale_source(path, 33, 16) for path in SINGLE_FORMS]
    parcel = scale_source(PARCEL_SOURCE, 35, 23, parcel=True)
    return stacks, singles, parcel


def objects_for(quantity: int, images: tuple) -> dict[str, list[tuple[int, int, Image.Image]]]:
    if not 1 <= quantity <= 48:
        raise ValueError(quantity)
    stacks, singles, parcel = images
    objects: dict[str, list[tuple[int, int, Image.Image]]] = {role: [] for role in ORDER}
    parcels = min(quantity // 4, 9)
    for role, x, bottom in PARCEL_SPOTS[:parcels]:
        objects[role].append((x, bottom, parcel))
    if quantity <= 36 and quantity % 4:
        role, x, bottom = PARCEL_SPOTS[parcels]
        objects[role].append((x, bottom, stacks[(quantity % 4) - 1]))
    elif quantity > 36:
        for index, (role, x, bottom) in enumerate(LOOSE_SPOTS[:quantity - 36]):
            objects[role].append((x, bottom, singles[index % len(singles)]))
    return objects


def tile_sprite(role: str, objects: list[tuple[int, int, Image.Image]]) -> Image.Image:
    base_id, global_left, global_bottom = TILES[role]
    base = Image.open(NATIVE / f"tile_goods {base_id:03}.png").convert("RGBA")
    if base.width != 64:
        raise AssertionError((base_id, base.size))
    earliest = min([global_bottom - base.height] +
                   [bottom - art.height - 2 for _x, bottom, art in objects])
    height = global_bottom - earliest
    tile = Image.new("RGBA", (64, height))
    tile.alpha_composite(base, (0, height - base.height))
    # Back-to-front within a tile. This produces a distinct sprite for every
    # world tile, with native sprite width and bottom pivot preserved.
    for x, bottom, art in sorted(objects, key=lambda obj: obj[1]):
        local_left = x - global_left - art.width // 2
        top = bottom - art.height - earliest
        if local_left < 0 or local_left + art.width > 64:
            raise AssertionError(f"{role} object crosses its own tile bounds")
        shadow = Image.new("RGBA", art.size, (42, 29, 20, 0))
        alpha = art.getchannel("A").filter(ImageFilter.GaussianBlur(0.7))
        shadow.putalpha(alpha.point(lambda a: round(a * 0.45)))
        tile.alpha_composite(shadow, (local_left, top + 2))
        tile.alpha_composite(art, (local_left, top))
    bounds = tile.getchannel("A").getbbox()
    if bounds is None or bounds[0] < 0 or bounds[2] > 64:
        raise AssertionError(f"Invalid {role} tile silhouette")
    return tile


def quartet(quantity: int, images: tuple) -> dict[str, Image.Image]:
    objects = objects_for(quantity, images)
    return {role: tile_sprite(role, objects[role]) for role in ORDER}


def joined(tiles: dict[str, Image.Image]) -> Image.Image:
    canvas = Image.new("RGBA", SCENE_SIZE)
    for role in ORDER:
        _base_id, x, bottom = TILES[role]
        art = tiles[role]
        canvas.alpha_composite(art, (x, bottom - art.height))
    bounds = canvas.getchannel("A").getbbox()
    if bounds is None or bounds[0] != 0 or bounds[2] != 128:
        raise AssertionError(f"Bad joined Stockpile silhouette: {bounds}")
    return canvas.crop(bounds)


def proof_board(quantity: int, images: tuple) -> None:
    tiles = quartet(quantity, images)
    whole = joined(tiles)
    board = Image.new("RGB", (1200, 410), (24, 30, 29))
    draw = ImageDraw.Draw(board)
    draw.text((18, 12), f"RAWHIDE {quantity:02}: FOUR INDEPENDENT TILE SPRITES -> ONE PILE",
              font=font(22), fill=(245, 233, 212))
    for col, role in enumerate(ORDER):
        x = 20 + col * 150
        draw.text((x, 48), f"{role.upper()} 64px", font=font(15), fill=(191, 210, 195))
        sprite = tiles[role]
        zoom = sprite.resize((128, sprite.height * 2), Image.Resampling.NEAREST)
        board.paste(zoom, (x, 360 - zoom.height), zoom)
    draw.text((655, 48), "JOINED AT NATIVE OFFSETS", font=font(15), fill=(191, 210, 195))
    zoom = whole.resize((256, whole.height * 2), Image.Resampling.NEAREST)
    board.paste(zoom, (675, 360 - zoom.height), zoom)
    board.save(OUT / f"four_tiles_{quantity:02}.png")


def assembly_explained(images: tuple) -> None:
    """Show the actual native layering operation, then repeat it for Rawhide."""
    board = Image.new("RGB", (1600, 1230), (24, 30, 29))
    draw = ImageDraw.Draw(board)
    pale = (243, 233, 211)
    soft = (190, 211, 196)
    draw.text((25, 12), "HOW FOUR STOCKPILE SPRITES FORM ONE PILE", font=font(27), fill=pale)
    draw.text((25, 52), "Each 64px source sprite includes its own tile floor and goods. Add them in depth order, at the SAME positions for every resource.",
              font=font(17), fill=soft)
    draw.text((25, 78), "Native stone below is unmodified game art; Rawhide is a proposed offline quartet. Quantity-to-stage mapping is not yet verified.",
              font=font(16), fill=soft)

    def sequence(top: int, label: str, quartet_tiles: dict[str, Image.Image]) -> None:
        draw.text((25, top), label, font=font(23), fill=pale)
        start_y = top + 42
        step_width = 385
        current = Image.new("RGBA", SCENE_SIZE)
        for index, role in enumerate(ORDER):
            base_id, x, bottom = TILES[role]
            tile = quartet_tiles[role]
            current.alpha_composite(tile, (x, bottom - tile.height))
            col_x = 20 + index * step_width
            source_id = f"{301 + {'front': 0, 'left': 1, 'right': 2, 'back': 3}[role]:03}" if label.startswith("GAME") else "new"
            draw.text((col_x, start_y), f"{index+1}. {role.upper()} tile ({source_id})",
                      font=font(18), fill=(227, 214, 187))
            draw.text((col_x, start_y + 27), f"64px wide; left={x}, bottom={bottom}",
                      font=font(15), fill=soft)
            # Left: the exact source tile with its own height. Right: the
            # growing 128px assembly, with the most recent tile outlined.
            source = tile.resize((tile.width * 2, tile.height * 2), Image.Resampling.NEAREST)
            source_x = col_x + 8
            source_y = start_y + 430 - source.height
            board.paste(source, (source_x, source_y), source)
            draw.text((col_x + 145, start_y + 158), "->", font=font(24), fill=soft)
            composite = current.copy()
            overlay = Image.new("RGBA", SCENE_SIZE)
            edge = tile.getchannel("A").filter(ImageFilter.MaxFilter(3))
            edge.paste(0, (0, 0, 64, tile.height), tile.getchannel("A"))
            mark = Image.new("RGBA", tile.size, (237, 78, 56, 0))
            mark.putalpha(edge.point(lambda a: min(220, a)))
            overlay.alpha_composite(mark, (x, bottom - tile.height))
            composite.alpha_composite(overlay)
            shown = composite.resize((256, 400), Image.Resampling.NEAREST)
            shown_x = col_x + 174
            shown_y = start_y + 430 - shown.height
            board.paste(shown, (shown_x, shown_y), shown)
            draw.text((col_x + 150, start_y + 442),
                      "red edge = added tile" if index < 3 else "all four make one pile",
                      font=font(14), fill=soft)

    native = {role: Image.open(NATIVE / f"tile_goods {301 + offset:03}.png").convert("RGBA")
              for role, offset in (("front", 0), ("left", 1), ("right", 2), ("back", 3))}
    sequence(110, "GAME SOURCE: STONE (tile_goods 301-304)", native)
    sequence(650, "RAWHIDE TRIAL: 36 HIDES (FOUR SEPARATE 64px SPRITES)", quartet(36, images))
    board.save(OUT / "assembly_explained.png")


def native_composite(start: int) -> Image.Image:
    # Read-only native comparator, never used as rawhide source art.
    roles = {role: Image.open(NATIVE / f"tile_goods {start + offset:03}.png").convert("RGBA")
             for role, offset in (("front", 0), ("left", 1), ("right", 2), ("back", 3))}
    return joined(roles)


def review_sheet(images: tuple) -> None:
    samples = (1, 4, 12, 24, 36, 48)
    native = (("WOOD", native_composite(137)), ("STONE", native_composite(301)),
              ("IRON", native_composite(713)), ("PITCH", native_composite(201)))
    board = Image.new("RGB", (6 * 248, 2 * 280 + 235), (24, 30, 29))
    draw = ImageDraw.Draw(board)
    draw.text((18, 10), "RAWHIDE R13 | NATIVE 1X + ENLARGED REVIEW", font=font(23),
              fill=(245, 233, 212))
    for index, count in enumerate(samples):
        x = index * 248 + 8
        scene = joined(quartet(count, images))
        draw.text((x, 45), f"RAWHIDE {count:02} / 48", font=font(16), fill=(234, 223, 201))
        board.paste(scene, (x + (230 - scene.width) // 2, 75), scene)
        zoom = scene.resize((scene.width * 3 // 2, scene.height * 3 // 2),
                            Image.Resampling.NEAREST)
        board.paste(zoom, (x + (230 - zoom.width) // 2, 275 + 245 - zoom.height), zoom)
    draw.text((18, 565), "UNCHANGED NATIVE PILES AT 1X FOR SCALE AND DENSITY", font=font(18),
              fill=(194, 211, 197))
    for index, (name, scene) in enumerate(native):
        x = 15 + index * 365
        draw.text((x, 596), name, font=font(16), fill=(235, 225, 207))
        board.paste(scene, (x + 85, 624 + 155 - scene.height), scene)
    board.save(OUT / "rawhide_vs_native.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    images = artwork()
    last: bytes | None = None
    for quantity in range(1, 49):
        tiles = quartet(quantity, images)
        if any(tile.width != 64 for tile in tiles.values()):
            raise AssertionError(f"Non-native tile width at {quantity}")
        whole = joined(tiles)
        normalized = Image.new("RGBA", SCENE_SIZE)
        normalized.alpha_composite(whole, (0, SCENE_SIZE[1] - whole.height))
        current = normalized.tobytes()
        if current == last:
            raise AssertionError(f"Quantity {quantity} did not change appearance")
        last = current
    for quantity in SAMPLES:
        proof_board(quantity, images)
    review_sheet(images)
    assembly_explained(images)
    (OUT / "receipt.json").write_text(json.dumps({
        "status": "offline Rawhide art proposal; no game install",
        "approved_first_hide_sha256": FIRST_SHA256,
        "four_tile_roles": list(ORDER),
        "tile_bottom_positions": {role: {"left": TILES[role][1], "bottom": TILES[role][2]}
                                  for role in ORDER},
        "source_pixels_changed": False,
        "quantity_variations_checked": 48,
        "visual_review": "pending author verdict",
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Rawhide r13 native-depth trial: {OUT}")


if __name__ == "__main__":
    main()
