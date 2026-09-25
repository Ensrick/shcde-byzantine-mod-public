"""Read-only measurements of the approved right hand and spear (headless Blender)."""

import bpy
from mathutils import Vector


def pt(label, value):
    print(label, tuple(round(float(x), 6) for x in value))


rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
arm = bpy.data.objects["Male_Peasant_Arms"]
scene = bpy.context.scene
scene.frame_set(16)
bpy.context.view_layer.update()

print("FRAME", scene.frame_current)
print("ACTION", rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else "none")
for name in ("lowerarm_r", "hand_r", "index_01_r", "index_02_r", "index_03_r",
             "middle_01_r", "middle_02_r", "middle_03_r", "thumb_01_r", "thumb_02_r", "thumb_03_r"):
    bone = rig.pose.bones[name]
    pt(name + ".head", rig.matrix_world @ bone.head)
    pt(name + ".tail", rig.matrix_world @ bone.tail)

hand = rig.pose.bones["hand_r"]
wrist = rig.matrix_world @ hand.head
palm_end = rig.matrix_world @ hand.tail
pt("hand.axis", (palm_end - wrist).normalized())
print("hand.length", round((palm_end - wrist).length, 6))
grip_height = spear["grip_height_from_butt_m"]
shaft_center = spear.matrix_world @ Vector((0, 0, grip_height))
pt("spear.shaft_center_at_grip_height", shaft_center)
pt("spear.shaft_axis", (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized())
pt("spear.center_minus_wrist", shaft_center - wrist)
pt("spear.center_minus_palm_end", shaft_center - palm_end)
print("spear.mesh_bounds", tuple((round(min(v.co[k] for v in spear.data.vertices), 6),
                                   round(max(v.co[k] for v in spear.data.vertices), 6)) for k in range(3)))
near_shaft = [v.co for v in spear.data.vertices if abs(v.co.z - grip_height) < 0.03]
if near_shaft:
    print("spear.local_section_xy", tuple((round(min(v[k] for v in near_shaft), 6),
                                           round(max(v[k] for v in near_shaft), 6)) for k in (0, 1)))

dep = bpy.context.evaluated_depsgraph_get()
ev = arm.evaluated_get(dep)
mesh = ev.to_mesh()
try:
    group_names = {g.index: g.name for g in arm.vertex_groups}
    groups = ("hand_r", "index_01_r", "index_02_r", "index_03_r", "middle_01_r",
              "middle_02_r", "middle_03_r", "ring_01_r", "ring_02_r", "ring_03_r",
              "pinky_01_r", "pinky_02_r", "pinky_03_r", "thumb_01_r", "thumb_02_r", "thumb_03_r")
    for label, wanted in (("hand", {"hand_r"}), ("fingers", set(groups) - {"hand_r"}),
                          ("hand_plus_fingers", set(groups))):
        coords = []
        for vertex in arm.data.vertices:
            weight = sum(g.weight for g in vertex.groups if group_names[g.group] in wanted)
            if weight > 0.65:
                coords.append(ev.matrix_world @ mesh.vertices[vertex.index].co)
        print(label + ".count", len(coords))
        if coords:
            print(label + ".bounds", tuple((round(min(p[k] for p in coords), 6),
                                             round(max(p[k] for p in coords), 6)) for k in range(3)))
            pt(label + ".mean", sum(coords, Vector()) / len(coords))
finally:
    ev.to_mesh_clear()
