import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/rider_cleanup_r33';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(R/'art/cataphract/review/shield_four_discs_r25/_work/cataphract_long_kite_four_discs_r25.blend'))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
d={'hands':{'groups':[g.name for g in o.vertex_groups],'modifiers':[]},'bones':{},'objects':{},'materials':{}}
for m in o.modifiers:
 d['hands']['modifiers'].append({'name':m.name,'type':m.type,**({k:getattr(m,k) for k in ['vertex_group','invert_vertex_group','threshold','use_smooth']} if m.type=='MASK' else {})})
for b in rig.pose.bones:
 if b.name.endswith('_l') and b.name.startswith(('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm')):
  d['bones'][b.name]={'basis':list(map(list,b.matrix_basis)),'rotation_mode':b.rotation_mode,'constraints':[(c.name,c.type) for c in b.constraints]}
for ob in bpy.context.scene.objects:
 if ob.type=='MESH' and not ob.hide_render and (any(k in ob.name.lower() for k in ['helmet','helm','gorget','hands','torso']) or 'CC0_Head' in ob.name):
  d['objects'][ob.name]={'materials':[s.material.name if s.material else None for s in ob.material_slots],'vertices':len(ob.data.vertices)}
  for s in ob.material_slots:
   m=s.material
   if m and m.use_nodes:
    d['materials'][m.name]={'nodes':[{'name':n.name,'type':n.type,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,'inputs':{x.name:(list(x.default_value) if hasattr(x.default_value,'__len__') and not isinstance(x.default_value,str) else x.default_value) for x in n.inputs if hasattr(x,'default_value')}} for n in m.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]}
vg=o.vertex_groups.get(d['hands']['modifiers'][0]['vertex_group'])
d['hands']['mask_weight_counts']={str(v):sum(any(g.group==vg.index and abs(g.weight-v)<1e-5 for g in x.groups) for x in o.data.vertices) for v in [0,1]}
(OUT/'probe.json').write_text(json.dumps(d,indent=2));print('## probe done',flush=True)
