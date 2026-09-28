"""Validate the isolated 12x8 private Hoplite ladder atlas and make a 1x sheet.

This checker deliberately has no game-install or runtime-writing path.
"""

import csv
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
OUT = HERE / "out"
BLOCK = "ladder_private"
FILE = "body_pikeman_ladder"
CANVAS = (384, 384)
PIVOT_BOTTOM = (192, 144)
SCALE = 0.9
MASK_STRENGTH = 1.0  # matches the installed main Hoplite at candidate creation


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def identical(a, b):
    return ImageChops.difference(a, b).getbbox() is None


def main():
    review = load(REPO / "art" / "hoplite" / "actions" / "b4_ladder_climb" / "validation.json")
    source = REPO / "art" / "shared_motions" / "data" / "ladder.json"
    need(review["body_motion_sha256"].upper() == sha(source), "motion no longer matches the B4 review")
    need(len(review["validation"]) == 12 and
         all(not p["shield_body_intersection_triangles"] and
             p["shield_ladder_intersection_triangles"] == 0 for p in review["validation"]),
         "B4 source shield geometry validation failed")
    action = load(OUT / "action.json")
    need(action["meta"]["source_motion_sha256"].upper() == sha(source) and
         action["actions"]["Hoplite_B4_Ladder_Phases"] ==
         load(source)["actions"]["Shared_Ladder_Climb"],
         "derived action diverges from the reviewed shared motion")
    raw = load(OUT / "raw" / BLOCK / "frames.json")
    frame_dir = OUT / "frames" / BLOCK
    finished = load(frame_dir / "frames.json")
    packed = OUT / "units" / "Hoplite" / FILE
    manifest = load(packed / "manifest.json")
    with (packed / "frames.tsv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    need(len(raw["frames"]) == len(finished["frames"]) == len(rows) == 96,
         "the private atlas does not have exactly 96 frames")
    need(raw["render"]["engine"] == "CYCLES" and raw["render"]["samples"] == 64 and
         raw["lighting"]["preset"] == "hoplite-b" and
         raw["render"]["denoise"] is False, "render settings differ from approved Hoplite lighting")
    need(raw["camera"]["canvas"] == list(CANVAS) and
         raw["camera"]["pivot_px_bottom_left"] == list(PIVOT_BOTTOM) and
         raw["camera"]["px_per_m"] == 57.37 and
         finished["atlas_pixels_per_unit"] == 64, "camera, canvas, scale, or pivot differs")
    need(load(frame_dir / "clipping.json") == [], "finisher reported clipped frames")
    need(manifest["unit"] == "Hoplite" and manifest["file"] == FILE and
         manifest["frames"] == manifest["normal"] == 96 and manifest["alternate"] == 0 and
         manifest["framesFrom"] == {BLOCK: 96}, "packed private file or frame count differs")
    need(abs(manifest["spriteScale"] - SCALE) < 1e-9 and
         abs(manifest["teamMaskStrength"] - MASK_STRENGTH) < 1e-9 and
         manifest["teamColour"] == "source mask red preserved" and
         manifest["teamMaskRedPixels"] > 0, "team mask/size differs from installed Hoplite")
    need(manifest["framesSha256"] == sha(packed / "frames.tsv"), "TSV hash differs from manifest")
    need(all(sha(packed / p["name"]) == p["sha256"] and
             sha(packed / p["mask"]) == p["maskSha256"] for p in manifest["pages"]),
         "packed page hash differs from manifest")
    by_slot = {}
    bounds = []
    for rec in finished["frames"]:
        phase, facing = rec["phase"], rec["facing"]
        slot = 8 * (phase - 1) + facing
        need(1 <= phase <= 12 and 0 <= facing < 8 and
             rec["key"] == f"{BLOCK}_p{phase:02d}_f{facing}" and
             rec["slot"] == f"{FILE}-{slot}", f"wrong private slot mapping: {rec['key']}")
        need(slot not in by_slot, f"duplicate private slot {slot}")
        by_slot[slot] = rec
        need(rec["source"]["action"] == "Hoplite_B4_Ladder_Phases" and
             rec["source"]["sha256"].upper() == sha(OUT / "action.json"),
             f"stale source action in {rec['key']}")
        need(rec["spear_butt_mm"] is None and rec["spear_shaft_axis_px"] is None,
             f"spear is visible in geometry: {rec['key']}")
        need(rec["team_on_shadow_only"] == 0 and rec["raw_mask_alpha_max_diff"] <= 1,
             f"mask/shadow alignment differs: {rec['key']}")
        c = Image.open(frame_dir / rec["image"]).convert("RGBA")
        m = Image.open(frame_dir / rec["mask"]).convert("RGBA")
        need(c.size == m.size == CANVAS and identical(c.getchannel("A"), m.getchannel("A")),
             f"alpha/canvas differs: {rec['key']}")
        box = c.getchannel("A").getbbox()
        need(box == tuple(rec["finished_bounds"]) and box and
             min(box[0], box[1], CANVAS[0] - box[2], CANVAS[1] - box[3]) > 0,
             f"clipped or incorrectly measured frame: {rec['key']}")
        need(not m.getchannel("B").getbbox(), f"unexpected blue mask channel: {rec['key']}")
        need(m.getchannel("R").getbbox() is not None,
             f"missing team mask on frame: {rec['key']}")
        bounds.append(box)
    need(set(by_slot) == set(range(96)) and
         [int(row["slot"]) for row in rows] == list(range(96)) and
         all(row["alt"] == "0" for row in rows), "private slots must be 0..95 in phase/facing order")
    pages = [(Image.open(packed / item["name"]).convert("RGBA"),
              Image.open(packed / item["mask"]).convert("RGBA")) for item in manifest["pages"]]
    for row in rows:
        rec = by_slot[int(row["slot"])]
        box = tuple(rec["finished_bounds"])
        c = Image.open(frame_dir / rec["image"]).convert("RGBA").crop(box)
        m = Image.open(frame_dir / rec["mask"]).convert("RGBA").crop(box)
        x, y, w, h = (int(row[k]) for k in ("x", "y", "w", "h"))
        pc, pm = pages[int(row["page"])]
        top = pc.height - y - h
        need((w, h) == c.size and identical(pc.crop((x, top, x+w, top+h)), c) and
             identical(pm.crop((x, top, x+w, top+h)), m),
             f"packed pixels differ from finished frame: slot {row['slot']}")
        need(abs(float(row["ppu"]) - 64 / SCALE) < 1e-4 and
             abs(float(row["pivot_x"]) - (192 - box[0]) / w) < 1e-8 and
             abs(float(row["pivot_y"]) - (144 - (384 - box[3])) / h) < 1e-8,
             f"native ground pivot/world size differs: slot {row['slot']}")
    # The global crop is identical for every cell: no per-frame centering or resampling.
    left, top = min(b[0] for b in bounds) - 4, min(b[1] for b in bounds) - 4
    right, bottom = max(b[2] for b in bounds) + 4, max(b[3] for b in bounds) + 4
    cw, ch = right - left, bottom - top
    label_w, label_h = 27, 19
    sheet = Image.new("RGB", (label_w + 8 * (cw + 4) + 4,
                              label_h + 12 * (ch + 4) + 4), (113, 105, 94))
    draw = ImageDraw.Draw(sheet)
    for facing in range(8):
        draw.text((label_w + 4 + facing * (cw + 4), 3), f"f{facing}", fill=(245, 228, 194))
    for phase in range(1, 13):
        draw.text((3, label_h + 4 + (phase - 1) * (ch + 4)), f"{phase:02d}", fill=(245, 228, 194))
        for facing in range(8):
            rec = by_slot[8 * (phase - 1) + facing]
            img = Image.open(frame_dir / rec["image"]).convert("RGBA").crop((left, top, right, bottom))
            cell = Image.new("RGBA", (cw, ch), (122, 115, 103, 255))
            cell.alpha_composite(img)
            sheet.paste(cell.convert("RGB"), (label_w + 4 + facing * (cw + 4),
                                             label_h + 4 + (phase - 1) * (ch + 4)))
    review_dir = OUT / "review"
    review_dir.mkdir(parents=True, exist_ok=True)
    sheet.save(review_dir / "ladder_8x12_native.png", optimize=True)
    result = {"schema": "hoplite_private_ladder_validation/1", "frames": 96,
              "slotRange": [0, 95], "phases": 12, "facings": 8, "allChecksPass": True,
              "minCanvasMarginPx": min(min(b[0], b[1], 384-b[2], 384-b[3]) for b in bounds),
              "nativeScale": SCALE, "teamMaskStrength": MASK_STRENGTH,
              "packedManifestSha256": sha(packed / "manifest.json"),
              "sheet": str((review_dir / "ladder_8x12_native.png").relative_to(REPO))}
    (OUT / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("PASS: 12 phases x 8 facings, slots 0..95, no clipping, hidden spear, aligned team mask, "
          "exact packed pixels, native pivot and 0.90 size")


if __name__ == "__main__":
    main()
