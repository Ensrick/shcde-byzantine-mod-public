"""Verify the isolated 240-slot Hoplite B4 alert atlas and optionally make a 1:1 review sheet.

Run after render_hoplite_alert.py, finish_sprites.py, and build_preview_assets.py.
This reads the private candidate only; it does not install sprites into the preview.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from check_hoplite_team_colour_atlas import (APPROVED_BASE_SHA256, EXPECTED_NEUTRAL,
                                             EXPECTED_REGIONS, EXPECTED_PPU,
                                             EXPECTED_SPRITE_SCALE)


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DEFAULT_ROOT = HERE.parent / "out" / "hoplite_alert"
PIVOT = (192, 144)
CANVAS = (384, 384)
PHASES = range(1, 31)
FACINGS = range(8)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def expected_frames():
    return {
        slot: (phase, facing)
        for phase in PHASES for facing in FACINGS
        for slot in [8 * (phase - 1) + facing]
    }


def check_finished(root, require_team_candidate=False):
    raw_dir = root / "raw" / "alert_private"
    frame_dir = root / "frames" / "alert_private"
    raw = read_json(raw_dir / "frames.json")
    finished = read_json(frame_dir / "frames.json")
    records = finished["frames"]
    require(len(raw["frames"]) == len(records) == 240, "raw/finished count is not 240")
    require(raw["render"]["samples"] == finished["render"]["samples"] == 64,
            "render is not the 64-sample final pass")
    require(finished["camera"]["canvas"] == list(CANVAS), "canvas differs from the approved 384x384")
    require(finished["camera"]["pivot_px_bottom_left"] == list(PIVOT), "camera pivot changed")
    require(finished["atlas_pixels_per_unit"] == 64, "pixels per unit changed")
    require(read_json(frame_dir / "clipping.json") == [], "finish reported clipped frames")
    if require_team_candidate:
        regions = {(region["object"], region["material"], region["faces"])
                   for region in finished["team_colour"]["regions"]}
        neutral = {item["material"]: item["neutral_albedo"]
                   for item in finished["team_colour"]["neutral"]}
        require(regions == EXPECTED_REGIONS and neutral == EXPECTED_NEUTRAL,
                "alert has stale or incomplete garment team masks")
        overrides = finished["render_material_overrides"]
        require(len(overrides) == 1 and overrides[0]["object"] == "Male_Peasant_Body" and
                overrides[0]["material"] == "MI_Peasant" and overrides[0]["faces"] == 1577 and
                overrides[0]["to_material"] == "Byzantine_Brown_Padded_Linen",
                "alert short outer skirt does not retain the brown padded linen")
        require(finished["base_sha256"].lower() == APPROVED_BASE_SHA256,
                "alert used a different base model")

    # The raw manifest identifies inputs; catch an atlas rendered from stale action or rig files.
    sources = {
        "base_sha256": Path(raw["base"]),
        "b1_common_sha256": REPO / "art" / "hoplite" / "actions" / "b1_common.py",
        "b2_common_sha256": REPO / "art" / "hoplite" / "actions" / "b2_common.py",
    }
    for field, path in sources.items():
        require(raw[field] == sha256(path), f"raw manifest {field} differs from {path}")
    action = REPO / "art" / "hoplite" / "actions" / "b4" / "alert.json"
    action_hash = sha256(action)

    by_slot = {}
    red_pixels, min_margin = 0, min(CANVAS)
    for rec in records:
        slot_name = rec["slot"]
        require(slot_name.startswith("body_pikeman_alert-"), f"unexpected slot name {slot_name}")
        slot = int(slot_name.removeprefix("body_pikeman_alert-"))
        require(slot not in by_slot, f"duplicate slot {slot}")
        by_slot[slot] = rec
        phase, facing = rec["phase"], rec["facing"]
        require(rec["block"] == "alert_private" and
                rec["key"] == f"alert_private_p{phase:02d}_f{facing}", f"bad key for slot {slot}")
        require(rec["source"]["source"] == "b4/alert.json" and
                rec["source"]["action"] == "Hoplite_B4_Alert_Phases" and
                rec["source"]["sha256"] == action_hash, f"stale or unexpected action for slot {slot}")
        colour = np.asarray(Image.open(frame_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(frame_dir / rec["mask"]).convert("RGBA"))
        require(colour.shape == mask.shape == (CANVAS[1], CANVAS[0], 4), f"bad image size for slot {slot}")
        alpha = colour[:, :, 3]
        require(np.any(alpha), f"empty colour alpha for slot {slot}")
        require(np.array_equal(alpha, mask[:, :, 3]), f"mask alpha differs for slot {slot}")
        require(not np.any(mask[:, :, 2]), f"nonzero mask blue for slot {slot}")
        require(not np.any(mask[:, :, 0][alpha == 0]), f"team mask outside alpha for slot {slot}")
        require(rec["team_on_shadow_only"] == 0 and rec["raw_mask_alpha_max_diff"] <= 1,
                f"misaligned or shadow-coloured team mask for slot {slot}")
        bounds = rec["finished_bounds"]
        ys, xs = np.nonzero(alpha)
        actual = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        require(bounds == actual, f"recorded bounds differ from pixels for slot {slot}")
        margin = min(bounds[0], bounds[1], CANVAS[0] - bounds[2], CANVAS[1] - bounds[3])
        require(margin > 0, f"frame touches canvas edge at slot {slot}")
        min_margin = min(min_margin, margin)
        frame_red_pixels = int(np.count_nonzero(mask[:, :, 0]))
        if require_team_candidate:
            require(frame_red_pixels > 0, f"team colour missing from alert slot {slot}")
        red_pixels += frame_red_pixels
    require({s: (r["phase"], r["facing"]) for s, r in by_slot.items()} == expected_frames(),
            "private slots are not exactly phases 1..30 x facings 0..7")
    require(red_pixels > 0, "finished team mask is all zero")
    print(f"FINISHED: 240 slots, alpha/mask aligned, no clipping (minimum margin {min_margin} px); "
          f"{red_pixels} nonzero red mask pixels")
    return by_slot, red_pixels


def check_packed(root, by_slot, source_red_pixels, require_team_candidate=False):
    frame_dir = root / "frames" / "alert_private"
    packed = root / "units" / "Hoplite" / "body_pikeman_alert"
    manifest = read_json(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    require(manifest["unit"] == "Hoplite" and manifest["file"] == "body_pikeman_alert",
            "wrong packed file")
    require(manifest["frames"] == manifest["normal"] == len(rows) == 240 and
            manifest["alternate"] == 0, "packed frame counts differ from 240 normal / 0 alternate")
    require([int(r["slot"]) for r in rows] == list(range(240)) and
            all(r["alt"] == "0" for r in rows), "packed TSV has missing/duplicate/alternate slots")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv").upper(),
            "frames.tsv hash differs from manifest")
    require(manifest["framesFrom"] == {"alert_private": 240}, "unexpected replacement group")
    strength = manifest.get("teamMaskStrength", 1.0)
    require(0 < strength <= 1.0 and manifest["teamColour"] ==
            ("source mask red preserved" if strength == 1.0 else "source mask red attenuated"),
            "team colour was cleared or its strength is invalid")
    sprite_scale = manifest.get("spriteScale", 1.0)
    if require_team_candidate:
        require(abs(strength - 0.76) < 1e-9 and
                abs(sprite_scale - EXPECTED_SPRITE_SCALE) < 1e-9,
                "alert team-mask strength or sprite scale differs from the approved candidate")
    require(manifest["teamMaskRedPixels"] > 0 and source_red_pixels > 0,
            "source or packed team red mask is empty")
    replacements = manifest["replacements"]
    require(len(replacements) == 1 and replacements[0]["group"] == "alert_private" and
            replacements[0]["framesHere"] == 240, "replacement metadata differs")
    require(replacements[0]["framesJsonSha256"] == sha256(frame_dir / "frames.json").upper(),
            "finished frames.json hash differs from manifest")
    require(replacements[0]["sources"][0]["sha256"] ==
            sha256(REPO / "art" / "hoplite" / "actions" / "b4" / "alert.json"),
            "packed action source hash differs")

    pages = {}
    for index, meta in enumerate(manifest["pages"]):
        colour_path, mask_path = packed / meta["name"], packed / meta["mask"]
        require(meta["sha256"] == sha256(colour_path).upper() and
                meta["maskSha256"] == sha256(mask_path).upper(), f"page {index} hash differs")
        colour = np.asarray(Image.open(colour_path).convert("RGBA"))
        mask = np.asarray(Image.open(mask_path).convert("RGBA"))
        require(colour.shape == mask.shape == (meta["height"], meta["width"], 4),
                f"page {index} dimensions differ")
        require(np.array_equal(colour[:, :, 3], mask[:, :, 3]), f"page {index} alpha differs")
        pages[index] = colour, mask

    packed_red_pixels = 0
    for row in rows:
        slot = int(row["slot"])
        rec = by_slot[slot]
        colour = np.asarray(Image.open(frame_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(frame_dir / rec["mask"]).convert("RGBA")).copy()
        mask[:, :, 0] = np.rint(mask[:, :, 0].astype(np.float64) * strength).astype(np.uint8)
        left, top, right, bottom = rec["finished_bounds"]
        width, height = right - left, bottom - top
        require((int(row["w"]), int(row["h"])) == (width, height), f"rect size differs for slot {slot}")
        expected_ppu = EXPECTED_PPU if require_team_candidate else 64 / sprite_scale
        require(abs(float(row["ppu"]) - expected_ppu) < 1e-4,
                f"pixels per unit differs for slot {slot}")
        pivot_x = PIVOT[0] - left
        pivot_y = PIVOT[1] - (CANVAS[1] - bottom)
        require(abs(float(row["pivot_x"]) - pivot_x / width) < 1e-8 and
                abs(float(row["pivot_y"]) - pivot_y / height) < 1e-8,
                f"pivot differs for slot {slot}")
        page = int(row["page"])
        require(page in pages, f"missing page for slot {slot}")
        x, y = int(row["x"]), int(row["y"])
        page_colour, page_mask = pages[page]
        y_top = page_colour.shape[0] - (y + height)
        require(x >= 0 and y_top >= 0 and x + width <= page_colour.shape[1] and
                y_top + height <= page_colour.shape[0], f"out-of-page rect for slot {slot}")
        crop_colour = page_colour[y_top:y_top + height, x:x + width]
        crop_mask = page_mask[y_top:y_top + height, x:x + width]
        require(np.array_equal(crop_colour, colour[top:bottom, left:right]),
                f"packed colour differs from finished source for slot {slot}")
        require(np.array_equal(crop_mask, mask[top:bottom, left:right]),
                f"packed mask (including red) differs from finished source for slot {slot}")
        packed_red_pixels += int(np.count_nonzero(crop_mask[:, :, 0]))
    require(packed_red_pixels == manifest["teamMaskRedPixels"], "packed team red pixel count differs")
    print(f"PACKED: 240 normal slots, {len(pages)} page(s), all hashes and pivots valid; "
          f"every colour/mask crop round-trips; {packed_red_pixels} team red pixels at strength {strength}")


def contact_sheet(root, by_slot):
    """Seven representative phases, all eight facings, one sheet pixel per source pixel."""
    frame_dir = root / "frames" / "alert_private"
    phases = (1, 8, 11, 15, 23, 26, 30)
    margin, panel_w, panel_h, label_h, header_h = 52, 110, 200, 20, 36
    sheet = Image.new("RGB", (margin + 8 * panel_w, header_h + len(phases) * (panel_h + label_h)), "#383838")
    draw = ImageDraw.Draw(sheet)
    draw.text((5, 4), "RAW FINISHED SPRITES - 1:1 PIXELS - TEAM SHADER NOT APPLIED", fill="white")
    for facing in FACINGS:
        draw.text((margin + facing * panel_w + 4, 21), f"f{facing}", fill="white")
    for index, phase in enumerate(phases):
        top = header_h + index * (panel_h + label_h)
        draw.text((4, top + 4), f"p{phase:02d}", fill="white")
        for facing in FACINGS:
            rec = by_slot[8 * (phase - 1) + facing]
            x0, y0 = margin + facing * panel_w, top + label_h
            src = Image.open(frame_dir / rec["image"]).convert("RGBA")
            # A fixed 110x200 view around the shared pivot. No scaling or recentering.
            cut = src.crop((137, 72, 247, 272))
            sheet.paste(cut, (x0, y0), cut)
            draw.line((x0 + 55, y0 + 168, x0 + 55, y0 + 174), fill="#6b9eee")
    out = root / "alert_8_facing_native_size.png"
    sheet.save(out)
    print(f"CONTACT SHEET: {out} (1:1 pixels; raw colour, no team shader)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="isolated alert output root (default: runtime/preview/out/hoplite_alert)")
    parser.add_argument("--contact-sheet", action="store_true",
                        help="write a native-size all-facing review sheet under --root")
    parser.add_argument("--require-team-candidate", action="store_true",
                        help="require complete garment mask, 0.76 team strength and 90%% world scale")
    args = parser.parse_args()
    root = args.root.resolve()
    by_slot, red_pixels = check_finished(root, args.require_team_candidate)
    check_packed(root, by_slot, red_pixels, args.require_team_candidate)
    if args.contact_sheet:
        contact_sheet(root, by_slot)


if __name__ == "__main__":
    main()
