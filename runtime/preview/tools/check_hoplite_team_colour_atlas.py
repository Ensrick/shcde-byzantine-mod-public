"""Verify a staged, full-coverage Hoplite team-colour atlas without touching the game.

The source B3 frames must replace every previously staged Hoplite carrier slot.
Packed mask red may be deliberately attenuated; all other channels and colour
pixels must round-trip exactly from the newly finished source frames.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "art" / "hoplite" / "sprites"))
import carrier  # noqa: E402 - authoritative native Pikeman slot layout
EXPECTED = {
    "idle": 30,
    "walk": 128,
    "walk_x": 128,
    "melee_up": 64,
    "melee_level": 64,
    "melee_down": 64,
    "celebrate": 64,
    "sit": 32,
    "dig": 120,
    "death_back": 192,
    "death_back_arrow": 192,
    "death_forward": 192,
}
SLOT = re.compile(r"body_pikeman-(\d+)(x?)$")
APPROVED_BASE_SHA256 = "7da826f551e5e2859bbedec744caa57f51461210426a79d30a64e22b63fd8c54"
EXPECTED_SPRITE_SCALE = 0.9
EXPECTED_PPU = 64 / EXPECTED_SPRITE_SCALE
ARROW_SOURCE = "b4_arrow/death_back_arrow.json"
B3_REVIEW_ARROW_SOURCE = "b3/death_back_arrow.json"
EXPECTED_REGIONS = {
    ("Byzantine_Left_Forearm_Shield", "team_colour", 384),
    ("Male_Peasant_Body", "MI_Peasant", 52),  # long underskirt quads only
    ("Male_Peasant_Arms", "MI_Peasant", 1408),
    ("Male_Peasant_Body", "Byzantine_Brown_Padded_Linen", 2167),
    ("Byzantine_Padded_Sleeve_L", "Byzantine dark quilted padding", 128),
    ("Byzantine_Padded_Sleeve_R", "Byzantine dark quilted padding", 128),
}
EXPECTED_NEUTRAL = {
    "team_colour": 0.61,
    "MI_Peasant": 0.67,
    "Byzantine_Brown_Padded_Linen": 0.67,
    "Byzantine dark quilted padding": 0.67,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(root, reference, frames_root, arrow_source=ARROW_SOURCE, expected_strength=0.76):
    packed = root / "units" / "Hoplite" / "body_pikeman"
    manifest = load(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    keys = {(int(row["slot"]), int(row["alt"])) for row in rows}
    canonical = set()
    for name in carrier.all_slot_names():
        match = SLOT.fullmatch(name)
        require(match is not None, f"bad canonical carrier name: {name}")
        canonical.add((int(match.group(1)), int(bool(match.group(2)))))
    require(len(rows) == len(keys) == len(canonical) == 1270,
            "duplicate or missing slots")
    require(keys == canonical, "the native Pikeman carrier slot set changed")
    if reference is not None:
        with reference.open(newline="", encoding="utf-8") as handle:
            reference_rows = list(csv.DictReader(handle, delimiter="\t"))
        reference_keys = {(int(row["slot"]), int(row["alt"])) for row in reference_rows}
        require(len(reference_rows) == len(reference_keys) == 1270 and keys == reference_keys,
                "the optional reference atlas slot set differs")
    require(manifest["unit"] == "Hoplite" and manifest["file"] == "body_pikeman",
            "wrong packed unit/file")
    require(manifest["frames"] == 1270 and manifest["normal"] == 1142 and
            manifest["alternate"] == 128, "incorrect total/normal/alternate counts")
    require(manifest["framesFrom"] == EXPECTED, "a B3 action was omitted or a legacy source remained")
    expected_team_colour = ("source mask red preserved" if expected_strength == 1.0
                            else "source mask red attenuated")
    require(manifest["teamColour"] == expected_team_colour, "team mask mode differs")
    strength = manifest["teamMaskStrength"]
    require(0 < strength <= 1 and abs(strength - expected_strength) < 1e-9,
            f"unexpected team mask strength: {strength}")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv"), "TSV hash differs")
    require(manifest["teamMaskRedPixels"] > 0, "team mask has no visible coverage")
    require(abs(manifest.get("spriteScale", 1.0) - EXPECTED_SPRITE_SCALE) < 1e-9,
            "sprite scale is not the approved 90%")

    source = {}
    base_hashes = set()
    arrow_hash = sha256(REPO / "art" / "hoplite" / "actions" / arrow_source)
    for group, expected_count in EXPECTED.items():
        group_dir = frames_root / group
        doc = load(group_dir / "frames.json")
        require(len(doc["frames"]) == expected_count, f"{group}: wrong source count")
        base_hashes.add(doc["base_sha256"])
        require(doc["camera"]["canvas"] == [384, 384] and
                doc["camera"]["pivot_px_bottom_left"] == [192, 144],
                f"{group}: camera or pivot differs")
        regions = {(region["object"], region["material"], region["faces"])
                   for region in doc["team_colour"]["regions"]}
        neutral = {item["material"]: item["neutral_albedo"]
                   for item in doc["team_colour"]["neutral"]}
        require(regions == EXPECTED_REGIONS and neutral == EXPECTED_NEUTRAL,
                f"{group}: expected shield, underskirt and sleeve team regions/materials not rendered")
        overrides = doc["render_material_overrides"]
        require(len(overrides) == 1 and overrides[0]["object"] == "Male_Peasant_Body" and
                overrides[0]["material"] == "MI_Peasant" and overrides[0]["faces"] == 1577 and
                overrides[0]["to_material"] == "Byzantine_Brown_Padded_Linen",
                f"{group}: short outer skirt render override differs")
        for rec in doc["frames"]:
            if group == "death_back_arrow":
                require(rec["source"]["source"] == arrow_source and
                        rec["source"]["sha256"].upper() == arrow_hash,
                        f"ranged death did not use the expected arrow source {arrow_source}")
            match = SLOT.fullmatch(rec["slot"])
            require(match is not None, f"{group}: bad carrier slot {rec['slot']}")
            key = (int(match.group(1)), bool(match.group(2)))
            require(key not in source, f"duplicate source slot {key}")
            require(rec["team_on_shadow_only"] == 0 and
                    rec["raw_mask_alpha_max_diff"] <= 1, f"{group}: source mask misalignment")
            source[key] = (group_dir, rec)
    require(len(source) == 1270 and set(source) == {(slot, bool(alt)) for slot, alt in keys},
            "source actions do not fill the complete carrier slot set")
    require(base_hashes == {APPROVED_BASE_SHA256}, "an action used a different base model")

    pages = {}
    for index, meta in enumerate(manifest["pages"]):
        colour_path, mask_path = packed / meta["name"], packed / meta["mask"]
        require(sha256(colour_path) == meta["sha256"] and
                sha256(mask_path) == meta["maskSha256"], f"page {index}: hash differs")
        colour = np.asarray(Image.open(colour_path).convert("RGBA"))
        mask = np.asarray(Image.open(mask_path).convert("RGBA"))
        require(colour.shape == mask.shape == (meta["height"], meta["width"], 4),
                f"page {index}: dimensions differ")
        require(np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"page {index}: alpha differs")
        pages[index] = colour, mask

    per_action = Counter()
    red_pixels = 0
    for row in rows:
        key = (int(row["slot"]), bool(int(row["alt"])))
        group_dir, rec = source[key]
        colour = np.asarray(Image.open(group_dir / rec["image"]).convert("RGBA"))
        mask = np.asarray(Image.open(group_dir / rec["mask"]).convert("RGBA"))
        require(np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"{rec['key']}: source colour/mask alpha differs")
        require(not np.any(mask[:, :, 2]) and not np.any(mask[:, :, 0][colour[:, :, 3] == 0]),
                f"{rec['key']}: invalid source mask blue or red on transparent pixel")
        left, top, right, bottom = rec["finished_bounds"]
        width, height = right - left, bottom - top
        require(0 < left < right < 384 and 0 < top < bottom < 384,
                f"{rec['key']}: canvas edge touched")
        require((int(row["w"]), int(row["h"])) == (width, height) and
                abs(float(row["ppu"]) - EXPECTED_PPU) < 1e-4,
                f"{rec['key']}: rect or scale differs")
        pivot_x = (192 - left) / width
        pivot_y = (144 - (384 - bottom)) / height
        require(abs(float(row["pivot_x"]) - pivot_x) < 1e-8 and
                abs(float(row["pivot_y"]) - pivot_y) < 1e-8,
                f"{rec['key']}: pivot differs")
        page_colour, page_mask = pages[int(row["page"])]
        x, y = int(row["x"]), int(row["y"])
        y_top = page_colour.shape[0] - y - height
        require(x >= 0 and y_top >= 0 and x + width <= page_colour.shape[1] and
                y_top + height <= page_colour.shape[0], f"{rec['key']}: outside page")
        expected_colour = colour[top:bottom, left:right]
        expected_mask = mask[top:bottom, left:right].copy()
        expected_mask[:, :, 0] = np.rint(expected_mask[:, :, 0].astype(np.float64) * strength).astype(np.uint8)
        actual_colour = page_colour[y_top:y_top + height, x:x + width]
        actual_mask = page_mask[y_top:y_top + height, x:x + width]
        require(np.array_equal(actual_colour, expected_colour) and
                np.array_equal(actual_mask, expected_mask),
                f"{rec['key']}: colour or attenuated mask did not round-trip")
        require(not np.any(actual_mask[:, :, 0][actual_colour[:, :, 3] == 0]),
                f"{rec['key']}: team tint leaked outside the sprite")
        count = int(np.count_nonzero(actual_mask[:, :, 0]))
        require(count > 0, f"{rec['key']}: team tint missing from this frame")
        per_action[group_dir.name] += count
        red_pixels += count
    require(all(per_action[group] > 0 for group in EXPECTED),
            f"team tint missing from an action: {dict(per_action)}")
    require(red_pixels == manifest["teamMaskRedPixels"], "manifest team pixel count differs")
    print(json.dumps({"status": "PASS", "frames": len(rows), "normal": 1142, "alternate": 128,
                      "maskStrength": strength, "spriteScale": EXPECTED_SPRITE_SCALE,
                      "ppu": EXPECTED_PPU, "teamPixels": red_pixels,
                      "actions": dict(per_action)}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=HERE.parent / "out" / "hoplite_team_colour")
    parser.add_argument("--reference", type=Path,
                        help="optional previous atlas TSV for an additional slot-set comparison")
    parser.add_argument("--frames-root", type=Path,
                        help="finished source frames; defaults to <root>/frames")
    parser.add_argument("--allow-large-arrow-review", action="store_true",
                        help="validate the isolated original B3 enlarged-arrow atlas, never the final candidate")
    parser.add_argument("--expect-strength", type=float, default=0.76,
                        help="expected packed team mask strength (approved baseline: 0.76)")
    args = parser.parse_args()
    arrow_source = B3_REVIEW_ARROW_SOURCE if args.allow_large_arrow_review else ARROW_SOURCE
    check(args.root, args.reference, args.frames_root or args.root / "frames",
          arrow_source, args.expect_strength)


if __name__ == "__main__":
    main()
