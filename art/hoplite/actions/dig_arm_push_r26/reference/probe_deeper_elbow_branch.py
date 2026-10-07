"""R26 narrow alternative elbow swivels for deep held-torso insertion."""
import bpy,json,time,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent
prefix=(HERE/'search_stationary_arm_push.py').read_text().split('passes=[]; geometric=[]; errors=[]')[0]
prefix=prefix.replace("'stationary_arm_push_endpoint.blend'","'deep_stationary_arm_push_endpoint.blend'")
prefix=prefix.replace('range(-180,180,3)','[q/2 for q in range(-360,360)]').replace('margin<1','margin<0.5')
prefix=prefix.replace("m['source_elbow_drop_m']>=.20","m['source_elbow_drop_m']>=.18")
prefix=prefix.replace('bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)','None')
exec(compile(prefix,str(HERE/'search_stationary_arm_push.py'),'exec'),globals())
import validate_cycle as checks
b={'lean':0,'drop':0,'forward':0,'shift':0,'turn':0,'shoulder_l':30,'shoulder_r':15,'shoulder_drop_l':25,'shoulder_drop_r':0}
targets=[];attempts=[];started=time.monotonic()
for x,y,z in [(.20,-.84,-.06),(.20,-.85,-.06),(.23,-.84,-.06),(.20,-.83,-.06),(.20,-.84,-.08),(.23,-.83,-.08)]:
 d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
 p={**b,'pitch':55,'yaw':15,'roll':10,'tip':Vector((x,y,z))};T=d.tool_from_tip(p);H={s:T@d.G[s] for s in 'lr'}
 rs=[q for q in candidates('r',S['r'],H['r'],True) if q[3]['supination']<0]
 interval=slide_entry(S['l'],H['l'].translation,-T.to_3x3().col[2])
 if not rs or not interval:continue
 solver.clearance=d.clearance_factory()
 rs.sort(key=lambda q:-solver.clearance('r',S['r'],q[1],H['r'].translation)['torso'])
 lo,hi=interval
 for rc in rs[:24]:
  if time.monotonic()-started>55:break
  for extra in (.003,.013,.023):
   sl=lo+extra
   try:row=trial(p,T,S,sl,[rc])
   except Exception:row=None
   if not row:d.body(b,legs=False);continue
   torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
   mesh={}
   for s in 'lr':
    arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
    mesh[s]={n:checks.overlap_report(arm,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]}
   attempts.append({'tip':list(p['tip']),'slide_l':sl,'right_elbow':row['arms']['r']['elbow'],'right_supination':row['arms']['r']['supination'],'right_cuirass_crossings':mesh['r']['cuirass']['crossing'],'left_cuirass_crossings':mesh['l']['cuirass']['crossing']})
   if any(v for s in mesh.values() for pair in s.values() for k,v in pair.items() if k in ('crossing','coplanar_overlap','touching')):
    d.body(b,legs=False)
    if mesh['r']['cuirass']['crossing']:break
    continue
   row['left_geometric_slide_lower_bound_m']=lo;row['distal_mesh_pairs']=mesh
   row['minimum_slide_scope']='Target-specific exact sphere entry plus3mm; alternative native elbow branch original bounds/lengths checked; not global minimum.'
   bpy.ops.wm.save_as_mainfile(filepath=str(ACTION/'out'/'deep_stationary_arm_push_endpoint.blend'),compress=True)
   targets.append(row);print('DEEP_BRANCH_PASS',json.dumps(row),flush=True);break
  if targets:break
 if targets or time.monotonic()-started>55:break
out={'scope':'Isolated native alternative elbow branch; exact held root/spine and same shoulders/p55yaw15roll10. Right grasp fixed; left conditional slide preserves rotation/fingers. Distal evaluated skin/sleeve mesh checked, no connected-motion or pixel approval.',
 'seconds':time.monotonic()-started,'targets':targets,'attempt_count':len(attempts),'best_failed_attempts':sorted(attempts,key=lambda a:a['right_cuirass_crossings'])[:8]}
(HERE/'deep_stationary_push_target.json').write_text(json.dumps(out,indent=2));print('DEEP_BRANCH_DONE',len(targets),len(attempts),time.monotonic()-started,flush=True)
