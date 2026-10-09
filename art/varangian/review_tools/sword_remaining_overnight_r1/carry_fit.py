"""Fit an upright right sword carry, using bounded native shoulder/contact trials."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
assert ACTION=='climb' and ROUND=='r2'
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arm=rig.pose.bones['upperarm_r'];sc.frame_set(0);bpy.context.view_layer.update()
old=arm.matrix.copy();parent=arm.parent.matrix@arm.parent.bone.matrix_local.inverted()@arm.bone.matrix_local
action=rig.animation_data.action;curves=[f for f in action.fcurves if f.data_path=='pose.bones["upperarm_r"].rotation_quaternion'];assert len(curves)==4
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
names=['Overnight ladder preview only','Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only']
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t
 return v,t
def hit(a,b):
 if any(max(p[i] for p in a[0])<min(p[i] for p in b[0]) or max(p[i] for p in b[0])<min(p[i] for p in a[0]) for i in range(3)):return False
 return bool(BVHTree.FromPolygons(*a,all_triangles=True).overlap(BVHTree.FromPolygons(*b,all_triangles=True)))
frames=sorted(set(range(0,145,12))|{30,45,60,62,63,90,120,134,135,144});cache={}
for f in frames:
 sc.frame_set(f);cache[f]={n:surface(bpy.data.objects[n]) for n in names}
trials=[];winner=None
for angle,yangle in [(-60,35),(-60,40),(-60,45),(-75,30),(-75,35),(-75,40)]:
 pose=(Matrix.Rotation(math.radians(yangle),4,'Y')@Matrix.Rotation(math.radians(angle),4,'X')@old);pose.translation=old.translation
 q=(parent.inverted()@pose).to_quaternion();q.normalize()
 for fc in curves:
  for k in fc.keyframe_points:k.co.y=q[fc.array_index]
  fc.update()
 bad=None
 for f in frames:
  sc.frame_set(f);bpy.context.view_layer.update();a=surface(weapon)
  for n,b in cache[f].items():
   if hit(a,b):bad=dict(frame=f,body=n);break
  if bad:break
 trials.append(dict(upperarm_local_body_x_rotation_deg=angle,upperarm_local_body_y_rotation_deg=yangle,first_intersection=bad));print('CARRY_FIT',trials[-1],flush=True)
 if bad is None:winner=[angle,yangle];break
record('carry_fit.json',dict(trials=trials,coarse_frames=frames,winner=winner,limits='Coarse actual sword triangles vs ladder, clothed torso and head. Whole upper arm rotates about its original shoulder with lower arm, hand, grasp and weapon mount retained. Final complete frame tests and visual review mandatory.'))
assert winner is not None,'No bounded lower carry cleared actual surfaces'
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/r['candidate']),compress=False)
r.update(candidate_sha256=sha(OUT/r['candidate']),lower_carry_upperarm_xy_deg=winner);record('manifest.json',r)
