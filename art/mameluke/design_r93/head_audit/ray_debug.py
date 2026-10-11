from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(H),str(P/'design_r88')]
import guard as g,helmet_fit as hf
S=json.loads((P/'design_r92/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();r=bpy.data.objects[s['Mameluke_R92_actor_rig']];F=hf.anatomical_head_frame(r);Fi=F.inverted();h=bpy.data.objects['Mameluke_Lower_Helmet_R14'];w=bpy.data.objects['Mameluke_Folded_Helmet_Rim_Wrap_R24'];ids,faces=hf.shell_component(h)
hc=np.array([Fi@h.matrix_world@v.co for v in h.data.vertices]);wc=np.array([Fi@w.matrix_world@v.co for v in w.data.vertices]);p=np.array([0,0,.14]);new=p+(hc-p)*1.075+np.array([0,.009,0]);oldtree=BVHTree.FromPolygons([Vector(hc[i]) for i in ids],faces);newtree=BVHTree.FromPolygons([Vector(new[i]) for i in ids],faces);miss=[]
for i,q in enumerate(wc):
 r=float(np.linalg.norm(q[:2]));d=Vector((q[0]/r,q[1]/r,0));c=Vector((0,0,q[2]));a=oldtree.ray_cast(c+d*.35,-d,.35)[0];b=newtree.ray_cast(c+d*.35,-d,.35)[0]
 if a is None or b is None:miss.append(dict(id=i,q=q.tolist(),old_miss=a is None,new_miss=b is None,old_nearest=oldtree.find_nearest(Vector(q))[3],new_nearest=newtree.find_nearest(Vector(q))[3]))
out=dict(source_sha256=S['scene_sha256'],head_frame_world=list(map(list,F)),wrap_bounds_headlocal=[wc.min(0).tolist(),wc.max(0).tolist()],misses=miss,source_misses=sum(r['old_miss'] for r in miss),new_misses=sum(r['new_miss'] for r in miss));(H/'ray_debug_receipt.json').write_text(json.dumps(out,indent=2));print('## Ray missed sites',out['source_misses'],out['new_misses'],out['wrap_bounds_headlocal'],miss[:8],flush=True)
