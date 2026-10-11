"""Preserve A; fit hardware around accepted hand and make leather band taut."""
import bpy,json,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';A=O/'candidate_a.blend';C=O/'candidate_c.blend'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
files=[A,O/'manifest_a.json',O/'contact_samples_a.json',O/'render_a_receipt.json',H/'fit.py',H/'inspect_render.py',O/'fit_a.log',O/'inspect_a.log']+list((O/'native_a').glob('*.png'))
(H/'FAILED_A_before_C.json').write_text(json.dumps({'state':'A_INTERNAL_REVIEW_REPAIR_REQUIRED','observed':'Native wrist/accepted fist restored and connected. Grip mount -1 has8 actual hand crossings; forearm leather band faceted/non-taut. Preserve A before hardware-only correction.','evidence':{p.relative_to(R).as_posix():sha(p) for p in files}},indent=2)+'\n',encoding='utf-8')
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
  for dx in np.linspace(-.02,.02,17):
   for dy in np.linspace(-.02,.02,17):
    center=oldcenter+u*float(dx)+v*float(dy);p=profile(center);radius=min(.012,p['minimum_surface_distance_m']-.0003)
    if not p['inside_samples'] and radius>=.003:
     offset=(center-oldcenter).length;score=radius*3-offset-(abs(tilt)+abs(twist))*.004
     choices.append((score,center.copy(),radius,p,axis.copy()))
print('GRIP_PROFILE_A',json.dumps(before),flush=True);assert choices,'No native opening';choices.sort(key=lambda x:x[0],reverse=True);_,center,radius,after,axis=choices[0];offset=(center-oldcenter).length;print('GRIP_HARDWARE_FIT',json.dumps({'offset_m':offset,'outer_radius_m':radius,'axis':list(axis),'profile':after}),flush=True)
extent=[(p-center).dot(axis) for p in points];low=min(-.073,min(extent)-.022);high=max(.073,max(extent)+.022);inv=board.matrix_world.inverted();back_y=min(p.co.y for p in board.data.vertices)
def set_cylinder(obj,a,b,r):
 oldr=max(math.hypot(p.co.x,p.co.y) for p in obj.data.vertices);oldhalf=max(abs(p.co.z) for p in obj.data.vertices);dv=b-a
 for p in obj.data.vertices:p.co.x*=r/oldr;p.co.y*=r/oldr;p.co.z*=dv.length/(oldhalf*2)
 mat=dv.to_track_quat('Z','Y').to_matrix().to_4x4();mat.translation=(a+b)/2;obj.matrix_world=mat
set_cylinder(wood,center+axis*low,center+axis*high,radius-.0008);set_cylinder(wrap,center-axis*.052,center+axis*.052,radius)
for sign,station in [(-1,low),(1,high)]:
 end=center+axis*station;p=inv@end;anchor=board.matrix_world@Vector((p.x,back_y-.002,p.z));set_cylinder(bpy.data.objects['Left shield | grip mount '+str(sign)],end,anchor,.009);bpy.data.objects['Left shield | grip foot '+str(sign)].matrix_world.translation=anchor
# A taut belt follows the convex support envelope, spanning plate/buckle hollows.
band=bpy.data.objects['Left shield | fitted forearm band'];raw=[band.matrix_world@p.co for p in band.data.vertices];count=len(raw)//2;fore=((rig.matrix_world@rig.pose.bones['lowerarm_l'].tail)-(rig.matrix_world@rig.pose.bones['lowerarm_l'].head)).normalized();radial_u=(normal-fore*normal.dot(fore)).normalized();radial_v=fore.cross(radial_u).normalized()
def hull(points):
 pts=sorted(set((float(x),float(y)) for x,y in points))
 def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 lower=[]
 for p in pts:
  while len(lower)>=2 and cross(lower[-2],lower[-1],p)<=0:lower.pop()
  lower.append(p)
 upper=[]
 for p in reversed(pts):
  while len(upper)>=2 and cross(upper[-2],upper[-1],p)<=0:upper.pop()
  upper.append(p)
 return lower[:-1]+upper[:-1]
newverts=[];expansion=[]
for side in range(2):
 ring=raw[side*count:(side+1)*count];origin=sum(ring,Vector())/count;xy=[((p-origin).dot(radial_u),(p-origin).dot(radial_v)) for p in ring];polygon=hull(xy)
 for k in range(count):
  old=ring[k]-origin;d=np.array([old.dot(radial_u),old.dot(radial_v)]);d/=np.linalg.norm(d);best=[]
  for aa,bb in zip(polygon,polygon[1:]+polygon[:1]):
   aa=np.array(aa);bb=np.array(bb);mat=np.column_stack((d,-(bb-aa)))
   if abs(np.linalg.det(mat))<1e-8:continue
   distance,t=np.linalg.solve(mat,aa)
   if distance>0 and -.00001<=t<=1.00001:best.append(float(distance))
  assert best;rho=min(best);new=origin+radial_u*(rho*d[0])+radial_v*(rho*d[1]);newverts.append(new);expansion.append((new-ring[k]).length)
for p,co in zip(band.data.vertices,newverts):p.co=band.matrix_world.inverted()@co
for p in band.data.polygons:p.use_smooth=True
for sign in [-1,1]:
 angle=sign*math.pi/3;k=int(round((angle%(2*math.pi))/(2*math.pi)*count))%count;start=(newverts[k]+newverts[count+k])/2;p=inv@start;end=board.matrix_world@Vector((p.x,back_y-.003,p.z));width=fore*.016;obj=bpy.data.objects['Left shield | forearm anchor '+str(sign)];coords=[start-width,start+width,end+width,end-width]
 for vert,co in zip(obj.data.vertices,coords):vert.co=obj.matrix_world.inverted()@co
bpy.context.view_layer.update();assert max(float(np.max(np.abs(np.array(pose[p.name])-np.array(p.matrix)))) for p in rig.pose.bones)<1e-6;assert float(np.max(np.abs(np.array(board_before)-np.array(board.matrix_world))))<1e-6
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False);digest=sha(C);report=dict(a);report.update({'state':'CONNECTED_FIST_AND_SHIELD_HARDWARE_B_STATIC_REVIEW_PENDING','candidate_sha256':digest,'previous_candidate_sha256':a['candidate_sha256'],'hardware_repair':{'allowed':'Hardware only; all native bones/hand shape, restored wrist skin, board pose and original outfit retained exactly','grip_profile_before':before,'grip_profile_after':after,'grip_center_shift_m':offset,'outer_grip_radius_m':radius,'mount_axis_extent_m':[low,high],'band':'Convex support envelope of the actual A bracer-ray-fitted rings; spans hollows, smooth normals','band_max_expansion_m':max(expansion)},'verification':'A original source checks retained; rerun B actual saved shape/mount/contact readback and new exact native images before review.'});(O/'manifest_c.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('CONNECTED_B_SAVED',digest,flush=True)
