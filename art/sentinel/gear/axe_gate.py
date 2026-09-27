"""Does the right fist close on the author's hand axe (prepare_axe.py: the leather grip made round, 31 mm) in the melee?
art/tools/grip_enclosure.py's gate at every phase of Sentinel_Melee (1-6 the stab, 1 and 10-12 the swing), the grip
centre at the axe's origin (the fist's grip point, Sol's hand axe frame).

The gate is measured on a clean cylinder of the rounded grip's radius over the leather's length. The leather itself is
a wrap of overlapping turns: rounded, its turns lie within 14.6-15.8 mm of the axis, joined by narrow steps that face
along the haft, and where such a step is a palm vertex's nearest face the gate's inside test takes the step's normal
and calls a vertex 4.6 mm outside the grip 4.6 mm inside it (phases 1, 2, 4, 5, 7, 9, 10 and 11). "raw" measures on
the leather's outer faces instead, to show that. With SENTINEL_GEAR=procedural, the same on Sol's axe (a plain 32 mm
haft) for comparison. Read only: the .blend is never saved. Writes art/sentinel/_work/axe_gate_<gear>[_raw].json.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/axe_gate.py -Tag axe_gate [-ScriptArgs raw]
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
import sentinel_gear as sg  # noqa: E402
import anim_cookbook as ac  # noqa: E402
import grip_enclosure as ge  # noqa: E402

PHASES = range(1, 13)
HALF_SPAN = 0.04                     # m either side of the grip centre: the fist's width, as for the bow's gate
RAW = "raw" in sys.argv


def temporary(name, me, axe):
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = True
    obj.matrix_world = axe.matrix_world.copy()
    bpy.context.view_layer.update()
    return obj


def grip_cylinder(axe):
    """The rounded grip (prepare_axe.py's radius, over the leather's length) as a clean 64-sided tube."""
    grip = json.loads(sg.AXE_BLEND.with_suffix(".json").read_text(encoding="utf-8"))["grip"]
    r, (z0, z1) = grip["radius_m"], grip["leather_z_m"]
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / 64), r * math.sin(2 * math.pi * k / 64), z))
              for k in range(64)] for z in (z0, z1)]
    for k in range(64):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % 64], rings[1][(k + 1) % 64], rings[1][k]))
    me = bpy.data.meshes.new("Sentinel_Gate_Axe_Grip")
    bm.to_mesh(me)
    bm.free()
    return temporary("Sentinel_Gate_Axe_Grip", me, axe)


def leather_shell(axe):
    """The grip's leather, outer faces only, as a temporary object on the axe's matrix."""
    me = axe.data
    leather = {i for i, m in enumerate(me.materials) if m.name.startswith("sentinel_axe_leather")}
    bm = bmesh.new()
    bm.from_mesh(me)
    inner = [f for f in bm.faces if f.material_index not in leather
             or Vector((f.calc_center_median().x, f.calc_center_median().y, 0.0)).dot(f.normal) <= 0.0]
    bmesh.ops.delete(bm, geom=inner, context="FACES")
    shell = bpy.data.meshes.new("Sentinel_Gate_Axe_Shell")
    bm.to_mesh(shell)
    bm.free()
    shell["gear_model"] = "basic_medieval_axe"
    return temporary("Sentinel_Gate_Axe_Shell", shell, axe)


def main():
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    arms = bpy.data.objects["Male_Peasant_Arms"]
    axe = bpy.data.objects["Sentinel_Hand_Axe"]
    sg.dress()
    print("## axe", axe.data.name, "parent", axe.parent.name if axe.parent else None, axe.parent_type, axe.parent_bone)
    ac.play(rig, bpy.data.actions["Sentinel_Melee"])
    scene = bpy.context.scene
    rows = {}
    model = sg.GEAR["source"] == "model"          # SENTINEL_GEAR=procedural: Sol's axe (a plain 32 mm haft)
    for f in PHASES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        prop = (leather_shell(axe) if RAW else grip_cylinder(axe)) if model else axe
        rep = ge.check_enclosure(rig, arms, prop, side="r", grip_center_local_m=(0.0, 0.0, 0.0),
                                 shaft_axis_local=(0.0, 0.0, 1.0), grip_half_span_m=HALF_SPAN)
        if model:
            me = prop.data
            bpy.data.objects.remove(prop, do_unlink=True)
            bpy.data.meshes.remove(me)
        rows[f] = {"pass": rep["passes_enclosure_gate"],
                   "failed": [k for k, v in rep["criteria"].items() if not v],
                   "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
                   "palm_overlap_mm": round(rep["palm"]["overlap_m"] * 1000, 2),
                   "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
                   "finger_pad_gap_mm": {d: round(min(e["proximal_pad_gap_m"], e["middle_pad_gap_m"]) * 1000, 2)
                                         for d, e in rep["digits"].items()},
                   "coverage_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
                   "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
                   "grip_radius_mm_flat_vertex": [round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                                                  round(rep["shaft"]["vertex_radius_m"] * 1000, 2)]}
        r = rows[f]
        print(f"## phase {f}: {'PASS' if r['pass'] else 'FAIL ' + ','.join(r['failed'])}; palm gap {r['palm_gap_mm']} "
              f"overlap {r['palm_overlap_mm']}; fingers in {r['finger_overlap_mm']}; pad gaps {r['finger_pad_gap_mm']}; "
              f"wrap {r['coverage_deg']} deg; knuckle row {r['knuckle_row_deg']} deg; grip r {r['grip_radius_mm_flat_vertex']}")
    out = HERE.parent / "_work" / f"axe_gate_{sg.GEAR['source']}{'_raw' if RAW and model else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"action": "Sentinel_Melee", "gear": sg.GEAR["source"], "half_span_m": HALF_SPAN,
                               "measured_on": ("the leather's outer faces" if RAW else "a clean cylinder of the grip")
                               if model else "Sol's axe", "phases": rows}, indent=1), encoding="utf-8")
    print("## stripped", sg.undress())


if __name__ == "__main__":
    main()
