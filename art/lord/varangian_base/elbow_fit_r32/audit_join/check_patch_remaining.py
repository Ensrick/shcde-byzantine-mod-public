"""Locate subset-edge vs full source contour misses; array-only source analysis."""
import ast,json,sys
from pathlib import Path
import numpy as np
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=False)
BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
m=json.loads((BASE/'baseline.json').read_text());d=np.load(BASE/'motion.npz')
ann=json.loads(Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/annular_source_full_v2/annular.json').read_text())
plan=json.loads(Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v1/patch_plan.json').read_text())
path=Path(__file__).with_name('probe_annular.py');tree=ast.parse(path.read_text())
fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['unit','raycast','ring']]
angles=np.arange(32)*2*np.pi/32;env={'np':np,'angles':angles}
exec(compile(ast.Module(body=fn,type_ignores=[]),str(path),'exec'),env)
unit,raycast,ring=[env[k] for k in ['unit','raycast','ring']]
source=m['objects']['Lord_R26_Original_Quaternius_Arms'];T=np.array(source['triangles']);raw=np.array(source['state']['co'])
tri_ids=np.flatnonzero(raw[T].mean(1)[:,0]<0);tri=T[tri_ids];rows=[]
for f in [240,280,284,340,360]:
    fi=int(round((f-240)*2));S,E,W=d['chain_landmarks'][fi,1];upper=unit(E-S);lower=unit(W-E);hinge=unit(np.cross(upper,lower))
    warning=next(r for r in ann['records'] if r['phase']==f and r['side']=='r');oo=[];dd=[];queries=[]
    for row in warning['rings']:
        offset=row['offset_m'];t=upper if offset<0 else lower if offset>0 else unit(upper+lower)
        o,v=ring(E+offset*t,t,hinge)
        for deg in row['missing_angles_deg']:
            ai=int(round(deg/11.25))%32;oo.append(o[ai]);dd.append(v[ai]);queries.append((offset,deg))
    V=d['world_'+str(source['index'])][fi];a,b=raycast(np.array(oo),np.array(dd),V,tri);back,bt=raycast(np.array(oo),-np.array(dd),V,tri)
    rows.append({'phase':f,'side':'r','results':[{'offset_m':off,'angle_deg':deg,
        'full_same_side_source_forward_radius_m':float(a[k]) if np.isfinite(a[k]) else None,
        'full_same_side_source_backward_radius_m':float(back[k]) if np.isfinite(back[k]) else None,
        'source_triangle_id':int(tri_ids[b[k]]) if np.isfinite(a[k]) else None,
        'source_vertex_ids':tri[b[k]].tolist() if np.isfinite(a[k]) else []} for k,(off,deg) in enumerate(queries)]})
(OUT/'remaining_source_rays.json').write_text(json.dumps({'status':'SOURCE CONTOUR DIAGNOSTIC; NOT VISIBLE-HOLE CLAIM','records':rows,
    'limits':'Same-side source only, both ray directions, radius .1mm..20cm; backward-only can indicate centerline origin outside garment contour. Do not enlarge patch solely to zero every ray.'},indent=2))
print(json.dumps(rows[0]),flush=True)
