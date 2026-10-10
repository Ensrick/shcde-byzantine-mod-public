"""Bake only a probe-cleared complete idle, verify actual saved native keys."""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import idle as a
args=sys.argv[sys.argv.index('--')+1:];loadout=next(v.split('=')[1] for v in args if v.startswith('loadout='))
probe=json.loads((H/(loadout+'_probe.json')).read_text());assert not probe['failed_samples']
x=a.prepare(loadout);x['loadout']=loadout;rig=x['rig'];horse=x['horse'];s=x['scene'];patch=x['patch'];objects=[rig,horse,x['saber'],x['lance']]
phases=np.arange(0,144.5,.5);samples=[];checks=[]
for f in phases:
 row=a.pose(x,float(f))
 if f%2==0:
  row=a.check(x,float(f));checks.append(row)
  assert not row['failed'],row
 sample={'rig_world':np.array(rig.matrix_world),'horse_world':np.array(horse.matrix_world),'saber':np.array(x['saber'].matrix_world),'lance':np.array(x['lance'].matrix_world),'rider':np.array([b.matrix_basis for b in rig.pose.bones]),'horse':np.array([b.matrix_basis for b in horse.pose.bones]),'patch':np.array([v.co[:] for v in patch.data.vertices]),'patch_evaluated':np.array(a.bulk_surface.surface(patch)[0])}
 samples.append(sample)
 if f%24==0:print('## complete relaxed idle captured',loadout,f,flush=True)
assert all(a.matrix_error(samples[0][k],samples[-1][k])<2e-6 for k in samples[0]),'Loop endpoint differs'
for o in objects:
 o.animation_data_create();o.animation_data.action=bpy.data.actions.new('Mameluke_R74_Relaxed_'+loadout+'_'+o.name)
 o.rotation_mode='QUATERNION'
for f,z in zip(phases,samples):
 frame=float(f)+1
 for o,key in [(rig,'rider'),(horse,'horse')]:
  for b,m in zip(o.pose.bones,z[key]):
   b.matrix_basis=Matrix(m)
   rotation='rotation_euler' if b.rotation_mode=='XYZ' else 'rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_axis_angle'
   for path in ['location',rotation,'scale']:b.keyframe_insert(path,frame=frame,group=b.name)
 for o,key in [(rig,'rig_world'),(horse,'horse_world'),(x['saber'],'saber'),(x['lance'],'lance')]:
  o.matrix_world=Matrix(z[key])
  for path in ['location','rotation_quaternion','scale']:o.keyframe_insert(path,frame=frame)
 if f==0:patch.shape_key_add(name='Basis')
 key=patch.shape_key_add(name='R74_Idle_'+str(int(f*2)).zfill(3));key.data.foreach_set('co',z['patch'].ravel())
 for t,value in [(frame-.5,0),(frame,1),(frame+.5,0)]:key.value=value;key.keyframe_insert('value',frame=t)
for action in [o.animation_data.action for o in objects]+[patch.data.shape_keys.animation_data.action]:
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=1;s.frame_end=145;s.render.fps=40;s.render.fps_base=1;s.frame_set(1);bpy.context.view_layer.update()
rig_name=rig.name;horse_name=horse.name;lance_name=x['lance'].name;patch_name=x['patch'].name
out=a.O/loadout/('Mameluke_R74_Relaxed_'+loadout+'_Review.blend');assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);scene_sha=a.sha(out)
np.savez_compressed(H/(loadout+'_bake_samples.npz'),phases=phases,**{k:np.array([z[k] for z in samples]) for k in samples[0]})
bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;rig=bpy.data.objects[rig_name];horse=bpy.data.objects[horse_name]
x.update(scene=s,rig=rig,horse=horse,saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'],lance=bpy.data.objects[lance_name],patch=bpy.data.objects[patch_name])
reopened=[];saved_checks=[]
for f,z in zip(phases,samples):
 frame=float(f)+1;s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
 e={'frame':frame,'rider':a.matrix_error([b.matrix_basis for b in rig.pose.bones],z['rider']),'horse':a.matrix_error([b.matrix_basis for b in horse.pose.bones],z['horse']),'rig_world':a.matrix_error(rig.matrix_world,z['rig_world']),'horse_world':a.matrix_error(horse.matrix_world,z['horse_world']),'saber':a.matrix_error(bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'].matrix_world,z['saber']),'lance':a.matrix_error(bpy.data.objects['Mameluke_Arabic_Lance_R42'].matrix_world,z['lance'])}
 e['patch_evaluated']=a.matrix_error(a.bulk_surface.surface(x['patch'])[0],z['patch_evaluated'])
 assert max(v for k,v in e.items() if k!='frame')<2e-5,e;reopened.append(e)
 if f%2==0:
  check=a.check(x,float(f),apply_pose=False);saved_checks.append(check);assert not check['failed'],check
for n,h in x['original_meshes'].items():
 if n not in [lance_name,patch_name]:assert a.c.mesh_hash(bpy.data.objects[n])==h,('raw source mesh changed',n)
assert a.c.mesh_hash(bpy.data.objects[lance_name])==x['corrected_lance_hash']
for n,h in x['original_materials'].items():assert a.c.material_hash(bpy.data.materials[n])==h,('material changed',n)
for n,v in x['protected_actions'].items():
 action=bpy.data.actions[n];actual=[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in action.fcurves]
 assert actual==v,('source action changed',n)
a.freeze()
(H/(loadout+'_scene_receipt.json')).write_text(json.dumps({'scene':str(out),'scene_sha256':scene_sha,'loadout':loadout,'intake_sha256':a.sha(H/'intake.json'),'frames':[1,145],'fps':40,'period_seconds':3.6,'captured_half_phases':len(samples),'complete_source_contact_guard_samples':len(checks),'source_checks':checks,'actual_reopened_checks':reopened,'actual_saved_geometry_checks':saved_checks,'protected_raw_meshes_materials_original_actions':True,'preservation_exceptions':'Corrected accepted32-vertex lance sleeve; dedicated derived saddle underlap new native fit keys; intended loadout parents/visibility/stow filter and new idle actions only','native_original_hand_bases_preserved':len(x['fingers']),'author_review':'pending','installed':False},indent=2),encoding='utf-8')
print('## complete saved/reopened relaxed idle',loadout,scene_sha,flush=True)
