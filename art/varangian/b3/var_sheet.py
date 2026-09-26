"""Compose a Varangian B3 review sheet (system Python 3 with Pillow).

  py -3 art/varangian/b3/var_sheet.py <state> [sheet|hands|lab]

Reads _work/<state>/<part>.json written by the builder and writes review/<state>_<part>.png ("lab":
_work/<state>/lab.png, never reviewed). The layout is the Hoplite's (art/hoplite/actions/b1_sheet.py):
three-quarter view, then the game camera at facings 1 and 3, enlarged 3x nearest-neighbour.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "hoplite" / "actions"))
import b1_sheet as bs  # noqa: E402


def main():
    state = sys.argv[1]
    part = sys.argv[2] if len(sys.argv) > 2 else "sheet"
    spec = json.loads((HERE / "_work" / state / f"{part}.json").read_text(encoding="utf-8"))
    per_row = spec.get("per_row", 12)
    parts = []
    for block in spec["blocks"]:
        count = len(block["custom_rows"][0]["paths"]) if "custom_rows" in block else len(block["labels"])
        for start in range(0, count, per_row):
            stop = min(count, start + per_row)
            name = block.get("heading", block.get("tag", ""))
            parts.append(bs.block_image(block, start, stop, name if count <= per_row else f"{name}: {start + 1}-{stop}"))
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
    out = (HERE / "_work" / state / "lab.png") if part == "lab" else (HERE / "review" / f"{state}_{part}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
