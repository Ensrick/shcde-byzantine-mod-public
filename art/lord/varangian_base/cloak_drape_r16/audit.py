"""Read-only saved R16 garment audit, static review pose only."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path('C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1');report=json.loads((out/'report.json').read_text());source=report['source'];candidate=str(out/'Lord_Cloak_Drape_R16.blend')
bpy.ops.wm.open_mainfile(filepath=source);bpy.context.scene.frame_set(660)
old,_=gk.world_mesh(bpy.data.objects['Lord_R11_Continuous_Cloak']);clasps={n:hashlib.sha256(gk.world_mesh(bpy.data.objects[n])[0].tobytes()).hexdigest() for n in ['Chest clasp disk','Chest clasp inset','Chest clasp boss']}
bpy.ops.wm.open_mainfile(filepath=candidate);bpy.context.scene.frame_set(660)
for n,h in report['protected_actor_world_surface_hashes'].items():assert hashlib.sha256(gk.world_mesh(bpy.data.objects[n])[0].tobytes()).hexdigest()==h,('Actor changed',n)
for n,h in clasps.items():assert hashlib.sha256(gk.world_mesh(bpy.data.objects[n])[0].tobytes()).hexdigest()==h,('Clasp changed',n)
cape=bpy.data.objects['Lord_R16_Close_Back_Cloak'];solid=next(m for m in cape.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;solid.show_render=False;bpy.context.view_layer.update();raw,tris=gk.world_mesh(cape)
retained=np.load(out/'native_static_drape.npz')['positions'];err=float(np.max(np.linalg.norm(raw-retained[-1],axis=1)));assert err<.000005,('Saved garment replay mismatch',err)
self_tree=BVHTree.FromPolygons(raw,tris,all_triangles=True);pairs=[(int(a),int(b)) for a,b in self_tree.overlap(self_tree) if a<b and not set(tris[a])&set(tris[b])]
solid.show_viewport=True;solid.show_render=True;bpy.context.view_layer.update();visible,faces=gk.world_mesh(cape);tree=BVHTree.FromPolygons(visible,faces,all_triangles=True);contacts={}
for n in report['protected_actor_world_surface_hashes']:
 v,t=gk.world_mesh(bpy.data.objects[n]);count=len(tree.overlap(BVHTree.FromPolygons(v,t,all_triangles=True)))
 if count:contacts[n]=count
edge_counts={}
for p in cape.data.polygons:
 for e in p.edge_keys:
  e=tuple(sorted(e));edge_counts[e]=edge_counts.get(e,0)+1
assert all(c<=2 for c in edge_counts.values()),'Nonmanifold garment'
assert np.isfinite(raw).all() and np.isfinite(visible).all()
res=dict(status='PROPOSED',source_sha256=report['source_sha256'],candidate_sha256=hashlib.sha256(Path(candidate).read_bytes()).hexdigest(),protected_actor_parts=len(report['protected_actor_world_surface_hashes']),clasp_parts_preserved=3,maximum_saved_native_replay_error_m=err,nonadjacent_raw_self_pairs=len(pairs),raw_self_pairs=pairs,actual_two_mm_shell_body_pairs=contacts,old_back_extent_m=float(old[:,1].max()),new_back_extent_m=float(visible[:,1].max()),boundary_edges=sum(c==1 for c in edge_counts.values()),cloth_vertices=len(cape.data.vertices),cloth_faces=len(cape.data.polygons),limitations=['One static pose and gravity settle only.','Remaining surface pairs explicitly recorded; not an all-action collision pass.','New moving-action cloth bakes required; body animations are not changed.','No sprites or installation; author shape review pending.'])
(out/'saved_audit.json').write_text(json.dumps(res,indent=2));print('## R16 saved audit',json.dumps(res),flush=True)
