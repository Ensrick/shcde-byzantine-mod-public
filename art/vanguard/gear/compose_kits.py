"""Review sheets for the Vanguard in its javelin-count kits (kits.py), from the renders of render_core.py (walk,
run, idle, deaths) and render_vanguard.py (the throw) run after use_gear.py. Laid out as Sol's
compose_core.py and compose_vanguard.py lay out theirs (game camera facings 1 and 3 at 3x, the three-quarter
view), one block of rows per kit:

  walk, run, idle   review/<state>_sheet.png: every kit
  throw             review/throw_sheet.png: the three javelin kits
  deaths            review/deaths_sheet.png: all twelve (three deaths in four kits) at game facing 1;
                    review/deaths_<kit>_sheet.png: one kit's three deaths in all three views
  helmet            review/helmet_steel_closeup.png, from metal_check.py's renders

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
    """metal_check.py's renders: the helmet close up in Cycles (the atlas's renderer) before and after, and the
    idle's eight facings at game scale (the metal parts cropped, 4x): Cycles before and after, Workbench after
    (the reviews), each captioned with its blown pixels (250 or more) on the helmet and the lamellar."""
    work = WORK / "metal_check"
    check = json.loads((Path(__file__).resolve().parent / "metal_check.json").read_text(encoding="utf-8"))
    rows = [("HELMET · CLOSE UP IN CYCLES (THE ATLAS'S RENDERER), 640 PX/M · SOL'S OWN VALUES, THEN THE METAL STANDARD",
             [(f"{look}", check["close_up"][look], 1) for look in ("before", "after")])]
    crops = work / "crops"
    crops.mkdir(exist_ok=True)
    idle = {(r["facing"], r["engine"], r["look"]): r for r in check["per_render"] if r["pose"] == "idle A01"}
    for engine, look, label in (("cycles", "before", "CYCLES, SOL'S OWN VALUES"), ("cycles", "after", "CYCLES, AFTER"),
                                ("workbench", "after", "WORKBENCH (THE REVIEWS), AFTER")):
        cells = []
        for facing in range(8):
            r = idle[(facing, engine, look)]
            with Image.open(r["mask"]) as m:
                a = np.asarray(m.convert("RGBA"))
            ys, xs = np.nonzero((a[..., 3] > 128) & (a[..., :3].max(axis=2) > 128))
            box = (int(xs.min()) - 4, int(ys.min()) - 4, int(xs.max()) + 5, int(ys.max()) + 5)
            with Image.open(r["path"]) as src:
                im = Image.new("RGBA", src.size, (58, 60, 64, 255))
                im.alpha_composite(src.convert("RGBA"))
                out = crops / f"{engine}_{look}_f{facing}.png"
                im.convert("RGB").crop(box).save(out)
            parts = r["parts"]
            text = (f"f{facing}: helmet {parts.get('helmet', {}).get('blown', 0)}, "
                    f"lamellar {parts.get('lamellar', {}).get('blown', 0)} blown")
            cells.append((text, out, 4))
        rows.append((f"METAL · GAME SCALE 57.37 PX/M, 4× · IDLE A01, EIGHT FACINGS · {label}", cells))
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
