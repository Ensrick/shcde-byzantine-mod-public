"""Read-only inventory of candidate rider mesh/material regions in headless Blender.

Run against the shared uniform-scale .blend; prints a JSON record so a mask
author can select geometry rather than guessing from final sprite colours.
"""

import json
from collections import Counter

import bpy


def material_info(material):
    if material is None:
        return None
    images = []
    if material.use_nodes:
        images = sorted({node.image.name for node in material.node_tree.nodes
                         if node.type == "TEX_IMAGE" and node.image is not None})
    return {"name": material.name, "images": images}


def mesh_info(obj):
    mesh = obj.data
    info = {
        "name": obj.name,
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "materials": [material_info(mat) for mat in mesh.materials],
        "polygon_material_counts": dict(sorted(Counter(poly.material_index for poly in mesh.polygons).items())),
        "uv_layers": [layer.name for layer in mesh.uv_layers],
        "color_attributes": [attr.name for attr in mesh.color_attributes],
        "vertex_groups": [group.name for group in obj.vertex_groups],
    }
    if obj.name == "Male_Peasant_Body":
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
        regions = {}
        for poly in mesh.polygons:
            region = regions.setdefault(find(poly.vertices[0]), {"faces": 0, "vertices": set(),
                                                               "materials": Counter()})
            region["faces"] += 1
            region["vertices"].update(poly.vertices)
            region["materials"][poly.material_index] += 1
        ordered = sorted(regions.items(), key=lambda item: -item[1]["faces"])
        info["component_count"] = len(ordered)
        info["largest_components"] = []
        for root, region in ordered[:12]:
            verts = [mesh.vertices[i].co for i in region["vertices"]]
            bounds = [[round(min(v[axis] for v in verts), 4), round(max(v[axis] for v in verts), 4)]
                      for axis in range(3)]
            info["largest_components"].append({"root": root, "faces": region["faces"],
                                               "vertices": len(region["vertices"]), "bounds": bounds,
                                               "materials": dict(region["materials"])})
    return info


names = ("Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs",
         "Male_Peasant_Feet", "CC0_Head_Only")
print("BORDER_RIDER_SOURCE_MATERIALS " + json.dumps({name: mesh_info(bpy.data.objects[name]) for name in names},
                                                    sort_keys=True))
