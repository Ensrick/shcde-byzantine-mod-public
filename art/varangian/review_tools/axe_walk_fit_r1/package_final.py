"""Freeze the inspected E review and remove only verified owned intermediates."""
import json,datetime,struct,shutil
from PIL import Image,ImageDraw
from common import *
current=M/'current_e';x=json.loads((S/'manifest_e.json').read_text());n=json.loads((S/'native_checks_e.json').read_text());cloth=json.loads((S/'arm_cloth_checks_e.json').read_text());assets=json.loads((S/'asset_articulation_checks_e.json').read_text());inputs=json.loads((S/'media_inputs_e.json').read_text());videos=json.loads((S/'video_receipt_e.json').read_text());proof=json.loads((S/'proof_receipt_e.json').read_text());visual=json.loads((H/'VISUAL_REVIEW.json').read_text())
assert sha(x['candidate'])==x['candidate_sha256']==n['candidate_sha256']==visual['candidate_sha256']
assert not n['failures'] and not cloth['new_surface_increases'] and assets['passed']
assert visual['inspected_native_frames']==183 and visual['inspected_banks']==inputs['banks'] and visual['inspected_proofs']==proof['files']
assert sha(WALK)==x['source_sha256'] and sha(GUARD)==x['guard_sha256']
for row in inputs['banks']+proof['files']:assert sha(row['path'])==row['sha256']
containers={}
for view,row in videos.items():
    assert sha(row['path'])==row['sha256'] and row['candidate_sha256']==x['candidate_sha256']
    data=Path(row['path']).read_bytes();i=data.index(b'mdhd');assert data[i+4]==0;scale,duration=struct.unpack_from('>II',data,i+16);samples=struct.unpack_from('>I',data,data.index(b'stsz')+12)[0];assert samples==180 and duration/scale==6
    containers[view]=dict(samples=samples,seconds=duration/scale)
# Matched native f0 comparison: first fitting A versus selected final E.
sheet=Image.new('RGB',(960,504),(183,190,196));draw=ImageDraw.Draw(sheet)
for i,(label,p) in enumerate([('INITIAL A / diagnostic',M/'proofs/front/000.png'),('FINAL E / proposed',current/'proofs_b/front/000.png')]):
    im=Image.open(p).convert('RGBA');assert im.size==(480,480);bg=Image.new('RGBA',im.size,(183,190,196,255));bg.alpha_composite(im);sheet.paste(bg.convert('RGB'),(i*480,0));draw.text((i*480+8,484),label+' / native frame000',fill=(15,15,15))
sheet.save(current/'comparison.jpg',quality=95,subsampling=0)
# B clips/banks remain a clearly labelled failed diagnostic checkpoint.
old=json.loads((S/'video_receipt_b.json').read_text())
for row in old.values():assert sha(row['path'])==row['sha256']
failure_proof=json.loads((S/'proof_receipt_a.json').read_text())
(H/'FAILED_A_VISUAL.json').write_text(json.dumps(dict(candidate_sha256=json.loads((S/'manifest.json').read_text())['candidate_sha256'],receipt_sha256=sha(S/'proof_receipt_a.json'),files=failure_proof['files'],media_removed_after_verified_current_review=True),indent=2)+'\n')
removed=[]
for p in [M/'frames_b',M/'rgb_b',M/'proofs',current/'frames_b',current/'rgb_b']:
    resolved=p.resolve();assert resolved.is_relative_to(M.resolve()) and not p.is_symlink() and resolved!=M.resolve()
    if p.exists():
        files=[q for q in p.rglob('*') if q.is_file()];removed.append(dict(path=str(p),files=len(files),bytes=sum(q.stat().st_size for q in files)));shutil.rmtree(p)
(M/'FAILED_B_DIAGNOSTIC.txt').write_text('Root-level clips/banks/proofs_b are failed candidate B, gear clear but sleeve/cloak contact remains. Current author review is exclusively current_e/, pinned to '+x['candidate_sha256']+'.\n')
record('media_cleanup.json',dict(removed=removed,kept='Current E compact clips/banks/proofs and one B failed diagnostic set; original editable scenes/receipts/frozen scripts outside disposable media.'))
helpers={p.relative_to(R).as_posix():sha(p) for p in H.glob('*.py')}
receipt=dict(state='COMPLETE_AXE_WALK_SHIELD_CLOTH_FIT_R1_E_AUTHOR_PENDING',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=x['source'],source_sha256=x['source_sha256'],guard=x['guard'],guard_sha256=x['guard_sha256'],current_helpers=helpers,
    files={str(p):sha(p) for p in S.iterdir() if p.is_file() and p.name!='worker.json'},selected_media={str(p):sha(p) for p in current.rglob('*') if p.is_file()},failed_diagnostic_media={str(p):sha(p) for p in M.rglob('*') if p.is_file() and not p.is_relative_to(current)},videos=videos,containers=containers,visual_review_sha256=sha(H/'VISUAL_REVIEW.json'),
    measured=dict(samples=121,protected_bones=n['protected_bones'],normal_left_fist_error_m=n['normal_left_fist_max_error_m'],right_hand_error_m=n['right_hand_world_max_error_m'],cloak_fit_max_m=assets['actual_cloth_fitting_displacement_m'],new_arm_cloak_increases=0,arm_abduction_deg=10),author_approved=False,
    limits=['Same-agent native image-bank inspection, no real-time playback or independent review.','Actual half-frame surface intersections, not continuous collision, containment, grasp-force or clinical anatomy certification.','Original in-place gait and foot/floor/crossfade limits retained. Local kinematic shoulder cloth follow, no fresh cloth simulation.','All original coordinate/UV/deform-weight/shape payload and rest checks preserve source, with declared212 visibility weights and added cloth keys. Arbitrary attributes, all modifier/material graph behavior and unpacked image pixels are not universally certified.','Unit physical fitting, other loadouts, sprite/export/install/runtime and author in-game acceptance remain open.'],deployment='None')
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
record('frozen_recipe.json',dict(candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=x['source'],source_sha256=x['source_sha256'],guard=x['guard'],guard_sha256=x['guard_sha256'],helpers=helpers,source_motion_sha256=sha(S/'source_motion.npz'),replay='Use the scoped build/probe/check scripts and fresh owned output directories; never overwrite frozen candidates/logs. Final selected E uses build_e.py, checks_e.py, arm_cloth_e.py, audit_final.py and final render wrappers. Historical failure recipes retained separately.',author_review='pending'))
print('AXE_WALK_E_REVIEW_PACKAGED',x['candidate_sha256'],flush=True)
