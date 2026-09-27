"""Varangian helmet steel: measure helmet_steel_look.py's renders and lay out their sheet (system Python).

Per render, on each part's own pixels (the mask render: the helmet bowl red, the mail green, the lamellar and
shoulder guards blue): the visible pixels, the blown ones (a channel at 250 or more), the largest patch of blown
pixels, the brightest channel and its 99th percentile. With a roughness sweep of the helmet (sweep.json), the same per
roughness. Writes art/varangian/gear/helmet_steel.json and the sheet spec art/varangian/_work/core/helmet_steel/
sheet.json; varangian_core_sheet.py helmet_steel then writes review/helmet_steel_sheet.png.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work" / "core" / "helmet_steel"
BLOWN = 250
HEAD_PX = 40              # the game-scale head crop, shown at 4x
PARTS = {"bowl": 0, "mail": 1, "lamellar": 2}   # the mask channel that is on (the other two are off)


def patches(mask):
    """Sizes of the 8-connected patches of a boolean mask."""
    seen, sizes = np.zeros_like(mask), []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, n = [(y0, x0)], 0
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            n += 1
            for yy in range(max(0, y - 1), min(mask.shape[0], y + 2)):
                for xx in range(max(0, x - 1), min(mask.shape[1], x + 2)):
                    if mask[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        stack.append((yy, xx))
        sizes.append(n)
    return sizes


def measure(render, parts=PARTS):
    a = np.asarray(Image.open(render["path"]).convert("RGBA")).astype(int)
    m = np.asarray(Image.open(render["mask"]).convert("RGB")).astype(int)
    top = a[..., :3].max(axis=2)
    out = {}
    for part, on in parts.items():
        seen = (m[..., on] > 128) & (np.delete(m, on, axis=2) < 128).all(axis=2) & (a[..., 3] >= 128)
        blown = seen & (top >= BLOWN)
        vals = top[seen]
        out[part] = {"visible_px": int(seen.sum()), "blown_px": int(blown.sum()),
                     "largest_patch_px": max(patches(blown), default=0),
                     "max": int(vals.max()) if vals.size else 0,
                     "p99": int(np.percentile(vals, 99)) if vals.size else 0}
    return out


def steel_box(render):
    m = np.asarray(Image.open(render["mask"]).convert("RGB")).astype(int)
    ys, xs = np.nonzero(((m[..., 0] > 128) | (m[..., 1] > 128)) & (m[..., 2] < 128))
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def crop(img, box, margin=0, size=None):
    if size:
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        box = (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
    return img.crop(tuple(int(round(v)) for v in (box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin)))


def summary(measured, looks, parts, engines=("cycles", "workbench"), view="game"):
    out = {}
    for look in looks:
        for engine in engines:
            rows = [m for m in measured if (m["look"], m["engine"], m["view"]) == (look, engine, view)]
            out[f"{look} {engine}"] = {part: {"blown_px": sum(r[part]["blown_px"] for r in rows),
                                              "visible_px": sum(r[part]["visible_px"] for r in rows),
                                              "largest_patch_px": max(r[part]["largest_patch_px"] for r in rows),
                                              "max": max(r[part]["max"] for r in rows)} for part in parts}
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
        steel_parts = {k: PARTS[k] for k in ("bowl", "mail")}
        sweep_measured = [{k: r[k] for k in ("engine", "view", "facing", "look")} | measure(r, steel_parts)
                          for r in sw["renders"]]
        sweep = {"facings": sw["facings"], "by_roughness": summary(
            sweep_measured, [f"r{v:.2f}" for v in sw["sweep_roughness"]], steel_parts)}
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
    game = summary(measured, ("before", "after"), PARTS)

    def blown(key):
        return "; ".join(f"{part} {v['blown_px']} of {v['visible_px']} px, patches up to {v['largest_patch_px']} px"
                         for part, v in game[key].items())

    own, steel = rec["own_values"], rec["steel"]
    tame = ", ".join(sorted({f"metallic {v['metallic']}, roughness {v['roughness']}, colour x{v['tone']}"
                             for v in rec["tame"].values()}))
    notes = [f"Render time only: the helmet bowl, its mail skirt and the mail at the neck as polished steel (metallic "
             f"{steel['metallic']}, roughness {steel['roughness']}); Sol's lamellar and shoulder guards toned down "
             f"({tame}, the colour in Cycles only).",
             "Both the node values (Cycles: the in-game atlas) and the display values (Workbench: the reviews, "
             "specular highlight on) are set.",
             "Before (node metallic/roughness): " + "; ".join(
                 f"{k} {v['metallic']:.2f}/{v['roughness']:.2f}" for k, v in own.items())
             + ". The outfit .blend is never edited.",
             f"Blown pixels (a channel at {BLOWN} or more) at 57.37 px/m, four facings, in-game sprite. "
             f"Before: {blown('before cycles')}.",
             f"After: {blown('after cycles')}.",
             f"Review before: {blown('before workbench')}. After: {blown('after workbench')}.",
             f"Idle phase 1 as the in-game atlas poses it ({rec['block']}; the helmet and coat are the same on every "
             f"loadout)."]
    sheet = {"title": "Varangian: the helmet and mail as polished steel, the lamellar toned down, before and after",
             "notes": notes,
             "blocks": [{"heading": "close-ups: before and after, game facings 1, 3, 5 and 7",
                         "custom_rows": rows, "labels": labels}]}
    (WORK / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    out = {"steel": steel, "tame": rec["tame"], "parts": rec["parts"], "own_values": own, "blown_threshold": BLOWN,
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
