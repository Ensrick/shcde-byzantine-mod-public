from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
S=json.loads((H.parent/'design_r101/scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
names=['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Byzantine_Mail_Front_Slit_Liner'];target=bpy.data.objects[c.a.ACTOR];rows=[]
for name in names:
 ob=bpy.data.objects[name];mod=next(m for m in ob.modifiers if m.type=='ARMATURE');old=mod.object
 weighted={ob.vertex_groups[w.group].name for v in ob.data.vertices for w in v.groups if ob.vertex_groups[w.group].name in old.data.bones and old.data.bones[ob.vertex_groups[w.group].name].use_deform}
 errors={n:float(np.max(np.abs(np.array(old.data.bones[n].matrix_local)-np.array(target.data.bones[n].matrix_local)))) for n in weighted if n in target.data.bones}
 assert len(errors)==len(weighted) and max(errors.values())<2e-6
 rows.append({'object':name,'geometry_signature':c.a.g.geo(ob),'vertices':len(ob.data.vertices),'modifiers':[{'name':m.name,'type':m.type,'object':getattr(getattr(m,'object',None),'name',None),'vertex_group':getattr(m,'vertex_group',None),'show_render':m.show_render,'show_viewport':m.show_viewport} for m in ob.modifiers],'parent':getattr(ob.parent,'name',None),'hide_render':ob.hide_render,'hide_set':ob.hide_get(),'materials':[slot.material.name for slot in ob.material_slots],'world':[list(row) for row in ob.matrix_world],'skin_bind_relative':[list(row) for row in old.matrix_world.inverted()@ob.matrix_world],'weighted_rest_max_error':max(errors.values())})
catalog=json.loads((H.parent/'appearances/approved.json').read_text(encoding='utf-8'));appearance=next(r for r in catalog['appearances'] if r['id']=='mameluke/lamellar/ruddy_gold');assert Path(appearance['scene']).is_file() and c.a.g.sha(appearance['scene'])==appearance['scene_sha256']
I={'current':{'scene':S['scene'],'sha256':S['scene_sha256']},'target_actor':target.name,'lamellar':rows,'approved_appearance':appearance};(H/'intake.json').write_text(json.dumps(I,indent=2),encoding='utf-8')
print('## Compatible retained lamellar',[(r['object'],r['vertices'],r['weighted_rest_max_error'],r['materials']) for r in rows],flush=True)
bpy.ops.wm.open_mainfile(filepath=appearance['scene']);c.a.frame(1);mats={}
for name in names+['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']:
 o=bpy.data.objects.get(name)
 if o:mats[name]={'materials':[s.material.name for s in o.material_slots],'signatures':[c.a.g.material(s.material) for s in o.material_slots]}
(H/'appearance_materials.json').write_text(json.dumps(mats,indent=2),encoding='utf-8');print('## Approved lamellar appearance bindings',{k:v['materials'] for k,v in mats.items()},flush=True)
