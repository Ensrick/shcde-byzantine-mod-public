"""Fit the back mount lower on the torso with actual sampled triangle clearance."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert ACTION=='climb' and ROUND=='r2' and sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];sc.frame_set(0);bpy.context.view_layer.update();old=shield.matrix_basis.copy()
rest=rig.data.bones['spine_03'].matrix_local.to_quaternion().to_matrix()
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
bodyrot=chest.to_quaternion().to_matrix()@rest.transposed()
def delta(dy):return chest.to_3x3().inverted()@(bodyrot@Vector((0,dy,-.16)))
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear()
 assert v and t
 return dict(v=v,t=t,lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)
names=['Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
frames=sorted(set(range(0,145,12))|{30,45,60,90,120,144});cache={}
for f in frames:
 sc.frame_set(f);bpy.context.view_layer.update();cache[f]={n:surface(bpy.data.objects[n]) for n in names}
def contact(a,b):
 if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return False
 for x in (a,b):
  if x['tree'] is None:x['tree']=BVHTree.FromPolygons(x['v'],x['t'],all_triangles=True)
 return bool(a['tree'].overlap(b['tree']))
trials=[];winner=None
for k in range(11):
 dy=k*.02;basis=old.copy();basis.translation+=delta(dy);shield.matrix_basis=basis
 bad=None
 for f in frames:
  sc.frame_set(f);bpy.context.view_layer.update();a=surface(shield)
  for n,b in cache[f].items():
   if contact(a,b):bad=dict(frame=f,body=n);break
  if bad:break
 trials.append(dict(backward_offset_m=dy,lower_offset_m=.16,first_intersection=bad));print('BOARD_FIT',trials[-1],flush=True)
 if bad is None:winner=dy;break
record('shield_fit.json',dict(trials=trials,coarse_frames=frames,winner=winner,coverage='Actual triangle intersections against clothed torso/legs and head/helmet; final all145-frame native check remains mandatory. Original shield geometry/materials and chest-relative orientation unchanged.'))
assert winner is not None,'No bounded back mount cleared the body'
sc.frame_set(0);basis=old.copy();basis.translation+=delta(winner);shield.matrix_basis=basis;bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/r['candidate']),compress=False)
r.update(candidate_sha256=sha(OUT/r['candidate']),shield_back_mount_fit=dict(extra_back_offset_m=winner,lower_offset_m=.16),method=r['method']+'; exact guard-relative sword and clasp bone mounts, refresh-verified shield parent and sampled back fit')
record('manifest.json',r)
