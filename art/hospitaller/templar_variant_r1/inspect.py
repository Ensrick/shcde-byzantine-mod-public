"""Inspect the embedded donor cross and active overlays without modifying the source."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

receipt, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
clip = next(c for c in json.loads(receipt.read_text())["clips"] if c["key"] == "ready")
assert hashlib.sha256(Path(clip["source"]).read_bytes()).hexdigest() == clip["sha256"]
bpy.ops.wm.open_mainfile(filepath=clip["source"])
output.mkdir(parents=True, exist_ok=False)
original = bpy.data.images["Templar_Base_color.png"]
data = np.empty(original.size[0] * original.size[1] * 4, dtype=np.float32)
original.pixels.foreach_get(data)
donor = bpy.data.images.new("Donor inspection copy", *original.size, alpha=True)
donor.pixels.foreach_set(data)
donor.filepath_raw = str(output / "donor-colour.png")
donor.file_format = "PNG"
donor.update()
donor.save()
result = {}
for name in ("Hospitaller Body trial texture", "Hospitaller tabard cloth mantle"):
    mat = bpy.data.materials[name]
    result[name] = [{"name": n.name, "type": n.type,
                     "image": n.image.name if n.type == "TEX_IMAGE" and n.image else None,
                     "inputs": {s.name: list(s.default_value) if hasattr(s.default_value, "__len__") else s.default_value
                                for s in n.inputs if hasattr(s, "default_value")},
                     "links": [(l.from_node.name, l.from_socket.name, l.to_socket.name) for s in n.inputs for l in s.links]}
                    for n in mat.node_tree.nodes if n.type != "BSDF_PRINCIPLED"]
(output / "nodes.json").write_text(json.dumps(result, indent=2))
print("Saved read-only donor/overlay evidence", flush=True)
