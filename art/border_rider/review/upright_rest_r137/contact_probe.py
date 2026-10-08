"""Lift to upright rest on the unchanged, guarded native R136 seated rider."""
import bpy,sys,json,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/border_rider/review/equipment_idle_r136')]
import arm as fitting, victory_r52 as reference, verify_rear_draw_r124 as protection
import propagate as geom
jab=reference.jab
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src_rec=json.loads((R/'art/border_rider/review/equipment_idle_r136/spear_relaxed_native_receipt.json').read_text())
source=R/src_rec['candidate'];assert sha(source)==src_rec['candidate_sha256']
assert Path(bpy.data.filepath).resolve()==source.resolve()
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];sc.frame_set(1)
before=protection.inventory();native_actions=geom.actions()
finger0={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))};assert len(finger0)==40
arm=fitting.Arm(rig,reference.SETUP,reference.SOCKET,reference.CAL)
initial=jab.controls_vector(rig,reference.SETUP);parent=jab.build.matrices(rig,[arm.parent])[arm.parent]
end,fit=arm.solve_salute((-.40,-.51,1.99),(0,-.04,1),parent,initial,Vector((-1,0,0)))
assert fit['shaft_angle_deg']<1 and fit['hinge_guide_deg']<35 and fit['target_error_m']<.04,fit
assert np.all(initial>=arm.lo) and np.all(initial<=arm.hi)
mid=np.array(json.loads((O/'middle_probe_receipt.json').read_text())['keys'][0]['controls'])
late=np.array(json.loads((O/'safe_late_probe_receipt.json').read_text())['keys'][0]['controls'])
knots=np.array([0,.4,.7,1.]);values=np.array([initial,mid,late,end]);slopes=np.zeros_like(values)
for j in (1,2):
 h0=knots[j]-knots[j-1];h1=knots[j+1]-knots[j]
 a=(values[j]-values[j-1])/h0;b=(values[j+1]-values[j])/h1;same=a*b>0
 w0=2*h1+h0;w1=h1+2*h0
 slopes[j,same]=(w0+w1)/(w0/a[same]+w1/b[same])
def curve(t):
 j=min(2,max(0,int(np.searchsorted(knots,t,side='right')-1)));h=knots[j+1]-knots[j];u=(t-knots[j])/h
 y0,y1=values[j:j+2];m0,m1=slopes[j:j+2]
 return (2*u**3-3*u**2+1)*y0+(-2*u**3+3*u**2)*y1+(u**3-2*u**2+u)*m0*h+(u**3-u**2)*m1*h
print('## R137 endpoint',json.dumps(fit),flush=True)
sequence=[]
for frame in range(1,321):
 sc.frame_set(frame)
 sequence.append(({b.name:b.matrix_basis.copy() for b in rig.pose.bones},{b.name:b.matrix_basis.copy() for b in horse.pose.bones}))
socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['BR_Spear'].matrix_world
lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r'),('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]}
controls=set(reference.SETUP['controls'].values());changed=controls|{'upperarm_r','lowerarm_r','hand_r'}|{b.name for b in rig.pose.bones if 'twist' in b.name and b.name.endswith('_r')}
for a in bpy.data.actions:a.use_fake_user=True
# Fit actual palm and shaft paths, instead of assuming interpolated control
# angles produce the intended world-space clearance arc.
key_p=np.array([arm.features(initial,parent)[1],(-.49,-.65,1.79),(-.43,-.695,2.022),fit['grip']],float)
key_d=np.array([arm.features(initial,parent)[2],(.25,-.70,.668),(.10,-.16,.982),fit['shaft']],float)
def target_curve(t,rows):
 j=min(2,max(0,int(np.searchsorted(knots,t,side='right')-1)));h=knots[j+1]-knots[j];u=(t-knots[j])/h
 # C1 Hermite, restrained central tangents and zero endpoint speeds.
 tangents=np.zeros_like(rows)
 for k in (1,2):tangents[k]=(rows[k+1]-rows[k-1])/(knots[k+1]-knots[k-1])*.65
 return (2*u**3-3*u**2+1)*rows[j]+(-2*u**3+3*u**2)*rows[j+1]+(u**3-2*u**2+u)*tangents[j]*h+(u**3-u**2)*tangents[j+1]*h

out=[]
for kind,N in [('lift',45),('relaxed',320)]:
 for ob in (rig,horse):ob.animation_data.action=bpy.data.actions.new('R137_'+kind+'_'+ob.name)
 samples=[]
 for i in range(N+1):
  phase=i if kind=='lift' else (i+45)%320
  basis,horse_basis=sequence[phase%320];sc.frame_set(i+1)
  for b in rig.pose.bones:b.matrix_basis=basis[b.name]
  for b in horse.pose.bones:b.matrix_basis=horse_basis[b.name]
  t=i/N if kind=='lift' else 1.;w=t*t*t*(10+t*(-15+6*t))
  x=curve(t)
  if kind=='lift' and 0<i<N:
   parent_now=jab.build.matrices(rig,[arm.parent])[arm.parent]
   target=target_curve(t,key_p);direction=Vector(target_curve(t,key_d)).normalized()
   x,rep=arm.solve_salute(target,direction,parent_now,x,Vector((-1,0,0)))
   print('## lifted fit',i,rep['target_error_m'],rep['shaft_angle_deg'],flush=True)
   assert rep['target_error_m']<.05 and rep['shaft_angle_deg']<2,(i,rep)
  arm.apply(x)
  for b in [*rig.pose.bones,*horse.pose.bones]:
   for prop in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):b.keyframe_insert(prop,frame=i+1)
  samples.append(dict(frame=i+1,source_phase=phase%320+1,controls=x.tolist()))
 for ob in (rig,horse):
  for fc in ob.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 sc.frame_start=1;sc.frame_end=N+1;sc.render.fps=30;sc.render.fps_base=1
 audit=[]
 for f in np.arange(1,N+1.1,.5):
  sc.frame_set(int(f),subframe=float(f%1))
  jab.r.controls.validate_structure(rig,reference.SETUP)
  finger=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)).max()) for n,m in finger0.items())
  gap=float(np.abs(np.array(bpy.data.objects['BR_Spear'].matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@socket)).max())
  limb=max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-l) for (a,b),l in lengths.items())
  assert finger<5e-6 and gap<5e-6 and limb<5e-6,(kind,f,finger,gap,limb)
  axis=bpy.data.objects['BR_Spear'].matrix_world.to_3x3().col[2].normalized()
  st=geom.tree(bpy.data.objects['BR_Spear'])
  contacts={n:len(st.overlap(geom.tree(bpy.data.objects[n]))) for n in ('Warrior_Part_Upper_R44_Live','Kenchoo_Body_CC0_Gaits_PROOF','R133_VikingShieldWood','BR_Quiver') if n in bpy.data.objects}
  if any(contacts.values()):
   q=geom.world(bpy.data.objects['BR_Quiver']);sp=geom.world(bpy.data.objects['BR_Spear'])
   print('## geometry bounds',kind,float(f),'quiver',q.min(0).tolist(),q.max(0).tolist(),'spear',sp.min(0).tolist(),sp.max(0).tolist(),flush=True)
   dest=O/'_work/Failed_Cartesian_Contact_R137.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
   (O/'failed_pose.json').write_text(json.dumps(dict(frame=float(f),contacts=contacts,quiver_bounds=[q.min(0).tolist(),q.max(0).tolist()],candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest)),indent=2))
   raise AssertionError(('Preserved failed contact',f,contacts))
  audit.append(dict(frame=float(f),finger=finger,mount_matrix_error=gap,limb_m=limb,spear_axis=list(axis),spear_contacts=contacts))
 assert before==protection.inventory(),'Protected mesh/skin/material data changed'
 assert all(geom.actions()[n]==h for n,h in native_actions.items()),'Original action changed'
 sc.frame_set(1);dest=O/'_work'/('Border_Rider_'+kind+'_Upright_R137_Native.blend');assert not dest.exists()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 rec=dict(id=kind,candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest),source=src_rec['candidate'],source_sha256=sha(source),frame_range=[1,N+1],fps=30,duration_s=N/30,endpoint=fit,source_phase_offset=45 if kind=='relaxed' else 0,original_controls=initial.tolist(),final_controls=end.tolist(),all_key_samples=samples,audit=audit,protected_actions=len(native_actions),source_socket_hand_local=list(map(list,socket)),cloth='Fresh cape pending',installed=False,author_review='pending')
 (O/(kind+'_native_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n');out.append(rec)
 print('## R137 native candidate',kind,N+1,'keys',len(audit),'checks',flush=True)
assert sha(source)==src_rec['candidate_sha256']
