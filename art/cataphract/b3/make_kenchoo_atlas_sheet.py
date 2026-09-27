"""Make a native-pixel review sheet from the isolated packed Kenchoo atlas.

The sheet samples every facing from all twelve Cataphract animation blocks.
It reads the packed pages and slot table, not the intermediate render PNGs.
"""

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw


REPO = Path(__file__).resolve().parents[3]
ROOT = REPO / "runtime" / "preview" / "out" / "cataphract_kenchoo"
ATLAS = ROOT / "identity_units" / "Cataphract" / "body_knight"
RAW = ROOT / "raw"
OUT = ROOT / "kenchoo_packed_native_qa.png"

# One representative phase from each complete action/family block.
ROWS = (
    ("walk_A", 4), ("walk_B", 4),
    ("gallop_A", 4), ("gallop_B", 4),
    ("idle_A", 4), ("idle_B", 4),
    ("celebrate_A", 16), ("celebrate_B", 16),
    ("melee_A", 9), ("melee_B", 9),
    ("deathA", 8), ("deathB", 8),
)


def main():
    manifest = json.loads((ATLAS / "manifest.json").read_text(encoding="utf-8"))
    if manifest["unit"] != "Cataphract" or manifest["frames"] != 2080:
        raise RuntimeError("candidate atlas is incomplete or has the wrong unit identity")
    with (ATLAS / "frames.tsv").open(encoding="utf-8", newline="") as stream:
        slots = {(int(r["slot"]), int(r["alt"])): r
                 for r in csv.DictReader(stream, delimiter="\t")}
    pages = {i: Image.open(ATLAS / page["name"]).convert("RGBA")
             for i, page in enumerate(manifest["pages"])}

    tile_w, tile_h, label_w, header_h = 320, 390, 88, 40
    sheet = Image.new("RGB", (label_w + 8 * tile_w, header_h + len(ROWS) * tile_h), "#35383c")
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 8), "Kenchoo Cataphract packed atlas - native pixels - team tint not applied", fill="white")
    for facing in range(8):
        draw.text((label_w + facing * tile_w + 8, 24), f"f{facing}", fill="white")

    for row_index, (block, phase) in enumerate(ROWS):
        raw = json.loads((RAW / block / "frames.json").read_text(encoding="utf-8"))
        selected = {int(r["facing"]): r for r in raw["frames"]
                    if r["phase"] == phase and not r["alt"]}
        if set(selected) != set(range(8)):
            raise RuntimeError(f"{block} phase {phase}: incomplete facings")
        y0 = header_h + row_index * tile_h
        draw.text((6, y0 + 6), block, fill="white")
        draw.text((6, y0 + 22), f"p{phase:02d}", fill="#a6c9ff")
        for facing in range(8):
            record = selected[facing]
            slot = int(record["slot"].removeprefix("body_knight-"))
            atlas_row = slots[slot, 0]
            page = pages[int(atlas_row["page"])]
            x, y, w, h = (int(atlas_row[k]) for k in ("x", "y", "w", "h"))
            crop = page.crop((x, page.height - y - h, x + w, page.height - y))
            pivot_x = float(atlas_row["pivot_x"]) * w
            pivot_top = (1.0 - float(atlas_row["pivot_y"])) * h
            tile_x = label_w + facing * tile_w
            # A common pivot across every cell shows actual gait/pose changes.
            paste_x = round(tile_x + 160 - pivot_x)
            paste_y = round(y0 + 316 - pivot_top)
            sheet.paste(crop, (paste_x, paste_y), crop)
            draw.line((tile_x + 156, y0 + 316, tile_x + 164, y0 + 316), fill="#7799bb")
            draw.line((tile_x + 160, y0 + 312, tile_x + 160, y0 + 320), fill="#7799bb")
    sheet.save(OUT, optimize=True)
    print(f"Native-pixel packed review: {OUT}")


if __name__ == "__main__":
    main()
