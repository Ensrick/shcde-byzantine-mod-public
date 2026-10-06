"""Read-only mounted pose, region and attachment inventory."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np

source, report = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
assert not report.exists()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bpy.context.view_layer.update()
result = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              frame=scene.frame_current,bank=json.loads(scene['r12_bank']),objects={},rigs={})
for obj in scene.objects:
    if obj.type == 'ARMATURE':
        result['rigs'][obj.name] = dict(matrix=[list(r) for r in obj.matrix_world],
            action=obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
            bones={b.name:dict(head=list(obj.matrix_world@b.head),tail=list(obj.matrix_world@b.tail),
                   rest_head=list(b.bone.head_local),rest_tail=list(b.bone.tail_local),
                   mode=b.rotation_mode,rotation=list(b.rotation_quaternion),euler=list(b.rotation_euler),
                   location=list(b.location),scale=list(b.scale),constraints=[c.type for c in b.constraints])
                   for b in obj.pose.bones if 'Hand' not in b.name or b.name.endswith('Hand')})
    elif obj.type == 'MESH' and not obj.hide_render:
        e = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = e.to_mesh()
        points = np.array([list(e.matrix_world@v.co) for v in mesh.vertices])
        regions = {}
        for group in obj.vertex_groups:
            ids = [v.index for v in obj.data.vertices if any(g.group==group.index and g.weight>.05 for g in v.groups)]
            if ids and len(points)==len(obj.data.vertices):
                p = points[ids]
                regions[group.name] = dict(count=len(ids),bounds=[p.min(0).tolist(),p.max(0).tolist()])
        result['objects'][obj.name] = dict(vertices=len(obj.data.vertices),evaluated_vertices=len(mesh.vertices),
            faces=len(obj.data.polygons),bounds=[points.min(0).tolist(),points.max(0).tolist()],
            materials=[m.name if m else None for m in obj.data.materials],
            material_faces={str(i):sum(p.material_index==i for p in obj.data.polygons) for i in range(len(obj.data.materials))},
            matrix=[list(r) for r in obj.matrix_world],parent=obj.parent.name if obj.parent else None,
            parent_bone=obj.parent_bone,modifiers=[dict(name=m.name,type=m.type,render=m.show_render,viewport=m.show_viewport,
              object=m.object.name if hasattr(m,'object') and m.object else None) for m in obj.modifiers],
            shape_keys=[k.name for k in obj.data.shape_keys.key_blocks] if obj.data.shape_keys else [],regions=regions)
        e.to_mesh_clear()
report.parent.mkdir(parents=True,exist_ok=True)
report.write_text(json.dumps(result,indent=2))
print(json.dumps(dict(objects=len(result['objects']),rigs=list(result['rigs']),report=str(report))),flush=True)
