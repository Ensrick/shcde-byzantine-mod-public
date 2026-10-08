"""Fresh Bullet drop of the actual Cataphract lance; no donor scale shortcut."""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'))
scene=bpy.context.scene;scene.frame_set(1);scene.render.threads=2
for o in scene.objects:
 for m in o.modifiers:
  if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
lance=bpy.data.objects['Cataphract_Lance'];initial=np.load(W/'attached_lance.npz')['world'];lance.parent=None;lance.matrix_parent_inverse=Matrix.Identity(4);lance.rotation_mode='QUATERNION'
for f in range(1,15):
 lance.matrix_world=Matrix(initial[f-1]);
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=f)
def rigid(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add(type=kind)
 b=o.rigid_body;b.collision_shape=shape;b.use_margin=True;b.collision_margin=.002;b.friction=.7;b.restitution=.03
 return b
b=rigid(lance,'ACTIVE','CONVEX_HULL');b.mass=1.5;b.linear_damping=.12;b.angular_damping=.18
for f,val in [(1,True),(14,True),(15,False)]:b.kinematic=val;b.keyframe_insert('kinematic',frame=f)
for fc in lance.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
mesh=bpy.data.meshes.new('R68 Drop Ground');mesh.from_pydata([(-8,-8,0),(8,-8,0),(8,8,0),(-8,8,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R68_Drop_Ground',mesh);scene.collection.objects.link(floor);floor.hide_render=True;rigid(floor,'PASSIVE','MESH')
targets=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
for name in targets:
 ob=bpy.data.objects[name];body=rigid(ob,'PASSIVE','MESH');body.kinematic=True;body.use_deform=True
world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=50;world.point_cache.frame_start=1;world.point_cache.frame_end=193
rows=[];matrices=[]
for f in range(1,194):
 scene.frame_set(f);bpy.context.view_layer.update();ev=lance.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.matrix_world.copy();matrices.append(np.array(m))
 q=np.array([list(m@v.co) for v in lance.data.vertices]);rows.append({'frame':f,'lowest_z':float(q[:,2].min()),'tip':list(m@lance.data.vertices[-1].co)})
 if f%20==1:print('## fresh actual lance drop',f,rows[-1]['lowest_z'],flush=True)
matrices=np.array(matrices);assert np.max(np.abs(matrices[:14]-initial[:14]))<5e-5
np.savez_compressed(W/'dropped_lance.npz',world=matrices)
(H/'lance_drop.json').write_text(json.dumps({'solver':'Blender 4.4 Bullet; actual 3.3 m convex hull; release after14; floor plus animated horse/rider meshes','release':14,'fps':40,'checks':rows,'early_mount_matrix_error':float(np.abs(matrices[:14]-initial[:14]).max()),'corpse_end_motion_m':float(np.linalg.norm(np.diff(matrices[-41:,:3,3],axis=0),axis=1).max()),'cache_sha256':hashlib.sha256((W/'dropped_lance.npz').read_bytes()).hexdigest()},indent=2),encoding='utf-8')
print('## saved drop',flush=True)
