"""Read-only actual starting-cloth self intersections and duplicate boundaries."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
source=Path(bpy.data.filepath)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for modifier in cloth.modifiers:
    if modifier.type=='CLOTH':modifier.show_viewport=False
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
q,t=gk.world_mesh(cloth)
assert len(q)==2754 and np.isfinite(q).all()
tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
crossings=[]
for a,b in tree.overlap(tree):
    if a>=b or set(t[a])&set(t[b]):continue
    crossings.append([int(a),int(b)])
edges={tuple(sorted(e.vertices)) for e in cloth.data.edges}
near=[]
for a in range(len(q)):
    distances=np.linalg.norm(q[a+1:]-q[a],axis=1)
    for offset in np.flatnonzero(distances<.001):
        b=a+1+int(offset)
        if (a,b) not in edges:near.append([a,b,float(distances[offset])])
fixed={v.index for v in cloth.data.vertices for group in v.groups if group.group==cloth.vertex_groups[ next(m for m in cloth.modifiers if m.type=='CLOTH').settings.vertex_group_mass].index and group.weight>0}
record=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frame=1,vertices=len(q),triangles=len(t),fixed_supports=len(fixed),
    nonadjacent_intersecting_triangle_pairs=crossings,
    crossing_vertices=sorted({int(i) for a,b in crossings for face in [t[a],t[b]] for i in face}),
    distinct_nonedged_vertex_pairs_under_1mm=near,pass_raw_self_intersections=not crossings,
    scope='Actual evaluated starting mid-surface; ignores pairs sharing a vertex, matching connected-face exclusion. Near vertices are diagnostics, not automatic failures or permission to weld. No shell, later motion, simulation or author acceptance claim.')
(out/'rest_self_contact.json').write_text(json.dumps(record,indent=2))
np.savez_compressed(out/'rest_actual.npz',positions=q,triangles=t)
print('## Actual starting self contact',len(crossings),'nonadjacent crossings;',len(near),'non-edge vertex pairs under1mm',flush=True)
