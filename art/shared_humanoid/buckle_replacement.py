"""Replace the CC0 Peasant tunic's diamond with a plain metal belt buckle.

The original buckle is a separate, skinned island in Male_Peasant_Body.  Its
source-specific topology is checked before editing so a changed source asset
cannot silently remove some other part of the outfit.
"""

from math import cos, pi, sin

import bmesh
import bpy


SOURCE_BODY_VERTS = 3006
SOURCE_BODY_FACES = 3856
DIAMOND_FIRST_VERTEX = 2874
DIAMOND_FACES = 112
BUCKLE_NAME = "Shared_Humanoid_Rectangular_Buckle"


def _rounded_rectangle(half_width, half_height, radius, steps=4):
    """Return a counterclockwise outline in the local x/z plane."""
    corners = (
        (half_width - radius, half_height - radius, 0.0),
        (-half_width + radius, half_height - radius, pi / 2),
        (-half_width + radius, -half_height + radius, pi),
        (half_width - radius, -half_height + radius, 3 * pi / 2),
    )
    return [
        (cx + radius * cos(start + (pi / 2) * step / steps),
         cz + radius * sin(start + (pi / 2) * step / steps))
        for cx, cz, start in corners
        for step in range(steps + 1)
    ]


def _append_box(vertices, faces, xmin, xmax, ymin, ymax, zmin, zmax):
    start = len(vertices)
    vertices.extend(
        (x, y, z)
        for z in (zmin, zmax)
        for y in (ymin, ymax)
        for x in (xmin, xmax)
    )
    faces.extend(
        tuple(start + i for i in local)
        for local in (
            (0, 2, 3, 1),  # bottom
            (4, 5, 7, 6),  # top
            (0, 1, 5, 4),  # front
            (2, 6, 7, 3),  # back
            (0, 4, 6, 2),  # left
            (1, 3, 7, 5),  # right
        )
    )


def _new_buckle_mesh():
    """Make a shallow rounded metal frame and an ordinary buckle tongue."""
    cx, cz = 0.0, 1.075
    front_y, rear_y = -0.131, -0.115
    outer = _rounded_rectangle(0.052, 0.028, 0.007)
    inner = _rounded_rectangle(0.039, 0.016, 0.004)
    count = len(outer)
    vertices = []
    for outline, y in (
        (outer, front_y), (inner, front_y),
        (outer, rear_y), (inner, rear_y),
    ):
        vertices.extend((cx + x, y, cz + z) for x, z in outline)
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces.extend(
            (
                (i, j, count + j, count + i),
                (2 * count + j, 2 * count + i, 3 * count + i, 3 * count + j),
                (i, 2 * count + i, 2 * count + j, j),
                (count + j, 3 * count + j, 3 * count + i, count + i),
            )
        )
    # A pin fixed on the left and resting over the leather in the opening.
    _append_box(
        vertices, faces,
        xmin=-0.044, xmax=0.021,
        ymin=-0.136, ymax=-0.127,
        zmin=cz - 0.0035, zmax=cz + 0.0035,
    )
    mesh = bpy.data.meshes.new(BUCKLE_NAME + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    assert mesh.validate(verbose=False) is False
    return mesh


def replace_diamond_buckle(body, rig):
    """Remove the source diamond and add a rectangular skinned buckle.

    Call after importing Male_Peasant.gltf and before scale/animation render.
    The original atlas and all other outfit geometry are left untouched.
    """
    assert body.name == "Male_Peasant_Body" and body.type == "MESH"
    assert body.parent == rig and rig.type == "ARMATURE"
    assert BUCKLE_NAME not in bpy.data.objects
    source = body.data
    assert len(source.vertices) == SOURCE_BODY_VERTS
    assert len(source.polygons) == SOURCE_BODY_FACES
    diamond = source.vertices[DIAMOND_FIRST_VERTEX:]
    assert len(diamond) == 132
    assert all(
        abs(v.co.x) < 0.055 and -0.127 < v.co.y < -0.095
        and 1.019 < v.co.z < 1.129
        for v in diamond
    ), "Source buckle geometry moved; inspect before editing"
    assert sum(
        all(index >= DIAMOND_FIRST_VERTEX for index in polygon.vertices)
        for polygon in source.polygons
    ) == DIAMOND_FACES
    assert not any(
        any(index >= DIAMOND_FIRST_VERTEX for index in polygon.vertices)
        and any(index < DIAMOND_FIRST_VERTEX for index in polygon.vertices)
        for polygon in source.polygons
    ), "Source buckle is no longer a separate mesh island"

    # The source buckle is uniformly skinned, mainly to spine_01.  Preserve
    # those same influences so the replacement follows the belt in every pose.
    groups = {}
    for influence in diamond[0].groups:
        if influence.weight > 0.001:
            name = body.vertex_groups[influence.group].name
            groups[name] = influence.weight
    assert set(groups) == {"spine_01", "spine_02", "pelvis"}
    assert abs(sum(groups.values()) - 1.0) < 0.002

    bm = bmesh.new()
    bm.from_mesh(source)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(
        bm,
        geom=[bm.verts[i] for i in range(DIAMOND_FIRST_VERTEX, SOURCE_BODY_VERTS)],
        context="VERTS",
    )
    bm.to_mesh(source)
    bm.free()
    source.update()
    assert len(source.vertices) == DIAMOND_FIRST_VERTEX
    assert len(source.polygons) == SOURCE_BODY_FACES - DIAMOND_FACES

    mesh = _new_buckle_mesh()
    buckle = bpy.data.objects.new(BUCKLE_NAME, mesh)
    body.users_collection[0].objects.link(buckle)
    buckle.parent = rig
    buckle.matrix_world = body.matrix_world.copy()
    for name, weight in groups.items():
        buckle.vertex_groups.new(name=name).add(
            list(range(len(mesh.vertices))), weight, "REPLACE"
        )
    armature = buckle.modifiers.new("Follow shared rig", "ARMATURE")
    armature.object = rig
    armature.use_deform_preserve_volume = True

    metal = bpy.data.materials.new("Plain pewter buckle")
    metal.diffuse_color = (0.51, 0.55, 0.54, 1)
    metal.use_nodes = True
    shader = metal.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = metal.diffuse_color
    shader.inputs["Metallic"].default_value = 0.72
    shader.inputs["Roughness"].default_value = 0.37
    mesh.materials.append(metal)
    return buckle
