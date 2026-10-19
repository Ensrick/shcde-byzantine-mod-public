"""Freeze current corrected review; delete only owned reproducible frame trees."""
import json,datetime,shutil
from common import *
def read(name):return json.loads((S/name).read_text())
x=read('manifest.json');n=read('native_checks.json');a=read('asset_checks.json');media=read('media_inputs.json');v=read('video_receipt.json')
visual=json.loads((H/'VISUAL_REVIEW.json').read_text())
assert sha(x['candidate'])==x['candidate_sha256'] and not n['issues'] and n['samples']==289
assert n['new_carry_right'] and n['new_blade_forward'] and a['passed']
assert n['pose_max_error']<2e-6 and n['cloth_coordinate_max_error_m']<2e-6
assert visual['candidate_sha256']==x['candidate_sha256'] and visual['inspected_native_frames']==435 and len(visual['inspected_banks'])==24
for q in media['banks']:assert sha(q['path'])==q['sha256']
for q in v.values():assert sha(q['path'])==q['sha256'] and q['frames']==145 and q['fps']==30
cleanup=[]
for leaf in ['frames','rgb']:
    path=(M/leaf).resolve();assert path.parent==M.resolve() and not path.is_symlink()
    files=[p for p in path.rglob('*') if p.is_file()];cleanup.append(dict(path=str(path),files=len(files),logical_bytes=sum(p.stat().st_size for p in files)));shutil.rmtree(path)
record('media_cleanup.json',dict(removed=cleanup,kept='Current compact clips/banks/complaint proofs; original editable scenes, recipes and evidence outside disposable root.'))
helpers={p.relative_to(R).as_posix():sha(p) for p in H.glob('*.py')}
receipt=dict(state='COMPLETE_RIGHT_HIP_FORWARD_AXE_CLIMB_AUTHOR_PENDING',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=x['source'],source_sha256=SOURCE_SHA,
    source_review_receipt_sha256=sha(R/'art/varangian/review_tools/axe_ladder_climb_r1/REVIEW_RECEIPT.json'),current_helpers=helpers,
    files={str(p):sha(p) for p in S.iterdir() if p.is_file() and p.name!='worker.json'},media={str(p):sha(p) for p in M.rglob('*') if p.is_file()},videos=v,
    protected_bones=65,protected_fingers=40,protected_pose_error=n['pose_max_error'],protected_cloth_error=n['cloth_coordinate_max_error_m'],surface_samples=289,
    original_lateral_head_span_m=n['old_carry_regression']['head_lateral_span_m'],new_lateral_head_span_m=n['direction'][0]['head_lateral_span_m'],author_approved=False,
    limits=['Same-agent chronological image-bank inspection, no real-time video playback or independent review.','Actual half-frame surface sampling, not containment, grasp force, clinical joint limits or continuous-time clearance.','All R1/R25 body, palm/sole/rung and fitted-cloak limits retained, including inherited source-identical2.641mm/frame rendered-shell endpoint velocity diagnostic; no new cloth simulation.','Two unpacked/generated petal image pixel buffers not hashed; source metadata and rendered appearance inspected.','Rigid leather loop/bridge carry fit; no leather dynamics. Author verdict, export/install/runtime/game acceptance pending.'],deployment='None')
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
record('frozen_recipe.json',dict(candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source=x['source'],source_sha256=SOURCE_SHA,helpers=helpers,
    rebuild='launch.py build; probe/checks; pipeline.py proof asset_checks render comparison; prepare_media.py; launch.py encode. Preserve existing candidate/logs before replay. Default fit has no positional correction beyond mirrored attachment.',disposable_media=str(M),author_review='pending'))
print('R2_REVIEW_FROZEN',x['candidate_sha256'],'raw frames removed',sum(q['files'] for q in cleanup))
