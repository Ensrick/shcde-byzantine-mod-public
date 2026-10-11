from pathlib import Path
import bpy,bmesh,json,sys,numpy as np
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene'])
o=bpy.data.objects['CC0_Head_Only'];bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table()
edges=[e for e in bm.edges if e.is_boundary and max(v.co.z for v in e.verts)<1.40]
rows=[dict(ids=[v.index for v in e.verts],co=[list(v.co) for v in e.verts]) for e in edges]
low=[dict(index=v.index,co=list(v.co)) for v in bm.verts if v.co.z<1.37]
(H/'neck_boundary.json').write_text(json.dumps(dict(head_geometry_source=S['scene_sha256'],lower_boundary_edges=rows,lower_vertices=low),indent=2),encoding='utf-8')
print('## authentic head lower boundary',len(edges),'low vertices',len(low),flush=True)
bm.free()
