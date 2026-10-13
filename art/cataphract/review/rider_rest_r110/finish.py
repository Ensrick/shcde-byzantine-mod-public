"""Seal inspected native evidence and verify a scoped private backup."""
from pathlib import Path
import json, hashlib, zipfile, shutil, sys
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
visual=read(H/'agent_visual_review.json')
assert visual['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
reviewed={p['path']:p['sha256'] for p in visual['inspected_artifacts']}
for path,digest in reviewed.items(): assert sha(R/path)==digest,path
coverage={}; media={}
for prefix,label in [('', 'gentle_rest'),('rare_', 'rare_horse_idle')]:
    scene=read(H/(prefix+'scene_receipt.json')); checks=read(H/(prefix+'saved_checks.json'))
    render=read(H/(prefix+'render_receipt.json')); playback=read(H/(prefix+'media_receipt.json'))
    assert sha(R/scene['source'])==scene['source_sha256']
    assert sha(R/scene['scene'])==scene['scene_sha256']==checks['candidate_sha256']==render['candidate_sha256']==playback['candidate_sha256']
    assert scene['source_sha256']==playback['source_sha256']
    assert checks['native_half_phases']==289 and not checks['faults']
    assert not any(checks['outside_original_sewn_zone_maxima'].values())
    for name,receipt in playback['media'].items():
        assert sha(H/name)==receipt['sha256']; media[name]=receipt['sha256']
        for path in receipt.get('audit_pages',[]): assert path in reviewed,path
    assert (H/(prefix+'rider_closeups.jpg')).relative_to(R).as_posix() in reviewed
    coverage[label]={'candidate_sha256':scene['scene_sha256'],'source_sha256':scene['source_sha256'],
        'native_half_phases':289,'original_asset_counts':checks['original_asset_counts'],
        'original_object_states_checked':checks['original_object_states_checked'],
        'native_rendered_frames':len(render['native_views']),
        'outside_original_sewn_zone_maxima':checks['outside_original_sewn_zone_maxima']}
assert read(H/'source_contact_baseline.json')['all_counts_identical_to_original']
(H/'self_review.json').write_text(json.dumps({'reviewer':'Codex','date':'2026-10-13',
    'status':visual['status'],'method':'All decoded production-material native phases, matched source/new phases, and rider closeups actually inspected.',
    'coverage':coverage,'media':media,'inspection_record':'agent_visual_review.json',
    'unchanged_source_arm_torso_diagnostics':'source_contact_baseline.json',
    'limits':['One steel/scale/mace/small-round/Black outfit; other combinations are not certified.',
              'Source-derived stronger torso motion, retained original limbs/fists and native horse clocks.',
              'Original secondary cache transported to the moving chest/helmet; no fresh cloth simulation.',
              'Original sewn shoulder and nested body/sleeve/glove contacts remain recorded; finite checks do not certify continuous collision or general anatomy.',
              '20fps native review sampled from40fps source; author approval, sprite export/routing and game acceptance remain open.'],
    'installed':False},indent=2)+'\n',encoding='utf8')

paths={p.relative_to(H).as_posix():p for p in H.iterdir() if p.is_file()
       and p.name!='backup_manifest.json' and p.suffix not in ['.pyc','.index']}
for name in ['source_head_turn.npz','expected.npz','source_protected.json','rare_source_protected.json',
             'check_exact_states_failed.py','Cataphract_Rider_Rest_R110A.blend','Cataphract_Rider_Rare_Rest_R110A.blend',
             'doctor.txt','routes.json','idle_sources.json']:
    p=W/name; assert p.is_file(),p; paths[p.relative_to(H).as_posix()]=p
for pattern in ['*.log','*.err']:
    for p in W.glob(pattern): paths[p.relative_to(H).as_posix()]=p
for p in (W/'audit').rglob('*'):
    if p.is_file(): paths[p.relative_to(H).as_posix()]=p
dest=Path('C:/CodexArtBackups/cataphract/rider_rest_r110')/coverage['gentle_rest']['candidate_sha256'][:16]
if len(sys.argv)>1:
    assert sys.argv[-1]=='source_metadata_corrected'
    dest=dest/sys.argv[-1]
dest.mkdir(parents=True,exist_ok=True); archive=dest/'native_and_review.zip'; assert not archive.exists()
estimated=sum(p.stat().st_size for p in paths.values()); available=shutil.disk_usage(dest).free
assert available>estimated+1024**3,('Insufficient backup space',estimated,available)
print('R110 scoped backup bytes:',estimated,'available:',available)
rows=[]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
    for name,p in sorted(paths.items()):
        digest=sha(p); z.write(p,name); rows.append({'entry':name,'sha256':digest,'bytes':p.stat().st_size})
with zipfile.ZipFile(archive) as z:
    for row in rows:
        digest=hashlib.sha256()
        with z.open(row['entry']) as f:
            while chunk:=f.read(1024*1024): digest.update(chunk)
        assert digest.hexdigest()==row['sha256'],row['entry']
assert all(sha(paths[x['entry']])==x['sha256'] for x in rows)
(H/'backup_manifest.json').write_text(json.dumps({'archive':archive.as_posix(),
    'archive_sha256':sha(archive),'entries':rows,'estimated_payload_bytes':estimated,
    'available_bytes_before':available,'all_entries_read_back':True,
    'candidate_sha256':{k:v['candidate_sha256'] for k,v in coverage.items()},
    'source_inputs_unchanged_at_capture':True,'parent_backup_manifest':'art/cataphract/review/relaxed_idle_r109/backup_manifest.json',
    'scope':'Exact final native scenes and owned review/reproduction evidence. Original R109 source/failure history remains in its separate verified archive; no Downloads scratch or unrelated work.'},indent=2)+'\n',encoding='utf8')
print('R110 exact native/review backup verified:',len(rows),'entries')
