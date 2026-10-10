"""Bake complete native carriage loop, then audit the actual reopened file."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import gallop as a
assert not json.loads((H/'probe.json').read_text())['failed_samples']
x=a.prepare();s=x['scene'];rig=x['rig'];horse=x['horse'];lance=x['lance'];saber=x['saber'];patch=x['patch'];objects=[rig,horse,lance,saber]
phases=np.arange(0,32.5,.5);samples=[];checks=[];gait_equivalence=[]
for f in phases:
 row=a.check(x,float(f));checks.append(row)
 if row['failed']:
  (H/'failed_bake_checks.json').write_text(json.dumps(checks,indent=2));raise AssertionError(row)
 if f<32 and f%1==0:gait_equivalence.append({'phase':float(f),'original_torso_matrix_error':a.matrix_error(horse.matrix_world@horse.pose.bones['Torso2'].matrix,x['torso'][int(f)])})
 z={'rider':np.array([b.matrix_basis for b in rig.pose.bones]),'horse':np.array([b.matrix_basis for b in horse.pose.bones]),'rig_world':np.array(rig.matrix_world),'horse_world':np.array(horse.matrix_world),'lance':np.array(lance.matrix_world),'saber':np.array(saber.matrix_world),'patch':np.array([v.co[:] for v in patch.data.vertices]),'patch_evaluated':np.array(a.bulk_surface.surface(patch)[0])}
 samples.append(z)
 if f%8==0:print('## complete forward carriage captured',f,flush=True)
assert max(r['original_torso_matrix_error'] for r in gait_equivalence)<2e-5,gait_equivalence
assert all(a.matrix_error(samples[0][k],samples[-1][k])<2e-6 for k in samples[0]),'Carriage loop differs at endpoint'
for ob in objects:ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new('Mameluke_R75_Forward_Lance_'+ob.name);ob.rotation_mode='QUATERNION'
for f,z in zip(phases,samples):
 frame=float(f)+1
 for ob,key in [(rig,'rider'),(horse,'horse')]:
  for bone,m in zip(ob.pose.bones,z[key]):
   bone.matrix_basis=Matrix(m);rotation='rotation_euler' if bone.rotation_mode=='XYZ' else 'rotation_quaternion' if bone.rotation_mode=='QUATERNION' else 'rotation_axis_angle'
   for p in ['location',rotation,'scale']:bone.keyframe_insert(p,frame=frame,group=bone.name)
 for ob,key in [(rig,'rig_world'),(horse,'horse_world'),(lance,'lance'),(saber,'saber')]:
  ob.matrix_world=Matrix(z[key])
  for p in ['location','rotation_quaternion','scale']:ob.keyframe_insert(p,frame=frame)
 if f==0:patch.shape_key_add(name='Basis')
 k=patch.shape_key_add(name='R75_Coverage_'+str(int(f*2)).zfill(3));k.data.foreach_set('co',z['patch'].ravel())
 for t,v in [(frame-.5,0),(frame,1),(frame+.5,0)]:k.value=v;k.keyframe_insert('value',frame=t)
# Exact original native sampled horse/barding surface tracks, no re-simulation
# or shrinkage. Native final wrap reproduces the source's known open rear seam.
for n,ob in x['derived'].items():
 ob.shape_key_add(name='Basis')
 for f in range(33):
  q=x['cache'][n][f];k=ob.shape_key_add(name='R75_Source_Gallop_'+str(f).zfill(2));k.data.foreach_set('co',q.ravel())
  for t,v in [(f,0),(f+1,1),(f+2,0)]:k.value=v;k.keyframe_insert('value',frame=t)
actions=[o.animation_data.action for o in objects]+[patch.data.shape_keys.animation_data.action]+[ob.data.shape_keys.animation_data.action for ob in x['derived'].values()]
for action in actions:
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=1;s.frame_end=33;s.render.fps=40;s.render.fps_base=1;s.frame_set(1);bpy.context.view_layer.update()
names={k:x[k].name for k in ['rig','horse','lance','saber','patch']};derived_names={n:o.name for n,o in x['derived'].items()}
out=a.O/'Mameluke_R75_Forward_Lance_Gallop_Review.blend';assert not out.exists();bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out)
np.savez_compressed(H/'bake_samples.npz',phases=phases,**{k:np.array([z[k] for z in samples]) for k in samples[0]})
bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;x['scene']=s
for k,n in names.items():x[k]=bpy.data.objects[n]
x['derived']={n:bpy.data.objects[name] for n,name in derived_names.items()};reopened=[];actual_checks=[];geometry=[]
for f,z in zip(phases,samples):
 frame=float(f)+1;s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();row={'frame':frame}
 for key,k in [('rider','rig'),('horse','horse')]:row[key]=a.matrix_error([b.matrix_basis for b in x[k].pose.bones],z[key])
 for key,k in [('rig_world','rig'),('horse_world','horse'),('lance','lance'),('saber','saber')]:row[key]=a.matrix_error(x[k].matrix_world,z[key])
 row['coverage']=a.matrix_error(a.bulk_surface.surface(x['patch'])[0],z['patch_evaluated']);reopened.append(row);assert max(v for k,v in row.items() if k!='frame')<2e-5,row
 check=a.check(x,float(f),apply_pose=False);actual_checks.append(check)
 if check['failed']:
  (H/'failed_saved_checks.json').write_text(json.dumps(actual_checks,indent=2));raise AssertionError(check)
 phase=float(f)%32;i=int(phase);u=phase-i;err={}
 for n,ob in x['derived'].items():
  expected=(x['cache'][n][i]*(1-u)+x['cache'][n][i+1]*u) if f<32 else x['cache'][n][32]
  q=np.array([v.co[:] for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]);err[n]=a.matrix_error(q,expected)
 geometry.append({'frame':frame,'maximum_source_surface_error_m':max(err.values())})
 # Preserve even the source's imperfect final rear-cloth sample, rather than
 # silently smoothing or flattening the already accepted native horse motion.
 assert max(err.values())<2e-5,err
 if f%8==0:print('## actual saved forward carriage audited',f,flush=True)
for n,h in x['protected_meshes'].items():
 if n!=names['patch']:assert a.c.mesh_hash(bpy.data.objects[n])==h,('Protected raw mesh changed',n)
for n,h in x['protected_materials'].items():assert a.c.material_hash(bpy.data.materials[n])==h,('Protected material changed',n)
for n,v in x['protected_actions'].items():
 ac=bpy.data.actions[n];assert [(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in ac.fcurves]==v,('Protected original action changed',n)
result={'scene':str(out),'scene_sha256':digest,'request':a.I['request'],'fps':40,'frames':[1,33],'period_seconds':.8,'captured_half_phases':len(samples),'source_checks':checks,'gait_torso_equivalence':gait_equivalence,'reopened_pose_comparisons':reopened,'actual_saved_geometry_checks':actual_checks,'exact_source_horse_surface_checks':geometry,'original_finger_count':len(x['fingers']),'raw_meshes_materials_source_actions_preserved':True,'exceptions':'Original raw horse surfaces retained hidden; derived native source-stride shape-key copies displayed. Dedicated coverage patch gets live-fit keys. R67 guarded ready arm and whole rigid lance mount; no fingers edited.','source_stride_limit':'Original R51j hind cloth end/wrap seam was accepted but remains imperfect; no cloth re-simulation or body flattening. Original sample32 retained unchanged; source0 starts the next cycle.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## saved/reopened forward lance carriage complete',digest,flush=True)
