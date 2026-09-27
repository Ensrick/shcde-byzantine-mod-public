"""Dress the isolated Lord draft in gilded lamellar without changing its rig or scale.

Run with Lord_Rough.blend open in headless Blender. This writes only the separate
Lord_Gilded_Lamellar_Candidate.blend; the approved atlas source stays intact.
"""

import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / "outfits"))
import outfit_common

RIG = bpy.data.objects["Shared_Humanoid_CC0_Rig"]


def tint(material, rgb, metallic, roughness):
    material.name = "Lord_" + material.name.removeprefix("Sol_")
    material.diffuse_color = (*rgb, 1)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness


# The established outfit coat has 90 overlapping broad plates. At the Lord's
# 72 px/m camera they remain distinct, while sharing the body's deformation.
plates, influences, weight_error = outfit_common.lamellar(
    RIG, (0.73, 0.51, 0.16, 1))
coat = bpy.data.objects["Sol_Lamellar_Coat"]
coat.name = "Lord_Lamellar_Dark_Undercoat"
plates.name = "Lord_Gilded_Lamellar_Plates"
tint(coat.data.materials[0], (0.15, 0.065, 0.18), 0.15, 0.82)
tint(plates.data.materials[0], (0.85, 0.64, 0.22), 0.78, 0.33)
tint(plates.data.materials[1], (0.58, 0.38, 0.105), 0.73, 0.38)

# A gold shoulder cap on each side closes the cuirass silhouette without
# turning the Lord's purple sleeves into full metal arm guards.
shoulder_count = 0
for side in ("L", "R"):
    source = bpy.data.objects[f"Byzantine_Padded_Sleeve_{side}"]
    obj = source.copy()
    obj.data = source.data.copy()
    bpy.context.scene.collection.objects.link(obj)
    obj.name = f"Lord_Gilded_Shoulder_{side}"
    obj.hide_viewport = obj.hide_render = False
    obj.data.materials.clear()
    obj.data.materials.append(plates.data.materials[0])
    obj.data.materials.append(coat.data.materials[0])
    for polygon in obj.data.polygons:
        mean_z = sum(obj.data.vertices[i].co.z for i in polygon.vertices) / len(polygon.vertices)
        polygon.material_index = 0 if mean_z > 1.31 else 1
    shoulder_count += 1

assert len(plates.data.polygons) == 180
assert influences <= 4 and weight_error < 1e-5
assert plates.dimensions.z > 0.45
assert len(bpy.data.actions) >= 6

bpy.context.preferences.filepaths.save_version = 0
out = HERE / "Lord_Gilded_Lamellar_Candidate.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print("LORD_GILDED_CANDIDATE_OK", json.dumps({
    "blend": str(out), "plates": len(plates.data.polygons) // 2,
    "shoulders": shoulder_count, "weight_influences_max": influences,
    "weight_sum_error_max": weight_error,
    "model_scale": tuple(RIG.scale),
}, sort_keys=True))
