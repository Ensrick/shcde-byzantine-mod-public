"""Validate the read-only source parameterization and reject selection errors."""
import copy, hashlib, json
from pathlib import Path
import numpy as np

OWN=Path(__file__).resolve().parent
EXT=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/reference_review')
REF=EXT/'inspection_v1/reference.json'
MAP=EXT/'mapping_v3/mount_map.json'
data=json.loads(REF.read_text());report=json.loads(MAP.read_text())
s=data['sources']['r30']['objects']['Lord_R12_Articulated_Lamellar_Skirt']
comps=s['components'];by_id={i:ci for ci,c in enumerate(comps) for i in c['ids']}
uv_by_id={};original_uv_by_id={};off=0
original_s=data['sources']['original_donor']['objects']['Side_skirt1_low']
for p in s['faces_indices']:
    for i in p:
        if by_id[i] in [8,33]:
            uv_by_id[i]=s['uv_layers'][0]['data'][off]
            original_uv_by_id[i]=original_s['uv_layers'][0]['data'][off]
        off+=1

def require(c,msg):
    if not c: raise AssertionError(msg)

def validate(r):
    require(r['source_sha256']==data['sources']['r30']['sha256'],'source hash mismatch')
    require([x['id'] for x in r['rows']]==list(range(2182)),'source ID coverage')
    for row in r['rows']:
        i=row['id'];ci=by_id[i];q=np.array(row['raw_position'])
        require(row['component']==ci,'component identity')
        require(q.tolist()==s['raw'][i],'source raw point identity')
        positive=np.array(s['raw'])[comps[ci]['ids'],0].mean()>0
        require(row['plate_component']==(8 if positive else 33),'cross-side projection')
        require(all(by_id[j]==row['plate_component'] for j in row['source_triangle']),'triangle outside own plate')
        require(row['protected_lower']==bool(q[2]<=.80),'protected lower region misidentified')
        require(abs(sum(row['barycentric'])-1)<1e-6,'invalid barycentric sum')
        pt=np.array(s['raw'])[row['source_triangle']].T@np.array(row['barycentric'])
        require(np.max(abs(pt-np.array(row['nearest'])))<1e-6,'incorrect surface coordinate')
        n=np.array(row['raw_normal']);require(abs(np.linalg.norm(n)-1)<1e-6,'invalid normal')
        require(abs(float((q-np.array(row['nearest']))@n)-row['signed_normal_offset_m'])<1e-7,'signed normal offset')
        if i in uv_by_id:
            require(row['plate_uv']==uv_by_id[i],'native-ID UV changed')
            require(row['original_plate_uv']==original_uv_by_id[i],'original donor-ID UV changed')
        expected=float(np.clip((row['plate_uv'][1]-.9117306)/(.991397-.9117306),0,1))
        require(abs(expected-row['header_alpha'])<1e-12,'header parameter differs')
    require(sum(x['protected_lower'] for x in r['rows'])==1192,'protected lower coverage')

validate(report)
negative={}
for name,edit in [('cross_side',lambda r:r['rows'][0].update(plate_component=33)),('lost_lower_protection',lambda r:next(x for x in r['rows'] if x['protected_lower']).update(protected_lower=False))]:
    probe=copy.deepcopy(report);edit(probe)
    try:validate(probe)
    except AssertionError as e:negative[name]=str(e)
    else:raise AssertionError('Negative probe was not rejected: '+name)

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name,source in data['sources'].items():
    require(sha(source['path'])==source['sha256'],'read-only source preservation '+name)
receipt=dict(status='PASS read-only reference ID/side/UV/normal/region invariants; not a fit or animation pass',source_preservation={name:dict(path=source['path'],sha256=source['sha256']) for name,source in data['sources'].items()},reference=str(REF),reference_sha256=sha(REF),map=str(MAP),map_sha256=sha(MAP),samples=len(report['rows']),native_plate_uv_vertices=len(uv_by_id),protected_lower_vertices=1192,red_probes=negative,recipes={p.name:sha(p) for p in OWN.glob('*.py')},limits='No model, weights, geometry or actions changed. Numerical invariants do not prove moving attachment, trim association naturalness, collisions, complete action coverage or author acceptance.')
(OWN/'review_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))
