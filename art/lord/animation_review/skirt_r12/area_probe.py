"""Diagnose evaluated donor triangles without changing the scene."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE
meta=json.loads((HERE/'manifest.json').read_text());obj=bpy.data.objects[meta['object']]
co,tris=gk.world_mesh(obj);source=np.load(ROOT/'source_surfaces.npz')['original_carry_skirt'];fit=np.load(ROOT/'fitted2/fit_delta.npz')
def areas(points):return np.linalg.norm(np.cross(points[tris[:,1]]-points[tris[:,0]],points[tris[:,2]]-points[tris[:,0]]),axis=1)/2
a=areas(source);b=areas(co);c=areas(fit['before']);ratio=b/np.maximum(a,1e-15)
bad=np.flatnonzero(ratio<.10)
records=[]
for i in bad:
 records.append({'triangle':int(i),'vertices':tris[i].tolist(),'material':obj.data.polygons[i].material_index,'source_area':float(a[i]),'bound_area':float(c[i]),'fitted_area':float(b[i]),'ratio':float(ratio[i]),'center':co[tris[i]].mean(0).tolist()})
report={'minimum_source_area':float(a.min()),'minimum_current_area':float(b.min()),'bad':records,'ratio_quantiles':np.quantile(ratio,[0,.001,.01,.5,.99,1]).tolist()}
(HERE/'area_diagnostic.json').write_text(json.dumps(report,indent=2));print('## Triangle diagnostic',json.dumps(report),flush=True)
