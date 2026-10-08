"""New embedded horse arrow only; preserve all R69 native action/appearance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
def world(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
 v=[ev.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];ev.to_mesh_clear();return v,t
def frame(f):
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def pose(anchor):
 v,_=world(bpy.data.objects[anchor['object']]);a,b,c=[v[i] for i in anchor['ids']]
 p=sum((q*w for q,w in zip([a,b,c],anchor['weights'])),Vector());x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
 return p,Matrix((x,y,n)).transposed()
if __name__=='__main__':
 rec=json.loads((H/'intake.json').read_text(encoding='utf-8'));assert sha(S)==rec['source_sha256'];assert sha(D)==rec['donor_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;frame(1)
 with bpy.data.libraries.load(str(D),link=False) as (a,b):b.objects=['BR_R55_Arrow_Horse_Front_Flank']
 arrow=b.objects[0];assert arrow is not None;s.collection.objects.link(arrow);arrow.name='Cataphract_R70_Arrow_Horse_Front_Flank';arrow.animation_data_clear();arrow.parent=None;arrow.constraints.clear();arrow.rotation_mode='QUATERNION';arrow.scale=(1,1,1)
 host=bpy.data.objects['Cataphract_R6_Front_Quarter_Armor'];v,t=world(host);hit,n,tri,dist=BVHTree.FromPolygons(v,t,all_triangles=True).ray_cast(Vector((-2,-.6,1.15)),Vector((1,0,0)),5);assert hit is not None
 ids=t[tri];a,b,c=[v[i] for i in ids];uv=np.linalg.lstsq(np.column_stack([np.array(b-a),np.array(c-a)]),np.array(hit-a),rcond=None)[0]
 anchor={'object':host.name,'ids':list(ids),'weights':[1-float(uv.sum()),float(uv[0]),float(uv[1])],'entry_frame1':list(hit)}
 p,m=pose(anchor);outward=(m.col[2]+Vector((0,-.55,.12))).normalized();anchor['outward_local']=list(m.inverted()@outward)
 previous=None
 for k in range(769):
  f=1+k/4;frame(f);p,m=pose(anchor);axis=(m@Vector(anchor['outward_local'])).normalized();q=axis.to_track_quat('Z','Y')
  if previous and q.dot(previous)<0:q.negate()
  previous=q.copy();arrow.location=p;arrow.rotation_quaternion=q
  arrow.keyframe_insert('location',frame=f);arrow.keyframe_insert('rotation_quaternion',frame=f)
 action=arrow.animation_data.action
 for curve in action.fcurves:
  for key in curve.keyframe_points:key.interpolation='LINEAR'
 arrow['purpose']='Arrow inherited from approved Border Rider R56; enters right front horse armor. R69 complete fall unchanged.'
 frame(1);candidate=W/'Cataphract_Arrow_Death_R70_Preview.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 rec.update(scene=str(candidate),sha256=sha(candidate),anchor=anchor,arrow=arrow.name,arrow_dimensions_m={'length':.682,'exposed':.5885,'shaft_diameter':.0132},rider_pool='R68_Donor_Ground_Blood',rider_pool_growth_frames=[49,73],rider_pool_full_through=193,frames=[1,193],fps=40,status='PROPOSED',installed=False)
 (H/'scene_receipt.json').write_text(json.dumps(rec,indent=2),encoding='utf-8');print('## R70 saved: horse arrow only, R69 pool/action retained',flush=True)
