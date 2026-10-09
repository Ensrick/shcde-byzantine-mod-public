"""Read-only diagnosis of the rejected free-front mantle and real clasp sockets."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];solid=next(m for m in old.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
v,t=gk.world_mesh(old);assert len(v)==2580
clasp={name:gk.world_mesh(bpy.data.objects[name])[0].mean(0) for name in ['Chest clasp disk','Chest clasp inset','Chest clasp boss']}
parents=list(range(len(v)))
def find(a):
 while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
 return a
for face in old.data.polygons:
 for a,b in zip(face.vertices,list(face.vertices)[1:]+[face.vertices[0]]):parents[find(a)]=find(b)
components={}
for i in range(len(v)):components.setdefault(find(i),[]).append(i)
raw=np.load(folder/'raw_cloth.npz')['positions'];q=raw[119];rows=[]
for name,center in clasp.items():
 ids=np.argsort(np.linalg.norm(v[:1491]-center,axis=1))[:30]
 rows.append(dict(clasp=name,center=center.tolist(),nearest=[dict(index=int(i),rest=v[i].tolist(),current=q[i].tolist(),distance=float(np.linalg.norm(v[i]-center))) for i in ids]))
out=dict(candidate_sha256=r['candidate_sha256'],connected_component_sizes=sorted([len(c) for c in components.values()],reverse=True),clasp_sockets=rows,
 raised_front_mantle=[dict(index=int(i),rest=v[i].tolist(),current=q[i].tolist(),displacement=float(np.linalg.norm(q[i]-v[i]))) for i in np.argsort(q[:1491,2])[-15:]],
 scope='Read-only garment/clasp support diagnosis; no scene save or change, no quality claim.')
(folder/'clasp_support_probe.json').write_text(json.dumps(out,indent=2));print('## Clasp probe saved; components',out['connected_component_sizes'],flush=True)
