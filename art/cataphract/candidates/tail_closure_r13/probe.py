import bpy,sys,json,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/tail_closure_r13';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
spec=json.loads((HERE/'contract.json').read_text());assert c.sha(R/spec['source'])==spec['source_sha256']
ob=bpy.data.objects[c.HIND];rig=ob.parent;co,tr=gk.world_mesh(ob);uv=ob.data.uv_layers.active;rows=[]
assert len(ob.data.vertices)==33*129
for r in range(17):
 ids=[r*129+k for k in [0,1,2,3,125,126,127,128]]
 rows.append({'row':r,'raw':[list(ob.data.vertices[i].co) for i in ids],'indices':ids})
nodes=[{'name':n.name,'type':n.type,'values':[list(s.default_value) if hasattr(s.default_value,'__len__') and not isinstance(s.default_value,str) else s.default_value for s in n.inputs if hasattr(s,'default_value')]} for n in ob.data.materials[0].node_tree.nodes]
mods=[]
for m in ob.modifiers:
 d={'name':m.name,'type':m.type}
 if m.type=='SHRINKWRAP':d.update({'wrap_method':m.wrap_method,'mode':m.wrap_mode,'offset':m.offset,'group':m.vertex_group,'target':m.target.name})
 mods.append(d)
record={'source_sha256':spec['source_sha256'],'rows':rows,'material':ob.data.materials[0].name,'active_uv':uv.name,'nodes':nodes,'mods':mods,'world_matrix':list(map(list,ob.matrix_world)),'tail_hair_top_z_m':1.2070556}
(OUT/'probe.json').write_text(json.dumps(record,indent=2));print('## upper parting probe',json.dumps({'rows':rows[::3],'material':record['material'],'mods':mods}),flush=True)
