"""Vanguard javelin look check: the old procedural javelin beside the author's sulitsa (NOTES.md), on the
committed idle's javelin kit (Vanguard_Actions.blend, opened read only and never saved).

Writes art/vanguard/gear/javelin_check.json and the renders that compose_javelin_compare.py lays out as
art/vanguard/review/javelin_old_new_sheet.png:
  - per idle phase (1-32), old and new: triangle pairs where the javelin in the right hand or the two
    spares in the shield hand cross the body, the arms away from the holding hand, the shield or each
    other; the right fist's enclosure gate (art/tools/grip_enclosure.py) on the javelin at its grip;
  - the javelins alone at 300 px/m and at game scale over a 1 m bar; idle phase A01 in the
    three-quarter view and game facings 1 and 3; the right fist, the shield-hand bundle and the head close.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/javelin_compare.py
  py -3 art/vanguard/gear/compose_javelin_compare.py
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
import sulitsa  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import gear_kit as gk  # noqa: E402

WORK = HERE.parent / "_work" / "javelin_compare"
CHECK = HERE / "javelin_check.json"
SCENE = bpy.context.scene
PHASES = range(1, 33)
SHOW = 1                                     # the idle phase rendered (A01)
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


def idle(frame=SHOW):
    c.ac.play(c.RIG, bpy.data.actions["Vanguard_Idle_Javelin"])
    c.ac.play(c.JAVELIN, bpy.data.actions["Vanguard_Idle_Javelin_Javelin_Path"])
    c.gear("javelin")
    SCENE.frame_set(frame)


def world_tris(obj, mask=None):
    co, tr = gk.world_mesh(obj)
    if mask is not None:
        tr = tr[mask[tr].all(axis=1)]
    return co, tr


def pairs(a, b, mask_b=None):
    ca, ta = world_tris(a)
    cb, tb = world_tris(b, mask_b)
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


def checks(ctx, arms, masks, body, shield):
    jav, spares = c.JAVELIN, [s for s in c.SPARES if not s.hide_render]
    rows = []
    for f in PHASES:
        SCENE.frame_set(f)
        row = {"frame": f, "javelin": {}, "spares": {}}
        for o in body:
            if n := pairs(jav, o):
                row["javelin"][o.name] = n
            for s in spares:
                if n := pairs(s, o):
                    row["spares"][f"{s.name}|{o.name}"] = n
        for key, mask in (("right arm, not the hand", masks["arm_r_not_hand"]), ("left arm", masks["arm_l_not_hand"] | masks["hand_l"])):
            if n := pairs(jav, arms, mask):
                row["javelin"][key] = n
        for key, mask in (("right arm", masks["arm_r_not_hand"] | masks["hand_r"]), ("left arm, not the hand", masks["arm_l_not_hand"])):
            for s in spares:
                if n := pairs(s, arms, mask):
                    row["spares"][f"{s.name}|{key}"] = n
        for s in spares:
            if n := pairs(s, arms, masks["hand_l"]):
                row["spares"][f"{s.name}|left hand (holds them)"] = n
        if n := pairs(jav, shield):
            row["javelin"]["shield"] = n
        for s in spares:
            if n := pairs(s, shield):
                row["spares"][f"{s.name}|shield"] = n
            if n := pairs(s, jav):
                row["spares"][f"{s.name}|javelin"] = n
        if len(spares) == 2 and (n := pairs(*spares)):
            row["spares"]["each other"] = n
        rows.append(row)
    fists = {}
    for f in (1, 9, 17, 25):
        SCENE.frame_set(f)
        rep = ge.check_enclosure(c.RIG, arms, jav, side="r", grip_center_local_m=(0.0, 0.0, 0.0))
        fists[str(f)] = {"pass": rep["passes_enclosure_gate"],
                         "failed": [k for k, v in rep["criteria"].items() if not v],
                         "shaft_radius_mm": round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                         "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
                         "finger_pad_gap_mm": {d: round(min(e["proximal_pad_gap_m"], e["middle_pad_gap_m"]) * 1000, 2)
                                               for d, e in rep["digits"].items() if d != "thumb"},
                         "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
                         "wrap_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
                         "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2)}
    touched = lambda key: sorted({k for r in rows for k in r[key]})  # noqa: E731
    return {"per_phase": rows, "right_fist_gate": fists,
            "javelin_touches": touched("javelin"), "spares_touch": touched("spares"),
            "javelin_phases_touching": sum(1 for r in rows if r["javelin"]),
            "spares_phases_touching": sum(1 for r in rows if r["spares"])}


# --------------------------------------------------------------------------- renders

def camera(name, target, direction, ortho):
    cam = gk.ensure_camera(name)
    gk.aim_camera(cam, target, direction, ortho)
    SCENE.camera = cam
    return cam


def shoot(tag, target, direction, ortho, ppm, height=None):
    size = (2 * round(ortho * ppm / 2), 2 * round((height or ortho) * ppm / 2))
    cam = camera("Javelin_Compare_Cam", target, direction, max(ortho, height or 0))
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / f"{tag}.png"
    gk.render_png(cam, path, size)
    return str(path)


def game(view, tag):
    c.ROOT.rotation_euler.z = math.radians(90 if view == "g1" else 0)
    bpy.context.view_layer.update()
    e = math.radians(30)
    out = shoot(tag, (0, -0.20, 1.12), (0, math.cos(e), -math.sin(e)), 4.1, 57.37, 2.65)
    c.ROOT.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return out


def lineup(tag, meshes, ppm):
    """The javelins alone, lying along x one above the other, over a 1 m bar."""
    shown = [o for o in bpy.data.objects if not o.hide_render]
    for o in shown:
        o.hide_render = True
    temp = []
    for k, me in enumerate(meshes):
        o = bpy.data.objects.new(f"Javelin_Compare_{k}", me)
        SCENE.collection.objects.link(o)
        o.matrix_world = Matrix.Translation((0.0, 0.0, 10.0 - 0.10 * k)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        temp.append(o)
    bar = bpy.data.meshes.new("Javelin_Compare_Bar")
    bar.from_pydata([(-0.5, -0.004, -0.004), (0.5, -0.004, -0.004), (0.5, 0.004, -0.004), (-0.5, 0.004, -0.004),
                     (-0.5, -0.004, 0.004), (0.5, -0.004, 0.004), (0.5, 0.004, 0.004), (-0.5, 0.004, 0.004)], [],
                    [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    bar_obj = bpy.data.objects.new("Javelin_Compare_Bar", bar)
    SCENE.collection.objects.link(bar_obj)
    bar_obj.location = (0.0, 0.0, 10.0 - 0.10 * len(meshes))
    bar_obj.color = (0.9, 0.9, 0.9, 1)
    path = shoot(tag, (0.0, 0.0, 10.0 - 0.05 * len(meshes)), (0, 1, 0), 1.9, ppm, 0.10 * len(meshes) + 0.12)
    for o in temp:
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(bar_obj)
    bpy.data.meshes.remove(bar)
    for o in shown:
        o.hide_render = False
    return path


def closeups(tag):
    idle()
    grip = c.JAVELIN.matrix_world.translation.copy()
    head = c.JAVELIN.matrix_world @ Vector((0.0, 0.0, 0.85))
    spare = [s for s in c.SPARES if not s.hide_render][0]
    bundle = spare.matrix_world.translation.copy()           # the spares share the bundle's frame
    three_q = Vector((2.7, 5.0, -0.85))
    return {"fist": shoot(f"{tag}_fist", grip, three_q, 0.32, 1000),
            "fist_front": shoot(f"{tag}_fist_front", grip, (0.0, 1.0, -0.2), 0.32, 1000),
            "bundle": shoot(f"{tag}_bundle", bundle + Vector((0, 0, 0.25)), three_q, 0.9, 500),
            "head": shoot(f"{tag}_head", head, (1.0, 0.6, -0.4), 0.36, 1000)}


def renders(tag):
    idle()
    out = {"3q": shoot(f"{tag}_3q", (0, -0.20, 1.12), (2.7, 5.0, -0.85), 4.1, 180.0, 2.65),
           "g1": game("g1", f"{tag}_g1"), "g3": game("g3", f"{tag}_g3")}
    out.update(closeups(tag))
    return out


def main():
    setup_render()
    ctx = c.b1.Ctx()
    arms = next(o for o in ctx.skinned if o.name == "Male_Peasant_Arms")
    masks = hand_masks(arms)
    idle()
    props = {c.JAVELIN.name, c.SWORD.name, c.SHIELD.name, *(s.name for s in c.SPARES)}
    body = [o for o in ctx.skinned + list(ctx.props.values())
            if not o.hide_render and o.name not in props and o != arms]
    old_mesh = c.JAVELIN.data
    report = {"old": checks(ctx, arms, masks, body, c.SHIELD)}
    shots = {"old": renders("old")}
    placed = sulitsa.install()
    idle()
    report["new"] = checks(ctx, arms, masks, body, c.SHIELD)
    shots["new"] = renders("new")
    shots["lineup_300"] = lineup("lineup_300", [old_mesh, sulitsa.model(0.0)], 300.0)
    shots["lineup_game"] = lineup("lineup_game", [old_mesh, sulitsa.model(0.0)], 57.37)
    prepared = json.loads((HERE / "_source" / "prepared" / "sulitsa.json").read_text(encoding="utf-8"))
    report["model"] = {k: prepared[k] for k in ("source", "native_length_m", "scale", "length_m", "shaft_diameter_mm",
                                                "head", "at_57_37_px_per_m", "old_procedural")}
    report["props_on_sulitsa"] = placed
    report["body_parts"] = [o.name for o in body]
    if CHECK.exists():
        n = 1
        while CHECK.with_name(f"{CHECK.name}.bak.v{n}").exists():
            n += 1
        CHECK.rename(CHECK.with_name(f"{CHECK.name}.bak.v{n}"))
    CHECK.write_text(json.dumps(report, indent=1), encoding="utf-8")
    (WORK / "shots.json").write_text(json.dumps(shots, indent=1), encoding="utf-8")
    sulitsa.strip()
    for side in ("old", "new"):
        r = report[side]
        print(f"## {side}: javelin touches {r['javelin_touches']} in {r['javelin_phases_touching']} phases; "
              f"spares touch {r['spares_touch']} in {r['spares_phases_touching']} phases")
        for f, g in r["right_fist_gate"].items():
            print(f"##   fist {f}: {g}")
    print("## wrote", CHECK)


main()
