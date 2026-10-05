"""Read-only cloth/PBR/UV inventory of the frozen ready source."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

receipt, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
clip = next(c for c in json.loads(receipt.read_text())["clips"] if c["key"] == "ready")
source = Path(clip["source"])
assert hashlib.sha256(source.read_bytes()).hexdigest() == clip["sha256"]
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.scene.frame_set(241)
names = {"Hospitaller Body trial texture", "Hospitaller tabard cloth cape", "Hospitaller tabard cloth mantle"}
report = {"sourceSha256": clip["sha256"], "materials": [], "objects": [], "images": []}
for mat in bpy.data.materials:
    if mat.name not in names:
        continue
    nodes = []
    for n in mat.node_tree.nodes:
        item = {"name": n.name, "type": n.type, "inputs": {}, "links": []}
        for socket in n.inputs:
            if hasattr(socket, "default_value"):
                value = socket.default_value
                item["inputs"][socket.name] = list(value) if hasattr(value, "__len__") else value
            item["links"].extend({"input": socket.name, "fromNode": l.from_node.name, "fromSocket": l.from_socket.name} for l in socket.links)
        for attr in ("uv_map", "attribute_name", "operation", "blend_type", "interpolation", "extension"):
            if hasattr(n, attr): item[attr] = getattr(n, attr)
        if n.type == "TEX_IMAGE": item["image"] = n.image.name if n.image else None
        nodes.append(item)
    report["materials"].append({"name": mat.name, "nodes": nodes})
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or not any(m and m.name in names for m in o.data.materials):
        continue
    uvs = []
    for layer in o.data.uv_layers:
        data = np.empty(len(layer.data)*2, dtype=np.float32); layer.data.foreach_get("uv", data)
        uv = data.reshape(-1, 2)
        uvs.append({"name": layer.name, "min": uv.min(axis=0).tolist(), "max": uv.max(axis=0).tolist()})
    report["objects"].append({"name": o.name, "vertices": len(o.data.vertices), "uvs": uvs})
for im in bpy.data.images:
    if not im.name.startswith("Templar_"):
        continue
    w,h = im.size
    if not w or not h: continue
    data = np.empty(w*h*4,dtype=np.float32); im.pixels.foreach_get(data)
    pix = data.reshape(h,w,4)
    region = pix[int(.12*h):int(.36*h),int(.38*w):int(.58*w),:3]
    report["images"].append({"name": im.name, "size": [w,h], "colourSpace": im.colorspace_settings.name,
                             "capePatchQuantiles": np.quantile(region.reshape(-1,3), [.05,.5,.95], axis=0).tolist()})
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2))
print(json.dumps({"materials": [m["name"] for m in report["materials"]], "objects": report["objects"], "images": report["images"]}, indent=2))
