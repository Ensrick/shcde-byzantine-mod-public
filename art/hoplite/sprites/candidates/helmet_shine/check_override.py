"""Fast headless structural check; does not render or save the approved model."""

import hashlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "art/hoplite/sprites"))
sys.path.insert(0, str(ROOT / "art/hoplite/actions"))
import b2_common as b2  # noqa: E402
import render_sprites as renderer  # noqa: E402

source = b2.BASE
before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source))
helmet = bpy.data.objects["Byzantine_Fitted_Helmet"]
old = helmet.material_slots[0].material
mail = helmet.material_slots[1].material
cfg = json.loads((HERE / "out/configs/sprite_config.steel_24.json").read_text(encoding="utf-8"))
report = renderer.helmet_material_override(cfg["render"]["helmet_material_candidate"])
assert report["kind"] == "helmet_material_only"
assert helmet.data.materials[0] is old
assert helmet.material_slots[0].material is not old
assert helmet.material_slots[1].material is mail
assert len(helmet.material_slots[0].material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].links) == 1
assert hashlib.sha256(source.read_bytes()).hexdigest() == before_hash
print("HELMET_OVERRIDE_CHECK", json.dumps(report), flush=True)
