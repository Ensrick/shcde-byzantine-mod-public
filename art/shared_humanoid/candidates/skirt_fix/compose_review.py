"""Compose the before/after review sheets (system Python 3 with Pillow, which Blender does not bundle).

  py -3 art/shared_humanoid/candidates/skirt_fix/compose_review.py

Reads review/_panels/{before,after}/panels.json from render_review.py and writes review/*.png. Each
view is a before row and an after row with the same camera; game-camera panels are true size enlarged
3x nearest-neighbour, with a dark cross at the unit's pivot on the ground.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PANELS = HERE / "review" / "_panels"
OUT = HERE / "review"
PAD, GUTTER = 8, 150
BG, BG_3Q, BG_GAME, PIVOT = (18, 18, 20), (62, 64, 69), (128, 112, 80), (60, 50, 34)
TEXT, MUTED, ACCENT, BEFORE, AFTER = (236, 236, 236), (170, 172, 178), (242, 196, 92), (226, 120, 104), (120, 206, 140)
VIEW_NAMES = {"3q": ["three-quarter", "180 px/m"], "3qc": ["three-quarter", "hips close-up", "300 px/m"],
              "g1": ["game camera", "facing 1 (right)", "60 px/m, 3x"], "g3": ["game camera", "facing 3 (front)",
                                                                              "60 px/m, 3x"]}


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY, F_SMALL = font(26, True), font(19, True), font(15), font(13)


def cell(path, view, pivot):
    sprite = Image.open(path).convert("RGBA")
    game = view.startswith("g")
    img = Image.new("RGBA", sprite.size, (BG_GAME if game else BG_3Q) + (255,))
    if pivot:
        d = ImageDraw.Draw(img)
        x, y = round(pivot[0]), round(pivot[1])
        arm = 2 if game else 5
        d.line([(x - arm, y), (x + arm, y)], fill=PIVOT + (255,))
        d.line([(x, y - arm), (x, y + arm)], fill=PIVOT + (255,))
    img.alpha_composite(sprite)
    return img.resize((img.width * 3, img.height * 3), Image.NEAREST) if game else img


def block(state, sel, views, labels, heading):
    """Rows: for each view, before then after. `sel` picks panel indices from the state's frames."""
    rows = []
    for view in views:
        for tag, colour in (("before", BEFORE), ("after", AFTER)):
            spec = json.loads((PANELS / tag / "panels.json").read_text(encoding="utf-8"))["states"][state]
            v = spec["views"][view]
            cells = [cell(v["paths"][i], view, v.get("pivot_px")) for i in sel]
            rows.append((VIEW_NAMES[view], tag, colour, cells))
    width = GUTTER + max(sum(c.width for c in cells) + PAD * (len(cells) - 1) for *_x, cells in rows) + PAD
    height = 34 + sum(max(c.height for c in cells) + PAD for *_x, cells in rows) + 22
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 6), heading, font=F_HEAD, fill=ACCENT)
    y = 34
    for names, tag, colour, cells in rows:
        row_h = max(c.height for c in cells)
        d.text((PAD, y + 4), tag, font=F_HEAD, fill=colour)
        for i, line in enumerate(names):
            d.text((PAD, y + 28 + 16 * i), line, font=F_SMALL, fill=MUTED)
        x = GUTTER
        for c in cells:
            img.alpha_composite(c, (x, y + row_h - c.height))
            x += c.width + PAD
        y += row_h + PAD
        if tag == "after":
            d.line([(PAD, y - PAD // 2), (width - PAD, y - PAD // 2)], fill=(44, 44, 48, 255))
    x = GUTTER
    last = rows[-1][3]                        # the labels sit under the last row
    for label, c in zip(labels, last):
        d.text((x + (c.width - d.textlength(label, font=F_SMALL)) / 2, y + 2), label, font=F_SMALL, fill=MUTED)
        x += c.width + PAD
    return img


def stack(title, notes, blocks, path):
    width = max(b.width for b in blocks) + 2 * PAD
    head = 44 + 20 * len(notes)
    img = Image.new("RGBA", (width, head + sum(b.height + PAD for b in blocks)), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), title, font=F_TITLE, fill=TEXT)
    for i, line in enumerate(notes):
        d.text((PAD, 42 + 20 * i), line, font=F_BODY, fill=MUTED)
    y = head
    for b in blocks:
        img.alpha_composite(b, (PAD, y))
        y += b.height + PAD
    img.convert("RGB").save(path, optimize=True)
    print("wrote", path, img.size)


def frames_of(state):
    return json.loads((PANELS / "before" / "panels.json").read_text(encoding="utf-8"))["states"][state]["frames"]


def main():
    common = ["Left label: before = the uniform-scale base (skirt skinned to pelvis and thighs); after = the skirt "
              "bones solved for each pose (skirt_rig.solve). Same poses, cameras and lights; spear and shield hidden.",
              "Poses: hoplite-actions' B1 frames (art/hoplite/actions/b1/*.json) world-matched onto the base."]
    views = ("3q", "3qc", "g1", "g3")
    n = len(frames_of("death_back_phases"))
    lab = [f"phase {i + 1}" for i in range(n)]
    stack("Backward death (UAL1 Death01, B1 24 phases): before / after",
          common + ["Phases 1-12: knees buckle and crouch (the sheet between the knees); 13-24: landing and lying "
                    "(the skirt under the ground and the flap)."],
          [block("death_back_phases", list(range(0, 12)), views, lab[:12], "phases 1-12: buckle, crouch, topple"),
           block("death_back_phases", list(range(12, 24)), views, lab[12:], "phases 13-24: landing, lying")],
          OUT / "death_back_before_after.png")
    fr = frames_of("sit_loop")
    stack("Sit down and rest (UAL2 LayToIdle, B1 sit phases): before / after", common,
          [block("sit_loop", list(range(len(fr))), views, [f"phase {i + 1}" for i in fr],
                 "phases 1-12 sit down, then the seated loop")], OUT / "sit_before_after.png")
    fr = frames_of("walk_phases")
    stack("Walk (UAL1 Walk_Loop, B1 16 phases): before / after", common,
          [block("walk_phases", list(range(len(fr))), views, [f"phase {i + 1}" for i in fr], "one stride")],
          OUT / "walk_before_after.png")
    gv = ("3q", "g1", "g3")
    blocks = []
    for state, title, step in (("death_forward_phases", "forward death (B1): every other phase of 24", 2),
                               ("idle_phases", "idle (B1): phases", 1), ("melee", "melee (B1): 8 phases", 1),
                               ("dig_phases", "dig (B1): 15 phases", 1),
                               ("celebrate_phases", "celebrate (B1): 8 phases", 1)):
        fr = frames_of(state)
        sel = list(range(0, len(fr), step))
        blocks.append(block(state, sel, gv, [f"phase {fr[i] + 1}" for i in sel], title))
    stack("Other states: before / after", common, blocks, OUT / "other_states_before_after.png")


if __name__ == "__main__":
    main()
