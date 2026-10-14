"""Identify actual source shader controls, outfit slots and persistent geometry."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
case=n.read(H/'case.json');rows={}
def materials(objects):
 return {m.name:{'properties':dict(m.items()),'nodes':[{'name':x.name,'type':x.type,'team_preview':x.get('team_preview'),'inputs':[(i,s.name,list(s.default_value) if hasattr(s,'default_value') and hasattr(s.default_value,'__len__') else s.default_value if hasattr(s,'default_value') else None) for i,s in enumerate(x.inputs)],'links':[(z.from_node.name,z.from_socket.name,z.to_socket.name) for z in m.node_tree.links if z.to_node==x]} for x in m.node_tree.nodes if x.type in ['RGB','MIX','MIX_RGB','MATH','GAMMA','ATTRIBUTE','BSDF_PRINCIPLED'] or 'Team' in x.name or 'team' in x.name]} for o in objects for m in [s.material for s in o.material_slots] if m and m.use_nodes}
for label,index in [('teardrop',0),('round',9),('triangle',16)]:
 v=case['shields'][index];assert n.sha(R/v['library'])==v['sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/v['library']));objs=[o for o in bpy.data.objects if o.type=='MESH'];assert objs,'Gear libraries store unlinked object blocks; empty scene is not empty gear';rows[label]={'key':v['key'],'objects':[(o.name,len(o.data.vertices)) for o in objs],'materials':materials(objs)}
bpy.ops.wm.open_mainfile(filepath=str(R/case['actor']['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
names=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','R97_Cataphract_Helmet']
rows['actor']={'objects':{o.name:{'materials':[(x.link,x.material.name) for x in o.material_slots],'properties':dict(o.items())} for o in [bpy.data.objects[x] for x in names]},'materials':materials([bpy.data.objects[x] for x in names])}
(H/'shader_inventory_B.json').write_text(json.dumps(rows,indent=2,default=str)+'\n',encoding='utf8');print('## R113 nonempty native gear/body shader controls identified',flush=True)
