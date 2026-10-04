"""R81: forward throwing step and untwisted empty-arm follow-through."""
import bpy,json,hashlib,sys,math,importlib.util
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
OUT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r81');OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate')]
import common as h
spec=importlib.util.spec_from_file_location('r81_legs',REPO/'art/hoplite/actions/b6_rest_relaxed/build.py');legs=importlib.util.module_from_spec(spec);spec.loader.exec_module(legs)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_lean_throw_r80/manifest.json').read_text());assert sha(bpy.data.filepath)==source['sha256']
rig=bpy.data.objects[source['rig']];scene=bpy.context.scene;ps=rig.pose.bones;action=bpy.data.actions[source['action']]
ctx=SimpleNamespace(rig=rig,scene=scene);samples=[]
for f in range(1,98):
 h.c.ac.play(rig,action);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'mat':{n:p.matrix.copy() for n,p in ps.items()},'feet':{s:(rig.matrix_world@ps['foot_'+s].head).copy() for s in 'lr'}})
rest=h.b2.arm_rest(rig,'r');socket=Matrix(source['overhand_socket_hand_local']);inv=rig.matrix_world.inverted()
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']}
changed={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r')}
changed.add('pose.bones["root"].location')
protected={(c.data_path,c.array_index):[float(v) for p in c.keyframe_points for v in p.co] for c in h.c.ac.channelbag(action).fcurves if c.data_path not in changed}
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def chest(mat):return mat['spine_03'].to_3x3().normalized()
def arm_profile(sample):
 mats=sample['mat'];up=mats['upperarm_r'].to_3x3().normalized();lo=mats['lowerarm_r'].to_3x3().normalized();hand=mats['hand_r'].to_3x3().normalized()
 hinge=up@rest['up_local'].col[1]
 signed=math.atan2(up.col[1].cross(lo.col[1]).dot(hinge),up.col[1].dot(lo.col[1]))
 residual=Matrix((rest['C'].T@h.b2._np(lo.inverted()@hand)).tolist()).to_quaternion()
 lo0=h.b2._basis(lo.col[1],hinge)@rest['lo_local'].transposed()
 twist=(lo0.inverted()@lo).to_quaternion()
 return {'upper':(chest(mats).inverted()@up).to_quaternion(),'bend':signed,'wrist':residual,'forearm_twist':twist}
release_profile=arm_profile(samples[57]);carry_profile=arm_profile(samples[0])
rel_up=chest(samples[57]['mat'])@release_profile['upper'].to_matrix()
# Minimum swing of the released upper arm, with no added axial roll.
down_direction=Vector((-.23,-.38,-.90)).normalized()
down_up=rel_up.col[1].rotation_difference(down_direction).to_matrix()@rel_up
down_profile={'upper':(chest(samples[57]['mat']).inverted()@down_up).to_quaternion(),'bend':math.radians(40),'wrist':Quaternion((1,0,0,0)),'forearm_twist':Quaternion((1,0,0,0))}
def empty_arm(f):
 if f<=75:a,b,t=release_profile,down_profile,smooth((f-58)/17)
 else:a,b,t=down_profile,carry_profile,smooth((f-75)/22)
 up=ps['spine_03'].matrix.to_3x3().normalized()@a['upper'].slerp(b['upper'],t).to_matrix()
 bend=a['bend']+(b['bend']-a['bend'])*t
 hinge=(up@rest['up_local'].col[1]).normalized()
 lower_axis=Quaternion(hinge,bend)@up.col[1]
 lo=h.b2._basis(lower_axis,hinge)@rest['lo_local'].transposed()@a['forearm_twist'].slerp(b['forearm_twist'],t).to_matrix()
 # Residual wrist is independent of a nonexistent held shaft after release.
 wrist=a['wrist'].slerp(b['wrist'],t)
 hand=lo@Matrix(rest['C'].tolist())@wrist.to_matrix()
 h.b2.apply_arm(ctx,'r',{'r_up':h.b2._np(up),'r_lo':h.b2._np(lo),'hand_rot':h.b2._np(hand)})
 return {'phase':'minimum-swing follow-through' if f<=75 else 'hinged arm recovery','elbow_flex_deg':math.degrees(bend)}
footrot={s:samples[0]['mat']['foot_'+s].to_quaternion() for s in 'lr'}
basefeet=samples[0]['feet'];backfeet=samples[37]['feet'];forward=basefeet['r']+Vector((0,-.10,0))
rows=[];keys={};last={};release=None;aim=Vector(source['trajectory']);jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear()
for f in range(1,98):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update();leg_errors={};targets={}
 if 38<f<97:
  drive=smooth((f-38)/18) if f<=74 else 1-smooth((f-74)/23)
  ps['root'].location+=inv.to_3x3()@Vector((0,-.07*drive,0));bpy.context.view_layer.update()
  for side in 'lr':
   target=basefeet[side].copy()
   if side=='r':
    if f<=56:
     t=(f-38)/18;target=backfeet['r'].lerp(forward,smooth(t));target.z+=.075*math.sin(math.pi*t)**2
    elif f<=74:target=forward.copy()
    else:
     t=(f-74)/23;target=forward.lerp(basefeet['r'],smooth(t));target.z+=.045*math.sin(math.pi*t)**2
   targets[side]=list(target)
   solve_target=target.copy()
   for iteration in range(4):
    leg_errors[side]=legs.solve_leg_hinge(ctx,side,solve_target,footrot[side],Vector((0,-1,.15)))
    for n in h.c.b1.LEGS[side]:ps[n].location=samples[f-1]['basis'][n][1];ps[n].scale=samples[f-1]['basis'][n][2]
    bpy.context.view_layer.update()
    miss=target-rig.matrix_world@ps['foot_'+side].head
    if miss.length<1e-6:break
    solve_target+=miss
   assert miss.length<1e-5,(f,side,'foot target miss',miss.length)
  assert max(leg_errors.values())<.002,(f,leg_errors)
 metrics={'phase':'preserved held-arm pose'}
 if 58<f<97:metrics=empty_arm(f)
 for n,q in source['fingers'].items():ps[n].rotation_quaternion=Quaternion(q)
 bpy.context.view_layer.update();palm=rig.matrix_world@ps['hand_r'].matrix@socket
 if f<58:jav.matrix_world=palm
 else:
  if release is None:release=palm.copy()
  flight=release.copy();dt=(f-58)/40;flight.translation+=aim*(4*dt)+Vector((0,0,-.5*9.81*dt*dt));jav.matrix_world=flight
 jav.hide_render=f>=62
 for prop in ('location','rotation_quaternion','scale','hide_render'):jav.keyframe_insert(prop,frame=f)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'leg_targets':targets,'leg_reach_errors_m':leg_errors,'right_arm':metrics})
keys.update(protected)
# Preserve the exact entire approved windup and endpoints without normalization drift.
for c in h.c.ac.channelbag(action).fcurves:
 if c.data_path in changed:
  vals=keys[(c.data_path,c.array_index)]
  for p in c.keyframe_points:
   f=int(p.co.x)
   if f<=38 or f==97:vals[(f-1)*2+1]=float(p.co.y)
new=h.c.ac.write_keys('Vanguard_R81_Forward_Step_Untwisted_Throw',rig,keys);h.c.ac.play(rig,new);scene.frame_set(58);bpy.context.view_layer.update()
out=OUT/'vanguard_step_followthrough_r81.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==sig for n,sig in geometry.items())
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers','overhand_socket_hand_local')}
m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],action=new.name,geometry=geometry,rows=rows,raw_render_root=str(OUT),status='Forward-step and shoulder correction candidate; checks and review pending',author_review='pending',installed_in_game=False,pending=['Complete multi-angle review','Author approval before export'],changed_curve_paths=sorted(changed),protected_curve_count=len(protected))
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R81 forward-step follow-through saved',flush=True)
