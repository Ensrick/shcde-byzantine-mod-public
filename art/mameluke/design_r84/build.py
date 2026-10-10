"""Complete saber gallop: exact coordinated R76 stride; approved saber arm carry."""
from pathlib import Path
import json,sys,ast,hashlib
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
old=a.old;err=a.err;sha=a.sha
def action_hash(ac):return hashlib.sha256(json.dumps(a.ac_sig(ac),separators=(',',':')).encode()).hexdigest()
def setframe(s,f):s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
def pose_source(path):
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;setframe(s,1)
 r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 return dict(bases={b.name:b.matrix_basis.copy() for b in r.pose.bones},rest={b.name:b.matrix_local.copy() for b in r.data.bones},palm=(r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world,guard=r['cataphract_arm_guard_setup'],sword_nodes=[(m.name,m.show_viewport,m.show_render) for m in w.modifiers if m.type=='NODES'])
def capture(s,r,h):
 return dict(bases={b.name:b.matrix_basis.copy() for b in r.pose.bones},world=r.matrix_world.copy(),horse_world=h.matrix_world.copy(),horse_bases={b.name:b.matrix_basis.copy() for b in h.pose.bones},garments={n:np.array(old.bulk_surface.surface(bpy.data.objects[n])[0]) for n in displayed_horse})
def equipped(s,r,h,w,l,guard,base,f):
 old.controls.validate(r,guard);seat=h.matrix_world@h.pose.bones['Torso2'].matrix
 x=dict(scene=s,rig=r,horse=h,saber=w,lance=l,loadout='saber',native_guard=guard,selected=[],base=base,horse0=seat,rig0=r.matrix_world.copy(),grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local']))
 return old.check(x,f,apply_pose=False)
def key(ob,f,previous):
 ident=ob.id_data.name+'|'+ob.name
 if ob.rotation_mode=='QUATERNION':
  if ident in previous:ob.rotation_quaternion.make_compatible(previous[ident])
  previous[ident]=ob.rotation_quaternion.copy();rot='rotation_quaternion'
 else:
  if ident in previous:ob.rotation_euler.make_compatible(previous[ident])
  previous[ident]=ob.rotation_euler.copy();rot='rotation_euler'
 for p in ['location',rot,'scale']:ob.keyframe_insert(p,frame=f)
for k,d in [('source_scene','source_sha256'),('saber_pose','saber_pose_sha256')]:assert sha(I[k])==I[d],k
for p,d in I['dependency_hashes'].items():assert sha(p)==d,p
sb=pose_source(I['saber_pose'])
ARM={n for n in sb['bases'] if n.startswith('CAT_R1_ARM_R_')};assert len(ARM)==5,ARM
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;setframe(s,1)
r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects['AnimalArmature'];w=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];l=bpy.data.objects['Mameluke_Arabic_Lance_R42']
guard=json.loads(r['cataphract_arm_guard_setup']);anatomy=a.baseline.signature(r)
assert r['cataphract_arm_guard_setup']==sb['guard'];assert max(err(r.data.bones[n].matrix_local,m) for n,m in sb['rest'].items())<2e-6
meshhash={o.name:old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mathash={m.name:old.c.material_hash(m) for m in bpy.data.materials}
actions={ac.name:action_hash(ac) for ac in bpy.data.actions}
for ac in bpy.data.actions:ac.use_fake_user=True
states={o.name:dict(parent=o.parent.name if o.parent else None,bone=o.parent_bone,hide=o.hide_render,modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]) for o in s.objects if o.type in ['MESH','CURVE']}
displayed_horse=[o.name for o in s.objects if not o.hide_render and (o.name.startswith('Mameluke_R75_Gallop_') or o.name=='Mameluke_R56_Saddle_Rear_Coverage_Underlap')];assert len(displayed_horse)>=20
print('## original gallop rig/assets/guards frozen; visible horse surfaces',len(displayed_horse),flush=True)
source=[]
for f in np.arange(1,33.5,.5):setframe(s,float(f));source.append(dict(frame=float(f),**capture(s,r,h)))
finger=[n for n in sb['bases'] if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(finger)==40
posture_differences={n:err(sb['bases'][n],source[0]['bases'][n]) for n in ARM if err(sb['bases'][n],source[0]['bases'][n])>2e-6}
assert not any(n in posture_differences for n in finger),'Original approved fist poses differ: investigate before adapting'
r.animation_data.action=None;w.animation_data.action=None;l.hide_render=True
for m in w.modifiers:
 if m.type=='NODES':m.show_viewport=m.show_render=False
assert all(not x[1] and not x[2] for x in sb['sword_nodes'])
samples=[];checks=[]
for z in source:
 setframe(s,z['frame']);r.matrix_world=z['world']
 for n,m in sb['bases'].items():r.pose.bones[n].matrix_basis=m if n in ARM else z['bases'][n]
 bpy.context.view_layer.update();w.matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@sb['palm'];bpy.context.view_layer.update()
 bases={b.name:b.matrix_basis.copy() for b in r.pose.bones}
 eq=equipped(s,r,h,w,l,guard,bases,z['frame']);row=dict(frame=z['frame'],equipped=eq,palm_error=err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world,sb['palm']),protected_basis_error=max(err(bases[n],z['bases'][n]) for n in bases if n not in ARM),horse_error=max(err(h.pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items()))
 row['failed']=bool(eq['failed'] or max(row[k] for k in ['palm_error','protected_basis_error','horse_error'])>2e-5);checks.append(row)
 if row['failed']:(H/'failed_capture.json').write_text(json.dumps(checks,indent=2));raise AssertionError(row)
 row['finger_error']=max(err(bases[n],sb['bases'][n]) for n in finger);assert row['finger_error']<2e-5
 samples.append(dict(frame=z['frame'],bases=bases,world=r.matrix_world.copy(),saber=w.matrix_world.copy()))
 if z['frame']%4==1:print('## complete equipped saber gallop',z['frame'],flush=True)
for k in ['world','saber']:assert err(samples[0][k],samples[-1][k])<2e-5
assert max(err(samples[0]['bases'][n],samples[-1]['bases'][n]) for n in samples[0]['bases'])<2e-5
r.animation_data.action=bpy.data.actions.new('Mameluke_R84_Saber_Gallop_Rider');w.animation_data.action=bpy.data.actions.new('Mameluke_R84_Saber_Gallop_Weapon');w.rotation_mode='QUATERNION';previous={}
for z in samples:
 r.matrix_world=z['world'];key(r,z['frame'],previous)
 for n,m in z['bases'].items():r.pose.bones[n].matrix_basis=m;key(r.pose.bones[n],z['frame'],previous)
 w.matrix_world=z['saber'];key(w,z['frame'],previous)
for ac in [r.animation_data.action,w.animation_data.action]:
 for fc in ac.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')
s.frame_start=1;s.frame_end=33;s.render.fps=40;setframe(s,1);out=O/'Mameluke_R84_Coordinated_Saber_Gallop_Review.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects['AnimalArmature'];w=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];l=bpy.data.objects['Mameluke_Arabic_Lance_R42']
saved=[]
for target,z in zip(samples,source):
 setframe(s,z['frame']);now=capture(s,r,h)
 row=dict(frame=z['frame'],bases=max(err(r.pose.bones[n].matrix_basis,m) for n,m in target['bases'].items()),rig_world=err(r.matrix_world,target['world']),saber=err(w.matrix_world,target['saber']),horse_world=err(now['horse_world'],z['horse_world']),horse_bases=max(err(now['horse_bases'][n],m) for n,m in z['horse_bases'].items()),garments=max(err(now['garments'][n],z['garments'][n]) for n in z['garments']),palm=err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world,sb['palm']))
 row['equipped']=equipped(s,r,h,w,l,guard,target['bases'],z['frame']);row['failed']=bool(row['equipped']['failed'] or max(v for k,v in row.items() if k not in ['frame','equipped','failed'])>2e-5);saved.append(row)
 if row['failed']:(H/'failed_saved.json').write_text(json.dumps(saved,indent=2));raise AssertionError(row)
 if z['frame']%4==1:print('## saved equipped saber gallop',z['frame'],flush=True)
assert a.baseline.signature(r)==anatomy
for n,d in meshhash.items():assert old.c.mesh_hash(bpy.data.objects[n])==d,('mesh',n)
for n,d in mathash.items():assert old.c.material_hash(bpy.data.materials[n])==d,('material',n)
for n,d in actions.items():assert action_hash(bpy.data.actions[n])==d,('original action',n)
changed=[]
for n,state in states.items():
 ob=bpy.data.objects[n];now=dict(parent=ob.parent.name if ob.parent else None,bone=ob.parent_bone,hide=ob.hide_render,modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in ob.modifiers])
 if now!=state:
  assert n in [w.name,l.name],('unrelated appearance changed',n);changed.append(dict(object=n,before=state,after=now))
assert sha(I['source_scene'])==I['source_sha256'] and sha(I['saber_pose'])==I['saber_pose_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(out),scene_sha256=digest,source_sha256=I['source_sha256'],saber_pose_sha256=I['saber_pose_sha256'],frames=[1,33],fps=40,period_seconds=.8,displayed_horse_surfaces=displayed_horse,changed_right_arm_controls=sorted(ARM),protected_meshes=meshhash,protected_materials=mathash,protected_actions_sha256=actions,protected_fingers=len(finger),posture_differences_vs_lance=posture_differences,allowed_loadout_changes=changed,captured_checks=checks,reopened_checks=saved,scope='Exact approved R76 registered Horse_Gallop and displayed horse/cloth/tack preserved at65 whole/half poses. Original torso/head riding balance, left shield arm and saddle/hips/legs unchanged. Only five native right-arm carry controls use approved R83 saber posture, with all original40 finger bases and fixed intact saber palm mount. No new cloth simulation or anatomical refitting. Original rear barding wrap seam retained.',author_review='pending',installed=False),indent=2))
print('## complete saber gallop saved and reopened',digest,flush=True)
