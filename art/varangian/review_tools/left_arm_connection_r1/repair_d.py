"""Actual contact samples and native clear/inside/equipped connection views."""
import bpy,json,hashlib,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';C=O/'candidate_c.blend';manifest=json.loads((O/'manifest_c.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];weights=[{g.group:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,weights
def tree(o):v,t,w=surface(o);return BVHTree.FromPolygons(v,t,all_triangles=True)

files=[C,O/'manifest_c.json',O/'contact_samples_c.json',O/'preservation_c.json',O/'render_c_receipt.json',H/'repair_c.py',H/'inspect_render_c.py',O/'repair_c.log',O/'inspect_c.log']+list((O/'native_c').glob('*.png'))
(H/'FAILED_C.json').write_text(json.dumps({'state':'FULL_SHAFT_CLEARANCE_REPAIR_REQUIRED','cause':'Central68mm centerline was clear but full straight grip crosses outer native fingers116wood/70wrap pairs. Mounts/band clear. Preserve before curved handle-only fitting; native hand and wrist remain fixed.','evidence':{p.relative_to(R).as_posix():sha(p) for p in files}},indent=2)+'\n')
assert sha(C)==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();arms=bpy.data.objects['Male_Peasant_Arms'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];wood=bpy.data.objects['Left shield | hand grip'];wrap=bpy.data.objects['Left shield | leather grip wrap'];groups={g.index for g in arms.vertex_groups if g.name.endswith('_l') and g.name.startswith(('hand','index','middle','ring','pinky','thumb'))};v,t,w=surface(arms);ht=[tri for tri in t if min(sum(w[i].get(g,0) for g in groups) for i in tri)>.95];htree=BVHTree.FromPolygons(v,ht,all_triangles=True);center=wood.matrix_world.translation.copy();axis=wood.matrix_world.to_3x3().col[2].normalized();normal=board.matrix_world.to_3x3().col[1].normalized();lo,hi=manifest['hardware_repair']['mount_axis_extent_m'];# C wood center is shifted to middle of asymmetric ends.
span=max(abs(x.co.z) for x in wood.data.vertices);lo,hi=-span,span
stations=np.linspace(lo,hi,121);base=[center+axis*float(s) for s in stations];path=[p.copy() for p in base];radius=manifest['hardware_repair']['outer_grip_radius_m'];target=radius+.0015
for iteration in range(80):
 if iteration<60:
  smooth=[path[0]]+[(path[i-1]+path[i]*6+path[i+1])/8 for i in range(1,len(path)-1)]+[path[-1]];path=smooth
 for i,p in enumerate(path):
  for step in range(10):
   loc,n,idx,d=htree.find_nearest(p);inside=n.dot(p-loc)<-1e-5
   if not inside and d>=target:break
   direction=n.copy() if inside else (p-loc).normalized();direction-=axis*direction.dot(axis)
   if direction.length<1e-6:direction=(normal-axis*normal.dot(axis)).normalized()
   else:direction.normalize()
   p+=direction*(min(.003,target+d) if inside else min(.003,target-d))
  path[i]=p
maxshift=max((p-b).length for p,b in zip(path,base));assert maxshift<.035,('Excessive handle bend',maxshift)
def tube(obj,outer,subset):
 points=[path[i] for i in subset];verts=[];faces=[];ring=36;inv=obj.matrix_world.inverted()
 for j,p in enumerate(points):
  tangent=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized();u=(normal-tangent*normal.dot(tangent)).normalized();vv=tangent.cross(u).normalized()
  for k in range(ring):
   theta=k*2*np.pi/ring;verts.append(tuple(inv@(p+outer*(u*np.cos(theta)+vv*np.sin(theta)))))
 for j in range(len(points)-1):
  for k in range(ring):kk=(k+1)%ring;faces.append((j*ring+k,j*ring+kk,(j+1)*ring+kk,(j+1)*ring+k))
 faces.extend([tuple(reversed(range(ring))),tuple((len(points)-1)*ring+k for k in range(ring))]);me=bpy.data.meshes.new(obj.name+' actual opening curve');me.from_pydata(verts,[],faces);me.update()
 for mat in obj.data.materials:me.materials.append(mat)
 obj.data=me
 for p in me.polygons:p.use_smooth=len(p.vertices)==4
 return len(htree.overlap(tree(obj)))
wood_pairs=tube(wood,radius-.0008,list(range(len(path))));wrap_indices=[i for i,s in enumerate(stations) if abs(s)<.046];wrap_pairs=tube(wrap,radius,wrap_indices);assert wood_pairs==wrap_pairs==0,('Actual curved handle contact failure',wood_pairs,wrap_pairs)
# Handle endpoints remain at original mount ends outside the hand.
assert max((path[i]-base[i]).length for i in [0,len(path)-1])<1e-5
D=O/'candidate_d.blend';assert not D.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(D),compress=False);report=dict(manifest);report.update({'state':'CONNECTED_FIST_SHIELD_D_STATIC_REVIEW_PENDING','candidate_sha256':sha(D),'previous_candidate_sha256':sha(C),'full_grip_repair':{'scope':'Only curved wood handle and leather wrap geometry; all bones, accepted hand skin, wrist connection, board, strap and mounts unchanged','centerline_samples':len(path),'max_centerline_adjustment_m':maxshift,'outer_radius_m':radius,'actual_f0_wood_hand_pairs':wood_pairs,'actual_f0_wrap_hand_pairs':wrap_pairs,'source':'Actual saved native hand surface; locally authored arced grip, donor shield grip style/dimensions reference only'}});(O/'manifest_d.json').write_text(json.dumps(report,indent=2)+'\n');print('CURVED_GRIP_D_SAVED',json.dumps(report['full_grip_repair']),flush=True)
