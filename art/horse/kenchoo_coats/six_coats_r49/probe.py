"""Read-only inventory of the exact Border Rider R47 horse material regions."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OUT=HERE/'_work';OUT.mkdir(parents=True,exist_ok=True)
scene=Path(bpy.data.filepath)
report={'scene':str(scene),'sha256':hashlib.sha256(scene.read_bytes()).hexdigest(),'objects':[],
    'all_meshes':[(o.name,[m.name for m in o.data.materials if m]) for o in bpy.data.objects if o.type=='MESH'],
    'curves':[{'name':o.name,'materials':[m.name for m in o.data.materials if m]} for o in bpy.data.objects if o.type=='CURVE']}
for obj in bpy.data.objects:
    if obj.type!='MESH':continue
    if not any(word in obj.name.lower() for word in ('horse','kenchoo','mane','tail','eye')):continue
    report['objects'].append({'name':obj.name,'mesh':obj.data.name,'vertices':len(obj.data.vertices),
        'groups':[(g.name,sum(1 for v in obj.data.vertices if any(w.group==g.index and w.weight>.5 for w in v.groups))) for g in obj.vertex_groups],
        'bounds':[list(v) for v in obj.bound_box],'materials':[
            {'name':m.name,'nodes':[(n.name,n.type,n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in m.node_tree.nodes],
             'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]} for m in obj.data.materials if m and m.use_nodes]})
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];coords=np.array([v.co[:] for v in body.data.vertices])
report['body_regions']={}
for group in body.vertex_groups:
    ids=[v.index for v in body.data.vertices if any(w.group==group.index and w.weight>.5 for w in v.groups)]
    if ids:report['body_regions'][group.name]={'count':len(ids),'min':coords[ids].min(axis=0).tolist(),'max':coords[ids].max(axis=0).tolist()}
(OUT/'inventory.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('Read-only R47 horse inventory written.',flush=True)
