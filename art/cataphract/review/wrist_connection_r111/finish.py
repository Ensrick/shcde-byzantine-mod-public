"""Seal inspected native wrist evidence and back up only owned final sources."""
from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=read(H/'agent_visual_review.json');assert review['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
for row in review['inspected_artifacts']:assert sha(R/row['path'])==row['sha256']
media=read(H/'media_receipt.json');coverage={}
for prefix,label in [('', 'gentle_rest'),('rare_', 'rare_horse_idle')]:
    rec=read(H/(prefix+'scene_receipt.json'));check=read(H/(prefix+'saved_checks.json'))
    assert sha(R/rec['scene'])==rec['scene_sha256']==check['candidate_sha256']
    assert sha(R/rec['source'])==rec['source_sha256']==check['source_sha256']
    assert check['saved_native_half_phases']==289 and check['maximum_fist_crossings']==0 and check['maximum_rim_wrist_distance_m']<.010
    assert check['source_baseline_actual_wrist']['outer_rim_to_actual_wrist_distance_m']['max']>.010
    coverage[label]={'candidate_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],
        'saved_native_half_phases':289,'maximum_rim_wrist_distance_m':check['maximum_rim_wrist_distance_m'],
        'maximum_fist_crossings':check['maximum_fist_crossings'],
        'source_frame0_rim_distance_max_m':check['source_baseline_actual_wrist']['outer_rim_to_actual_wrist_distance_m']['max']}
reviewed={x['path'] for x in review['inspected_artifacts']}
for name,value in media['media'].items():
    assert sha(H/name)==value['sha256']
    for path in value.get('audit_pages',[]):assert path in reviewed
(H/'self_review.json').write_text(json.dumps({'reviewer':'Codex','date':'2026-10-13','status':review['status'],
    'inspection_record':'agent_visual_review.json','native_motion_frames':360,'native_quick_proof_B_views':14,
    'decoded_composite_frames':144,'coverage':coverage,'media':{k:v['sha256'] for k,v in media['media'].items()},
    'protected':'Original fist coordinates, topology/UVs/deform weights, finger/joint poses, stronger rider action, horse/seat, mounts, other vertices/meshes, shaders/images/actions/rest binds and source secondary caches.',
    'limits':['Finite actual native wrist/cuff tests and complete gentle-loop playback; author review remains pending.',
              'Rare idle has complete saved native source/candidate pose and wrist checks; distinct horse action retained, no separate new motion preview this round.',
              'Shown scale/steel/mace/small-round/Black outfit only. Other actions/outfits/loadouts require separate fitting checks.',
              'No sprites, runtime, game installation or acceptance.'],
    'installed':False},indent=2)+'\n',encoding='utf8')
(H/'regression.json').write_text(json.dumps({'test':'Actual original wrist visibility and outer cuff proximity, separately from fist crossings and source preservation.',
    'source_RED':{k:v['source_frame0_rim_distance_max_m'] for k,v in coverage.items()},
    'candidate_finite_native_PASS':coverage,'maximum_fit_distance_m':.010,
    'source_and_candidate_same_surface_test':True,'author_acceptance':'PENDING'},indent=2)+'\n',encoding='utf8')
paths={p.relative_to(H).as_posix():p for p in H.iterdir() if p.is_file() and p.name!='backup_manifest.json' and p.suffix not in ['.pyc','.index']}
for name in ['Cataphract_Rest_Fitted_Wrist_R111A.blend','Cataphract_Rare_Rest_Fitted_Wrist_R111A.blend',
             'reference_patch.json','rim_raw_ids.json','original_raw.npz','original_hand.npz','source_motion.npz',
             'protected.json','protected_before.json','rare_protected_before.json','horse_hashes.json',
             'check_missing_local_import_A.py','render_proof_occluded_side_A.py','doctor.txt','routes.json','idle_sources.json']:
    p=W/name;assert p.is_file(),p;paths[p.relative_to(H).as_posix()]=p
for pattern in ['*.log','*.err']:
    for p in W.glob(pattern):paths[p.relative_to(H).as_posix()]=p
for folder in ['audit','proof','proof_B']:
    for p in (W/folder).rglob('*'):
        if p.is_file():paths[p.relative_to(H).as_posix()]=p
dest=Path('C:/CodexArtBackups/cataphract/wrist_connection_r111')/coverage['gentle_rest']['candidate_sha256'][:16]
dest.mkdir(parents=True,exist_ok=True);archive=dest/'native_and_review.zip';assert not archive.exists()
estimated=sum(p.stat().st_size for p in paths.values());available=shutil.disk_usage(dest).free
assert available>estimated+1024**3,('Insufficient backup space',estimated,available)
print('R111 backup payload bytes:',estimated,'available:',available)
rows=[]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
    for name,p in sorted(paths.items()):
        value=sha(p);z.write(p,name);rows.append({'entry':name,'sha256':value,'bytes':p.stat().st_size})
with zipfile.ZipFile(archive) as z:
    for row in rows:
        digest=hashlib.sha256()
        with z.open(row['entry']) as f:
            while chunk:=f.read(1024*1024):digest.update(chunk)
        assert digest.hexdigest()==row['sha256']
assert all(sha(paths[x['entry']])==x['sha256'] for x in rows)
(H/'backup_manifest.json').write_text(json.dumps({'archive':archive.as_posix(),'archive_sha256':sha(archive),
    'entries':rows,'all_entries_read_back':True,'estimated_payload_bytes':estimated,'available_bytes_before':available,
    'candidate_sha256':{k:v['candidate_sha256'] for k,v in coverage.items()},
    'failed_source_inputs_unchanged':True,'failed_baseline_backup':'art/cataphract/review/rider_rest_r110/backup_manifest.json',
    'scope':'Exact owned final native sources, fitting patch and review/reproduction/failure evidence. Original R110 backup retained; no Downloads scratch.'},indent=2)+'\n',encoding='utf8')
print('R111 exact native/evidence backup verified:',len(rows),'entries')
