"""Review sheets for the Vanguard in its javelin-count kits (kits.py), from the renders of render_core.py (walk,
run, idle, deaths) and render_vanguard.py (the throw) run after use_gear.py. Laid out as Sol's
compose_core.py and compose_vanguard.py lay out theirs (game camera facings 1 and 3 at 3x, the three-quarter
view), one block of rows per kit:

  walk, run, idle   review/<state>_sheet.png: every kit
  throw             review/throw_sheet.png: the three javelin kits
  deaths            review/deaths_sheet.png: all twelve (three deaths in four kits) at game facing 1;
                    review/deaths_<kit>_sheet.png: one kit's three deaths in all three views
  helmet            review/helmet_steel_closeup.png, from helmet_check.py's renders

  py -3 art/vanguard/gear/compose_kits.py walk run idle throw deaths helmet
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

VANGUARD = Path(__file__).resolve().parent.parent
WORK, REVIEW = VANGUARD / "_work", VANGUARD / "review"
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
KIT_NAMES = {"javelin3": "3 JAVELINS", "javelin2": "2 JAVELINS", "javelin1": "1 JAVELIN", "sword": "0 JAVELINS, SWORD"}
VIEWS = {"g1": ("GAME CAMERA FACING 1 · 57.37 PX/M · 3×", 3), "g3": ("GAME CAMERA FACING 3 · 57.37 PX/M · 3×", 3),
         "3q": ("THREE-QUARTER", 1)}


def caption(state, frame, labels=None):
    if labels:
        return f"{frame:02d} {labels[frame]}"
    if state == "deaths":
        return f"{frame:02d}"
    if state == "idle":
        return ("A" if frame <= 16 else "B") + f"{(frame - 1) % 16 + 1:02d}"
    return f"{(frame - 1) // 2:02d}" + ("x" if frame % 2 == 0 else "")


def sheet(rows, out):
    """rows: [(title, [(caption, path, scale)])] -> one sheet, the old one kept as .bak.v<n>."""
    loaded = []
    for title, cells in rows:
        imgs = []
        for text, path, scale in cells:
            with Image.open(path) as src:
                im = src.convert("RGB")
            if scale > 1:
                im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
            imgs.append((text, im))
        loaded.append((title, imgs))
    cell_w = max(im.width for _t, imgs in loaded for _c, im in imgs)
    cols = max(len(imgs) for _t, imgs in loaded)
    width = cols * (cell_w + 10) + 44
    height = 20 + sum(max(im.height for _c, im in imgs) + 54 for _t, imgs in loaded)
    page = Image.new("RGB", (width, height), (34, 37, 42))
    d = ImageDraw.Draw(page)
    y = 12
    for title, imgs in loaded:
        d.text((18, y), title, font=FONT, fill=(236, 232, 221))
        y += 27
        row_h = max(im.height for _c, im in imgs)
        for i, (text, im) in enumerate(imgs):
            x = 20 + i * (cell_w + 10) + (cell_w - im.width) // 2
            page.paste(im, (x, y))
            d.text((x, y + row_h + 2), text, font=SMALL, fill=(221, 214, 201))
        y += row_h + 27
    if out.exists():
        n = 1
        while out.with_name(out.name + f".bak.v{n}").exists():
            n += 1
        out.rename(out.with_name(out.name + f".bak.v{n}"))
    page.save(out)
    print(out, page.size)


def rows_for(state, title, spec, views=("g1", "g3", "3q"), labels=None):
    out = []
    for view in views:
        text, scale = VIEWS[view]
        out.append((f"{title} · {text}",
                    [(caption(state, f, labels), spec["views"][view][str(f)], scale) for f in spec["keys"]]))
    return out


def core(state):
    m = json.loads((WORK / state / "review_manifest.json").read_text(encoding="utf-8"))
    if state != "deaths":
        rows = []
        for kit, spec in m["kits"].items():
            rows += rows_for(state, f"{state.upper()} · {KIT_NAMES.get(kit, kit.upper())}", spec)
        sheet(rows, REVIEW / f"{state}_sheet.png")
        return
    kinds = m["kinds"]
    rows = []
    for group, spec in kinds.items():
        kind, _, kit = group.partition("_")
        rows += rows_for(state, f"DEATH {kind.upper()} · {KIT_NAMES.get(kit, kit.upper())}", spec, views=("g1",))
    sheet(rows, REVIEW / "deaths_sheet.png")
    for kit in dict.fromkeys(g.partition("_")[2] for g in kinds):
        rows = []
        for group, spec in kinds.items():
            kind, _, k = group.partition("_")
            if k == kit:
                rows += rows_for(state, f"DEATH {kind.upper()} · {KIT_NAMES.get(kit, kit.upper())}", spec)
        sheet(rows, REVIEW / f"deaths_{kit}_sheet.png")


def helmet():
    """helmet_check.py's renders: the close-ups before and after, and the idle's eight turns at game scale
    (cropped to the head, 6x), before and after."""
    work = WORK / "helmet_check"
    check = json.loads((Path(__file__).resolve().parent / "helmet_check.json").read_text(encoding="utf-8"))
    steel = check["steel"]
    rows = [(f"HELMET · CLOSE UP, 600 PX/M · BEFORE (THE OUTFIT'S MATERIAL) AND STEEL (METALLIC {steel['metallic']}, "
             f"ROUGHNESS {steel['roughness']})",
             [(text, work / f"close_{name}.png", 2) for text, name in
              (("3q before", "3q_before"), ("3q steel", "3q_steel"), ("front before", "front_before"),
               ("front steel", "front_steel"))])]
    crops = work / "crops"
    crops.mkdir(exist_ok=True)
    idle = check["per_pose"]["Vanguard_Idle_Javelin 1"]
    for tag, label in (("before", "BEFORE"), ("steel", "STEEL")):
        cells = []
        for turn in range(8):
            with Image.open(work / f"t{turn}_nohelmet.png") as a, Image.open(work / f"t{turn}_steel.png") as b:
                diff = np.abs(np.asarray(a.convert("RGB"), dtype=int) - np.asarray(b.convert("RGB"), dtype=int)).max(axis=2) > 5
            ys, xs = np.nonzero(diff)
            box = (int(xs.min()) - 6, int(ys.min()) - 6, int(xs.max()) + 7, int(ys.max()) + 7)
            with Image.open(work / f"t{turn}_{tag}.png") as src:
                out = crops / f"t{turn}_{tag}.png"
                src.convert("RGB").crop(box).save(out)
            r = idle[str(turn)]
            bright = r["brightest"] if tag == "steel" else r["before_brightest"]
            cells.append((f"turn {turn}: brightest {bright}", out, 6))
        rows.append((f"HELMET · GAME SCALE 57.37 PX/M, 6× · IDLE A01, EIGHT TURNS · {label}", cells))
    sheet(rows, REVIEW / "helmet_steel_closeup.png")


def throw():
    m = json.loads((WORK / "review_manifest.json").read_text(encoding="utf-8"))
    rows = []
    for group, spec in m.items():
        if not group.startswith("throw"):
            continue
        labels = dict(zip(spec["keys"], spec["labels"]))
        kit = spec.get("kit") or ""
        rows += rows_for("throw", f"THROW · {KIT_NAMES.get(kit, kit.upper())}", spec, labels=labels)
    sheet(rows, REVIEW / "throw_sheet.png")


for arg in sys.argv[1:] or ("walk", "run", "idle", "throw", "deaths"):
    {"throw": throw, "helmet": helmet}.get(arg, lambda: core(arg))()
