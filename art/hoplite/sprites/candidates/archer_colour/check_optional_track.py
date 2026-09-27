"""Check a packed optional Hoplite track against its approved 0.76 source.

Run check_recolour.py as well: it independently checks the per-pixel shield
formula, unchanged non-shield RGB, and identical source masks and metadata.
This checker verifies the atlas, slots, pivots, scale, page hashes, and exact
source-to-packed colour/mask crops at the new full team-mask strength.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


TRACKS = {
    "alert": ("body_pikeman_alert", 240, 240, 0, {"alert_private": 240}),
    "rest": ("body_pikeman_rest", 32, 32, 0, {"rest_private": 32}),
    "dig": ("body_pikeman_dig", 120, 120, 0, {"dig_private": 120}),
    "jog": ("body_pikeman_jog", 256, 128, 128,
            {"jog_private": 128, "jog_private_x": 128}),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--track", choices=TRACKS, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    args = parser.parse_args()
    name, count, normal, alternate, groups = TRACKS[args.track]
    source, candidate = args.source.resolve(), args.candidate.resolve()
    old_packed = source / "units" / "Hoplite" / name
    packed = candidate / "units" / "Hoplite" / name
    old_manifest = load(old_packed / "manifest.json")
    manifest = load(packed / "manifest.json")
    for key, value in {"unit": "Hoplite", "file": name, "frames": count,
                       "normal": normal, "alternate": alternate,
                       "framesFrom": groups, "spriteScale": 0.9}.items():
        require(old_manifest[key] == manifest[key] == value,
                f"{key}: baseline/candidate inventory differs")
    require(old_manifest["teamMaskStrength"] == 0.76 and
            old_manifest["teamColour"] == "source mask red attenuated",
            "baseline is not the checked 0.76 source")
    require(manifest["teamMaskStrength"] == 1.0 and
            manifest["teamColour"] == "source mask red preserved",
            "candidate does not use full-strength team colour")
    for base, new in zip(old_manifest["replacements"], manifest["replacements"]):
        require({k: v for k, v in base.items() if k != "framesJsonSha256"} ==
                {k: v for k, v in new.items() if k != "framesJsonSha256"},
                "packed action/render metadata differs")
        group = base["group"]
        require(new["framesJsonSha256"] == sha256(candidate / "frames" / group / "frames.json"),
                f"{group}: packed source metadata hash differs")
    require(len(old_manifest["replacements"]) == len(manifest["replacements"]) == len(groups),
            "replacement group count differs")
    require((old_packed / "frames.tsv").read_bytes() == (packed / "frames.tsv").read_bytes(),
            "slots, placement, pivots, or pixels-per-unit changed")
    require(manifest["framesSha256"] == sha256(packed / "frames.tsv"),
            "candidate TSV hash differs")
    packed_rows = rows(packed / "frames.tsv")
    require(len(packed_rows) == count, "packed frame count differs")
    expected = {(i, alt) for i in range(normal) for alt in
                ((0, 1) if alternate else (0,))}
    actual = {(int(row["slot"]), int(row["alt"])) for row in packed_rows}
    require(actual == expected and len(actual) == count,
            "native carrier slots differ or repeat")

    records = {}
    for group, expected_count in groups.items():
        doc = load(candidate / "frames" / group / "frames.json")
        require(len(doc["frames"]) == expected_count,
                f"{group}: candidate source count differs")
        for rec in doc["frames"]:
            slot = rec["slot"].split("-")[-1]
            key = (int(slot.removesuffix("x")), int(slot.endswith("x")))
            require(key in expected and key not in records,
                    f"{group}: repeated or unknown carrier slot {key}")
            records[key] = candidate / "frames" / group, rec
    require(set(records) == expected, "finished source has missing slots")

    pages = {}
    require(len(old_manifest["pages"]) == len(manifest["pages"]),
            "page count differs")
    for index, page in enumerate(manifest["pages"]):
        old_page = old_manifest["pages"][index]
        for field in ("name", "mask", "width", "height"):
            require(page[field] == old_page[field], f"page {index}: {field} changed")
        colour_path, mask_path = packed / page["name"], packed / page["mask"]
        require(sha256(colour_path) == page["sha256"] and
                sha256(mask_path) == page["maskSha256"],
                f"page {index}: colour or mask hash differs")
        colour, mask = rgba(colour_path), rgba(mask_path)
        require(colour.shape == mask.shape == (page["height"], page["width"], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"page {index}: shape or alpha differs")
        pages[index] = colour, mask

    red_count = 0
    min_margin = 384
    for row in packed_rows:
        key = int(row["slot"]), int(row["alt"])
        folder, rec = records[key]
        colour, mask = rgba(folder / rec["image"]), rgba(folder / rec["mask"])
        require(colour.shape == mask.shape == (384, 384, 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"slot {key}: source shape/alpha differs")
        require(not np.any(mask[:, :, 0][colour[:, :, 3] == 0]),
                f"slot {key}: team colour leaks outside silhouette")
        left, top, right, bottom = rec["finished_bounds"]
        ys, xs = np.nonzero(colour[:, :, 3])
        require([int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
                == [left, top, right, bottom],
                f"slot {key}: recorded bounds differ")
        margin = min(left, top, 384 - right, 384 - bottom)
        require(margin > 0, f"slot {key}: canvas edge touched")
        min_margin = min(min_margin, margin)
        w, h = right - left, bottom - top
        require((w, h) == (int(row["w"]), int(row["h"])) and
                abs(float(row["ppu"]) - 64 / 0.9) < 1e-4,
                f"slot {key}: crop or scale differs")
        px, py = (192 - left) / w, (144 - (384 - bottom)) / h
        require(abs(float(row["pivot_x"]) - px) < 1e-8 and
                abs(float(row["pivot_y"]) - py) < 1e-8,
                f"slot {key}: ground pivot differs")
        page_colour, page_mask = pages[int(row["page"])]
        x, y = int(row["x"]), int(row["y"])
        top_page = page_colour.shape[0] - y - h
        require(x >= 0 and top_page >= 0 and x + w <= page_colour.shape[1] and
                top_page + h <= page_colour.shape[0],
                f"slot {key}: outside packed page")
        colour_crop, mask_crop = colour[top:bottom, left:right], mask[top:bottom, left:right]
        require(np.array_equal(page_colour[top_page:top_page + h, x:x + w], colour_crop) and
                np.array_equal(page_mask[top_page:top_page + h, x:x + w], mask_crop),
                f"slot {key}: packed colour/mask crop differs")
        require(np.any(mask_crop[:, :, 0]), f"slot {key}: no team colour")
        red_count += int(np.count_nonzero(mask_crop[:, :, 0]))
    require(red_count == manifest["teamMaskRedPixels"],
            "manifest team-colour count differs")
    print(f"PASS {args.track}: {count} slots, {len(pages)} page(s), "
          f"full-strength mask, exact page hashes/crops/pivots, "
          f"{red_count} team pixels; minimum margin {min_margin} px")


if __name__ == "__main__":
    main()
