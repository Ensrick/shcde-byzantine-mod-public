"""Geometry-selected Border Rider cloth ID pass for a small source-only proof.

Only the two main tunic components' pale lower-skirt faces and the Peasant
cloth sleeves are white. Detached belt islands, skin, kit and horse stay black.
This module changes only the in-memory proof scene, never the saved .blend.
"""

from collections import Counter

import bpy


def body_regions(mesh):
    parent = list(range(len(mesh.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for poly in mesh.polygons:
        root = find(poly.vertices[0])
        for vertex in poly.vertices[1:]:
            parent[find(vertex)] = root
    counts = Counter(find(poly.vertices[0]) for poly in mesh.polygons)
    main = {root for root, _count in counts.most_common(2)}
    assert sorted(counts[root] for root in main) == [882, 1058], counts.most_common(4)
    return {poly.index for poly in mesh.polygons
            if find(poly.vertices[0]) in main and poly.material_index == 0}


def prepare_scene():
    body = bpy.data.objects["Male_Peasant_Body"]
    arms = bpy.data.objects["Male_Peasant_Arms"]
    assert [m.name for m in body.data.materials[:2]] == ["MI_Peasant", "Byzantine_Brown_Padded_Linen"]
    assert [m.name for m in arms.data.materials[:2]] == ["MI_Peasant", "MI_Regular_Male"]
    skirt_faces = body_regions(body.data)
    sleeve_faces = {poly.index for poly in arms.data.polygons if poly.material_index == 0}
    assert len(skirt_faces) == 446 and len(sleeve_faces) == 1408

    for material in bpy.data.materials:
        material.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    black = bpy.data.materials.new("BR_TeamMask_Black")
    black.diffuse_color = (0.0, 0.0, 0.0, 1.0)
    white = bpy.data.materials.new("BR_TeamMask_Cloth")
    white.diffuse_color = (1.0, 1.0, 1.0, 1.0)
    for obj in bpy.data.objects:
        if obj.type == "MESH" and not obj.data.materials:
            obj.data.materials.append(black)
    for obj, chosen in ((body, skirt_faces), (arms, sleeve_faces)):
        index = len(obj.data.materials)
        obj.data.materials.append(white)
        for poly in obj.data.polygons:
            if poly.index in chosen:
                poly.material_index = index
    shading = bpy.context.scene.display.shading
    shading.color_type = "MATERIAL"
    shading.light = "FLAT"
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_object_outline = False
    return {"skirt_faces": len(skirt_faces), "sleeve_faces": len(sleeve_faces)}


def blacken_late_materials():
    """New action props must not inherit an unmasked grey Workbench material."""
    for material in bpy.data.materials:
        if material.name != "BR_TeamMask_Cloth":
            material.diffuse_color = (0.0, 0.0, 0.0, 1.0)
