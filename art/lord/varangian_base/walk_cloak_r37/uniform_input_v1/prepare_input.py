"""Refine the lower intervals of the original fitted surface only.

No native cloth, actor edit, refit, source save, or replay projection.
The original 42x37 knots, per-face UV seams and eight pins remain exact.
"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
SOURCE = Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
BASE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_dense18_v1')
BASE_SHA = '988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b'
R36_FIXED = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_bilinear_fixed_v1/input.npz')
AGGREGATE_MASS_KG = 2.6825
PINS = np.array([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int32)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def array_sha(value):
    value = np.ascontiguousarray(value)
    h = hashlib.sha256()
    h.update(str(value.dtype).encode()); h.update(str(value.shape).encode())
    h.update(value.tobytes())
    return h.hexdigest()

def fixed_triangles(faces):
    return np.stack([faces[:, [0,1,2]], faces[:, [0,2,3]]], axis=1).reshape(-1,3).astype(np.int32)

def area_metrics(positions, faces, rows, cols, upper_intervals):
    triangles = fixed_triangles(faces)
    triangle_area = .5*np.linalg.norm(np.cross(positions[triangles[:,1]]-positions[triangles[:,0]],
                                               positions[triangles[:,2]]-positions[triangles[:,0]]), axis=1)
    assert np.isfinite(triangle_area).all() and triangle_area.min() > 1e-12
    lump = np.zeros(len(positions), dtype=np.float64)
    np.add.at(lump, triangles.ravel(), np.repeat(triangle_area/3,3))
    row_ids, col_ids = np.divmod(np.arange(len(positions)),cols)
    interior = (col_ids>0)&(col_ids<cols-1)
    upper = interior&(row_ids>0)&(row_ids<upper_intervals)
    lower = interior&(row_ids>upper_intervals)&(row_ids<rows-1)
    assert upper.sum() > 0 and lower.sum() > 0 and lump.min()>0
    equal_vertex_mass = AGGREGATE_MASS_KG/len(positions)
    lower_mean = float(lump[lower].mean()); upper_mean = float(lump[upper].mean())
    lengths = np.linalg.norm(positions[faces]-positions[np.roll(faces,-1,axis=1)],axis=2)
    upper_faces = faces[:,0]//cols < upper_intervals
    return {'grid':[rows,cols], 'vertices':len(positions),'quads':len(faces),
            'fixed_triangles':len(triangles), 'area_m2':float(triangle_area.sum()),
            'aggregate_solver_mass_kg':AGGREGATE_MASS_KG,'equal_solver_vertex_mass_kg':equal_vertex_mass,
            'lumped_area_m2_quantiles':dict(zip(['minimum','p05','p50','p95','maximum'],
                                              np.quantile(lump,[0,.05,.5,.95,1]).tolist())),
            'interior_upper_vertices':int(upper.sum()),'interior_lower_vertices':int(lower.sum()),
            'interior_upper_mean_lumped_area_m2':upper_mean,
            'interior_lower_mean_lumped_area_m2':lower_mean,
            'interior_lower_to_upper_lumped_area_ratio':lower_mean/upper_mean,
            'interior_upper_mean_uniform_mass_density_kg_m2':float((equal_vertex_mass/lump[upper]).mean()),
            'interior_lower_mean_uniform_mass_density_kg_m2':float((equal_vertex_mass/lump[lower]).mean()),
            'max_upper_rest_edge_m':float(lengths[upper_faces].max()),
            'max_lower_rest_edge_m':float(lengths[~upper_faces].max()),
            'limits':'Lumped rest-triangle areas, not a calibrated cloth mass distribution; upper/lower ratio is a diagnostic. Boundary and join rows excluded from regional means.'}

def main():
    assert sha(SOURCE)==SOURCE_SHA and sha(BASE/'input.npz')==BASE_SHA
    inventory=json.loads((BASE/'inventory.json').read_text())
    assert inventory['source_sha256']==SOURCE_SHA and inventory['frame']==240 and len(inventory['surfaces'])==34
    with np.load(BASE/'input.npz',allow_pickle=False) as a:
        data={k:a[k].copy() for k in a.files}
    assert data['positions'].shape==(1554,3) and np.array_equal(data['pins'],PINS)
    old=data['positions'].reshape(42,37,3); olduv=data['uv'].reshape(41,36,4,2)
    # Integer numerator/3 avoids accidental interval changes at original knots.
    samples=[(r,0) for r in range(19)]+[(18+i//3,i%3) for i in range(1,70)]
    assert len(samples)==88 and samples[-1]==(41,0)
    positions=[]
    for r,third in samples:
        positions.extend(old[r] if third==0 else ((3-third)*old[r]+third*old[r+1])/3)
    positions=np.asarray(positions,dtype=data['positions'].dtype)
    faces=[]; uv=[]
    for nr in range(87):
        r,third=samples[nr]; r1,third1=samples[nr+1]
        # All three refined pieces stay in the same original per-face UV chart.
        a=third/3; b=(r1-r)+third1/3
        for c in range(36):
            faces.append((nr*37+c,nr*37+c+1,(nr+1)*37+c+1,(nr+1)*37+c))
            q=olduv[r,c]
            top0=q[0] if a==0 else (1-a)*q[0]+a*q[3]
            top1=q[1] if a==0 else (1-a)*q[1]+a*q[2]
            bottom1=q[2] if b==1 else (1-b)*q[1]+b*q[2]
            bottom0=q[3] if b==1 else (1-b)*q[0]+b*q[3]
            uv.extend([top0,top1,bottom1,bottom0])
    faces=np.asarray(faces,dtype=np.int32); triangles=fixed_triangles(faces)
    uv=np.asarray(uv,dtype=data['uv'].dtype)
    original_indices=np.array([(r if r<=18 else 18+3*(r-18))*37+c for r in range(42) for c in range(37)],dtype=np.int32)
    assert np.array_equal(positions[original_indices],data['positions'])
    assert np.array_equal(positions[PINS],data['positions'][PINS])
    newuv=uv.reshape(87,36,4,2)
    for r in range(41):
        nr=r if r<18 else 18+3*(r-18)
        nend=nr if r<18 else nr+2
        assert np.array_equal(newuv[nr,:,:2],olduv[r,:,:2]),('UV top corner moved',r)
        assert np.array_equal(newuv[nend,:,2:],olduv[r,:,2:]),('UV bottom corner moved',r)
    untouched={k:array_sha(v) for k,v in data.items() if k not in ['positions','faces','triangles','pins','uv']}
    base_metrics=area_metrics(data['positions'],data['faces'],42,37,18)
    r36_fit=json.loads((R36_FIXED.parent/'fit.json').read_text())
    assert sha(R36_FIXED)==r36_fit['input_sha256'] and r36_fit['source_sha256']==SOURCE_SHA
    with np.load(R36_FIXED,allow_pickle=False) as a:
        previous_metrics=area_metrics(a['positions'],a['faces'],60,73,36)
    metrics=area_metrics(positions,faces,88,37,18)
    data.update(positions=positions,faces=faces,triangles=triangles,pins=PINS.copy(),uv=uv)
    assert all(array_sha(data[k])==v for k,v in untouched.items())
    out=Path(sys.argv[-1]); out.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(out/'input.npz',**data)
    (out/'inventory.json').write_bytes((BASE/'inventory.json').read_bytes())
    fit={'status':'EXACT FITTED SURFACE LOWER REFINEMENT; STRICT BASE/SHELL GATE PENDING',
         'source':str(SOURCE),'source_sha256':SOURCE_SHA,'input_sha256':sha(out/'input.npz'),
         'inventory_sha256':sha(out/'inventory.json'),'base_input':str(BASE/'input.npz'),'base_input_sha256':BASE_SHA,
         'recipe_sha256':sha(__file__),'rows':88,'columns':37,'upper_intervals':18,'lower_intervals':69,
         'pins':PINS.tolist(),'original_rest_vertices_exact':1554,'original_anchor_positions_exact':8,
         'original_uv_corner_count_exact':41*36*4,'original_knot_indices':original_indices.tolist(),
         'row_samples':[r+t/3 for r,t in samples], 'column_samples':list(range(37)),
         'triangulation':'Fixed oriented corner0-to2; no adaptive diagonal selection',
         'surface_preservation':'Original upper18 intervals unchanged; each original lower23 interval split into3 on the same bilinear fitted surface. No mean-row flattening or refit.',
         'untouched_array_sha256':untouched,'metrics':metrics,
         'limits':'Rest input only. Fresh native solve, saved shell motion contact, temporal weight/loop and author review remain required.'}
    (out/'fit.json').write_text(json.dumps(fit,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (out/'area_metrics.json').write_text(json.dumps({'status':'MEASURED REST AREA DIAGNOSTIC','source_dense18':base_metrics,
       'failed_r36_upper_refinement':previous_metrics,'new_uniform_lower_refinement':metrics,
       'recipe_sha256':sha(__file__),'input_sha256':sha(out/'input.npz')},indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'grid':[88,37],'input_sha256':sha(out/'input.npz'),'metrics':metrics},indent=2))

if __name__=='__main__':
    main()
