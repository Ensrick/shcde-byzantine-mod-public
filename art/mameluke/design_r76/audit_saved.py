"""Recover verification only; existing baked model and motion are untouched."""
from pathlib import Path
import json,sys
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
def signature(ac):return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in ac.fcurves]
D=json.loads((H/'signature_diagnostic.json').read_text(encoding='utf-8'));assert D['all_differences_are_posed_length_roundoff'] and D['maximum_bind_length_error']==0
x=a.prepare();actions={q.name:signature(q) for q in bpy.data.actions};out=a.O/'Mameluke_R76_Absorbed_Lance_Gallop_Review.blend';digest=a.sha(out);assert digest==D['candidate_scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(out));x['s']=bpy.context.scene
for n,key in [('Shared_Humanoid_CC0_Rig','rig'),('AnimalArmature','horse'),('Mameluke_Arabic_Lance_R42','lance'),('Mameluke_Sabre_Roll_Corrected_R10','saber')]:x[key]=bpy.data.objects[n]
rig=x['rig'];checks=[];motion=[]
for z in x['source_samples']:
 f=z['phase']+1;x['s'].frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();row=a.check(x,z,apply=False)
 row['horse_basis_error']=max(a.err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items());row['horse_world_error']=a.err(x['horse'].matrix_world,z['horse']);row['source_rider_world_error']=a.err(rig.matrix_world,z['world'])
 assert max(row[k] for k in ['horse_basis_error','horse_world_error','source_rider_world_error'])<2e-5 and not row['failed'],row
 for n in a.CHAIN:
  before=z['bases'][n].decompose();after=rig.pose.bones[n].matrix_basis.decompose();assert a.err(before[0],after[0])<2e-5 and a.err(before[2],after[2])<2e-5
 checks.append(row);motion.append({'head_position':list((rig.matrix_world@rig.pose.bones['Head'].matrix).translation),'head_pitch_deg':a.math.degrees(a.pitch(rig.matrix_world@rig.pose.bones['Head'].matrix)),'source_head_position':list(z['head'].translation),'source_head_pitch_deg':a.math.degrees(a.pitch(z['head']))})
 if z['phase']%8==0:print('## actual saved head-motion verification',z['phase'],flush=True)
measured=a.metrics(motion);assert measured['candidate_head_pitch_range_deg']<.4*measured['source_head_pitch_range_deg'] and measured['candidate_head_AP_range_m']<.8*measured['source_head_AP_range_m'],measured
assert a.rotation_signature(rig)==x['anatomy'],'Actual rest/length/constraint mismatch'
for n,h in x['raw_meshes'].items():assert a.old.c.mesh_hash(bpy.data.objects[n])==h,('Original mesh changed',n)
for n,h in x['materials'].items():assert a.old.c.material_hash(bpy.data.materials[n])==h,('Original shader changed',n)
for n,sig in actions.items():assert signature(bpy.data.actions[n])==sig,('Original action changed',n)
assert a.sha(out)==digest
result={'scene':str(out),'scene_sha256':digest,'source_scene_sha256':a.I['source_scene_sha256'],'period_seconds':.8,'fps':40,'frames':[1,33],'saved_reopened_checks':checks,'actual_saved_motion_samples':motion,'head_motion':measured,'preservation':{'original_meshes':len(x['raw_meshes']),'original_materials':len(x['materials']),'original_actions':len(actions),'unchanged_original_fingers':len(x['fingers']),'unchanged_hips_legs_horse_and_native_guards':True},'method':'Additive world-pitch compensation through spine01 .38, spine02 .24, spine03 .13, neck01 .12. Native fixed-length rotations on full original stride; no human mounted mocap claim.','audit_recovery':'Baked model unchanged. Original audit compared posed-length floats exactly; diagnostic proves only submicrometre posed-length roundoff and ZERO actual bind-length change. This saved-file recovery measures real rest lengths and exact source rest/parents/modes/constraint signatures. No motion or constraint threshold changes.','source_limitation':'Existing rear barding wrap seam unchanged. Representative plain-lance/ruddy/gold only. No continuous contact proof or clinical joint certification.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## verified saved absorbed stride',measured,digest,flush=True)
