"""Collect exact reviewed candidate/transport evidence; layout only, no art edits.

python finalize_review.py R11_BACKUP_ROOT VIDEO_FILE
Run only after complete renders, decoding and inspection of all contact pages.
"""
import sys,json,hashlib,datetime
from pathlib import Path
from PIL import Image,ImageDraw
root,video=map(Path,sys.argv[-2:]);here=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
candidate=root/'sewn_v3';r=load(candidate/'report.json');audit=load(candidate/'seam_audit.json');thick=load(candidate/'thick_bridge_audit.json')
assert sha(r['candidate'])==r['candidate_sha256']==audit['candidate_sha256']
assert sha(r['source'])==r['source_sha256']
assert not any(audit['protected_asset_changes'].values()) and audit['body_error_m']==0
assert audit['samples']==361 and audit['display_error_m']<1e-5
assert not audit['new_bridge_body_crossings'] and audit['minimum_bridge_area_m2']>1e-10
assert all(not audit['topology'][k] for k in ['unsewn_shared_edges','nonmanifold_edges','inconsistent_orientation_edges'])
assert sum(o['baseline_aperture_rays'] for o in audit['aperture_rays'])==82
assert all(not o['unfilled_rays'] for o in audit['aperture_rays'])
assert thick['samples']==361 and thick['clear'] and not thick['crossings']
transport=load(root/'decode_v3/pixel_audit.json');assert transport['pass_transport']
coverage=load(root/'contact_pages_v3/coverage.json');assert coverage['frames']==181
for view in ['game_rear','quarter']:
 receipt=load(root/f'review_v3/cycles_{view}/receipt.json')
 assert receipt['candidate_sha256']==r['candidate_sha256'] and receipt['frames']==[660,840]
 assert receipt['engine']=='CYCLES' and receipt['samples']==16 and receipt['denoiser']=='OPENIMAGEDENOISE'
 assert len(list((root/f'review_v3/cycles_{view}').glob('*.png')))==181
# Matched before/after diagram: original pixels unaltered below added labels.
comparison=root/'Lord_R11_Seam_Before_After.png';assert not comparison.exists()
page=Image.new('RGB',(960,510),(35,35,35));draw=ImageDraw.Draw(page)
for x,folder,label in [(0,'proof_original_v1','Previous: open seam'),(480,'proof_sewn_v3','R11: connected seam')]:
 p=root/folder/'close_rear_704.png';im=Image.open(p).convert('RGB');assert im.size==(480,480)
 page.paste(im,(x,30));draw.text((x+10,8),label,fill='white')
page.save(comparison)
proofs={folder:{p.name:sha(p) for p in sorted((root/folder).glob('*.png'))} for folder in ['proof_original_v1','proof_sewn_v3']}
record=dict(recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='PROPOSED',author_approved=False,exported=False,installed=False,
 source=r['source'],source_sha256=r['source_sha256'],candidate=r['candidate'],candidate_sha256=r['candidate_sha256'],
 sample_archive_sha256=sha(candidate/'sewn_display.npz'),recipe_sha256=r['recipe_sha256'],
 original_assets_and_actions_changed=audit['protected_asset_changes'],maximum_body_weapon_error_m=audit['body_error_m'],
 maximum_declared_replay_error_m=audit['display_error_m'],samples=361,topology=audit['topology'],minimum_bridge_area_m2=audit['minimum_bridge_area_m2'],
 aperture_rays=audit['aperture_rays'],base_bridge_crossings=audit['new_bridge_body_crossings'],thick_bridge=thick,
 proof_images=proofs,comparison=dict(path=str(comparison),sha256=sha(comparison)),
 video=dict(filename=video.name,sha256=sha(video),fps=60,frames=181,duration_seconds=181/60,transport=transport['samples']),
 coverage=dict(frames=181,angles=2,tile_pages=len(coverage['pages']),page_hashes=[p['sha256'] for p in coverage['pages']],inspection='Single-agent still-sequence inspection; not realtime playback or author acceptance.'),
 scope='Third/right-diagonal attack only. Original 181 integer-frame mantle/cape positions preserved; declared linear display between them, including unchanged R10 derived recovery. Actual connected seam; no new physics solve, body/action/material-graph edits, sprites or install.',
 limitations=['Other actions require separate cloak setup and author review.','No continuous-time collision or universal garment self-contact certification.','Thickness normal changes around the join are expected; matching base positions does not imply pixel-identical materials.','Thick bridge audit excludes two short outer sidewalls and the unchanged fitted mantle.'])
(here/'PROPOSED_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n')
print('Recorded proposed R11:',r['candidate_sha256'])
