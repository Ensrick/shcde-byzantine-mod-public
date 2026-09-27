"""Compose review/helmet_look.png from _work/helmet/look.json (look_helmet.py), laid out as the Hoplite's sheets
(art/hoplite/actions/b1_sheet.py). System Python 3 with Pillow:  py -3 art/fire_siphoner/compose_look.py"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hoplite" / "actions"))
import b1_sheet as bs  # noqa: E402

spec = json.loads((HERE / "_work" / "helmet" / "look.json").read_text(encoding="utf-8"))
parts = [bs.block_image(b, 0, len(b["custom_rows"][0]["paths"]), b["heading"]) for b in spec["blocks"]]
width = max(p.width for p in parts)
measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
notes = []
for note in spec["notes"]:                      # broken between words to fit the narrow sheet
    line = ""
    for word in note.split():
        more = f"{line} {word}".strip()
        if line and measure.textlength(more, font=bs.F_BODY) > width - 2 * bs.PAD:
            notes.append(line)
            line = word
        else:
            line = more
    notes.append(line)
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
out = HERE / "review" / "helmet_look.png"
sheet.convert("RGB").save(out, optimize=True)
print("wrote", out, sheet.size)
