"""Read-only rig/grip inventory for the Icon Bearer's first victory candidate."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
args = argparse.ArgumentParser()
args.add_argument('--source', required=True)
args.add_argument('--out', required=True)
a = args.parse_args(sys.argv[sys.argv.index('--') + 1:])
source, out = Path(a.source), Path(a.out)
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
rep = {
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'rig_world': [list(v) for v in rig.matrix_world],
    'active_action': rig.animation_data.action.name,
    'actions': {x.name: list(x.frame_range) for x in bpy.data.actions if x.name.startswith('IB_')},
    'bones': {p.name: {
        'parent': p.parent.name if p.parent else None,
        'head': list(p.head), 'tail': list(p.tail),
        'rest': [list(v) for v in p.bone.matrix_local],
        'basis': [list(v) for v in p.matrix_basis],
        'constraints': [{'name': c.name, 'type': c.type, 'influence': c.influence} for c in p.constraints]
    } for p in rig.pose.bones},
    'objects': {o.name: {
        'parent': o.parent.name if o.parent else None,
        'parent_bone': o.parent_bone,
        'basis': [list(v) for v in o.matrix_basis],
        'world': [list(v) for v in o.matrix_world],
        'hidden': o.hide_render,
        'modifiers': [m.type for m in o.modifiers],
        'material_names': [m.name if m else None for m in o.data.materials] if o.type == 'MESH' else []
    } for o in bpy.data.objects if o.name in ('IB_Spathion', 'IB_Icon_Standard', 'IB_R64_Standard_Palm_Socket')},
}
(out / 'source_inventory.json').write_text(json.dumps(rep, indent=2), encoding='utf-8')
print('## source rig', rep['active_action'], list(rep['objects']), flush=True)
