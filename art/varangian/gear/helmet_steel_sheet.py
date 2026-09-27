"""Varangian helmet steel: measure helmet_steel_look.py's renders and lay out their sheet (system Python).

Per render, on the steel parts' own pixels (the mask render: the helmet bowl red, the mail green): the visible
pixels, the blown ones (a channel at 250 or more), the brightest channel and its 99th percentile. With a
roughness sweep (sweep.json), the same per roughness. Writes art/varangian/gear/helmet_steel.json and the sheet spec
art/varangian/_work/core/helmet_steel/sheet.json; varangian_core_sheet.py helmet_steel then writes
review/helmet_steel_sheet.png.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work" / "core" / "helmet_steel"
BLOWN = 250
HEAD_PX = 40              # the game-scale head crop, shown at 4x
PARTS = {"bowl": (0, 1), "mail": (1, 0)}      # mask channel that is on, channel that is off


def measure(render):
    a = np.asarray(Image.open(render["path"]).convert("RGBA")).astype(int)
    m = np.asarray(Image.open(render["mask"]).convert("RGB")).astype(int)
    out = {}
    for part, (on, off) in PARTS.items():
        seen = (m[..., on] > 128) & (m[..., off] < 128) & (a[..., 3] >= 128)
        top = a[..., :3].max(axis=2)[seen]
        out[part] = {"visible_px": int(seen.sum()), "blown_px": int((top >= BLOWN).sum()),
                     "max": int(top.max()) if top.size else 0, "p99": int(np.percentile(top, 99)) if top.size else 0}
    return out


def steel_box(render):
    m = np.asarray(Image.open(render["mask"]).convert("RGB")).astype(int)
    ys, xs = np.nonzero((m[..., 0] > 128) | (m[..., 1] > 128))
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def crop(img, box, margin=0, size=None):
    if size:
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        box = (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    return img.crop(tuple(int(round(v)) for v in (box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin)))


def total(rows, part, key):
    return sum(r[part][key] for r in rows) if key != "max" else max(r[part][key] for r in rows)


def summary(measured, looks, engines=("cycles", "workbench"), view="game"):
    out = {}
    for look in looks:
        for engine in engines:
            rows = [m for m in measured if (m["look"], m["engine"], m["view"]) == (look, engine, view)]
            out[f"{look} {engine}"] = {part: {"blown_px": total(rows, part, "blown_px"),
                                              "visible_px": total(rows, part, "visible_px"),
                                              "max": total(rows, part, "max")} for part in PARTS}
    return out


def main():
    rec = json.loads((WORK / "helmet_steel.json").read_text(encoding="utf-8"))
    measured = []
    for r in rec["renders"]:
        measured.append({k: r[k] for k in ("engine", "view", "facing", "look", "px_per_m")} | measure(r))
        img, stem = Image.open(r["path"]).convert("RGBA"), Path(r["path"]).stem
        if r["view"] == "game":
            crop(img, img.getbbox(), 4).save(WORK / f"{stem}_figure.png")
            crop(img, steel_box(r), size=HEAD_PX).save(WORK / f"{stem}_head.png")
        else:
            crop(img, steel_box(r), 24).save(WORK / f"{stem}_head.png")
    sweep = None
    if (WORK / "sweep.json").exists():
        sw = json.loads((WORK / "sweep.json").read_text(encoding="utf-8"))
        sweep_measured = [{k: r[k] for k in ("engine", "view", "facing", "look")} | measure(r) for r in sw["renders"]]
        sweep = {"facings": sw["facings"], "by_roughness": summary(sweep_measured, [f"r{v:.2f}" for v in sw["sweep_roughness"]])}
    facings = rec["facings"]
    labels = [f"f{f} {look}" for f in facings for look in ("before", "after")]
    by = {(r["engine"], r["view"], r["facing"], r["look"]): r for r in rec["renders"]}

    def paths(engine, view, suffix):
        return [str(WORK / f"{Path(by[(engine, view, f, look)]['path']).stem}_{suffix}.png")
                for f in facings for look in ("before", "after")]

    rows = [{"label": ["in-game sprite", "Cycles, sprite lights", "57.37 px/m, 1:1"],
             "paths": paths("cycles", "game", "figure"), "labels": labels, "scale": 1, "bg": "game"},
            {"label": ["in-game sprite", "the head, 4x"], "paths": paths("cycles", "game", "head"),
             "labels": labels, "scale": 4, "bg": "game"},
            {"label": ["review sheets", "Workbench", "the head, 4x"], "paths": paths("workbench", "game", "head"),
             "labels": labels, "scale": 4, "bg": "3q"},
            {"label": ["close-up", "Cycles", "640 px/m"], "paths": paths("cycles", "close", "head"),
             "labels": labels, "scale": 1, "bg": "3q"},
            {"label": ["close-up", "Workbench", "640 px/m"], "paths": paths("workbench", "close", "head"),
             "labels": labels, "scale": 1, "bg": "3q"}]
    game = summary(measured, ("before", "after"))

    def blown(key):
        return ", ".join(f"{part} {v['blown_px']} of {v['visible_px']} px (brightest {v['max']})"
                         for part, v in game[key].items())

    own, steel = rec["own_values"], rec["steel"]
    notes = [f"The helmet bowl, its mail skirt and the mail at the neck as polished steel at render time: metallic "
             f"{steel['metallic']}, roughness {steel['roughness']}, in the node (Cycles: the in-game atlas) and the "
             f"display values (Workbench: the reviews, now with the specular highlight on).",
             "Before (node metallic/roughness; display): " + "; ".join(
                 f"{k} {v['metallic']:.2f}/{v['roughness']:.2f}; {v['display_metallic']:.2f}/{v['display_roughness']:.2f}"
                 for k, v in own.items()) + ". Colours and textures are unchanged; the outfit .blend is not edited.",
             f"Blown highlights (a channel at {BLOWN} or more) at 57.37 px/m, four facings. In-game sprite before: "
             f"{blown('before cycles')}; after: {blown('after cycles')}.",
             f"Review before: {blown('before workbench')}; after: {blown('after workbench')}.",
             f"Idle phase 1 as the in-game atlas poses it ({rec['block']}; the helmet is the same on every loadout)."]
    sheet = {"title": "Varangian: the helmet and mail as polished steel, before and after", "notes": notes,
             "blocks": [{"heading": "helmet close-ups: before and after, game facings 1, 3, 5 and 7",
                         "custom_rows": rows, "labels": labels}]}
    (WORK / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    out = {"steel": steel, "parts": rec["parts"], "own_values": own, "blown_threshold": BLOWN,
           "block": rec["block"], "phase": rec["phase"], "samples": rec["samples"], "game_scale": game,
           "sweep": sweep, "measured": measured}
    (HERE / "helmet_steel.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for n in notes:
        print(n)
    if sweep:
        for k, v in sweep["by_roughness"].items():
            print("sweep", k, v)
    print("wrote", WORK / "sheet.json", "and", HERE / "helmet_steel.json")


if __name__ == "__main__":
    main()
