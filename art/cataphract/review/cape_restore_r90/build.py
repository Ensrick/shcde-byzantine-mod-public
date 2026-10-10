"""Restore actual earlier cape, refit sewn edge/clasp, settle native cloth on static scale assembly."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
ref=json.loads((H/'restore_source.json').read_text(encoding='utf-8'));p=R/ref['target_scene'];assert c.sha(p)==ref['target_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];brooch=bpy.data.objects['Cataphract_Cloak_Brooch'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];changed=[cloth.name,brooch.name]
meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in scene.objects};rigs={o.name:c.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
q=np.load(W/'restored_source.npz')['world'];assert len(q)==len(cloth.data.vertices)==285;assert len(q)%15==0
v,t=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso']);bodytree=BVHTree.FromPolygons([Vector(x) for x in v],[tuple(x) for x in t],all_triangles=True)
pins=q[:15].copy();normals=[]
for i,point in enumerate(pins):
 if i==0:
  hit=bodytree.ray_cast(Vector((-.18,-.8,1.985)),Vector((0,1,0)),1.1)
 else:hit=bodytree.find_nearest(Vector(point),.13)
 assert hit[0] is not None,('No verified armor anchor',i);normal=hit[1].normalized();pins[i]=np.array(hit[0])+np.array(normal)*.010;normals.append(normal)
delta=pins-q[:15];assert np.linalg.norm(delta,axis=1).max()<.14,'Unexpected neck fit displacement'
initial=q.copy()
for i in range(len(q)):
 row,col=divmod(i,15);q[i]+=delta[col]*(1-row/(len(q)//15-1))**3
# Pin topology is unchanged. Replace only the bad death display, not source files.
cloth.animation_data_clear();cloth.shape_key_clear();cloth.data=cloth.data.copy();cloth.parent=None;cloth.matrix_parent_inverse=Matrix.Identity(4);cloth.matrix_world=Matrix.Identity(4);cloth.data.vertices.foreach_set('co',q.astype(np.float32).ravel());cloth.data.update()
cloth.shape_key_add(name='Basis')
# Restore the actual earlier tailoring method, not compressed folds as springs.
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pins,axis=0),axis=1))];length=float(arc[-1]);ROWS=len(q)//15
pattern=np.array([((arc[col]-length*.5)*(1-row/(ROWS-1))+(col/14-.5)*row/(ROWS-1),0,-1.17*row/(ROWS-1)) for row in range(ROWS) for col in range(15)])
flat=cloth.shape_key_add(name='Tailored_flat_rest_pattern');flat.data.foreach_set('co',pattern.astype(np.float32).ravel());flat.value=0
for m in list(cloth.modifiers):
 if m.type=='CLOTH':cloth.modifiers.remove(m)
post=[(m,m.show_viewport,m.show_render) for m in cloth.modifiers]
for m,_,_ in post:m.show_viewport=m.show_render=False
# Single exterior sheets exclude internal overlapping armor and skin layers.
sys.path.insert(0,str(R/'art/cataphract/candidates/varangian_torso_r1'))
from native_cloak import exterior_field
collection=bpy.data.collections.new('R90 Exterior Scale Armor Cloth Colliders');scene.collection.children.link(collection);colliders=[]
names=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots','Cataphract_Helmet','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
groups={'back':names[:3],'top':names[3:]+['Kenchoo_Barding_Collider']}
for kind,members in groups.items():
 obs=[bpy.data.objects[n] for n in members if bpy.data.objects.get(n) and (not bpy.data.objects[n].hide_render or n=='Kenchoo_Barding_Collider')]
 a,tr=exterior_field(obs,kind);me=bpy.data.meshes.new('R90 exterior '+kind);me.from_pydata(a.tolist(),[],tr.tolist());proxy=bpy.data.objects.new('R90 exterior '+kind,me);collection.objects.link(proxy);proxy.hide_render=True;proxy.modifiers.new('Exterior anatomical collision surface','COLLISION');proxy.collision.thickness_outer=.006;proxy.collision.thickness_inner=.002;proxy.collision.use_culling=True;proxy.collision.use_normal=True;proxy.collision.damping=.6;proxy.collision.cloth_friction=8
 colliders.append({'sources':[o.name for o in obs],'vertices':len(a),'triangles':len(tr),'mesh':proxy.name})
 # Resolve only the initial layout; never push out the native result.
 tree=BVHTree.FromPolygons([Vector(v) for v in a],tr.tolist(),all_triangles=True)
 for i in range(15,len(q)):
  point=q[i];origin=Vector((point[0],1.5,point[2])) if kind=='back' else Vector((point[0],point[1],3.2));direction=Vector((0,-1,0)) if kind=='back' else Vector((0,0,-1));hit=tree.ray_cast(origin,direction)
  axis=1 if kind=='back' else 2
  if hit[0] is not None and point[axis]<hit[0][axis]+.025:q[i,axis]=hit[0][axis]+.025
# The saddle rim is a single rigid contact mesh, not an interpolated top sheet.
name='Cataphract_R6_Curved_Cantle';ob=bpy.data.objects[name];a,tr=gk.world_mesh(ob);me=bpy.data.meshes.new('R90 actual cantle contact');me.from_pydata(a.tolist(),[],tr.tolist());proxy=bpy.data.objects.new('R90 actual cantle contact',me);collection.objects.link(proxy);proxy.hide_render=True;proxy.modifiers.new('Actual rigid saddle collision','COLLISION');proxy.collision.thickness_outer=.006;proxy.collision.thickness_inner=.002;proxy.collision.use_culling=False;proxy.collision.damping=.6;proxy.collision.cloth_friction=8
colliders.append({'sources':[name],'vertices':len(a),'triangles':len(tr),'mesh':proxy.name})
tree=BVHTree.FromPolygons(a.tolist(),tr.tolist(),all_triangles=True)
for i in range(15,len(q)):
 point=q[i];hit=tree.ray_cast(Vector((point[0],point[1],3.2)),Vector((0,0,-1)))
 if hit[0] is not None and point[2]<hit[0].z+.025:q[i,2]=hit[0].z+.025
cloth.data.vertices.foreach_set('co',q.astype(np.float32).ravel());cloth.data.shape_keys.key_blocks['Basis'].data.foreach_set('co',q.astype(np.float32).ravel());cloth.data.update()
assert len(colliders)==3
# Freeze unrelated source animation while settling; restore all assignments later.
actions=[]
for o in scene.objects:
 for holder in [o,o.data.shape_keys if o.type=='MESH' else None]:
  if holder and holder not in [cloth,brooch] and holder.animation_data and holder.animation_data.action:
   actions.append((holder,holder.animation_data.action));holder.animation_data.action=None
brooch.animation_data_clear()
pin=cloth.vertex_groups.new(name='R90 Fitted Sewn Neckline');pin.add(list(range(15)),1,'REPLACE')
exclude=cloth.vertex_groups.new(name='R90 Sewn Contact Exclusion');exclude.add(list(range(30)),1,'REPLACE')
mod=cloth.modifiers.new('R90 Native Static Drape No Wind No Noise','CLOTH');bpy.context.view_layer.objects.active=cloth
while list(cloth.modifiers).index(mod)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
s=mod.settings;s.quality=16;s.mass=.9/len(q);s.air_damping=.06;s.rest_shape_key=flat;s.use_dynamic_mesh=False;s.tension_stiffness=s.compression_stiffness=80;s.shear_stiffness=60;s.bending_stiffness=.0001;s.tension_damping=s.compression_damping=s.shear_damping=1;s.bending_damping=.001;s.vertex_group_mass=pin.name;s.pin_stiffness=1;s.effector_weights.wind=s.effector_weights.force=s.effector_weights.turbulence=0
co=mod.collision_settings;co.use_collision=True;co.collection=collection;co.distance_min=.012;co.collision_quality=8;co.use_self_collision=True;co.self_distance_min=.003;co.self_friction=5;co.impulse_clamp=co.self_impulse_clamp=.15;co.vertex_group_object_collisions=co.vertex_group_self_collisions=exclude.name
END=161;scene.render.fps=20;scene.frame_start=1;scene.frame_end=END;scene.gravity=(0,0,-9.81);scene.use_gravity=True;mod.point_cache.frame_start=1;mod.point_cache.frame_end=END
scene.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'Native_Static_Cape_Setup_R90.blend'),compress=True)
samples=[]
for f in range(1,END+1):
 scene.frame_set(f);bpy.context.view_layer.update();e=cloth.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();a=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();assert a.shape==q.shape and np.isfinite(a).all();samples.append(a)
 if f%20==1:print('## R90 cloth frame',f,flush=True)
raw=np.array(samples);np.savez_compressed(W/'native_settle_samples.npz',raw=raw,restored=initial,fitted=q,pattern=pattern)
assert np.max(np.abs(raw[:,:15]-q[None,:15]))<2e-5,'Sewn edge drift'
mod.show_viewport=mod.show_render=False;cloth.data.vertices.foreach_set('co',raw[-1].astype(np.float32).ravel());cloth.data.shape_keys.key_blocks['Basis'].data.foreach_set('co',raw[-1].astype(np.float32).ravel());cloth.data.update()
for m,v,r in post:m.show_viewport=v;m.show_render=r
for holder,action in actions:holder.animation_data.action=action
for proxy in list(collection.objects):bpy.data.objects.remove(proxy,do_unlink=True)
bpy.data.collections.remove(collection)
scene.frame_set(1);bpy.context.view_layer.update()
# Bind fitted display and disk to the chest; preserve current world coordinates.
for o in [cloth,brooch]:
 world=o.matrix_world.copy();o.parent=rig;o.parent_type='BONE';o.parent_bone='spine_03';o.matrix_parent_inverse=Matrix.Identity(4);bpy.context.view_layer.update();o.matrix_world=world
normal=normals[0];center=Vector(pins[0])+normal*.002;brooch.matrix_world=Matrix.Translation(center)@normal.to_track_quat('Z','Y').to_matrix().to_4x4();bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items() if n!=cloth.name)
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items());assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items())
assert all(c.state(bpy.data.objects[n])==v for n,v in states.items() if n not in changed)
topology={'faces':[list(p.vertices) for p in cloth.data.polygons],'uv':[[list(v.uv) for v in x.data] for x in cloth.data.uv_layers]};assert c.digest(topology)==ref['topology_uv_sha256']
vv,tt=gk.world_mesh(cloth);extent=float(np.ptp(vv[:,2]));assert extent>.55,('Collapsed drape',extent)
assert np.linalg.norm(raw[-1]-raw[-2],axis=1).max()<.008,'Native static cloth has not settled'
tree=gk.FrameTrees();contacts={n:tree.overlap(cloth,bpy.data.objects[n]) for n in names+['Cataphract_R6_Curved_Cantle'] if bpy.data.objects.get(n) and not bpy.data.objects[n].hide_render};assert contacts['Cataphract_R13_Upper_Tail_Lamellar_Closure']==contacts['Cataphract_R6_Curved_Cantle']==0,('Closure/cantle crossing',contacts)
dest=W/'Cataphract_Scale_Restored_Cape_Clasp_R90.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r={'status':'PROPOSED native static cape/clasp restoration','source_scene':ref['target_scene'],'source_sha256':ref['target_sha256'],'donor_scene':ref['donor_scene'],'donor_sha256':ref['donor_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'allowed_objects':changed,'original_mesh_hashes':meshes,'original_material_hashes':materials,'original_states':states,'original_rig_hashes':rigs,'new_mesh_hashes':{n:c.mesh_hash(bpy.data.objects[n]) for n in changed},'new_states':{n:c.state(bpy.data.objects[n]) for n in changed},'topology_uv_sha256':ref['topology_uv_sha256'],'cape_vertices':len(q),'pins_world':pins.tolist(),'pin_fit_max_m':float(np.linalg.norm(delta,axis=1).max()),'native_pinned_error_m':float(np.max(np.abs(raw[:,:15]-q[None,:15]))),'final_step_max_m':float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()),'drape_height_m':extent,'contact_triangle_pairs':contacts,'brooch_center':list(center),'brooch_normal':list(normal),'colliders':colliders,'solver':'Actual Blender4.4 Cloth,161 static frames,20fps,no wind/no noise; flat tailoring pattern, self collision and exterior anatomical sheets from current armor; original cape topology/UV/material retained; no production action replacement','scope':'Static scale outfit only; original death source preserved, full-motion cape rebakes/other appearances/author/export/game remain open'}
(H/'scene_receipt.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('## R90 saved',extent,contacts,'step',r['final_step_max_m'],flush=True)
