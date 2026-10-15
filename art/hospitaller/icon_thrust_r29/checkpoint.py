"""Bind the rejected equipped trial to its actual saved reports and review media."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
CANDIDATE = '0a42475ad0d2b0843f4bfd48d41fd118c3137e9aa41377c4edd96a917ef5913d'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def record(path):
    path = Path(path)
    return dict(path=str(path), sha256=sha(path), bytes=path.stat().st_size)


def main():
    build = read(ROOT / 'body_a/build.json')
    audit = read(ROOT / 'body_a/audit_motion.json')
    fidelity = read(ROOT / 'body_a/audit_source.json')
    media = read(ROOT / 'body_a_proof/media.json')
    sheets = read(ROOT / 'body_a_sheets/sheets.json')
    diagnostic = read(ROOT / 'body_a_arms_proof/media.json')
    assert sha(build['candidate']) == CANDIDATE
    assert all(r['candidate_sha256'] == CANDIDATE for r in
               (build, audit, fidelity, media, sheets, diagnostic))
    assert audit['status'] == 'FAIL equipped motion'
    assert audit['samples'] == fidelity['samples'] == 145
    assert not audit['original_asset_deficits']
    assert fidelity['max_arm_vector_error'] < 2e-5
    assert fidelity['maximum_blade_axis_difference_degrees'] > 55
    assert audit['maximum_donor_ankle_target_error'] > 2e-5
    contacts = [dict(frame=r['frame'], triangle_pairs=r['sword']['Foot R6 | Blade_low']['shield'])
                for r in audit['rows'] if r['sword']['Foot R6 | Blade_low']['shield']]
    assert [r['frame'] for r in contacts] == [127.5, 128., 128.5, 129., 129.5, 130.]
    for collection in (media['outputs'], media['audit_sheets'], media['animations'],
                       sheets['outputs'], diagnostic['outputs'], diagnostic['audit_sheets']):
        for item in collection:
            assert sha(item['path']) == item['sha256'], item['path']
    animation = media['animations'][0]
    with Image.open(animation['path']) as gif:
        assert gif.n_frames == animation['frames'] == 37
        durations = []
        for i in range(gif.n_frames):
            gif.seek(i)
            durations.append(gif.info['duration'])
        assert durations == animation['frame_durations_ms']
    assert sum(durations) == 2470
    evidence = [record(ROOT / name) for name in (
        'body_a/inspection_precloth.blend', 'body_a/build.json',
        'body_a/audit_motion.json', 'body_a/audit_source.json',
        'source_preview/receipt.json', 'body_a_proof/media.json',
        'body_a_sheets/sheets.json', 'body_a_arms_proof/media.json',
        'body_a_console.log', 'body_a_audit_console.log',
        'body_a_source_audit_console.log', 'body_a_render_console.log',
        'body_a_arms_console.log')]
    result = dict(
        date='2026-10-15', work_item='X-ORDERS-03',
        status='BODY TRIAL; EQUIPPED MOTION FAIL; NOT EXPORTABLE',
        author_request='Try the thrust from the icon bearer',
        previous_candidate_status='R28 E AUTHOR REJECTED; exact evidence preserved',
        candidate_sha256=CANDIDATE, source_sha256=build['source_sha256'],
        donor_sha256=build['donor_sha256'],
        action_frames=[121, 193], fps=30, source_duration_seconds=2.4,
        sample_count=145, arm_vector_error=fidelity['max_arm_vector_error'],
        blade_axis_error_degrees=fidelity['maximum_blade_axis_difference_degrees'],
        equipped_state=audit['status'], blade_shield_failures=contacts,
        ankle_target_error=audit['maximum_donor_ankle_target_error'], ankle_gate=2e-5,
        recovery_world_error=audit['recovery_world_error'],
        original_asset_deficits=audit['original_asset_deficits'],
        grip_authorization='PENDING asynchronous answer; no change made',
        author_accepted=False, exportable=False, fresh_cloth=False, installed=False,
        visual_review=dict(complete_sheets=sheets['outputs'],
                           diagnostic_frames=[121, 129, 153, 169, 193],
                           diagnostic_views=['front', 'right', 'quarter'],
                           method='All chronological sheet phases opened and inspected; not full-speed playback.',
                           caveat='Right diagnostic blade tip cropped at153; arm chains visible.'),
        animation=animation, evidence=evidence,
        open=['Actual grip/blade fit and shield collision', 'Existing ankle numerical gate',
              'Author body/timing verdict', 'Common-ready connectors', 'Fresh cloak/mantle',
              'Other shield fits and cosmetics', 'Native bank mapping/export/game QA'])
    target = Path(__file__).with_name('checkpoint.json')
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'], 'artifact readbacks verified', CANDIDATE)


if __name__ == '__main__':
    main()
