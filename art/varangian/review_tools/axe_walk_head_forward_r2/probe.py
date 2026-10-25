import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();o=bpy.data.objects[WEAPON]
assert not o.hide_render and o.type=='MESH'
v=np.array([list(v.co) for v in o.data.vertices]);head=v[v[:,2]>.4]
rows=[]
for f in [0,15,30,45,60]:
    sc.frame_set(f);bpy.context.view_layer.update();m=o.matrix_world.to_3x3();axis=(m@Vector((0,0,1))).normalized();edge=(m@Vector((0,1,0))).normalized();want=Vector((0,-1,0));want=(want-axis*want.dot(axis)).normalized()
    angle=math.degrees(math.atan2(axis.dot(edge.cross(want)),edge.dot(want)))
    rows.append(dict(frame=f,axis=list(axis),edge=list(edge),edge_forward_dot=edge.dot(want),roll_to_forward_deg=angle,origin=list(o.matrix_world.translation)))
record('probe_actual.json',dict(source_sha256=SOURCE_SHA,parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,scale=list(o.scale),basis=[list(r) for r in o.matrix_basis],animation=o.animation_data.action.name if o.animation_data and o.animation_data.action else None,head_vertices=len(head),head_bounds=[head.min(0).tolist(),head.max(0).tolist()],rows=rows))
print(json.dumps(rows),flush=True)
