"""Coupled bounded forearm pronation aligns actual blade with its head trajectory."""
import bpy,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools')];import anim_cookbook as ac,geometry,migrate_e
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_p.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects[b['weapon']];name=b['profile']['names']['ForearmRoll'];roll=rig.pose.bones[name];rot=[];loc=[];initial=[];offset=None
for j in range(129):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();r=roll.rotation_euler.y;frame=(rig.matrix_world@roll.matrix)@Matrix.Rotation(-r,4,'Y');rot.append(np.array(frame.to_3x3()));loc.append(np.array(frame.translation));initial.append(r)
 if offset is None:offset=(rig.matrix_world@roll.matrix).inverted()@weapon.matrix_world
rot=np.array(rot);loc=np.array(loc);initial=np.array(initial);hp=np.array(offset@Vector((0,.20,.55)));nv=np.array(offset.to_3x3()@Vector((1,0,0)));indices=np.arange(52,85);plane=np.arange(54,73)
def motion(r):
 c=np.cos(r);s=np.sin(r)
 def turn(v):return np.stack([c*v[0]+s*v[2],np.full(len(r),v[1]),-s*v[0]+c*v[2]],axis=1)
 h=loc+np.einsum('nij,nj->ni',rot,turn(hp));n=np.einsum('nij,nj->ni',rot,turn(nv));return h,n
h0,n0=motion(initial)
def residual(x):
 r=initial.copy();r[indices]=x;h,n=motion(r);v=(h[2:]-h[:-2])*30;speed=np.linalg.norm(v,axis=1);base=np.linalg.norm((h0[2:]-h0[:-2])*30,axis=1);p=np.sum(n[plane]*v[plane-1],axis=1)
 return np.r_[p,5*(r[2:]-2*r[1:-1]+r[:-2]),.3*(r[1:]-r[:-1]),.1*(r-initial),.2*(speed[plane-1]-base[plane-1]),(h-h0).ravel()]
x=initial[indices].copy();lam=.01;lo=-math.radians(88);hi=math.radians(88)
for iteration in range(70):
 r=residual(x);cost=r@r;jac=np.column_stack([(residual(x+np.eye(len(x))[i]*1e-5)-r)/1e-5 for i in range(len(x))]);h=jac.T@jac;step=np.linalg.solve(h+np.diag(np.maximum(np.diag(h),1))*lam,-jac.T@r);y=np.clip(x+step,lo,hi);nr=residual(y)
 if nr@nr<cost:x=y;lam=max(1e-6,lam*.5)
 else:lam=min(1e7,lam*5)
final=initial.copy();final[indices]=x;keys={(fc.data_path,fc.array_index):[v for p in fc.keyframe_points for v in [float(p.co.x),float(p.co.y)]] for fc in rig.animation_data.action.fcurves};keys[(f'pose.bones["{name}"].rotation_euler',1)]=[v for j,r in enumerate(final) for v in [j/2,float(r)]];ac.play(rig,ac.write_keys('Varangian overhead Q trajectory-aligned native forearm',rig,keys));rows=[];last=None;fail=[]
for j in range(129):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();g=geometry.elbow_report(rig)
 try:migrate_e.validate(rig,b['profile'],g)
 except ValueError as e:fail.append({'frame':f,'error':str(e)})
 qs={p.name:p.matrix.to_quaternion() for p in rig.pose.bones};step=max(math.degrees(2*math.acos(min(1,abs(last[n].normalized().dot(q.normalized()))))) for n,q in qs.items()) if last else 0;last=qs;rows.append({'frame':f,'roll_deg':math.degrees(final[j]),'geometry':g,'max_step_deg':step,'head':list(weapon.matrix_world@Vector((0,.20,.55))),'normal':list((weapon.matrix_world.to_3x3()@Vector((1,0,0))).normalized())})
sc.frame_set(0);bpy.context.view_layer.update();C=O/'candidate_q.blend';assert not C.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True);h,n=motion(final);vel=(h[2:]-h[:-2])*30;fractions=np.abs(np.sum(n[plane]*vel[plane-1],axis=1))/np.maximum(.1,np.linalg.norm(vel[plane-1],axis=1));(O/'edge_tune_q.json').write_text(json.dumps({'candidate_sha256':sha(C),'failures':fail,'maximum_half_frame_step_deg':max(r['max_step_deg'] for r in rows),'delivery_plane_fractions':list(fractions),'delivery_peak_speed_m_s':float(max(np.linalg.norm(vel[plane-1],axis=1))),'rows':rows,'limits':'Bounded native forearm pronation only. Original local wrists/fingers, shoulder/hinge/body/feet motion and rigid grip preserved; physics/clothing layers unverified.'},indent=2)+'\n');b.update(candidate=C.name,candidate_sha256=sha(C));(O/'build_receipt_q.json').write_text(json.dumps(b,indent=2)+'\n');print('EDGE_Q_NATIVE',max(r['max_step_deg'] for r in rows),float(max(fractions)),fail,flush=True)
