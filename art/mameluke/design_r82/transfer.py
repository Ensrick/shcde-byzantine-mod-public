"""Separate fitted-garment candidate; incompatible donor whole-horse gate stays failed.

Exact torso/back carrier equality and unchanged target motion are required.
Actual target-leg contacts must pass separately before this garment is reviewable.
"""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(I['source_scene'])==I['source_sha256'] and sha(I['cloth_source'])==I['cloth_sha256']
diagnosis=json.loads((H/'horse_diagnosis.json').read_text());assert len(diagnosis)==33
assert max(r['max_component_m'] for r in diagnosis)>2e-5
assert not any(any(n in ['Body','Torso','Torso2','Torso3','Back'] for n in r['bone_errors']) for r in diagnosis)
carrier=[]
bpy.ops.wm.open_mainfile(filepath=I['cloth_source']);s=bpy.context.scene;horse=bpy.data.objects['AnimalArmature']
for phase in np.arange(0,32.5,.5):
 s.frame_set(int(phase),subframe=float(phase%1));bpy.context.view_layer.update();carrier.append(np.array([horse.matrix_world@horse.pose.bones[n].matrix for n in ['Body','Torso','Torso2','Torso3','Back']]))
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];hind=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];trim=bpy.data.objects['Cataphract_R10_Hind_Leather_Hem']
poses=[];carrier_error=[]
for j,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update()
 poses.append(np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]))
 e=float(abs(carrier[j]-np.array([horse.matrix_world@horse.pose.bones[n].matrix for n in ['Body','Torso','Torso2','Torso3','Back']])).max());assert e<2e-5,('cloth trunk carrier incompatible',phase,e);carrier_error.append(e)
print('## exact native garment trunk carrier checked',max(carrier_error),flush=True)
meshes={o.name:a.old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mats={m.name:a.old.c.material_hash(m) for m in bpy.data.materials};actions={ac.name:a.ac_sig(ac) for ac in bpy.data.actions};names=set(bpy.data.objects.keys())
for m in bpy.data.materials:m.use_fake_user=True
for ac in bpy.data.actions:ac.use_fake_user=True
s.frame_set(1);bpy.context.view_layer.update();slots=[z.material for z in hind.material_slots];trimslots=[z.material for z in trim.material_slots]
source_names=['R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges']
with bpy.data.libraries.load(I['cloth_source'],link=False) as (src,dst):dst.objects=source_names[:]
loaded=dst.objects;assert all(loaded)
for n,o in zip(source_names,loaded):
 s.collection.objects.link(o);o.name='Mameluke_R82_'+n;o.hide_render=o.hide_viewport=False
 materials=slots if n.startswith('R50_Physics_') else trimslots
 assert len(materials)==len(o.material_slots),(n,len(materials),len(o.material_slots))
 for j,m in enumerate(materials):o.material_slots[j].link='DATA';o.material_slots[j].material=m
 assert o.parent is None and np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1e-9
 assert o.data.shape_keys and o.data.shape_keys.animation_data.action
 ac=o.data.shape_keys.animation_data.action.copy();ac.name='Mameluke_R82_'+ac.name;o.data.shape_keys.animation_data.action=ac
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   for p in [k.co,k.handle_left,k.handle_right]:p.x+=1
hind.hide_render=hind.hide_viewport=True;trim.hide_render=trim.hide_viewport=True
errors=[]
for j,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();e=float(abs(poses[j]-np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])).max());assert e<2e-5;errors.append(e)
for n,v in meshes.items():assert a.old.c.mesh_hash(bpy.data.objects[n])==v,('original mesh changed',n)
for n,v in mats.items():assert a.old.c.material_hash(bpy.data.materials[n])==v,('original material changed',n)
for n,v in actions.items():assert a.ac_sig(bpy.data.actions[n])==v,('original action changed',n)
s.frame_set(1);out=O/'Mameluke_R82_Fitted_Rear_Walk_Candidate.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(out),scene_sha256=sha(out),source_scene_sha256=I['source_sha256'],cloth_source=I['cloth_source'],cloth_sha256=I['cloth_sha256'],old_identical_whole_horse_gate='FAILED and retained: donor hind legs differ by up to62.55mm. This is not an unchanged whole-assembly transfer.',candidate_basis='Exact native Body/Torso/Torso2/Torso3/Back carrier; only displayed rear cloth and lower trim substituted; target horse/rider animation untouched. Donor native cloth is a candidate, not approval. Actual target leg contact and visual review remain required.',carrier_checks=carrier_error,target_pose_checks=errors,protected_meshes=meshes,protected_materials=mats,protected_actions=actions,new_display_objects=[o.name for o in loaded],hidden_originals=[hind.name,trim.name],author_review='pending',contacts='untested',installed=False),indent=2));print('## independent rear garment candidate saved',out,flush=True)
