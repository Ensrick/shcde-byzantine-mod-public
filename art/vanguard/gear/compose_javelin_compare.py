"""Lay out javelin_compare.py's renders as art/vanguard/review/javelin_old_new_sheet.png: the old procedural
javelin beside the author's sulitsa, alone and in the idle's javelin kit, with the checks' numbers.

  py -3 art/vanguard/gear/compose_javelin_compare.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work" / "javelin_compare"
OUT = HERE.parent / "review" / "javelin_old_new_sheet.png"
BG, INK, DIM = (34, 37, 42), (236, 232, 221), (190, 184, 172)
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)


def load(path, scale=1):
    with Image.open(path) as im:
        im = im.convert("RGB")
    return im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST) if scale > 1 else im


def row(title, cells):
    """cells: [(caption, image)] side by side under a title."""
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


def main():
    shots = json.loads((WORK / "shots.json").read_text(encoding="utf-8"))
    check = json.loads((HERE / "javelin_check.json").read_text(encoding="utf-8"))
    m = check["model"]
    head = m["head"]
    rows = [
        row("The javelins alone, over a 1 m bar: old procedural (top), the sulitsa (below)",
            [("300 px/m", load(shots["lineup_300"])), ("game scale, 57.37 px/m, shown 4x", load(shots["lineup_game"], 4))]),
        row("Idle A01, javelin kit, three-quarter at 180 px/m",
            [("old", load(shots["old"]["3q"])), ("sulitsa", load(shots["new"]["3q"]))]),
        row("Idle A01, game camera at 57.37 px/m, shown 3x",
            [("old, facing 1", load(shots["old"]["g1"], 3)), ("sulitsa, facing 1", load(shots["new"]["g1"], 3)),
             ("old, facing 3", load(shots["old"]["g3"], 3)), ("sulitsa, facing 3", load(shots["new"]["g3"], 3))]),
        row("Close: the right fist at 1000 px/m (three-quarter and front), the shield-hand bundle at 500 px/m, "
            "the head at 1000 px/m",
            [("old fist", load(shots["old"]["fist"])), ("sulitsa fist", load(shots["new"]["fist"])),
             ("old fist, front", load(shots["old"]["fist_front"])), ("sulitsa fist, front", load(shots["new"]["fist_front"])),
             ("old bundle", load(shots["old"]["bundle"])), ("sulitsa bundle", load(shots["new"]["bundle"])),
             ("old head", load(shots["old"]["head"])), ("sulitsa head", load(shots["new"]["head"]))]),
    ]
    g_old, g_new = check["old"]["right_fist_gate"]["1"], check["new"]["right_fist_gate"]["1"]
    notes = [
        f"The sulitsa: \"{m['source']['title']}\" by {m['source']['author']} ({m['source']['site']}, "
        f"{m['source']['licence']}), scaled uniformly x{m['scale']} from {m['native_length_m']} m to "
        f"{m['length_m']} m, the old javelin's length; the grip {m['old_procedural']['grip_from_butt_m']} m from the "
        f"butt as before. Wood shaft, iron socket and blade.",
        f"Shaft {m['shaft_diameter_mm']['grip']} mm at the grip (old {m['old_procedural']['shaft_diameter_mm']:.0f} mm); "
        f"head {head['from_socket_m']} m from the socket, blade {head['blade_width_mm']} mm wide and "
        f"{head['blade_thickness_mm']} mm thick (old: a {m['old_procedural']['head_length_m']} m cone "
        f"{m['old_procedural']['head_width_mm']:.0f} mm across). At game scale the head is "
        f"{m['at_57_37_px_per_m']['head_px']} px long and {m['at_57_37_px_per_m']['blade_width_px']} px wide, "
        f"the shaft {m['at_57_37_px_per_m']['shaft_px']} px.",
        f"Right fist gate (grip_enclosure): old {'pass' if g_old['pass'] else 'fail: ' + ', '.join(g_old['failed'])} "
        f"(palm gap {g_old['palm_gap_mm']} mm, fingers {min(g_old['finger_pad_gap_mm'].values())} to "
        f"{max(g_old['finger_pad_gap_mm'].values())} mm); sulitsa "
        f"{'pass' if g_new['pass'] else 'fail: ' + ', '.join(g_new['failed'])} (palm gap {g_new['palm_gap_mm']} mm, "
        f"fingers {min(g_new['finger_pad_gap_mm'].values())} to {max(g_new['finger_pad_gap_mm'].values())} mm, "
        f"wrap {g_new['wrap_deg']} deg).",
        f"Crossings over the 32 idle phases: the javelin in the right hand touches nothing, old or new. The "
        f"spares in the shield hand touch {', '.join(check['new']['spares_touch'])} (old: the same, and each other).",
    ]
    width = max(r.width for r in rows) + 40
    height = sum(r.height for r in rows) + 40 + 26 * len(notes) + 20
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((20, 12), "Vanguard javelin: old procedural beside the author's sulitsa", font=FONT, fill=INK)
    y = 44
    for n in notes:
        d.text((20, y), n, font=SMALL, fill=DIM)
        y += 26
    y += 10
    for r in rows:
        sheet.paste(r, (20, y))
        y += r.height
    if OUT.exists():
        n = 1
        while OUT.with_name(f"{OUT.name}.bak.v{n}").exists():
            n += 1
        OUT.rename(OUT.with_name(f"{OUT.name}.bak.v{n}"))
    sheet.save(OUT)
    print(OUT, sheet.size)


main()
