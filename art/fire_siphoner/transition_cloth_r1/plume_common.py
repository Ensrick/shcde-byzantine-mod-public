"""Native Blender cloth on unit-scale copies of the real 36 plume strands."""
import bpy,math,heapq,json
from pathlib import Path
import numpy as np
from mathutils import Matrix
HERE=Path(__file__).resolve().parent
PLUME='IB_Helmet10_plume'
COLLIDERS=('IB_Helmet10_shell','CC0_Head_Only','FS_Fantasy_Scaled_Torso_Skirt','FS_Preserved_Tunic_Shoulders','FS_Padded_Armhole_Lining','Male_Peasant_Arms')

def anchors(obj):
 rows=json.loads((HERE/'inspection.json').read_text())['plume'];co=np.array([v.co[:] for v in obj.data.vertices]);assert len(co)==2268
 scale=np.linalg.norm(np.array(obj.matrix_basis.to_3x3()),axis=0);assert np.max(np.abs(scale-70))<.001
 neighbors={v.index:[] for v in obj.data.vertices}
 for edge in obj.data.edges:
  a,b=edge.vertices;d=float(np.linalg.norm((co[a]-co[b])*scale));neighbors[a].append((b,d));neighbors[b].append((a,d))
 weights={};distances={};seeds=[]
 for component in rows['components']:
  ids=set(component['ids']);assert len(ids)==63
  # The strands arc over the crest. Their highest vertex is NOT the helmet
  # attachment: the real root is the front terminal section at minimum local Y.
  seed=min(ids,key=lambda i:co[i,1]);seeds.append(seed);dist={seed:0.};todo=[(0.,seed)]
  while todo:
   d,i=heapq.heappop(todo)
   if d>dist[i]+1e-12:continue
   for j,length in neighbors[i]:
    if j not in ids:continue
    new=d+length
    if new<dist.get(j,float('inf')):dist[j]=new;heapq.heappush(todo,(new,j))
  assert len(dist)==63
  for i,d in dist.items():
   distances[i]=d
   if d<=.025:weights[i]=1.
   elif d<.045:weights[i]=1.-(d-.025)/.020
 assert len(seeds)==36 and 36<len(weights)<1134
 root_weights=dict(weights);full_pins=[i for i,w in weights.items() if w>.99999]
 # Horsehair has a supported crest rather than a loose flat flag. A soft goal
 # throughout each strand retains the authored curved bundle while still
 # letting the real cloth solver respond to gravity and head acceleration.
 weights={i:max(root_weights.get(i,0.),.55) for i in neighbors}
 return {'seeds':seeds,'weights':weights,'root_weights':root_weights,'full_pins':full_pins,'distances':distances,'scale':scale.tolist(),'method':'Each real 63-vertex strand: front terminal root (minimum local Y), full pin <=25 mm, taper at 45 mm; remaining horsehair has 0.55 soft rest-shape goal support.'}

def setup(scene):
 original=bpy.data.objects[PLUME];data=anchors(original);basis=original.matrix_basis.copy();unit=70.
 mesh=original.data.copy();mesh.name='FS_Plume_Native_Physics_R1';co=np.array([v.co[:] for v in mesh.vertices])*unit;mesh.vertices.foreach_set('co',co.astype(np.float32).ravel());mesh.update()
 sim=bpy.data.objects.new('FS_Plume_Native_Physics_R1',mesh);scene.collection.objects.link(sim);sim.parent=original.parent;sim.parent_type=original.parent_type;sim.parent_bone=original.parent_bone;sim.matrix_parent_inverse=original.matrix_parent_inverse.copy();sim.matrix_basis=basis@Matrix.Scale(1./unit,4);sim.hide_render=True
 group=sim.vertex_groups.new(name='FS_Plume_Helmet_Root_R1')
 for i,w in data['weights'].items():group.add([i],w,'REPLACE')
 exclusion=sim.vertex_groups.new(name='FS_Plume_Root_Collision_Exclusion_R1');exclusion.add(list(data['root_weights']),1.,'REPLACE')
 collision_collection=bpy.data.collections.new('FS_Plume_Collision_Collection_R1');scene.collection.children.link(collision_collection)
 added=[];skipped=[]
 for name in COLLIDERS:
  obj=bpy.data.objects[name];assert obj.type=='MESH'
  if obj.hide_render:
   assert name not in ('IB_Helmet10_shell','CC0_Head_Only','FS_Fantasy_Scaled_Torso_Skirt'),('Missing essential visible collider',name)
   skipped.append(name);continue
  collision_collection.objects.link(obj);mod=obj.modifiers.new('FS_Plume_Collision_R1','COLLISION');obj.collision.thickness_outer=.001;obj.collision.thickness_inner=.001;obj.collision.cloth_friction=3.;added.append((obj,mod))
 me=bpy.data.meshes.new('FS_Plume_Ground_R1');me.from_pydata([(-5,-5,-.004),(5,-5,-.004),(5,5,-.004),(-5,5,-.004)],[],[(0,1,2,3)])
 ground=bpy.data.objects.new('FS_Plume_Ground_R1',me);scene.collection.objects.link(ground);collision_collection.objects.link(ground);ground.hide_render=True;ground.modifiers.new('FS_Plume_Ground_Collision_R1','COLLISION');ground.collision.thickness_outer=.001;ground.collision.cloth_friction=4.
 cloth=sim.modifiers.new('FS_Native_Plume_Cloth_R1','CLOTH');s=cloth.settings;s.quality=8;s.mass=.003;s.air_damping=8.;s.vertex_group_mass=group.name;s.pin_stiffness=50.
 s.tension_stiffness=80.;s.compression_stiffness=80.;s.shear_stiffness=40.;s.bending_stiffness=2.;s.tension_damping=12.;s.compression_damping=12.;s.shear_damping=12.;s.bending_damping=12.;s.use_dynamic_mesh=False
 s.effector_weights.all=1.
 for field in s.effector_weights.bl_rna.properties:
  if field.type=='FLOAT' and field.identifier not in ('all','gravity'):setattr(s.effector_weights,field.identifier,0.)
 s.effector_weights.gravity=1.;s.effector_weights.wind=0.;s.effector_weights.turbulence=0.
 c=cloth.collision_settings;c.use_collision=True;c.use_self_collision=False;c.distance_min=.001;c.collision_quality=6;c.collection=collision_collection;c.vertex_group_object_collisions=exclusion.name
 scene.gravity=(0.,0.,-9.81)
 settings={k:getattr(s,k) for k in ('quality','mass','air_damping','pin_stiffness','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','compression_damping','shear_damping','bending_damping','use_dynamic_mesh')}
 settings.update(wind=0.,turbulence=0.,other_fields=0.,all_field_multiplier=1.,gravity=1.,self_collision=False,colliders=[o.name for o,m in added]+[ground.name],excluded_hidden_underlayers=skipped,collision_margin_m=.001,simulation_scale=1.,original_scale=70.)
 return original,sim,cloth,data,settings,added,ground,collision_collection

def evaluated(obj):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();co=np.empty((len(me.vertices),3));me.vertices.foreach_get('co',co.ravel());ev.to_mesh_clear();return co

def simulate(scene,sim,cloth,original,total):
 for im in bpy.data.images:
  if im.packed_file:im.buffers_free()
 cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=total;cloth.point_cache.use_disk_cache=False
 with bpy.context.temp_override(object=sim,active_object=sim,point_cache=cloth.point_cache):bpy.ops.ptcache.free_bake()
 states=[];world=[]
 for frame in range(1,total+1):
  scene.frame_set(frame);bpy.context.view_layer.update();co=evaluated(sim)
  assert len(co)==len(original.data.vertices) and np.isfinite(co).all()
  # The simulator's mesh is in metre-scale coordinates. Preserve visible object's
  # original 70x transform and every UV/topology/material with local cached shapes.
  transform=original.matrix_world.inverted()@sim.matrix_world
  arr=co@np.array(transform.to_3x3()).T+np.array(transform.translation);states.append(arr)
  arr_world=co@np.array(sim.matrix_world.to_3x3()).T+np.array(sim.matrix_world.translation);world.append(arr_world)
  if frame%30==0:print('NATIVE PLUME',frame,'/',total,flush=True)
 return np.array(states),np.array(world)

def clear(sim,added,ground,collection):
 for obj,mod in added:obj.modifiers.remove(mod)
 bpy.data.objects.remove(sim,do_unlink=True);bpy.data.objects.remove(ground,do_unlink=True);bpy.data.collections.remove(collection)
