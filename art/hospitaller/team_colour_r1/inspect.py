"""Read-only inventory of the exact frozen Hospitaller scene for cloth recolouring."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
receipt, out = map(Path, args)
manifest = json.loads(receipt.read_text())
clip = next(c for c in manifest["clips"] if c["key"] == "ready")
assert hashlib.sha256(Path(clip["source"]).read_bytes()).hexdigest() == clip["sha256"]
bpy.ops.wm.open_mainfile(filepath=clip["source"])
result = {"sourceSha256": clip["sha256"], "objects": [], "materials": []}
for obj in bpy.context.scene.objects:
    if obj.type != "MESH" or obj.hide_render:
        continue
    result["objects"].append({"name": obj.name, "vertices": len(obj.data.vertices),
                              "materials": [m.name if m else None for m in obj.data.materials]})
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    nodes = []
    for node in mat.node_tree.nodes:
        item = {"name": node.name, "type": node.type}
        if node.type == "TEX_IMAGE":
            item["image"] = node.image.name if node.image else None
        if node.type == "BSDF_PRINCIPLED":
            item["base"] = list(node.inputs["Base Color"].default_value)
            item["links"] = [{"input": link.to_socket.name, "from": link.from_node.name} for link in mat.node_tree.links if link.to_node == node]
        nodes.append(item)
    result["materials"].append({"name": mat.name, "nodes": nodes})
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
