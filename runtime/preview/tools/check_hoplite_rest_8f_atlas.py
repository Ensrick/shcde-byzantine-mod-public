"""Audit the isolated 256-frame, eight-facing B4 Hoplite rest atlas.

This is an offline source/finished/packed check. It never touches the game.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ACTION = REPO / "art/hoplite/actions/b4_rest_shield/rest.json"
B3 = REPO / "art/hoplite/actions/b3/rest.json"
GROUP = "rest_private"
FILE = "body_pikeman_rest"
PHASES, FACINGS = 32, 8
COUNT = PHASES * FACINGS
CANVAS = (384, 384)
PIVOT = (192, 144)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def check_action(action_path, action_name):
    action = read(action_path)
    if action_name == "Hoplite_B4_Rest_Shield_Phases":
        b3 = read(B3)
        require(action["actions"][action_name] ==
                b3["actions"]["Hoplite_B3_Rest_Phases"], "B4 body differs from approved B3")
        check = action["meta"]["checks"]["candidate"]
    elif action_name == "Hoplite_B5_Rest_Lateral_Phases":
        prior = read(REPO / "art/hoplite/actions/b5_rest_planted/rest.json")
        source = prior["actions"]["Hoplite_B5_Rest_Planted_Phases"]
        candidate = action["actions"][action_name]
        legs = {f"{part}_{side}" for part in ("thigh", "calf", "foot") for side in "lr"}
        for key in ("rotation_quaternion", "location"):
            for bone, rows in source[key].items():
                require(candidate[key][bone][0] == rows[0], f"B5 phase1 differs: {bone}")
                if bone not in legs:
                    require(candidate[key][bone] == rows, f"B5 non-leg bone changed: {bone}")
        report = action["meta"]["lateral_ease"]["report"]
        require(len(report) == 32 and
                max(abs(report[i][f"{s}_y"] - report[0][f"{s}_y"])
                    for i in range(32) for s in "lr") <= 0.0001 and
                all(abs(r[f"{s}_sole_mm"] - 1.0) <= 0.25 for r in report for s in "lr"),
                "B5 lateral settle lifts/advances a foot")
        verified = read(action_path.parent / "geometry_validation.json")
        require(verified["action_sha256"] == sha(action_path), "B5 geometry check is stale")
        check = verified["checks"]
        require(max(check["shield_body_triangle_pairs"][1:]) == 0,
                "B5 shield intersects body after entry")
    else:
        raise ValueError(f"unsupported rest action {action_name}")
    require(len(check["hand_shield_triangle_pairs"]) == PHASES and
            max(check["hand_shield_triangle_pairs"]) == 0,
            "rest hand intersects shield")
    require(min(check["nearest_hand_shield_mm"][7:]) >= 3.0,
            "rest hand clearance below 3 mm")
    print(f"PASS {action_name}: source and zero hand/shield crossings in 32 phases")


def check_raw_and_finished(root, action_path, action_name):
    raw_dir, finished_dir = root / "raw" / GROUP, root / "frames" / GROUP
    raw, finished = read(raw_dir / "frames.json"), read(finished_dir / "frames.json")
    require(len(raw["frames"]) == len(finished["frames"]) == COUNT,
            "raw/finished atlas does not have 256 frames")
    require(raw["render"]["samples"] == finished["render"]["samples"] == 64,
            "not the approved 64-sample render")
    require(raw["camera"]["canvas"] == finished["camera"]["canvas"] == list(CANVAS) and
            raw["camera"]["pivot_px_bottom_left"] == finished["camera"]["pivot_px_bottom_left"] == list(PIVOT),
            "camera/canvas/pivot differs")
    require(finished["atlas_pixels_per_unit"] == 64, "native PPU differs")
    require(read(finished_dir / "clipping.json") == [], "finished sprites clip canvas")
    require(raw["base_sha256"].upper() == sha(raw["base"]), "base model changed since render")
    by_slot = {}
    red_pixels = 0
    for raw_rec, rec in zip(raw["frames"], finished["frames"]):
        phase, facing = rec["phase"], rec["facing"]
        slot = (phase - 1) * FACINGS + facing
        require(1 <= phase <= PHASES and 0 <= facing < FACINGS and
                slot not in by_slot and rec["slot"] == f"{FILE}-{slot}" and
                rec["key"] == f"{GROUP}_p{phase:02d}_f{facing}" and
                rec["block"] == GROUP and raw_rec["key"] == rec["key"],
                f"bad phase/facing/slot: {rec.get('key')}")
        require(rec["turntable_deg"] == (3 - facing) * 45,
                f"wrong render direction at {rec['key']}")
        source = rec["source"]
        require(source["source"] == action_path.relative_to(REPO / "art/hoplite/actions").as_posix() and
                source["action"] == action_name and
                source["sha256"].upper() == sha(action_path),
                f"wrong art source at {rec['key']}")
        colour, mask = rgba(finished_dir / rec["image"]), rgba(finished_dir / rec["mask"])
        require(colour.shape == mask.shape == (CANVAS[1], CANVAS[0], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]) and
                np.any(colour[:, :, 3]), f"missing or misaligned pixels at {rec['key']}")
        alpha = colour[:, :, 3]
        require(not np.any(alpha[0]) and not np.any(alpha[-1]) and
                not np.any(alpha[:, 0]) and not np.any(alpha[:, -1]),
                f"canvas clipping at {rec['key']}")
        require(not np.any(mask[:, :, 0][alpha == 0]),
                f"team mask leaks outside {rec['key']}")
        ys, xs = np.nonzero(alpha)
        require(rec["finished_bounds"] == [int(xs.min()), int(ys.min()),
                                            int(xs.max()) + 1, int(ys.max()) + 1],
                f"bounds wrong at {rec['key']}")
        red_pixels += int(np.count_nonzero(mask[:, :, 0]))
        by_slot[slot] = rec
    require(set(by_slot) == set(range(COUNT)) and red_pixels > 0,
            "missing/duplicate directional slots or team colour")
    print(f"PASS raw/finished: all {PHASES} phases x {FACINGS} facings, source, masks and canvas")
    return finished_dir, by_slot, red_pixels


def check_packed(root, finished_dir, by_slot, red_pixels):
    packed = root / "units" / "Hoplite" / FILE
    manifest = read(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    require(manifest["file"] == FILE and manifest["unit"] == "Hoplite" and
            manifest["frames"] == manifest["normal"] == len(rows) == COUNT and
            manifest["alternate"] == 0 and manifest["framesFrom"] == {GROUP: COUNT},
            "packed atlas inventory differs")
    require(manifest["teamMaskStrength"] == 1.0 and manifest["spriteScale"] == 0.9 and
            manifest["framesSha256"] == sha(packed / "frames.tsv"),
            "team color, scale, or frame table differs")
    pages = {}
    for i, meta in enumerate(manifest["pages"]):
        colour_path, mask_path = packed / meta["name"], packed / meta["mask"]
        require(meta["sha256"] == sha(colour_path) and meta["maskSha256"] == sha(mask_path),
                f"page {i} hash differs")
        colour, mask = rgba(colour_path), rgba(mask_path)
        require(colour.shape == mask.shape == (meta["height"], meta["width"], 4) and
                np.array_equal(colour[:, :, 3], mask[:, :, 3]),
                f"page {i} dimension/alpha differs")
        pages[i] = colour, mask
    seen, packed_red = set(), 0
    for row in rows:
        slot = int(row["slot"])
        require(slot in by_slot and slot not in seen and row["alt"] == "0",
                f"bad packed slot {slot}")
        seen.add(slot)
        rec = by_slot[slot]
        bounds = rec["finished_bounds"]
        left, top, right, bottom = bounds
        w, h = right - left, bottom - top
        require((int(row["w"]), int(row["h"])) == (w, h) and
                abs(float(row["ppu"]) - 64 / 0.9) < 0.0001,
                f"rect/PPU differs in slot {slot}")
        px, py = PIVOT[0] - left, PIVOT[1] - (CANVAS[1] - bottom)
        require(abs(float(row["pivot_x"]) - px / w) < 1e-8 and
                abs(float(row["pivot_y"]) - py / h) < 1e-8,
                f"pivot differs in slot {slot}")
        page = int(row["page"])
        require(page in pages, f"missing page for slot {slot}")
        colour_page, mask_page = pages[page]
        x, y = int(row["x"]), int(row["y"])
        y_top = colour_page.shape[0] - (y + h)
        require(x >= 0 and y_top >= 0 and x + w <= colour_page.shape[1] and
                y_top + h <= colour_page.shape[0], f"off-page slot {slot}")
        colour, mask = rgba(finished_dir / rec["image"]), rgba(finished_dir / rec["mask"])
        require(np.array_equal(colour_page[y_top:y_top + h, x:x + w],
                               colour[top:bottom, left:right]) and
                np.array_equal(mask_page[y_top:y_top + h, x:x + w],
                               mask[top:bottom, left:right]),
                f"packed crop differs at slot {slot}")
        packed_red += int(np.count_nonzero(mask_page[y_top:y_top + h, x:x + w, 0]))
    require(seen == set(range(COUNT)) and
            packed_red == manifest["teamMaskRedPixels"] == red_pixels,
            "packed team mask coverage differs")
    print(f"PASS packed: {COUNT} normal slots on {len(pages)} page(s); hashes, crops, pivots and mask")


def check_front_reference(reference, finished_dir):
    source = reference / "frames" / GROUP
    for phase in range(1, PHASES + 1):
        stem = f"{GROUP}_p{phase:02d}_f3"
        for suffix in (".png", "_m.png"):
            require(np.array_equal(rgba(source / (stem + suffix)),
                                   rgba(finished_dir / (stem + suffix))),
                    f"front-facing approved pixels differ at {stem}{suffix}")
    print("PASS front reference: all 32 front-facing colour/mask frames are byte-identical in pixels")


def check_phase1_reference(reference, finished_dir):
    source = reference / "frames" / GROUP
    for facing in range(FACINGS):
        stem = f"{GROUP}_p01_f{facing}"
        for suffix in (".png", "_m.png"):
            require(np.array_equal(rgba(source / (stem + suffix)),
                                   rgba(finished_dir / (stem + suffix))),
                    f"phase1 transition pixels differ at {stem}{suffix}")
    print("PASS phase1 reference: all eight facings pixel-identical to approved alert entry")


def make_review(root, finished_dir, label="B4"):
    """One output sprite pixel per native render pixel; red shader preview only."""
    phases = (1, 7, 8, 9, 10, 12, 22, 32)
    width, height = 136, 206
    sheet = Image.new("RGB", (32 + len(phases) * width, 50 + FACINGS * height), "#303033")
    pen = ImageDraw.Draw(sheet)
    pen.text((8, 8), f"HOPLITE {label} REST - 8 FACINGS, GAME-SIZE SPRITES (RED TEAM PREVIEW)", fill="white")
    for col, phase in enumerate(phases):
        pen.text((32 + col * width + 4, 30), f"phase {phase:02d}", fill="#f4d592")
    for facing in range(FACINGS):
        pen.text((5, 50 + facing * height + 10), str(facing), fill="white")
        for col, phase in enumerate(phases):
            stem = f"{GROUP}_p{phase:02d}_f{facing}"
            colour, mask = rgba(finished_dir / (stem + ".png")), rgba(finished_dir / (stem + "_m.png"))
            amount = mask[:, :, 0:1].astype(np.float64) / 255.0
            tinted = colour.copy()
            tint = np.array((0.8, 0.109, 0.219), dtype=np.float64)
            tinted[:, :, :3] = np.rint(colour[:, :, :3].astype(np.float64) *
                                      (1.0 - amount + amount * tint)).astype(np.uint8)
            image = Image.fromarray(tinted, "RGBA").crop((126, 76, 258, 276))
            image = image.resize((round(image.width * .9), round(image.height * .9)),
                                 Image.Resampling.NEAREST)
            x = 32 + col * width + (width - image.width) // 2
            y = 50 + facing * height + 7
            sheet.paste(image, (x, y), image)
    output = root / "rest_8f_native_review.png"
    sheet.save(output)
    print(f"REVIEW {output}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--front-reference", type=Path,
                    help="32-frame darker B4 rest source; require identical front-facing pixels")
    ap.add_argument("--phase1-reference", type=Path,
                    help="require all phase-1 facings to match an earlier 256-frame candidate")
    ap.add_argument("--action-source", type=Path, default=ACTION)
    ap.add_argument("--action-name", default="Hoplite_B4_Rest_Shield_Phases")
    ap.add_argument("--review", action="store_true", help="write a native-size, eight-facing red-team review")
    args = ap.parse_args()
    action_path = args.action_source.resolve()
    check_action(action_path, args.action_name)
    finished_dir, by_slot, red_pixels = check_raw_and_finished(args.root.resolve(), action_path, args.action_name)
    check_packed(args.root.resolve(), finished_dir, by_slot, red_pixels)
    if args.front_reference:
        check_front_reference(args.front_reference.resolve(), finished_dir)
    if args.phase1_reference:
        check_phase1_reference(args.phase1_reference.resolve(), finished_dir)
    if args.review:
        make_review(args.root.resolve(), finished_dir, "B5" if args.action_name.startswith("Hoplite_B5") else "B4")


if __name__ == "__main__":
    main()
