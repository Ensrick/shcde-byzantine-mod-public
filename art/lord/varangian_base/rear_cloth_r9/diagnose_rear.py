"""Read-only exact H21 topology, rest strain and raw temporal diagnostics."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(sys.argv[-1]);assert not root.exists();root.mkdir(parents=True)
source=Path(bpy.data.filepath);previous=source.parent
obj=bpy.data.objects['Lord_R10_Native_Free_Cloak']
cl=next(m for m in obj.modifiers if m.type=='CLOTH');cl.show_viewport=False
rest=np.array([p.co[:] for p in obj.data.shape_keys.key_blocks[0].data])
obj.data.calc_loop_triangles();tri=np.array([t.vertices[:] for t in obj.data.loop_triangles]);polys=[tuple(p.vertices) for p in obj.data.polygons]
raw=np.load(previous/'raw_cloth.npz');positions=raw['positions'];pins=set(raw['pins'].tolist())
edges={};directions={}
for face in polys:
 for a,b in zip(face,face[1:]+face[:1]):
  key=tuple(sorted((a,b)));edges.setdefault(key,[]).append(face);directions[key]=directions.get(key,0)+(1 if a<b else -1)
e=np.array(list(edges));length=np.linalg.norm(rest[e[:,1]]-rest[e[:,0]],axis=1)
area=np.linalg.norm(np.cross(rest[tri[:,1]]-rest[tri[:,0]],rest[tri[:,2]]-rest[tri[:,0]]),axis=1)/2
tree=BVHTree.FromPolygons(rest.tolist(),tri.tolist(),all_triangles=True)
self_pairs=sorted({tuple(sorted((a,b))) for a,b in tree.overlap(tree) if a!=b and not(set(tri[a])&set(tri[b]))})
rear=np.flatnonzero((np.arange(len(rest))<459)&(rest[:,1]>.02))
sewn_rear=sorted(set(rear.tolist())&pins)
strain=[];temporal=[]
for frame in range(120,301):
 p=positions[frame-1];l=np.linalg.norm(p[e[:,1]]-p[e[:,0]],axis=1);valid=length>.005
 if frame%10==0:
  order=np.argsort(l[valid]/length[valid]);ids=np.flatnonzero(valid)
  strain.append(dict(frame=frame,median_stretch=float(np.median(l[valid]/length[valid])),largest_stretch=float((l[valid]/length[valid]).max()),top_edges=[dict(vertices=e[j].tolist(),rest_m=float(length[j]),actual_m=float(l[j]),ratio=float(l[j]/length[j])) for j in ids[order[-8:]]]))
 if frame>120:
  delta=np.linalg.norm(p-positions[frame-2],axis=1)
  temporal.append(dict(frame=frame,maximum_step_m=float(delta.max()),rear_median_step_m=float(np.median(delta[rear])),rear_maximum_step_m=float(delta[rear].max()),worst_vertex=int(np.argmax(delta)),rear_free_max_step_m=float(delta[[i for i in rear if i not in pins]].max())))
pin_transitions=[tuple(int(x) for x in pair) for pair in e if ((int(pair[0]) in pins)!=(int(pair[1]) in pins)) and (pair[0] in rear or pair[1] in rear)]
report=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((previous/'raw_cloth.npz').read_bytes()).hexdigest(),vertices=len(rest),polygons=len(polys),triangles=len(tri),nonmanifold_edges=[list(k) for k,v in edges.items() if len(v)>2],inconsistent_edge_orientation=[list(k) for k,v in edges.items() if len(v)==2 and directions[k]!=0],boundary_edges=sum(len(v)==1 for v in edges.values()),zero_area_triangles=np.flatnonzero(area<1e-10).tolist(),short_edges=e[length<.001].tolist(),self_nonadjacent_pairs=self_pairs,minimum_triangle_area_m2=float(area.min()),rear_vertices=rear.tolist(),rear_pins=sewn_rear,rear_pin_transition_edges=pin_transitions,rest=rest.tolist(),polygons_list=[list(p) for p in polys],pins=sorted(pins),strain=strain,temporal=temporal,cloth_mass_rna_min=float(cl.settings.bl_rna.properties['mass'].hard_min),mass_per_vertex=float(cl.settings.mass),solver_quality=cl.settings.quality,collision_quality=cl.collision_settings.collision_quality,scope='Actual H21 starting mesh and exact raw solver samples, read-only. No body/motion/model edits; not an author approval.')
(root/'diagnosis.json').write_text(json.dumps(report,indent=2))
print('## Rear topology', {k:report[k] for k in ['vertices','polygons','boundary_edges','nonmanifold_edges','inconsistent_edge_orientation','zero_area_triangles','self_nonadjacent_pairs','rear_pins','cloth_mass_rna_min']},flush=True)
print('## Largest cloth temporal steps', sorted(temporal,key=lambda q:q['maximum_step_m'],reverse=True)[:5],flush=True)
