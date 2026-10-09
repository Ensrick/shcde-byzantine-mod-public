"""Head-sized, used-surface-only conservative hull in the real Head frame.

Collect all649 posed head surfaces in Head-bone space. No orphan body vertices.
Check all120 targets, actual head containment and physical size before any solve.
Read-only: creates no scene objects or changes to the body/garment.
"""
import bpy,bmesh,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];head=bpy.data.objects['CC0_Head_Only'];cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins=sorted(v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0);assert len(pins)==120
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();v,t=gk.world_mesh(head);used=np.unique(t.ravel());assert len(used)>0
source_count=len(v);cloud=[];targets=[];matrices=[]
for step in range(649):
 f=120+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 v,nowt=gk.world_mesh(head);assert np.array_equal(t,nowt)
 M=rig.matrix_world@rig.pose.bones['Head'].matrix;inv=M.inverted();matrices.append(np.array(M))
 cloud.append(np.array([inv@Vector(p) for p in v[used]]));q,_=gk.world_mesh(cloth);targets.append(q[pins])
 if step%100==0:print('## True head cloud',step,649,flush=True)
cloud=np.array(cloud);points=cloud.reshape(-1,3)
# Reduce only submicrometre coordinate duplicates, retaining real input points.
_,keep=np.unique(np.rint(points/1e-7).astype(np.int64),axis=0,return_index=True);points=points[keep]
bm=bmesh.new()
for point in points:bm.verts.new(point)
bm.verts.ensure_lookup_table();bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
unused=[v for v in bm.verts if not v.link_faces]
if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.verts.index_update()
assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
local=np.array([tuple(v.co) for v in bm.verts]);faces=[list(v.index for v in f.verts) for f in bm.faces];bm.free()
rest_world=(np.array(matrices[0])@np.column_stack([local,np.ones(len(local))]).T).T[:,:3]
extent=np.ptp(rest_world,axis=0);assert float(extent.max())<.45,('Not a head-sized physical envelope',extent)
normals=[];anchors=[]
for face in faces:
 a,b,c=local[face[:3]];n=np.cross(b-a,c-a);n/=np.linalg.norm(n);normals.append(n);anchors.append(a)
normals=np.array(normals);anchors=np.array(anchors)
maximum_containment_error=0;minimum=1e9;bad=[]
for step in range(649):
 f=120+step/2;M=matrices[step];world=(M@np.column_stack([local,np.ones(len(local))]).T).T[:,:3];tree=BVHTree.FromPolygons(world.tolist(),faces,all_triangles=False)
 maximum_containment_error=max(maximum_containment_error,float(((cloud[step,None,:,:]-anchors[:,None,:])*normals[:,None,:]).sum(2).max()))
 inv=np.linalg.inv(M);target_local=(inv@np.column_stack([targets[step],np.ones(len(pins))]).T).T[:,:3]
 inside=((target_local[:,None,:]-anchors[None,:,:])*normals[None,:,:]).sum(2).max(1)<=1e-7
 for j,index in enumerate(pins):
  distance=float(tree.find_nearest(Vector(targets[step][j]))[3]);minimum=min(minimum,distance)
  if distance<.005 or inside[j]:bad.append(dict(frame=f,index=index,distance=distance,inside=bool(inside[j])))
 if step%100==0:print('## True head targets',step,649,'bad',len(bad),flush=True)
np.savez_compressed(folder/'true_head_core_geometry.npz',vertices=local,faces=np.array(faces,dtype=object),used_source_indices=used)
passed=not bad and maximum_containment_error<2e-6
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=120,source_vertices=source_count,used_head_vertices=len(used),excluded_orphan_vertices=source_count-len(used),core_vertices=len(local),core_faces=len(faces),initial_world_extent_m=extent.tolist(),maximum_skin_containment_error_local=maximum_containment_error,minimum_target_distance_m=minimum,unsafe=bad,pass_core=passed,
 scope='Actual used head surface over649 poses in real Head-bone space; closed outward conservative local hull, head-sized world bound, every120 target outside with5mm margin. Sub0.1micrometre duplicate reduction and2micrometre containment tolerance. No original mesh/rig/pose edits or cloth simulation.')
(folder/'true_head_core_preflight.json').write_text(json.dumps(result,indent=2));print('## True head core preflight',passed,'bad',len(bad),'extent',extent.tolist(),'containment',maximum_containment_error,flush=True)
