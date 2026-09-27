"""Varangian gear look check: the one-handed axe loadout's old procedural axe and shield beside the downloaded
models (gear/NOTES.md), on the committed idle (Varangian_Core.blend, opened read only and never saved).

Writes art/varangian/gear/gear_check.json (per idle phase: gear against body and arms, shield against both
arms, the axe against the shield, face and helmet to the board; the right fist's enclosure gate on each
haft) and the renders for review/one_hand_axe_gear_old_new_sheet.png: the props side by side at detail and
game scale over a 1 m bar, the guard in the three-quarter and game views, and the right fist close up.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/gear_compare.py -Tag gear_compare
  py -3 art/varangian/varangian_core_sheet.py one_hand_axe_gear_old_new
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import varangian_core_common as core  # noqa: E402
import varangian_idle as vi  # noqa: E402

b1, b2, vc = core.b1, core.b2, core.vc
import grip_enclosure as ge  # noqa: E402  (art/tools, on the path through b2_common)

STATE, SHEET = "one_hand_axe", "one_hand_axe_gear_old_new"
LABELS = ["old: procedural", "new: downloaded models"]
GAME_PPM = vc.PPM_GAME
FACE = "CC0_Head_Only"


def detach(objs):
    """Saved prop actions would override the placed props on every update (as varangian_idle's review)."""
    for obj in objs:
        if obj.animation_data:
            obj.animation_data.action = None
            for track in obj.animation_data.nla_tracks:
                track.mute = True


def body_parts(ctx):
    skip = {b2.ARMS_MESH, *b2.SLEEVE.values()}
    return [o for o in vc.visible_body(ctx) if o.name not in skip]


def nearest_mm(obj, target, stride=3):
    """Closest distance (mm) from obj's vertices (every `stride`-th) to target's surface."""
    tree, _co = vc.tree(target)
    pts, _t = b1.ac.world_mesh(obj)
    return round(min(tree.find_nearest(Vector(p))[3] for p in pts[::stride]) * 1000, 1)


def face_points(ctx):
    head = next(o for o in ctx.skinned if o.name == FACE)
    names = {g.index: g.name for g in head.vertex_groups}
    mask = np.array([bool(len(v.groups)) and names.get(max(v.groups, key=lambda e: e.weight).group) == "Head"
                     for v in head.data.vertices])
    return head, mask


BOSS_R = 0.075     # the procedural boss's radius; the model's dome is wider (0.085 m) on a 0.108 m plate


def left_arm_forward(shield, arms, masks, sleeves):
    """How far forward (mm, along the board's face normal from its centre; the board's faces are at about
    +-11 mm) the strapped left arm and sleeve reach, among their points inside the rim: under the boss
    (within BOSS_R of the centre) and outside it."""
    pts = [b1.ac.world_mesh(arms)[0][masks["arm_l"]]] + ([b1.ac.world_mesh(sleeves["l"])[0]] if "l" in sleeves else [])
    inv = shield.matrix_world.inverted()
    local = np.vstack(pts) @ np.array(inv.to_3x3()).T + np.array(inv.translation)
    rim = float(np.linalg.norm(b2.local_verts(shield)[:, [0, 2]], axis=1).max())
    r = np.linalg.norm(local[:, [0, 2]], axis=1)
    under, outside = local[r < BOSS_R], local[(r >= BOSS_R) & (r < rim)]
    return [round(float(p[:, 1].max()) * 1000, 1) if len(p) else None for p in (under, outside)]


def phase_checks(ctx, kit, weapon, shield, arms, masks, sleeves, face, name="axe"):
    """One phase, props placed: intersecting triangle pairs and clearances (`name`: the weapon's, for the keys)."""
    head, fmask = face
    out = {f"{name}_body": vc.overlaps(ctx, weapon, skip=(b2.ARMS_MESH, *b2.SLEEVE.values())),
           f"{name}_arms_but_right_hand": b2.overlap_count(weapon, arms, ~masks["hand_r"])
           + sum(b2.overlap_count(weapon, s) for s in sleeves.values()),
           f"{name}_right_hand": b2.overlap_count(weapon, arms, masks["hand_r"]),
           "shield_body": vc.overlaps(ctx, shield, skip=(b2.ARMS_MESH, *b2.SLEEVE.values())),
           "shield_right_arm": b2.overlap_count(shield, arms, ~masks["arm_l"])
           + (b2.overlap_count(shield, sleeves["r"]) if "r" in sleeves else 0),
           "shield_left_arm": b2.overlap_count(shield, arms, masks["arm_l"])
           + (b2.overlap_count(shield, sleeves["l"]) if "l" in sleeves else 0),
           f"{name}_shield": b2.overlap_count(weapon, shield)}
    out["left_arm_most_forward_mm"] = left_arm_forward(shield, arms, masks, sleeves)
    tree, _co = vc.tree(shield)
    hco, _t = b1.ac.world_mesh(head)
    mco, _t = b1.ac.world_mesh(ctx.props[b1.HELMET])
    out["face_to_shield_mm"] = round(min(tree.find_nearest(Vector(p))[3] for p in hco[fmask][::3]) * 1000, 1)
    out["helmet_to_shield_mm"] = round(min(tree.find_nearest(Vector(p))[3] for p in mco[::5]) * 1000, 1)
    near = {o.name: nearest_mm(weapon, o) for o in body_parts(ctx)}
    part = min(near, key=near.get)
    out[f"{name}_to_body_mm"] = [part, near[part]]
    left = {o.name: nearest_mm(shield, o) for o in body_parts(ctx)}
    part = min(left, key=left.get)
    out["shield_to_body_mm"] = [part, left[part]]
    return out


def fist_gate(ctx, arms, weapon, side="r", centre=(0.0, 0.0, 0.0)):
    rep = ge.check_enclosure(ctx.rig, arms, weapon, side=side, grip_center_local_m=centre)
    return {"pass": rep["passes_enclosure_gate"],
            "failed": [k for k, v in rep["criteria"].items() if not v],
            "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
            "palm_overlap_mm": round(rep["palm"]["overlap_m"] * 1000, 2),
            "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
            "finger_middle_pad_gap_mm": {d: round(e["middle_pad_gap_m"] * 1000, 2) for d, e in rep["digits"].items()},
            "coverage_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
            "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
            "shaft_radius_mm_flat_vertex": [round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                                            round(rep["shaft"]["vertex_radius_m"] * 1000, 2)],
            "summary": ge.summary_lines(rep)}


def render_fists(ctx, kit, pose, props, wear, sheet=None, sides=("r",)):
    """Each fist on the haft in the guard, old and new: from his right side and from the front."""
    b1.setup_render(ctx, transparent=True)
    cam = b1.gk.ensure_camera("Var_Gear_Fist_Camera")
    out_dir = core.WORK / (sheet or SHEET)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for side in sides:
        hand = {"r": "right fist", "l": "left fist"}[side]
        for view, direction, name in (("right", (2.0, 0.0, -0.16), "from his right side"),
                                      ("front", (0.0, 2.0, -0.20), "from the front")):
            paths = []
            for i, gear in enumerate(("old", "new")):
                wear(gear)
                b1.apply_pose(ctx, pose)
                core.place_props(ctx, kit, props)
                b1.gk.aim_camera(cam, vc.socket_world(ctx, side).translation, Vector(direction).normalized(), 0.30)
                cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
                path = out_dir / f"fist_{side}_{view}_{i}.png"
                b1.gk.render_png(cam, path, (330, 330))
                paths.append(str(path))
            rows.append({"label": [hand, name, "30 cm across"], "paths": paths, "labels": LABELS,
                         "scale": 1, "bg": "3q"})
    heading = "the fists on the haft" if len(sides) > 1 else "the right fist on the haft"
    return {"heading": f"{heading} in the guard (phase 1)", "custom_rows": rows, "labels": LABELS}


def render_back(ctx, kit, pose, props, wear):
    """The strapped left arm behind the shield in the guard, old and new, from behind his left shoulder."""
    b1.setup_render(ctx, transparent=True)
    cam = b1.gk.ensure_camera("Var_Gear_Back_Camera")
    out_dir = core.WORK / SHEET
    paths = []
    for i, gear in enumerate(("old", "new")):
        wear(gear)
        b1.apply_pose(ctx, pose)
        core.place_props(ctx, kit, props)
        centre = kit["objects"]["shield"].matrix_world.translation
        b1.gk.aim_camera(cam, centre, Vector((-0.55, -0.80, -0.25)).normalized(), 1.0)
        cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
        path = out_dir / f"back_{i}.png"
        b1.gk.render_png(cam, path, (330, 330))
        paths.append(str(path))
    return {"heading": "the strapped left arm behind the shield (guard, from behind his left shoulder)",
            "custom_rows": [{"label": ["shield back", "1 m across"], "paths": paths, "labels": LABELS, "scale": 1,
                             "bg": "3q"}], "labels": LABELS}


LINEUP = {"place": [("old", "axe", (0.0, 0.11)), ("new", "axe", (0.32, 0.11)),
                    ("old", "shield", (0.98, 0.42)), ("new", "shield", (1.86, 0.42))],
          "bounds": (-0.20, 2.32, -0.10, 0.86), "detail_ppm": 300.0}


def render_lineup(ctx, sets, sheet=None, lineup=None):
    """The props alone, upright, faces to the camera, over a 1 m bar: old axe, new axe, old shield, new shield
    (lineup: their (x, z) and the camera's bounds); in detail and at the game scale."""
    lineup = lineup or LINEUP
    scene = bpy.data.scenes.new("Var_Gear_Lineup")
    r = scene.render
    r.engine, r.film_transparent = "BLENDER_WORKBENCH", True
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    turn = {"axe": Matrix.Rotation(-math.pi / 2, 4, "Z"),      # the blade's face to the camera, the edge right
            "shield": Matrix.Rotation(math.pi, 4, "Z")}         # the boss side to the camera
    for gear, prop, (px, pz) in lineup["place"]:
        obj = bpy.data.objects.new(f"Var_Gear_Lineup_{gear}_{prop}", sets[gear][prop])
        scene.collection.objects.link(obj)
        obj.matrix_world = Matrix.Translation((px, 0.0, pz)) @ turn[prop]
    bar = bpy.data.meshes.new("Var_Gear_Lineup_Bar")
    x0, x1, z0, z1, y0, y1 = -0.10, 0.90, -0.07, -0.058, -0.006, 0.006
    bar.from_pydata([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [],
                    [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    grey = bpy.data.materials.new("Var_Gear_Lineup_Grey")
    grey.diffuse_color = (0.8, 0.8, 0.8, 1.0)
    bar.materials.append(grey)
    scene.collection.objects.link(bpy.data.objects.new("Var_Gear_Lineup_Bar", bar))
    cam = bpy.data.objects.new("Var_Gear_Lineup_Camera", bpy.data.cameras.new("Var_Gear_Lineup_Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    left, right, bottom, top = lineup["bounds"]
    width, height = right - left, top - bottom
    cam.data.ortho_scale = max(width, height)
    cam.location = ((left + right) / 2, -10.0, (bottom + top) / 2)
    cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
    out_dir = core.WORK / (sheet or SHEET)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    detail = lineup["detail_ppm"]
    for tag, ppm, scale, bg, label in (("detail", detail, 1, "3q", ["props alone", f"{detail:.0f} px/m", "bar: 1 m"]),
                                       ("game", GAME_PPM, 3, "game", ["props alone", f"{GAME_PPM:.1f} px/m, 3x",
                                                                      "bar: 1 m"])):
        r.resolution_x, r.resolution_y = int(round(width * ppm)), int(round(height * ppm))
        r.resolution_percentage = 100
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        r.filepath = str(out_dir / f"lineup_{tag}.png")
        bpy.ops.render.render(write_still=True, scene=scene.name)
        rows.append({"label": label, "paths": [r.filepath],
                     "labels": ["old axe, new axe, old shield, new shield (boss sides)"], "scale": scale, "bg": bg})
    return {"heading": "the props: old procedural and new downloaded, same scale", "custom_rows": rows,
            "labels": ["lineup"]}


def main():
    t0 = time.time()
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    vc.GEAR["source"] = "procedural"                 # the kits keep the blend's meshes; "new" swaps in below
    kits = {s: core.existing_kit(ctx, s) for s in core.LOADOUTS}
    kit = kits[STATE]
    core.activate(ctx, kit, kits)
    detach(kit["objects"].values())
    weapon, shield = kit["objects"]["axe"], kit["objects"]["shield"]
    sets = {"old": {"axe": weapon.data, "shield": shield.data},
            "new": {"axe": vc.model_mesh("hand_axe"), "shield": vc.model_mesh("round_shield", kit["cfg"]["shield_radius"])}}

    def wear(gear):
        weapon.data, shield.data = sets[gear]["axe"], sets[gear]["shield"]
        bpy.context.view_layer.update()

    poses, _motion = vi.build_idle(ctx, kit)
    mats = [core.prop_matrices(ctx, kit, p) for p in poses]
    arms, masks = vc.hand_masks(ctx)
    sleeves = {s: bpy.data.objects[n] for s, n in b2.SLEEVE.items() if n in bpy.data.objects}
    face = face_points(ctx)
    report = {"state": STATE, "blend": core.BLEND.name, "phases": len(poses), "gear": {}}
    for gear in ("old", "new"):
        wear(gear)
        rows = []
        for pose, pr in zip(poses, mats):
            b1.apply_pose(ctx, pose)
            core.place_props(ctx, kit, pr)
            rows.append(phase_checks(ctx, kit, weapon, shield, arms, masks, sleeves, face))
        b1.apply_pose(ctx, poses[0])
        core.place_props(ctx, kit, mats[0])
        gate = fist_gate(ctx, arms, weapon)
        counts = {k: max((sum(r[k].values()) if isinstance(r[k], dict) else r[k]) for r in rows)
                  for k in rows[0] if not k.endswith("_mm")}
        report["gear"][gear] = {
            "meshes": {"axe": weapon.data.name, "shield": shield.data.name},
            "max_intersecting_triangle_pairs_over_phases": counts,
            "min_face_to_shield_mm": min(r["face_to_shield_mm"] for r in rows),
            "min_helmet_to_shield_mm": min(r["helmet_to_shield_mm"] for r in rows),
            "min_axe_to_body_mm": min((r["axe_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "min_shield_to_body_mm": min((r["shield_to_body_mm"] for r in rows), key=lambda v: v[1]),
            "max_left_arm_forward_mm_under_boss_outside": [max(r["left_arm_most_forward_mm"][k] for r in rows)
                                                           for k in (0, 1)],
            "shield_mesh_y_range_mm": [round(float(v) * 1000, 1) for v in (b2.local_verts(shield)[:, 1].min(),
                                                                           b2.local_verts(shield)[:, 1].max())],
            "right_fist_gate_phase_1": gate,
            "per_phase": rows}
        print(f"## {gear} counts", counts, "fist", gate["pass"], gate["failed"], f"({time.time() - t0:.0f} s)", flush=True)
        for line in gate["summary"]:
            print(f"## {gear} fist | {line}")
    for name in ("hand_axe", "round_shield"):
        path = vc.MODEL_FILES[name].with_suffix(".json")
        report[f"prepared_{name}"] = {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items()
                                      if k not in ("haft_profile_before_arc_m_edge_mm_across_mm",)}
    out = HERE / "gear_check.json"
    core.backup(out)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)

    lineup = render_lineup(ctx, sets)
    guard = b1.render_views(ctx, SHEET, [poses[0], poses[0]], LABELS, views=("3q", "g1", "g3"), tag="guard",
                            ppm={"g1": GAME_PPM, "g3": GAME_PPM},
                            hook=lambda i: (wear("old" if i == 0 else "new"), core.place_props(ctx, kit, mats[0])))
    guard["heading"] = "the guard (idle phase 1): old beside new"
    fists = render_fists(ctx, kit, poses[0], mats[0], wear)
    back = render_back(ctx, kit, poses[0], mats[0], wear)
    new, old = report["gear"]["new"], report["gear"]["old"]
    ax, sh = report["prepared_hand_axe"], report["prepared_round_shield"]
    edge, eye_y = ax["edge_points"], ax["eye_centre_xyz_m"][1]
    gate = {g: "passes" if report["gear"][g]["right_fist_gate_phase_1"]["pass"] else
            "fails (" + ", ".join(report["gear"][g]["right_fist_gate_phase_1"]["failed"]) + ")" for g in ("old", "new")}
    crossing = {g: sum(v for k, v in report["gear"][g]["max_intersecting_triangle_pairs_over_phases"].items()
                       if k not in ("axe_right_hand", "shield_left_arm")) for g in ("old", "new")}
    if "grip_outer_diameter_over_fist_mm_mean_min_max" in ax:          # a leather grip wrap under the fist
        mean, low, high = ax["grip_outer_diameter_over_fist_mm_mean_min_max"]
        grip = (f"Leather grip pressed to a {ax['grip_sleeve_mm'][0]:.1f}-{ax['grip_sleeve_mm'][1]:.1f} mm sleeve (was "
                f"{ax['grip_wrap_before_mm']:.0f} mm).")
    else:
        before = ax["haft_at_grip_mm_toward_edge_across_before"]
        grip = (f"Haft made round, {ax['haft_through_fist_mm_x_y_after']['z=+0.000']['width_xy_mm'][0]:.0f} mm in the "
                f"fist (model: {before[0]:.0f} x {before[1]:.0f} mm oval).")
    notes = [f"Axe: \"{ax['source']['title']}\" by {ax['source']['author']} ({ax['source']['licence']}), x{ax['scale']:.4f} "
             f"to {ax['overall_length_m']:.2f} m overall; edge {edge['horn_to_beard_m'] * 100:.0f} cm horn to beard (old 19 cm).",
             f"{grip} Right fist gate: old {gate['old']}, new {gate['new']}.",
             f"The head sits {abs(eye_y) * 100:.1f} cm {'in front of' if eye_y > 0 else 'behind'} the fist's line (haft "
             f"curve {ax['curve_upper_haft_vs_fist_axis_deg']:.1f} deg); the edge reaches {ax['edge_reach_y_m'] * 100:.0f} cm "
             f"in front of it (old 17 cm).",
             f"Shield: \"{sh['source']['title']}\" by {sh['source']['author']}, x{sh['scale']:.3f}; rim "
             f"{sh['rim_diameter_m']:.3f} m as the old; back grip bar left out.",
             f"24 idle phases: gear against body and right arm, axe against shield: old {crossing['old']}, new "
             f"{crossing['new']} triangle pairs.",
             "The strapped left sleeve dips into the board's back as before: "
             f"{new['max_left_arm_forward_mm_under_boss_outside'][0]:.0f} mm past its mid-plane under the boss,",
             f"{new['max_left_arm_forward_mm_under_boss_outside'][1]:.0f} mm outside it (the face is at 11 mm). "
             f"Face at least {new['min_face_to_shield_mm']:.0f} mm behind the board (old {old['min_face_to_shield_mm']:.0f} mm)."]
    manifest = {"state": SHEET, "title": "Varangian axe and shield: old beside the downloads",
                "blocks": [lineup, guard, fists, back], "notes": notes, "per_row": 8}
    path = core.WORK / SHEET / "sheet.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review manifest", path, f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
