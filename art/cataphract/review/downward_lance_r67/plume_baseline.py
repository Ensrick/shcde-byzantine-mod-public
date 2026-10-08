"""Resample approved plume motion in the rigid helmet frame, never world-space keys."""
import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
p=W.parent/'soft_melee_cape_r58/Cataphract_Soft_Melee_Cape_R58.blend';assert hashlib.sha256(p.read_bytes()).hexdigest()=='ec351369d7d66754461a02df4f4ba2e8f58864b2bb8c91f2e365f0322f70322b'
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;pl=bpy.data.objects['Cataphract_Plume'];he=bpy.data.objects['Cataphract_Helmet']
def ev(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);f=[list(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return q,f
original_p=[];original_h=[]
for phase in range(72):
 scene.frame_set(phase);bpy.context.view_layer.update();pq,pf=ev(pl);hq,hf=ev(he);original_p.append(pq);original_h.append(hq)
original_p=np.array(original_p);original_h=np.array(original_h);canonical=original_h[0];local=[]
for i in range(72):
 x=canonical;y=original_h[i];cx=x.mean(0);cy=y.mean(0);u,s,v=np.linalg.svd((x-cx).T@(y-cy));rot=v.T@np.diag([1,1,np.sign(np.linalg.det(v.T@u.T))])@u.T;translation=cy-rot@cx
 assert np.linalg.norm(x@rot.T+translation-y,axis=1).max()<1e-6
 local.append((original_p[i]-translation)@rot)
local=np.array(local);pin_variation=float(np.abs(local[:,:10]-local[0,:10]).max());assert pin_variation<1e-6,pin_variation
arrays={'plume':[],'helmet':[],'plume_base':[]};rows=[]
for phase in range(100):
 time=phase*72/100;i=int(time)%72;j=(i+1)%72;a=time-int(time);q=local[i]*(1-a)+local[j]*a
 pairs=BVHTree.FromPolygons(q.tolist(),pf,all_triangles=True).overlap(BVHTree.FromPolygons(canonical.tolist(),hf,all_triangles=True));root=q[:10].mean(0)
 beyond=[list(pair) for pair in pairs if np.linalg.norm(q[np.array(pf[pair[0]])].mean(0)-root)>.04]
 arrays['plume'].append(q);arrays['plume_base'].append(q);arrays['helmet'].append(canonical);rows.append({'frame':phase,'source_frame':time,'beyond_root_pairs':beyond})
np.savez_compressed(W/'plume_render_baseline.npz',**{k:np.array(v) for k,v in arrays.items()})
(H/'plume_render_baseline.json').write_text(json.dumps({'source_scene_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'faces':{'plume':pf,'helmet':hf},'phases':rows,'pin_local_variation_m':pin_variation,'scope':'Original approved integer physical plume samples transformed to one rigid helmet frame, then resampled locally over 2.5 s. Source contact identities recomputed independently in that canonical source frame; no recipient geometry or anchor patch used.'},indent=2),encoding='utf-8');print('## local plume samples',pin_variation,flush=True)
