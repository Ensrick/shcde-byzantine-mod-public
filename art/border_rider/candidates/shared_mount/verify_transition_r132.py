import bpy,sys,json,math
import numpy as np
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import transition_r132 as t
from bow_case_r122 import world_co
def main():
 rec=json.loads((t.O/'build_receipt.json').read_text());p=t.R/rec['candidate'];assert t.sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;rows=[]
 data=json.loads((t.W/'solved_motion.json').read_text());rig=bpy.data.objects[t.br.RIG];prior=None;steps=[]
 for i,row in enumerate(data['rows']):
  pose=t.br.Pose(rig).fk({n:Matrix(m) for n,m in row['basis'].items()})
  if prior:
   turns={n:math.degrees(pose.m[n].to_quaternion().rotation_difference(prior.m[n].to_quaternion()).angle) for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')}
   turns={n:min(v,360-v) for n,v in turns.items()};steps.append(dict(frame=i+1,turns=turns))
  prior=pose
 biggest=sorted(steps,key=lambda r:max(r['turns'].values()),reverse=True)[:8]
 print('## R132 max arm step',max(max(r['turns'].values()) for r in steps),flush=True)
 for f in (1,25,37,56,68,85):
  sc.frame_set(f)
  unexpected=[o.name for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and not(o.name.startswith('R132_') or o.name=='Male_Peasant_Arms')]
  strings={o.name:dict(bounds=[world_co(o).min(0).tolist(),world_co(o).max(0).tolist()],matrix=list(map(list,o.matrix_world))) for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and ('String' in o.name or 'Bow' in o.name)}
  rows.append(dict(frame=f,unexpected=unexpected,strings=strings))
 (t.W/'visibility_diagnostics.json').write_text(json.dumps(rows,indent=2))
 init={n:Matrix(m) for n,m in data['start_pose'].items()}
 rest=t.br.Pose(rig).fk({n:init[n] if n.startswith(('index_','middle_','ring_','pinky_','thumb_')) else Matrix.Identity(4) for n in init})
 cal={s:t.calibrate(rest,s) for s in 'lr'};samples=[];flags=[];static={}
 changed=('Warrior_Part_Upper','Male_Peasant_Arms','BR_Bow','Exact_String','BR_Spear','Sentinel_Alt_Round','Cloth','Chest_Clasp')
 sc.frame_set(1)
 for o in sc.objects:
  if o.type=='MESH' and not o.hide_render and not any(n in o.name for n in changed):static[o.name]=world_co(o)
 assert len(static)>=8
 for f in np.linspace(1,85,169):
  sc.frame_set(int(f),subframe=float(f-int(f)));pose=t.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
  unexpected=[o.name for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and not(o.name.startswith('R132_') or o.name=='Male_Peasant_Arms')]
  assert not unexpected,('Legacy visibility leaked',f,unexpected)
  m={s:t.metrics(pose,s,cal[s]) for s in 'lr'}
  for s in 'lr':
   if not(10<=m[s]['flex_deg']<=138.01 and m[s]['wrist_bend_deg']<=35.01 and abs(m[s]['wrist_twist_deg'])<=70.01 and m[s]['hinge_error_deg']<.12):flags.append(dict(frame=float(f),side=s,measure=m[s]))
  protected=max(float(np.linalg.norm(world_co(bpy.data.objects[n])-a,axis=1).max()) for n,a in static.items());assert protected<2e-6
  finger_error=max(float(np.abs(np.array(pose.basis()[n])-np.array(init[n])).max()) for n in init if n.startswith(('index_','middle_','ring_','pinky_','thumb_')));assert finger_error<2e-6
  samples.append(dict(frame=float(f),arms=m,protected_static_max_error_m=protected,finger_basis_error=finger_error))
 result=dict(candidate_sha256=rec['candidate_sha256'],sample_count=len(samples),samples=samples,protected_static_meshes=list(static),guard_flags=flags,max_arm_frame_step_deg=max(max(r['turns'].values()) for r in steps),largest_steps=biggest,visibility_leaks=0,original_sources_unchanged=t.sha(t.START)==rec['source_sha256'] and t.sha(t.NATIVE)==rec['native_end_sha256'],limitations='Art draft: fast recovery turn remains; cape rigidly carried, no new cloth simulation; no surface/containment proof, full facings/variants/export/runtime/in-game acceptance.',author_review='pending',installed=False)
 (t.O/'saved_audit.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
 print('## R132 reopened coverage',len(samples),'guard flags',len(flags),'static meshes',len(static),flush=True)
if __name__=='__main__':main()
