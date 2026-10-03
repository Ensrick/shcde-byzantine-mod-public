import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/front_split_r15'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());assert c.sha(R/rec['source'])==rec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));old=bpy.data.objects[c.FRONT];co=np.array([v.co[:] for v in old.data.vertices]);weights=[[(g.group,g.weight) for g in v.groups] for v in old.data.vertices];uv={l.name:[tuple(v.uv) for v in l.data] for l in old.data.uv_layers};faces=[list(p.vertices) for p in old.data.polygons];gap,_=c.gap(gk,c.HIND)
before={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!=c.FRONT and o.name not in rec['hidden_replaced']}
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));p=rec['protected'];front=bpy.data.objects[c.FRONT];changed=rec['split']['changed_original_vertices'];dups={int(k):v for k,v in rec['split']['duplicate_vertex_map'].items()};ng=rec['split']['source_vertex_group_count']
for n,h in p['meshes'].items():
 if n!=c.FRONT:assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,h in p['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,s in p['states'].items():
 state=c.state(bpy.data.objects[n])
 if n in rec['hidden_replaced']:state['hide_render']=s['hide_render'];state['hide_viewport']=s['hide_viewport']
 assert c.digest(state)==c.digest(s),n
protected_ids=sorted(set(range(len(co)))-set(changed));q=np.array([v.co[:] for v in front.data.vertices]);assert np.array_equal(q[protected_ids],co[protected_ids]);assert np.max(np.linalg.norm(q[:len(co)]-co,axis=1))<=.002501
for n,v in uv.items():assert v==[tuple(x.uv) for x in front.data.uv_layers[n].data],n
for i,ws in enumerate(weights):assert ws==[(g.group,g.weight) for g in front.data.vertices[i].groups if g.group<ng],i
for i,j in dups.items():assert weights[i]==[(g.group,g.weight) for g in front.data.vertices[j].groups if g.group<ng]
for a,b in zip(faces,front.data.polygons):assert a==[next((i for i,j in dups.items() if j==v),v) for v in b.vertices]
for i,j in dups.items():assert not any(i in p.vertices and j in p.vertices for p in front.data.polygons)
edge_counts={}
for poly in front.data.polygons:
 for a,b in zip(poly.vertices,list(poly.vertices)[1:]+list(poly.vertices)[:1]):key=tuple(sorted((a,b)));edge_counts[key]=edge_counts.get(key,0)+1
assert max(edge_counts.values())<=2
drift={n:float(np.linalg.norm(gk.world_mesh(bpy.data.objects[n])[0]-v,axis=1).max()) for n,v in before.items()};assert max(drift.values())==0
gap2,_=c.gap(gk,c.HIND);assert abs(gap-gap2)<.000001
tree=gk.world_bvh(front);rays=[]
for z in [.60,.75,.90,1.025]:
 hit=tree.ray_cast(Vector((0,-2,z)),Vector((0,1,0)),3)[0];assert hit is None or hit.y>-.7,(z,hit);rays.append({'z':z,'front_open':True})
contacts={n:{other:len(gk.world_bvh(bpy.data.objects[n]).overlap(gk.world_bvh(bpy.data.objects[other]))) for other in ['Kenchoo_Body_CC0_Gaits_PROOF',c.FRONT,'Cataphract_Varangian_Torso_R1']} for n in rec['new_objects']}
for n in rec['new_objects']:
 m=next(m for m in bpy.data.objects[n].modifiers if m.type=='SURFACE_DEFORM');assert m.is_bound and m.target.name==rec['binding_driver']
result={'scene_sha256':rec['sha256'],'protected_counts':{k:len(v) for k,v in p.items()},'exact_protected_front_controls':len(protected_ids),'duplicated_seam_controls':len(dups),'maximum_original_control_move_m':float(np.linalg.norm(q[:len(co)]-co,axis=1).max()),'original_uvs_original_weights_faces_except_boundary_substitution':'exact','raw_nonmanifold_edges':sum(x>2 for x in edge_counts.values()),'front_open_rays':rays,'maximum_unrelated_evaluated_drift_m':max(drift.values()),'saddle_gap_m':gap2,'new_trim_contacts':contacts,'coverage':'Saved rest, actual slit ray proof, original control/UV/weight preservation, trim saved binding. No heavy cloth or complete gait test.','author_review':'pending','installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(result,indent=2));print('## front slit checks',json.dumps(result),flush=True)
