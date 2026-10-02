"""Fresh saved-file preservation, whole-arm continuity and sampled equipment contacts."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
from b3_melee import face_clearance
BASE=HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend'
# Reuse read-only fingerprint definitions without running the previous audit.
ref=HERE.parent/'single_thrust_r1/audit.py';ns={'__file__':str(ref)}
exec(compile(ref.read_text(encoding='utf-8').split('bpy.ops.wm.open_mainfile(filepath=str(BASE))')[0],str(ref),'exec'),ns)
protected=ns['protected']
bpy.ops.wm.open_mainfile(filepath=str(BASE));original=protected()
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_three_thrusts.blend'));saved=protected()
assert bpy.context.scene.render.fps==40
checks={k:original[k]==saved[k] for k in original if k not in ('actions','scales')}
checks['scales']=all(max(abs(a-b) for a,b in zip(v,saved['scales'][n]))<1e-6 for n,v in original['scales'].items())
checks['original_actions']=all(saved['actions'].get(n)==v for n,v in original['actions'].items());assert all(checks.values()),checks
ctx=b1.Ctx();ctx.detach();ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0;ctx.grip_height=b2.GRIP_HEIGHT
masks=b2.arm_masks(ctx);assert all(sum(v)>0 for v in masks.values())
arms=bpy.data.objects[b2.ARMS_MESH];groups={g.index:g.name for g in arms.vertex_groups}
forearm_mask=np.array([bool(v.groups) and groups[max(v.groups,key=lambda g:g.weight).group] in {'lowerarm_r','hand_r',*b2.DIGITS} for v in arms.data.vertices])
assert sum(forearm_mask)>0
cuirass=bpy.data.objects['Byzantine_Quilted_Cuirass'];tiplocal=max(ctx.props[b2.SPEAR].data.vertices,key=lambda v:v.co.z).co.copy()
def angle(a,b):
 a=np.array(a,dtype=float);b=np.array(b,dtype=float);d=abs(a@b)/(np.linalg.norm(a)*np.linalg.norm(b));return math.degrees(2*math.acos(min(1,d)))
motions={};issues=[]
for kind in ('low','high','overhand'):
 for pitch in ('level','up','down'):
  key=f'{kind}_{pitch}';a=bpy.data.actions[f'Hoplite_Thrust_{kind}_{pitch}_R2'];ctx.rig.animation_data.action=a
  rows=[];start=None;prev=None
  ticks=int(a.frame_range[1]);sample_count=2*ticks+1
  for i in range(sample_count):
   t=i/2;ctx.scene.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
   pose=b1.capture(ctx.rig);world={n:ctx.rig.pose.bones[n].matrix.to_quaternion() for n in b1.BODY}
   ankles={s:ctx.rig.matrix_world@ctx.rig.pose.bones['foot_'+s].head for s in 'lr'};tip=ctx.props[b2.SPEAR].matrix_world@tiplocal
   if start is None:start={'pose':pose,'world':world,'ankles':ankles}
   r={'tick':t,'right_wrist_swing_deg':b2.wrist_bend(ctx),'left_bind_relative_wrist_deg':b2.wrist_bend(ctx,'l'),
    'knuckle_to_shaft_deg':b2.knuckle_angle(ctx,ctx.props[b2.SPEAR].matrix_world),'sole_ground_mm':[1000*(b1.sole_min(ctx,s)-b1.GROUND_Z) for s in 'lr'],
    'ankle_drift_mm':max((ankles[s]-start['ankles'][s]).length*1000 for s in 'lr'),'tip_world_m':list(tip),
    'elbow_world_m':list(ctx.rig.matrix_world@ctx.rig.pose.bones['lowerarm_r'].head)}
   spear=ctx.props[b2.SPEAR]
   r['spear_ground_mm']=1000*(min((spear.matrix_world@v.co).z for v in spear.data.vertices)-b1.GROUND_Z)
   if prev:
    r['local_step_deg']=max(angle(prev['pose'][n][0],pose[n][0]) for n in b1.BODY)
    r['world_arm_step_deg']=max(angle(prev['world'][n],world[n]) for n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l'))
    r['tip_step_mm']=(tip-prev['tip']).length*1000
   if i%2==0:
    r['contacts']=b2.prop_overlaps(ctx,pose,masks);r['head_clearance']=face_clearance(ctx,pose)
    r['right_forearm_hand_cuirass_triangle_pairs']=b2.overlap_count(cuirass,arms,forearm_mask)
    ctx.rig.animation_data.action=a
   rows.append(r);prev={'pose':pose,'world':world,'tip':tip}
  summary={'samples':sample_count,'contact_samples':ticks+1,'loop_orientation_deg':max(angle(start['pose'][n][0],pose[n][0]) for n in b1.BODY),
   'max_right_wrist_swing_deg':max(r['right_wrist_swing_deg'] for r in rows),'max_ankle_drift_mm':max(r['ankle_drift_mm'] for r in rows),
   'min_sole_ground_mm':min(min(r['sole_ground_mm']) for r in rows),'max_local_half_tick_step_deg':max(r.get('local_step_deg',0) for r in rows),
   'min_spear_ground_mm':min(r['spear_ground_mm'] for r in rows),
   'max_world_arm_half_tick_step_deg':max(r.get('world_arm_step_deg',0) for r in rows),
   'max_prop_contacts':{n:max(r['contacts'][n] for r in rows if 'contacts' in r) for n in ('spear_body','spear_shield','shield_body')},
   'max_forearm_cuirass_pairs':max(r.get('right_forearm_hand_cuirass_triangle_pairs',0) for r in rows),
   'min_face_clearance_mm':min(r['head_clearance']['face_mm'] for r in rows if 'head_clearance' in r)}
  motions[key]={'summary':summary,'rows':rows};print('AUDIT',key,summary,flush=True)
  if summary['max_right_wrist_swing_deg']>8 or summary['max_world_arm_half_tick_step_deg']>25 or any(summary['max_prop_contacts'].values()) or summary['max_forearm_cuirass_pairs'] or summary['min_sole_ground_mm']<-.5 or summary['min_spear_ground_mm']<-.5:issues.append(key)
  ctx.detach()
report={'protected':checks,'counts':{k:len(v) for k,v in original.items()},'selection_counts':{'arms':{k:int(sum(v)) for k,v in masks.items()},'right_forearm_hand':int(sum(forearm_mask))},
 'motions':motions,'issues':issues,'status':'sampled gates pass' if not issues else 'needs correction',
 'coverage':'1,317 half-tick pose samples and 663 integer-tick triangle checks over nine actions. Actual whole-arm rotation continuity and source-scale preservation. Not swept collision, cloth simulation or complete anatomical certification. Grip/strap contacts are separate; human review pending.'}
(HERE/'audit.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf-8');print('AUDIT_ISSUES',issues,flush=True)
