"""Save and reopen actual full horse walk with protected original mounted pose."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
assert not json.loads((H/'probe.json').read_text())['failed']
x=a.prepare();s=x['s'];rows=[];samples=[]
for z in x['source']:
 r=a.check(x,z);rows.append(r)
 if r['failed']:(H/'failed_capture.json').write_text(json.dumps(rows,indent=2));raise AssertionError(r)
 samples.append(dict(phase=z['phase'],rig_bases={b.name:b.matrix_basis.copy() for b in x['rig'].pose.bones},horse_bases={b.name:b.matrix_basis.copy() for b in x['horse'].pose.bones},rig_world=x['rig'].matrix_world.copy(),horse_world=x['horse'].matrix_world.copy(),lance=x['lance'].matrix_world.copy(),saber=x['saber'].matrix_world.copy(),patch=np.array([v.co[:] for v in x['patch'].data.vertices],dtype=np.float32)))
 if z['phase']%4==0:print('## native walk capture',z['phase'],flush=True)
assert max(a.err(samples[0][k],samples[-1][k]) for k in ['rig_world','horse_world','lance','saber','patch'])<2e-5,'loop join'
for k in ['rig_bases','horse_bases']:assert max(a.err(samples[0][k][n],samples[-1][k][n]) for n in samples[0][k])<2e-5
for k in ['rig','horse','lance','saber']:
 ob=x[k];ob.animation_data.action=bpy.data.actions.new('Mameluke_R81_Walk_'+k.title())
 if k in ['lance','saber']:ob.rotation_mode='QUATERNION'
prev={}
def key_transform(ob,f):
 identity=ob.id_data.name+'|'+ob.name
 if ob.rotation_mode=='QUATERNION':
  if identity in prev:ob.rotation_quaternion.make_compatible(prev[identity])
  prev[identity]=ob.rotation_quaternion.copy();rot='rotation_quaternion'
 else:
  if identity in prev:ob.rotation_euler.make_compatible(prev[identity])
  prev[identity]=ob.rotation_euler.copy();rot='rotation_euler'
 for p in ['location',rot,'scale']:ob.keyframe_insert(p,frame=f)
for t in samples:
 f=t['phase']+1
 for key,bases in [('rig','rig_bases'),('horse','horse_bases')]:
  ob=x[key];ob.matrix_world=t[key+'_world'];key_transform(ob,f)
  for n,m in t[bases].items():
   b=ob.pose.bones[n];b.matrix_basis=m;key_transform(b,f)
 for key in ['lance','saber']:x[key].matrix_world=t[key];key_transform(x[key],f)
patch=x['patch'];patch.data.vertices.foreach_set('co',samples[0]['patch'].ravel());patch.data.update();patch.shape_key_add(name='Basis')
for t in samples:
 f=t['phase']+1;k=patch.shape_key_add(name=f'R81_Walk_{f:05.1f}');k.data.foreach_set('co',t['patch'].ravel())
 for when,value in sorted({1:0.,33:0.,max(1,f-.5):0.,min(33,f+.5):0.,f:1.}.items()):k.value=value;k.keyframe_insert('value',frame=when)
 k.value=0.
for ac in [x[k].animation_data.action for k in ['rig','horse','lance','saber']]+[patch.data.shape_keys.animation_data.action]:
 for fc in ac.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')
s.frame_start=1;s.frame_end=33;s.render.fps=40;s.frame_set(1);out=a.O/'Mameluke_R81_Slow_Walk_Lance_Review.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));x['s']=bpy.context.scene
for k,n in [('rig','Shared_Humanoid_CC0_Rig'),('horse','AnimalArmature'),('lance','Mameluke_Arabic_Lance_R42'),('saber','Mameluke_Sabre_Roll_Corrected_R10'),('patch','Mameluke_R56_Saddle_Rear_Coverage_Underlap')]:x[k]=bpy.data.objects[n]
comparisons=[];saved=[]
for z,t in zip(x['source'],samples):
 f=t['phase']+1;x['s'].frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 e=dict(phase=z['phase'],rig=max(a.err(x['rig'].pose.bones[n].matrix_basis,m) for n,m in t['rig_bases'].items()),horse=max(a.err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in t['horse_bases'].items()),rig_world=a.err(x['rig'].matrix_world,t['rig_world']),horse_world=a.err(x['horse'].matrix_world,t['horse_world']),lance=a.err(x['lance'].matrix_world,t['lance']),saber=a.err(x['saber'].matrix_world,t['saber']),patch=a.err(np.array([v.co[:] for v in x['patch'].data.shape_keys.key_blocks[f'R81_Walk_{f:05.1f}'].data]),t['patch']))
 assert max(v for k,v in e.items() if k!='phase')<2e-5,e;comparisons.append(e)
 r=a.check(x,z,apply=False);saved.append(r)
 if r['failed']:(H/'failed_saved.json').write_text(json.dumps(saved,indent=2));raise AssertionError(r)
 if z['phase']%4==0:print('## reopened native walk audit',z['phase'],flush=True)
assert a.baseline.signature(x['rig'])==x['anatomy']
for n,h in x['meshes'].items():assert a.old.c.mesh_hash(bpy.data.objects[n])==h,('source mesh',n)
for n,h in x['materials'].items():assert a.old.c.material_hash(bpy.data.materials[n])==h,('source material',n)
for n,v in x['actions'].items():assert a.ac_sig(bpy.data.actions[n])==v,('source action',n)
for n,state in x['prop_states'].items():
 o=bpy.data.objects[n];now=dict(parent=o.parent.name if o.parent else None,bone=o.parent_bone,hide_render=o.hide_render,modifiers=[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]);assert now==state,('source fitting/visibility',n)
assert a.sha(a.I['source_scene'])==a.I['source_sha256']
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(out),scene_sha256=digest,source_sha256=a.I['source_sha256'],gait_sha256=a.I['gait_sha256'],gait_action=a.I['action'],frames=[1,33],fps=40,period_seconds=.8,original_meshes=len(x['meshes']),original_materials=len(x['materials']),original_actions=len(x['actions']),protected_fingers=len(x['fingers']),gait_rest_matrix_error=x['rest_error'],captured_checks=rows,reopened_checks=saved,saved_half_phase_comparisons=comparisons,cloth='Preserves approved R74 native skinned barding and its live modifiers; no new cloth solve or gallop cloth substitution.',author_review='pending',installed=False),indent=2));print('## full native walking candidate saved',digest,flush=True)
