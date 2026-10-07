"""Narrow R26 deeper insertion, immutable torso/shoulders and wrist limits."""
import json,time,math,bpy
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent
# Reuse only definitions; do not run or overwrite the earlier search/receipt.
prefix=(HERE/'search_stationary_arm_push.py').read_text().split('passes=[]; geometric=[]; errors=[]')[0]
prefix=prefix.replace("'stationary_arm_push_endpoint.blend'","'deep_stationary_arm_push_endpoint.blend'")
prefix=prefix.replace('range(-180,180,3)','[q/2 for q in range(-360,360)]').replace('margin<1','margin<0')
prefix=prefix.replace("m['source_elbow_drop_m']>=.20","m['source_elbow_drop_m']>=.18")
prefix=prefix.replace('bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)','None')
exec(compile(prefix,str(HERE/'search_stationary_arm_push.py'),'exec'),globals())
import validate_cycle as checks
b={'lean':0,'drop':0,'forward':0,'shift':0,'turn':0,'shoulder_l':30,'shoulder_r':15,'shoulder_drop_l':25,'shoulder_drop_r':0}
targets=[];fails=[];tested=0;started=time.monotonic()
for z in (-.06,-.08):
 for x in (.20,.19,.21):
  for y in (-.85,-.84):
   if time.monotonic()-started>55:break
   tested+=1;d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
   p={**b,'pitch':55,'yaw':15,'roll':10,'tip':Vector((x,y,z))};T=d.tool_from_tip(p);H={s:T@d.G[s] for s in 'lr'}
   rs=[q for q in candidates('r',S['r'],H['r'],True) if q[3]['supination']<0]
   if not rs:
    best=None
    try:
     C,rad,u=solver._circle('r',S['r'],H['r'].translation);v=d.base_E['r']-C;v=(v-u*v.dot(u)).normalized();ww=u.cross(v).normalized()
     for phi in [q/4 for q in range(-720,720)]:
      E=C+rad*(v*math.cos(math.radians(phi))+ww*math.sin(math.radians(phi)));m=metrics(S['r'],E,H['r'].translation)
      if not(abs(m['side_m'])<=.12 and m['front_m']>=.14 and m['down_m']>=.10):continue
      a=wrist_decomp('r',S['r'],E,H['r'].translation,H['r'].to_3x3(),solver.axes['r'],T.to_3x3().col[2])
      margin=min(min(a[n]-solver.bounds['r'][n][0],solver.bounds['r'][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
      if not best or margin>best['margin_deg']:best={'margin_deg':margin,'angles':a,'right_workspace':m}
    except ValueError as ex:best={'reason':str(ex)}
    fails.append({'tip':list(p['tip']),'reason':'no_right_workspace_wrist_branch','closest':best});continue
   interval=slide_entry(S['l'],H['l'].translation,-T.to_3x3().col[2])
   if not interval:fails.append({'tip':list(p['tip']),'reason':'no_left_shaft_ray_reach'});continue
   lo,hi=interval
   for q in range(0,40):
    if time.monotonic()-started>55:break
    sl=lo+.0005+q*.001
    if sl>min(.45,hi-.0005):break
    try:row=trial(p,T,S,sl,rs)
    except Exception as ex:row=None
    if not row:d.body(b,legs=False);continue
    row['left_geometric_slide_lower_bound_m']=lo
    rig=d.rig;torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
    mesh={}
    for s in 'lr':
     arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
     mesh[s]={n:checks.overlap_report(arm,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]}
    row['distal_mesh_pairs']=mesh
    if any(v for s in mesh.values() for pair in s.values() for k,v in pair.items() if k in ('crossing','coplanar_overlap','touching')):
     fails.append({'tip':list(p['tip']),'slide_l':sl,'reason':'evaluated_distal_contact','mesh':mesh});d.body(b,legs=False)
     if any(v for pair in mesh['r'].values() for k,v in pair.items() if k in ('crossing','coplanar_overlap','touching')):break
     continue
    row['minimum_slide_scope']='1mm numerical scan from exact geometric ray/sphere reach entry at this fixed body/tool target; wrist-safe centreline and native mesh checked, not global minimum.'
    bpy.ops.wm.save_as_mainfile(filepath=str(ACTION/'out'/'deep_stationary_arm_push_endpoint.blend'),compress=True)
    targets.append(row);print('DEEP_STATIONARY_PASS',json.dumps(row),flush=True);break
   if targets:break
  if targets:break
 if targets:break
out={'scope':'Isolated deeper arm-push target only; source torso exactly held, fixed right complete p14 grasp; conditional left slide preserves orientation/fingers. Original bounds/lengths and distal evaluated mesh checked. No connected-motion/pixel approval.',
 'tested':tested,'seconds':time.monotonic()-started,'targets':targets,'fails':fails[:10]}
(HERE/'deep_stationary_push_target.json').write_text(json.dumps(out,indent=2));print('DEEP_SEARCH_DONE',len(targets),tested,time.monotonic()-started,flush=True)
