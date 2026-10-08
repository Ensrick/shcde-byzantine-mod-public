import bpy,json,sys
import numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];sys.path.insert(0,str(Path(__file__).resolve().parent))
from bow_case_r122 import world_co
rows=[]
for name,path,frame in [('start','art/border_rider/review/empty_case_r131/_work/Border_Rider_Standing_Shot_Empty_Case_R131.blend',691),('finish','art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Gaze_Native_R130.blend',1)]:
 bpy.ops.wm.open_mainfile(filepath=str(R/path));sc=bpy.context.scene;sc.frame_set(frame);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 bones=['pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']
 row=dict(id=name,rig_action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,bones={n:dict(matrix=list(map(list,rig.matrix_world@rig.pose.bones[n].matrix)),basis=list(map(list,rig.pose.bones[n].matrix_basis)),parent=rig.pose.bones[n].parent.name,mode=rig.pose.bones[n].rotation_mode,constraints=[dict(name=c.name,type=c.type) for c in rig.pose.bones[n].constraints]) for n in bones},control_bones=[n for n in rig.pose.bones.keys() if 'R4' in n or 'Control' in n or 'Wrist' in n or 'Shoulder' in n])
 if name=='start':
  errors={}
  for orig,display in [('Male_Peasant_Arms','BR_R89_Display_Male_Peasant_Arms'),('Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Upper')]:
   o=bpy.data.objects[orig];o.hide_set(False);o.hide_viewport=False;bpy.context.view_layer.update()
   a,b=world_co(o),world_co(bpy.data.objects[display]);errors[orig]=float(np.max(np.linalg.norm(a-b,axis=1)))
  row['dormant_native_display_errors_m']=errors
  row['gear']={n:dict(matrix=list(map(list,bpy.data.objects[n].matrix_world)),parent=bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None) for n in ['BR_Bow','BR_R89_Display_BR_Bow','BR_R89_Display_BR_Spear','BR_R122_Horse_Saddle_Bow_Mount']}
 rows.append(row)
out=R/'art/border_rider/review/transition_r132/_work';out.mkdir(parents=True,exist_ok=True);(out/'inventory.json').write_text(json.dumps(rows,indent=2))
print('## R132 actual native inventory',json.dumps([dict(id=r['id'],errors=r.get('dormant_native_display_errors_m'),controls=r['control_bones']) for r in rows]),flush=True)
