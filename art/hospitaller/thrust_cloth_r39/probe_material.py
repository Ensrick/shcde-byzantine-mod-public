"""Inspect the old and new garment UV maps and connected material inputs."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

source = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
names = ('R39 | mantle', 'R39 | cloak', 'R23 | frozen native mantle', 'R21 | frozen native cloak')
seed = json.loads(source.parent.parent.joinpath('garment_seed.json').read_text())
for name in names:
    obj = bpy.data.objects[name]
    mat = obj.data.materials[0]
    print('MATERIAL', name, mat.name, mat.get('r11_team_mask_node'), flush=True)
    for layer in obj.data.uv_layers:
        uv = np.array([list(v.uv) for v in layer.data])
        print('UV', layer.name, len(uv), uv.min(0), uv.max(0), uv[:3].tolist(), flush=True)
        if name.startswith('R39'):
            expected = np.asarray(seed['garments'][name.split()[-1]]['uv'])
            print('UV SEED ERROR', np.max(np.abs(uv-expected)), flush=True)
    for node in mat.node_tree.nodes:
        if node.type in ('UVMAP', 'ATTRIBUTE', 'TEX_IMAGE', 'BSDF_PRINCIPLED'):
            links = [(link.from_node.name, link.to_socket.name) for socket in node.inputs for link in socket.links]
            image = getattr(node, 'image', None)
            print('NODE', node.name, node.type, getattr(node, 'uv_map', None),
                  getattr(node, 'attribute_name', None), image.name if image else None, links, flush=True)
