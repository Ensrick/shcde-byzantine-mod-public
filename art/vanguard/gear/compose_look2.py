"""Look 2's review sheets (look2_review.ps1's renders). review/look2_sheet.png: the idle's guard at game scale now
beside new from his right, the front and his left; the new look's walk, throw, sword thrust and a death; the throw
from the front, now and new; the javelin count's four kits; which shaft is
which in the 3-javelin kit, now and new (shafts_review.py); the team colour as the game tints it (palettes 1 and 2)
with TeamMaskChecks' counts; close-ups of the lamellar's new edge, the colours, the grip, the belt scabbard and the
helmet's pointed crown beside the author's reference. review/look2_throw_sheet.png (throw_sheet): every phase of the
throw from the front and from his right, now above new, the javelin arrowed at the cock, the draw and the release.

  py -3 art/vanguard/gear/compose_look2.py
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = HERE.parent / "_work" / "look2"
REVIEW = HERE.parent / "review"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
from compose_war_helmet import profile_panel  # noqa: E402
from preview_hoplite_team_colour import PALETTE  # noqa: E402  (the game's palette, read from the installed game)

FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BIG = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
BG, PAPER, INK, SOFT = (34, 37, 42), (118, 122, 128), (236, 232, 221), (205, 200, 190)
STRENGTH = 0.76
TINT_KEYS = (("idle_javelin", "idle_javelin_p01_f3", "idle, front"), ("walk_javelin", "walk_javelin_p04_f3", "walk"),
             ("throw", "throw_p12_f3", "throw, cocked"), ("idle_javelin", "idle_javelin_p01_f7", "idle, back"))
ARROW_PHASES, ARROW = (12, 16, 20), (255, 214, 64)   # the throw sheet's arrows along the javelin
# which shaft is which (shafts_review.py): the ready javelin red, the spares blue
MARK = {"ready": (235, 45, 45), "spare B": (70, 150, 255), "spare C": (70, 150, 255)}
SHAFTS_CAPTION = ("Which shaft is which, 3 javelins, the idle's guard at game scale shown 4x: the ready javelin red, the 2 "
                  "spares blue (only these 3 render). Now the guard holds the ready one across his chest, its head by "
                  "the spares' (it read as a third spare); new carries it at his right side, apart from them")


def on_grey(path, scale=1, crop=True, box=None):
    with Image.open(REPO / path if not Path(path).is_absolute() else path) as src:
        im = src.convert("RGBA")
    return grey_image(im, scale, crop, box)


def union_box(paths, pad=6):
    """One crop box (as on_grey's `box`) holding every frame's figure, so a strip keeps one framing."""
    boxes = []
    for path in paths:
        with Image.open(REPO / path) as im:
            boxes.append(im.getchannel("A").getbbox())
    x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
    x1, y1 = max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad
    return lambda im: (max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1))


def grey_image(im, scale=1, crop=True, box=None):
    if box:
        im = im.crop(box(im))
    elif crop:
        bb = im.getchannel("A").getbbox()
        if bb:
            pad = 6
            im = im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)))
    back = Image.new("RGBA", im.size, PAPER + (255,))
    back.alpha_composite(im)
    im = back.convert("RGB")
    return im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST) if scale > 1 else im


def marked(rep, facing, scale=4):
    """A shafts_review.py frame with the ready javelin's pixels in MARK's red and the spares' in its blue, found from
    the frame's ID render."""
    frame = rep["frames"][facing]
    game = np.array(Image.open(REPO / frame["game"]).convert("RGBA"))
    ids = np.asarray(Image.open(REPO / frame["id"]).convert("RGBA")).astype(int)
    for key, colour in MARK.items():
        hit = (ids[:, :, 3] > 0) & (np.abs(ids[:, :, :3] - np.array(rep["ids"][key])).sum(axis=2) < 40)
        game[hit] = colour + (255,)
    return grey_image(Image.fromarray(game, "RGBA"), scale)


def tinted(frames, group, key, team, scale=4):
    """A finished frame as the game tints it: colour x ((1 - m) + m x team), m = round(mask red x STRENGTH)/255."""
    colour = np.asarray(Image.open(frames / group / f"{key}.png").convert("RGBA"), dtype=np.float64)
    mask = np.asarray(Image.open(frames / group / f"{key}_m.png").convert("RGBA"), dtype=np.float64)
    red = np.rint(mask[:, :, 0:1] * STRENGTH) / 255.0
    out = colour.copy()
    out[:, :, :3] = np.rint(colour[:, :, :3] * ((1.0 - red) + red * np.array(team)))
    im = Image.fromarray(out.astype(np.uint8), "RGBA")
    bb = im.getchannel("A").getbbox()
    im = im.crop((max(0, bb[0] - 4), max(0, bb[1] - 4), min(im.width, bb[2] + 4), min(im.height, bb[3] + 4)))
    back = Image.new("RGBA", im.size, (103, 95, 83, 255))
    back.alpha_composite(im)
    return back.convert("RGB").resize((back.width * scale, back.height * scale), Image.Resampling.NEAREST)


def team_counts():
    text = (WORK / "teammask.txt").read_text(encoding="utf-8", errors="replace")
    counts = {}
    for name in ("now", "new"):
        m = re.search(rf"identity_{name}.*?team colour in (\d+) pixels", text)
        counts[name] = int(m.group(1)) if m else None
    passed = sum(1 for ln in text.splitlines() if ln.startswith("PASS "))
    return counts, passed


def main():
    now = json.loads((WORK / "now.json").read_text(encoding="utf-8"))
    new = json.loads((WORK / "new.json").read_text(encoding="utf-8"))
    helmet = json.loads((HERE / "war_helmet_review.json").read_text(encoding="utf-8"))
    counts, passed = team_counts()
    rows = []
    cells = []
    for view, tag in (("his right", "idle_side"), ("front", "idle_front"), ("his left", "idle_left")):
        cells += [(f"{view}, now", on_grey(now["game"][tag], 4)), (f"{view}, new", on_grey(new["game"][tag], 4))]
    rows.append(("The idle's guard (A01) at game scale, 57.37 px/m, shown 4x: now beside new; new carries the ready "
                 "javelin at his right side, in the throwing hand", cells))
    rows.append(("New, game scale, shown 4x", [(label, on_grey(new["game"][tag], 4)) for tag, label in (
        ("walk_04", "walk, phase 4"), ("throw_12_f3", "throw cocked (12)"), ("throw_20_f3", "throw released (20)"),
        ("thrust_12", "sword thrust (12)"), ("death_back_14", "backward death (14), 3 javelins"))]))
    strip = [f"throw_{p:02d}_f3" for p in (1, 4, 8, 12, 16, 20, 24, 28, 32)]
    for name, rep in (("now", now), ("new", new)):
        # framed on him up to the release; the javelin's later flight runs out of that frame
        box = union_box([rep["game"][t] for t in strip if int(t[6:8]) <= 20])
        rows.append((f"The throw, {name}, from the front at game scale shown 4x: phase 1 is the guard, 12 cocked, 20 the "
                     f"release, 32 back on the guard (every phase, both views: look2_throw_sheet.png)",
                     [(f"phase {int(t[6:8])}", on_grey(rep["game"][t], 4, box=box)) for t in strip]))
    rows.append(("The javelin count, new, game scale, shown 4x: one ready in his throwing hand, the spares in the shield "
                 "hand", [(label, on_grey(new["game"][tag], 4)) for tag, label in (
                     ("idle_front", "3 javelins: 1 ready + 2 spares"), ("kit2_idle", "2 javelins: 1 ready + 1 spare"),
                     ("kit1_idle", "1 javelin: 1 ready, no spare"), ("sword_idle", "0 javelins: the sword out"))]))
    shafts = {name: json.loads((WORK / f"shafts_{name}.json").read_text(encoding="utf-8")) for name in ("now", "new")}
    assert all(len(s["meshes"]["3"]) == 3 for s in shafts.values()), "the 3-javelin kit must render 3 javelins"
    rows.append((SHAFTS_CAPTION, [(f"{view}, {name}", marked(shafts[name], facing, 4))
                                  for facing, view in (("1", "his right"), ("3", "front"), ("5", "his left"))
                                  for name in ("now", "new")]))
    cells = []
    for group, key, label in TINT_KEYS:
        for name, team, tname in (("new", PALETTE[1], "red"), ("new", PALETTE[2], "blue")):
            cells.append((f"{label}, {tname}", tinted(WORK / f"identity_{name}" / "frames", group, key, team)))
    rows.append((f"Team colour as the game tints it (mask strength {STRENGTH}), new: shoulders and skirt with the shield's "
                 f"face. TeamMaskChecks on the test atlases: now {counts['now']} px, new {counts['new']} px "
                 f"({passed} of 2 agree with their manifests)", cells))
    cells = []
    for view in ("front", "side", "back"):
        cells += [(f"{view}, now", on_grey(now["close"][f"waist_{view}"], 1, crop=False)),
                  (f"{view}, new", on_grey(new["close"][f"waist_{view}"], 1, crop=False))]
    rows.append(("The lamellar ends at the belt; the skirt below it in team colour (javelins and shield hidden)", cells))
    cells = [("arm and leg, now", on_grey(now["close"]["arm_and_leg"], 1, crop=False)),
             ("arm and leg, new: sleeves and trousers one brown", on_grey(new["close"]["arm_and_leg"], 1, crop=False)),
             ("legs, now", on_grey(now["close"]["lower_legs"], 1, crop=False)),
             ("legs, new: boots darker", on_grey(new["close"]["lower_legs"], 1, crop=False))]
    rows.append(("The browns: sleeves and trousers one lighter brown, boots darker, the belt between", cells))
    cells = [("grip, now", on_grey(now["close"]["grip_behind_shield"], 1, crop=False)),
             ("grip, new: through the fist, angled", on_grey(new["close"]["grip_behind_shield"], 1, crop=False)),
             ("hip, new: sheathed (javelin kit)", on_grey(new["close"]["hip_sheathed"], 1, crop=False)),
             ("hip, new: empty (sword kit)", on_grey(new["close"]["hip_empty"], 1, crop=False))]
    rows.append(("The spares' grip from his body's side of the shield (all but his arms, the shield and the spares hidden); "
                 "the belt scabbard", cells))
    crown = helmet["renders"]["crown"]
    cells = [(f"{view}, pointed", on_grey(entry["pointed"], 1, crop=False,
                                          box=lambda im: (0, 0, im.width, im.height * 3 // 5)))
             for view, entry in crown.items()]
    cells.append(("front outline beside the reference, same bowl width", profile_panel(helmet["crown_profile"], 220)))
    rows.append(("The helmet's pointed crown (1600 px/m, a level camera) and its outline beside the author's reference", cells))
    pad = 14
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    rows = [(caption, [(t, im, max(im.width, int(probe.textlength(t, font=SMALL)) + 4)) for t, im in cells])
            for caption, cells in rows]
    title = "Vanguard, look 2 for review: the war helmet, the lamellar to the belt, the team-coloured coat, the browns, the grip and the scabbard"
    notes = ("Rendered in Cycles as the game renders (the sprite rig's lights and samples); the reviews' shield and coat in "
             "palette 1. Nothing here changes his atlas until the author's OK.",)
    width = max([sum(w for _t, _im, w in cells) + pad * (len(cells) + 1) for _c, cells in rows]
                + [int(probe.textlength(title, font=BIG)) + 2 * pad]
                + [int(probe.textlength(c, font=FONT)) + 2 * pad for c, _cells in rows])
    top = 50 + 24 * len(notes) + 16
    height = top + sum(max(im.height for _t, im, _w in cells) + 70 for _c, cells in rows)
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), title, font=BIG, fill=INK)
    for k, note in enumerate(notes):
        d.text((pad, 50 + 24 * k), note, font=SMALL, fill=SOFT)
    y = top
    for caption, cells in rows:
        d.text((pad, y), caption, font=FONT, fill=INK)
        y += 30
        x = pad
        row_h = max(im.height for _t, im, _w in cells)
        for text, im, w in cells:
            sheet.paste(im, (x, y + row_h - im.height))
            d.text((x, y + row_h + 4), text, font=SMALL, fill=SOFT)
            x += w + pad
        y += row_h + 40
    out = REVIEW / "look2_sheet.png"
    _aside(out)
    sheet.save(out)
    print(out, sheet.size)
    throw_sheet(now, new)


def _aside(path):
    if path.exists():
        n = 1
        while path.with_name(path.name + f".bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(path.name + f".bak.v{n}"))


def _arrow(d, a, b, fill, width=3, head=12):
    """A line from a to b with a head at b."""
    d.line((a, b), fill=fill, width=width)
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    for s in (1, -1):
        c_, s_ = math.cos(math.radians(26)), math.sin(math.radians(26)) * s
        hx, hy = -(ux * c_ - uy * s_), -(ux * s_ + uy * c_)
        d.line((b, (b[0] + hx * head, b[1] + hy * head)), fill=fill, width=width)


def throw_sheet(now, new):
    """review/look2_throw_sheet.png: the release (phases 18-23, shown 4x, now beside new) and every phase of the throw
    (shown 3x, now above new), from the front and from his right at game scale, with an arrow from the javelin's
    grip to its point (look2_review.py's "javelin" ends; from the release, where it went) and the point's angle
    off his forward (throw_check.py, both looks)."""
    aims = {name: json.loads((HERE / f).read_text(encoding="utf-8"))["point_off_forward_deg"]["rebuilt"]
            for name, f in (("now", "throw_check.json"), ("new", "throw_check_look2.json"))}
    pad = 8
    looks = (("now", now), ("new", new))

    def cells_for(facing, phases, scale, arrows):
        """{look: [(label, image)]} for the throw's `phases` at `facing`, framed alike on him up to the release,
        arrowed along the javelin (grip to point) at `arrows`; from the release the javelin has left the frame, and
        the arrow shows where it went."""
        tags = {p: f"throw_{p:02d}_f{facing}" for p in phases}
        boxes = []
        for _name, rep in looks:
            for p, t in tags.items():
                if p < 20:
                    with Image.open(REPO / rep["game"][t]) as im:
                        boxes.append(im.getchannel("A").getbbox())
        x0, y0 = max(0, min(b[0] for b in boxes) - 6), max(0, min(b[1] for b in boxes) - 6)
        x1, y1 = max(b[2] for b in boxes) + 6, max(b[3] for b in boxes) + 6
        out = {}
        for name, rep in looks:
            out[name] = []
            for p, t in tags.items():
                im = on_grey(rep["game"][t], scale, box=lambda i: (x0, y0, min(i.width, x1), min(i.height, y1)))
                label = f"{p}"
                if p in arrows:
                    ends = rep["javelin"][t]
                    _arrow(ImageDraw.Draw(im), ((ends["grip"][0] - x0) * scale, (ends["grip"][1] - y0) * scale),
                           ((ends["point"][0] - x0) * scale, (ends["point"][1] - y0) * scale), ARROW)
                    label = f"{p}: point {aims[name][str(p)]:.0f} deg off his forward"
                if p == 20:
                    label += " (released)" if p in arrows else ": released"
                out[name].append((label, im))
        return out

    # the release, larger: phases 18-23, now beside new
    release = []
    for facing, view in ((3, "front"), (1, "his right")):
        got = cells_for(facing, range(18, 24), 4, (18, 19, 20))
        release.append((f"{view}: now (left), new (right)", got["now"] + [None] + got["new"]))
    # every phase, now above new
    blocks = []
    for facing, view in ((3, "front"), (1, "his right")):
        got = cells_for(facing, range(1, 33), 3, ARROW_PHASES)
        blocks += [(f"{view}, {name}", got[name]) for name, _rep in looks]
    per_row = 16
    rw = max(im.width for _c, cells in release for cell in cells if cell for im in [cell[1]])
    rh = max(im.height for _c, cells in release for cell in cells if cell for im in [cell[1]])
    cw = max(im.width for _c, cells in blocks for _t, im in cells)
    ch = max(im.height for _c, cells in blocks for _t, im in cells)
    width = max(pad + per_row * (cw + pad), pad + 13 * (rw + pad) + 40)
    top = 110
    height = top + 40 + len(release) * (30 + rh + 44) + 20 + len(blocks) * (30 + 2 * (ch + 44))
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), "Vanguard, look 2: the throw with the javelin aimed, now beside and above new, at game scale "
                      "(57.37 px/m, Cycles as the game renders)", font=BIG, fill=INK)
    d.text((pad, 50), "Arrows from the javelin's grip to its point. Now: Sol's throw holds the point to his left at the "
                      "cock (12) and lets it go pointing backward. New: along his forward from the cock to the release "
                      "(10 deg down, his flight line), the point leading.", font=SMALL, fill=SOFT)
    d.text((pad, 72), "The game spawns its javelin at phase 20; the stock Skirmisher's hand is empty from 20 in every "
                      "facing, so ours leaves the frame there too (in both looks, as the atlas renderer draws it) and "
                      "the new hand opens. Phase 1 and 32 are the guard's first pose (0.0 deg).",
           font=SMALL, fill=SOFT)
    y = top
    d.text((pad, y), "The release, phases 18-23, shown 4x", font=FONT, fill=INK)
    y += 40
    for caption, cells in release:
        d.text((pad, y), caption, font=FONT, fill=INK)
        y += 30
        x = pad
        for cell in cells:
            if cell is None:
                x += 40
                continue
            label, im = cell
            sheet.paste(im, (x, y + rh - im.height))
            d.text((x, y + rh + 4), label, font=SMALL, fill=ARROW if ":" in label else SOFT)
            x += rw + pad
        y += rh + 44
    y += 20
    for caption, cells in blocks:
        d.text((pad, y), f"{caption}, every phase, shown 3x", font=FONT, fill=INK)
        y += 30
        for r in range(2):
            x = pad
            for label, im in cells[r * per_row:(r + 1) * per_row]:
                sheet.paste(im, (x, y + ch - im.height))
                d.text((x, y + ch + 4), label, font=SMALL, fill=ARROW if ":" in label else SOFT)
                x += cw + pad
            y += ch + 44
    out = REVIEW / "look2_throw_sheet.png"
    _aside(out)
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
