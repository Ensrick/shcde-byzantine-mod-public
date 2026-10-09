"""Read-only inventory of the approved scene's weapon attachment frames."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
SOURCE = Path(r'D:\CodexArtReviews\icon_bearer_idle_r89\icon_bearer_idle_r89_LOCAL.blend')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == 'c4e97791e17ac8c180884ab502967636128a77d6d4204d802ab6d459f943c218'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(265)
def matrix(m):
    return [[float(v) for v in row] for row in m]
objects = []
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE' or any(x in obj.name.lower() for x in ('sword', 'spathion', 'scabbard', 'grip', 'socket')):
        rec = dict(name=obj.name, type=obj.type, parent=obj.parent.name if obj.parent else None,
                   parent_type=obj.parent_type, parent_bone=obj.parent_bone, world=matrix(obj.matrix_world),
                   basis=matrix(obj.matrix_basis), inverse=matrix(obj.matrix_parent_inverse),
                   dimensions=list(obj.dimensions), hide_render=obj.hide_render,
                   constraints=[dict(name=c.name,type=c.type) for c in obj.constraints])
        if obj.type == 'MESH':
            rec['bounds'] = [list(c) for c in obj.bound_box]
            rec['materials'] = [m.name if m else None for m in obj.data.materials]
            rec['vertices'] = len(obj.data.vertices)
            by_material = {}
            for i, mat in enumerate(obj.data.materials):
                indices = {j for p in obj.data.polygons if p.material_index == i for j in p.vertices}
                coords = [obj.data.vertices[j].co for j in indices]
                if coords:
                    by_material[mat.name] = dict(count=len(coords), min=[min(v[k] for v in coords) for k in range(3)],
                                                 max=[max(v[k] for v in coords) for k in range(3)])
            rec['material_bounds'] = by_material
        if obj.type == 'ARMATURE':
            rec['action'] = obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None
            rec['bones'] = {b.name:dict(head=list(b.head), tail=list(b.tail), matrix=matrix(b.matrix))
                            for b in obj.pose.bones if any(x in b.name.lower() for x in ('hand','lowerarm','upperarm','pelvis'))}
        objects.append(rec)
data = dict(source=str(SOURCE), frame_range=[bpy.context.scene.frame_start,bpy.context.scene.frame_end],
            objects=objects, cameras=[o.name for o in bpy.data.objects if o.type=='CAMERA'],
            lights=[o.name for o in bpy.data.objects if o.type=='LIGHT'],
            handlers=[getattr(h,'__name__',str(h)) for h in bpy.app.handlers.frame_change_post])
(HERE/'scene_inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('INVENTORY_WRITTEN', str(HERE/'scene_inventory.json'))
