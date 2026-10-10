"""Transfer native walking rear cloth from the common original horse armor."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());B=json.loads((a.R/'art/cataphract/review/fitted_walk_barding_r59/build_walk.json').read_text());source=Path(B['scene']);assert a.sha(source)==B['sha256'];assert a.sha(S['scene'])==S['scene_sha256'];P=a.O/'hind_native_walk';P.mkdir(exist_ok=True)
# Exact common horse geometry must match at independently evaluated gait phases.
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;reference=[]
for f in range(33):
 s.frame_set(f);bpy.context.view_layer.update();reference.append(np.array(a.old.bulk_surface.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])[0]))
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];hind=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];original_names=set(bpy.data.objects.keys());original_materials={m.name:a.old.c.material_hash(m) for m in bpy.data.materials};original_meshes={o.name:a.old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};original_actions={ac.name:a.ac_sig(ac) for ac in bpy.data.actions};bones=[];horse_error=[]
for f in range(33):
 s.frame_set(f+1);bpy.context.view_layer.update();q=np.array(a.old.bulk_surface.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])[0]);assert q.shape==reference[f].shape;delta=float(np.abs(q-reference[f]).max());horse_error.append(delta);assert delta<2e-5,('common gait surface differs',f,delta)
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();bones.append(np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]))
s.frame_set(1);bpy.context.view_layer.update();old_materials=[z.material for z in hind.material_slots];trim=bpy.data.objects['Cataphract_R10_Hind_Leather_Hem'];trim_materials=[z.material for z in trim.material_slots];names=['R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges']
with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.objects=names
loaded=dst.objects;assert all(loaded)
for name,o in zip(names,loaded):
 s.collection.objects.link(o);o.name='Mameluke_R81d_'+name;o.hide_render=o.hide_viewport=False
 mats=old_materials if name.startswith('R50_Physics_') else trim_materials
 assert len(mats)==len(o.material_slots),(name,len(mats),len(o.material_slots))
 for j,m in enumerate(mats):o.material_slots[j].link='DATA';o.material_slots[j].material=m
 assert o.data.shape_keys and o.data.shape_keys.animation_data.action
 ac=o.data.shape_keys.animation_data.action.copy();ac.name='Mameluke_R81d_'+ac.name;o.data.shape_keys.animation_data.action=ac
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   for p in [k.co,k.handle_left,k.handle_right]:p.x+=1
hind.hide_render=hind.hide_viewport=True;trim.hide_render=trim.hide_viewport=True
# Original panels/UV/weights/materials/actions retained exactly; replaced displayed
# rear walking surface uses the same armor template's actual native cloth loop.
pose_errors=[]
for i,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();delta=a.err(bones[i],[o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]);assert delta<2e-5;pose_errors.append(delta)
for n,v in original_meshes.items():assert a.old.c.mesh_hash(bpy.data.objects[n])==v,('original mesh changed',n)
for n,v in original_materials.items():assert a.old.c.material_hash(bpy.data.materials[n])==v,('original material changed',n)
for n,v in original_actions.items():assert a.ac_sig(bpy.data.actions[n])==v,('original action changed',n)
s.frame_set(1);out=P/'Mameluke_R81d_Slow_Walk_Native_Rear_Cloth.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'hind_native_walk.json').write_text(json.dumps(dict(source_scene_sha256=S['scene_sha256'],walking_cloth_source=str(source),walking_cloth_source_sha256=B['sha256'],source_recipe_sha256=a.sha(a.R/'art/cataphract/review/fitted_walk_barding_r59/build.py'),scene=str(out),scene_sha256=a.sha(out),derived_objects=[o.name for o in loaded],display_hidden_original_objects=[hind.name,trim.name],common_horse_surface_checks=horse_error,protected_whole_rider_horse_pose_checks=pose_errors,original_meshes=len(original_meshes),original_materials=len(original_materials),original_actions=len(original_actions),scope='Actual R59 native rear walking cloth and sewn lower trim from shared original horse-armor template; original Mameluke material slots retained. Original raw Mameluke source geometry preserved hidden. Identical real visible horse gait required; no new armor solver/cape/head/rider transfer, no source approval inferred.',author_review='pending',installed=False),indent=2));print('## shared native rear walk cloth copied, actual horse surface max error',max(horse_error),flush=True)
