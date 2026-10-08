"""Read-only location/depth diagnostic for the failed half-frame contact gate."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common_r57 as C
args=dict(a.split('=',1) for a in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []));which=args.get('which','candidate')
build=json.loads((H/'build_canter.json').read_text()) if which=='candidate' else {'scene':str(C.GAITS['canter']['preview']),'sha256':C.GAITS['canter']['preview_sha256']};assert C.sha(build['scene'])==build['sha256'];bpy.ops.wm.open_mainfile(filepath=build['scene'])
scene=bpy.context.scene;horse=bpy.data.objects[C.HORSE];ids=set(C.r53_leg_groups([g.name for g in horse.vertex_groups]));mask=np.array([sum(g.weight for g in v.groups if g.group in ids)>.5 for v in horse.data.vertices])
def ev(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([e.matrix_world@v.co for v in me.vertices]);t=np.array([v.vertices[:] for v in me.loop_triangles]);e.to_mesh_clear();return q,t
def bv(q,t):return BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
rows=[]
for f,label in [(4.5,'rear'),(6.5,'rear'),(26.5,'head')]:
 scene.frame_set(int(f),subframe=.5);bpy.context.view_layer.update();hq,ht=ev(horse);lt=ht[mask[ht].all(1)] if label=='rear' else ht;hb=bv(hq,lt)
 ob=bpy.data.objects[C.PHYS[C.ARMOR[1]] if label=='rear' else C.R9];q,t=ev(ob);pairs=bv(q,t).overlap(hb);vi=sorted({int(v) for i,j in pairs for v in t[i]});pts=q[vi];dist=[];signed=[]
 for p in pts:
  hit=hb.find_nearest(p);dist.append(hit[3]);signed.append(float(np.dot(p-np.array(hit[0]),np.array(hit[1]))))
 row={'frame':f,'label':label,'pairs':len(pairs),'points':len(vi),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()] if len(vi) else [],'nearest_distance_mm':[min(dist)*1000,max(dist)*1000] if dist else [],'signed_nearest_mm':[min(signed)*1000,max(signed)*1000] if signed else [],'modifiers':[(m.name,m.type) for m in ob.modifiers]}
 rows.append(row)
 if label=='rear':np.savez_compressed(C.W/f'half_rear_{f}.npz',points=pts)
(H/f'half_contact_probe_{which}.json').write_text(json.dumps({'scene_sha256':build['sha256'],'rows':rows},indent=2));print(json.dumps(rows,indent=2),flush=True)
