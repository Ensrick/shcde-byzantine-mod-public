"""Review sheet for one Stage B1 state (system Python 3 with Pillow, which Blender does not bundle).

  py -3 art/hoplite/actions/b1_sheet.py <state> [b1|b2] [sheet|hands]

Reads _work/b1/<state>/sheet.json from build_<state>.py and writes review/<state>_sheet.png
(B2: _work/b2/<state>/<part>.json to review/b2_<state>_<part>.png; "hands" holds the fist close-ups):
the three-quarter view, then the game camera at native size for facings 1 (right) and 3 (front),
enlarged 3x nearest-neighbour; a dark cross behind each frame marks the unit's pivot.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PAD, GUTTER, SCALE = 8, 112, 3
BG, BG_3Q, BG_GAME, PIVOT = (18, 18, 20), (62, 64, 69), (128, 112, 80), (60, 50, 34)
TEXT, MUTED, ACCENT = (236, 236, 236), (170, 172, 178), (242, 196, 92)
ROWS = [("3q", 1, BG_3Q, ["three-quarter", "180 px/m"]),
        ("g1", SCALE, BG_GAME, ["game camera", "facing 1 (right)", "60 px/m, 3x"]),
        ("g3", SCALE, BG_GAME, ["game camera", "facing 3 (front)", "60 px/m, 3x"]),
        ("g5", SCALE, BG_GAME, ["game camera", "facing 5 (left)", "60 px/m, 3x"])]


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY, F_SMALL = font(26, True), font(19, True), font(15), font(13)


def cell(path, scale, background, pivot):
    sprite = Image.open(path).convert("RGBA")
    img = Image.new("RGBA", sprite.size, background + (255,))
    if pivot:
        d = ImageDraw.Draw(img)
        x, y = round(pivot[0]), round(pivot[1])
        arm = 2 if scale > 1 else 5
        d.line([(x - arm, y), (x + arm, y)], fill=PIVOT + (255,))
        d.line([(x, y - arm), (x, y + arm)], fill=PIVOT + (255,))
    img.alpha_composite(sprite)
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST) if scale > 1 else img


def block_image(block, start, stop, heading):
    rows = []
    if "custom_rows" in block:                       # e.g. approved-vs-new strips: own labels per row
        for row in block["custom_rows"]:
            background = BG_GAME if row.get("bg") == "game" else BG_3Q
            cells = [cell(p, row.get("scale", 1), background, row.get("pivot")) for p in row["paths"][start:stop]]
            rows.append((row["label"], cells, row["labels"][start:stop]))
        return _compose(rows, heading)
    for view, scale, background, names in ROWS:
        if view not in block["views"]:
            continue
        v = block["views"][view]
        names = [n if "px/m" not in n else (f"{v['px_per_m']:.0f} px/m" if scale == 1 else f"{v['px_per_m']:.1f} px/m, 3x")
                 for n in names]
        cells = [cell(p, scale, background, v["pivot_px"]) for p in v["paths"][start:stop]]
        rows.append((names, cells, block["labels"][start:stop]))
    return _compose(rows, heading)


def _compose(rows, heading):
    width = GUTTER + max(sum(c.width for c in cells) + PAD * (len(cells) - 1) for _n, cells, _l in rows) + PAD
    height = 34 + sum(max(c.height for c in cells) + 22 + PAD for _n, cells, _l in rows)
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 6), heading, font=F_HEAD, fill=ACCENT)
    y = 34
    for names, cells, labels in rows:
        row_h = max(c.height for c in cells)
        for i, line in enumerate(names):
            d.text((PAD, y + 4 + 17 * i), line, font=F_SMALL, fill=MUTED)
        x = GUTTER
        for label, c in zip(labels, cells):
            img.alpha_composite(c, (x, y + row_h - c.height))
            d.text((x + (c.width - d.textlength(label, font=F_SMALL)) / 2, y + row_h + 3), label, font=F_SMALL,
                   fill=MUTED)
            x += c.width + PAD
        y += row_h + 22 + PAD
    return img


def main():
    state = sys.argv[1]
    stage = sys.argv[2] if len(sys.argv) > 2 else "b1"
    part = sys.argv[3] if len(sys.argv) > 3 else "sheet"      # "hands": the B2 fist close-ups
    spec = json.loads((HERE / "_work" / stage / state / f"{part}.json").read_text(encoding="utf-8"))
    per_row = spec.get("per_row", 16)
    parts = []
    for block in spec["blocks"]:
        count = len(block["custom_rows"][0]["paths"]) if "custom_rows" in block else len(block["labels"])
        for start in range(0, count, per_row):
            stop = min(count, start + per_row)
            name = block.get("heading", block.get("tag", ""))
            parts.append(block_image(block, start, stop, f"{name}: {start + 1}-{stop} of {count}"))
    notes = spec.get("notes", [])
    head_h = 46 + 20 * len(notes) + 10
    width = max(p.width for p in parts)
    sheet = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 8), spec["title"], font=F_TITLE, fill=TEXT)
    for i, line in enumerate(notes):
        d.text((PAD, 46 + 20 * i), line, font=F_BODY, fill=MUTED)
    y = head_h
    for p in parts:
        sheet.alpha_composite(p, (0, y))
        y += p.height + 4
    out = HERE / "review" / (f"{state}_{part}.png" if stage == "b1" else f"{stage}_{state}_{part}.png")
    out.parent.mkdir(exist_ok=True)
    sheet.convert("RGB").save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
