from pathlib import Path
import bpy,numpy as np,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r53'
meta=json.loads((W/'capture_topology.json').read_text());old=np.load(W/'native_physics_loop_r51j.npz');new=np.load(D/'native_physics_loop_r53.npz');body=np.load(W/'capture.npz')['collider_Horse'];name='Cataphract_R7_Hind_Quarter_Armor'
with bpy.data.libraries.load(str(W/'Native_Physics_Baked_R51_r51j.blend'),link=False) as (src,dst):
 dst.objects=['R50_Physics_'+name]
faces=[list(p.vertices) for p in dst.objects[0].data.polygons]
bf=meta['collider_faces']['Horse'];scene=bpy.context.scene
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
def mesh(name,q,f,color):
 me=bpy.data.meshes.new(name);me.from_pydata(q.tolist(),[],f);ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);me.materials.append(mat)
 for p in me.polygons:p.use_smooth=True
 return ob
horse=mesh('horse',body[0],bf,(.25,.25,.25));armor=mesh('rear',new[name][0],faces,(.38,.08,.04))
su=armor.modifiers.new('source simple','SUBSURF');su.subdivision_type='SIMPLE';su.levels=1
so=armor.modifiers.new('source shell','SOLIDIFY');so.thickness=.004;so.offset=1.;so.use_even_offset=False

rig=np.load(W/'rigid_partition_r51j.npz')['rigid_R7'];checks=[]
for ph in (0,4,8,12,16,24):
 b=body[ph];bt=BVHTree.FromPolygons(b.tolist(),bf)
 for label,cache in [('before',old),('after',new)]:
  q=cache[name][ph];armor.data.vertices.foreach_set('co',q.ravel());armor.data.update();bpy.context.view_layer.update();e=armor.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=np.array([list(x.co) for x in me.vertices]);t=np.array([tuple(p.vertices) for p in me.loop_triangles]);pairs=bt.overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True));pts=np.array([v[t[j]].mean(0) for _,j in pairs]);e.to_mesh_clear()
  close=np.array([int(np.linalg.norm(q-x,axis=1).argmin()) for x in pts],dtype=int);rigpairs=int(rig[close].sum())
  checks.append({'phase':ph,'label':label,'pairs':len(pairs),'nearest_rigid_pairs':rigpairs,'centroid_z_range':[] if not len(pts) else [float(pts[:,2].min()),float(pts[:,2].max())],'nearest_r7_vertices':sorted(set(int(x) for x in close))})
(H/'before_after_cached_contacts.json').write_text(json.dumps(checks,indent=2));print('## compare',json.dumps(checks))
