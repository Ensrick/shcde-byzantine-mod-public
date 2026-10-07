"""Resolve the current mount/rider assembly and its evaluated size/attachments."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);assert not out.exists()
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
bank=json.loads(scene['r12_bank']);objects=[]
for obj in scene.objects:
    record=dict(name=obj.name,type=obj.type,visible=not obj.hide_render,parent=obj.parent.name if obj.parent else None,
        parent_type=obj.parent_type,parent_bone=obj.parent_bone,scale=list(obj.scale),
        basis=[list(r) for r in obj.matrix_basis],world=[list(r) for r in obj.matrix_world],
        modifiers=[dict(name=m.name,type=m.type,render=m.show_render,viewport=m.show_viewport,
            object=m.object.name if hasattr(m,'object') and m.object else None) for m in obj.modifiers],
        constraints=[dict(name=c.name,type=c.type,target=c.target.name if hasattr(c,'target') and c.target else None) for c in obj.constraints])
    if obj.type=='MESH' and not obj.hide_render:
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        points=[evaluated.matrix_world@v.co for v in mesh.vertices]
        record.update(vertices=len(points),materials=[m.name if m else None for m in obj.data.materials],
            bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]])
        evaluated.to_mesh_clear()
    if obj.type=='ARMATURE':
        record['bones']={b.name:dict(head=list(obj.matrix_world@b.head),tail=list(obj.matrix_world@b.tail)) for b in obj.pose.bones}
    objects.append(record)
report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frame=scene.frame_current,bank=bank,
            objects=objects,scene_properties={k:scene[k] for k in scene.keys() if k.startswith(('r14','r15'))})
out.write_text(json.dumps(report,indent=2));print(json.dumps(dict(objects=len(objects),visible_meshes=[o for o in objects if o['type']=='MESH' and o['visible']])),flush=True)
