"""Varangian armour review: measure armour_review.py's renders and lay out their sheet (system Python).

Per game-scale render, on each armour part's own pixels (the mask: helmet red, torso green, boots, splints and
vambraces blue): visible pixels, blown ones (a channel at 250 or more) and the largest patch of them. Writes
art/varangian/gear/armour_review.json and the sheet spec art/varangian/_work/core/armour_review/sheet.json;
varangian_core_sheet.py armour_review then writes review/armour_review_sheet.png.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from helmet_steel_sheet import BLOWN, patches

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work" / "core" / "armour_review"
PARTS = {"helmet": 0, "torso": 1, "boots_splints_vambraces": 2}


def measure(r):
    a = np.asarray(Image.open(r["path"]).convert("RGBA")).astype(int)
    m = np.asarray(Image.open(r["mask"]).convert("RGB")).astype(int)
    top = a[..., :3].max(axis=2)
    out = {}
    for part, on in PARTS.items():
        seen = (m[..., on] > 128) & (np.delete(m, on, axis=2) < 128).all(axis=2) & (a[..., 3] >= 128)
        blown = seen & (top >= BLOWN)
        out[part] = {"visible_px": int(seen.sum()), "blown_px": int(blown.sum()),
                     "largest_patch_px": max(patches(blown), default=0)}
    return out


def crop(r, margin=4):
    img = Image.open(r["path"]).convert("RGBA")
    box = img.getbbox()
    path = WORK / f"{Path(r['path']).stem}_crop.png"
    img.crop((box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin)).save(path)
    return str(path)


def face_crop(r, half=12):
    """The head at game scale: half px around his eyes' pixel place."""
    img = Image.open(r["path"]).convert("RGBA")
    x, y = (int(round(v)) for v in r["face_px"])
    path = WORK / f"{Path(r['path']).stem}_face.png"
    img.crop((x - half, y - half, x + half, y + half)).save(path)
    return str(path)


def main():
    rec = json.loads((WORK / "armour_review.json").read_text(encoding="utf-8"))
    renders = rec["renders"]
    measured = [dict({k: r[k] for k in ("row", "label", "block", "phase", "facing")}, **measure(r))
                for r in renders if r["mask"]]
    total = {part: {"visible_px": sum(m[part]["visible_px"] for m in measured),
                    "blown_px": sum(m[part]["blown_px"] for m in measured),
                    "largest_patch_px": max(m[part]["largest_patch_px"] for m in measured)} for part in PARTS}
    rows = []
    for loadout in ("danish_axe", "sword_shield", "one_hand_axe"):
        rs = [r for r in renders if r["row"] == loadout]
        rows.append({"label": [loadout.replace("_", " "), "idle guard", "57.37 px/m, 3x"],
                     "paths": [crop(r) for r in rs], "labels": [r["label"] for r in rs], "scale": 3, "bg": "game"})
    motion = [r for r in renders if r["row"] == "motion"]
    rows.append({"label": ["in motion", "57.37 px/m, 3x"], "paths": [crop(r) for r in motion],
                 "labels": [r["label"] for r in motion], "scale": 3, "bg": "game"})
    close = [r for r in renders if r["row"] == "close"]
    rows.append({"label": ["close-up", "sword and shield", f"{close[0]['px_per_m']:.0f} px/m"],
                 "paths": [crop(r, 8) for r in close], "labels": [r["label"] for r in close], "scale": 1, "bg": "3q"})
    face = [r for r in renders if r["row"] == "face_close"]
    rows.append({"label": ["his face", "under the helmet", f"{face[0]['px_per_m']:.0f} px/m"],
                 "paths": [crop(r, 8) for r in face], "labels": [r["label"] for r in face], "scale": 1, "bg": "3q"})
    game_faces = []
    for loadout in ("danish_axe", "sword_shield", "one_hand_axe"):
        game_faces += [r for r in renders if r["row"] == loadout and r["label"] == "front"]
        game_faces += [r for r in renders if r["row"] == "face_game" and r["label"].startswith(loadout)]
    rows.append({"label": ["his face", "57.37 px/m, 6x"], "paths": [face_crop(r) for r in game_faces],
                 "labels": [f"{r['block'].replace('_idle', '').replace('_', ' ')} "
                            f"{'front' if r['label'] == 'front' else 'three-quarter'}" for r in game_faces],
                 "scale": 6, "bg": "game"})
    hands = [r for r in renders if r["row"] == "hand_close"]
    rows.append({"label": ["his weapon hand", "and wrist", f"{hands[0]['px_per_m']:.0f} px/m"],
                 "paths": [r["path"] for r in hands], "labels": [r["label"] for r in hands], "scale": 1, "bg": "game"})
    danish = []
    for which in ("now", "new"):
        guard = [r for r in renders if r["row"] == "danish_guard" and r["label"].startswith(which)]
        danish.append({"label": ["Danish axe", f"guard, {which}", "57.37 px/m, 3x"], "paths": [crop(r) for r in guard],
                       "labels": [r["label"] for r in guard], "scale": 3, "bg": "game"})
    fists = [r for r in renders if r["row"] == "danish_hands"]
    danish.append({"label": ["both fists", "from his right side", f"{fists[0]['px_per_m']:.0f} px/m"],
                   "paths": [r["path"] for r in fists], "labels": [f"{r['label']}" for r in fists], "scale": 1,
                   "bg": "game"})
    for which in ("now", "new"):
        keys = [r for r in renders if r["row"] == "danish_keys" and r["label"].startswith(which)]
        danish.append({"label": ["chop and cut", f"key frames, {which}", "57.37 px/m, 3x"],
                       "paths": [crop(r) for r in keys], "labels": [r["label"].split(", ", 1)[1] for r in keys],
                       "scale": 3, "bg": "game"})
    src = rec["armour"]["source"]
    gloves = rec["armour"]["pieces"]["BG"]["gloves_left_out"]
    helmet = rec["helmet"]
    fit, hsrc = helmet["fit"], helmet["source"]
    grips = rec["danish_grips"]["grips_by_key_m"]
    notes = [f"nordwar's \"{src['title']}\" ({src['licence']}, {src['url']}), without its helmet, fitted to the "
             f"Varangian's rig on all three loadouts.",
             f"{hsrc['author']}'s \"{hsrc['title']}\" ({hsrc['licence']}, {hsrc['url']}), seated on his head.",
             "Rendered as the in-game atlas renders them (Cycles, the sprite rig's lights and camera).",
             "Each armour piece follows his bones: its joints were matched to his, then it was skinned from his body.",
             "He wears it over his body: his own head, face, eyes and neck are inside the helmet and collar, and his "
             "body is hidden only where the armour covers it whole (torso, arms, legs), since it would come through "
             "there.",
             "Where the armour leaves a gap (his face, his neck and throat, his wrists) the camera sees him. His hands "
             f"stay, in the gloves' leather ({gloves['pieces']} glove pieces left out), so the grip on every haft is "
             "unchanged.",
             f"The helmet is seated on his head: turned as his head is, its spectacle guard's eye holes on his eyes, "
             f"set {fit['guard_forward_m'] * 100:.1f} cm in front of his eye centres; {fit['head_points_through']} "
             "points of his head come through the bowl, bands or guard. Its mail aventail hangs from the brow band "
             "over his mouth, chin and neck, as the model has it; the face rows show him with it and without it. His "
             "model has no hair or beard: a bald head with brows, all kept.",
             "Metal: the helmet (bowl, bands, gilt guard, mail) metallic 0.9, roughness 0.3, its colours toned until "
             "only single pixels blow out; the armour's own metallic maps for the lamellar, splints and boots' "
             "fittings, metallic 0.6, roughness 0.45.",
             "Blown pixels (a channel at 250 or more) at 57.37 px/m, all armour frames at game scale here: " + "; ".join(
                 f"{p.replace('_', ' ')} {v['blown_px']} of {v['visible_px']} px (patches up to "
                 f"{v['largest_patch_px']} px)" for p, v in total.items()) + ".",
             f"Danish axe, new grips (m above the butt, left and right fist): the guard {grips['G'][0]:.2f} and "
             f"{grips['G'][1]:.2f}, held like a polearm, the upper fist close under the head; the chop and the cut "
             f"{grips['C'][0]:.2f} and {grips['C'][1]:.2f} (now {0.045:.3f} and {0.275:.3f}: the left fist at the "
             "butt). The hands slide along the haft between the guard and the blows. The haft is made round, 31 mm "
             "across, up to 0.97 m, under the upper fist.",
             "The 'now' pictures show him as he looks in the current atlas, for comparison."]
    sheet = {"title": "Varangian: nordwar's lamellar armour and mayconcorreia67's helmet, and the Danish axe's grips "
                      "(review before any re-render)",
             "notes": notes,
             "blocks": [{"heading": "the armour and helmet on all three loadouts", "custom_rows": rows,
                         "labels": max((r["labels"] for r in rows), key=len)},
                        {"heading": "the Danish axe's grips: now and new", "custom_rows": danish,
                         "labels": max((r["labels"] for r in danish), key=len)}]}
    (WORK / "sheet.json").write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    out = {"blown_threshold": BLOWN, "total": total, "measured": measured}
    (HERE / "armour_review.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for n in notes:
        print(n)
    print("wrote", WORK / "sheet.json", "and", HERE / "armour_review.json")


if __name__ == "__main__":
    main()
