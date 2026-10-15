"""Reconstruct unmodified SHCDE Stockpile piles from their four tile sprites.

Only reads the local Unity extraction and an existing game screenshot. All
rendered Firefly pixels and receipts stay in ignored _work, never in source.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from itertools import permutations
from math import sqrt
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[6]
NATIVE = ROOT / "art/medium_armor/_native/armory"
SCREENSHOT = ROOT / "runtime/livestock/rawhide/review/worldpile/actual_shcde_stockpile_reference_20260924.png"
DEFAULT_OUT = ROOT / "_work/rawhide-native-four-tile-method"

# These are visual-stage ordinal ranges, not a proven goods-count lookup.
FAMILIES = {"wood": (9, 48), "stone": (265, 48),
            "iron": (713, 48), "pitch": (201, 15)}
OFFSETS = {"front": 0, "left": 1, "right": 2, "back": 3}

# Pixel origins for a 2 x 2 isometric tile diamond. A tile is 64 px wide;
# adjacent tile bottom edges differ by 16 px, and their x origins by 32 px.
# Every native tile_goods sprite has its pivot at (32, 16.5) measured from
# its image's left/bottom edges, whatever its height.
POSITIONS = {"back": (32, 150), "left": (0, 166),
             "right": (64, 166), "front": (32, 182)}
DEPTH_ORDER = ("back", "left", "right", "front")
SCENE_SIZE = (128, 200)
SAMPLES_48 = (1, 4, 12, 24, 36, 48)
SAMPLES_15 = (1, 3, 5, 8, 11, 15)

# Verified by searching the existing screenshot at the *native 1x scale*.
# Nearby goods obscure some sprite pixels, so these are shape/color checks,
# not assertions that every screenshot pixel must equal the raw sprite.
GAME_MATCHES = {
    "wood": {"stage": 16, "xy": (208, 69), "minimum_ncc": 0.82},
    "stone": {"stage": 39, "xy": (304, 86), "minimum_ncc": 0.72},
}


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_manifest(native: Path) -> dict:
    path = native / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    tiles = [r for r in manifest["sprites"] if r["name"].startswith("tile_goods ")]
    if len(tiles) != 1032:
        raise AssertionError(f"Expected 1032 tile_goods sprites, found {len(tiles)}")
    x_pivots = [r["pivot"]["x"] * r["size"][0] for r in tiles]
    y_from_bottom = [r["pivot"]["y"] * r["size"][1] for r in tiles]
    if any(r["size"][0] != 64 for r in tiles):
        raise AssertionError("A tile_goods sprite is not 64 px wide")
    if max(abs(v - 32) for v in x_pivots) > 0.001:
        raise AssertionError("Horizontal native pivot changed")
    if max(abs(v - 16.5) for v in y_from_bottom) > 0.001:
        raise AssertionError("Vertical native pivot changed")
    return {"sprite_count": len(tiles), "width": 64,
            "pivot_x": 32, "pivot_from_bottom_y": 16.5,
            "manifest_sha256": sha256(path)}


def group_start(resource: str, visual_stage: int) -> int:
    first, stages = FAMILIES[resource]
    if not 1 <= visual_stage <= stages:
        raise ValueError(f"{resource} visual stage must be in 1..{stages}")
    return first + 4 * (stages - visual_stage)


def parts(native: Path, resource: str, visual_stage: int) -> dict[str, Image.Image]:
    start = group_start(resource, visual_stage)
    return {role: Image.open(native / f"tile_goods {start + offset:03}.png").convert("RGBA")
            for role, offset in OFFSETS.items()}


def compose(group: dict[str, Image.Image], trim: bool = True) -> Image.Image:
    image = Image.new("RGBA", SCENE_SIZE)
    for role in DEPTH_ORDER:
        tile = group[role]
        x, bottom = POSITIONS[role]
        image.alpha_composite(tile, (x, bottom - tile.height))
    box = image.getchannel("A").getbbox()
    if box is None or box[0] != 0 or box[2] != 128:
        raise AssertionError(f"Unexpected four-tile silhouette: {box}")
    return image.crop(box) if trim else image


def masked_ncc(game_crop: Image.Image, native: Image.Image) -> float:
    if game_crop.size != native.size:
        raise AssertionError((game_crop.size, native.size))
    mask = native.getchannel("A").tobytes()
    game = game_crop.convert("L").tobytes()
    source = native.convert("L").tobytes()
    pairs = [(a, b) for a, b, m in zip(game, source, mask) if m >= 128]
    if len(pairs) < 100:
        raise AssertionError("Too few source pixels for comparison")
    avg_a = sum(a for a, _ in pairs) / len(pairs)
    avg_b = sum(b for _, b in pairs) / len(pairs)
    numerator = sum((a - avg_a) * (b - avg_b) for a, b in pairs)
    den_a = sum((a - avg_a) ** 2 for a, _ in pairs)
    den_b = sum((b - avg_b) ** 2 for _, b in pairs)
    return numerator / sqrt(den_a * den_b)


def game_proof(native: Path, screenshot_path: Path, out: Path) -> list[dict]:
    screenshot = Image.open(screenshot_path).convert("RGB")
    board = Image.new("RGB", (1100, 760), (26, 31, 30))
    draw = ImageDraw.Draw(board)
    results = []
    for row, (resource, spec) in enumerate(GAME_MATCHES.items()):
        stage = spec["stage"]
        group = parts(native, resource, stage)
        art = compose(group)
        x, y = spec["xy"]
        crop = screenshot.crop((x, y, x + art.width, y + art.height))
        score = masked_ncc(crop, art)
        if score < spec["minimum_ncc"]:
            raise AssertionError(f"{resource} screenshot match dropped to {score:.4f}")
        start = group_start(resource, stage)
        # The screenshot also distinguishes *which* source sprite belongs at
        # each tile anchor. Hold the ground position fixed, test all 24 role
        # permutations and require the proposed ordering to rank first.
        full = compose(group, trim=False)
        bounds = full.getchannel("A").getbbox()
        screen_full = screenshot.crop((x, y - bounds[1], x + 128,
                                       y - bounds[1] + SCENE_SIZE[1]))
        indexed = {start + OFFSETS[role]: image for role, image in group.items()}
        rankings = []
        for order in permutations(range(start, start + 4)):
            candidate = compose(dict(zip(DEPTH_ORDER, (indexed[i] for i in order))),
                                trim=False)
            rankings.append((masked_ncc(screen_full, candidate), order))
        rankings.sort(reverse=True)
        expected_order = tuple(start + OFFSETS[role] for role in DEPTH_ORDER)
        if rankings[0][1] != expected_order:
            raise AssertionError(f"{resource} native role order does not rank first")
        results.append({"resource": resource, "visual_stage": stage,
                        "indices": list(range(start, start + 4)),
                        "screenshot_origin": [x, y], "native_size": list(art.size),
                        "masked_grayscale_ncc": round(score, 5),
                        "role_order": expected_order,
                        "role_order_rank_of_24": 1,
                        "runner_up_ncc": round(rankings[1][0], 5)})
        top = row * 375
        draw.text((25, top + 8),
                  f"{resource.upper()}: raw sprites {start}-{start + 3} / visual stage {stage}",
                  font=font(21), fill=(245, 234, 214))
        draw.text((25, top + 42), "In-game 1x pixels (enlarged for review)", font=font(16),
                  fill=(194, 211, 197))
        draw.text((565, top + 42), "Native 1x pixels (enlarged for review)", font=font(16),
                  fill=(194, 211, 197))
        # Magnify both equally for review; no resizing occurs in the matching
        # or composition itself.
        zoom = 3 if art.height <= 90 else 2
        real = crop.resize((art.width * zoom, art.height * zoom), Image.Resampling.NEAREST)
        reconstructed = art.resize((art.width * zoom, art.height * zoom),
                                   Image.Resampling.NEAREST)
        board.paste(real, (25, top + 75))
        board.paste(reconstructed, (565, top + 75), reconstructed)
    board.save(out / "actual_vs_native_reconstruction.png")
    return results


def progression(native: Path, out: Path) -> None:
    board = Image.new("RGB", (6 * 245, 4 * 275), (25, 30, 29))
    draw = ImageDraw.Draw(board)
    for row, resource in enumerate(FAMILIES):
        samples = SAMPLES_15 if resource == "pitch" else SAMPLES_48
        for col, stage in enumerate(samples):
            start = group_start(resource, stage)
            image = compose(parts(native, resource, stage))
            x, y = col * 245, row * 275
            draw.text((x + 8, y + 8),
                      f"{resource} stage {stage} / {start}-{start + 3}",
                      font=font(15), fill=(243, 232, 213))
            zoom = image.resize((192, image.height * 3 // 2), Image.Resampling.NEAREST)
            board.paste(zoom, (x + 26, y + 260 - zoom.height), zoom)
    board.save(out / "native_visual_stages.png")


def split_proof(native: Path, out: Path) -> None:
    for resource, stage in (("wood", 16), ("stone", 39),
                            ("iron", 48), ("pitch", 15)):
        group = parts(native, resource, stage)
        whole = compose(group)
        start = group_start(resource, stage)
        board = Image.new("RGB", (1250, 390), (25, 30, 29))
        draw = ImageDraw.Draw(board)
        draw.text((20, 12), f"{resource.upper()} {start}-{start + 3}: FOUR NATIVE TILES -> ONE PILE",
                  font=font(22), fill=(245, 234, 214))
        for col, role in enumerate(DEPTH_ORDER):
            x = 20 + col * 154
            draw.text((x, 45), f"{role} {start + OFFSETS[role]}",
                      font=font(15), fill=(194, 211, 197))
            tile = group[role]
            zoom = tile.resize((128, tile.height * 2), Image.Resampling.NEAREST)
            board.paste(zoom, (x, 350 - zoom.height), zoom)
        draw.text((688, 45), "COMPOSITE", font=font(15), fill=(194, 211, 197))
        zoom = whole.resize((256, whole.height * 2), Image.Resampling.NEAREST)
        board.paste(zoom, (700, 350 - zoom.height), zoom)
        board.save(out / f"{resource}_four_parts_and_whole.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, default=NATIVE)
    parser.add_argument("--screenshot", type=Path, default=SCREENSHOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    validated = validate_manifest(args.native)
    proof = game_proof(args.native, args.screenshot, args.out)
    progression(args.native, args.out)
    split_proof(args.native, args.out)
    receipt = {"state": "native reconstruction verified offline; rawhide not created or installed",
               "native_manifest": validated,
               "screenshot_sha256": sha256(args.screenshot),
               "game_matches": proof,
               "tile_positions_left_and_bottom": POSITIONS,
               "roles_by_group_offset": OFFSETS,
               "depth_order": DEPTH_ORDER,
               "count_to_visual_stage": "unverified"}
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps({"out": str(args.out), "game_matches": proof}, indent=2))


if __name__ == "__main__":
    main()
