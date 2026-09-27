"""Headless inventory of the two downloaded horse assets; writes only to _work."""

from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
WORK.mkdir(exist_ok=True)
BARE_ZIP = Path.home() / "Downloads" / "horse.zip"
GEAR_ZIP = Path.home() / "Downloads" / "armored-horse.zip"

with ZipFile(BARE_ZIP) as z:
    glb = WORK / "horse.glb"
    glb.write_bytes(z.read("source/horse.glb"))
with ZipFile(GEAR_ZIP) as outer:
    with ZipFile(BytesIO(outer.read("source/model.zip"))) as inner:
        dae = WORK / "model.dae"
        dae.write_bytes(inner.read("model/model.dae"))


def inventory(label):
    result = []
    for o in bpy.context.selected_objects:
        corners = [o.matrix_world @ Vector(p) for p in o.bound_box]
        result.append({
            "name": o.name,
            "type": o.type,
            "verts": len(o.data.vertices) if o.type == "MESH" else None,
            "materials": [m.name if m else None for m in o.data.materials] if o.type == "MESH" else [],
            "bounds": [[round(min(v[j] for v in corners), 4), round(max(v[j] for v in corners), 4)] for j in range(3)],
            "matrix": [[round(x, 4) for x in row] for row in o.matrix_world],
            "groups": [g.name for g in o.vertex_groups] if o.type == "MESH" else [],
        })
    return sorted(result, key=lambda x: x["name"])


bpy.ops.import_scene.gltf(filepath=str(glb))
bare = inventory("bare")
bpy.ops.wm.collada_import(filepath=str(dae))
gear = inventory("gear")
actions = [{"name": a.name, "range": list(a.frame_range)} for a in bpy.data.actions]
(WORK / "inventory.json").write_text(json.dumps({"bare": bare, "gear": gear, "actions": actions}, indent=2), encoding="utf-8")
print("INVENTORY", len(bare), len(gear), actions)
