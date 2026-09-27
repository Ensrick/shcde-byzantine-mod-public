"""Compose an icon-helper review sheet (system Python 3 with Pillow).

  py -3 art/icon_bearer/deaths/sheet.py <state>

Reads art/icon_bearer/deaths/_work/<state>/sheet.json written by the builder and writes
art/icon_bearer/deaths/review/<state>_sheet.png, laid out as ib_sheet.py (three-quarter view, then the game
camera at facings 1 and 3, enlarged 3x nearest-neighbour).
"""

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "hoplite" / "actions"))
import b1_sheet as bs  # noqa: E402


def main():
    state = sys.argv[1]
    spec = json.loads((HERE / "_work" / state / "sheet.json").read_text(encoding="utf-8"))
    per_row = spec.get("per_row", 12)
    parts = []
    for block in spec["blocks"]:
        count = len(block["custom_rows"][0]["paths"]) if "custom_rows" in block else len(block["labels"])
        for start in range(0, count, per_row):
            stop = min(count, start + per_row)
            head = block.get("heading", block.get("tag", ""))
            parts.append(bs.block_image(block, start, stop, head if count <= per_row else f"{head}: {start + 1}-{stop}"))
    notes = spec.get("notes", [])
    head_h = 46 + 20 * len(notes) + 10
    width = max(p.width for p in parts)
    sheet = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(sheet)
    d.text((bs.PAD, 8), spec["title"], font=bs.F_TITLE, fill=bs.TEXT)
    for i, line in enumerate(notes):
        d.text((bs.PAD, 46 + 20 * i), line, font=bs.F_BODY, fill=bs.MUTED)
    y = head_h
    for p in parts:
        sheet.alpha_composite(p, (0, y))
        y += p.height + 4
    out = HERE / "review" / f"{state}_sheet.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
