"""Source-evaluated subset path for frozen exact-source elbow patches.

This is not new native geometry: use the captured original source-arm path and
frozen subset IDs to test the proposed additions without writing a model.
"""
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np

BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
PLAN=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((BASE/'baseline.json').read_text());receipt=json.loads((BASE/'receipt.json').read_text())
for p in ['baseline.json','motion.npz']:assert sha(BASE/p)==receipt['files'][p]
d=np.load(BASE/'motion.npz');plan=json.loads(PLAN.read_text());assert plan['source_sha256']==m['source_sha256']
coverage=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_join/annular_source_full_v2/annular.json')
assert sha(coverage)=='619c31b76e7f6ca7c61f80dd8b13492ffe48da71c31bba7f502c3f0761b37901'
warnings=json.loads(coverage.read_text())['records'];probe=Path(__file__).with_name('probe_annular.py')
tree=ast.parse(probe.read_text());fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['unit','raycast','ring']]
angles=np.arange(32)*2*np.pi/32;env={'np':np,'angles':angles}
exec(compile(ast.Module(body=fn,type_ignores=[]),str(probe),'exec'),env)
unit,raycast,ring=[env[k] for k in ['unit','raycast','ring']]
source=m['objects']['Lord_R26_Original_Quaternius_Arms'];W=d['world_'+str(source['index'])]
checks={};records=[]
for side in ['l','r']:
    name=f'Lord_R32_Elbow_Underlay_{side}';p=plan['patches'][name]
    ids=np.array(p['source_vertex_ids']);faceids=p['source_face_ids'];faces=p['expected_faces']
    assert len(ids)>0 and len(faceids)>0 and len(ids)==len(set(ids))
    assert p['expected_co']==[source['state']['co'][i] for i in ids]
    assert p['expected_weights']==[source['state']['weights'][i] for i in ids]
    assert p['expected_groups']==source['state']['groups']
    assert [[int(ids[i]) for i in f] for f in faces]==[source['state']['faces'][i] for i in faceids]
    assert p['expected_modifiers'][0]['preserve_volume'] is True
    assert p['expected_modifiers'][0]['rig']==m['arm_rig']
    tri=[];parentface=[]
    for fi,f in enumerate(faces):
        for i in range(1,len(f)-1):tri.append([f[0],f[i],f[i+1]]);parentface.append(fi)
    tri=np.array(tri);checks[side]={'vertices':len(ids),'faces':len(faces),'triangles':len(tri),
        'source_co_named_skin_and_face_mapping_exact':True,'source_DQS_rig_named_exact':True}
    for fi,f in enumerate(d['frames']):
        warning=next(r for r in warnings if r['phase']==f and r['side']==side)
        S,E,T=d['chain_landmarks'][fi,['l','r'].index(side)];upper=unit(E-S);lower=unit(T-E);hinge=unit(np.cross(upper,lower))
        oo=[];dd=[];which=[]
        for row in warning['rings']:
            offset=row['offset_m'];t=upper if offset<0 else lower if offset>0 else unit(upper+lower)
            o,v=ring(E+offset*t,t,hinge)
            for deg in row['missing_angles_deg']:
                ai=int(round(deg/11.25))%32;oo.append(o[ai]);dd.append(v[ai]);which.append((offset,deg))
        assert len(oo)>0
        r,ti=raycast(np.array(oo),np.array(dd),W[fi,ids],tri)
        record={'phase':float(f),'side':side,'source_missing_rays':len(oo),
            'subset_path_filled_rays':int(np.isfinite(r).sum()),'remaining_missing_rays':int((~np.isfinite(r)).sum())}
        if f in [240,280,284,340,360]:
            ev=[]
            for k,(offset,deg) in enumerate(which):
                hit=np.isfinite(r[k]);fidx=parentface[int(ti[k])] if hit else None
                ev.append({'offset_m':offset,'angle_deg':deg,'radius_m':float(r[k]) if hit else None,
                    'source_face_id':int(faceids[fidx]) if hit else None,
                    'source_vertex_ids':ids[tri[ti[k]]].tolist() if hit else []})
            record['source_hit_faces']=ev
        records.append(record)
summary={s:{'total_source_misses':sum(r['source_missing_rays'] for r in records if r['side']==s),
    'total_filled':sum(r['subset_path_filled_rays'] for r in records if r['side']==s),
    'total_remaining':sum(r['remaining_missing_rays'] for r in records if r['side']==s)} for s in ['l','r']}
report={'status':'FROZEN SOURCE-SUBSET PATH DIAGNOSTIC; NEW NATIVE PATCH NOT YET VALIDATED',
    'source_sha256':m['source_sha256'],'plan_sha256':sha(PLAN),'source_motion_sha256':sha(BASE/'motion.npz'),
    'source_annular_sha256':sha(coverage),'native_source_phases':len(d['frames']),
    'subset_checks':checks,'summary':summary,'records':records,
    'limits':'Actual original-arm evaluation restricted to exact proposed source face/vertex subsets. New native binding/evaluated equality and unchanged existing surfaces must be validated separately. Tested missing sectors only, not universal closed volume, visual seam, hidden lap, collision clearance or other-action acceptance.'}
(OUT/'expected_source_union.json').write_text(json.dumps(report,indent=2));print(json.dumps({'subset':checks,'summary':summary}),flush=True)
