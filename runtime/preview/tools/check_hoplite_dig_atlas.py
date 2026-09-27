"""Strict offline check of the separate B4 Hoplite dig sprite atlas.

This validates the source action and art packing. It does not wire gameplay,
replace the installed B3 dig, or launch the game.
"""

import argparse
import csv
import hashlib
import json
import math
import runpy
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from check_hoplite_team_colour_atlas import (APPROVED_BASE_SHA256, EXPECTED_NEUTRAL,
                                             EXPECTED_PPU, EXPECTED_REGIONS,
                                             EXPECTED_SPRITE_SCALE, require)


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCE = REPO / "art" / "hoplite" / "actions" / "b4_dig" / "dig.json"
BLOCK = "dig_private"
FILE = "body_pikeman_dig"
CANVAS = (384, 384)
PIVOT = (192, 144)
DEFAULT_MASK_STRENGTH = 0.76


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check_action():
    """The saved B4 action must retain the verified grip, soil, and back shield."""
    action = load(SOURCE)
    b3 = load(REPO / "art" / "hoplite" / "actions" / "b3" / "dig.json")
    meta = action["meta"]
    track = action["actions"]["Hoplite_B4_Dig_Phases"]
    frames = track["frames"]
    require(frames == list(range(1, 16)), "B4 dig does not have phases 1..15")
    previous = next(iter(b3["actions"].values()))
    arm_bones = {f"{part}_{side}" for part in ("upperarm", "lowerarm", "hand") for side in "lr"}
    changed = {name for name in previous["rotation_quaternion"]
               if previous["rotation_quaternion"][name] != track["rotation_quaternion"][name]}
    require(changed == arm_bones and previous["location"] == track["location"] and
            b3["digit_pose_wxyz"] == action["digit_pose_wxyz"],
            "B4 changed the protected body, root, or finger poses")
    require(meta["grip_at_m"] == {"l": 0.14, "r": 0.42} and
            meta["checks"]["grip"]["grip_miss_mm_max"] <= 4.0 and
            meta["checks"]["grip"]["right_wrist_deg_max"] < 25 and
            meta["checks"]["grip"]["left_wrist_deg_max"] < 25,
            "hand/shovel contacts differ from reviewed B4 correction")
    overlap = meta["checks"]["overlap_pairs"]
    require(len(overlap) == 15 and all(not pairs for pairs in overlap.values()),
            "B4 reports a shovel/body/shield intersection")
    require(min(meta["checks"]["lowest_point_mm"]) >= 0,
            "B4 body/prop goes below ground")
    visible = meta["visible"]
    require(visible["B3_Soil_Lump"] == [True] * 11 + [False] * 4,
            "soil must ride the shovel from the first dig frame through phase 11")
    for index in range(6):
        require(visible[f"B3_Soil_Clod_{index}"] ==
                [False] * 11 + [True, True] + [False] * 2,
                f"soil clod {index} must appear only during the toss")
    require(visible["Byzantine_Right_Hand_Spear"] == [False] * 15,
            "spear should be hidden while digging")
    shield = meta["objects_armature_space_4x4_row_major"]["Byzantine_Left_Forearm_Shield"]
    require(len(shield) == 15 and all(len(matrix) == 16 for matrix in shield),
            "back shield transform missing from a phase")
    min_vertical = min(abs(matrix[10]) for matrix in shield)
    require(min_vertical >= math.cos(math.radians(15)),
            "back shield tips over rather than staying upright")
    positions = [(matrix[3], matrix[7], matrix[11]) for matrix in shield]
    steps = [math.dist(positions[index], positions[(index + 1) % 15])
             for index in range(15)]
    require(max(steps) < 0.11 and meta["checks"]["shield_stand_off_m"] <= 0.2,
            "back shield shifts abruptly or leaves the torso")
    return sha256(SOURCE), meta["checks"]["grip"]["grip_miss_mm_max"], math.degrees(math.acos(min_vertical))


def check(root, raw_root=None, expected_strength=DEFAULT_MASK_STRENGTH):
    source_sha, grip_miss, shield_lean = check_action()
    carrier = runpy.run_path(str(REPO / "art" / "hoplite" / "sprites" / "carrier.py"))
    native_dig = carrier["BLOCKS"]["dig"]
    require((native_dig["first"], native_dig["last"], native_dig["base"], native_dig["alt"]) ==
            (482, 601, 474, False) and list(native_dig["phases"]) == list(range(1, 16)) and
            list(native_dig["facings"]) == list(range(8)),
            "Pikeman's measured native dig slot contract changed")
    frame_dir = root / "frames" / BLOCK
    packed = root / "units" / "Hoplite" / FILE
    raw = load((raw_root or root) / "raw" / BLOCK / "frames.json")
    finished = load(frame_dir / "frames.json")
    manifest = load(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    require(len(raw["frames"]) == len(finished["frames"]) == len(rows) == 120,
            "B4 dig must have 15 phases x 8 facings")
    require(raw["render"]["samples"] == finished["render"]["samples"] == 64 and
            raw["render"]["threads"] == finished["render"]["threads"] == 1,
            "dig is not the final 64-sample, one-thread render")
    require(finished["camera"]["canvas"] == list(CANVAS) and
            finished["camera"]["pivot_px_bottom_left"] == list(PIVOT) and
            finished["atlas_pixels_per_unit"] == 64,
            "B4 dig camera/pivot differs")
    require(load(frame_dir / "clipping.json") == [], "B4 dig has clipped frames")
    require(finished["base_sha256"].lower() == APPROVED_BASE_SHA256,
            "B4 dig used a different base model")
    regions = {(item["object"], item["material"], item["faces"])
               for item in finished["team_colour"]["regions"]}
    neutral = {item["material"]: item["neutral_albedo"]
               for item in finished["team_colour"]["neutral"]}
    require(regions == EXPECTED_REGIONS and neutral == EXPECTED_NEUTRAL,
            "B4 dig garment team regions differ")
    overrides = finished["render_material_overrides"]
    require(len(overrides) == 1 and overrides[0]["object"] == "Male_Peasant_Body" and
            overrides[0]["material"] == "MI_Peasant" and overrides[0]["faces"] == 1577 and
            overrides[0]["to_material"] == "Byzantine_Brown_Padded_Linen",
            "B4 dig short outer skirt is not padded brown linen")
    require(manifest["unit"] == "Hoplite" and manifest["file"] == FILE and
            manifest["frames"] == manifest["normal"] == 120 and manifest["alternate"] == 0 and
            manifest["framesFrom"] == {BLOCK: 120},
            "packed file, slot count, or source block differs")
    expected_team_mode = ("source mask red preserved" if expected_strength == 1.0
                          else "source mask red attenuated")
    require(manifest["teamColour"] == expected_team_mode and
            abs(manifest["teamMaskStrength"] - expected_strength) < 1e-9 and
            abs(manifest["spriteScale"] - EXPECTED_SPRITE_SCALE) < 1e-9 and
            manifest["teamMaskRedPixels"] > 0,
            "B4 dig mask or scale differs from the main Hoplite")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv"),
            "packed TSV hash differs")

    by_slot = {}
    for rec in finished["frames"]:
        phase, facing = rec["phase"], rec["facing"]
        slot = 8 * (phase - 1) + facing
        require(phase in range(1, 16) and facing in range(8) and
                carrier["slot"]("dig", phase, facing) - native_dig["first"] == slot and
                rec["block"] == BLOCK and rec["key"] == f"{BLOCK}_p{phase:02d}_f{facing}" and
                rec["slot"] == f"{FILE}-{slot}",
                f"unexpected dig phase/facing/slot: {rec['key']}")
        src = rec["source"]
        require(src["source"] == "b4_dig/dig.json" and
                src["action"] == "Hoplite_B4_Dig_Phases" and
                src["sha256"].upper() == source_sha and
                src["grip_file"] == "art/hoplite/actions/grip/power_grip_hand_local_b3.json",
                f"{rec['key']}: wrong B4 action or grip source")
        require(rec["team_on_shadow_only"] == 0 and
                rec["raw_mask_alpha_max_diff"] <= 1,
                f"{rec['key']}: mask misalignment")
        require(slot not in by_slot, f"duplicate dig slot {slot}")
        by_slot[slot] = rec
    require(set(by_slot) == set(range(120)) and
            [int(row["slot"]) for row in rows] == list(range(120)) and
            all(row["alt"] == "0" for row in rows),
            "private dig slots are not exactly 0..119")

    pages = {}
    for index, page in enumerate(manifest["pages"]):
        cp, mp = packed / page["name"], packed / page["mask"]
        require(sha256(cp) == page["sha256"] and sha256(mp) == page["maskSha256"],
                f"page {index}: hash differs")
        colour, mask = (np.asarray(Image.open(path).convert("RGBA")) for path in (cp, mp))
        require(colour.shape == mask.shape == (page["height"], page["width"], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"page {index}: dimensions/alpha differ")
        pages[index] = colour, mask

    red_pixels, min_margin = 0, min(CANVAS)
    bounds = []
    for row in rows:
        rec = by_slot[int(row["slot"])]
        colour = np.asarray(Image.open(frame_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(frame_dir / rec["mask"]).convert("RGBA"))
        require(colour.shape == mask.shape == (384, 384, 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"{rec['key']}: source alpha differs")
        require(not np.any(mask[:, :, 2]) and
                not np.any(mask[:, :, 0][colour[:, :, 3] == 0]),
                f"{rec['key']}: invalid source mask")
        left, top, right, bottom = rec["finished_bounds"]
        width, height = right - left, bottom - top
        margin = min(left, top, 384 - right, 384 - bottom)
        require(margin > 0, f"{rec['key']}: canvas edge touched")
        min_margin = min(min_margin, margin)
        bounds.append((left, top, right, bottom))
        require((int(row["w"]), int(row["h"])) == (width, height) and
                abs(float(row["ppu"]) - EXPECTED_PPU) < 1e-4,
                f"{rec['key']}: rect/90% world scale differs")
        pivot_x = (192 - left) / width
        pivot_y = (144 - (384 - bottom)) / height
        require(abs(float(row["pivot_x"]) - pivot_x) < 1e-8 and
                abs(float(row["pivot_y"]) - pivot_y) < 1e-8,
                f"{rec['key']}: ground pivot differs")
        page_colour, page_mask = pages[int(row["page"])]
        x, y = int(row["x"]), int(row["y"])
        y_top = page_colour.shape[0] - y - height
        require(x >= 0 and y_top >= 0 and x + width <= page_colour.shape[1] and
                y_top + height <= page_colour.shape[0],
                f"{rec['key']}: outside packed page")
        expected_colour = colour[top:bottom, left:right]
        expected_mask = mask[top:bottom, left:right].copy()
        expected_mask[:, :, 0] = np.rint(
            expected_mask[:, :, 0].astype(np.float64) * expected_strength).astype(np.uint8)
        require(np.array_equal(page_colour[y_top:y_top + height, x:x + width], expected_colour)
                and np.array_equal(page_mask[y_top:y_top + height, x:x + width], expected_mask),
                f"{rec['key']}: packed colour/mask crop differs")
        count = int(np.count_nonzero(expected_mask[:, :, 0]))
        require(count > 0, f"{rec['key']}: no garment or shield team tint")
        red_pixels += count
    require(red_pixels == manifest["teamMaskRedPixels"],
            "manifest team pixel count differs")
    print(json.dumps({"status": "PASS", "frames": 120, "facings": 8,
                      "gripMissMmMax": grip_miss, "shieldLeanDegMax": round(shield_lean, 2),
                      "soilPhases": "1-11 carried, 12-13 tossed",
                      "teamPixels": red_pixels, "maskStrength": expected_strength,
                      "spriteScale": EXPECTED_SPRITE_SCALE,
                      "minEdgeMarginPx": min_margin}, indent=2))
    return by_slot, bounds


def contact_sheet(root, by_slot, bounds):
    """Show all facings at eight phases, with the same 1:1 crop and pivot."""
    phases = (1, 3, 5, 7, 9, 11, 12, 15)
    crop = (max(0, min(b[0] for b in bounds) - 5),
            max(0, min(b[1] for b in bounds) - 5),
            min(384, max(b[2] for b in bounds) + 5),
            min(384, max(b[3] for b in bounds) + 5))
    tile_w, tile_h = crop[2] - crop[0], crop[3] - crop[1]
    label_w, label_h, header_h = 55, 20, 35
    sheet = Image.new("RGB", (label_w + 8 * tile_w,
                             header_h + 8 * (tile_h + label_h)), "#383838")
    draw = ImageDraw.Draw(sheet)
    draw.text((5, 4), "B4 DIG - 1:1 SOURCE PIXELS - raw colour, team shader not applied", fill="white")
    for facing in range(8):
        draw.text((label_w + facing * tile_w + 4, 21), f"f{facing}", fill="white")
    for index, phase in enumerate(phases):
        top = header_h + index * (tile_h + label_h)
        draw.text((3, top + 4), f"p{phase:02d}", fill="white")
        for facing in range(8):
            rec = by_slot[8 * (phase - 1) + facing]
            source = Image.open(root / "frames" / BLOCK / rec["image"]).convert("RGBA")
            cut = source.crop(crop)
            x, y = label_w + facing * tile_w, top + label_h
            sheet.paste(cut, (x, y), cut)
            ground_y = 384 - 144 - crop[1]
            draw.line((x + 192 - crop[0], y + ground_y - 3,
                       x + 192 - crop[0], y + ground_y + 3), fill="#6b9eee")
    output = root / "dig_all_facing_native_size.png"
    sheet.save(output)
    print(f"CONTACT SHEET: {output} (1:1 source pixels)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=HERE.parent / "out" / "hoplite_team_colour_dig")
    parser.add_argument("--raw-root", type=Path,
                        help="source raw render directory when validating a repacked or recoloured atlas")
    parser.add_argument("--expect-strength", type=float, default=DEFAULT_MASK_STRENGTH,
                        help="expected packed red team-mask strength (default: 0.76)")
    parser.add_argument("--contact-sheet", action="store_true")
    args = parser.parse_args()
    require(0 < args.expect_strength <= 1, "expected team-mask strength must be in (0, 1]")
    by_slot, bounds = check(args.root, args.raw_root, args.expect_strength)
    if args.contact_sheet:
        contact_sheet(args.root, by_slot, bounds)


if __name__ == "__main__":
    main()
