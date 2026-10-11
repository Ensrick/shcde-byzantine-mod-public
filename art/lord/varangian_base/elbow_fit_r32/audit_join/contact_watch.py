"""Bounded triangle-crossing watch for elbow patches against actual neighbors.

No Blender, no model writes. Intentional sleeve/cuff laps are reported, not
rejected. Bounds only select candidate pairs; contacts use real edge/face math.
Coplanar/containment cases remain outside this surface-crossing diagnostic.
"""
import hashlib,json,sys
from pathlib import Path
import numpy as np

BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
assert len(sys.argv)==3,'Source-path watch only. Use probe_native_fitted_patch.py with a verified saved capture for actual native geometry.'
PLAN=Path(sys.argv[1]);OUT=Path(sys.argv[2])
OUT.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((BASE/'baseline.json').read_text());source=np.load(BASE/'motion.npz')
plan=json.loads(PLAN.read_text());assert plan['source_sha256']==m['source_sha256']
receipt=json.loads((BASE/'receipt.json').read_text())
assert sha(BASE/'baseline.json')==receipt['files']['baseline.json']
assert sha(BASE/'motion.npz')==receipt['files']['motion.npz']

def crossings(A,B):
    amin=A.min(1);amax=A.max(1);bmin=B.min(1);bmax=B.max(1)
    broad=(amin[:,None,:]<=bmax[None,:,:]+1e-8).all(2)&(bmin[None,:,:]<=amax[:,None,:]+1e-8).all(2)
    ai,bi=np.nonzero(broad)
    if not len(ai):return set(),0
    P=A[ai];Q=B[bi];hit=np.zeros(len(ai),bool);coplanar=np.zeros(len(ai),bool)
    for T,U in [(P,Q),(Q,P)]:
        e1=U[:,1]-U[:,0];e2=U[:,2]-U[:,0]
        for j,k in [(0,1),(1,2),(2,0)]:
            direction=T[:,k]-T[:,j];pv=np.cross(direction,e2);det=np.einsum('ij,ij->i',e1,pv)
            inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-12)
            tv=T[:,j]-U[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;qv=np.cross(tv,e1)
            v=np.einsum('ij,ij->i',direction,qv)*inv;t=np.einsum('ij,ij->i',e2,qv)*inv
            hit|=(np.abs(det)>1e-12)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>=-1e-7)&(t<=1+1e-7)
    return set(zip(ai[hit].tolist(),bi[hit].tolist())),len(ai)

rows=[];summaries={};path_checks={}
waist=m['waist_objects']
for side in ['l','r']:
    name=f'Lord_R32_Elbow_Underlay_{side}';p=plan['patches'][name];ids=np.array(p['source_vertex_ids'])
    srcobj=m['objects'][p['source_object']];expected=source['world_'+str(srcobj['index'])][:,ids]
    assert len(ids)>0 and len(p['source_face_ids'])>0,'Anatomical selections cannot be empty'
    actual=expected
    assert actual.shape==expected.shape and np.isfinite(actual).all()
    path_checks[side]={'source_subset_path_max_delta_m':float(np.linalg.norm(actual-expected,axis=2).max())}
    # Source subsets are native triangles. A non-triangle plan must carry actual
    # native tessellation rather than use an invented fan.
    tri=np.array(p['expected_faces']);assert tri.shape[1]==3
    neighbors=[f'Lord_R30_Scale_upper_{side}',f'Lord_R30_Scale_lower_{side}',f'Lord_R26_Rigid_Bracer_{side}']+waist
    for fi,f in enumerate(source['frames']):
        A=actual[fi,tri]
        contacts={}
        for target in neighbors:
            o=m['objects'][target];q=source['world_'+str(o['index'])][fi];B=q[np.array(o['triangles'])]
            pair,broad=crossings(A,B)
            contacts[target]={'crossing_triangle_pairs':len(pair),'patch_faces':len({i for i,j in pair}),
                'target_faces':len({j for i,j in pair}),'broadphase_pairs':broad}
            key=side+' / '+target
            summary=summaries.setdefault(key,{'max_crossing_triangle_pairs':-1,'phase':None,'phases_with_crossing':0})
            if len(pair)>summary['max_crossing_triangle_pairs']:summary.update(max_crossing_triangle_pairs=len(pair),phase=float(f))
            summary['phases_with_crossing']+=bool(pair)
            if f in [240,280,284,340,360] and pair:
                contacts[target]['first_pairs']=[{'patch_source_face_id':p['source_face_ids'][i],
                    'patch_source_vertex_ids':ids[tri[i]].tolist(),'target_native_triangle_id':j,
                    'target_native_vertex_ids':o['triangles'][j]} for i,j in sorted(pair)[:5]]
        rows.append({'phase':float(f),'side':side,'contacts':contacts})
report={'status':'PROPOSED SOURCE-SUBSET PATH SURFACE WATCH',
    'source_sha256':m['source_sha256'],'plan_sha256':sha(PLAN),'native_patch_arrays_sha256':None,
    'source_arrays_sha256':sha(BASE/'motion.npz'),'phases':len(source['frames']),
    'source_subset_path':path_checks,'summary':summaries,'records':rows,
    'limits':'Exact actual source neighbors, scope only elbow patch surfaces. Segment/triangle crossings in both directions after broadphase; coplanar contacts and closed-volume containment not certified. Garment laps intentionally overlap. Root must independently prove all existing native surfaces unchanged. No zero-contact acceptance rule.'}
(OUT/'contacts.json').write_text(json.dumps(report,indent=2));print(json.dumps({'path':path_checks,'summary':summaries}),flush=True)
