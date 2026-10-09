"""One connected physical cloak: fitted mantle, seam and cape respond together.

Start from the retained straight-join source, whose non-cloak body is verified.
Keep its entire rig/action/assets archived. Only a new garment is simulated.
Neckline pins follow chest; all other cloth, including shoulder hem, is free.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk,anim_cookbook as ac
source=Path(bpy.data.filepath);prior=json.loads((source.parent/'report.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)==prior['candidate_sha256'] and source.parent.name=='sewn_v1'
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
scene=bpy.context.scene;lo,hi=prior['review_frames'];assert [lo,hi]==[120,444]
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=bpy.data.objects['Lord_R11_Continuous_Cloak']
for blocks in [bpy.data.materials,bpy.data.actions,bpy.data.images]:
 for block in blocks:block.use_fake_user=True
protected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=old]
references={o.name:[] for o in protected};chest=[]
for f in range(lo,hi+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for o in protected:references[o.name].append(gk.world_mesh(o)[0])
 chest.append((rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy())
scene.frame_set(lo);bpy.context.view_layer.update();old_solid=next(m for m in old.modifiers if m.type=='SOLIDIFY');old_solid.show_viewport=False
v,tri=gk.world_mesh(old);assert len(v)==2580
mesh=old.data.copy();mesh.name='R14 connected physical cloak source';mesh.shape_keys and None
cloth=bpy.data.objects.new('Lord_R14_Unified_Native_Cloth',mesh);scene.collection.objects.link(cloth);cloth.shape_key_clear();cloth.data.vertices.foreach_set('co',v.ravel());cloth.data.update()
old_solid.show_viewport=True;old.hide_render=True;old.hide_set(True)
for ob in scene.objects:
 for modifier in ob.modifiers:
  if modifier.type=='CLOTH':modifier.show_viewport=modifier.show_render=False
pins=np.flatnonzero((np.abs(v[:,0])<.1)&(np.abs(v[:,1])<.15)&(v[:,2]>1.38)).tolist()
assert len(pins)==29 and all(i<1491 for i in pins),pins
group=cloth.vertex_groups.new(name='Actual neckline29 only');group.add(pins,1,'REPLACE')
cloth.shape_key_add(name='Connected fitted Basis');rest=cloth.shape_key_add(name='Fixed connected fabric rest');rest.value=0
local={i:chest[0].inverted()@Vector(v[i]) for i in pins}
for f in range(1,hi+1):
 T=chest[max(f-lo,0)];key=cloth.shape_key_add(name=f'Neckline target {f:03d}')
 for i,p in local.items():key.data[i].co=T@p
 for frame,value in [(f-1,0),(f,1),(f+1,0)]:key.value=value;key.keyframe_insert('value',frame=frame)
for fc in ac.channelbag(cloth.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
coll=bpy.data.collections.new('R14 unified actual body collisions');scene.collection.children.link(coll);colliders=[]
for original in protected:
 if not len(references[original.name][0]):continue
 ob=original.copy();ob.name='R14 unified collision '+original.name;coll.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
 for m in list(ob.modifiers):
  if m.type=='COLLISION':ob.modifiers.remove(m)
 ob.modifiers.new('R14 actual body collision','COLLISION');ob.collision.thickness_outer=.010;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False;colliders.append(ob)
floor_mesh=bpy.data.meshes.new('R14 unified floor');floor_mesh.from_pydata([(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[],[(0,1,2,3)]);floor_mesh.update()
floor=bpy.data.objects.new('R14 unified floor at z0',floor_mesh);coll.objects.link(floor);floor.hide_render=True;floor.display_type='WIRE';floor.modifiers.new('R14 floor collision','COLLISION');floor.collision.thickness_outer=.004;floor.collision.thickness_inner=.001;floor.collision.cloth_friction=.05;floor.collision.use_culling=False
cl=cloth.modifiers.new('R14 complete cloak native Cloth','CLOTH');s=cl.settings
s.quality=24;s.mass=.05;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=15;s.bending_stiffness=.0125;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.08;s.vertex_group_mass=group.name;s.pin_stiffness=1;s.rest_shape_key=rest;s.use_dynamic_mesh=False
for prop in s.effector_weights.bl_rna.properties:
 if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
c=cl.collision_settings;c.collection=coll;c.use_collision=True;c.collision_quality=12;c.distance_min=.005;c.use_self_collision=True;c.self_distance_min=.002;c.friction=5
cl.point_cache.frame_start=1;cl.point_cache.frame_end=hi;scene.gravity=(0,0,-9.81);scene.render.fps=60;scene.frame_start=1;scene.frame_end=hi;scene.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
setup=out/'Lord_Death_Unified_NATIVE_SETUP.blend';bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
samples=[];observations=[];body_error=0
for f in range(1,hi+1):
 scene.frame_set(f);bpy.context.view_layer.update();q,t=gk.world_mesh(cloth);assert len(q)==len(v) and np.isfinite(q).all();samples.append(q)
 if f>=lo:
  for ob in protected:
   now,_=gk.world_mesh(ob);ref=references[ob.name][f-lo];assert now.shape==ref.shape
   if len(ref):body_error=max(body_error,float(np.linalg.norm(now-ref,axis=1).max()));assert body_error<1e-5
 if f%10==0 or f in [lo,hi]:
  tree=gk.world_bvh(cloth);hits={o.name:len(tree.overlap(gk.world_bvh(o))) for o in protected if len(references[o.name][0])};hits={n:k for n,k in hits.items() if k};observations.append(dict(frame=f,crossings=hits,minimum_z=float(q[:,2].min())))
  (out/'progress.json').write_text(json.dumps(observations,indent=2));print('## Unified cloak',f,hi,'pairs',sum(hits.values()),'z',round(float(q[:,2].min()),4),flush=True)
samples=np.array(samples);np.savez_compressed(out/'raw_cloth.npz',positions=samples,pins=np.array(pins));cl.show_viewport=cl.show_render=False;cloth.hide_render=True;cloth.hide_set(True)
display=bpy.data.objects.new('Lord_R14_Unified_Cloth_Replay',mesh.copy());scene.collection.objects.link(display);display.shape_key_clear();display.data.vertices.foreach_set('co',samples[lo-1].ravel());display.data.update();display.shape_key_add(name='Basis')
for f in range(lo,hi+1):
 key=display.shape_key_add(name=f'Native unified cloth {f:03d}');key.data.foreach_set('co',samples[f-1].ravel())
 for frame,value in [(f-1,0),(f,1),(f+1,0)]:key.value=value;key.keyframe_insert('value',frame=frame)
for fc in ac.channelbag(display.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('Unified cloak2mm shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_start=lo;scene.frame_end=hi;scene.frame_set(lo);bpy.context.view_layer.update();candidate=out/'Lord_Death_Unified_R14.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),setup=str(setup),setup_sha256=sha(setup),raw_sha256=sha(out/'raw_cloth.npz'),source_start=lo,shift=0,review_frames=[lo,hi],fps=60,clock_scale=1,cloth_vertices=len(v),pins=len(pins),protected_objects=list(references),maximum_body_weapon_error_m=body_error,raw_checks=observations,
 original_death_source_sha256=prior['original_death_source_sha256'],headwind=dict(strength=0),wind_noise=False,recipe_sha256=sha(__file__),author_approved=False,
 scope='Entire connected mantle/seam/cape is native simulated from fixed fitted rest,29 neckline pins and actual unchanged body/equipment/floor collisions. Original source data/actions retained. No raw projection/smoothing, cycle closure, sprites or install.')
(out/'report.json').write_text(json.dumps(report,indent=2));print('## Unified cloak saved',candidate,flush=True)
