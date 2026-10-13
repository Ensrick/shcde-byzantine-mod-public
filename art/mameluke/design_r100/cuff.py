"""Identify real scale cuff and gloved hand; local geometry, never finger posing."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
sys.path.insert(0,str(a.R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
HAND='Cataphract_Varangian_Gloved_Hands_R2'
S=json.loads((H.parent/'design_r99/idle_scene_receipt.json').read_text(encoding='utf-8'))

def open_source():
 assert a.g.sha(S['scene'])==S['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1)

def axis():
 r=bpy.data.objects[a.ACTOR];b=r.pose.bones['lowerarm_r']
 end=np.array(r.matrix_world@b.tail);v=np.array(r.matrix_world@(b.tail-b.head));v/=np.linalg.norm(v)
 return end,v

def weights(v,names,allowed):
 return sum(w.weight for w in v.groups if names[w.group] in allowed)

def actual(ob,allowed,lower=None):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  names={g.index:g.name for g in ob.vertex_groups}
  v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);m.calc_loop_triangles()
  selected={q.index for q in m.vertices if weights(q,names,allowed)>.65}
  if lower is not None:
   wrist,direction=axis();selected={i for i in selected if np.dot(v[i]-wrist,direction)>lower}
  t=np.array([list(q.vertices) for q in m.loop_triangles if all(i in selected for i in q.vertices)],np.int32)
  assert len(t)>10,('Actual anatomical surface must be nonempty',ob.name,len(t))
  return v,t
 finally:e.to_mesh_clear()

def hand():
 r=bpy.data.objects[a.ACTOR]
 group={'hand_r'}|{b.name for b in r.pose.bones['hand_r'].children_recursive}
 return actual(bpy.data.objects[HAND],group)

def armor():return actual(bpy.data.objects[a.TORSO],{'lowerarm_r','hand_r'},-.105)

def contact():
 v,t=armor();q,u=hand()
 pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
 count=crossing_pairs(v,t,q,u,pairs)
 wrist,d=axis();used=np.unique(t)
 return {'frame':bpy.context.scene.frame_current+bpy.context.scene.frame_subframe,'cuff_triangles':len(t),'hand_triangles':len(u),'crossing_pairs':count,'distal_cuff_m':float(np.max((v[used]-wrist)@d)),'proximal_cuff_m':float(np.min((v[used]-wrist)@d))}

def raw_selection():
 o=bpy.data.objects[a.TORSO];names={g.index:g.name for g in o.vertex_groups}
 v=a.surface(o);assert len(v)==len(o.data.vertices),'No topology-changing modifier allowed'
 wrist,d=axis();t=(v-wrist)@d
 ids=np.array([q.index for q in o.data.vertices if weights(q,names,{'lowerarm_r','hand_r'})>.8 and t[q.index]>-.105],np.int32)
 assert len(ids)>10
 return ids,v,t

def structure(o):
 h=hashlib.sha256();m=o.data
 for rows,prop,size,dt in [(m.edges,'vertices',len(m.edges)*2,np.int32),(m.loops,'vertex_index',len(m.loops),np.int32),(m.polygons,'loop_total',len(m.polygons),np.int32),(m.polygons,'material_index',len(m.polygons),np.int32)]:
  arr=np.empty(size,dt);rows.foreach_get(prop,arr);h.update(arr.tobytes())
 for layer in m.uv_layers:
  arr=np.empty(len(layer.data)*2,np.float32);layer.data.foreach_get('uv',arr);h.update(layer.name.encode());h.update(arr.tobytes())
 h.update(a.g.digest([g.name for g in o.vertex_groups]).encode())
 h.update(np.array([(v.index,w.group,w.weight) for v in m.vertices for w in v.groups],np.float64).tobytes())
 return h.hexdigest()
