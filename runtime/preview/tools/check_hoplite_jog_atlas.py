"""Strict offline check of the private, exact-Hoplite jog atlas.

This validates art and packing only. It neither installs nor enables the jog.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from check_hoplite_team_colour_atlas import (APPROVED_BASE_SHA256, EXPECTED_NEUTRAL,
                                             EXPECTED_PPU, EXPECTED_REGIONS,
                                             EXPECTED_SPRITE_SCALE, require)


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BLOCKS = {
    "jog_private": ("Hoplite_B3_Jog_Phases", False),
    "jog_private_x": ("Hoplite_B3_Jog_X", True),
}
CANVAS = (384, 384)
PIVOT = (192, 144)
MASK_STRENGTH = 0.76


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check(root):
    packed = root / "units" / "Hoplite" / "body_pikeman_jog"
    manifest = load(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    require(manifest["unit"] == "Hoplite" and manifest["file"] == "body_pikeman_jog",
            "wrong private unit/file")
    require(manifest["frames"] == 256 and manifest["normal"] == 128 and
            manifest["alternate"] == 128 and len(rows) == 256,
            "private jog must have 128 normal and 128 x frames")
    require(manifest["framesFrom"] == {block: 128 for block in BLOCKS},
            "private jog has missing or extraneous source groups")
    require(manifest["teamColour"] == "source mask red attenuated" and
            abs(manifest["teamMaskStrength"] - MASK_STRENGTH) < 1e-9 and
            manifest["teamMaskRedPixels"] > 0,
            "jog team mask is absent or differs from the Hoplite candidate")
    require(abs(manifest.get("spriteScale", 1) - EXPECTED_SPRITE_SCALE) < 1e-9,
            "jog scale differs from the Hoplite candidate")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv"),
            "packed TSV hash differs")

    action_sha = sha256(REPO / "art" / "hoplite" / "actions" / "b3" / "jog.json")
    source = {}
    for block, (action, alt) in BLOCKS.items():
        frame_dir = root / "frames" / block
        doc = load(frame_dir / "frames.json")
        raw = load(root / "raw" / block / "frames.json")
        require(len(doc["frames"]) == len(raw["frames"]) == 128,
                f"{block}: frame count differs from 16 phases x 8 facings")
        require(doc["render"]["samples"] == raw["render"]["samples"] == 64,
                f"{block}: not the final 64-sample render")
        require(doc["render"]["threads"] == raw["render"]["threads"] == 1,
                f"{block}: expected one-thread render")
        require(doc["camera"]["canvas"] == list(CANVAS) and
                doc["camera"]["pivot_px_bottom_left"] == list(PIVOT) and
                doc["atlas_pixels_per_unit"] == 64,
                f"{block}: camera or pivot differs")
        require(load(frame_dir / "clipping.json") == [], f"{block}: clipped frame")
        require(doc["base_sha256"].lower() == APPROVED_BASE_SHA256,
                f"{block}: different base model")
        regions = {(item["object"], item["material"], item["faces"])
                   for item in doc["team_colour"]["regions"]}
        neutral = {item["material"]: item["neutral_albedo"]
                   for item in doc["team_colour"]["neutral"]}
        require(regions == EXPECTED_REGIONS and neutral == EXPECTED_NEUTRAL,
                f"{block}: garment mask differs")
        overrides = doc["render_material_overrides"]
        require(len(overrides) == 1 and overrides[0]["object"] == "Male_Peasant_Body" and
                overrides[0]["material"] == "MI_Peasant" and overrides[0]["faces"] == 1577 and
                overrides[0]["to_material"] == "Byzantine_Brown_Padded_Linen",
                f"{block}: short skirt is not padded brown linen")
        for rec in doc["frames"]:
            phase, facing = rec["phase"], rec["facing"]
            require(phase in range(16) and facing in range(8),
                    f"{block}: invalid phase/facing")
            slot = phase * 8 + facing
            require(rec["block"] == block and
                    rec["key"] == f"{block}_p{phase:02d}_f{facing}" and
                    rec["slot"] == f"body_pikeman_jog-{slot}{'x' if alt else ''}",
                    f"{block}: unexpected slot/key")
            src = rec["source"]
            require(src["source"] == "b3/jog.json" and src["action"] == action and
                    src["sha256"].upper() == action_sha and
                    src["grip_file"] == "art/hoplite/actions/grip/power_grip_hand_local_b3.json",
                    f"{block}: stale or wrong jog action")
            require(rec["team_on_shadow_only"] == 0 and
                    rec["raw_mask_alpha_max_diff"] <= 1,
                    f"{block}: mask misalignment")
            key = (slot, alt)
            require(key not in source, f"duplicate source slot {key}")
            source[key] = frame_dir, rec
    expected = {(slot, alt) for slot in range(128) for alt in (False, True)}
    require(set(source) == expected, "source jog does not fill all 256 private slots")
    require(len({(int(row["slot"]), bool(int(row["alt"]))) for row in rows}) == 256 and
            {(int(row["slot"]), bool(int(row["alt"]))) for row in rows} == expected,
            "packed jog has missing or duplicate slots")

    pages = {}
    for index, meta in enumerate(manifest["pages"]):
        cp, mp = packed / meta["name"], packed / meta["mask"]
        require(sha256(cp) == meta["sha256"] and sha256(mp) == meta["maskSha256"],
                f"page {index}: hash differs")
        colour = np.asarray(Image.open(cp).convert("RGBA"))
        mask = np.asarray(Image.open(mp).convert("RGBA"))
        require(colour.shape == mask.shape == (meta["height"], meta["width"], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"page {index}: dimension or alpha differs")
        pages[index] = colour, mask

    red_pixels = 0
    min_margin = min(CANVAS)
    for row in rows:
        key = (int(row["slot"]), bool(int(row["alt"])))
        frame_dir, rec = source[key]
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
        require((int(row["w"]), int(row["h"])) == (width, height) and
                abs(float(row["ppu"]) - EXPECTED_PPU) < 1e-4,
                f"{rec['key']}: rect or 90% scale differs")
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
            expected_mask[:, :, 0].astype(np.float64) * MASK_STRENGTH).astype(np.uint8)
        require(np.array_equal(page_colour[y_top:y_top + height, x:x + width], expected_colour)
                and np.array_equal(page_mask[y_top:y_top + height, x:x + width], expected_mask),
                f"{rec['key']}: page pixel/mask round trip differs")
        count = int(np.count_nonzero(expected_mask[:, :, 0]))
        require(count > 0, f"{rec['key']}: no team tint")
        red_pixels += count
    require(red_pixels == manifest["teamMaskRedPixels"],
            "manifest team pixel count differs")
    print(json.dumps({"status": "PASS", "frames": 256, "normal": 128,
                      "alternate": 128, "teamPixels": red_pixels,
                      "maskStrength": MASK_STRENGTH, "spriteScale": EXPECTED_SPRITE_SCALE,
                      "minEdgeMarginPx": min_margin}, indent=2))


def contact_sheet(root):
    """Eight stride samples, both tracks and all facings, with no pixel resizing."""
    phases = range(0, 16, 2)
    crop = (132, 55, 252, 275)  # fixed view around the shared pivot
    tile_w, tile_h = crop[2] - crop[0], crop[3] - crop[1]
    label_w, label_h, header_h = 64, 20, 35
    sheet = Image.new("RGB", (label_w + 8 * tile_w,
                             header_h + 16 * (tile_h + label_h)), "#383838")
    draw = ImageDraw.Draw(sheet)
    draw.text((5, 4), "JOG - 1:1 SOURCE PIXELS - raw colour, team shader not applied", fill="white")
    for facing in range(8):
        draw.text((label_w + facing * tile_w + 4, 21), f"f{facing}", fill="white")
    for track_index, block in enumerate(BLOCKS):
        for phase_index, phase in enumerate(phases):
            row = track_index * 8 + phase_index
            top = header_h + row * (tile_h + label_h)
            draw.text((3, top + 4), f"{'main' if track_index == 0 else 'x'} p{phase:02d}",
                      fill="white")
            for facing in range(8):
                key = f"{block}_p{phase:02d}_f{facing}"
                source = Image.open(root / "frames" / block / f"{key}.png").convert("RGBA")
                cut = source.crop(crop)
                x, y = label_w + facing * tile_w, top + label_h
                sheet.paste(cut, (x, y), cut)
                draw.line((x + 192 - crop[0], y + 384 - 144 - crop[1] - 3,
                           x + 192 - crop[0], y + 384 - 144 - crop[1] + 3), fill="#6b9eee")
    output = root / "jog_all_facing_native_size.png"
    sheet.save(output)
    print(f"CONTACT SHEET: {output} (1:1 source pixels)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=HERE.parent / "out" / "hoplite_team_colour_jog")
    parser.add_argument("--contact-sheet", action="store_true")
    args = parser.parse_args()
    check(args.root)
    if args.contact_sheet:
        contact_sheet(args.root)


if __name__ == "__main__":
    main()
