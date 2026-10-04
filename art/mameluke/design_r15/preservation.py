"""Cached geometry/UV/weight snapshots for unchanged source meshes."""
import bpy,numpy as np,hashlib,json
def geometry_snapshot():
 cache={};result={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  key=o.data.as_pointer()
  if key not in cache:
   mesh=o.data;h=hashlib.sha256();co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',co);h.update(co.tobytes())
   loops=np.empty(len(mesh.loops),dtype=np.int32);mesh.loops.foreach_get('vertex_index',loops);h.update(loops.tobytes())
   starts=np.empty(len(mesh.polygons),dtype=np.int32);totals=starts.copy();mesh.polygons.foreach_get('loop_start',starts);mesh.polygons.foreach_get('loop_total',totals);h.update(starts.tobytes());h.update(totals.tobytes())
   for layer in mesh.uv_layers:
    uv=np.empty(len(layer.data)*2,dtype=np.float32);layer.data.foreach_get('uv',uv);h.update(layer.name.encode());h.update(uv.tobytes())
   h.update(json.dumps([[(g.group,g.weight) for g in v.groups] for v in mesh.vertices]).encode());cache[key]=h.hexdigest()
  result[o.name]={'mesh':cache[key],'groups':[g.name for g in o.vertex_groups]}
 return result
def poses():return {o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
