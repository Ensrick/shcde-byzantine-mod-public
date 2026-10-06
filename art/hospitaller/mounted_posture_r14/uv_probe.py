"""Inspect hand material UV preservation before judging team-mask coverage."""
import json
from pathlib import Path
import sys
import bpy
sys.dont_write_bytecode=True
source=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=source)
scene=bpy.context.scene;bank=json.loads(scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
old=bpy.data.objects[json.loads(scene['r14_hidden_checkpoints'])[0]]
for obj in (old,body):
    material=obj.data.materials[0]
    print(json.dumps(dict(name=obj.name,uv=[dict(name=u.name,active=u.active,render=u.active_render) for u in obj.data.uv_layers],
        mask_nodes=[dict(name=n.name,image=n.image.name,links=[dict(name=l.from_node.name,type=l.from_node.type,uv=l.from_node.uv_map if l.from_node.type=='UVMAP' else None) for l in n.inputs['Vector'].links])
        for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'cloth UV mask candidate' in n.image.name])))
ids={v.index for v in old.data.vertices if any('LeftHand' in old.vertex_groups[g.group].name and g.weight>.1 for g in v.groups)}
def fingerprints(obj):
    return {tuple(p.vertices):{u.name:[tuple(u.data[i].uv) for i in p.loop_indices] for u in obj.data.uv_layers}
            for p in obj.data.polygons if set(p.vertices)<=ids}
a=fingerprints(old);b=fingerprints(body)
print('Original left hand faces',len(a),'same faces',len(set(a)&set(b)),'UV exact',a==b)
