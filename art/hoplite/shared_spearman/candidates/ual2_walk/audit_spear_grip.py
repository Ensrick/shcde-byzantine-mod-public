"""Classify spear/hand mesh crossings in the approved and V2 carry walks.

Run headlessly with the V2 blend as input. BVH face-pair counts are diagnostics,
not collision depth or a substitute for front/side visual inspection.
"""

from collections import Counter
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()

arms = bpy.data.objects["Male_Peasant_Arms"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
group_names = {group.index: group.name for group in arms.vertex_groups}


def category(polygon):
    weights = Counter()
    for index in polygon.vertices:
        for assignment in arms.data.vertices[index].groups:
            weights[group_names[assignment.group]] += assignment.weight / len(polygon.vertices)
    winner = weights.most_common(1)[0][0]
    if winner == "lowerarm_r":
        return "wrist_forearm"
    if winner == "hand_r":
        return "palm_hand"
    if winner.startswith("thumb_"):
        return "thumb"
    if winner.startswith(("index_", "middle_", "ring_", "pinky_")):
        return "fingers"
    return winner


def frame_counts():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    arm_eval = arms.evaluated_get(depsgraph)
    spear_eval = spear.evaluated_get(depsgraph)
    arm_mesh = arm_eval.to_mesh()
    spear_mesh = spear_eval.to_mesh()
    try:
        arm_bvh = BVHTree.FromPolygons(
            [arm_eval.matrix_world @ vertex.co for vertex in arm_mesh.vertices],
            [tuple(face.vertices) for face in arm_mesh.polygons],
        )
        spear_bvh = BVHTree.FromPolygons(
            [spear_eval.matrix_world @ vertex.co for vertex in spear_mesh.vertices],
            [tuple(face.vertices) for face in spear_mesh.polygons],
        )
        result = Counter()
        for arm_face, spear_face in arm_bvh.overlap(spear_bvh):
            local_z = sum(spear_mesh.vertices[index].co.z
                          for index in spear_mesh.polygons[spear_face].vertices)
            local_z /= len(spear_mesh.polygons[spear_face].vertices)
            if 0.75 <= local_z <= 1.25:  # Grip region, excluding spear tip/butt.
                result[category(arm_mesh.polygons[arm_face])] += 1
        return result
    finally:
        arm_eval.to_mesh_clear()
        spear_eval.to_mesh_clear()


for name in ("Byzantine_Walk_Carry", "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2"):
    action = bpy.data.actions[name]
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    summary = []
    for frame in range(33):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        crossings = frame_counts()
        summary.append((frame, sum(crossings.values()), dict(crossings)))
    rig.animation_data_clear()
    print("GRIP_ACTION", name)
    print("GRIP_COUNT_RANGE", min(item[1] for item in summary),
          max(item[1] for item in summary))
    for frame, count, categories in summary:
        if frame in (0, 8, 16, 24, 32):
            print("GRIP_FRAME", frame, count, categories)
