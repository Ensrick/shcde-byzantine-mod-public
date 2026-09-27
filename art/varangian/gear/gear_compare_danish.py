"""Varangian gear look check for the Danish axe loadout: the old procedural axe and back shield beside the
downloaded ones (gear/NOTES.md), on the committed idle (Varangian_Core.blend, opened read only, never saved).

Writes art/varangian/gear/gear_check_danish.json (per idle phase: the axe against body and arms, the shield
on the back against body and arms, the axe against the shield; both fists' enclosure gates on each haft)
and the renders for review/danish_axe_gear_old_new_sheet.png: the props side by side over a 1 m bar, the
guard in the three-quarter and game views, both fists close up, and the shield on the back.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/gear_compare_danish.py -Tag gear_compare_danish
  py -3 art/varangian/varangian_core_sheet.py danish_axe_gear_old_new
"""

import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_compare as gc  # noqa: E402

core, vi, b1, b2, vc = gc.core, gc.vi, gc.b1, gc.b2, gc.vc

STATE, SHEET = "danish_axe", "danish_axe_gear_old_new"
LINEUP = {"place": [("old", "axe", (0.0, 0.02)), ("new", "axe", (0.40, 0.02)), ("downloaded", "axe", (0.80, 0.02)),
                    ("old", "shield", (1.65, 0.46)), ("new", "shield", (2.60, 0.46))],
          "bounds": (-0.20, 3.15, -0.10, 1.45), "detail_ppm": 200.0}
AS_DOWNLOADED = vc.MODEL_FILES["danish_axe"].with_name("danish_axe_as_downloaded.blend")


def phase_checks(ctx, weapon, shield, arms, masks, sleeves):
    """One phase, props placed: intersecting triangle pairs and clearances."""
    skip = (b2.ARMS_MESH, *b2.SLEEVE.values())
    hands = masks["hand_r"] | masks["hand_l"]
    out = {"axe_body": vc.overlaps(ctx, weapon, skip=skip),
           "axe_arms_but_hands": b2.overlap_count(weapon, arms, ~hands)
           + sum(b2.overlap_count(weapon, s) for s in sleeves.values()),
           "axe_hands": b2.overlap_count(weapon, arms, hands),
           "shield_body": vc.overlaps(ctx, shield, skip=skip),
           "shield_arms": b2.overlap_count(shield, arms) + sum(b2.overlap_count(shield, s) for s in sleeves.values()),
           "axe_shield": b2.overlap_count(weapon, shield)}
    near = {o.name: gc.nearest_mm(weapon, o) for o in gc.body_parts(ctx)}
    part = min(near, key=near.get)
    out["axe_to_body_mm"] = [part, near[part]]
    near = {o.name: gc.nearest_mm(shield, o) for o in gc.body_parts(ctx)}
    part = min(near, key=near.get)
    out["shield_to_body_mm"] = [part, near[part]]
    return out


def render_back(ctx, kit, pose, props, wear):
    """The shield on his back in the guard, old and new, from behind."""
    b1.setup_render(ctx, transparent=True)
    cam = b1.gk.ensure_camera("Var_Gear_Back_Camera")
    paths = []
    for i, gear in enumerate(("old", "new")):
        wear(gear)
        b1.apply_pose(ctx, pose)
        core.place_props(ctx, kit, props)
        centre = kit["objects"]["shield"].matrix_world.translation
        b1.gk.aim_camera(cam, centre, Vector((-0.35, -0.90, -0.25)).normalized(), 1.2)
        cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
        path = core.WORK / SHEET / f"back_{i}.png"
        b1.gk.render_png(cam, path, (330, 330))
        paths.append(str(path))
    return {"heading": "the shield on his back (guard, from behind)",
            "custom_rows": [{"label": ["back", "1.2 m across"], "paths": paths, "labels": gc.LABELS, "scale": 1,
                             "bg": "3q"}], "labels": gc.LABELS}


def main():
    t0 = time.time()
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    vc.GEAR["source"] = "procedural"                 # the kits keep the blend's meshes; "new" swaps in below
    kits = {s: core.existing_kit(ctx, s) for s in core.LOADOUTS}
    kit = kits[STATE]
    core.activate(ctx, kit, kits)
    gc.detach(kit["objects"].values())
    weapon, shield = kit["objects"]["axe"], kit["objects"]["shield"]
    sets = {"old": {"axe": weapon.data, "shield": shield.data},
            "new": {"axe": vc.model_mesh("danish_axe"),
                    "shield": vc.model_mesh("round_shield", kit["cfg"]["shield_radius"])}}

    def wear(gear):
        weapon.data, shield.data = sets[gear]["axe"], sets[gear]["shield"]
        bpy.context.view_layer.update()

    poses, _motion = vi.build_idle(ctx, kit)
    mats = [core.prop_matrices(ctx, kit, p) for p in poses]
    arms, masks = vc.hand_masks(ctx)
    sleeves = {s: bpy.data.objects[n] for s, n in b2.SLEEVE.items() if n in bpy.data.objects}
    report = {"state": STATE, "blend": core.BLEND.name, "phases": len(poses), "gear": {}}
    for gear in ("old", "new"):
        wear(gear)
        rows = []
        for pose, pr in zip(poses, mats):
            b1.apply_pose(ctx, pose)
            core.place_props(ctx, kit, pr)
            rows.append(phase_checks(ctx, weapon, shield, arms, masks, sleeves))
        b1.apply_pose(ctx, poses[0])
        core.place_props(ctx, kit, mats[0])
        gates = {side: gc.fist_gate(ctx, arms, weapon, side, (0.0, 0.0, vc.AXE[f"grip_{side}"])) for side in "rl"}
        counts = {k: max((sum(r[k].values()) if isinstance(r[k], dict) else r[k]) for r in rows)
                  for k in rows[0] if not k.endswith("_mm")}
        report["gear"][gear] = {
            "meshes": {"axe": weapon.data.name, "shield": shield.data.name},
            "max_intersecting_triangle_pairs_over_phases": counts,
            "min_axe_to_body_mm": min((r["axe_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "min_shield_to_body_mm": min((r["shield_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "fist_gates_phase_1": gates,
            "per_phase": rows}
        print(f"## {gear} counts", counts, "gates", {s: (g["pass"], g["failed"]) for s, g in gates.items()},
              f"({time.time() - t0:.0f} s)", flush=True)
        for side, g in gates.items():
            for line in g["summary"]:
                print(f"## {gear} {side} fist | {line}")
    for name in ("danish_axe", "round_shield"):
        path = vc.MODEL_FILES[name].with_suffix(".json")
        report[f"prepared_{name}"] = json.loads(path.read_text(encoding="utf-8"))
    out = gc.HERE / "gear_check_danish.json"
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)

    with bpy.data.libraries.load(str(AS_DOWNLOADED), link=False) as (src, dst):
        dst.meshes = list(src.meshes)
    lineup = gc.render_lineup(ctx, {**sets, "downloaded": {"axe": dst.meshes[0]}}, SHEET, LINEUP)
    for row in lineup["custom_rows"]:
        row["labels"] = ["old axe, new axe, the axe as downloaded (same scale), old shield, new shield"]
    guard = b1.render_views(ctx, SHEET, [poses[0], poses[0]], gc.LABELS, views=("3q", "g1", "g3"), tag="guard",
                            ppm={"g1": gc.GAME_PPM, "g3": gc.GAME_PPM},
                            hook=lambda i: (wear("old" if i == 0 else "new"), core.place_props(ctx, kit, mats[0])))
    guard["heading"] = "the guard (idle phase 1): old beside new"
    fists = gc.render_fists(ctx, kit, poses[0], mats[0], wear, SHEET, sides=("r", "l"))
    back = render_back(ctx, kit, poses[0], mats[0], wear)
    new, old = report["gear"]["new"], report["gear"]["old"]
    ax = report["prepared_danish_axe"]
    grips = ax["grips_outer_width_xy_mm_by_offset"]
    gate = {g: ", ".join(f"{s} {'passes' if v['pass'] else 'fails (' + ', '.join(v['failed']) + ')'}"
                         for s, v in report["gear"][g]["fist_gates_phase_1"].items()) for g in ("old", "new")}
    crossing = {g: sum(v for k, v in report["gear"][g]["max_intersecting_triangle_pairs_over_phases"].items()
                       if k != "axe_hands") for g in ("old", "new")}
    haft = ax["haft_width_xy_mm_by_height"]
    notes = [f"Axe: \"{ax['source']['title']}\" by {ax['source']['author']} ({ax['source']['licence']}), x{ax['scale']:.4f} to "
             f"{ax['overall_length_m']:.2f} m; edge {ax['edge_points']['horn_to_beard_m'] * 100:.0f} cm horn to beard (old 30).",
             f"The model's haft is a plank, 26 x 63-81 mm; ours is round: {grips['left +0.000'][0]:.0f} mm at both fists,",
             f"{haft['z=0.70'][0]:.0f} mm at 0.7 m, {haft['z=1.10'][1]:.0f} mm under the head, its straps pressed flat on it.",
             f"Fist gates: old {gate['old']}; new {gate['new']}.",
             f"24 idle phases: axe and shield against body, arms and each other: old {crossing['old']}, new "
             f"{crossing['new']} crossings.",
             f"Shield on the back, rim {2 * (kit['cfg']['shield_radius'] + vc.SHIELD_RIM):.3f} m as the old, at least "
             f"{new['min_shield_to_body_mm'][1]:.0f} mm off the body (old {old['min_shield_to_body_mm'][1]:.0f})."]
    manifest = {"state": SHEET, "title": "Varangian Danish axe and back shield: old beside the downloads",
                "blocks": [lineup, guard, fists, back], "notes": notes, "per_row": 8}
    path = core.WORK / SHEET / "sheet.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review manifest", path, f"({time.time() - t0:.0f} s)")


main()
