"""Correct actual evaluated tail contacts only; leave clear source phases exact."""
from pathlib import Path
import bpy,numpy as np,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';bf=json.loads((W/'capture_topology.json').read_text())['collider_faces']['Horse'];body=np.load(D/'actual_horse_half_phases.npz')['body'];src=np.load(W.parent/'design_r52/unchanged_r13_positions.npz');top=json.loads((H/'native_tail_topology.json').read_text());result={};rows=[]
def contained(tree,x):
 loc,n,fi,dd=tree.find_nearest(Vector(x))
 if dd>.1 or (Vector(x)-loc).dot(n)>=0:return None
 votes=0
 for direction in ((1,0,0),(0,1,0),(0,0,1)):
  hits=0;o=Vector(x);dv=Vector(direction)
  for _ in range(64):
   hit=tree.ray_cast(o,dv)
   if hit[0] is None:break
   hits+=1;o=hit[0]+dv*1e-5
  votes+=hits%2
 return (np.array(n),dd) if votes>=2 else None
for name in src.files:
 old=src[name];nv=old.shape[1];me=bpy.data.meshes.new(name);me.from_pydata(old[0].tolist(),[],top[name]['faces']);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);so=ob.modifiers.new('native shell','SOLIDIFY');so.thickness=top[name]['modifiers'][0]['thickness'];so.offset=0;so.use_even_offset=False;out=[]
 for k in range(32):
  tree=BVHTree.FromPolygons(body[k*2].tolist(),bf);q=old[k].copy();initial=q.copy()
  for step in range(8):
   me.vertices.foreach_set('co',q.ravel());me.update();bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();v=np.array([x.co[:] for x in mesh.vertices]);tri=np.array([t.vertices[:] for t in mesh.loop_triangles]);ev.to_mesh_clear()
   assert len(v)==2*nv and np.linalg.norm(v-q[np.arange(len(v))%nv],axis=1).max()<.006
   pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True));inside=[(i,contained(tree,x)) for i,x in enumerate(v)];inside=[(i,h) for i,h in inside if h is not None]
   if not pairs and not inside:break
   delta=np.zeros_like(q);counts=np.zeros(nv)
   for i,(n,depth) in inside:
    j=i%nv;delta[j]+=n*(depth+.005);counts[j]+=1
   for ti in set(b for a,b in pairs):
    t=tri[ti]
    for b in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):
     b=np.array(b);h=contained(tree,b@v[t])
     if h is None:continue
     n,depth=h
     for i,w in zip(t,b):
      if w:delta[i%nv]+=n*(depth+.005);counts[i%nv]+=1
   assert counts.max()>0,'Surface crossings without contained witnesses need separate inspection'
   active=counts>0;q[active]+=delta[active]/counts[active,None]
  movement=float(np.linalg.norm(q-initial,axis=1).max());assert movement<.025,'Refuse excessive tail correction'
  assert not pairs and not inside,'Tail native fit did not clear'
  rows.append({'object':name,'phase':k,'max_change_mm':movement*1000,'iterations':step,'native_crossings':0,'inside_vertices':0});out.append(q)
 result[name]=np.concatenate([np.array(out),np.array(out[:1])]);print('## native tail fit',name,max(r['max_change_mm'] for r in rows if r['object']==name),flush=True)
np.savez_compressed(D/'fitted_r13_positions.npz',**result)
(H/'tail_fit.json').write_text(json.dumps({'method':'correct only actual evaluated native Solidify containment/crossings; clear source phases unchanged','contact_extra_margin_m':.005,'max_allowed_change_m':.025,'rows':rows},indent=2)+'\n')
