"""Complete correction and actual saved-file audit; original actions remain intact."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
def action_signature(ac):
 return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in ac.fcurves]
assert not json.loads((H/'probe.json').read_text(encoding='utf-8'))['failed']
x=a.prepare();s=x['s'];rig=x['rig'];lance=x['lance'];saber=x['saber'];source_actions={q.name:action_signature(q) for q in bpy.data.actions};samples=[];checks=[]
for z in x['source_samples']:
 row=a.check(x,z);checks.append(row)
 if row['failed']:
  (H/'failed_capture.json').write_text(json.dumps(checks,indent=2),encoding='utf-8');raise AssertionError(row)
 samples.append({'phase':z['phase'],'bones':{n:rig.pose.bones[n].matrix_basis.copy() for n in a.CHAIN},'lance':lance.matrix_world.copy(),'saber':saber.matrix_world.copy()})
 if z['phase']%8==0: print('## compensated complete pose',z['phase'],flush=True)
measured=a.metrics(checks)
assert measured['candidate_head_pitch_range_deg']<.4*measured['source_head_pitch_range_deg'],measured
assert measured['candidate_head_AP_range_m']<.8*measured['source_head_AP_range_m'],measured
assert all(a.err(samples[0]['bones'][n],samples[-1]['bones'][n])<2e-6 for n in a.CHAIN),'Loop join'
rig.animation_data.action=x['original_actions'][rig.name].copy();rig.animation_data.action.name='Mameluke_R76_Absorbed_Lance_Gallop_Rider'
for ob in [lance,saber]:
 ob.animation_data.action=bpy.data.actions.new('Mameluke_R76_Absorbed_'+ob.name);ob.rotation_mode='QUATERNION'
for z in samples:
 f=z['phase']+1
 for n,m in z['bones'].items():
  pb=rig.pose.bones[n];pb.matrix_basis=m;pb.keyframe_insert('rotation_quaternion',frame=f,group=n)
 for ob,key in [(lance,'lance'),(saber,'saber')]:
  ob.matrix_world=z[key]
  for p in ['location','rotation_quaternion','scale']:ob.keyframe_insert(p,frame=f)
for ac in [rig.animation_data.action,lance.animation_data.action,saber.animation_data.action]:
 for fc in ac.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update();out=a.O/'Mameluke_R76_Absorbed_Lance_Gallop_Review.blend';assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));x['s']=bpy.context.scene
for n,key in [('Shared_Humanoid_CC0_Rig','rig'),('AnimalArmature','horse'),('Mameluke_Arabic_Lance_R42','lance'),('Mameluke_Sabre_Roll_Corrected_R10','saber')]:x[key]=bpy.data.objects[n]
rig=x['rig'];reopened=[];final_motion=[]
for z,target in zip(x['source_samples'],samples):
 frame=z['phase']+1;x['s'].frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
 row=a.check(x,z,apply=False)
 row['edited_bone_reopen_error']=max(a.err(rig.pose.bones[n].matrix_basis,m) for n,m in target['bones'].items())
 row['lance_reopen_error']=a.err(x['lance'].matrix_world,target['lance'])
 row['horse_basis_error']=max(a.err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items())
 row['horse_world_error']=a.err(x['horse'].matrix_world,z['horse'])
 row['source_rider_world_error']=a.err(rig.matrix_world,z['world'])
 assert max(row[k] for k in ['edited_bone_reopen_error','lance_reopen_error','horse_basis_error','horse_world_error','source_rider_world_error'])<2e-5,row
 assert not row['failed'],row;reopened.append(row)
 final_motion.append({'head_position':list((rig.matrix_world@rig.pose.bones['Head'].matrix).translation),'head_pitch_deg':a.math.degrees(a.pitch(rig.matrix_world@rig.pose.bones['Head'].matrix)),'source_head_position':list(z['head'].translation),'source_head_pitch_deg':a.math.degrees(a.pitch(z['head']))})
 for n in a.CHAIN:
  before=z['bases'][n].decompose();after=rig.pose.bones[n].matrix_basis.decompose();assert a.err(before[0],after[0])<2e-5 and a.err(before[2],after[2])<2e-5
 if z['phase']%8==0:print('## actual saved stabilization audited',z['phase'],flush=True)
assert a.rotation_signature(rig)==x['anatomy'],'Bind/length/control change'
for n,h in x['raw_meshes'].items():assert a.old.c.mesh_hash(bpy.data.objects[n])==h,('Original mesh changed',n)
for n,h in x['materials'].items():assert a.old.c.material_hash(bpy.data.materials[n])==h,('Original shader changed',n)
for n,sig in source_actions.items():assert action_signature(bpy.data.actions[n])==sig,('Original action changed',n)
result={'scene':str(out),'scene_sha256':digest,'source_scene_sha256':a.I['source_scene_sha256'],'period_seconds':.8,'fps':40,'frames':[1,33],'source_capture_checks':checks,'saved_reopened_checks':reopened,'head_motion':a.metrics(final_motion),'preservation':{'original_meshes':len(x['raw_meshes']),'original_materials':len(x['materials']),'original_actions':len(source_actions),'unchanged_original_fingers':len(x['fingers']),'unchanged_hips_legs_horse_and_native_guards':True},'method':'Additive world-pitch compensation through spine01 .38, spine02 .24, spine03 .13, neck01 .12; native fixed-length joint rotations, original complete gait retained. No claim of captured human rider clip.','source_limitation':'R75 existing rear barding wrap seam unchanged. Representative plain-lance/ruddy/gold only. No continuous contact proof or clinical joint certification.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## saved stabilization complete',result['head_motion'],digest,flush=True)
