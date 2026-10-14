import bpy,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_weighted_death_r1'
sources={'fall':'art/varangian/review/sword_melee_cloak_join_r1/r10/Varangian_Sword_Melee_Joined_Cloak_R10.blend','appearance':'art/varangian/review/axe_combat_idle_r1/candidate_a.blend'}
result={}
def mat(m):return [list(r) for r in m]
def action(o):
 a=o.animation_data
 return {'name':a.action.name if a and a.action else None,'slot':a.action_slot.identifier if a and a.action_slot else None,'range':list(a.action.frame_range) if a and a.action else None}
for label,name in sources.items():
 p=R/name;bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];data={'path':name,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'frames':[sc.frame_start,sc.frame_end],'fps':sc.render.fps,'rig_action':action(rig),'rig_rest':{b.name:mat(b.matrix_local) for b in rig.data.bones},'objects':{},'samples':[]}
 for o in sc.objects:
  if o.type not in ['MESH','ARMATURE','EMPTY']:continue
  key=o.data.shape_keys if o.type=='MESH' else None
  data['objects'][o.name]={'type':o.type,'visible':not o.hide_render,'hide_viewport':o.hide_viewport,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'parent_type':o.parent_type,'basis':mat(o.matrix_basis),'world':mat(o.matrix_world),'action':action(o),'vertices':len(o.data.vertices) if o.type=='MESH' else None,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'shape_keys':{'count':len(key.key_blocks),'action':action(key)} if key else None}
 for f in ([0,1,2,5,18,25,48,100,162] if label=='fall' else [0]):
  sc.frame_set(f);bpy.context.view_layer.update();data['samples'].append({'frame':f,'pose':{b.name:mat(b.matrix) for b in rig.pose.bones},'basis':{b.name:mat(b.matrix_basis) for b in rig.pose.bones},'props':{o.name:mat(o.matrix_world) for o in sc.objects if o.type=='MESH' and ('Weapon' in o.name or 'Shield' in o.name or 'axe' in o.name.lower())}})
 result[label]=data
(O/'inventory.json').write_text(json.dumps(result,indent=2));print('DEATH_SOURCE_INVENTORY_READY',[(n,x['sha256'],x['rig_action']) for n,x in result.items()])
