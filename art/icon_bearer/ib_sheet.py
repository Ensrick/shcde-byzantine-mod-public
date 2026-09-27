"""Compose an Icon Bearer review sheet (system Python 3 with Pillow).

  py -3 art/icon_bearer/ib_sheet.py <name> [sheet]

Reads _work/<name>/<part>.json written by a builder and writes review/<name>_<part>.png, laid out as the
Hoplite's (art/hoplite/actions/b1_sheet.py): three-quarter view, then the game camera at facings 1 and 3,
enlarged 3x nearest-neighbour.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hoplite" / "actions"))
import b1_sheet as bs  # noqa: E402


def wrap(text, width):
    """A note's lines, broken between words so that each fits `width` px (a narrow sheet)."""
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines, line = [], ""
    for word in text.split():
        more = f"{line} {word}".strip()
        if line and d.textlength(more, font=bs.F_BODY) > width:
            lines.append(line)
            line = word
        else:
            line = more
    return lines + [line]


def main():
    name = sys.argv[1]
    part = sys.argv[2] if len(sys.argv) > 2 else "sheet"
    spec = json.loads((HERE / "_work" / name / f"{part}.json").read_text(encoding="utf-8"))
    per_row = spec.get("per_row", 12)
    parts = []
    for block in spec["blocks"]:
        count = len(block["custom_rows"][0]["paths"]) if "custom_rows" in block else len(block["labels"])
        for start in range(0, count, per_row):
            stop = min(count, start + per_row)
            head = block.get("heading", block.get("tag", ""))
            parts.append(bs.block_image(block, start, stop, head if count <= per_row else f"{head}: {start + 1}-{stop}"))
    width = max(p.width for p in parts)
    notes = [line for note in spec.get("notes", []) for line in wrap(note, width - 2 * bs.PAD)]
    head_h = 46 + 20 * len(notes) + 10
    sheet = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(sheet)
    d.text((bs.PAD, 8), spec["title"], font=bs.F_TITLE, fill=bs.TEXT)
    for i, line in enumerate(notes):
        d.text((bs.PAD, 46 + 20 * i), line, font=bs.F_BODY, fill=bs.MUTED)
    y = head_h
    for p in parts:
        sheet.alpha_composite(p, (0, y))
        y += p.height + 4
    out = HERE / "review" / f"{name}_{part}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
