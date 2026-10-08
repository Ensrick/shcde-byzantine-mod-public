"""R29 bounded static buried-finish diagnostics, stopped after parent handoff.

The retained first batches are out/probe_insertion_initial.json,
out/probe_insertion_direct_wrist_gate.json and
out/probe_insertion_c_axis_wrist_gate.json. The final lighter-body batch
in out/probe_insertion_results.json is diagnostic failure evidence, not a fit.
The separately saved exact-C translation fallback is reproduced by
out/probe_insertion_fallback.py and inspected in its matching JSON.
No source-axis motion path, animation or visible body quality is approved here.
"""
from pathlib import Path
import json,time,math,hashlib,itertools
action=Path(__file__).resolve().parent.parent
exec((action.parent/'dig_end_pose_r28/reference/lockout_probe.py').read_text().split('# The initial exact-span seed')[0].replace("not(-.23<=q.dot(SIDE)<=-.09)","abs(q.dot(SIDE))>.25").replace('if margin<.15','if margin<.05'),globals())
old=json.loads((ACTION.parent/'dig_end_pose_r28/out/probe_clear_sleeve_C.json').read_text());base=old['params'];oldE={s:Vector(old['arms'][s]['elbow']) for s in 'lr'};records=[];answer=None;started=time.monotonic()
tests=[('c_axis',45,15,roll,.08,12,.06,16,rd,-.02) for rd in (-1,-2,-3) for roll in (20,22,25)]
def right_diagnostic(S,H,T):
 try:C,r,u=solver._circle('r',S,H.translation)
 except ValueError:return {'gate':'native_reach'}
 g=(DOWN-u*DOWN.dot(u)).normalized();w=u.cross(g).normalized();rows=[];safe=0;downsafe=0
 for deg in range(-180,180):
  E=C+r*(g*math.cos(math.radians(deg))+w*math.sin(math.radians(deg)));a,m=angles('r',S,E,H,T);projection=(E-C).dot(g)
  if m>=.15:safe+=1;downsafe+=int(projection>=.004)
  if projection>=.004:rows.append((m,a,vec(E),projection))
 q=max(rows,key=lambda q:q[0]) if rows else None
 return {'wrist_safe_circle_count':safe,'downward_wrist_safe_count':downsafe,'best_down_margin_deg':None if q is None else q[0],'best_down_angles':None if q is None else q[1],'best_down_elbow':None if q is None else q[2],'best_down_projection_m':None if q is None else q[3]}
for mode,pitch,yaw,roll,depth,lean,drop,rp,rd,fwd in tests:
 if time.monotonic()-started>55:break
 b={n:base[n] for n in ('lean','drop','forward','shift','turn','shoulder_l','shoulder_drop_l','shoulder_r','shoulder_drop_r')};b.update(lean=lean,drop=drop,forward=fwd,shoulder_r=rp,shoulder_drop_r=rd);d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};p={'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((0,0,0))};rot=d.tool_from_tip(p).to_3x3();shaft=rot.col[2].normalized();origin=d.TIP0 if mode=='source_axis' else Vector(base['tip']);p['tip']=origin+shaft*((origin.z+depth)/(-shaft.z));T=d.tool_from_tip(p);H={'r':T@d.G['r'],'l':T@d.G['l']};iv=slide_interval(S['l'],H['l'].translation,-shaft);row={'mode':mode,'params':{**b,**{n:vec(v) if isinstance(v,Vector) else v for n,v in p.items()}},'right_span_m':(H['r'].translation-S['r']).length,'right_max_native_span_m':sum(solver.lengths['r']),'left_geometric_slide_min_m':None if iv is None else iv[0]};records.append(row)
 rs=circle_candidates('r',S['r'],H['r'],T);rs=[c for c in rs if 8<=c[2]['elbow_flexion']<=25.001]
 if not rs:row['gate']='right_reach_or_original_wrist_or_down_pole';row['right_circle']=right_diagnostic(S['r'],H['r'],T);continue
 if not iv or iv[0]>.42:row['gate']='left_geometric_reach';continue
 rs.sort(key=lambda c:(c[1]-oldE['r']).length)
 for slide in sorted(set([max(base['slide_l'],iv[0]+.006),iv[0]+.012,.38,.40,.42])):
  if slide<iv[0]+.0003 or slide>min(.42,iv[1]-.001):continue
  Gl=d.G['l'].copy();Gl.translation.z-=slide;H['l']=T@Gl;ls=circle_candidates('l',S['l'],H['l'],T);ls.sort(key=lambda c:(c[1]-oldE['l']).length)
  if not ls:row['gate']='left_original_wrist';continue
  for rc,lc in itertools.product(rs[:3],ls[:2]):
   if time.monotonic()-started>55:break
   chosen={'r':rc,'l':lc};d.body(b,legs=True);solver.previous_applied_twist={};arms={}
   try:
    for s in 'lr':
     solver.apply(s,H[s],chosen[s][1]);Sa=(W@pb['upperarm_'+s].matrix).translation;Ea=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix;a,margin=angles(s,Sa,Ea,Ha,T);C,r,u=solver._circle(s,Sa,Ha.translation);g=(DOWN-u*DOWN.dot(u)).normalized();a.update({'shoulder':vec(Sa),'elbow':vec(Ea),'wrist':vec(Ha.translation),'wrist_margin_deg':margin,'elbow_gravity_projection_m':(Ea-C).dot(g),'elbow_circle_radius_m':r});arms[s]=a
   except ValueError:continue
   d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.view_layer.update();torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig);mesh={};skin={}
   for s in 'lr':
    ar=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True);sk=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,s,distal=True);mesh[s]={n:checks.overlap_report(ar,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]};skin[s]={n:skin_ids(s,sk,o) for n,o in [('cuirass',torso),('shield',shield)]}
   row.update({'slide_l':slide,'arms':arms,'scoped_mesh_pairs':mesh,'skin_crossings':skin})
   if any(mesh[s][n]['crossing'] for s in 'lr' for n in ('cuirass','shield')):row['gate']='actual_skin_or_sleeve_crossing';continue
   pose={n:pb[n].matrix_basis.copy() for n in d.BASE};E=Vector(arms['r']['elbow']);Sa=Vector(arms['r']['shoulder']);q=E-Sa;chord=p['tip']-d.TIP0;axial=chord.dot(shaft);transverse=(chord-shaft*axial).length
   result={'mode':mode,'params':{**row['params'],'slide_l':slide},'arms':arms,'right_workspace':{'front_m':q.dot(FRONT),'below_shoulder_m':-q.z,'side_m':q.dot(SIDE),'source_elbow_drop_m':SOURCE['r']['lowerarm'].z-E.z},'source_tip':vec(d.TIP0),'source_to_finish_chord':vec(chord),'source_to_finish_final_axis_m':axial,'source_to_finish_transverse_final_axis_m':transverse,'nominal_tip_depth_m':-p['tip'].z,'scoped_mesh_pairs':mesh,'skin_crossings':skin,'full_contact_errors':{s:checks.matrix_error(W@pb['hand_'+s].matrix,H[s]) for s in 'lr'},'original_bounds':solver.bounds}
   for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
   for n,M in pose.items():pb[n].matrix_basis=M
   bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;d.shovel.matrix_world=T;bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;path=ACTION/'out/probe_insertion.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);result.update({'scene':path.relative_to(REPO).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'basis':{n:[list(r) for r in pb[n].matrix_basis] for n in d.BASE},'shovel_world':[list(r) for r in T],'shield_world':[list(r) for r in d.shield.matrix_world]});answer=result;(ACTION/'out/probe_insertion.json').write_text(json.dumps(result,indent=2));print('R29_INSERTION_PASS',json.dumps({n:result[n] for n in ('mode','params','arms','scoped_mesh_pairs','source_to_finish_transverse_final_axis_m')}),flush=True);break
  if answer:break
 if answer:break
receipt={'scope':'R29 static only, original p14 fingers/rest/full RH grasp; LH axial travel only with unchanged local orientation. Original wrist/elbow caps. Combined skin+sleeves versus cuirass/shield must be clear. A static pair cannot establish a motion path. Source-axis chord is tested separately from C-axis extension.','seconds':time.monotonic()-started,'pass':bool(answer),'target':None if answer is None else {n:v for n,v in answer.items() if n not in ('basis','shovel_world','shield_world')},'trials':records}
(ACTION/'out/probe_insertion_results.json').write_text(json.dumps(receipt,indent=2));print('R29_INSERTION_DONE',json.dumps({'seconds':receipt['seconds'],'trials':len(records),'pass':bool(answer)}),flush=True)
