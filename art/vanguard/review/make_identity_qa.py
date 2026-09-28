"""Make 1:1 eight-facing QA sheets directly from the staged Vanguard identity atlas.

Run from the repo root:
    py -3.13 -B art/vanguard/review/make_identity_qa.py

No Blender or game is launched. A panel pixel is exactly one atlas pixel; the
script only crops and positions frames by their packed pivot. It fails if a
selected raw-frame slot is absent from the staged atlas or leaves its panel.
"""

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
ATLAS = REPO / "runtime/preview/out/identity_units/Vanguard/body_skirmisher"
RAW = REPO / "runtime/preview/out/vanguard/raw"
OUT = Path(__file__).resolve().parent
LABEL_W = 178
TOP_H = 78
SHEETS = {
    "vanguard_look2_identity_javelin_8f_1x.png": [
        ("Alert, javelin", "idle_javelin", 1),
        ("Relaxed, javelin", "idle_javelin", 17),
        ("Javelin spin", "idle_clip_spin", 8),
        ("Walk, javelin", "walk_javelin", 6),
        ("Run, javelin", "run_javelin", 6),
        ("Throw, windup", "throw", 12),
        ("Throw, release", "throw", 20),
        ("Death, arrow", "death_arrow", 20),
    ],
    "vanguard_look2_identity_sword_8f_1x.png": [
        ("Alert, sword", "idle_sword", 1),
        ("Relaxed, sword", "idle_sword", 17),
        ("Glance at sword", "idle_clip_glance", 16),
        ("Practice swing", "idle_clip_swing", 20),
        ("Walk, sword", "walk_sword", 6),
        ("Run, sword", "run_sword", 6),
        ("Sword thrust", "melee", 8),
        ("Sword swing", "melee", 24),
    ],
    "vanguard_look2_identity_utility_8f_1x.png": [
        ("Dig moat", "dig", 8),
        ("Climb ladder", "ladder_climb", 6),
        ("Fall from ladder", "ladder_fall", 5),
        ("Death, back", "death_back", 20),
        ("Death, forward", "death_forward", 20),
    ],
}


def font(size):
    path = Path("C:/Windows/Fonts/arial.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def frame_index(block):
    raw = json.loads((RAW / block / "frames.json").read_text(encoding="utf-8"))
    return {(int(f["phase"]), int(f["facing"])): int(f["slot"].rsplit("-", 1)[1])
            for f in raw["frames"] if not f["alt"]}


def main():
    table = {(int(r["slot"]), int(r["alt"])): r for r in
             csv.DictReader((ATLAS / "frames.tsv").open(encoding="utf-8", newline=""), delimiter="\t")}
    manifest = json.loads((ATLAS / "manifest.json").read_text(encoding="utf-8"))
    pages = [Image.open(ATLAS / p["name"]).convert("RGBA") for p in manifest["pages"]]
    groups = {block: frame_index(block) for rows in SHEETS.values() for _, block, _ in rows}
    title_font, label_font, face_font = font(17), font(14), font(13)
    # Find an unscaled panel size from every selected frame's offset relative
    # to its foot pivot, including wide throw poses and tall upright weapons.
    min_x = min_y = max_x = max_y = 0
    for rows in SHEETS.values():
        for _, block, phase in rows:
            for facing in range(8):
                r = table[(groups[block][(phase, facing)], 0)]
                w, h = int(r["w"]), int(r["h"])
                dx = -round(float(r["pivot_x"]) * w)
                dy = -round(h - float(r["pivot_y"]) * h)
                min_x, min_y = min(min_x, dx), min(min_y, dy)
                max_x, max_y = max(max_x, dx + w), max(max_y, dy + h)
    anchor_x, anchor_y = 8 - min_x, 8 - min_y
    cell_w, cell_h = anchor_x + max_x + 8, anchor_y + max_y + 8
    row_h = cell_h + 20
    for filename, rows in SHEETS.items():
        width, height = LABEL_W + 8 * cell_w, TOP_H + len(rows) * row_h
        canvas = Image.new("RGB", (width, height), "#302f30")
        pen = ImageDraw.Draw(canvas)
        pen.text((12, 7), "Vanguard look 2 — staged identity atlas, native pixels (1:1)",
                 font=title_font, fill="#f1eee9")
        pen.text((12, 33), "Eight game facings: right-back, right, right-front, front, left-front, left, left-back, back",
                 font=face_font, fill="#c9c5c0")
        for facing in range(8):
            x0 = LABEL_W + facing * cell_w
            pen.text((x0 + 8, 58), str(facing), font=face_font, fill="#f1eee9")
        for row_no, (label, block, phase) in enumerate(rows):
            y0 = TOP_H + row_no * row_h
            pen.text((12, y0 + 8), label, font=label_font, fill="#f1eee9")
            pen.text((12, y0 + 29), f"{block} · phase {phase}", font=face_font, fill="#c9c5c0")
            for facing in range(8):
                x0 = LABEL_W + facing * cell_w
                pen.rectangle((x0, y0, x0 + cell_w - 2, y0 + cell_h), fill="#756e65", outline="#9a9186")
                slot = groups[block][(phase, facing)]
                r = table[(slot, 0)]
                page = pages[int(r["page"])]
                x, y, w, h = (int(r[k]) for k in ("x", "y", "w", "h"))
                top = page.height - y - h  # atlas TSV measures y from the bottom
                frame = page.crop((x, top, x + w, top + h))
                pivot_x, pivot_y = float(r["pivot_x"]) * w, h - float(r["pivot_y"]) * h
                left = x0 + anchor_x - round(pivot_x)
                upper = y0 + anchor_y - round(pivot_y)
                if left < x0 or left + w > x0 + cell_w or upper < y0 or upper + h > y0 + cell_h:
                    raise RuntimeError(f"{filename}: slot {slot} would leave its 1:1 panel")
                canvas.paste(frame, (left, upper), frame)
                pen.text((x0 + 5, y0 + cell_h + 1), f"slot {slot}", font=face_font, fill="#e5e2de")
        output = OUT / filename
        canvas.save(output)
        print(f"{output}: {width}x{height}, {len(rows)} states x 8 facings, 1:1")


if __name__ == "__main__":
    main()
