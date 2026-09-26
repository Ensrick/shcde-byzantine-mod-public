"""Use the normal Hoplite sprite renderer with a render-copy helmet material.

The approved .blend is opened by the renderer, and this wrapper substitutes only
the helmet's slot 0 on that in-memory object. Nothing is saved to the .blend.
"""

import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parents[1]
sys.path.insert(0, str(SPRITES))
import render_sprites as renderer  # noqa: E402


def config_path():
    args = sys.argv[sys.argv.index("--") + 1 :]
    return Path(args[args.index("--config") + 1])


candidate = json.loads(config_path().read_text(encoding="utf-8"))
override = candidate["render"].get("helmet_material_candidate")
original_remap = renderer.remap_render_materials


def remap_and_adjust(specs):
    report = original_remap(specs)
    if not override:
        return report
    helmet = bpy.data.objects[override["object"]]
    slot = helmet.material_slots[override["slot"]]
    original = slot.material
    assert original.name == override["source_material"], (original.name, override)
    assert helmet.type == "MESH"
    assert slot.link == "DATA"
    assert not original.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].is_linked
    assert not original.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].is_linked
    replacement = original.copy()
    replacement.name = "Candidate_Hoplite_Helmet_Iron"
    bsdf = replacement.node_tree.nodes.get("Principled BSDF")
    before = {
        "metallic": float(bsdf.inputs["Metallic"].default_value),
        "roughness": float(bsdf.inputs["Roughness"].default_value),
    }
    bsdf.inputs["Metallic"].default_value = override["metallic"]
    bsdf.inputs["Roughness"].default_value = override["roughness"]
    # Object-level slot override: the source mesh, shared source material,
    # mail skirt (slot 1), every other object, and all geometry stay untouched.
    slot.link = "OBJECT"
    slot.material = replacement
    assert helmet.data.materials[override["slot"]] is original
    assert helmet.material_slots[1].material.name.startswith("mail")
    report.append({
        "kind": "helmet_material_only", "object": helmet.name,
        "slot": override["slot"], "before": before,
        "after": {"metallic": override["metallic"], "roughness": override["roughness"]},
        "source_material_unchanged": original.name,
    })
    print("## helmet_material_candidate", json.dumps(report[-1]), flush=True)
    return report


renderer.remap_render_materials = remap_and_adjust
renderer.main()
