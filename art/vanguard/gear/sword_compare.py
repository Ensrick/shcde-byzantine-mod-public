"""Vanguard sword look check: the old procedural sword beside the author's Magpie (NOTES.md), on the committed
sword thrust (Vanguard_Actions.blend, opened read only and never saved).

Writes art/vanguard/gear/sword_check.json and the renders that compose_sword_compare.py lays out as
art/vanguard/review/sword_old_new_sheet.png:
  - per thrust phase (1-16), old and new: triangle pairs where the sword crosses the body, the arms away
    from the right hand or the melee shield; the right fist's enclosure gate (art/tools/grip_enclosure.py)
    on the grip over the fist's width;
  - the swords alone at 300 px/m and at game scale over a 1 m bar; the guard (phase 1) and the contact
    (phase 12) in the three-quarter view and game facings 1 and 3; the fist and the hilt close up.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/sword_compare.py
  py -3 art/vanguard/gear/compose_sword_compare.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402  (puts art/tools and the Hoplite actions on the path)
import magpie  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import gear_kit as gk  # noqa: E402

WORK = HERE.parent / "_work" / "sword_compare"
CHECK = HERE / "sword_check.json"
SCENE = bpy.context.scene
PHASES = range(1, 17)                        # Vanguard_Sword_Thrust: guard 1, contact 12
SHOWN = {"guard": 1, "contact": 12}
FIST_SPAN = 0.045                            # m either side of the grip's centre that the gate measures
GRIP_REACH = 0.045                           # m of the sword either side of the grip's centre given to the gate:
                                             # the Magpie's grip, short of its guard (+0.0455) and pommel (-0.0625)
DIGITS = ("hand", "thumb", "index", "middle", "ring", "pinky")


def setup_render():
    r = SCENE.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = False
    SCENE.display.render_aa = "8"
    sh = SCENE.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = True, False, False, True
    SCENE.view_settings.view_transform, SCENE.view_settings.look = "Standard", "None"
    SCENE.world.color = (0.25, 0.26, 0.28)
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True


def thrust(frame=1):
    """As render_melee_b3.py: the melee shield on its path, the javelins hidden, the sword shown."""
    melee = bpy.data.objects["Vanguard_Kite_Shield_Melee"]
    c.SHIELD.hide_render, melee.hide_render, c.SWORD.hide_render = True, False, False
    for obj in (c.JAVELIN, *c.SPARES):
        obj.hide_render = True
    c.ac.play(melee, bpy.data.actions["Vanguard_Kite_Shield_Melee_Path"])
    c.ac.play(c.RIG, bpy.data.actions["Vanguard_Sword_Thrust"])
    SCENE.frame_set(frame)
    return melee


def pairs(a, b, mask_b=None):
    ca, ta = gk.world_mesh(a)
    cb, tb = gk.world_mesh(b)
    if mask_b is not None:
        tb = tb[mask_b[tb].all(axis=1)]
    if not len(ta) or not len(tb):
        return 0
    return len(BVHTree.FromPolygons(ca.tolist(), ta.tolist(), all_triangles=True).overlap(
        BVHTree.FromPolygons(cb.tolist(), tb.tolist(), all_triangles=True)))


def hand_masks(arms):
    names = {g.index: g.name for g in arms.vertex_groups}
    heavy = [names.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else ""
             for v in arms.data.vertices]
    out = {}
    for s in "lr":
        side = np.array([h.endswith(f"_{s}") for h in heavy])
        hand = np.array([h.endswith(f"_{s}") and h.split("_")[0] in DIGITS for h in heavy])
        out[f"hand_{s}"], out[f"arm_{s}_not_hand"] = hand, side & ~hand
    return out


def grip_only(sword, reach=GRIP_REACH):
    """A copy of the sword's faces within `reach` of the grip's centre along the blade: what the gate
    measures. The gate reads inside and outside from the nearest face's normal on the whole prop, and the
    Magpie's thin guard and pommel plates (open, their normals mixed) flip it for hand points tens of mm
    from them (at one thrust phase, 44 mm "inside")."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(sword.data)
    away = [f for f in bm.faces if min(v.co.z for v in f.verts) > reach or max(v.co.z for v in f.verts) < -reach]
    bmesh.ops.delete(bm, geom=away, context="FACES")
    me = bpy.data.meshes.new(sword.name + "_Grip_Only")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(me.name, me)
    SCENE.collection.objects.link(obj)
    obj.hide_render = True
    return obj


def radial_fist(arms, radius):
    """The fist on a round grip measured straight: per digit and the palm, over the hand's vertices within
    FIST_SPAN of the grip's centre along it, the least distance from the grip's surface (the vertex's
    distance from the sword's axis less `radius`; negative is inside). The hand's hold is the same in every
    phase (the sword rides the hand), so this is taken once."""
    co, _t = gk.world_mesh(arms)
    inv = np.array(c.SWORD.matrix_world.inverted())
    loc = co @ inv[:3, :3].T + inv[:3, 3]
    names = {g.index: g.name for g in arms.vertex_groups}
    heavy = [names.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else ""
             for v in arms.data.vertices]
    near = np.abs(loc[:, 2]) <= FIST_SPAN
    d = np.hypot(loc[:, 0], loc[:, 1]) - radius
    out = {}
    for part in DIGITS:
        sel = near & np.array([h.endswith("_r") and h.split("_")[0] == part for h in heavy])
        if sel.any():
            out[part] = round(float(d[sel].min()) * 1000, 2)
    return out


def fist_span(frame):
    """Where the fist lies along the grip (m from its centre): the index and pinky knuckles and the two
    digits' tips, projected on the sword's axis."""
    SCENE.frame_set(frame)
    inv = c.SWORD.matrix_world.inverted()
    bones = c.RIG.pose.bones
    pts = {n: (inv @ (c.RIG.matrix_world @ bones[n].head)).z for n in ("index_01_r", "pinky_01_r")}
    pts.update({n + "_tip": (inv @ (c.RIG.matrix_world @ bones[n].tail)).z for n in ("index_03_r", "pinky_03_r")})
    return {k: round(v, 4) for k, v in pts.items()}


def checks(arms, masks, body, shield):
    rows = []
    for f in PHASES:
        SCENE.frame_set(f)
        row = {"frame": f, "sword": {}}
        for o in body:
            if n := pairs(c.SWORD, o):
                row["sword"][o.name] = n
        for key, mask in (("right arm, not the hand", masks["arm_r_not_hand"]),
                          ("left arm", masks["arm_l_not_hand"] | masks["hand_l"])):
            if n := pairs(c.SWORD, arms, mask):
                row["sword"][key] = n
        if n := pairs(c.SWORD, shield):
            row["sword"]["shield"] = n
        if n := pairs(c.SWORD, arms, masks["hand_r"]):
            row["right hand (holds it)"] = n
        rows.append(row)
    fists = {}
    grip = grip_only(c.SWORD)
    for f in (1, 8, 12, 16):
        SCENE.frame_set(f)
        grip.matrix_world = c.SWORD.matrix_world
        bpy.context.view_layer.update()
        rep = ge.check_enclosure(c.RIG, arms, grip, side="r", grip_center_local_m=(0.0, 0.0, 0.0),
                                 grip_half_span_m=FIST_SPAN)
        fists[str(f)] = {"pass": rep["passes_enclosure_gate"],
                         "failed": [k for k, v in rep["criteria"].items() if not v],
                         "shaft_radius_mm": round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                         "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
                         "palm_overlap_mm": round(rep["palm"]["overlap_m"] * 1000, 2),
                         "finger_pad_gap_mm": {d: round(min(e["proximal_pad_gap_m"], e["middle_pad_gap_m"]) * 1000, 2)
                                               for d, e in rep["digits"].items() if d != "thumb"},
                         "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
                         "wrap_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
                         "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
                         "limits_mm": {"overlap": rep["limits"]["max_digit_overlap_m"] * 1000,
                                       "palm_overlap": rep["limits"]["max_palm_overlap_m"] * 1000}}
    grip_mesh = grip.data
    bpy.data.objects.remove(grip)
    bpy.data.meshes.remove(grip_mesh)
    SCENE.frame_set(1)
    round_grip = c.SWORD.data.get("gear_model") == "magpie"
    return {"per_phase": rows, "right_fist_gate": fists, "fist_along_grip_m": fist_span(1),
            "fist_on_round_grip_mm": radial_fist(arms, 0.0155) if round_grip else None,
            "sword_touches": sorted({k for r in rows for k in r["sword"]}),
            "phases_touching": sum(1 for r in rows if r["sword"]),
            "right_hand_pairs_max": max((r.get("right hand (holds it)", 0) for r in rows), default=0)}


# --------------------------------------------------------------------------- renders

def shoot(tag, target, direction, ortho, ppm, height=None):
    size = (2 * round(ortho * ppm / 2), 2 * round((height or ortho) * ppm / 2))
    cam = gk.ensure_camera("Sword_Compare_Cam")
    gk.aim_camera(cam, target, direction, max(ortho, height or 0))
    SCENE.camera = cam
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / f"{tag}.png"
    gk.render_png(cam, path, size)
    return str(path)


def game(view, tag):
    c.ROOT.rotation_euler.z = math.radians(90 if view == "g1" else 0)
    bpy.context.view_layer.update()
    e = math.radians(30)
    out = shoot(tag, (0, -0.20, 1.12), (0, math.cos(e), -math.sin(e)), 3.6, 57.37, 2.65)
    c.ROOT.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return out


def lineup(tag, meshes, ppm):
    """The swords alone, lying along x one above the other, over a 1 m bar."""
    shown = [o for o in bpy.data.objects if not o.hide_render]
    for o in shown:
        o.hide_render = True
    temp = []
    for k, me in enumerate(meshes):
        o = bpy.data.objects.new(f"Sword_Compare_{k}", me)
        SCENE.collection.objects.link(o)
        # along +x, the blade's width (the prop's x) upright, so its flat faces the camera
        o.matrix_world = Matrix.Translation((0.0, 0.0, 10.0 - 0.30 * k)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        temp.append(o)
    bar = bpy.data.meshes.new("Sword_Compare_Bar")
    bar.from_pydata([(-0.5, -0.004, -0.004), (0.5, -0.004, -0.004), (0.5, 0.004, -0.004), (-0.5, 0.004, -0.004),
                     (-0.5, -0.004, 0.004), (0.5, -0.004, 0.004), (0.5, 0.004, 0.004), (-0.5, 0.004, 0.004)], [],
                    [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    bar_obj = bpy.data.objects.new("Sword_Compare_Bar", bar)
    SCENE.collection.objects.link(bar_obj)
    bar_obj.location = (0.25, 0.0, 10.0 - 0.30 * len(meshes) + 0.12)
    path = shoot(tag, (0.25, 0.0, 10.0 - 0.15 * (len(meshes) - 1) - 0.03), (0, 1, 0), 1.3, ppm, 0.30 * len(meshes) + 0.02)
    for o in temp:
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(bar_obj)
    bpy.data.meshes.remove(bar)
    for o in shown:
        o.hide_render = False
    return path


def renders(tag):
    out = {}
    for label, frame in SHOWN.items():
        thrust(frame)
        out[f"{label}_3q"] = shoot(f"{tag}_{label}_3q", (0, -0.20, 1.12), (2.7, 5.0, -0.85), 3.6, 180.0, 2.65)
        out[f"{label}_g1"] = game("g1", f"{tag}_{label}_g1")
        out[f"{label}_g3"] = game("g3", f"{tag}_{label}_g3")
    thrust(SHOWN["guard"])
    grip = c.SWORD.matrix_world.translation.copy()
    hilt = c.SWORD.matrix_world @ Vector((0.0, 0.0, 0.03))
    out["fist"] = shoot(f"{tag}_fist", grip, (2.7, 5.0, -0.85), 0.30, 1000)
    out["fist_front"] = shoot(f"{tag}_fist_front", grip, (0.0, 1.0, -0.2), 0.30, 1000)
    out["hilt"] = shoot(f"{tag}_hilt", hilt, (-1.0, 0.8, -0.3), 0.36, 1000)
    return out


def main():
    setup_render()
    ctx = c.b1.Ctx()
    arms = next(o for o in ctx.skinned if o.name == "Male_Peasant_Arms")
    masks = hand_masks(arms)
    shield = thrust()
    props = {c.JAVELIN.name, c.SWORD.name, c.SHIELD.name, shield.name, *(s.name for s in c.SPARES)}
    body = [o for o in ctx.skinned + list(ctx.props.values())
            if not o.hide_render and o.name not in props and o != arms]
    old_mesh = c.SWORD.data
    report = {"old": checks(arms, masks, body, shield)}
    shots = {"old": renders("old")}
    placed = magpie.install()
    thrust()
    report["new"] = checks(arms, masks, body, shield)
    shots["new"] = renders("new")
    shots["lineup_300"] = lineup("lineup_300", [old_mesh, magpie.model()], 300.0)
    shots["lineup_game"] = lineup("lineup_game", [old_mesh, magpie.model()], 57.37)
    prepared = json.loads((HERE / "_source" / "prepared" / "magpie.json").read_text(encoding="utf-8"))
    report["model"] = {k: prepared[k] for k in ("source", "native", "frame", "at_57_37_px_per_m", "old_procedural")}
    report["model"]["grip"] = {k: prepared["grip"][k] for k in ("round_diameter_mm", "round_from_to_m", "ramp_m",
                                                                  "ring_vertices_removed", "fist_from_to_m",
                                                                  "section_before_mm", "section_after_mm")}
    report["props_on_magpie"] = placed
    report["body_parts"] = [o.name for o in body]
    if CHECK.exists():
        n = 1
        while CHECK.with_name(f"{CHECK.name}.bak.v{n}").exists():
            n += 1
        CHECK.rename(CHECK.with_name(f"{CHECK.name}.bak.v{n}"))
    CHECK.write_text(json.dumps(report, indent=1), encoding="utf-8")
    (WORK / "shots.json").write_text(json.dumps(shots, indent=1), encoding="utf-8")
    magpie.strip()
    for side in ("old", "new"):
        r = report[side]
        print(f"## {side}: sword touches {r['sword_touches']} in {r['phases_touching']} phases; fist along the grip "
              f"{r['fist_along_grip_m']}")
        for f, g in r["right_fist_gate"].items():
            print(f"##   fist {f}: {g}")
    print("## wrote", CHECK)


main()
