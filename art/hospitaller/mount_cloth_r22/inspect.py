"""Inventory actual cloth topology and inherited native controls read-only."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
scene.frame_set(1)
for o in scene.objects:
    o.hide_viewport=False
    o.hide_set(False)
bpy.context.view_layer.update()
report={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'objects':[]}
arrays={}
for obj in scene.objects:
    if obj.type!='MESH' or not any(s in obj.name.lower() for s in ('cape','mantle','body','horse','saddle','sheath','scabbard')):
        continue
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    p=np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
    row=dict(name=obj.name,hidden=obj.hide_render,vertices=len(obj.data.vertices),evaluated_vertices=len(p),
        polygons=len(obj.data.polygons),parent=obj.parent.name if obj.parent else None,parent_bone=obj.parent_bone,
        groups={g.name:sum(any(w.group==g.index for w in v.groups) for v in obj.data.vertices) for g in obj.vertex_groups},
        bounds=np.stack((p.min(0),p.max(0))).tolist(),modifiers=[],
        attributes=[dict(name=a.name,type=a.data_type,domain=a.domain) for a in obj.data.attributes])
    for m in obj.modifiers:
        rec=dict(name=m.name,type=m.type,enabled=m.show_viewport)
        if m.type=='CLOTH':
            rec['settings']={k:getattr(m.settings,k) for k in ('quality','mass','pin_stiffness','air_damping','goal_friction','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','vertex_group_mass')}
        row['modifiers'].append(rec)
    report['objects'].append(row)
    if 'cape' in obj.name.lower() or 'mantle' in obj.name.lower():
        arrays[obj.name]=p
    ev.to_mesh_clear()
(out/'inventory.json').write_text(json.dumps(report,indent=2))
np.savez_compressed(out/'surfaces.npz',**arrays)
print(json.dumps(report,indent=2))
