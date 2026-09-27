"""Verify and compose the isolated melee-entry frames at native 1:1 size.

Pure Pillow; no Blender, game process or installed game files are accessed.
Run only after the beauty and mask passes of build_candidate.py complete.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BR = HERE.parent.parent
RAW = HERE / "_work" / "raw" / "rider"
BASE = BR / "_work" / "private_frames"
SIZE = 256
HEADER = 25
BACKGROUND = (128, 112, 80, 255)
BEAUTY_ONLY = "--beauty-only" in sys.argv


def source(layer, slot):
    prefix = "body_horse_archer_top" if layer == "rider" else "body_horse_archer"
    with Image.open(BASE / layer / f"{prefix}-{slot}.png") as image:
        assert image.size == (SIZE, SIZE)
        return image.convert("RGBA")


def entry(slot):
    stem = f"body_horse_archer_top-{slot}"
    with Image.open(RAW / f"{stem}.png") as image:
        beauty = image.convert("RGBA")
    if not BEAUTY_ONLY:
        with Image.open(RAW / f"{stem}_m.png") as image:
            mask = image.convert("RGBA")
        assert beauty.size == mask.size == (SIZE, SIZE), slot
    assert beauty.getchannel("A").getbbox(), ("empty", slot)
    if not BEAUTY_ONLY:
        assert beauty.getchannel("A").tobytes() == mask.getchannel("A").tobytes(), ("alpha", slot)
        assert mask.getchannel("R").getbbox(), ("no team colour", slot)
    return beauty


def pair(horse, rider):
    matte = Image.new("RGBA", (SIZE, SIZE), BACKGROUND)
    matte.alpha_composite(horse)
    matte.alpha_composite(rider)
    return matte


def mean_rgb_change(a, b):
    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    return round(sum((i % 256) * n for i, n in enumerate(diff.histogram())) /
                 (3 * SIZE * SIZE), 2)


def main():
    expected = {f"body_horse_archer_top-{slot}{suffix}.png"
                for slot in range(56) for suffix in (("",) if BEAUTY_ONLY else ("", "_m"))}
    actual = {p.name for p in RAW.glob("*.png")}
    assert expected <= actual and (BEAUTY_ONLY or actual == expected), (
        "candidate file set", sorted(expected - actual), sorted(actual - expected))
    # A baseline comparison exists for every horse/upper layer of the entry.
    for facing in range(8):
        for phase in range(1, 9):
            native_slot = 128 + (phase - 1) * 8 + facing
            assert (BASE / "horse" / f"body_horse_archer-{native_slot}.png").is_file()
            assert (BASE / "rider" / f"body_horse_archer_top-{native_slot}.png").is_file()
        entry_slot = 48 + facing
        baseline_slot = 176 + facing
        for suffix in (("",) if BEAUTY_ONLY else ("", "_m")):
            candidate = RAW / f"body_horse_archer_top-{entry_slot}{suffix}.png"
            baseline = BASE / "rider" / f"body_horse_archer_top-{baseline_slot}{suffix}.png"
            assert candidate.read_bytes() == baseline.read_bytes(), ("phase 7 is not the native melee pose", facing, suffix)

    columns = 10  # carry + 7 entry poses + native hit + native repeat
    sheet = Image.new("RGBA", (columns * SIZE, 8 * (SIZE + HEADER)), (26, 26, 29, 255))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
    change_by_facing = {}
    for facing in range(8):
        idle = 1200 + facing
        cells = [("carry", pair(source("horse", idle), source("rider", idle)))]
        for phase in range(1, 8):
            slot = 128 + (phase - 1) * 8 + facing
            candidate_slot = (phase - 1) * 8 + facing
            cells.append((f"entry {phase}", pair(source("horse", slot), entry(candidate_slot))))
        for label, phase in (("native hit 8", 8), ("repeat 1", 1)):
            slot = 128 + (phase - 1) * 8 + facing
            cells.append((label, pair(source("horse", slot), source("rider", slot))))
        change_by_facing[facing] = {
            "carry_to_entry_1": mean_rgb_change(cells[0][1], cells[1][1]),
            "entry_7_to_native_hit_8": mean_rgb_change(cells[7][1], cells[8][1]),
            "ordinary_melee_7_to_8": mean_rgb_change(
                pair(source("horse", 128 + 6 * 8 + facing),
                     source("rider", 128 + 6 * 8 + facing)), cells[8][1]),
            "entry_internal_max": max(mean_rgb_change(a[1], b[1])
                                      for a, b in zip(cells[1:7], cells[2:8])),
        }
        for col, (label, frame) in enumerate(cells):
            x, y = col * SIZE, facing * (SIZE + HEADER)
            sheet.alpha_composite(frame, (x, y + HEADER))
            draw.text((x + 5, y + 4), f"f{facing}: {label}", font=font, fill="white")
    out = HERE / "review"
    out.mkdir(exist_ok=True)
    destination = out / "entry_all_facings_native_1x.png"
    sheet.save(destination)
    (out / "continuity_metrics.json").write_text(json.dumps(change_by_facing, indent=2), encoding="utf-8")
    print("PASS: " + ("56 beauty" if BEAUTY_ONLY else "56 beauty + 56 team-mask") +
          " source frames, alpha and native-scale 8-facing composition")
    print(destination)
    print("continuity metrics:", change_by_facing)
    diagnostics = HERE / "_work" / "diagnostics.json"
    assert diagnostics.is_file(), "missing Blender geometry proof"
    data = json.loads(diagnostics.read_text(encoding="utf-8"))
    checks = data["diagnostics"]
    assert [row["phase"] for row in checks] == list(range(1, 8))
    for row in checks:
        assert row["left_short_mm"] == row["right_short_mm"] == 0, row
        assert row["feet_off_stirrups_mm"] == 0, row
        assert max(row["left_wrist_deg"], row["right_wrist_deg"]) < 30, row
        assert row["bow_horse_crossings"] == 0, row
        assert row["spear_horse_crossings"] == 0, row
        assert row["spear_body_crossings_away_from_grip"] == 0, row
    assert all(m["carry_to_entry_1"] < 0.20 and
               m["entry_7_to_native_hit_8"] == m["ordinary_melee_7_to_8"]
               for m in change_by_facing.values()), change_by_facing
    print("PASS: zero prop collisions/limb shortfall, wrists <30°, native hit join exact")
    print("diagnostics:", checks)


if __name__ == "__main__":
    main()
