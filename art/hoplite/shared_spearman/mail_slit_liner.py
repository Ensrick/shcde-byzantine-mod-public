"""A small mail underlayer visible through the shared tunic's front slit.

The Hoplite ``mail`` material is reused, but its full skirt would occupy the
same space as the approved two-layer cream tunic. This narrow, skinned panel
fits behind the slit without changing the shared body or the Hoplite source.
Call ``add_mail_slit_liner`` after loading the Hoplite mail material, then call
``validate_mail_slit_liner`` after creating the carry-walk action.
"""

from __future__ import annotations

import bpy
from mathutils.bvhtree import BVHTree


LINER_NAME = "Byzantine_Mail_Front_Slit_Liner"
WALK_ACTION_NAME = "Byzantine_Walk_Carry"
WALK_FRAMES = range(33)

# Rest-pose stations, fitted 15 percent narrower and 20 mm forward from the
# initial material prototype. Its top disappears below the belt and its bottom
# stays above the tunic hem. y is negative toward the camera/front.
_STATIONS = (
    (0.665, -0.178, 0.021),
    (0.744, -0.166, 0.021),
    (0.810, -0.156, 0.022),
    (0.870, -0.145, 0.020),
    (0.920, -0.150, 0.017),
    (0.970, -0.130, 0.013),
    (1.020, -0.130, 0.007),
    (1.080, -0.140, 0.006),
)


def add_mail_slit_liner(rig, material_name="mail"):
    """Create and skin the narrow front mail panel; leave source meshes intact."""
    if LINER_NAME in bpy.data.objects:
        raise ValueError(f"{LINER_NAME} already exists")
    if rig.type != "ARMATURE":
        raise TypeError("The liner requires the shared humanoid armature")
    material = bpy.data.materials.get(material_name)
    if material is None:
        raise ValueError(f"Missing Hoplite material: {material_name}")

    # Three columns preserve a slight body contour while keeping both slit
    # edges hidden under the cream cloth. Do not modify Male_Peasant_Body.
    vertices = [
        (x * 0.85, y - 0.020, z)
        for z, y, half_width in _STATIONS
        for x in (-half_width, 0.0, half_width)
    ]
    faces = [
        (k * 3 + j, k * 3 + j + 1, (k + 1) * 3 + j + 1, (k + 1) * 3 + j)
        for k in range(len(_STATIONS) - 1)
        for j in range(2)
    ]
    mesh = bpy.data.meshes.new(f"{LINER_NAME}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            point = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            uv.data[loop_index].uv = (0.4 + point.x * 10, (point.z - 0.66) * 1.7)

    liner = bpy.data.objects.new(LINER_NAME, mesh)
    bpy.context.scene.collection.objects.link(liner)
    liner.parent = rig
    pelvis = liner.vertex_groups.new(name="pelvis")
    spine = liner.vertex_groups.new(name="spine_01")
    for station_index, (z, _, _) in enumerate(_STATIONS):
        spine_weight = max(0.0, min(1.0, (z - 0.90) / 0.18))
        indices = [station_index * 3 + j for j in range(3)]
        if spine_weight < 1:
            pelvis.add(indices, 1 - spine_weight, "REPLACE")
        if spine_weight > 0:
            spine.add(indices, spine_weight, "REPLACE")
    skin = liner.modifiers.new("Shared humanoid skin", "ARMATURE")
    skin.object = rig
    liner["source_material"] = "../hoplite.blend:mail"
    liner["purpose"] = "Chainmail glimpsed through the two-layer tunic's front slit"
    return liner


def _evaluated_bvh(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        faces = [tuple(polygon.vertices) for polygon in mesh.polygons]
        return BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=1e-6)
    finally:
        evaluated.to_mesh_clear()


def validate_mail_slit_liner(rig, liner, walk_action=WALK_ACTION_NAME, frames=None):
    """Require zero intersections in the standing pose and selected action frames.

    Checks the liner against the original body, cuirass and legs. It restores
    the prior frame, pose and action so the saved scene keeps its standing pose.
    """
    if isinstance(walk_action, str):
        walk_action = bpy.data.actions[walk_action]
    frames = tuple(WALK_FRAMES if frames is None else frames)
    scene = bpy.context.scene
    targets = (
        bpy.data.objects["Male_Peasant_Body"],
        bpy.data.objects["Byzantine_Quilted_Cuirass"],
        bpy.data.objects["Male_Peasant_Legs"],
    )
    original_frame = scene.frame_current
    original_action = rig.animation_data.action if rig.animation_data else None
    original_slot = rig.animation_data.action_slot if rig.animation_data else None
    original_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    checks = 0

    def assert_clear(label):
        nonlocal checks
        panel_bvh = _evaluated_bvh(liner)
        for target in targets:
            count = len(panel_bvh.overlap(_evaluated_bvh(target)))
            if count:
                raise AssertionError(f"{LINER_NAME} intersects {target.name} on {label}: {count} face pairs")
            checks += 1

    try:
        assert_clear("standing pose")
        animation = rig.animation_data_create()
        animation.action = walk_action
        animation.action_slot = walk_action.slots[0]
        for frame in frames:
            scene.frame_set(frame)
            assert_clear(f"{walk_action.name} frame {frame}")
    finally:
        animation = rig.animation_data_create()
        animation.action = original_action
        if original_action is not None:
            animation.action_slot = original_slot
        scene.frame_set(original_frame)
        if original_action is None:
            for bone in rig.pose.bones:
                bone.matrix_basis = original_basis[bone.name]
        bpy.context.view_layer.update()
    return {"poses": 1 + len(frames), "targets": len(targets), "collision_checks": checks}
