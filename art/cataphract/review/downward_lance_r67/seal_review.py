"""Verify and seal the completed R67 review, without claiming author approval."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image

H=Path(__file__).resolve().parent
ROOT=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
case=read(H/'case.json')
assert digest(ROOT/case['requested_source'])==case['source_sha256']
for name,value in case['infrastructure_sources'].items():assert digest(ROOT/name)==value,name
geometry=read(H/'geometry_preflight.json');equipped=read(H/'equipped_preflight.json')
render=read(H/'review_checks.json');reopened=read(H/'reopened_checks.json')
saved=read(W/'Cataphract_Downward_Lance_R67_Preview.json')
cloth=read(W/'cloth_receipt.json');grip=read(H/'grip_regression.json')
assert len(geometry['checks'])==100 and not geometry['fault_frames']
assert len(equipped['checks'])==100 and not equipped['fault_frames']
assert len(render['checks'])==100 and not render['frames_with_problems']
assert reopened['integer_samples']==101 and reopened['half_samples']==100
assert len(reopened['samples'])==201 and not reopened['fault_frames']
assert saved['pose_matrix_max_error']==0 and saved['cape_key_max_error']<1e-6
assert not saved['native_attack_guard_failures'] and not saved['protected_other_mesh_changes']
scene=W/'Cataphract_Downward_Lance_R67_Preview.blend'
assert digest(scene)==saved['sha256']==reopened['scene_sha256']
assert digest(W/'cloth_loop.npz')==cloth['cache_sha256']
assert grip['baseline_result']=='RED' and grip['candidate_result']=='GREEN'
for row in equipped['checks']:
    assert row['plume_source_proof']['same_contact_identities']
    assert not row['arm_guard_failures']
    assert all(v==0 for k,v in row['lance_triangle_pairs'].items() if k!='plume vs helmet beyond root')
for row in render['checks']:
    assert row['finger_error']<1e-6 and row['grip_world_error_m']<1e-6
for row in reopened['samples']:
    assert not row['native_guard_failures'] and not any(row['lance_triangle_pairs'].values())
    assert not any(row['cape_lamellar_triangle_pairs'].values())
    assert row['socket_error']<1e-6 and row['mount_error']<1e-6
media=read(H/'media_receipt.json')
visual=read(H/'visual_review.json')
assert visual['status']=='self-reviewed complete action; author verdict pending'
assert visual['critical_actual_phases']==[12,34,64,98]
assert visual['media_sha256']=={name:m['sha256'] for name,m in media.items()}
for name,m in media.items():
    p=ROOT/m['gif'];assert digest(p)==m['sha256']
    with Image.open(p) as im:
        assert im.n_frames==m['frames']==50
        duration=0
        for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
    assert duration==m['duration_ms']==2500
for name in ['Cataphract_Downward_Lance_R67_Preview.json','cloth_receipt.json']:
    shutil.copyfile(W/name,H/name)
case['status']='PROPOSED: complete downward thrust review and saved-scene checks ready; author verdict pending; no export/install'
(H/'case.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
receipt={
 'status':'PROPOSED, author visual verdict pending; no sprite export/install',
 'baseline_feedback':'art/cataphract/review/border_lance_r66/author_approval.json',
 'appearance_source':'art/horse/kenchoo_coats/darker_black_r43/_work/Cataphract_Darker_Black_R43.blend',
 'appearance_sha256':'3e7e9516573a9a2dc0a9c1569a51b884023a48c9d92492bc54d37cfd7593e0db',
 'native_donor':case['requested_source'],'native_donor_sha256':case['source_sha256'],
 'approved_donor_display_sha256':case['approved_equipped_scene_sha256'],
 'donor_approval':case['source_approval'],
 'candidate_scene':str(scene),'candidate_sha256':saved['sha256'],
 'period_frames':100,'fps':40,'seconds':2.5,'native_donor_seconds':2.0,'retiming':'Full native 2.0-second action retimed to 2.5 seconds; no truncation','grip':grip,'motion_regression':read(H/'motion_regression.json'),
 'coverage':{'complete_geometry_phases':100,'complete_equipped_phases':100,'render_pose_checks':100,'render_images':150,'saved_integer_samples':101,'saved_half_samples':100},
 'preservation':'Original fists, native control bounds, rest bones, joint translations/scales, materials and all other mesh signatures retained',
 'cape':cloth,
 'plume':'Approved local-helmet physical trajectory rigidly resampled; no anchor patch; inherited integer contact identities proved. Fractional contact flags retained; not a clearance certificate.',
 'media':media,
 'visual_self_review':visual,
 'limitations':['Shown steel/Black/floral-round/lance assembly only','High thrust and other loadouts remain separate; shown downward action only','Single-thrust carrier cadence/hit routing unresolved before export','Deaths/cheer/other unit delivery items remain open'],
 'evidence_sha256':{n:digest(H/n) for n in ['source_review.json','motion_regression.json','case.json','donor_samples.json','keys.json','grip_regression.json','geometry_preflight.json','equipped_preflight.json','review_checks.json','reopened_checks.json','preservation.json','plume_render_baseline.json','plume_transfer_receipt.json','cycle_selection.json','media_receipt.json','visual_review.json','Cataphract_Downward_Lance_R67_Preview.json','cloth_receipt.json']},
 'recipe_sha256':{p.name:digest(p) for p in H.glob('*.py') if p.name!='seal_review.py'}
}
receipt['recipe_sha256']['reproduce.ps1']=digest(H/'reproduce.ps1')
assert digest(ROOT/receipt['appearance_source'])==receipt['appearance_sha256']
(H/'review_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('R67 sealed: 150 images, 201 reopened phases, 3 complete 50-frame GIFs; PROPOSED.')
