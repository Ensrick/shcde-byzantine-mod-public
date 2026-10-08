"""Independent native cloth trial: fixed world rest, sewn seam only, positive clock.

Read the approved returned R9 scene. Never change its body/weapon motion. Save
raw solver geometry and an independent replay bake alongside editable setup.
"""
import bpy,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
P=Path(__file__).parent;sys.path.insert(0,str(P.parents[1]/'tools'))
import gear_kit as gk,anim_cookbook as ac
SOURCE=Path(bpy.data.filepath);OUT=Path(sys.argv[-1]);assert not OUT.exists(),OUT
OUT.mkdir(parents=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=bpy.data.objects['Lord_Full_Cloak'];start=scene.frame_start;source_duration=scene.frame_end-start;source_fps=scene.render.fps
clock_scale=int(globals().get('CLOTH_CLOCK_SCALE',1));assert clock_scale in [1,2,4]
duration=source_duration*clock_scale;fps=source_fps*clock_scale
# Retain unused source datablocks too: save/reopen otherwise purges an archived
# zero-user mace material and makes semantic preservation fail.
for collection in [bpy.data.materials,bpy.data.actions,bpy.data.images]:
 for block in collection:block.use_fake_user=True
scene.frame_set(start);bpy.context.view_layer.update()
protected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o!=old]
# Store actual displayed body/weapon for every original whole frame, including recovery.
reference={o.name:[] for o in protected};chest_transforms=[]
for tick in range(duration+1):
 f=start+tick/clock_scale
 scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 for o in protected:reference[o.name].append(gk.world_mesh(o)[0])
 pb=rig.pose.bones['spine_03'];chest_transforms.append(rig.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@rig.matrix_world.inverted())
scene.frame_set(start);bpy.context.view_layer.update()
for m in old.modifiers:
 if m.type in ['CLOTH','SOLIDIFY']:m.show_viewport=False
q,_=gk.world_mesh(old);assert len(q)==2156
rows,cols=44,49;q=q.reshape(rows,cols,3)
# Remove manufactured deep accordion ridges from the trial's initial shape.
# Retain the fitted perimeter/length, material and UV parameterization.
axis=rig.matrix_world@((rig.pose.bones['spine_01'].head+rig.pose.bones['spine_03'].head)/2)
for i in range(rows):
 for j in range(cols):
  d=q[i,j,:2]-np.array([axis.x,axis.y]);n=np.linalg.norm(d)
  depth=.08*i/(rows-1)*.5*(1-math.cos(2*math.pi*7*j/(cols-1)))
  if n>1e-6:q[i,j,:2]-=depth*d/n
# Coarser sheet follows the same original fitted cut; no original mesh changed.
rr=np.linspace(0,rows-1,33);cc=np.linspace(0,cols-1,33)
grid=np.zeros((len(rr),len(cc),3))
for i,a in enumerate(rr):
 for j,b in enumerate(cc):
  ia=min(int(a),rows-2);ib=min(int(b),cols-2);u=a-ia;v=b-ib
  grid[i,j]=(1-u)*((1-v)*q[ia,ib]+v*q[ia,ib+1])+u*((1-v)*q[ia+1,ib]+v*q[ia+1,ib+1])
rows,cols=grid.shape[:2]
# Opt-in fitting allowance for the attack sources' shoulder mantle overlap.
# This moves the new cape seam only, fading over four rows. The source mantle,
# rig and all approved body/weapon motion remain unchanged.
collar_rearward=float(globals().get('COLLAR_REARWARD_M',0.0))
assert 0<=collar_rearward<=.06
for row in range(4):grid[row,:,1]+=collar_rearward*(1-row/4)
mantle_bind=bool(globals().get('MANTLE_SURFACE_BIND',False));surface_bindings={}
if mantle_bind:
 from mathutils.bvhtree import BVHTree
 mantle=bpy.data.objects['Broad shoulder drape and clasp fronts']
 mv,mt=gk.world_mesh(mantle);tree=BVHTree.FromPolygons(mv.tolist(),mt.tolist(),all_triangles=True)
 for j in range(cols):
  point,normal,face,distance=tree.find_nearest(Vector(grid[0,j]))
  assert face is not None
  ids=np.array(mt[face],dtype=int);a,b,c=mv[ids]
  u,v=np.linalg.lstsq(np.stack([b-a,c-a],axis=1),np.array(point)-a,rcond=None)[0]
  weights=np.array([1-u-v,u,v])
  n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
  sign=1 if np.dot(n,np.array(point)-np.array([axis.x,axis.y,axis.z]))>=0 else -1
  surface_bindings[j]=(ids,weights,sign)
  fitted=np.array(point)+n*sign*.012
  delta=fitted-grid[0,j].copy()
  for row in range(4):grid[row,j]+=delta*(1-row/4)
N=rows*cols;faces=[(i*cols+j,i*cols+j+1,(i+1)*cols+j+1,(i+1)*cols+j) for i in range(rows-1) for j in range(cols-1)]
mesh=bpy.data.meshes.new('Lord R10 independent free fabric');mesh.from_pydata(grid.reshape(-1,3).tolist(),[],faces);mesh.update()
uv=mesh.uv_layers.new(name='UVMap')
for poly in mesh.polygons:
 poly.use_smooth=True
 for li,vi in zip(poly.loop_indices,poly.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
for m in old.data.materials:mesh.materials.append(m)
cape=bpy.data.objects.new('Lord_R10_Native_Free_Cloak',mesh);scene.collection.objects.link(cape)
pins=list(range(cols));group=cape.vertex_groups.new(name='Neckline only');group.add(pins,1,'REPLACE')
basis=cape.shape_key_add(name='Fixed fitted Basis');flat=cape.shape_key_add(name='Fixed flat fabric rest');flat.value=0
z=0
for i in range(rows):
 seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[i],axis=0),axis=1))];seg-=seg[-1]/2
 if i:z-=float(np.linalg.norm(grid[i]-grid[i-1],axis=1).mean())
 for j in range(cols):flat.data[i*cols+j].co=(seg[j],0,z)
# All collar targets follow the unchanged original chest motion. The free sheet
# never receives an Armature modifier, whole-body goals or changing rest lengths.
pb=rig.pose.bones['spine_03'];T=rig.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@rig.matrix_world.inverted();bindings={i:T.inverted()@Vector(grid.reshape(-1,3)[i]) for i in pins}
CYCLIC='Walk' in SOURCE.stem;WARM=60*clock_scale+3*duration if CYCLIC else 60*clock_scale;SHIFT=WARM-start*clock_scale;END=WARM+duration
def warm_phase(clock):return 0 if clock<=60*clock_scale else (clock-WARM)%duration
for clock in range(1,END+1):
 phase=warm_phase(clock) if clock<WARM else clock-WARM;T=chest_transforms[phase]
 key=cape.shape_key_add(name=f'Sewn target {clock:03d}')
 for i,p in bindings.items():
  if mantle_bind:
   ids,weights,sign=surface_bindings[i];triangle=reference[mantle.name][phase][ids]
   a,b,c=triangle;n=np.cross(b-a,c-a);n/=np.linalg.norm(n)
   key.data[i].co=weights@triangle+n*sign*.012
  else:key.data[i].co=T@p
 key.value=0;key.keyframe_insert('value',frame=clock-1);key.value=1;key.keyframe_insert('value',frame=clock);key.value=0;key.keyframe_insert('value',frame=clock+1)
for fc in ac.channelbag(cape.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
# Private active collisions only. Do not edit original displayed object's modifiers.
coll=bpy.data.collections.new('Lord R10 actual visible cloth colliders');scene.collection.children.link(coll)
collider_names=['Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Varangian_Armour_Torso','Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_BG','Broad shoulder drape and clasp fronts','R2 physical cloak | Shoulder wrap']
colliders=[]
for n in collider_names:
 src=bpy.data.objects.get(n)
 if not src or src.hide_render:continue
 ob=src.copy();ob.name='R10 active collision '+n;coll.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
 for m in list(ob.modifiers):
  if m.type=='COLLISION':ob.modifiers.remove(m)
 ob.modifiers.new('R10 enabled body collision','COLLISION');ob.collision.thickness_outer=.004;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False;colliders.append(ob)
assert len(colliders)>=8
# Shift only active animations in this private scene; retain original actions.
owners=list(bpy.data.objects)+[d.shape_keys for d in bpy.data.meshes if d.shape_keys];copies={}
for owner in owners:
 if owner==cape.data.shape_keys:continue
 ad=owner.animation_data
 if not ad or not ad.action:continue
 original=ad.action
 if original not in copies:
  a=original.copy();a.name='Lord R10 cloth clock '+original.name;copies[original]=a
  for layer in a.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for fc in bag.fcurves:
      # Store source curve samples before adding warmup loops. Freeze existing
      # Bezier handles so earlier warm keys cannot alter the approved action.
      source_values=[fc.evaluate(start+warm_phase(clock)/clock_scale) for clock in range(1,WARM)] if CYCLIC else []
      for k in fc.keyframe_points:
       left=k.handle_left.copy();right=k.handle_right.copy();k.handle_left_type=k.handle_right_type='FREE';k.handle_left=left;k.handle_right=right;k.co.x=k.co.x*clock_scale+SHIFT;k.handle_left.x=k.handle_left.x*clock_scale+SHIFT;k.handle_right.x=k.handle_right.x*clock_scale+SHIFT
      if CYCLIC:
       for clock,value in enumerate(source_values,1):key=fc.keyframe_points.insert(clock,value,options={'FAST'});key.interpolation='LINEAR'
       fc.update()
 slot_handle=ad.action_slot.handle if ad.action_slot else None;ad.action=copies[original]
 if slot_handle is not None:ad.action_slot=next(s for s in ad.action.slots if s.handle==slot_handle)
old.hide_render=True;old.hide_set(True)
for m in old.modifiers:
 if m.type=='CLOTH':m.show_viewport=m.show_render=False
cl=cape.modifiers.new('R10 real native gravity Cloth','CLOTH');s=cl.settings;s.quality=12;s.mass=.05;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=15;s.bending_stiffness=.05;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.2;s.vertex_group_mass=group.name;s.pin_stiffness=1;s.rest_shape_key=flat;s.use_dynamic_mesh=False
for p in s.effector_weights.bl_rna.properties:
 if p.type=='FLOAT' and not p.is_readonly:setattr(s.effector_weights,p.identifier,1 if p.identifier in ['all','gravity'] else 0)
headwind=float(globals().get('HEADWIND_STRENGTH',0.0));assert headwind>=0
if headwind:
 fields=bpy.data.collections.new('Lord isolated steady forward headwind');scene.collection.children.link(fields)
 bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0))
 wind=bpy.context.object;wind.name='Lord R11 steady headwind'
 for collection in list(wind.users_collection):collection.objects.unlink(wind)
 fields.objects.link(wind);wind.field.shape='PLANE';wind.field.strength=headwind;wind.field.noise=0;wind.field.flow=0
 s.effector_weights.collection=fields;s.effector_weights.wind=1
c=cl.collision_settings;c.collection=coll;c.use_collision=True;c.collision_quality=8;c.distance_min=.005;c.use_self_collision=True;c.self_distance_min=.002;c.friction=5
cl.point_cache.frame_start=1;cl.point_cache.frame_end=END
scene.gravity=(0,0,-9.81);scene.render.fps=fps;scene.frame_start=1;scene.frame_end=END;scene.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
setup=OUT/(SOURCE.stem+'_NATIVE_SETUP.blend');bpy.ops.wm.save_as_mainfile(filepath=str(setup),compress=True)
raw=[];checks=[];body_error=0
for f in range(1,END+1):
 scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);assert len(v)==N and np.isfinite(v).all();raw.append(v)
 if f>=WARM:
  i=f-WARM
  for o in protected:
   now,_=gk.world_mesh(o);ref=reference[o.name][i];assert now.shape==ref.shape,(o.name,f,now.shape,ref.shape)
   # Some preserved objects are deliberately completely masked. Verify their
   # empty topology remains empty; do not call them collision/anatomy coverage.
   if not len(ref):continue
   err=float(np.linalg.norm(now-ref,axis=1).max());body_error=max(body_error,err);assert err<.00001,(o.name,f,err)
 if f%10==0 or f in [WARM,END]:
  tree=gk.world_bvh(cape);crossings={o.name:len(tree.overlap(gk.world_bvh(o))) for o in protected};checks.append(dict(frame=f,crossings={n:k for n,k in crossings.items() if k},bounds=[v.min(0).tolist(),v.max(0).tolist()]));print('## R10 native cloak',f,END,'crossings',sum(crossings.values()),'hem',round(float(v[:,2].min()),3),flush=True)
  np.savez_compressed(OUT/'latest.npz',positions=v,frame=f);(OUT/'progress.json').write_text(json.dumps(checks,indent=2))
raw=np.array(raw);np.savez_compressed(OUT/'raw_cloth.npz',positions=raw,pins=np.array(pins))
cl.show_viewport=cl.show_render=False;cape.hide_render=True;cape.hide_set(True)
display=bpy.data.objects.new('Lord_R10_Raw_Cloth_Replay',mesh.copy());scene.collection.objects.link(display);display.shape_key_clear();display.data.vertices.foreach_set('co',raw[WARM-1].ravel());display.data.update();display.shape_key_add(name='Basis')
for f in range(WARM,END+1):
 key=display.shape_key_add(name=f'Native cloth {f:03d}');key.data.foreach_set('co',raw[f-1].ravel());key.value=0;key.keyframe_insert('value',frame=f-1);key.value=1;key.keyframe_insert('value',frame=f);key.value=0;key.keyframe_insert('value',frame=f+1)
for fc in ac.channelbag(display.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('2 mm cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_start=WARM;scene.frame_end=END;scene.frame_set(WARM);bpy.context.view_layer.update();candidate=OUT/(SOURCE.stem+'_CLOTH_REVIEW.blend');bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report=dict(source=str(SOURCE),source_sha256=sha(SOURCE),candidate=str(candidate),candidate_sha256=sha(candidate),setup=str(setup),setup_sha256=sha(setup),raw_sha256=sha(OUT/'raw_cloth.npz'),source_start=start,shift=SHIFT,review_frames=[WARM,END],fps=fps,cloth_vertices=N,pins=len(pins),warmup_cycles=3 if CYCLIC else 0,collar_rearward_m=collar_rearward,maximum_body_weapon_error_m=body_error,raw_checks=checks,protected_objects=list(reference),empty_masked_objects=[n for n,r in reference.items() if not any(len(q) for q in r)],colliders=[o.name for o in colliders],wind_noise=False,headwind=dict(strength=headwind,flow=0,noise=0,direction=[0,1,0],isolated=bool(headwind)),recipe_sha256=sha(Path(__file__)),author_approved=False,scope='Cloak-only native simulation; original motion surface comparison at every integer frame. No sprite export or game install.')
report['seam_binding']='Displayed shoulder-mantle triangles + 12mm outward normal' if mantle_bind else 'Original spine_03 chest matrix'
report.update(clock_scale=clock_scale,source_fps=source_fps,source_duration_frames=source_duration)
(OUT/'report.json').write_text(json.dumps(report,indent=2));print('## R10 cloth review saved',candidate,flush=True)
