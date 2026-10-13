"""Read-only native source/reference inventory before changing controlled limbs."""
import bpy,json,hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_guard_r5';old=R/'art/varangian/review_tools/sword_alert_natural_guard_r4';sys.path.insert(0,str(old));import arm_controls as arm
sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();source=R/'art/varangian/review/sword_alert_natural_guard_r4/candidate_c.blend';vanguard=R/'art/vanguard/animation_review/wrist_ease_r48/vanguard_wrist_ease_r48.blend';f=json.loads((R/'art/varangian/review/sword_relaxed_idle_r1/fitted.json').read_text());rows={}
for label,path in [('varangian',source),('vanguard',vanguard)]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;sc.frame_set(0 if label=='varangian' else 1)
 rig=bpy.data.objects.get('Shared_Humanoid_CC0_Rig');assert rig
 if 'Shared_Humanoid_Height' in bpy.data.objects:bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 bpy.context.view_layer.update();row={'scene':path.relative_to(R).as_posix(),'sha256':sha(path),'action':rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,'rigs':[{'name':o.name,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None} for o in bpy.data.objects if o.type=='ARMATURE'],'bones':{n:{'matrix':[list(r) for r in rig.pose.bones[n].matrix],'basis':[list(r) for r in rig.pose.bones[n].matrix_basis],'world_head':list(rig.matrix_world@rig.pose.bones[n].head),'constraints':arm.constraint_signature(rig.pose.bones[n])} for n in ['pelvis','spine_01','spine_02','spine_03','Head','upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r']}}
 if label=='varangian':
  profile=json.loads(rig['R4_arm_profile']);row['right_arm']=arm.validate(rig,profile);row['leg_profiles']={s:f['native']['leg_'+s]['setup'] for s in 'lr'}
  for setup in row['leg_profiles'].values():controls.validate(rig,setup)
  row['leg_controls']={s:{k:list(rig.pose.bones[n].rotation_euler) for k,n in setup['controls'].items()} for s,setup in row['leg_profiles'].items()};row['foot_world']={s:[list(r) for r in rig.matrix_world@rig.pose.bones['foot_'+s].matrix] for s in 'lr'};row['rig_world']=[list(r) for r in rig.matrix_world]
 rows[label]=row
(O/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n');print('INVENTORY_COMPLETE',[(k,v['action'],v['rigs']) for k,v in rows.items()],flush=True)
