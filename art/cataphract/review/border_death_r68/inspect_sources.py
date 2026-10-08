"""Read-only native death/recipient observations; no edits to source scenes."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');W.mkdir(parents=True,exist_ok=True)
sources={
 'donor':(R/'art/border_rider/review/death_spear_settle_r56/_work/Border_Rider_Ordinary_Death_Settled_Spear_R56_DRAFT.blend','4d01c084d9d64767308b1d8f45147905637e8e8a3788845b363292d34a2973db'),
 'recipient':(R/'art/horse/kenchoo_coats/darker_black_r43/_work/Cataphract_Darker_Black_R43.blend','3e7e9516573a9a2dc0a9c1569a51b884023a48c9d92492bc54d37cfd7593e0db')}
def mat(m):return [list(x) for x in m]
all_data={}
for label,(path,digest) in sources.items():
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
 bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(1 if label=='donor' else 0)
 rigs=[o for o in s.objects if o.type=='ARMATURE'];data={'path':str(path.relative_to(R)),'sha256':digest,'fps':s.render.fps,'rigs':{},'objects':{}}
 for o in rigs:
  data['rigs'][o.name]={'world':mat(o.matrix_world),'parent':o.parent.name if o.parent else None,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'bones':{b.name:{'rest':mat(b.bone.matrix_local),'basis':mat(b.matrix_basis),'posed':mat(b.matrix),'parent':b.parent.name if b.parent else None,'constraints':[{'name':c.name,'type':c.type,'mute':c.mute} for c in b.constraints]} for b in o.pose.bones}}
 for o in s.objects:
  if o.hide_render or o.type not in ['MESH','EMPTY']:continue
  data['objects'][o.name]={'type':o.type,'world':mat(o.matrix_world),'basis':mat(o.matrix_basis),'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'vertices':len(o.data.vertices) if o.type=='MESH' else None,'modifiers':[{'type':m.type,'name':m.name,'viewport':m.show_viewport,'render':m.show_render} for m in o.modifiers]}
 if label=='donor':
  rider=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];rows=[]
  for f in range(1,114):
   s.frame_set(f);bpy.context.view_layer.update()
   rows.append({'frame':f,'rider_world':mat(rider.matrix_world),'rider_bones':{b.name:mat(b.matrix_basis) for b in rider.pose.bones},'horse_world':mat(horse.matrix_world),'horse_bones':{b.name:mat(b.matrix_basis) for b in horse.pose.bones},'pelvis_world':mat(rider.matrix_world@rider.pose.bones['pelvis'].matrix),'spear_world':mat(bpy.data.objects['BR_Spear'].matrix_world)})
  data['samples']=rows
 all_data[label]=data;print('## inspected',label,len(rigs),len(data['objects']),flush=True)
(H/'source_inventory.json').write_text(json.dumps(all_data,indent=2),encoding='utf-8')
print('## donor action',all_data['donor']['rigs']['Shared_Humanoid_CC0_Rig']['action'],flush=True)
print('## recipient controlled joints',[(n,b['parent'],b['constraints']) for n,b in all_data['recipient']['rigs']['Shared_Humanoid_CC0_Rig']['bones'].items() if n in ['pelvis','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l']],flush=True)
