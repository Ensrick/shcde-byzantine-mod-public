"""Add only a rigid horse arrow to the approved R70 action."""
from pathlib import Path
import json,hashlib,sys
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
I=json.loads((H/'intake.json').read_text())
O=Path(I['output'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def frame(f):
 bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def surface(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
 v=[ev.matrix_world@p.co for p in mesh.vertices];t=[tuple(p.vertices) for p in mesh.loop_triangles]
 ev.to_mesh_clear();return v,t
def anchor_pose(anchor):
 v,_=surface(bpy.data.objects[anchor['object']]);a,b,c=[v[k] for k in anchor['ids']]
 p=sum((q*w for q,w in zip([a,b,c],anchor['weights'])),Vector());x=(b-a).normalized();n=(b-a).cross(c-a).normalized()
 return p,Matrix((x,n.cross(x),n)).transposed()
if __name__=='__main__':
 assert sha(I['source'])==I['source_sha256'] and sha(I['arrow_donor'])==I['arrow_donor_sha256']
 bpy.ops.wm.open_mainfile(filepath=I['source']);s=bpy.context.scene;frame(1)
 with bpy.data.libraries.load(I['arrow_donor'],link=False) as (a,b):b.objects=[I['arrow_object']]
 arrow=b.objects[0];s.collection.objects.link(arrow);arrow.name='Mameluke_R71_Arrow_Horse_Front_Flank'
 arrow.animation_data_clear();arrow.parent=None;arrow.constraints.clear();arrow.rotation_mode='QUATERNION';arrow.scale=(1,1,1)
 host=bpy.data.objects['Cataphract_R6_Front_Quarter_Armor'];v,t=surface(host)
 hit,n,tri,dist=BVHTree.FromPolygons(v,t,all_triangles=True).ray_cast(Vector((-2,-.6,1.15)),Vector((1,0,0)),5)
 assert hit is not None
 ids=t[tri];a,b,c=[v[k] for k in ids]
 uv=np.linalg.lstsq(np.column_stack([np.array(b-a),np.array(c-a)]),np.array(hit-a),rcond=None)[0]
 anchor={'object':host.name,'ids':list(ids),'weights':[1-float(uv.sum()),float(uv[0]),float(uv[1])],'entry_frame1':list(hit)}
 p,m=anchor_pose(anchor)
 # The subdivided armor's winding may point inward. The ray arrives from the
 # animal's right flank (-X), so signed outward is independently identified.
 normal=m.col[2].copy()
 anchor['raw_triangle_normal_frame1']=list(normal)
 if normal.dot(Vector((-1,0,0)))<0:normal.negate()
 outward=(normal+Vector((0,-.15,.12))).normalized()
 assert outward.x<-.5,('signed flank outward direction',list(outward))
 anchor['signed_outward_frame1']=list(outward)
 anchor['outward_local']=list(m.inverted()@outward)
 previous=None
 for k in range(929):
  f=1+k/4;frame(f);p,m=anchor_pose(anchor);axis=(m@Vector(anchor['outward_local'])).normalized();q=axis.to_track_quat('Z','Y')
  if previous and q.dot(previous)<0:q.negate()
  previous=q.copy();arrow.location=p;arrow.rotation_quaternion=q
  arrow.keyframe_insert('location',frame=f);arrow.keyframe_insert('rotation_quaternion',frame=f)
 for fc in arrow.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
 arrow['purpose']='Existing native-sized Border Rider arrow; embedded horse front flank, following the actual evaluated armor triangle. Approved R70 action unchanged.'
 frame(1);out=O/'Mameluke_R71_Arrow_Death_Sabre_Outward_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
 rec={k:I[k] for k in ['source','source_sha256','source_approval','arrow_donor','arrow_donor_sha256','frames','fps','hold_from','allowed_changes']}
 rec.update(scene=str(out),sha256=sha(out),anchor=anchor,arrow=arrow.name,arrow_length_m=.682,arrow_exposed_length_m=.5885,
  shaft_diameter_m=.0132,blood='Mameluke_R70_Death_Ground_Blood',incoming_projectile=False,rider_chest_arrow=False,status='PROPOSED native review',installed=False)
 (H/'scene_receipt.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
 assert sha(I['source'])==I['source_sha256']
 print('## saved same fall plus horse arrow',out,flush=True)
