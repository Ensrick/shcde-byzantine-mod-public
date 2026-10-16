"""Bind the complete revised motion and same-camera review to saved native evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

HERE=Path(__file__).resolve().parent
OLD_ROOT=Path('D:/SHCDE_Art_Review/hospitaller-deep-thrust-r35-20261015')
ROOT=Path('D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project')
MEDIA=Path('C:/CodexArtReviews/hospitaller-thrust-r35')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    path=Path(path)
    if not path.exists() and path.is_relative_to(OLD_ROOT):
        path=ROOT/path.relative_to(OLD_ROOT)
    legacy=Path('D:/SHCDE_Art_Review')
    if not path.exists() and path.is_relative_to(legacy):
        path=Path('D:/CodexPreservedAssets/20261015/D-SHCDE_Art_Review')/path.relative_to(legacy)
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def record(path):
    p=Path(path)
    return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--trial',required=True)
    parser.add_argument('--reviewed-six-sheets-and-comparison',action='store_true')
    args=parser.parse_args()
    assert args.reviewed_six_sheets_and_comparison
    trial=args.trial
    build=read(ROOT/trial/'build.json')
    audit=read(ROOT/trial/'audit_motion.json')
    protection=read(ROOT/trial/'audit_protection.json')
    regression=read(ROOT/trial/'regression.json')
    media=read(ROOT/(trial+'_proof')/'media.json')
    sheets=read(ROOT/(trial+'_sheets')/'sheets.json')
    comparison=read(ROOT/(trial+'_comparison')/'comparison.json')
    candidate=sha(build['candidate'])
    assert candidate==build['candidate_sha256']
    assert sha(build['source'])==build['source_sha256']
    assert all(item['candidate_sha256']==candidate for item in (audit,protection,regression,media,sheets,comparison))
    assert audit['samples']==protection['samples']==289
    assert audit['straight']['passed']
    assert not audit['failures'] and not audit['original_asset_deficits']
    assert audit['maximum_half_frame_degrees']<15.
    assert audit['maximum_mount_matrix_error']<2e-5 and audit['recovery_world_error']<2e-5
    assert protection['maximum_protected_raw_control_difference']<2e-6
    assert len(protection['negative_native_fixtures'])==3
    assert all(item['rejected'] for item in protection['negative_native_fixtures'])
    assert len(regression['synthetic_classifier_fixtures'])==5
    assert not regression['baseline']['passed'] and regression['candidate']['passed']
    assert len(sheets['outputs'])==6 and all(item['frames']==37 for item in sheets['outputs'])
    for bank in (media['outputs'],media['audit_sheets'],media['animations'],sheets['outputs']):
        for item in bank:
            assert sha(item['path'])==item['sha256'],item['path']
    for item in (media['animations'][0],comparison):
        assert sha(item['path'])==item['sha256']
        with Image.open(item['path']) as gif:
            assert gif.n_frames==37
            durations=[]
            for i in range(gif.n_frames):
                gif.seek(i)
                durations.append(gif.info['duration'])
            assert durations==item['frame_durations_ms'] and sum(durations)==2470
    margins=[]
    for path in sorted((MEDIA/(trial+'_render')).glob('neutral_bare_*.png')):
        with Image.open(path) as image:
            bounds=image.getchannel('A').getbbox()
            assert bounds
            margins.append(min(bounds[0],bounds[1],image.width-bounds[2],image.height-bounds[3]))
    assert len(margins)==222 and min(margins)>=3
    result=dict(date='2026-10-15',review_date='2026-10-16',work_item='X-ORDERS-03',
        status='PROPOSED DEEP CHAMBER THRUST; AUTHOR REVIEW OPEN',author_accepted=False,
        author_report='R34 barely draws back. The rejected version is closer, but the blade must stay straight and the weapon must pull back before the stab.',
        trial=trial,candidate_sha256=candidate,source_sha256=build['source_sha256'],
        candidate_scene=str(ROOT/trial/'inspection_precloth.blend'),source_relocation=record(ROOT/'source_map.json'),
        disposable_review=str(MEDIA),intermediate_policy='Full-frame render/composite intermediates removed after verified delivery; source/evidence records stay outside the disposable root.',
        rejected_r34=regression['baseline'],movement=audit['straight'],equipped_state=audit['status'],
        contact_failures=audit['failures'],original_asset_deficits=audit['original_asset_deficits'],
        maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],speed_metric_scope=audit['speed_metric_scope'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],ready_return_error=audit['recovery_world_error'],
        donor_foot_error=audit['maximum_donor_ankle_target_error'],unchanged_donor_gate=2e-5,
        protection=protection,regression=regression,physical_grasp_unchanged=True,native_anatomical_bounds_unchanged=True,
        elbow_guide_policy=build['guide_policy'],maximum_guide_deviation=build['maximum_local_pole_deviation'],
        guide_scope='Directional guide is a soft preference, not a clinical limit. Original anatomy, low-elbow and native full-path step checks remain hard. Actual multi-angle review required.',
        controls=build['controls'],bake_step=build['bake_step'],controller_objects=build['controller_objects'],
        body_clock='Output121->143.5 prepares while source holds121; output143.5->157 drives source121->153 with a cubic step clock. Original feet refit at that explicit donor clock. Recovery reverses the complete control phase through output193.',
        action=[121,193],fps=30,duration_seconds=2.4,
        visual_review=dict(sheets=sheets['outputs'],comparison=comparison,
            coverage='All37 chronological native RGB phases in six views and same-camera side comparison.',
            scope='Single-agent review, not independent review or author acceptance.'),
        minimum_render_alpha_margin=min(margins),animation=media['animations'][0],
        installed=False,exportable=False,fresh_cloth=False,
        source_reference='Original human-authored CC0 KayKit Knight 1H_Melee_Attack_Stab overview re-inspected; qualitative reference, not adult anatomy or a direct transfer. Source GLB60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168.',
        evidence=[record(ROOT/path) for path in (f'{trial}/build.json',f'{trial}/audit_motion.json',f'{trial}/audit_protection.json',
            f'{trial}/regression.json',f'{trial}_recipe.json',f'{trial}_proof/media.json',f'{trial}_sheets/sheets.json',
            f'{trial}_comparison/comparison.json','baseline_r34_b.json','rejected_ab_recipe.json')],
        logs=[record(path) for path in sorted(ROOT.glob('*console.log'))],
        recipe_files=[record(path) for path in sorted(HERE.glob('*.py'))],
        open=['Author preparation/drive/elbow/body/timing verdict','Fresh cloak/mantle and common-ready joins',
            'Remaining donor-foot/surface checks','Other variants/full bank, sprites/runtime/game acceptance'])
    (HERE/'checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],candidate,audit['status'],audit['straight'])


if __name__=='__main__':
    main()
