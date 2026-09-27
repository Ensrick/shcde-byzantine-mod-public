"""Validate the isolated 32-slot B4 rest atlas and make native-size review sheets.

The checks read only runtime/preview/out/hoplite_rest. Nothing is installed.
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
DEFAULT_ROOT = HERE.parent / "out" / "hoplite_rest"
ACTION = REPO / "art" / "hoplite" / "actions" / "b4_rest_shield" / "rest.json"
B3_ACTION = REPO / "art" / "hoplite" / "actions" / "b3" / "rest.json"
GROUP = "rest_private"
FILE = "body_pikeman_rest"
CANVAS = (384, 384)
PIVOT = (192, 144)
COUNT = 32


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check_action():
    b4 = read_json(ACTION)
    b3 = read_json(B3_ACTION)
    require(b4["actions"]["Hoplite_B4_Rest_Shield_Phases"] ==
            b3["actions"]["Hoplite_B3_Rest_Phases"], "B4 body poses differ from approved B3")
    require(b4.get("digit_pose_wxyz") == b3.get("digit_pose_wxyz") and
            b4.get("grip_file") == b3.get("grip_file"), "B4 grip differs from approved B3")
    checks = b4["meta"]["checks"]["candidate"]
    require(len(checks["hand_shield_triangle_pairs"]) == COUNT and
            max(checks["hand_shield_triangle_pairs"]) == 0,
            "B4 source reports hand/shield intersections")
    require(min(checks["nearest_hand_shield_mm"][7:]) >= 3.0,
            "B4 source reports insufficient transition/settled hand clearance")
    require(max(abs(v - 1.0) for v in checks["shield_low_mm"][11:]) <= 0.2,
            "B4 settled shield has lost ground contact")
    print("ACTION: B3 body poses identical; no hand/shield intersections; "
          f"minimum transition/settled clearance {min(checks['nearest_hand_shield_mm'][7:]):.1f} mm")


def check_finished(root, require_team_candidate=False):
    raw_dir = root / "raw" / GROUP
    frame_dir = root / "frames" / GROUP
    raw = read_json(raw_dir / "frames.json")
    finished = read_json(frame_dir / "frames.json")
    require(len(raw["frames"]) == len(finished["frames"]) == COUNT, "raw/finished count is not 32")
    require(raw["render"]["samples"] == finished["render"]["samples"] == 64,
            "render is not the 64-sample final pass")
    require(finished["camera"]["canvas"] == list(CANVAS), "camera canvas changed")
    require(finished["camera"]["pivot_px_bottom_left"] == list(PIVOT), "camera pivot changed")
    require(finished["atlas_pixels_per_unit"] == 64, "atlas pixels per unit changed")
    require(read_json(frame_dir / "clipping.json") == [], "finish reported clipped frames")
    if require_team_candidate:
        regions = {(region["object"], region["material"], region["faces"])
                   for region in finished["team_colour"]["regions"]}
        neutral = {item["material"]: item["neutral_albedo"]
                   for item in finished["team_colour"]["neutral"]}
        require(regions == EXPECTED_REGIONS and neutral == EXPECTED_NEUTRAL,
                "rest has stale or incomplete garment team masks")
        overrides = finished["render_material_overrides"]
        require(len(overrides) == 1 and overrides[0]["object"] == "Male_Peasant_Body" and
                overrides[0]["material"] == "MI_Peasant" and overrides[0]["faces"] == 1577 and
                overrides[0]["to_material"] == "Byzantine_Brown_Padded_Linen",
                "rest short outer skirt does not retain the brown padded linen")
        require(finished["base_sha256"].lower() == APPROVED_BASE_SHA256,
                "rest used a different base model")
    sources = {
        "base_sha256": Path(raw["base"]),
        "b1_common_sha256": REPO / "art" / "hoplite" / "actions" / "b1_common.py",
        "b2_common_sha256": REPO / "art" / "hoplite" / "actions" / "b2_common.py",
    }
    for field, path in sources.items():
        require(raw[field].upper() == sha256(path), f"raw {field} differs from {path}")

    by_slot = {}
    min_margin = min(CANVAS)
    red_pixels = 0
    for rec in finished["frames"]:
        slot_name = rec["slot"]
        require(slot_name.startswith(FILE + "-"), f"unexpected slot {slot_name}")
        slot = int(slot_name.removeprefix(FILE + "-"))
        require(slot not in by_slot, f"duplicate slot {slot}")
        by_slot[slot] = rec
        phase = slot + 1
        require(rec["block"] == GROUP and rec["phase"] == phase and rec["facing"] == 3 and
                rec["key"] == f"{GROUP}_p{phase:02d}_f3", f"bad phase/facing/key for slot {slot}")
        source = rec["source"]
        require(source["source"] == "b4_rest_shield/rest.json" and
                source["action"] == "Hoplite_B4_Rest_Shield_Phases" and
                source["sha256"].upper() == sha256(ACTION), f"stale action for slot {slot}")
        colour = np.asarray(Image.open(frame_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(frame_dir / rec["mask"]).convert("RGBA"))
        require(colour.shape == mask.shape == (CANVAS[1], CANVAS[0], 4), f"bad canvas at slot {slot}")
        alpha = colour[:, :, 3]
        require(np.any(alpha) and np.array_equal(alpha, mask[:, :, 3]),
                f"empty colour or differing mask alpha at slot {slot}")
        require(not np.any(mask[:, :, 2]) and not np.any(mask[:, :, 0][alpha == 0]),
                f"invalid blue/team mask at slot {slot}")
        require(rec["team_on_shadow_only"] == 0 and rec["raw_mask_alpha_max_diff"] <= 1,
                f"team mask alignment failed at slot {slot}")
        ys, xs = np.nonzero(alpha)
        bounds = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        require(rec["finished_bounds"] == bounds, f"recorded bounds differ at slot {slot}")
        margin = min(bounds[0], bounds[1], CANVAS[0] - bounds[2], CANVAS[1] - bounds[3])
        require(margin > 0, f"canvas edge touched at slot {slot}")
        min_margin = min(min_margin, margin)
        frame_red_pixels = int(np.count_nonzero(mask[:, :, 0]))
        if require_team_candidate:
            require(frame_red_pixels > 0, f"team colour missing from rest slot {slot}")
        red_pixels += frame_red_pixels
    require(set(by_slot) == set(range(COUNT)), "slots are not exactly 0..31")
    require(red_pixels > 0, "all team mask red pixels are zero")
    print(f"FINISHED: {COUNT} frames, alpha/mask aligned, minimum edge margin {min_margin} px, "
          f"{red_pixels} team red pixels")
    return by_slot, red_pixels


def check_packed(root, by_slot, source_red_pixels, require_team_candidate=False):
    frame_dir = root / "frames" / GROUP
    packed = root / "units" / "Hoplite" / FILE
    manifest = read_json(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    require(manifest["unit"] == "Hoplite" and manifest["file"] == FILE, "wrong packed file")
    require(manifest["frames"] == manifest["normal"] == len(rows) == COUNT and
            manifest["alternate"] == 0, "wrong packed counts")
    require([int(r["slot"]) for r in rows] == list(range(COUNT)) and
            all(r["alt"] == "0" for r in rows), "missing/duplicate/alternate packed slots")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv"), "TSV hash differs")
    require(manifest["framesFrom"] == {GROUP: COUNT}, "wrong frame group")
    strength = manifest.get("teamMaskStrength", 1.0)
    require(0 < strength <= 1.0 and manifest["teamColour"] ==
            ("source mask red preserved" if strength == 1.0 else "source mask red attenuated") and
            manifest["teamMaskRedPixels"] > 0 and source_red_pixels > 0,
            "team red was cleared or its strength is invalid")
    sprite_scale = manifest.get("spriteScale", 1.0)
    if require_team_candidate:
        require(abs(strength - 0.76) < 1e-9 and
                abs(sprite_scale - EXPECTED_SPRITE_SCALE) < 1e-9,
                "rest team-mask strength or sprite scale differs from the approved candidate")
    replacements = manifest["replacements"]
    require(len(replacements) == 1 and replacements[0]["group"] == GROUP and
            replacements[0]["framesHere"] == COUNT, "replacement metadata differs")
    require(replacements[0]["framesJsonSha256"] == sha256(frame_dir / "frames.json") and
            replacements[0]["sources"][0]["sha256"].upper() == sha256(ACTION),
            "packed source hash differs")

    pages = {}
    for i, meta in enumerate(manifest["pages"]):
        cp, mp = packed / meta["name"], packed / meta["mask"]
        require(meta["sha256"] == sha256(cp) and meta["maskSha256"] == sha256(mp),
                f"page {i} hashes differ")
        colour = np.asarray(Image.open(cp).convert("RGBA"))
        mask = np.asarray(Image.open(mp).convert("RGBA"))
        require(colour.shape == mask.shape == (meta["height"], meta["width"], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]), f"page {i} dimensions/alpha differ")
        pages[i] = colour, mask

    packed_red_pixels = 0
    for row in rows:
        slot = int(row["slot"])
        rec = by_slot[slot]
        colour = np.asarray(Image.open(frame_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(frame_dir / rec["mask"]).convert("RGBA")).copy()
        mask[:, :, 0] = np.rint(mask[:, :, 0].astype(np.float64) * strength).astype(np.uint8)
        left, top, right, bottom = rec["finished_bounds"]
        w, h = right - left, bottom - top
        expected_ppu = EXPECTED_PPU if require_team_candidate else 64 / sprite_scale
        require((int(row["w"]), int(row["h"])) == (w, h) and
                abs(float(row["ppu"]) - expected_ppu) < 1e-4,
                f"rect or ppu differs at slot {slot}")
        px, py = PIVOT[0] - left, PIVOT[1] - (CANVAS[1] - bottom)
        require(abs(float(row["pivot_x"]) - px / w) < 1e-8 and
                abs(float(row["pivot_y"]) - py / h) < 1e-8, f"pivot differs at slot {slot}")
        page = int(row["page"])
        require(page in pages, f"missing page at slot {slot}")
        page_colour, page_mask = pages[page]
        x, y = int(row["x"]), int(row["y"])
        y_top = page_colour.shape[0] - (y + h)
        require(x >= 0 and y_top >= 0 and x + w <= page_colour.shape[1] and
                y_top + h <= page_colour.shape[0], f"rect outside page at slot {slot}")
        crop_colour = page_colour[y_top:y_top + h, x:x + w]
        crop_mask = page_mask[y_top:y_top + h, x:x + w]
        require(np.array_equal(crop_colour, colour[top:bottom, left:right]) and
                np.array_equal(crop_mask, mask[top:bottom, left:right]),
                f"colour/mask crop differs at slot {slot}")
        packed_red_pixels += int(np.count_nonzero(crop_mask[:, :, 0]))
    require(packed_red_pixels == manifest["teamMaskRedPixels"], "packed team red count differs")
    print(f"PACKED: {COUNT} normal slots on {len(pages)} page(s); hashes, pivots and "
          "colour/mask round trips valid")


def native_size_sheets(root, by_slot):
    """A complete 1:1 contact sheet and a B3/B4 transition comparison at 1:1."""
    frame_dir = root / "frames" / GROUP
    crop = (137, 72, 247, 272)  # same fixed, pivot-centred crop as the alert review
    cell_w, cell_h = 118, 220
    sheet = Image.new("RGB", (8 * cell_w, 28 + 4 * cell_h), "#383838")
    draw = ImageDraw.Draw(sheet)
    draw.text((5, 5), "B4 REST - FRONT FACING - 1:1 NATIVE PIXELS", fill="white")
    for slot in range(COUNT):
        col, row = slot % 8, slot // 8
        x, y = col * cell_w, 28 + row * cell_h
        draw.text((x + 4, y + 2), f"phase {slot + 1:02d}", fill="white")
        src = Image.open(frame_dir / by_slot[slot]["image"]).convert("RGBA").crop(crop)
        sheet.paste(src, (x + 4, y + 18), src)
    full_path = root / "rest_32_phases_native_size.png"
    sheet.save(full_path)
    print(f"NATIVE REVIEW: {full_path}")

    b3_dir = HERE.parent / "out" / "hoplite_b3" / "frames" / "sit"
    if not (b3_dir / "frames.json").is_file():
        return
    b3 = read_json(b3_dir / "frames.json")
    old_by_phase = {r["phase"]: r for r in b3["frames"]}
    phases = (7, 8, 9, 10, 11, 12, 22, 32)
    compare = Image.new("RGB", (8 * cell_w, 28 + 2 * cell_h), "#383838")
    draw = ImageDraw.Draw(compare)
    draw.text((5, 5), "B3 (TOP) / B4 (BOTTOM) - 1:1 NATIVE PIXELS", fill="white")
    for col, phase in enumerate(phases):
        x = col * cell_w
        for row, (directory, name) in enumerate(((b3_dir, old_by_phase[phase]["image"]),
                                                  (frame_dir, by_slot[phase - 1]["image"]))):
            y = 28 + row * cell_h
            draw.text((x + 4, y + 2), f"phase {phase:02d}", fill="white")
            src = Image.open(directory / name).convert("RGBA").crop(crop)
            compare.paste(src, (x + 4, y + 18), src)
    compare_path = root / "rest_b3_b4_native_size.png"
    compare.save(compare_path)
    print(f"B3/B4 REVIEW: {compare_path}")

    # A nearest-neighbour enlargement makes the few native pixels at the
    # fingers/rim easy to inspect without changing the 1:1 review above.
    detail_phases = (8, 9, 10, 11, 12)
    detail_crop = (174, 150, 234, 222)
    zoom = 4
    detail_w = (detail_crop[2] - detail_crop[0]) * zoom
    detail_h = (detail_crop[3] - detail_crop[1]) * zoom
    detail = Image.new("RGB", (len(detail_phases) * (detail_w + 8), 28 + 2 * (detail_h + 22)), "#383838")
    pen = ImageDraw.Draw(detail)
    pen.text((5, 5), "B3 (TOP) / B4 (BOTTOM) - HAND/SHIELD DETAIL - 4X NEAREST", fill="white")
    for col, phase in enumerate(detail_phases):
        x = col * (detail_w + 8)
        for row, (directory, name) in enumerate(((b3_dir, old_by_phase[phase]["image"]),
                                                  (frame_dir, by_slot[phase - 1]["image"]))):
            y = 28 + row * (detail_h + 22)
            pen.text((x + 4, y + 2), f"phase {phase:02d}", fill="white")
            src = Image.open(directory / name).convert("RGBA").crop(detail_crop)
            src = src.resize((detail_w, detail_h), Image.Resampling.NEAREST)
            detail.paste(src, (x + 4, y + 18), src)
    detail_path = root / "rest_b3_b4_detail_4x.png"
    detail.save(detail_path)
    print(f"DETAIL REVIEW: {detail_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--contact-sheet", action="store_true")
    parser.add_argument("--require-team-candidate", action="store_true",
                        help="require complete garment mask, 0.76 team strength and 90%% world scale")
    args = parser.parse_args()
    root = args.root.resolve()
    check_action()
    by_slot, red_pixels = check_finished(root, args.require_team_candidate)
    check_packed(root, by_slot, red_pixels, args.require_team_candidate)
    if args.contact_sheet:
        native_size_sheets(root, by_slot)


if __name__ == "__main__":
    main()
