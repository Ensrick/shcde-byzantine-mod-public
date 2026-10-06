"""Read-only inventory for the knight and shared Kenchoo horse fitting."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    result = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "frame": scene.frame_current, "objects": []}
    for ob in scene.objects:
        if ob.type not in {"MESH", "ARMATURE", "EMPTY"}:
            continue
        row = {"name": ob.name, "type": ob.type, "parent": ob.parent.name if ob.parent else None,
               "parent_bone": ob.parent_bone, "hidden": ob.hide_render,
               "matrix": [list(v) for v in ob.matrix_world],
               "modifiers": [{"name": m.name, "type": m.type, "render": m.show_render} for m in ob.modifiers]}
        if ob.type == "MESH":
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            co = [ev.matrix_world @ v.co for v in mesh.vertices]
            row.update(vertices=len(mesh.vertices), materials=[m.name if m else None for m in ob.data.materials],
                       bounds=[[min(p[i] for p in co), max(p[i] for p in co)] for i in range(3)] if co else [])
            ev.to_mesh_clear()
        elif ob.type == "ARMATURE":
            row["bones"] = {b.name: {"head": list(ob.matrix_world @ b.head),
                                     "tail": list(ob.matrix_world @ b.tail),
                                     "parent": b.parent.name if b.parent else None,
                                     "basis": [list(v) for v in b.matrix_basis]} for b in ob.pose.bones}
        result["objects"].append(row)
    return result


args = sys.argv[sys.argv.index("--") + 1:]
output = Path(args[0])
output.mkdir(parents=True, exist_ok=True)
for key, source in zip(("knight", "horse"), args[1:]):
    row = inspect(Path(source))
    (output / (key + ".json")).write_text(json.dumps(row, indent=2), encoding="utf-8")
    print(key, row["sha256"], len(row["objects"]), flush=True)
