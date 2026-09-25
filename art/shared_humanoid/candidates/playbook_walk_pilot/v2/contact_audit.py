"""Track fixed boot heel/toe mesh vertices with inferred actor translation."""

from pathlib import Path
from statistics import median
import json

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE / "contact_audit.json"
GROUND = bpy.data.objects["Ground"].location.z
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
action = bpy.data.actions["PILOT_Walk_Baked_Review"]
rig.animation_data.action = action
rig.animation_data.action_slot = action.slots[0]
feet = bpy.data.objects["Male_Peasant_Feet"]

markers = {}
marker_pose_frames = {"l":{"heel":0,"toe":8}, "r":{"heel":16,"toe":31}}
for side, sign in (("l", 1), ("r", -1)):
    markers[side] = {}
    for kind, frame in marker_pose_frames[side].items():
        bpy.context.scene.frame_set(frame)
        evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        index = min((v.index for v in mesh.vertices
                     if feet.data.vertices[v.index].co.x * sign > 0.015),
                    key=lambda index: (evaluated.matrix_world @ mesh.vertices[index].co).z)
        evaluated.to_mesh_clear()
        markers[side][kind] = index
        print("MARKER",side,kind,"sample_frame",frame,"index",index,
              "source_local",tuple(feet.data.vertices[index].co))

samples = {}
for f in range(33):
    bpy.context.scene.frame_set(f)
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    samples[f] = {}
    for side in markers:
        samples[f][side] = {}
        for kind, index in markers[side].items():
            samples[f][side][kind] = list(evaluated.matrix_world @ mesh.vertices[index].co)
    evaluated.to_mesh_clear()

def point(frame, side, kind):
    return Vector(samples[frame%32][side][kind])

fit = []
for side, first, last in (("l", 5, 16), ("r", 21, 30)):
    for kind in ("heel", "toe"):
        for f in range(first, last):
            a, b = point(f,side,kind), point(f+1,side,kind)
            if max(a.z,b.z) < GROUND+0.015:
                fit.append(-(b.y-a.y))
virtual_travel_per_frame_y = median(fit)
print("VIRTUAL_ACTOR_TRAVEL_Y",virtual_travel_per_frame_y,"samples",len(fit))

intervals = []
for side in markers:
    for kind in ("heel","toe"):
        for f in range(34):  # f32==f0, f33==f1, with actor travel continuing.
            a,b = point(f,side,kind), point(f+1,side,kind)
            active = max(a.z,b.z) <= GROUND+0.010
            delta = b-a+Vector((0,virtual_travel_per_frame_y,0))
            intervals.append({"side":side,"marker":kind,"from":f,"to":f+1,
                              "contact":active,"z0":a.z,"z1":b.z,
                              "world_slip_xy_m":delta.xy.length,
                              "world_slip_y_m":delta.y})
for item in intervals:
    if item["from"] in (*range(28,34),*range(0,6)):
        print("INTERVAL",item["side"],item["marker"],item["from"],
              "contact",item["contact"],"slip_mm",round(item["world_slip_xy_m"]*1000,1),
              "z",round(item["z0"],4),round(item["z1"],4))
contact = [item for item in intervals if item["contact"]]
report={"markers":markers,"ground_z_m":GROUND,
        "virtual_actor_travel_per_frame_y_m":virtual_travel_per_frame_y,
        "contact_intervals":contact,
        "worst_contact_slip_xy_m":max(x["world_slip_xy_m"] for x in contact),
        "worst_contact_slip":max(contact,key=lambda x:x["world_slip_xy_m"])}
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("WORST",report["worst_contact_slip"])
