"""Read-only location of actual retained native helmet contacts."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;frame=int(sys.argv[-1])
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins={v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
for o in bpy.context.scene.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
q=np.load(folder/f'preview_{frame:03d}.npz')['positions'];cloth.data.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in cloth.data.loop_triangles])
tree=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True)
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001'];pairs=tree.overlap(gk.world_bvh(helmet))
faces=sorted({a for a,b in pairs});vertices=sorted({int(v) for i in faces for v in tri[i]})
neck=set(json.loads((folder.parent/'unified_guard_v1/anatomical_collar_preflight_v2.json').read_text())['safe_indices']['neck_01'])
counts={str(n):sum(len(set(tri[i])&pins)==n for i in faces) for n in range(4)}
adjacent=set(neck)
for edge in cloth.data.edges:
    if set(edge.vertices)&neck:adjacent.update(edge.vertices)
receipt=dict(frame=frame,pairs=len(pairs),contact_triangles=len(faces),contact_vertices=vertices,
    contact_faces_by_fixed_vertex_count=counts,contact_vertices_neck_pinned=sorted(set(vertices)&neck),
    vertices_within_one_edge_of_neck=len(set(vertices)&adjacent),
    setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    raw_sha256=hashlib.sha256((folder/f'preview_{frame:03d}.npz').read_bytes()).hexdigest(),
    scope='Location/classification of observed raw native triangle contacts only; not unique causation or a simulated correction.')
(folder/f'neck_contacts_{frame:03d}.json').write_text(json.dumps(receipt,indent=2));print('## Native helmet contacts',json.dumps(receipt),flush=True)
