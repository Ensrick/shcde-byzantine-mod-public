"""Read back the native candidate, tests and complete RGB review artifacts."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-straight-thrust-r33-20261015')
HERE=Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def record(path):
    p=Path(path)
    return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--trial',required=True)
    p.add_argument('--reviewed-six-sheets',action='store_true')
    a=p.parse_args()
    assert a.reviewed_six_sheets,'Inspect every chronological native RGB sheet first'
    trial=a.trial
    build=read(ROOT/trial/'build.json')
    audit=read(ROOT/trial/'audit_motion.json')
    protection=read(ROOT/trial/'audit_preservation.json')
    baseline=read(ROOT/trial/'baseline_overhand.json')
    media=read(ROOT/(trial+'_proof')/'media.json')
    sheets=read(ROOT/(trial+'_sheets')/'sheets.json')
    candidate=sha(build['candidate'])
    assert candidate==build['candidate_sha256']
    assert sha(build['source'])==build['source_sha256']
    assert all(r['candidate_sha256']==candidate for r in (audit,protection,media,sheets))
    assert audit['samples']==protection['samples']==145
    assert protection['maximum_protected_raw_control_difference']<2e-6
    assert len(protection['negative_native_fixtures'])==3
    assert all(r['rejected'] for r in protection['negative_native_fixtures'])
    assert baseline['hand_above_shoulder']>.5 and baseline['actual_blade_alignment']<.99
    for bank in (media['outputs'],media['audit_sheets'],media['animations'],sheets['outputs']):
        for item in bank:
            assert sha(item['path'])==item['sha256'],item['path']
    animation=media['animations'][0]
    with Image.open(animation['path']) as gif:
        assert gif.n_frames==37
        durations=[]
        for i in range(gif.n_frames):
            gif.seek(i)
            durations.append(gif.info['duration'])
        assert durations==animation['frame_durations_ms'] and sum(durations)==2470
    assert len(sheets['outputs'])==6 and all(r['frames']==37 for r in sheets['outputs'])
    result=dict(date='2026-10-15',work_item='X-ORDERS-03',
        status='PROPOSED STRAIGHT DEEP THRUST BODY REVIEW; NOT EXPORTABLE',
        author_report="No, he doesn't need to flip his grip for an overhand stab, he needs to stab straight and deep",
        author_accepted=False,trial=trial,candidate_sha256=candidate,
        source_sha256=build['source_sha256'],baseline=baseline,
        straight=audit['straight'],equipped_state=audit['status'],
        contact_failures=audit['failures'],original_asset_deficits=audit['original_asset_deficits'],
        maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],
        recovery_world_error=audit['recovery_world_error'],
        ankle_error=audit['maximum_donor_ankle_target_error'],unchanged_ankle_gate=2e-5,
        preservation=protection,physical_grasp_unchanged=True,native_limits_unchanged=True,
        action=[121,193],fps=30,duration_seconds=2.4,
        timing='Original source preparation and lower body; coordinated right shoulder/arm. Whole authored forward path reverses on the explicit withdrawal clock.',
        visual_review=dict(sheets=sheets['outputs'],coverage='All 37 chronological phases in six native RGB views: preparation, drive and recovery.',
            scope='Single-agent chronological image-sheet review, not independent review or author acceptance.'),
        animation=animation,exportable=False,fresh_cloth=False,installed=False,
        selected_recipe='continuous.py R-cache -> T; refine.py timing -> U; refine.py connected socket tuck -> W',
        source_chain=[record(ROOT/path) for path in ('body_r/banks.json','body_t/build.json','body_t/search.json',
            'body_u/build.json','body_u/search.json',f'{trial}/search.json')],
        recipe_files=[record(path) for path in sorted(HERE.glob('*.py'))],
        evidence=[record(ROOT/path) for path in (f'{trial}/build.json',f'{trial}/audit_motion.json',
            f'{trial}/audit_preservation.json',f'{trial}/baseline_overhand.json',
            f'{trial}_proof/media.json',f'{trial}_sheets/sheets.json',
            f'{trial}_console.log',f'{trial}_audit_console.log',f'{trial}_preservation_console.log',f'{trial}_render_console.log')],
        failed_trial_logs=[record(path) for path in sorted(ROOT.glob('body_*_console.log')) if path!=ROOT/(trial+'_console.log')],
        open=['Author normal-grip/extension/elbow/timing verdict','Fresh cloak/mantle',
            'Existing numerical donor-foot gate','Common-ready joins and other shield variants',
            'Complete bank, sprites, runtime and game QA'])
    (HERE/'checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],candidate,audit['status'],audit['straight'])


if __name__=='__main__':
    main()
