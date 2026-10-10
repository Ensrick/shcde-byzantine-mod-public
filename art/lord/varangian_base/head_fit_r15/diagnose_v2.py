import bpy,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15/v2');rows={}
bpy.context.scene.frame_set(660)
hv,ht=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);hb=BVHTree.FromPolygons(hv,ht,all_triangles=True)
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or not ob.name.startswith('Lord_Helmet') or ob.hide_render:continue
 v,t=gk.world_mesh(ob);pairs=hb.overlap(BVHTree.FromPolygons(v,t,all_triangles=True))
 ids=sorted({j for i,j in pairs});points=[v[i] for j in ids for i in t[j]]
 rows[ob.name]=dict(pairs=len(pairs),lo=[min(p[k] for p in points) for k in range(3)] if points else [],hi=[max(p[k] for p in points) for k in range(3)] if points else [])
print('## Head helmet crossings',json.dumps(rows),flush=True)
(out/'fit1_contacts.json').write_text(json.dumps(rows,indent=2))

