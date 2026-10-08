"""Freeze compact proposed-art evidence after explicit all-frame self-inspection.

Does not mark author approval or deploy. Tracker changes append only U-LORD-02/03
evidence, preserving every other byte of that shared JSON file.
Usage: python record_review.py CANDIDATE_DIR VIDEO FINAL_DECODE REVIEW_PAGES
"""
from pathlib import Path
import hashlib, json, sys, re
from datetime import datetime, timezone

own = Path(__file__).parent
repo = own.parents[3]
folder, movie, decode, pages = map(Path, sys.argv[-4:])
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
report = read(folder/'report.json')
audit = read(folder/'reopened_audit.json')
fabric = read(folder/'display_fabric_audit.json')
transport = read(decode/'pixel_audit.json')
coverage = read(pages/'coverage.json')
native = Path(report['native_parent']).parent
assert sha(report['candidate']) == report['candidate_sha256'] == audit['candidate_sha256']
assert sha(report['native_parent']) == report['native_parent_sha256']
assert sha(folder/report['display_samples']) == report['display_samples_sha256']
assert sha(report['native_samples']) == report['raw_sha256']
assert audit['all_display_samples_clear'] and not any(audit['protected_asset_changes'].values())
assert audit['maximum_body_weapon_error_m'] == 0 and audit['half_frame_observations'] == 361
assert fabric['large_single_frame_reversals'] == 0
assert transport['pass_transport'] and Path(transport['movie']) == movie
assert coverage['frames'] == 181 and len(coverage['pages']) == 10
for row in coverage['pages']:
    assert sha(row['page']) == row['sha256']
video = read(movie.with_suffix('.json'))
assert video['candidate_sha256'] == report['candidate_sha256'] and video['frames'] == 181
receipts = [read(folder/'clean_review'/f'cycles_{v}'/'receipt.json') for v in ['game_rear','quarter']]
assert all(r['candidate_sha256'] == report['candidate_sha256'] and r['samples']==16 and
           r['engine']=='CYCLES' and r['denoiser']=='OPENIMAGEDENOISE' for r in receipts)
recovery = read(folder/'recovery_pages'/'coverage.json')
assert recovery['frames']==185 and len(recovery['pages'])==10
data = dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(), status='PROPOSED',
    author_approved=False, exported=False, installed=False, source=report['source'],
    source_sha256=report['source_sha256'], candidate=report['candidate'],
    candidate_sha256=report['candidate_sha256'], native_parent=report['native_parent'],
    native_parent_sha256=report['native_parent_sha256'], raw_sha256=report['raw_sha256'],
    display_samples_sha256=report['display_samples_sha256'],
    construction='Original fitted/skinned shoulder mantle; separate native hanging cape. Final recovery is explicit derived 3D loop closure, not untouched solver output.',
    loop_closure=report['loop_closure'], source_preservation={
        'changes':audit['protected_asset_changes'],'body_weapon_error_m':0,
        'reopened_half_frame_samples':361,'display_body_crossings_clear':True,
        'display_replay_error_m':audit['maximum_display_sample_replay_error_m']},
    native_fabric=read(native/'native_fabric_audit.json'), display_fabric=fabric,
    video=dict(path=str(movie),sha256=sha(movie),fps=video['fps'],frames=video['frames'],
               dimensions=video['dimensions'],transport=transport),
    visual_self_review=dict(reviewer='Sol, single-agent still-image sequence inspection',
        full_cycles_frames=181,views=['game rear30 degrees','front quarter'],
        opened_pages=coverage['pages'],recovery_five_view_frames=185,
        opened_recovery_pages=recovery['pages'],
        observation='No cape climbing, collapse, caught collar or abrupt recovery shape change observed at preview scale. Author naturalness verdict pending.',
        limitation='Not real-time playback, independent review, continuous clearance or universal cloth self-contact certification.'),
    render_receipts=receipts,
    recipe_hashes={p.name:sha(p) for p in sorted(own.glob('*.py'))},
    reproducibility_note='Native setup/raw/effective recipe and derived replay retained in external backup; SHA pins reject replaced scene/sample inputs.')
(own/'PROPOSED_CLOAK_REVIEW.json').write_text(json.dumps(data,indent=2)+'\n')
(folder/'PROPOSED_CLOAK_REVIEW.json').write_text(json.dumps(data,indent=2)+'\n')

tracker=repo/'PROJECT_WORK_ITEMS.json'
before=tracker.read_bytes();text=before.decode('utf-8');parsed=json.loads(text)
note=(' R10 third-attack cloak PROPOSED2026-10-08: restored original fitted mantle/native back-sheet construction from scoped overhead reference; '
      'all840 native steps retained, source body/actions/assets unchanged. Derived final0.6s recovery closes free-cape position and velocity, max39.366mm; pins untouched. '
      'Actual saved/reopened361 half-frame displayed cape/body crossing and preservation checks pass. Full181-frame60fps two-angle Cycles review and185 five-angle recovery renders inspected as still sequences. '
      'Native exact archive, derived loop and transport hashes in art/lord/varangian_base/rear_cloth_r10/PROPOSED_CLOAK_REVIEW.json; reproducible recipe/failures in REVIEW.md. '
      'Author verdict/all-action cloak coverage pending; no sprites/export/runtime/install; this is self-review, not independent or realtime playback certification.')
for parent in parsed['deliverables']:
    for item in parent['items']:
        if item['id'] not in ['U-LORD-02','U-LORD-03']:continue
        assert item['status']=='open'
        start=text.index('"id": '+json.dumps(item['id']))
        end=text.index('"acceptance":',start)
        section=text[start:end];old=json.dumps(item['evidence'],ensure_ascii=False)
        assert section.count(old)==1 and 'R10 third-attack cloak PROPOSED' not in item['evidence']
        section=section.replace(old,json.dumps(item['evidence']+note,ensure_ascii=False))
        text=text[:start]+section+text[end:]
assert tracker.read_bytes()==before,'Concurrent tracker edit; reread and retry rather than overwrite'
tracker.write_bytes(text.encode('utf-8'))
with (repo/'WORK_LOG.md').open('a',encoding='utf-8') as stream:
    stream.write('\n2026-10-08 Lord cloak R10 PROPOSED: exact R7 body/gear/actions/materials retained; original fitted shoulder mantle + fresh native hanging cape, three warmup swings/air damping3. '
                 'Raw840-step bake preserved; separate0.6s free-cape position/velocity loop closure, max39.366mm. Reopened361 half-frame display/body clearance and preservation pass. '
                 'All181 native-frame two-view Cycles renders and185 five-view recovery frames inspected as tiled still sequences; 60fps MP4 transport verified. '
                 'Candidate f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670; evidence art/lord/varangian_base/rear_cloth_r10/PROPOSED_CLOAK_REVIEW.json. '
                 'Author naturalness/all-action acceptance OPEN. No sprites/runtime/game/install/desktop changes. Original failures/native archives remain.\n')
print('Proposed evidence frozen; only U-LORD-02/03 evidence appended, still open.')
