import bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
scene=bpy.context.scene;scene.frame_set(1);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix;inv=spine.inverted()
rows=[]
for o in scene.objects:
    if o.type!='MESH' or o.hide_render or not o.visible_get():continue
    if not any(k in o.name for k in ['Quilted','Shield','Round_R8','Bow','String','Quiver','Body','Shoulder']):continue
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();pts=np.array([list(inv@(e.matrix_world@v.co)) for v in mesh.vertices]);e.to_mesh_clear()
    if len(pts):rows.append({'name':o.name,'vertices':len(pts),'world_origin':list(o.matrix_world.translation),'spine_min':pts.min(axis=0).tolist(),'spine_max':pts.max(axis=0).tolist(),'spine_mean':pts.mean(axis=0).tolist(),'modifiers':[(m.name,m.type) for m in o.modifiers]})
r={'spine_world':[list(row) for row in spine],'meshes':rows,'frame':1}
(H/'out/source_geometry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
