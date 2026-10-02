import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source_idle_r6'))
import source_common as r6
h=r6.h
def facts(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    return dict(name=o.name,vertices=len(pts),faces=len(o.data.polygons),bounds=[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)],matrix=[list(r) for r in o.matrix_world],materials=[m.name if m else None for m in o.data.materials],parent=o.parent.name if o.parent else None,bone=o.parent_bone)
rig,cam=r6.setup_after()
old=bpy.data.objects['Sentinel_Shield_Back']
data={'old':facts(old),'rig_matrix':[list(r) for r in rig.matrix_world]}
for n,a in [('before_back',180),('before_side',90)]:
    h.render.HERE=HERE;(HERE/'out').mkdir(exist_ok=True);h.render.render(n,a)
bpy.ops.wm.open_mainfile(filepath='C:/Users/danjo/Downloads/Medieval+shields.blend')
data['medieval']=[facts(o) for o in bpy.data.objects if o.type=='MESH']
data['images']=[dict(name=i.name,path=i.filepath,packed=bool(i.packed_file),size=list(i.size)) for i in bpy.data.images]
data['materials']=[dict(name=m.name,nodes=[dict(name=n.name,type=n.type,image=n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in m.node_tree.nodes] if m.use_nodes else []) for m in bpy.data.materials]
(HERE/'probe.json').write_text(json.dumps(data,indent=2))
print(json.dumps(data))
