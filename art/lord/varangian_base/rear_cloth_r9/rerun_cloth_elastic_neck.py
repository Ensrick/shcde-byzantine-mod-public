"""Re-simulate a frozen H21 setup with a scoped physical change, raw replay only."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools')]
import gear_kit as gk,anim_cookbook as ac

profile_path=Path(sys.argv[-2]);profile=json.loads(profile_path.read_bytes())
OUT=Path(sys.argv[-1]);assert not OUT.exists();OUT.mkdir(parents=True)
input_scene=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(input_scene)==profile['input_setup_sha256']
prior=json.loads((input_scene.parent/'report.json').read_text())
scene=bpy.context.scene;WARM,END=prior['review_frames'];N=prior['cloth_vertices'];fps=prior['fps']
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];mesh=cape.data
cl=next(m for m in cape.modifiers if m.type=='CLOTH');cl.show_viewport=False
group=cape.vertex_groups[cl.settings.vertex_group_mass]
base_anchors={0,23,24,247,248,110,112,334,336}
original_pins=[v.index for v in mesh.vertices if any(q.group==group.index and q.weight>.99 for q in v.groups)]
assert len(original_pins)==46 and base_anchors<=set(original_pins)
soft=sorted(set(original_pins)-base_anchors);group.add(soft,profile['neck_weight'],'REPLACE')
(OUT/'attachment_change.json').write_text(json.dumps(dict(hard=sorted(base_anchors),elastic=soft,weight=profile['neck_weight'],native_effective_goal=profile['neck_weight']**4,scope='Keep original9 shoulder/clasp/back hard targets. Make37 later-added neck targets elastic using native goal springs. Retain fitted starting geometry and all collisions/body/actions/materials; no output edits.'),indent=2))
pins=sorted(v.index for v in mesh.vertices if any(q.group==group.index and q.weight>.99 for q in v.groups))
assert len(pins)==9 and len(mesh.vertices)==N==1003
protected=[bpy.data.objects[n] for n in prior['protected_objects']]
reference={o.name:[] for o in protected}
for f in range(WARM,END+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for ob in protected:reference[ob.name].append(gk.world_mesh(ob)[0])
# This variant changes collision-response settings only; it does NOT remove
# collisions, project cloth output, smooth replay, or modify any body/action.
assert profile['variant']=='elastic_neck_constraints'
c=cl.collision_settings
assert c.use_collision and c.use_self_collision
old_settings={q:getattr(c,q) for q in ['impulse_clamp','self_impulse_clamp','collision_quality','distance_min','self_distance_min']}
c.impulse_clamp=profile['object_impulse_clamp'];c.self_impulse_clamp=profile['self_impulse_clamp']
assert abs(c.impulse_clamp-profile['object_impulse_clamp'])<1e-6
assert abs(c.self_impulse_clamp-profile['self_impulse_clamp'])<1e-6
new_settings={q:getattr(c,q) for q in old_settings}
(OUT/'settings_change.json').write_text(json.dumps(dict(before=old_settings,after=new_settings,profile_sha256=sha(profile_path),source_setup=str(input_scene),source_setup_sha256=sha(input_scene),scope='37 neck targets become elastic at declared native weight; original9 hard anchors, rest geometry and native collision response retained. Same body/actions/materials/wind.'),indent=2))
cl.show_viewport=cl.show_render=True
scene.frame_start=1;scene.frame_end=END;scene.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
setup=OUT/'Lord_Right_R9_NATIVE_SETUP.blend';bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
raw=[];checks=[];body_error=0.
for f in range(1,END+1):
 scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape)
 assert v.shape==(N,3) and np.isfinite(v).all();raw.append(v)
 if f>=WARM:
  for ob in protected:
   q,_=gk.world_mesh(ob);r=reference[ob.name][f-WARM];assert q.shape==r.shape
   if len(q):
    error=float(np.linalg.norm(q-r,axis=1).max());body_error=max(body_error,error);assert error<1e-5,(ob.name,f,error)
 if f%10==0 or f in [WARM,END]:
  tree=gk.world_bvh(cape);contacts={ob.name:len(tree.overlap(gk.world_bvh(ob))) for ob in protected}
  checks.append(dict(frame=f,crossings={n:k for n,k in contacts.items() if k},bounds=[v.min(0).tolist(),v.max(0).tolist()]))
  np.savez_compressed(OUT/'latest.npz',positions=v,frame=f);(OUT/'progress.json').write_text(json.dumps(checks,indent=2))
  print('## R9 native',f,'contacts',sum(contacts.values()),'hem',round(float(v[:,2].min()),3),flush=True)
raw=np.array(raw);np.savez_compressed(OUT/'raw_cloth.npz',positions=raw,pins=np.array(pins))
cl.show_viewport=cl.show_render=False;cape.hide_render=True;cape.hide_set(True)
display=bpy.data.objects.new('Lord_R10_Raw_Cloth_Replay',mesh.copy());scene.collection.objects.link(display)
display.shape_key_clear();display.data.vertices.foreach_set('co',raw[WARM-1].ravel());display.data.update();display.shape_key_add(name='Basis')
for f in range(WARM,END+1):
 key=display.shape_key_add(name=f'Native cloth {f:03d}');key.data.foreach_set('co',raw[f-1].ravel())
 key.value=0;key.keyframe_insert('value',frame=f-1);key.value=1;key.keyframe_insert('value',frame=f);key.value=0;key.keyframe_insert('value',frame=f+1)
for fc in ac.channelbag(display.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('2 mm cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_start=WARM;scene.frame_end=END;scene.frame_set(WARM);bpy.context.view_layer.update()
candidate=OUT/'Lord_Right_R9_CLOTH_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report={k:prior[k] for k in ['source','source_sha256','source_start','shift','fps','source_fps','source_duration_frames','clock_scale','protected_objects','empty_masked_objects','colliders','headwind','wind_noise','cloth_parameters','replaced_visible_cloak_objects']}
report.update(candidate=str(candidate),candidate_sha256=sha(candidate),setup=str(setup),setup_sha256=sha(setup),raw_sha256=sha(OUT/'raw_cloth.npz'),review_frames=[WARM,END],cloth_vertices=N,pins=len(pins),maximum_body_weapon_error_m=body_error,raw_checks=checks,recipe_effective_sha256=sha(__file__),profile_sha256=sha(profile_path),native_cloth_scope='Whole shoulder mantle and lower cape',author_approved=False,scope='Native Cloth resimulation of frozen H21 setup; elastic neck-attachment comparison; no raw smoothing/projection/body edits/export/install.')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
print('## R9 saved',candidate,flush=True)
