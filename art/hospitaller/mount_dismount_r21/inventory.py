"""Read the exact current mounted scene without altering its saved data."""
import json
from pathlib import Path
import sys
import bpy

source, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bpy.context.view_layer.update()
result = {'banks': {k: json.loads(scene[k]) for k in ('r12_bank', 'r18_bank')},
          'rigs': {}, 'visible_meshes': [], 'actions': [a.name for a in bpy.data.actions]}
for obj in scene.objects:
    if obj.type == 'ARMATURE':
        result['rigs'][obj.name] = dict(matrix=[list(r) for r in obj.matrix_world],
            action=obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
            bones=[dict(name=b.name, head=list(obj.matrix_world @ b.head),
                        tail=list(obj.matrix_world @ b.tail), mode=b.rotation_mode,
                        constraints=[c.type for c in b.constraints]) for b in obj.pose.bones])
    if obj.type == 'MESH' and not obj.hide_render:
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        points = [ev.matrix_world @ v.co for v in mesh.vertices]
        result['visible_meshes'].append(dict(name=obj.name, vertices=len(mesh.vertices),
            parent=obj.parent.name if obj.parent else None, parent_type=obj.parent_type,
            parent_bone=obj.parent_bone, matrix=[list(r) for r in obj.matrix_world],
            bounds=[[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)],
            modifiers=[dict(name=m.name, type=m.type, enabled=m.show_viewport,
                            object=m.object.name if m.type=='ARMATURE' and m.object else None) for m in obj.modifiers],
            groups=[g.name for g in obj.vertex_groups]))
        ev.to_mesh_clear()
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2))
print(json.dumps({'rigs': list(result['rigs']), 'meshes': len(result['visible_meshes']),
                  'actions': result['actions'], 'out': str(out)}))
