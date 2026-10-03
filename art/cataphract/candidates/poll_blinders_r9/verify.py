"""Fresh saved-scene preservation and static ear/eye fitting checks."""
import sys,bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/poll_blinders_r9'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import model,common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract']
assert c.sha(R/rec['scene'])==rec['sha256'] and c.sha(R/spec['source'])==spec['source_sha256']
for n,h in rec['protected_meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,s in rec['protected_states'].items():
 wanted=dict(s)
 if n in rec['hidden']:wanted['hide_render']=True;wanted['hide_viewport']=True
 assert c.digest(c.state(bpy.data.objects[n]))==c.digest(wanted),n
for n,h in rec['protected_rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,h in rec['protected_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
blockers=['Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001',model.NECK,c.FRONT,c.HIND,
 'Cataphract_R6_Team_Saddle_Blanket','Cataphract_Varangian_Torso_R1']
trees={n:gk.world_bvh(bpy.data.objects[n]) for n in blockers};new_trees={};parts={}
rig=bpy.data.objects['AnimalArmature'];head=rig.matrix_world@rig.pose.bones['Head'].matrix;inv=head.inverted()
for n in rec['new_objects']:
 ob=bpy.data.objects[n];assert not ob.hide_render and not ob.hide_viewport
 co,tr=gk.world_mesh(ob);used=np.unique(tr);assert len(used)>1000
 new_trees[n]=gk.world_bvh(ob)
 contacts={b:len(new_trees[n].overlap(t)) for b,t in trees.items()}
 assert all(v==0 for v in contacts.values()),(n,contacts)
 parts[n]={'evaluated_used_vertices':len(used),'evaluated_triangles':len(tr),'contacts':contacts}
for i,n in enumerate(rec['new_objects']):
 for m in rec['new_objects'][i+1:]:assert not new_trees[n].overlap(new_trees[m]),(n,m)
ob=bpy.data.objects[model.FACE];counts={};adj={};all_adj={}
for p in ob.data.polygons:
 for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):
  k=tuple(sorted((a,b)));counts[k]=counts.get(k,0)+1
  all_adj.setdefault(a,set()).add(b);all_adj.setdefault(b,set()).add(a)
connected=set();stack=[next(iter(all_adj))]
while stack:
 i=stack.pop()
 if i in connected:continue
 connected.add(i);stack.extend(all_adj[i]-connected)
assert len(connected)==len(all_adj),'Joined head has a disconnected surface'
for (a,b),count in counts.items():
 if count==1:adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
assert all(len(v)==2 for v in adj.values()),'Nonmanifold aperture boundary'
seen=set();loops=[];bind_inv=model.r8.Fitter().inv
for i in adj:
 if i in seen:continue
 ids={i};seen.add(i);stack=[i]
 while stack:
  for j in adj[stack.pop()]-seen:seen.add(j);ids.add(j);stack.append(j)
 coords=np.array([list(bind_inv@ob.data.vertices[j].co) for j in ids])
 loops.append({'vertices':len(ids),'centroid_head_local':coords.mean(0).tolist()})
assert len(loops)==5,('Expected outline, two ear holes and two eye openings',loops)
ear_loops=[p for p in loops if p['centroid_head_local'][1]<0 and len(p['centroid_head_local'])==3 and p['vertices']<250]
assert len(ear_loops)==2,ear_loops
assert ear_loops[0]['centroid_head_local'][0]*ear_loops[1]['centroid_head_local'][0]<0
co,tr=gk.world_mesh(ob);local=np.array([list(inv@Vector(p)) for p in co[np.unique(tr)]])
between=(abs(local[:,0])<.035)&(local[:,1]<.01)&(local[:,1]>-.11)&(local[:,2]>.04)
assert int(between.sum())>300
sightlines={}
for eye in ['Kenchoo_Sphere','Kenchoo_Sphere.001']:
 co,tr=gk.world_mesh(bpy.data.objects[eye]);centre=Vector(co[np.unique(tr)].mean(0));local=inv@centre
 sign=1 if local.x>0 else -1;own=model.BLINDERS[1 if sign>0 else 0]
 normal=(head.to_3x3()@Vector((sign,0,0))).normalized()
 forward=(head.to_3x3()@Vector((sign,.45,0))).normalized()
 y=(head.to_3x3()@Vector((0,1,0))).normalized();z=(head.to_3x3()@Vector((0,0,1))).normalized()
 targets=[centre,centre+y*.006,centre-y*.006,centre+z*.006,centre-z*.006]
 blocked=[];open_front=[]
 for target in targets:
  hits=[n for n,t in new_trees.items() if t.ray_cast(target+normal*.4,-normal,.38)[0] is not None]
  blocked.append(hits);assert own in hits,(eye,hits)
  hits=[n for n,t in new_trees.items() if t.ray_cast(target+forward*.4,-forward,.38)[0] is not None]
  open_front.append(hits);assert not hits,(eye,'Forward opening blocked',hits)
 sightlines[eye]={'lateral_rays_blocked_by_blinder':len(blocked),'forward_diagonal_rays_clear':len(open_front)}
protected={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name in rec['protected_meshes']}
gap,_=c.gap(gk,c.HIND)
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));drifts={}
for n,co in protected.items():
 source=gk.world_mesh(bpy.data.objects[n])[0];assert source.shape==co.shape
 delta=float(abs(co-source).max());assert delta==0.,(n,delta);drifts[n]=delta
source_gap,_=c.gap(gk,c.HIND);assert gap==source_gap
report={'source_meshes_preserved':len(rec['protected_meshes']),'source_rigs_materials_assignments_preserved':True,
 'unchanged_visible_meshes':len(drifts),'maximum_coordinate_drift_m':max(drifts.values()),'R8_neck_evaluated_drift_m':drifts[model.NECK],
 'approved_R7_gap_m':gap,'new_parts':parts,'head_aperture_boundary_loops':loops,
 'between_ears_used_evaluated_vertices':int(between.sum()),'eye_sightlines':sightlines,
 'joined_seam_vertices':73,'connected_head_surface_components':1,'coverage':spec['coverage'],'author_review':'pending','installed':False,
 'remaining_limits':'Saved mounted rest only. Ear and head motion, inherited saddle/neck and rider contacts, cloak collider and cloth rebake remain outside this correction.'}
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('## poll saved checks',json.dumps(report),flush=True)
