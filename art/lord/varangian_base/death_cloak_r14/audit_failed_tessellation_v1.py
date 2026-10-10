"""Read-only retained raw surface: compare fixed initial and deformed quad splits."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;frame=int(sys.argv[-1]);cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
    for modifier in ob.modifiers:
        if modifier.type=='CLOTH':modifier.show_viewport=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
q=np.load(folder/f'preview_{frame:03d}.npz')['positions']
design=np.load(folder/'refined_physical_input.npz',allow_pickle=True)
meshes=[];triangles=[]
for label,positions in [('initial',design['rest']),('deformed',q)]:
    mesh=bpy.data.meshes.new('R14 diagnostic '+label);mesh.from_pydata(positions.tolist(),[],design['faces'].tolist());mesh.update();mesh.calc_loop_triangles()
    meshes.append(mesh);triangles.append(np.array([tuple(t.vertices) for t in mesh.loop_triangles]));assert len(mesh.loop_triangles)==5215
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001'];helmet_bvh=gk.world_bvh(helmet)
proxy=bpy.data.objects['R14 thin helmet guard'];proxy_bvh=gk.world_bvh(proxy)
rows={}
fixed_set={tuple(sorted(t)) for t in triangles[0]}
for label,tri,mesh in zip(['initial','deformed'],triangles,meshes):
    tree=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True)
    pairs=tree.overlap(helmet_bvh);ids=sorted({a for a,b in pairs})
    rows[label]=dict(helmet_pairs=len(pairs),proxy_pairs=len(tree.overlap(proxy_bvh)),
        contact_triangles=[dict(indices=[int(v) for v in tri[i]],polygon_index=mesh.loop_triangles[i].polygon_index,exists_in_initial_split=tuple(sorted(tri[i])) in fixed_set,
            world_points=q[tri[i]].tolist()) for i in ids])
changed=sum(tuple(sorted(t)) not in fixed_set for t in triangles[1])
record=dict(frame=frame,rows=rows,new_deformed_triangles=changed,setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    raw_sha256=hashlib.sha256((folder/f'preview_{frame:03d}.npz').read_bytes()).hexdigest(),
    scope='Actual saved raw positions and current body/helmet; original face layout triangulated at initial and deformed coordinates. Identifies surface definition differences only; does not inspect native cloth solver memory or prove cause.')
(folder/f'tessellation_{frame:03d}.json').write_text(json.dumps(record,indent=2))
print('## Raw tessellation comparison',json.dumps({k:dict(helmet_pairs=v['helmet_pairs'],proxy_pairs=v['proxy_pairs']) for k,v in rows.items()}),'new triangles',changed,flush=True)
