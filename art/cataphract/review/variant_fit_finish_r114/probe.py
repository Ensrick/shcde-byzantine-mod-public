"""Identify actual left garment/wrist, shield contact frame and finish graphs."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
case=n.read(H/'case.json');source=R/case['actor']['scene'];assert n.sha(source)==case['actor']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];out={'actor_sha256':n.sha(source),'bones':{},'objects':{},'materials':{}}
for name in ['upperarm_l','lowerarm_l','hand_l','CAT_R1_ARM_L_Twist']:
 b=rig.pose.bones.get(name)
 if b:out['bones'][name]={'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail),'matrix':n.c.matrix(rig.matrix_world@b.matrix),'rest':n.c.matrix(b.bone.matrix_local),'basis':n.c.matrix(b.matrix_basis)}
names=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots','Cataphract_Varangian_Gloved_Hands_R2']
names += [o.name for o in s.objects if 'R97_R72_10' in o.name]
for name in names:
 o=bpy.data.objects[name];q,t=n.gk.world_mesh(o) if o.type=='MESH' else (np.zeros((1,3)),np.zeros((1,3),dtype=int))
 row={'type':o.type,'state':n.c.state(o),'world':n.c.matrix(o.matrix_world),'bounds':[q.min(0).tolist(),q.max(0).tolist()]}
 if o.type=='MESH':
  groups={g.index:g.name for g in o.vertex_groups};sel=[v.index for v in o.data.vertices if sum(g.weight for g in v.groups if groups[g.group] in ['lowerarm_l','hand_l','CAT_R1_ARM_L_Twist'])>.65]
  row['left_region_count']=len(sel);row['modifiers']=[{'name':m.name,'type':m.type,'group':getattr(m,'vertex_group',None),'invert':getattr(m,'invert_vertex_group',None)} for m in o.modifiers]
  row['materials']=[m.name for m in o.data.materials if m];row['vertex_count']=len(o.data.vertices)
  np.savez_compressed(W/(name+'.npz'),raw=np.array([v.co[:] for v in o.data.vertices]),world=q,tri=t,left_ids=sel)
 out['objects'][name]=row
material_objects=[bpy.data.objects[x] for x in names if bpy.data.objects[x].type=='MESH']
material_objects += [bpy.data.objects[x] for x in ['R97_Cataphract_Helmet','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_R6_Front_Quarter_Armor']]
for o in material_objects:
 for m in [x.material for x in o.material_slots if x.material]:
  row={'use_nodes':m.use_nodes,'team':bool(m.get('team_colour')),'region':bool(m.get('team_color_region')),'graph':n.graph(m),'nodes':[]}
  if m.node_tree:
   for v in m.node_tree.nodes:
    if v.type=='BSDF_PRINCIPLED':row['bsdf']={k:{'value':list(v.inputs[k].default_value) if k=='Base Color' else v.inputs[k].default_value,'links':[(x.from_node.name,x.from_socket.name) for x in v.inputs[k].links]} for k in ['Base Color','Metallic','Roughness']}
    row['nodes'].append({'name':v.name,'type':v.type,'image':v.image.name if v.type=='TEX_IMAGE' and v.image else None})
  out['materials'][m.name]=row
out['preserved']=n.protected();(H/'source_probe.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('## R114 identified original left chain, cuff regions, round mount and actual armor metal inputs',flush=True)
