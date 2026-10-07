from pathlib import Path
import json,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r52');z=np.load(D/'attachment_inputs.npz');a=np.load(D/'tail_trim_candidate.npz')['positions'];f=np.load(D/'trim_topology.npz')['faces']
bf=json.loads(Path('D:/CodexArt/shcde-mameluke-design/design_r51/capture_topology.json').read_text())['collider_faces']['Horse']
me=bpy.data.meshes.new('trim');me.from_pydata(a[0].tolist(),[],f.tolist());ob=bpy.data.objects.new('trim',me);bpy.context.scene.collection.objects.link(ob)
s=ob.modifiers.new('shell','SOLIDIFY');s.thickness=.003;s.offset=1.;s.use_even_offset=False
checks=[]
for ph in np.arange(0,32,.5):
 i=int(ph);u=ph-i;q=a[i]*(1-u)+a[i+1]*u;me.vertices.foreach_set('co',q.ravel());me.update();bpy.context.view_layer.update()
 body=z['body'][i]*(1-u)+z['body'][(i+1)%32]*u;bt=BVHTree.FromPolygons(body.tolist(),bf)
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();em.calc_loop_triangles();v=np.array([list(x.co) for x in em.vertices]);t=[tuple(p.vertices) for p in em.loop_triangles]
 pairs=bt.overlap(BVHTree.FromPolygons(v.tolist(),t,all_triangles=True));delta=np.linalg.norm(v[:len(q)]-q,axis=1);e.to_mesh_clear()
 checks.append({'phase':float(ph),'crossing_pairs':len(pairs),'shell_offset_max_mm':float(delta.max()*1000)})
(H/'cached_contact_audit.json').write_text(json.dumps(checks,indent=2));print('## CACHED',json.dumps([x for x in checks if x['crossing_pairs']]),'offset',max(x['shell_offset_max_mm'] for x in checks))
