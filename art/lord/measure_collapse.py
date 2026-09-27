"""Measure evaluated body, sole and dropped sword contact during Lord defeat."""

import json

import bpy


rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
rig.animation_data.action = bpy.data.actions["Lord_Rough_Defeat"]
bpy.data.objects["Lord_Dropped_Spathion"].hide_viewport = False
bpy.data.objects["Lord_Dropped_Spathion"].hide_render = False
names = ("Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs",
         "Male_Peasant_Feet", "Male_Peasant_Head", "Lord_Dropped_Spathion")
rows = []
for frame in (16, 22, 24, 26, 28):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    row = {"frame": frame}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        zs = sorted((evaluated.matrix_world @ v.co).z for v in mesh.vertices)
        evaluated.to_mesh_clear()
        row[name] = {"min": round(zs[0], 4),
                     "p10": round(zs[len(zs) // 10], 4),
                     "median": round(zs[len(zs) // 2], 4),
                     "max": round(zs[-1], 4)}
    row["head_bone_z"] = round((rig.matrix_world @ rig.pose.bones["Head"].head).z, 4)
    row["shoulder_bone_z"] = round((rig.matrix_world @ rig.pose.bones["spine_03"].head).z, 4)
    rows.append(row)
print("LORD_COLLAPSE_MEASURE", json.dumps(rows, sort_keys=True))
