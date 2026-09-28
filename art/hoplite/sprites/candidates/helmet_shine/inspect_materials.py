"""Read-only material audit of the equipped Hoplite and Vanguard source models."""

import bpy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
paths = [
    ("Hoplite", ROOT / "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend", "object", "Byzantine_Fitted_Helmet"),
    ("Vanguard", ROOT / "art/outfits/outfit_vanguard.blend", "material", "Sol_Vanguard_Helmet"),
]
for label, path, kind, name in paths:
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        if kind == "object":
            target.objects = [name]
        else:
            target.materials = [name]
    if kind == "object":
        obj = target.objects[0]
        if obj is None:
            raise RuntimeError(f"{label}: missing {name} in {path}")
        items = [(i, slot.material) for i, slot in enumerate(obj.material_slots)]
    else:
        mat = target.materials[0]
        if mat is None:
            raise RuntimeError(f"{label}: missing {name} in {path}")
        items = [(0, mat)]
    for slot, mat in items:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        base = bsdf.inputs["Base Color"]
        print("MATERIAL_AUDIT", json.dumps({
            "model": label, "slot": slot, "material": mat.name,
            "metallic": bsdf.inputs["Metallic"].default_value,
            "roughness": bsdf.inputs["Roughness"].default_value,
            "base_color": list(base.default_value),
            "base_linked": base.is_linked,
            "base_source": base.links[0].from_node.type if base.is_linked else None,
            "base_image": (base.links[0].from_node.image.filepath if base.is_linked and base.links[0].from_node.type == "TEX_IMAGE" else None),
            "base_image_size": (list(base.links[0].from_node.image.size) if base.is_linked and base.links[0].from_node.type == "TEX_IMAGE" else None),
        }), flush=True)
