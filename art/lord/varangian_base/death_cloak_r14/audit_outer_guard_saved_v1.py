"""Reconstruct from archived double surface and verify the saved sole envelope."""
import bpy,json,sys,numpy as np,hashlib
from pathlib import Path
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from outer_guard_envelope import keep_outer_guard,winding_samples
folder=Path(bpy.data.filepath).parent
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
guard=bpy.data.objects['R14 thin helmet guard'];source=bpy.data.objects['Lord_Helmet_Cylinder.001']
archives=[m for m in bpy.data.meshes if m.use_fake_user and len(m.vertices)==1620 and len(m.polygons)==3232]
assert len(archives)==1,[(m.name,len(m.vertices),len(m.polygons)) for m in archives]
probe=guard.copy();probe.data=archives[0].copy();probe.name='R14 read-only archived envelope proof';bpy.context.scene.collection.objects.link(probe)
for mod in list(probe.modifiers):probe.modifiers.remove(mod)
geometry=keep_outer_guard(probe,source,gk)
actual=np.array([tuple(v.co) for v in guard.data.vertices],dtype=np.float32)
expected=np.array([tuple(v.co) for v in probe.data.vertices],dtype=np.float32)
assert np.array_equal(actual,expected)
faces=[list(p.vertices) for p in guard.data.polygons];assert faces==[list(p.vertices) for p in probe.data.polygons]
neighbors=[set() for _ in actual]
for face in faces:
 for a in face:neighbors[a].update(face)
connected={0};todo=[0]
while todo:
 for j in neighbors[todo.pop()]:
  if j not in connected:connected.add(j);todo.append(j)
assert len(connected)==810
rows=[]
for frame in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 v,t=gk.world_mesh(guard)
 sv,st=gk.world_mesh(source);samples=np.concatenate([sv,sv[st].mean(1)])
 assert np.all(winding_samples(samples,v,t)>.5)
 rows.append(dict(frame=frame,covered_samples=len(samples)))
# The actual source/guard share an exactly matching rigid Head parent transform
# (separate9-pose matrix receipt); all local geometry/coverage is invariant.
record=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
 pass_geometry=True,exact_archived_outer_component=True,one_connected_component=True,
 local_positions_sha256=hashlib.sha256(actual.tobytes()).hexdigest(),
 faces_sha256=hashlib.sha256(json.dumps(faces).encode()).hexdigest(),geometry=geometry,
 coverage_rows=rows,scope='Actual saved private810-vertex envelope exactly reconstructed from retained1620-vertex archive; one connected component. Local geometry rigidly follows source Head, using separate9-pose transform gate. Finite source-vertex/centroid coverage; no cloth/action acceptance.')
(folder/'outer_guard_saved_audit.json').write_text(json.dumps(record,indent=2))
print('## Saved outer envelope exact; one connected component',flush=True)
