"""Bind the complete native action, audits and inspected RGB review to hashes."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
ROOT=Path('D:/SHCDE_Art_Review/hospitaller-body-thrust-r34-20261015')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def record(path):
    p=Path(path)
    return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--trial',required=True)
    parser.add_argument('--reviewed-six-sheets',action='store_true')
    args=parser.parse_args()
    assert args.reviewed_six_sheets,'Inspect all six complete chronological RGB sheets first'
    trial=args.trial
    build=read(ROOT/trial/'build.json')
    audit=read(ROOT/trial/'audit_motion.json')
    protection=read(ROOT/trial/'audit_protection.json')
    regression=read(ROOT/trial/'regression.json')
    media=read(ROOT/(trial+'_proof_wide')/'media.json')
    sheets=read(ROOT/(trial+'_sheets_wide')/'sheets.json')
    render=read(ROOT/(trial+'_render_wide')/'render.json')
    candidate=sha(build['candidate'])
    assert candidate==build['candidate_sha256']
    assert sha(build['source'])==build['source_sha256']
    assert all(item['candidate_sha256']==candidate for item in (audit,protection,regression,media,sheets))
    assert render['candidate_sha256']==candidate
    assert audit['samples']==protection['samples']==289
    assert audit['straight']['passed']
    assert protection['maximum_protected_raw_control_difference']<2e-6
    assert len(protection['negative_native_fixtures'])==3
    assert all(item['rejected'] for item in protection['negative_native_fixtures'])
    assert len(regression['synthetic_classifier_fixtures'])==4
    assert not regression['baseline']['passed'] and regression['candidate']['passed']
    assert len(sheets['outputs'])==6 and all(item['frames']==37 for item in sheets['outputs'])
    for bank in (media['outputs'],media['audit_sheets'],media['animations'],sheets['outputs']):
        for item in bank:
            assert sha(item['path'])==item['sha256'],item['path']
    animation=media['animations'][0]
    framing=[]
    for path in sorted((ROOT/(trial+'_render_wide')).glob('neutral_bare_*.png')):
        with Image.open(path) as image:
            bounds=image.getchannel('A').getbbox()
            assert bounds is not None
            margin=min(bounds[0],bounds[1],image.width-bounds[2],image.height-bounds[3])
            assert margin>=3,('Render edge contact',str(path),bounds)
            framing.append(dict(path=str(path),bounds=bounds,margin=margin))
    assert len(framing)==222
    with Image.open(animation['path']) as gif:
        assert gif.n_frames==37
        durations=[]
        for index in range(gif.n_frames):
            gif.seek(index)
            durations.append(gif.info['duration'])
        assert durations==animation['frame_durations_ms'] and sum(durations)==2470
    overview=REPO/'art/reference_workflow/cases/hospitaller_normal_thrust_r33/1H_Melee_Attack_Stab_overview.jpg'
    result=dict(date='2026-10-15',work_item='X-ORDERS-03',
        status='PROPOSED BODY-GUIDED LOW-ELBOW THRUST; AUTHOR REVIEW OPEN',
        author_report='Elbow must move down/in during a straight deep thrust and extend with coordinated body movement.',
        author_accepted=False,trial=trial,candidate_sha256=candidate,source_sha256=build['source_sha256'],
        straight=audit['straight'],equipped_state=audit['status'],contact_failures=audit['failures'],
        original_asset_deficits=audit['original_asset_deficits'],
        maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],speed_metric_scope=audit['speed_metric_scope'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],recovery_world_error=audit['recovery_world_error'],
        ankle_error=audit['maximum_donor_ankle_target_error'],unchanged_ankle_gate=2e-5,
        preservation=protection,regression=regression,physical_grasp_unchanged=True,native_limits_unchanged=True,
        controller=build['controls'],bake_step=build['bake_step'],controller_objects=build['controller_objects'],
        controller_scope='Coupled body heading/height, explicit elbow flex, wrist rail and moving torso pole; analytic native FK replay at each baked phase. Traces are diagnostic input curves, not live IK constraints.',
        action=[121,193],fps=30,duration_seconds=2.4,
        source_reference=dict(overview=record(overview),
            provenance='Original human-authored CC0 KayKit Knight 1H_Melee_Attack_Stab, read through the R33 source receipt; qualitative motion reference, not adult anatomical authority.',
            source_glb_sha256='60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168',
            adapted_body='Source C0246d8ca is locally adapted Icon/Punch_Cross, not untouched fencing mocap.'),
        visual_review=dict(sheets=sheets['outputs'],
            coverage='All37 chronological RGB phases in front/right/quarter/game/rear/left, including recovery.',
            scope='Single-agent whole-action image review, not independent review or author acceptance.'),
        render_framing=dict(views=render['views'],dimensions=render['dimensions'],ortho_scale=render['ortho_scale'],
            minimum_alpha_margin=min(item['margin'] for item in framing),samples=len(framing)),
        animation=animation,exportable=False,fresh_cloth=False,installed=False,
        recipe_files=[record(path) for path in sorted(HERE.glob('*.py'))],
        evidence=[record(ROOT/path) for path in (f'{trial}/build.json',f'{trial}/audit_motion.json',
            f'{trial}/audit_protection.json',f'{trial}/regression.json',f'{trial}_proof_wide/media.json',
            f'{trial}_sheets_wide/sheets.json',f'{trial}_render_wide/render.json',f'{trial}_console.log',f'{trial}_audit_console.log',
            f'{trial}_protection_console.log',f'{trial}_render_wide_console.log')],
        prior_trial_logs=[record(path) for path in sorted(ROOT.glob('*console.log'))
            if path.name not in {f'{trial}_{suffix}' for suffix in ('console.log','audit_console.log','protection_console.log','render_console.log','regression_console.log')}],
        open=['Author motion/elbow/body/timing verdict','Fresh cloak/mantle',
            'Foot/complete-surface quality and common-ready joins','Other shield variants and complete bank',
            'Sprites/runtime/game QA; no installation in this correction'])
    (HERE/'checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],candidate,audit['status'],audit['straight'])


if __name__=='__main__':
    main()
