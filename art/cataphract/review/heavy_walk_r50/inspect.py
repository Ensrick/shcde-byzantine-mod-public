"""Read current surfaces and material controls before physics authoring."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
source=R/ref['scene'];assert hashlib.sha256(source.read_bytes()).hexdigest()==ref['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(0)
names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume','Kenchoo_Body_CC0_Gaits_PROOF']
out={'source':ref,'surfaces':{},'team_materials':[]}
for name in names:
 o=bpy.data.objects[name];q=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])
 groups={g.name:sum(1 for v in o.data.vertices if any(w.group==g.index and w.weight>.5 for w in v.groups)) for g in o.vertex_groups}
 out['surfaces'][name]={'vertices':len(q),'faces':len(o.data.polygons),'bounds':[q.min(axis=0).tolist(),q.max(axis=0).tolist()],'matrix':list(map(list,o.matrix_world)),'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'groups':groups,'keys':{k.name:k.value for k in o.data.shape_keys.key_blocks} if o.data.shape_keys else {},'materials':[m.name for m in o.data.materials]}
 out['surfaces'][name]['effective_materials']=[{'link':s.link,'material':s.material.name if s.material else None} for s in o.material_slots]
 out['surfaces'][name]['uv_maps']=[uv.name for uv in o.data.uv_layers]
for m in bpy.data.materials:
 if not m.get('team_colour'):continue
 users=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(s.material==m for s in o.material_slots)]
 if not users:continue
 nodes=[]
 if m.use_nodes:
  for n in m.node_tree.nodes:
   inputs=[]
   for s in n.inputs:
    if hasattr(s,'default_value'):
     v=s.default_value
     try:v=list(v)
     except TypeError:pass
     if isinstance(v,(int,float,list,str)):inputs.append((s.name,s.is_linked,v))
   nodes.append({'name':n.name,'type':n.type,'inputs':inputs})
 out['team_materials'].append({'name':m.name,'users':users,'diffuse':list(m.diffuse_color),'nodes':nodes})
(H/'inventory.json').write_text(json.dumps(out,indent=2))
print('## physics surfaces',json.dumps(out['surfaces']),flush=True)
