"""Self-contained native geometry keys; no simulation replay needed to review."""
import bpy,numpy as np
from mathutils import Matrix
def freeze(o,rows,label):
 rows=np.asarray(rows);assert rows.shape[1]==len(o.data.vertices) and np.isfinite(rows).all()
 o.animation_data_clear();o.parent=None;o.matrix_world=Matrix.Identity(4);o.data=o.data.copy();o.shape_key_clear()
 for m in list(o.modifiers):
  if m.type in ['ARMATURE','SHRINKWRAP','CLOTH','COLLISION']:o.modifiers.remove(m)
 o.data.vertices.foreach_set('co',rows[0].ravel());o.data.update();o.shape_key_add(name='Basis')
 for f,row in enumerate(rows,1):
  block=o.shape_key_add(name=f'{label}_{f:03d}');block.data.foreach_set('co',row.ravel())
  for t,value in [(f-1,0),(f,1),(f+1,0)]:block.value=value;block.keyframe_insert('value',frame=t)
 for fc in o.data.shape_keys.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
def coords(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();q=np.array([list(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear();return q
def linear(o):
 for fc in o.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
