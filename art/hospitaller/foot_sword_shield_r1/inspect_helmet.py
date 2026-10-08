"""Trace the actual helmet material assignment across the idle window."""
import json
import sys
from pathlib import Path

import bpy

root = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.open_mainfile(filepath=str(root / 'foot_shield_frozen.blend'))
scene = bpy.context.scene
helmet = bpy.data.objects['Helmet']
rows = []
for frame in (270, 294, 296, 300, 330, 345):
    scene.frame_set(frame)
    ev = helmet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mats = []
    for slot in helmet.material_slots:
        material = slot.material
        mats.append(dict(name=material.name, nodes=[dict(name=n.name, type=n.type,
            image=getattr(getattr(n, 'image', None), 'name', None),
            inputs=[dict(name=s.name, value=list(s.default_value) if hasattr(s.default_value, '__len__') else s.default_value,
                links=[(l.from_node.name, l.from_socket.name) for l in s.links])
                for s in n.inputs if hasattr(s, 'default_value')]) for n in material.node_tree.nodes]))
    rows.append(dict(frame=frame, materials=mats, visible=not helmet.hide_render,
        modifiers=[(m.name, m.type, m.show_render) for m in helmet.modifiers],
        matrix=[list(row) for row in helmet.matrix_world],
        vertices=len(mesh.vertices), materials_polygons=sorted(set(p.material_index for p in mesh.polygons))))
    ev.to_mesh_clear()
(root / 'helmet_diagnostics.json').write_text(json.dumps(rows, indent=2))
print(json.dumps(rows, indent=2))
