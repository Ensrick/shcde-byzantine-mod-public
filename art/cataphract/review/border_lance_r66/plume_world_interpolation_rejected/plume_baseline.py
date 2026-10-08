"""Read-only rendered plume/helmet baseline from the exact approved R58 scene."""
import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_lance_r66')
p=W.parent/'soft_melee_cape_r58/Cataphract_Soft_Melee_Cape_R58.blend'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ec351369d7d66754461a02df4f4ba2e8f58864b2bb8c91f2e365f0322f70322b'
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
pl=bpy.data.objects['Cataphract_Plume'];he=bpy.data.objects['Cataphract_Helmet'];arrays={'plume':[],'helmet':[],'plume_base':[]};faces={};rows=[]
def ev(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);f=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return q,f
for phase in range(100):
 source_phase=phase*72/100;scene.frame_set(int(source_phase),subframe=source_phase%1);bpy.context.view_layer.update();pq,pf=ev(pl);hq,hf=ev(he)
 arrays['plume'].append(pq);arrays['helmet'].append(hq);faces['plume']=pf;faces['helmet']=hf
 pairs=BVHTree.FromPolygons(pq.tolist(),pf,all_triangles=True).overlap(BVHTree.FromPolygons(hq.tolist(),hf,all_triangles=True))
 mods=[m for m in pl.modifiers if m.type=='SUBSURF' and m.show_viewport]
 for m in mods:m.show_viewport=False
 bpy.context.view_layer.update();raw,_=ev(pl);arrays['plume_base'].append(raw)
 for m in mods:m.show_viewport=True
 bpy.context.view_layer.update();root=raw[:10].mean(0)
 beyond=[list(pair) for pair in pairs if np.linalg.norm(pq[np.array(pf[pair[0]])].mean(0)-root)>.04]
 rows.append({'frame':phase,'source_frame':source_phase,'beyond_root_pairs':beyond})
np.savez_compressed(W/'plume_render_baseline.npz',**{k:np.array(v) for k,v in arrays.items()})
(H/'plume_render_baseline.json').write_text(json.dumps({'source_scene_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'faces':faces,'phases':rows,'scope':'Actual evaluated source plume/helmet geometry and triangle identities; inherited contacts are disclosed, not cleared.'},indent=2))
print('## approved plume geometry',[(k,np.array(v).shape) for k,v in arrays.items()],flush=True)
