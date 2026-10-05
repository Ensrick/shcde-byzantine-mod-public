"""Locate complaint crossings rather than relying on aggregate counts."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE
meta=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
obj=bpy.data.objects[meta['object']];co,tris=gk.world_mesh(obj);pairs=gk.world_bvh(obj).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs']))
ids=sorted(set(a for a,b in pairs));centers=co[tris[ids]].mean(1);vertices=np.unique(tris[ids]);header=set(meta['waist_vertices'])
report={'pairs':len(pairs),'skirt_triangles':len(ids),'centroid_bounds':[centers.min(0).tolist(),centers.max(0).tolist()],
 'vertices':len(vertices),'header_vertices':sum(int(i) in header for i in vertices),'z_bins':{str(z):int(((centers[:,2]>=z)&(centers[:,2]<z+.05)).sum()) for z in [.60,.65,.70,.75,.80,.85,.90,.95,1,1.05]},
 'selected':[(int(i),co[i].tolist(),meta['weights'][i]['pelvis']) for i in vertices[:30]]}
(HERE/'contact_locations.json').write_text(json.dumps(report,indent=2));print('## Contact locations',json.dumps(report),flush=True)
