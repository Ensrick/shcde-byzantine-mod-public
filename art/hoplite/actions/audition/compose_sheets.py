"""Labelled audition sheets from render_auditions.py's manifest (system Python 3 with Pillow).

Pillow is not bundled with Blender, so this runs outside it:
  py -3 art/hoplite/actions/audition/compose_sheets.py
Writes one sheet per Hoplite action (sheet_<action>.png) next to this file, and one strip per
candidate under _work/strips/ for close inspection. Game-camera frames are enlarged 3x with
nearest-neighbour sampling; a small cross behind each frame marks the unit's pivot on the ground.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"
PHASES = HERE / "phases.json"
STRIPS = HERE / "_work" / "strips"
GAME_SCALE = 3
PAD = 10
GUTTER = 118
BG = (30, 31, 34)
BG_3Q = (62, 64, 69)
BG_GAME = (128, 112, 80)     # sand-coloured ground, closer to the game's terrain than grey
PIVOT = (60, 50, 34)
TEXT = (236, 236, 236)
MUTED = (170, 172, 178)
ACCENT = (242, 196, 92)
ORDER = ["idle", "walk", "run", "attack", "hit", "death", "dig",
         "attack_overhead", "death_forward", "celebrate", "sit"]
TITLES = {
    "idle": "idle", "walk": "walk", "run": "run (the Pikeman carrier has no run state)",
    "attack": "attack (underarm spear jab, rebuilt as a whole-body move)",
    "hit": "hit (the Pikeman carrier has no hit state)", "death": "death, backward fall",
    "dig": "dig moat (the carrier digs with a shovel)",
    "attack_overhead": "overhead blow (carrier melee phases 5-8; beyond the Stage A brief)",
    "death_forward": "death, forward fall (carrier state 113; beyond the Stage A brief)",
    "celebrate": "celebrate (carrier state 3; beyond the Stage A brief)",
    "sit": "sit down and rest (carrier state 1; beyond the Stage A brief)",
}


def font(size, bold=False):
    names = ["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY, F_SMALL = font(30, True), font(21, True), font(16), font(14)


def frame_cell(path, scale, background, pivot):
    sprite = Image.open(HERE / path).convert("RGBA")
    cell = Image.new("RGBA", sprite.size, background + (255,))
    if pivot:
        draw = ImageDraw.Draw(cell)
        x, y = round(pivot[0]), round(pivot[1])
        arm = 2 if scale > 1 else 5
        draw.line([(x - arm, y), (x + arm, y)], fill=PIVOT + (255,))
        draw.line([(x, y - arm), (x, y + arm)], fill=PIVOT + (255,))
    cell.alpha_composite(sprite)
    if scale > 1:
        cell = cell.resize((cell.width * scale, cell.height * scale), Image.NEAREST)
    return cell


def describe(entry):
    start, end = entry["frame_range"]
    n = end - start
    if entry["loops"]:
        loop = f"loop: cycle of {n} frames, first/last pose differ {entry['first_last_diff_deg']:.2f} deg"
        count = f"frames {start}-{end} at {entry['fps']} fps, {n / entry['fps']:.2f} s per cycle"
    else:
        loop = f"one-shot: last pose differs from the first by up to {entry['first_last_diff_deg']:.0f} deg"
        count = f"frames {start}-{end} at {entry['fps']} fps ({n + 1} frames, {n / entry['fps']:.2f} s)"
    if entry["reversed"]:
        loop += "; PLAYED IN REVERSE"
    return count, loop


def strip(entry, lines=None):
    rows = []
    for view, scale, background in (("3q", 1, BG_3Q), ("game", GAME_SCALE, BG_GAME)):
        pivot = entry.get("pivot_px", {}).get(view)
        rows.append((view, [frame_cell(p, scale, background, pivot) for p in entry["images"][view]]))
    count, loop = lines or describe(entry)
    head_h = 70
    label_h = 20
    width = GUTTER + max(sum(c.width for c in cells) + PAD * (len(cells) - 1) for _v, cells in rows) + PAD
    height = head_h + sum(max(c.height for c in cells) + label_h + PAD for _v, cells in rows) + PAD
    img = Image.new("RGBA", (width, height), BG + (255,))
    draw = ImageDraw.Draw(img)
    draw.text((PAD, 6), entry["clip"], font=F_HEAD, fill=ACCENT)
    clip_w = draw.textlength(entry["clip"], font=F_HEAD)
    draw.text((PAD + clip_w + 14, 10), entry["library"], font=F_BODY, fill=TEXT)
    draw.text((PAD, 38), f"{count}   |   {loop}", font=F_BODY, fill=MUTED)
    y = head_h
    row_names = {"3q": ["three-quarter", "~300 px"], "game": ["game camera", "30 deg, facing 1", "3x nearest"]}
    for view, cells in rows:
        row_h = max(c.height for c in cells)
        for i, line in enumerate(row_names[view]):
            draw.text((PAD, y + 4 + 18 * i), line, font=F_SMALL, fill=MUTED)
        x = GUTTER
        for frame, cell in zip(entry["frames_shown"], cells):
            img.alpha_composite(cell, (x, y + row_h - cell.height))
            label = f"f{frame}"
            draw.text((x + (cell.width - draw.textlength(label, font=F_SMALL)) / 2, y + row_h + 2), label,
                      font=F_SMALL, fill=MUTED)
            x += cell.width + PAD
        y += row_h + label_h + PAD
    return img


def details():
    """detail_<clip>.png from render_details.py's phases.json: every frame of the range, 16 per row."""
    if not PHASES.exists():
        return
    per_row = 16
    for entry in json.loads(PHASES.read_text(encoding="utf-8"))["clips"]:
        shown = entry["frames_shown"]
        step = shown[1] - shown[0] if len(shown) > 1 else 1
        start, end = entry["frame_range"]
        parts = []
        for i in range(0, len(shown), per_row):
            sub = dict(entry, frames_shown=shown[i:i + per_row],
                       images={v: p[i:i + per_row] for v, p in entry["images"].items()})
            lines = (f"detail: every {'frame' if step == 1 else f'{step}th frame'} from f{shown[0]} to f{shown[-1]} "
                     f"(clip frames {start}-{end} at {entry['fps']} fps)",
                     f"part {i // per_row + 1} of {-(-len(shown) // per_row)}; own camera fit, same scale as the sheets")
            parts.append(strip(sub, lines))
        width = max(p.width for p in parts)
        sheet = Image.new("RGBA", (width, sum(p.height for p in parts) + 4 * (len(parts) - 1)), (18, 18, 20, 255))
        y = 0
        for p in parts:
            sheet.alpha_composite(p, (0, y))
            y += p.height + 4
        out = HERE / f"detail_{entry['group']}_{entry['clip']}.png"
        sheet.convert("RGB").save(out, optimize=True)
        print("wrote", out.name, sheet.size)


def main():
    details()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    STRIPS.mkdir(parents=True, exist_ok=True)
    groups = {}
    for entry in manifest["candidates"]:
        if entry.get("images"):
            groups.setdefault(entry["group"], []).append(entry)
    render = manifest["render"]
    for group in [g for g in ORDER if g in groups]:
        strips = []
        for entry in groups[group]:
            s = strip(entry)
            s.convert("RGB").save(STRIPS / f"{group}_{entry['lib']}_{entry['clip']}.png", optimize=True)
            strips.append(s)
        width = max(s.width for s in strips)
        title_h = 96
        height = title_h + sum(s.height for s in strips) + 4 * (len(strips) - 1)
        sheet = Image.new("RGBA", (width, height), (18, 18, 20, 255))
        draw = ImageDraw.Draw(sheet)
        draw.text((PAD, 8), f"Hoplite {TITLES[group]}: donor auditions", font=F_TITLE, fill=TEXT)
        draw.text((PAD, 50), (f"Plain shared body, no gear. UAL clips retargeted with anim_cookbook.retarget_action; "
                              f"{render['engine']}; {render['fps']} fps. Top row: three-quarter view "
                              f"({render['three_quarter']['px_per_m']:.0f} px/m). Bottom row: game camera, ortho 30 deg "
                              f"from -Y, unit at native facing 1 (right), native {render['game']['px_per_m']:.0f} px/m "
                              f"enlarged 3x nearest-neighbour."), font=F_SMALL, fill=MUTED)
        draw.text((PAD, 70), ("8 evenly spaced frames per clip. All clips on this sheet share one camera and scale. "
                              "The small dark cross behind each frame is the unit's pivot on the ground."),
                  font=F_SMALL, fill=MUTED)
        y = title_h
        for s in strips:
            sheet.alpha_composite(s, (0, y))
            y += s.height + 4
        out = HERE / f"sheet_{group}.png"
        sheet.convert("RGB").save(out, optimize=True)
        print("wrote", out.name, sheet.size)


if __name__ == "__main__":
    main()
