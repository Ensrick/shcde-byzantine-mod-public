"""Read-only contact gate on actual unsimulated garment at source entry."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for o in bpy.context.scene.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();q,t=gk.world_mesh(cloth)
tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);rows={}
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob==cloth or 'Cloak' in ob.name or 'cloak' in ob.name or 'Cloth' in ob.name:continue
    vertices,triangles=gk.world_mesh(ob)
    if not len(triangles):continue
    pairs=tree.overlap(gk.world_bvh(ob))
    if pairs:rows[ob.name]=dict(pairs=len(pairs),cloth_vertices=sorted({int(j) for i,k in pairs for j in t[i]}))
receipt=dict(frame=120,raw_rest_contacts=rows,pass_raw_initial=not rows,
    scope='Actual unsimulated source entry garment versus complete displayed body/gear. Raw mid-surface only; no shell clearance certificate or simulation acceptance.')
(folder/'initial_garment_audit.json').write_text(json.dumps(receipt,indent=2));print('## Actual raw initial garment',json.dumps({k:v['pairs'] for k,v in rows.items()}),flush=True)
