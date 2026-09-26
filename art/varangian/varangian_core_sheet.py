"""Compose a single Varangian core-state contact sheet per loadout."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hoplite" / "actions"))
import b1_sheet as bs  # noqa: E402


def main():
    state = sys.argv[1]
    spec = json.loads((HERE / "_work" / "core" / state / "sheet.json").read_text(encoding="utf-8"))
    parts = [bs.block_image(b, 0, len(b["labels"]), b.get("heading", state)) for b in spec["blocks"]]
    notes = spec.get("notes", [])
    head = 46 + 20 * len(notes) + 10
    sheet = Image.new("RGBA", (max(p.width for p in parts), head + sum(p.height + 4 for p in parts)),
                      (12, 12, 14, 255))
    d = ImageDraw.Draw(sheet)
    d.text((bs.PAD, 8), spec["title"], font=bs.F_TITLE, fill=bs.TEXT)
    for i, note in enumerate(notes):
        d.text((bs.PAD, 46 + 20 * i), note, font=bs.F_BODY, fill=bs.MUTED)
    y = head
    for part in parts:
        sheet.alpha_composite(part, (0, y))
        y += part.height + 4
    out = HERE / "review" / f"{state}_sheet.png"
    if out.exists():
        n = 1
        while out.with_name(f"{out.name}.bak.v{n}").exists():
            n += 1
        out.rename(out.with_name(f"{out.name}.bak.v{n}"))
    sheet.convert("RGB").save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
