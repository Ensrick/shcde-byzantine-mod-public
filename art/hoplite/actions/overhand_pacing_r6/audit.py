"""Fresh saved-file preservation, whole-arm continuity and sampled equipment contacts."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
from b3_melee import face_clearance
BASE=HERE.parent/'overhand_pacing_r5/out/hoplite_overhand_pacing.blend'
# Reuse read-only fingerprint definitions without running the previous audit.
ref=HERE.parent/'single_thrust_r1/audit.py';ns={'__file__':str(ref)}
exec(compile(ref.read_text(encoding='utf-8').split('bpy.ops.wm.open_mainfile(filepath=str(BASE))')[0],str(ref),'exec'),ns)
protected=ns['protected']
bpy.ops.wm.open_mainfile(filepath=str(BASE));original=protected()
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_overhand_pacing.blend'));saved=protected()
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
for kind in ('overhand',):
 for pitch in ('level','up','down'):
  key=f'{kind}_{pitch}';a=bpy.data.actions[f'Hoplite_Overhand_{pitch}_R6'];b1.ac.play(ctx.rig,a)
  doc=json.loads((HERE/f'{key}.json').read_text(encoding='utf-8'));authored=next(iter(doc['actions'].values()))
  previous_doc=json.loads((HERE.parent/'overhand_pacing_r5'/f'{key}.json').read_text(encoding='utf-8'))
  previous_authored=next(iter(previous_doc['actions'].values()))
  assert doc['meta']['events_ticks']=={'contacts':[13],'loop':29}
  rows=[];start=None;prev=None
  ticks=int(a.frame_range[1]);sample_count=2*ticks+1
  assert ticks==29
  for i in range(sample_count):
   t=i/2;ctx.scene.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
   pose=b1.capture(ctx.rig);world={n:ctx.rig.pose.bones[n].matrix.to_quaternion() for n in b1.BODY}
   source_error=max(angle(pose[n][0],authored['rotation_quaternion'][n][i*2]) for n in b1.BODY)
   assert source_error<.02,('Saved action does not match authored pose; check slot',key,t,source_error)
   old_index=round((t if t<=13 else 13+(t-13)/2)*4)
   recovery_path_error=max(angle(pose[n][0],previous_authored['rotation_quaternion'][n][old_index]) for n in b1.BODY)
   assert recovery_path_error<.02,('R5 spatial path changed',key,t,recovery_path_error)
   assert max((pose[n][1]-Vector(previous_authored['location'][n][old_index])).length for n in previous_authored['location'])<1e-5
   ankles={s:ctx.rig.matrix_world@ctx.rig.pose.bones['foot_'+s].head for s in 'lr'};tip=ctx.props[b2.SPEAR].matrix_world@tiplocal
   if start is None:start={'pose':pose,'world':world,'ankles':ankles}
   pb=ctx.rig.pose.bones;upper=pb['lowerarm_r'].head-pb['upperarm_r'].head;lower=pb['hand_r'].head-pb['lowerarm_r'].head
   r={'tick':t,'authored_pose_error_deg':source_error,'r5_retimed_path_error_deg':recovery_path_error,'right_elbow_bend_deg':math.degrees(upper.angle(lower)),'right_wrist_swing_deg':b2.wrist_bend(ctx),'left_bind_relative_wrist_deg':b2.wrist_bend(ctx,'l'),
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
    b1.ac.play(ctx.rig,a)
   rows.append(r);prev={'pose':pose,'world':world,'tip':tip}
  summary={'samples':sample_count,'contact_samples':ticks+1,'right_elbow_bend_range_deg':[min(r['right_elbow_bend_deg'] for r in rows),max(r['right_elbow_bend_deg'] for r in rows)],'loop_orientation_deg':max(angle(start['pose'][n][0],pose[n][0]) for n in b1.BODY),
   'max_right_wrist_swing_deg':max(r['right_wrist_swing_deg'] for r in rows),'max_ankle_drift_mm':max(r['ankle_drift_mm'] for r in rows),
   'min_sole_ground_mm':min(min(r['sole_ground_mm']) for r in rows),'max_local_half_tick_step_deg':max(r.get('local_step_deg',0) for r in rows),
   'min_spear_ground_mm':min(r['spear_ground_mm'] for r in rows),
   'max_world_arm_half_tick_step_deg':max(r.get('world_arm_step_deg',0) for r in rows),
   'max_prop_contacts':{n:max(r['contacts'][n] for r in rows if 'contacts' in r) for n in ('spear_body','spear_shield','shield_body')},
   'max_forearm_cuirass_pairs':max(r.get('right_forearm_hand_cuirass_triangle_pairs',0) for r in rows),
   'min_face_clearance_mm':min(r['head_clearance']['face_mm'] for r in rows if 'head_clearance' in r)}
  if kind=='overhand':
   recovery=[r for r in rows if r['tick']>=13]
   summary['max_elbow_recovery_rise_mm']=max(0,max((b['elbow_world_m'][2]-a['elbow_world_m'][2])*1000 for a,b in zip(recovery,recovery[1:])))
   descending=False;secondary=0
   for a0,b0 in zip(recovery,recovery[1:]):
    dz=(b0['elbow_world_m'][2]-a0['elbow_world_m'][2])*1000
    if dz<-1:descending=True
    if descending:secondary=max(secondary,dz)
   summary['secondary_elbow_lift_mm']=secondary
   summary['initial_followthrough_lift_mm']=1000*(max(r['elbow_world_m'][2] for r in recovery)-recovery[0]['elbow_world_m'][2])
  motions[key]={'summary':summary,'rows':rows};print('AUDIT',key,summary,flush=True)
  if summary['max_right_wrist_swing_deg']>8 or summary['max_world_arm_half_tick_step_deg']>25 or any(summary['max_prop_contacts'].values()) or summary['max_forearm_cuirass_pairs'] or summary['min_sole_ground_mm']<-.5 or summary['min_spear_ground_mm']<-.5 or summary.get('secondary_elbow_lift_mm',0)>1 or summary['right_elbow_bend_range_deg'][1]>160:issues.append(key)
  ctx.detach()
report={'protected':checks,'counts':{k:len(v) for k,v in original.items()},'selection_counts':{'arms':{k:int(sum(v)) for k,v in masks.items()},'right_forearm_hand':int(sum(forearm_mask))},
 'motions':motions,'issues':issues,'status':'sampled gates pass' if not issues else 'needs correction',
 'coverage':'177 half-tick pose samples and 90 integer-tick triangle checks over three retimed overhead actions. Actual whole-arm rotation continuity and source-scale preservation. Not swept collision, cloth simulation or complete anatomical certification. Grip/strap contacts are separate; human review pending.'}
(HERE/'audit.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf-8');print('AUDIT_ISSUES',issues,flush=True)
if issues:raise SystemExit(1)
