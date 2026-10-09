"""Original mace on unchanged hand, released into isolated native Bullet physics."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np
PROBE="--probe" in sys.argv
from mathutils import Matrix,Vector
assert sha(SOURCE)==CASE['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene;frame(1)
mace=bpy.data.objects['Cataphract_Mace'];mesh=mace.data
mesh.calc_loop_triangles();v=np.array([v.co[:] for v in mesh.vertices]);t=np.array([list(t.vertices) for t in mesh.loop_triangles])
a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]];vol=np.einsum('ij,ij->i',a,np.cross(b,c))/6
center=np.sum((a+b+c)*vol[:,None]/4,axis=0)/vol.sum()
assert .1<center[2]<.75 and np.linalg.norm(center[:2])<.035,center
initial=[]
for f in range(1,15):frame(f);initial.append(np.array(mace.matrix_world))
initial=np.array(initial);np.savez_compressed(W/'attached_mace.npz',world=initial)
frame(1)
for o in list(s.objects):
 if o.rigid_body:
  bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_remove()
 for m in o.modifiers:
  if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
copy=mesh.copy();copy.name='R76 Centered Physical Mace';copy.transform(Matrix.Translation(-Vector(center)))
proxy=bpy.data.objects.new('R76_Centered_Mace_Collision',copy);s.collection.objects.link(proxy);proxy.hide_render=True;proxy.rotation_mode='QUATERNION'
for f,m in enumerate(initial,1):
 proxy.matrix_world=Matrix(m)@Matrix.Translation(Vector(center))
 for prop in ['location','rotation_quaternion','scale']:proxy.keyframe_insert(prop,frame=f)
def rigid(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add(type=kind)
 rb=o.rigid_body;rb.collision_shape=shape;rb.use_margin=True;rb.collision_margin=.001;rb.friction=.65;rb.restitution=.02
 return rb
rb=rigid(proxy,'ACTIVE','CONVEX_HULL');rb.mass=1.2;rb.linear_damping=.12;rb.angular_damping=.18
for f,val in [(1,True),(14,True),(15,False)]:rb.kinematic=val;rb.keyframe_insert('kinematic',frame=f)
for fc in proxy.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
# Frozen evaluated original surfaces move as passive deforming colliders.
select('almond_kite/chevrons_white')
def shield_related(o):
 while o:
  if o.name=='Cataphract_Shield':return True
  o=o.parent
 return False
colliders=[]
for o in list(s.objects):
 if o.type!='MESH' or o.hide_render or o.hide_get() or o in [mace,proxy] or o.name in ['Cataphract_Lance','R68_Donor_Ground_Blood','Cataphract_R70_Arrow_Horse_Front_Flank','Ground']:continue
 rb=rigid(o,'PASSIVE','MESH');rb.kinematic=True;rb.use_deform=True;rb.mesh_source=bpy.types.RigidBodyObject.bl_rna.properties['mesh_source'].default;rb.collision_margin=.001;colliders.append(o.name)
me=bpy.data.meshes.new('R76 Physical Ground');me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R76_Physical_Ground',me);s.collection.objects.link(floor);floor.hide_render=True;rigid(floor,'PASSIVE','MESH')
world=s.rigidbody_world;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=400
rows=[];mats=[]
for f in range(1,81 if PROBE else 401):
 frame(f);p=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy();m=p@Matrix.Translation(-Vector(center));mats.append(np.array(m));points=v@np.array(m)[:3,:3].T+np.array(m)[:3,3]
 rows.append({'frame':f,'lowest_z_m':float(points[:,2].min()),'center':list(p.translation),'axis':list(m.to_3x3().col[2])})
 if f%40==0:print('## mace native drop',f,rows[-1],flush=True)
track=np.array(mats);assert np.max(np.abs(track[:14]-initial))<5e-5
cache=W/('probe_drop.npz' if PROBE else 'native_drop.npz');np.savez_compressed(cache,world=track)
(H/('simulation_probe.json' if PROBE else 'simulation.json')).write_text(json.dumps({'source_sha256':CASE['source_sha256'],'center_local_m':center.tolist(),'center_method':'Signed closed-mesh tetrahedral volume centroid, uniform material density. Actual original geometry retained.','signed_volume_m3':float(vol.sum()),'mass_kg':1.2,'release_frame':15,'attached_through':14,'fps':40,'substeps':40,'solver_iterations':100,'colliders':colliders,'collider_mesh_source':bpy.types.RigidBodyObject.bl_rna.properties['mesh_source'].default,'rows':rows,'cache_sha256':sha(cache),'protected_model':'Simulation uses only an isolated reopened source; no approved scene changed.'},indent=2)+'\n',encoding='utf-8')
print('## native mace drop cache saved',flush=True)
