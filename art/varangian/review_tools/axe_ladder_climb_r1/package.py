"""Freeze verified current deliverables; remove reproducible raw frame trees."""
import datetime,json,shutil
from common import *
def read(name):return json.loads((S/name).read_text())
x=read('manifest.json');n=read('native_checks.json');a=read('asset_checks.json');h=read('hand_shape.json');metrics=read('metrics.json');v=read('video_receipt.json');media=read('media_inputs.json')
visual=json.loads((H/'VISUAL_REVIEW.json').read_text())
assert sha(x['candidate'])==x['candidate_sha256']
assert not n['issues'] and n['samples']==289 and n['normal_left_finger_basis_max_error']<2e-6
assert a['geometry_material_rest_actions_preserved'] and h['passed']
assert visual['candidate_sha256']==x['candidate_sha256'] and visual['inspected_native_frames']==435
assert len(visual['inspected_banks'])==24
assert all(sha(q['path'])==q['sha256'] for q in media['banks'])
assert set(v)=={'game','quarter','side'}
for q in v.values():assert sha(q['path'])==q['sha256'] and q['frames']==145 and q['fps']==30
# Exact native source hashes survive in the render/media receipts after cleanup.
cleanup=[]
for leaf in ['frames','rgb']:
    folder=(M/leaf).resolve();assert folder.parent==M.resolve() and not folder.is_symlink()
    files=list(folder.rglob('*'));assert all(p.is_file() or p.is_dir() for p in files)
    cleanup.append(dict(path=str(folder),files=sum(p.is_file() for p in files),logical_bytes=sum(p.stat().st_size for p in files if p.is_file())))
    shutil.rmtree(folder)
# Failed diagnostic renders are reproducible from the preserved exact native scenes.
old=(M/'diagnostic_inward_axe').resolve()
if old.exists():
    assert old.parent==M.resolve();cleanup.append(dict(path=str(old),files=sum(p.is_file() for p in old.rglob('*'))))
    shutil.rmtree(old)
record('media_cleanup.json',dict(removed_reproducible=cleanup,kept='Three current clips, chronological contact banks and current native proof stills; editable sources/checks/failures outside disposable media root.'))
helpers={p.relative_to(R).as_posix():sha(p) for p in H.glob('*.py')}
source_pins={str(SOURCE):SOURCE_SHA,str(R/'art/varangian/review_tools/sword_climb_cloak_fit_r1/AUTHOR_APPROVAL_2026-10-09.json'):sha(R/'art/varangian/review_tools/sword_climb_cloak_fit_r1/AUTHOR_APPROVAL_2026-10-09.json'),read('hand_restore.json')['normal_source']:read('hand_restore.json')['normal_source_sha256'],str(AXE):AXE_SHA}
hand_approval=R/'art/varangian/review_tools/axe_combat_idle_r1/AUTHOR_APPROVAL_2026-10-13.json'
source_pins[str(hand_approval)]=sha(hand_approval)
files={str(p):sha(p) for p in S.iterdir() if p.is_file() and p.name!='worker.json'}
failures={str(p):sha(p) for p in (S/'failures').rglob('*') if p.is_file()}
remaining_media={str(p):sha(p) for p in M.rglob('*') if p.is_file()}
receipt=dict(state='COMPLETE_AXE_SHIELD_LADDER_PREVIEW_AUTHOR_PENDING',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source_pins=source_pins,current_helpers=helpers,files=files,preserved_failure_files=failures,media=remaining_media,videos=v,native_samples=289,visually_inspected_native_frames=435,visual_review=visual,
    root_ascent_m=n['root_ascent_m'],lean_from_vertical_deg=metrics['lean_from_vertical_deg'],normal_left_fist_vertices=1018,
    original_meshes=a['original_meshes'],original_materials=a['original_materials'],original_images=a['original_images'],original_actions=a['original_actions'],
    scope='Approved R25 ascent, arms/wrists, back shield and fitted connected cloak; normal left digits/visibility restored from approved current hand source; hand axe in belt loop.',
    limits=['Actual half-frame surface intersections and exact protected replay, not containment, penetration depth or continuous-time contact certification.',
            'Same-agent native chronological image-bank review; no real-time video playback or independent review.',
            'Existing R25 fitted display cloth and source body/sole/rung contact limitations retained; no fresh cloth dynamics or universal joint-limit certificate. Mantle rendered-shell endpoint velocity2.641mm/frame exceeds added2mm diagnostic, matches approved source exactly; native base position/velocity and rendered position retain existing2mm gates.',
            'Two generated/unpacked petal image buffers not hashed by semantic snapshot; production appearance visually inspected.',
            'Belt loop is a proposed rigid carry fit, not simulated leather dynamics. Author review pending.',
            'Shared gait/shield fitting, export/install/runtime/game acceptance remain open.'],author_approved=False,deployment='None')
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
record('frozen_recipe.json',dict(candidate=x['candidate'],candidate_sha256=x['candidate_sha256'],source_pins=source_pins,helpers=helpers,media_disposable_24h=str(M),rebuild='build/asset_checks/hand_shape/checks/metrics/proof/render/left_quarter through pipeline.py, then prepare_media.py and encode. Preserve existing logs/candidates before replay. Inputs and fit_parameters_refined.json required.'))
print('REVIEW_FROZEN',x['candidate_sha256'],'media_files',len(remaining_media),'raw_frames_removed',sum(q.get('files',0) for q in cleanup))
