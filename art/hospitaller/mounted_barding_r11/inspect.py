"""Inspect current visible surfaces and packed Hospitaller donor material nodes."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

source, donor, report = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
assert not report.exists()
result = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'donor_sha256': hashlib.sha256(donor.read_bytes()).hexdigest()}
bpy.ops.wm.open_mainfile(filepath=str(source))
result['visible_objects'] = [{'name': o.name, 'points': len(o.data.vertices),
                              'uvs': [l.name for l in o.data.uv_layers],
                              'materials': [m.name if m else None for m in o.data.materials]}
                             for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
bpy.ops.wm.open_mainfile(filepath=str(donor))
result['materials'] = []
for material in bpy.data.materials:
    if material.name not in {'Hospitaller Body trial texture', 'Hospitaller tabard cloth mantle', 'Hospitaller tabard cloth cape'}:
        continue
    nodes = []
    for node in material.node_tree.nodes:
        record = {'name': node.name, 'type': node.type,
                  'inputs': {s.name: [(l.from_node.name, l.from_socket.name) for l in s.links] for s in node.inputs if s.is_linked}}
        if node.type == 'TEX_IMAGE' and node.image:
            image = node.image
            pixels = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
            record.update(image=image.name, dimensions=list(image.size),
                          rgb_bounds=[float(pixels[:, :, :3].min()), float(pixels[:, :, :3].max())])
            if 'Cross' in image.name:
                ys, xs = np.where(pixels[:, :, :3].max(2) > .5)
                record['glyph_bounds'] = [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())] if len(xs) else None
        if node.type == 'UVMAP':
            record['uv_map'] = node.uv_map
        if node.type == 'BSDF_PRINCIPLED':
            record['base_links'] = [(l.from_node.name, l.from_socket.name) for l in node.inputs['Base Color'].links]
        nodes.append(record)
    result['materials'].append({'name': material.name, 'nodes': nodes})
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps(result, indent=2))
print(json.dumps(result), flush=True)
