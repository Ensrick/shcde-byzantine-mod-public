"""Varangian gear look check for the sword-and-shield loadout: the old procedural sword and shield beside the
downloaded ones (gear/NOTES.md), on the committed idle (Varangian_Core.blend, opened read only, never saved).

Writes art/varangian/gear/gear_check_sword.json (per idle phase: the sword and the shield against body and
arms and each other, face and helmet to the board; the right fist's enclosure gate on each grip) and the
renders for review/sword_shield_gear_old_new_sheet.png, as gear_compare.py does for the one-handed axe.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/gear_compare_sword.py -Tag gear_compare_sword
  py -3 art/varangian/varangian_core_sheet.py sword_shield_gear_old_new
"""

import json
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_compare as gc  # noqa: E402

core, vi, b1, b2, vc = gc.core, gc.vi, gc.b1, gc.b2, gc.vc

STATE, SHEET = "sword_shield", "sword_shield_gear_old_new"
LINEUP = {"place": [("old", "sword", (0.0, 0.13)), ("new", "sword", (0.28, 0.13)),
                    ("old", "shield", (0.95, 0.46)), ("new", "shield", (1.85, 0.46))],
          "bounds": (-0.20, 2.35, -0.10, 1.12), "detail_ppm": 250.0}


def main():
    t0 = time.time()
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    vc.GEAR["source"] = "procedural"                 # the kits keep the blend's meshes; "new" swaps in below
    kits = {s: core.existing_kit(ctx, s) for s in core.LOADOUTS}
    kit = kits[STATE]
    core.activate(ctx, kit, kits)
    gc.detach(kit["objects"].values())
    weapon, shield = kit["objects"]["sword"], kit["objects"]["shield"]
    sets = {"old": {"sword": weapon.data, "shield": shield.data},
            "new": {"sword": vc.model_mesh("sword"),
                    "shield": vc.model_mesh("round_shield", kit["cfg"]["shield_radius"])}}

    def wear(gear):
        weapon.data, shield.data = sets[gear]["sword"], sets[gear]["shield"]
        bpy.context.view_layer.update()

    poses, _motion = vi.build_idle(ctx, kit)
    mats = [core.prop_matrices(ctx, kit, p) for p in poses]
    arms, masks = vc.hand_masks(ctx)
    sleeves = {s: bpy.data.objects[n] for s, n in b2.SLEEVE.items() if n in bpy.data.objects}
    face = gc.face_points(ctx)
    report = {"state": STATE, "blend": core.BLEND.name, "phases": len(poses), "gear": {}}
    for gear in ("old", "new"):
        wear(gear)
        rows = []
        for pose, pr in zip(poses, mats):
            b1.apply_pose(ctx, pose)
            core.place_props(ctx, kit, pr)
            rows.append(gc.phase_checks(ctx, kit, weapon, shield, arms, masks, sleeves, face, name="sword"))
        b1.apply_pose(ctx, poses[0])
        core.place_props(ctx, kit, mats[0])
        gate = gc.fist_gate(ctx, arms, weapon)
        counts = {k: max((sum(r[k].values()) if isinstance(r[k], dict) else r[k]) for r in rows)
                  for k in rows[0] if not k.endswith("_mm")}
        report["gear"][gear] = {
            "meshes": {"sword": weapon.data.name, "shield": shield.data.name},
            "max_intersecting_triangle_pairs_over_phases": counts,
            "min_face_to_shield_mm": min(r["face_to_shield_mm"] for r in rows),
            "min_helmet_to_shield_mm": min(r["helmet_to_shield_mm"] for r in rows),
            "min_sword_to_body_mm": min((r["sword_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "min_shield_to_body_mm": min((r["shield_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "max_left_arm_forward_mm_under_boss_outside": [max(r["left_arm_most_forward_mm"][k] for r in rows)
                                                           for k in (0, 1)],
            "right_fist_gate_phase_1": gate,
            "per_phase": rows}
        print(f"## {gear} counts", counts, "fist", gate["pass"], gate["failed"], f"({time.time() - t0:.0f} s)", flush=True)
        for line in gate["summary"]:
            print(f"## {gear} fist | {line}")
    for name in ("sword", "round_shield"):
        path = vc.MODEL_FILES[name].with_suffix(".json")
        report[f"prepared_{name}"] = json.loads(path.read_text(encoding="utf-8"))
    out = gc.HERE / "gear_check_sword.json"
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)

    lineup = gc.render_lineup(ctx, {g: {"axe": sets[g]["sword"], "shield": sets[g]["shield"]} for g in sets}, SHEET,
                              {**LINEUP, "place": [(g, "axe" if p == "sword" else p, xz) for g, p, xz in LINEUP["place"]]})
    for row in lineup["custom_rows"]:
        row["labels"] = ["old sword, new sword, old shield, new shield (boss sides)"]
    guard = b1.render_views(ctx, SHEET, [poses[0], poses[0]], gc.LABELS, views=("3q", "g1", "g3"), tag="guard",
                            ppm={"g1": gc.GAME_PPM, "g3": gc.GAME_PPM},
                            hook=lambda i: (wear("old" if i == 0 else "new"), core.place_props(ctx, kit, mats[0])))
    guard["heading"] = "the guard (idle phase 1): old beside new"
    fists = gc.render_fists(ctx, kit, poses[0], mats[0], wear, SHEET)
    new, old = report["gear"]["new"], report["gear"]["old"]
    sw = report["prepared_sword"]
    gate = {g: "passes" if report["gear"][g]["right_fist_gate_phase_1"]["pass"] else
            "fails (" + ", ".join(report["gear"][g]["right_fist_gate_phase_1"]["failed"]) + ")" for g in ("old", "new")}
    crossing = {g: sum(v for k, v in report["gear"][g]["max_intersecting_triangle_pairs_over_phases"].items()
                       if k not in ("sword_right_hand", "shield_left_arm")) for g in ("old", "new")}
    notes = [f"Sword: \"{sw['source']['title']}\" (CGTrader; licence and author unverified), x{sw['scale']:.3f} to "
             f"{sw['overall_length_m']:.2f} m overall.",
             f"Blade 0.84 m from the guard, {sw['blade_width_at_guard_m'] * 100:.1f} cm wide there; guard "
             f"{sw['guard_width_m'] * 100:.0f} cm, grip {sw['grip_length_m'] * 100:.1f} cm, pommel "
             f"{sw['pommel_width_m'] * 100:.1f} cm.",
             f"Its wire grip pressed to a {sw['grip_shell_mm'][0]:.1f}-{sw['grip_shell_mm'][1]:.1f} mm sleeve on a round "
             f"core. Right fist gate: old {gate['old']}, new {gate['new']}.",
             "Its textures were not in the download: flat steel, iron and leather colours.",
             f"24 idle phases: sword and shield against body, arms and each other: old {crossing['old']}, new "
             f"{crossing['new']} crossings.",
             f"Face at least {new['min_face_to_shield_mm']:.0f} mm behind the board (old {old['min_face_to_shield_mm']:.0f})."]
    manifest = {"state": SHEET, "title": "Varangian sword and shield: old beside the downloads",
                "blocks": [lineup, guard, fists], "notes": notes, "per_row": 8}
    path = core.WORK / SHEET / "sheet.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review manifest", path, f"({time.time() - t0:.0f} s)")


main()
