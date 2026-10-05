"""Read-only equipment inventory of the frozen Mameluke and prepared sabre."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r37/manifest.json').read_text())
src=Path(m['variants'][0]['candidate'])
bpy.ops.wm.open_mainfile(filepath=str(src))
def entry(o):
    points=[o.matrix_world@Vector(v) for v in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation]
    return {'name':o.name,'type':o.type,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,
            'parent_bone':o.parent_bone,'bounds':[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]],
            'matrix_world':list(map(list,o.matrix_world)),
            'local_bounds': [[min(v.co[k] for v in o.data.vertices) for k in range(3)], [max(v.co[k] for v in o.data.vertices) for k in range(3)]] if o.type=='MESH' else None,
            'materials':[s.material.name if s.material else None for s in o.material_slots] if o.type=='MESH' else []}
report={'source':str(src),'equipment':[entry(o) for o in bpy.context.scene.objects if any(s in o.name.lower() for s in ('bow','quiver','sabre','scabb','sash','saddle','rig'))],
        'bones':{o.name:{b.name:list(o.matrix_world@b.head) for b in o.pose.bones if b.name in ('pelvis','spine_01','hand_l','hand_r')} for o in bpy.context.scene.objects if o.type=='ARMATURE'}}
bpy.ops.wm.open_mainfile(filepath=str(H.parent/'design_r2/_work/sabre_source.blend'))
report['prepared_sabre']=[entry(o) for o in bpy.context.scene.objects if o.type=='MESH']
(H/'probe.json').write_text(json.dumps(report,indent=2))
print('## R38 equipment inventory saved',flush=True)
