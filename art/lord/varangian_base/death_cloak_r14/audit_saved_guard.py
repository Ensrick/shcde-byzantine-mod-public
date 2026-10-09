"""Inspect the actual saved private helmet wall and all attachment paths."""
import bpy,bmesh,json,hashlib,sys,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
proxy=bpy.data.objects['R14 thin helmet guard'];helmet=bpy.data.objects['Lord_Helmet_Cylinder.001']
assert proxy in list(cl.collision_settings.collection.objects)
assert proxy.hide_render and not proxy.hide_viewport and proxy.parent==helmet.parent and proxy.parent_bone==helmet.parent_bone=='Head'
assert proxy.collision.use_normal and not proxy.collision.use_culling
assert abs(proxy.collision.thickness_outer-.002)<1e-8 and abs(cl.collision_settings.distance_min-.002)<1e-8
bm=bmesh.new();bm.from_mesh(proxy.data);bm.transform(proxy.matrix_world)
assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
volume=bm.calc_volume(signed=True);bm.free()
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
g=cloth.vertex_groups[cl.settings.vertex_group_mass];ids=[v.index for v in cloth.data.vertices for x in v.groups if x.group==g.index and x.weight>0]
assert len(ids)==39
minimum=1e9;bad=[];matrix_error=0
for k in range(649):
 f=120+k/2;i=int(f);a=f-i;bpy.context.scene.frame_set(i,subframe=a);bpy.context.view_layer.update()
 matrix_error=max(matrix_error,float(np.abs(np.array(proxy.matrix_world)-np.array(helmet.matrix_world)).max()))
 tree=gk.world_bvh(proxy);A=cloth.data.shape_keys.key_blocks[f'Neckline target {i:03d}'];B=cloth.data.shape_keys.key_blocks[f'Neckline target {min(i+1,444):03d}']
 for index in ids:
  p=np.array(A.data[index].co)*(1-a)+np.array(B.data[index].co)*a;d=float(tree.find_nearest(p)[3]);minimum=min(minimum,d)
  if d<.005:bad.append(dict(frame=f,index=index,distance=d))
 if k%100==0:print('## Saved helmet wall',f,'bad',len(bad),flush=True)
passed=not bad and matrix_error<1e-6
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=len(ids),minimum_distance_m=minimum,unsafe=bad,
 proxy_vertices=len(proxy.data.vertices),proxy_faces=len(proxy.data.polygons),outward_world_volume_m3=volume,maximum_matrix_error=matrix_error,pass_guard=passed,
 scope='Actual saved closed outward helmet wall, hidden collision-collection membership,2mm normal collision settings, unchanged parent transform and39 targets at649 times with5mm clearance. Not full simulated cloth or universal containment approval.')
(folder/'saved_guard_audit.json').write_text(json.dumps(result,indent=2));assert passed;print('## Saved wall passed',minimum,flush=True)
