"""Inspect actual material coordinates and native display evaluation."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

root = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.open_mainfile(filepath=str(root / 'foot_shield_frozen.blend'))
scene = bpy.context.scene
body = bpy.data.objects['Foot R1 | body']
mat = body.data.materials[0]
report = dict(uvs=list(body.data.uv_layers.keys()), attributes=list(body.data.attributes.keys()),
              material=mat.name, properties=dict(mat.items()), nodes=[], native=[])
for node in mat.node_tree.nodes:
    report['nodes'].append(dict(name=node.name, type=node.type,
        uv_map=getattr(node, 'uv_map', None), layer_name=getattr(node, 'layer_name', None),
        attribute_name=getattr(node, 'attribute_name', None), image=getattr(getattr(node, 'image', None), 'name', None),
        inputs=[dict(name=s.name, links=[(l.from_node.name, l.from_socket.name) for l in s.links]) for s in node.inputs]))
native = np.load(root / 'native_cloth.npz')
r = json.loads((root / 'build.json').read_text())
b = json.loads((root / 'bake.json').read_text())
for name, display in zip(r['garments'], b['displays']):
    obj = bpy.data.objects[display]
    for m in obj.modifiers:
        m.show_viewport = False
    key = obj.data.shape_keys
    stored_error = evaluated_error = 0.0
    worst = None
    for frame in range(*[r['frames'][0], r['frames'][1] + 1]):
        scene.frame_set(frame)
        coords = np.array([tuple(v.co) for v in key.key_blocks[frame].data])
        stored_error = max(stored_error, float(np.abs(coords - native[name][frame - 1]).max()))
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        actual = np.array([tuple(v.co) for v in mesh.vertices])
        ev.to_mesh_clear()
        error = float(np.abs(actual - native[name][frame - 1]).max())
        if error > evaluated_error:
            evaluated_error = error
            worst = dict(frame=frame, eval_time=key.eval_time, block_frame=key.key_blocks[frame].frame)
    report['native'].append(dict(object=name, stored_error=stored_error, evaluated_error=evaluated_error, worst=worst))
(root / 'display_diagnostics.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
