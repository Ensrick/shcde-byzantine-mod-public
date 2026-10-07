from pathlib import Path
import json,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r52')
z=np.load(D/'attachment_inputs.npz');a=np.load(D/'tail_trim_candidate.npz')['positions'];audit=json.loads((H/'contact_audit.json').read_text());nodes=[i for c in audit['continuous_chains'] for i in c];index={n:i for i,n in enumerate(nodes)}
f=[(2*index[x],2*index[y],2*index[y]+1,2*index[x]+1) for c in audit['continuous_chains'] for x,y in zip(c,c[1:])]
# Preserve actual render winding from original R7 normal field.
q=z['loop_R7'][0];tris=z['r7_tris'];N=np.zeros(q.shape)
for t in tris:
 n=np.cross(q[t[1]]-q[t[0]],q[t[2]]-q[t[0]])
 for i in t:N[i]+=n
for j,face in enumerate(f):
 p=a[0,list(face)];n=np.cross(p[1]-p[0],p[2]-p[0])
 if np.dot(n,N[nodes[face[0]//2]])<0:f[j]=tuple(reversed(face))
bf=json.loads(Path('D:/CodexArt/shcde-mameluke-design/design_r51/capture_topology.json').read_text())['collider_faces']['Horse']
me=bpy.data.meshes.new('trim');me.from_pydata(a[30].tolist(),[],f);ob=bpy.data.objects.new('trim',me);bpy.context.scene.collection.objects.link(ob)
s=ob.modifiers.new('shell','SOLIDIFY');s.thickness=.003;s.offset=1.;s.use_even_offset=True
bt=BVHTree.FromPolygons(z['body'][30].tolist(),bf)
e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();em.calc_loop_triangles();v=np.array([list(x.co) for x in em.vertices]);t=[tuple(p.vertices) for p in em.loop_triangles]
pairs=bt.overlap(BVHTree.FromPolygons(v.tolist(),t,all_triangles=True));ids=sorted({i for _,j in pairs for i in t[j]})
report={'crossing_pairs':len(pairs),'vertices':[]}
for i in ids:
 loc,n,fi,dist=bt.find_nearest(Vector(v[i]));base=i%len(nodes)//2 if i<len(nodes)*2 else (i-len(nodes)*2)//2
 report['vertices'].append({'evaluated_index':i,'node':nodes[base] if base<len(nodes) else None,'position':v[i].tolist(),'signed_distance_mm':float((Vector(v[i])-loc).dot(n)*1000),'shell_displacement_mm':float(np.linalg.norm(v[i]-a[30,i%len(a[30])])*1000)})
(H/'phase30_diagnostic.json').write_text(json.dumps(report,indent=2));print('## DIAG',json.dumps(report))
np.savez_compressed(D/'trim_topology.npz',faces=np.array(f),nodes=nodes)
