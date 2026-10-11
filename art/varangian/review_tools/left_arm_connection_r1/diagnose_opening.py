"""Preserve A; fit hardware around accepted hand and make leather band taut."""
import bpy,json,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';A=O/'candidate_a.blend';C=O/'candidate_b.blend'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
files=[A,O/'manifest_a.json',O/'contact_samples_a.json',O/'render_a_receipt.json',H/'fit.py',H/'inspect_render.py',O/'fit_a.log',O/'inspect_a.log']+list((O/'native_a').glob('*.png'))
(H/'FAILED_A_repeat_search.json').write_text(json.dumps({'state':'A_INTERNAL_REVIEW_REPAIR_REQUIRED','observed':'Native wrist/accepted fist restored and connected. Grip mount -1 has8 actual hand crossings; forearm leather band faceted/non-taut. Preserve A before hardware-only correction.','evidence':{p.relative_to(R).as_posix():sha(p) for p in files}},indent=2)+'\n',encoding='utf-8')
assert not C.exists();a=json.loads((O/'manifest_a.json').read_text());assert sha(A)==a['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(A),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];arms=bpy.data.objects['Male_Peasant_Arms'];digits=[p.name for p in rig.pose.bones if p.name.endswith('_l') and p.name.startswith(('index','middle','ring','pinky','thumb'))];pose={p.name:p.matrix.copy() for p in rig.pose.bones};basis={p.name:p.matrix_basis.copy() for p in rig.pose.bones};board_before=board.matrix_world.copy()
e=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();groups={g.index for g in arms.vertex_groups if g.name=='hand_l' or g.name in digits};weights=[sum(g.weight for g in v.groups if g.group in groups) for v in m.vertices];verts=[e.matrix_world@v.co for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles if min(weights[i] for i in t.vertices)>.95];ids=sorted({i for t in tris for i in t});points=[verts[i] for i in ids];htree=BVHTree.FromPolygons(verts,tris,all_triangles=True);e.to_mesh_clear();wood=bpy.data.objects['Left shield | hand grip'];wrap=bpy.data.objects['Left shield | leather grip wrap'];oldcenter=wood.matrix_world.translation.copy();axis=wood.matrix_world.to_3x3().col[2].normalized();normal=board.matrix_world.to_3x3().col[1].normalized();u=(normal-axis*normal.dot(axis)).normalized();v=axis.cross(u).normalized()
def profile(center):
 hits=[];inside=0
 for station in np.linspace(-.034,.034,13):
  p=center+axis*float(station);loc,n,tri,d=htree.find_nearest(p)
  if loc is None:raise RuntimeError('No hand surface')
  if n.dot(p-loc)<-1e-5:inside+=1
  hits.append(float(d))
 return {'minimum_surface_distance_m':min(hits),'inside_samples':inside,'distances':hits}

before=profile(oldcenter);choices=[];original_axis=axis.copy()
for tilt in np.linspace(-.6,.6,9):
 for twist in np.linspace(-.6,.6,9):
  axis=(original_axis+u*float(tilt)+v*float(twist)).normalized()
  for dx in np.linspace(-.035,.035,15):
   for dy in np.linspace(-.035,.035,15):
    center=oldcenter+u*float(dx)+v*float(dy);p=profile(center);radius=min(.012,p['minimum_surface_distance_m']-.0003)
    if not p['inside_samples']:
     offset=(center-oldcenter).length;choices.append((radius,offset,center.copy(),axis.copy(),p))
choices.sort(key=lambda x:x[0],reverse=True)
print('OPENING_SEARCH',json.dumps({'before':before,'best':[{'radius':x[0],'offset':x[1],'center':list(x[2]),'axis':list(x[3]),'profile':x[4]} for x in choices[:12]]}),flush=True)
