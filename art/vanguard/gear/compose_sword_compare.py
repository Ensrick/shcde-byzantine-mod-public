"""Lay out sword_compare.py's renders as art/vanguard/review/sword_old_new_sheet.png: the old procedural sword
beside the author's Magpie, alone and in the thrust, with the checks' numbers.

  py -3 art/vanguard/gear/compose_sword_compare.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work" / "sword_compare"
OUT = HERE.parent / "review" / "sword_old_new_sheet.png"
BG, INK, DIM = (34, 37, 42), (236, 232, 221), (190, 184, 172)
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)


def load(path, scale=1):
    with Image.open(path) as im:
        im = im.convert("RGB")
    return im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST) if scale > 1 else im


def row(title, cells):
    h = max(im.height for _c, im in cells)
    w = sum(im.width for _c, im in cells) + 16 * (len(cells) - 1)
    out = Image.new("RGB", (w, h + 60), BG)
    d = ImageDraw.Draw(out)
    d.text((0, 0), title, font=FONT, fill=INK)
    x = 0
    for caption, im in cells:
        out.paste(im, (x, 30))
        d.text((x, 34 + h), caption, font=SMALL, fill=DIM)
        x += im.width + 16
    return out


def gate(g):
    fingers = g["finger_pad_gap_mm"]
    return (f"{'pass' if g['pass'] else 'fail: ' + ', '.join(g['failed'])} (palm gap {g['palm_gap_mm']} mm, finger pads "
            f"{min(fingers.values())} to {max(fingers.values())} mm, wrap {g['wrap_deg']} deg)")


def main():
    shots = json.loads((WORK / "shots.json").read_text(encoding="utf-8"))
    check = json.loads((HERE / "sword_check.json").read_text(encoding="utf-8"))
    m = check["model"]
    o, n = shots["old"], shots["new"]
    rows = [
        row("The swords alone, over a 1 m bar: old procedural (top), the Magpie (below)",
            [("300 px/m", load(shots["lineup_300"])), ("game scale, 57.37 px/m, shown 4x", load(shots["lineup_game"], 4))]),
        row("Sword thrust, three-quarter at 180 px/m: guard (phase 1) and contact (phase 12)",
            [("old, guard", load(o["guard_3q"])), ("Magpie, guard", load(n["guard_3q"])),
             ("old, contact", load(o["contact_3q"])), ("Magpie, contact", load(n["contact_3q"]))]),
        row("Game camera at 57.37 px/m, shown 3x: facing 1 and facing 3",
            [("old, guard, 1", load(o["guard_g1"], 3)), ("Magpie, guard, 1", load(n["guard_g1"], 3)),
             ("old, contact, 3", load(o["contact_g3"], 3)), ("Magpie, contact, 3", load(n["contact_g3"], 3))]),
        row("Close at 1000 px/m: the right fist (three-quarter and front) and the hilt",
            [("old fist", load(o["fist"])), ("Magpie fist", load(n["fist"])),
             ("old fist, front", load(o["fist_front"])), ("Magpie fist, front", load(n["fist_front"])),
             ("old hilt", load(o["hilt"])), ("Magpie hilt", load(n["hilt"]))]),
    ]
    g_old = check["old"]["right_fist_gate"]["1"]
    gates = check["new"]["right_fist_gate"]
    passed = [f for f, g in gates.items() if g["pass"]]
    odd = [f for f, g in gates.items() if not g["pass"]]
    straight = check["new"]["fist_on_round_grip_mm"]
    fingers = [straight[d] for d in ("index", "middle", "ring", "pinky")]
    notes = [
        f"The Magpie: \"{m['source']['title']}\" by {m['source']['author']} ({m['source']['site']}, "
        f"{m['source']['licence']}), at its own real-world size: {m['native']['length_m']} m from pommel to point "
        f"(old {m['old_procedural']['length_m']} m), the guard {m['native']['guard_width_m']} m (old "
        f"{m['old_procedural']['guard_width_m']} m). The origin is the fist's centre, as on the old sword, placed so "
        f"the fist clears the pommel and the guard by about 8 mm; the grip is made round, "
        f"{m['grip']['round_diameter_mm']:.0f} mm, from the pommel to the guard, and its ring removed. Its base "
        f"colour texture is kept (1024 px).",
        f"Right fist gate (grip_enclosure, over the fist's width): old {gate(g_old)}. Magpie: passes at phases "
        f"{', '.join(passed)}; at {', '.join(odd) or 'none'} it reads hand points tens of mm from the grip as inside "
        f"(the hold is the same in every phase). Measured straight on the round grip: palm {straight['hand']} mm "
        + (f"off, fingers {-max(fingers):.2f} to {-min(fingers):.2f} mm into it (limit 2)" if max(fingers) <= 0 else
           f"off, fingers {min(fingers)} to {max(fingers)} mm from it (negative: into it; limits 2 in, 3 off)")
        + ", the thumb over the index finger.",
        f"Crossings over the 16 thrust phases: old sword {', '.join(check['old']['sword_touches']) or 'none'} in "
        f"{check['old']['phases_touching']} phases; the Magpie {', '.join(check['new']['sword_touches']) or 'none'}.",
    ]
    width = max(r.width for r in rows) + 40
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = []
    for note in notes:                          # wrapped to the sheet's width
        line = ""
        for word in note.split(" "):
            if line and measure.textlength(line + " " + word, font=SMALL) > width - 40:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        lines.append(line)
    height = sum(r.height for r in rows) + 40 + 24 * len(lines) + 20
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((20, 12), "Vanguard sword: old procedural beside the author's Magpie", font=FONT, fill=INK)
    y = 44
    for line in lines:
        d.text((20, y), line, font=SMALL, fill=DIM)
        y += 24
    y += 10
    for r in rows:
        sheet.paste(r, (20, y))
        y += r.height
    if OUT.exists():
        k = 1
        while OUT.with_name(f"{OUT.name}.bak.v{k}").exists():
            k += 1
        OUT.rename(OUT.with_name(f"{OUT.name}.bak.v{k}"))
    sheet.save(OUT)
    print(OUT, sheet.size)


main()
