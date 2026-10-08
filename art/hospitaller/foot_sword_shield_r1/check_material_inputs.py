"""Fail on missing geometry attributes required by visible copied materials."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

root = Path(sys.argv[sys.argv.index('--') + 1])
source = root / 'foot_shield_frozen.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
rows = []
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH' or obj.hide_render:
        continue
    for material in obj.data.materials:
        if not material or not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type == 'ATTRIBUTE' and node.attribute_type == 'GEOMETRY' and any(s.is_linked for s in node.outputs):
                rows.append(dict(object=obj.name, material=material.name, attribute=node.attribute_name,
                                 present=node.attribute_name in obj.data.attributes))
assert rows, 'Empty material input coverage'
report = dict(candidate_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), inputs=rows,
              passed=all(r['present'] for r in rows), scope='Linked named geometry inputs, not complete shader equivalence')
(root / 'material_inputs.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
assert report['passed'], [r for r in rows if not r['present']]
