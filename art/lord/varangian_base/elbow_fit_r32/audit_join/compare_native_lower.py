"""Read-only actual native sleeve profile comparison; no Blender dependency."""
import ast, hashlib, json, sys
from pathlib import Path
import numpy as np

BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
FIT=Path(sys.argv[1]); OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=False)
SOURCE='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((BASE/'baseline.json').read_text());rec=json.loads((BASE/'receipt.json').read_text())
assert meta['source_sha256']==SOURCE
assert sha(BASE/'baseline.json')==rec['files']['baseline.json']
assert sha(BASE/'motion.npz')==rec['files']['motion.npz']
src=np.load(BASE/'motion.npz');cand=np.load(FIT/'native_lower_world.npz')
fit=json.loads((FIT/'fit.json').read_text());planpath=FIT.parent/'plan_v2/plan.json'
plan=json.loads(planpath.read_text());assert plan['source_sha256']==SOURCE
assert sha(planpath)==fit['plan_sha256']
assert sha(FIT/'native_lower_world.npz')==fit['native_capture_sha256']
assert sha(Path(fit['candidate']))==fit['candidate_sha256']
assert np.array_equal(src['frames'],cand['frames'])
assert np.array_equal(src['chain_bone_heads'],cand['chain_bone_heads'])
assert np.array_equal(src['chain_bone_tails'],cand['chain_bone_tails'])
angles=np.arange(32)*2*np.pi/32;offsets=np.array([-.06,-.04,-.02,0,.02,.04,.06])
probe=Path(__file__).with_name('probe_annular.py');tree=ast.parse(probe.read_text())
fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['unit','raycast','ring']]
env={'np':np,'angles':angles};exec(compile(ast.Module(body=fn,type_ignores=[]),str(probe),'exec'),env)
unit,raycast,ring=[env[k] for k in ['unit','raycast','ring']]
objects=meta['objects']
def world(name,fi,variant):
    return cand[name][fi] if variant=='candidate' and name in cand.files else src['world_'+str(objects[name]['index'])][fi]
def ids(name,indices):
    attr=objects[name]['source_id_attributes'].get('R30_original_source_vertex')
    return [int(attr[i]-1) for i in indices] if attr else [int(i) for i in indices]
rows=[];complement={};summaries={}
for side in ['l','r']:
    lower=f'Lord_R30_Scale_lower_{side}';allowed=set(plan['objects'][lower]['vertex_ids'])
    other=[i for i in range(len(objects[lower]['state']['co'])) if i not in allowed]
    delta=np.linalg.norm(cand[lower]-src['world_'+str(objects[lower]['index'])],axis=2)
    complement[side]={'allowed_count':len(allowed),'held_count':len(other),
        'held_max_world_delta_m':float(delta[:,other].max()),'all_max_world_delta_m':float(delta.max())}
    assert complement[side]['held_max_world_delta_m']==0
    for fi,f in enumerate(src['frames']):
        S,E,W=src['chain_landmarks'][fi,['l','r'].index(side)];upper=unit(E-S);fore=unit(W-E);hinge=unit(np.cross(upper,fore))
        oo=[];dd=[]
        for d in offsets:
            tangent=upper if d<0 else fore if d>0 else unit(upper+fore)
            o,v=ring(E+d*tangent,tangent,hinge);oo.append(o);dd.append(v)
        origins=np.vstack(oo);directions=np.vstack(dd)
        by={}
        for variant in ['source','candidate']:
            names=[f'Lord_R30_Scale_upper_{side}',lower,f'Lord_R26_Rigid_Bracer_{side}'];distance=[];tri_idx=[]
            for name in names:
                d,t=raycast(origins,directions,world(name,fi,variant),np.array(objects[name]['triangles']))
                distance.append(d);tri_idx.append(t)
            distance=np.array(distance);owner=np.argmin(distance,axis=0);nearest=distance[owner,np.arange(len(origins))]
            by[variant]={'nearest':nearest,'owner':owner,'tri':tri_idx,'names':names}
        a=by['source']['nearest'];b=by['candidate']['nearest'];gooda=np.isfinite(a);goodb=np.isfinite(b)
        row={'phase':float(f),'side':side,
            'source_hits':gooda.reshape(7,32).sum(axis=1).tolist(),'candidate_hits':goodb.reshape(7,32).sum(axis=1).tolist(),
            'gained_rays':np.flatnonzero(~gooda&goodb).tolist(),'lost_rays':np.flatnonzero(gooda&~goodb).tolist()}
        if f in [240,280,284,340,360]:
            detail=[]
            for ri in np.flatnonzero((~gooda&goodb)|(gooda&~goodb)):
                e={'offset_m':float(offsets[ri//32]),'angle_deg':float(angles[ri%32]*180/np.pi),
                   'world_direction':directions[ri].tolist()}
                for var in ['source','candidate']:
                    q=by[var];name=q['names'][q['owner'][ri]];ti=q['tri'][q['owner'][ri]][ri]
                    ii=objects[name]['triangles'][ti] if np.isfinite(q['nearest'][ri]) else []
                    e[var]={'radius_m':float(q['nearest'][ri]) if ii else None,'surface':name if ii else None,
                        'triangle':int(ti) if ii else None,'local_vertex_ids':ii,'persistent_or_mesh_vertex_ids':ids(name,ii)}
                detail.append(e)
            row['changed_source_face_evidence']=detail
        rows.append(row)
    sr=[r for r in rows if r['side']==side]
    summaries[side]={'source_patterns':sorted({tuple(r['source_hits']) for r in sr}),
        'candidate_patterns':sorted({tuple(r['candidate_hits']) for r in sr}),
        'total_gained_rays':sum(len(r['gained_rays']) for r in sr),'total_lost_rays':sum(len(r['lost_rays']) for r in sr)}
report={'status':'ACTUAL NATIVE SOURCE/CANDIDATE COVERAGE DIAGNOSTIC; NOT MODEL ACCEPTANCE',
    'source_sha256':SOURCE,'candidate_receipt':fit,'baseline_json_sha256':sha(BASE/'baseline.json'),
    'source_motion_sha256':sha(BASE/'motion.npz'),'candidate_motion_sha256':sha(FIT/'native_lower_world.npz'),
    'plan_sha256':sha(planpath),'native_phases':len(src['frames']),'chain_heads_tails_exact':True,
    'allowed_coordinate_complement':complement,'summary':summaries,'records':rows,
    'limits':'Actual saved lower-shell arrays with source-held upper shells/bracers. Root full audit must confirm held native surfaces. Positive rays may hit distant folds, not closed anatomical coverage; losses must be viewed. No other-action or pixel-level clearance claim.'}
(OUT/'coverage.json').write_text(json.dumps(report,indent=2));print(json.dumps({'summary':summaries,'complement':complement}),flush=True)
