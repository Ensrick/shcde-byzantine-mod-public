"""Isolated centered Bullet proxy. Actual render pole and whole fall are protected."""
from pathlib import Path
import bpy,json,numpy as np,hashlib,sys
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent
OLD=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
W=OLD.parent/'lance_drop_r69';W.mkdir(parents=True,exist_ok=True)
SOURCE=OLD/'Cataphract_Ordinary_Death_R68_Preview.blend'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()=='0940aaf8fdefb047819e7fb81f5e742272af387a62ac6bc18eb82d3bd52cd1b2'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene;s.frame_set(1)
for o in list(s.objects):
 if o.rigid_body:
  bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_remove()
 for m in o.modifiers:
  if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
lance=bpy.data.objects['Cataphract_Lance'];initial=np.load(OLD/'attached_lance.npz')['world']
control='--control' in sys.argv
center=Vector((0,0,0 if control else 1.65))
mesh=lance.data.copy();mesh.name='R69 Centered Physical Lance';mesh.transform(Matrix.Translation(-center))
proxy=bpy.data.objects.new('R69_Centered_Lance_Collision',mesh);s.collection.objects.link(proxy);proxy.hide_render=True
proxy.rotation_mode='QUATERNION'
for f in range(1,15):
 proxy.matrix_world=Matrix(initial[f-1])@Matrix.Translation(center)
 for prop in ['location','rotation_quaternion','scale']:proxy.keyframe_insert(prop,frame=f)
def rigid(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add(type=kind)
 b=o.rigid_body;b.collision_shape=shape;b.use_margin=True;b.collision_margin=.001;b.friction=.65;b.restitution=.02
 return b
b=rigid(proxy,'ACTIVE','CONVEX_HULL');b.mass=1.5;b.linear_damping=.12;b.angular_damping=.18
for f,val in [(1,True),(14,True),(15,False)]:b.kinematic=val;b.keyframe_insert('kinematic',frame=f)
for fc in proxy.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
me=bpy.data.meshes.new('R69 Ground');me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R69_Ground',me);s.collection.objects.link(floor);floor.hide_render=True;rigid(floor,'PASSIVE','MESH')
colliders=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
for name in colliders:
 ob=bpy.data.objects[name];rb=rigid(ob,'PASSIVE','MESH');rb.kinematic=True;rb.use_deform=True
world=s.rigidbody_world;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=400
rows=[];mats=[];verts=np.array([v.co[:] for v in lance.data.vertices])
for f in range(1,401):
 s.frame_set(f);bpy.context.view_layer.update();p=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy();m=p@Matrix.Translation(-center);mats.append(np.array(m))
 points=verts@np.array(m)[:3,:3].T+np.array(m)[:3,3]
 rows.append({'frame':f,'lowest_z':float(points[:,2].min()),'butt':list(m@Vector((0,0,0))),'tip':list(m@Vector((0,0,3.3))),'center':list(p.translation),'axis_z':float(m.to_3x3().col[2].z)})
 if f%25==0:print('## centered drop',f,rows[-1],flush=True)
mats=np.array(mats);assert np.max(np.abs(mats[:14]-initial[:14]))<5e-5
cache=W/('butt_origin_control.npz' if control else 'centered_drop.npz');np.savez_compressed(cache,world=mats)
(H/('butt_origin_control.json' if control else 'simulation.json')).write_text(json.dumps({'origin_local':list(center),'visible_mesh_unchanged':True,'fps':40,'release':14,'colliders':colliders,'rows':rows,'cache_sha256':hashlib.sha256(cache.read_bytes()).hexdigest()},indent=2))
print('## saved centered native physics',flush=True)
