"""Compact preserved-model signatures, without excluding the problem garment."""
import bpy,hashlib,json,struct
from array import array
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=str).encode()).hexdigest()
def buffer_hash(seq,field,code,count):
 a=array(code,[0])*count;seq.foreach_get(field,a);return hashlib.sha256(a.tobytes()).hexdigest()
def weights_hash(o):
 h=hashlib.sha256();h.update(json.dumps([g.name for g in o.vertex_groups]).encode())
 if len(o.vertex_groups):
  for v in o.data.vertices:
   h.update(struct.pack('<II',v.index,len(v.groups)))
   for g in v.groups:h.update(struct.pack('<If',g.group,g.weight))
 return h.hexdigest()
def matrix(m):return [list(r) for r in m]
def basic(v):
 if hasattr(v,'__iter__') and not isinstance(v,str):return list(v)
 return v if isinstance(v,(str,float,int,bool)) else str(v)
def signature():
 result=dict(meshes={},bindings={},armatures={},actions={},materials={})
 for o in bpy.data.objects:
  if o.type=='MESH':
   m=o.data;shape=m.shape_keys
   result['meshes'][o.name]=dict(co=buffer_hash(m.vertices,'co','f',len(m.vertices)*3),loops=buffer_hash(m.loops,'vertex_index','i',len(m.loops)),face_loops=buffer_hash(m.polygons,'loop_total','i',len(m.polygons)),material_indices=buffer_hash(m.polygons,'material_index','i',len(m.polygons)),uv=[buffer_hash(u.data,'uv','f',len(u.data)*2) for u in m.uv_layers],materials=[x.name if x else None for x in m.materials],weights=weights_hash(o),shape_keys=None if not shape else [(k.name,buffer_hash(k.data,'co','f',len(k.data)*3)) for k in shape.key_blocks])
  if o.type in ['MESH','ARMATURE']:
   result['bindings'][o.name]=dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,parent_inverse=matrix(o.matrix_parent_inverse),local=matrix(o.matrix_local),hide_render=o.hide_render,hide_viewport=o.hide_viewport,hidden=o.hide_get(),modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render,rig=m.object.name if m.type=='ARMATURE' and m.object else None,preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None,node_group=m.node_group.name if m.type=='NODES' and m.node_group else None) for m in o.modifiers])
  if o.type=='ARMATURE':
   result['armatures'][o.name]=digest(dict(rest=[(b.name,b.parent.name if b.parent else None,matrix(b.matrix_local),b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in o.data.bones],pose=[(p.name,p.rotation_mode,list(p.location),list(p.scale),list(p.rotation_euler),list(p.rotation_quaternion),list(p.lock_location),list(p.lock_rotation),list(p.lock_scale)) for p in o.pose.bones],action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None))
 for a in bpy.data.actions:
  bags=[]
  if a.is_action_layered:
   for l in a.layers:
    for st in l.strips:
     if hasattr(st,'channelbags'):
      for b in st.channelbags:bags.extend(b.fcurves)
  else:bags=list(a.fcurves)
  result['actions'][a.name]=digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in bags])
 for m in bpy.data.materials:
  result['materials'][m.name]=digest(dict(diffuse=list(m.diffuse_color),nodes=None if not m.use_nodes else [(n.name,n.bl_idname,[(i.name,basic(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]) for n in m.node_tree.nodes],links=None if not m.use_nodes else [(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]))
 return result
def differences(a,b):return {k:[n for n in sorted(set(a[k])|set(b[k])) if a[k].get(n)!=b[k].get(n)] for k in a}
