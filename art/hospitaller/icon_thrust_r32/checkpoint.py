"""Verify the complete saved thrust, protection tests and native review media."""
import hashlib
import argparse
import json
from pathlib import Path

from PIL import Image

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')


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
    p.add_argument('--trial',default='body_n')
    trial=p.parse_args().trial
    build=read(ROOT/trial/'build.json')
    audit=read(ROOT/trial/'audit_motion.json')
    protection=read(ROOT/trial/'audit_preservation.json')
    media=read(ROOT/(trial+'_proof')/'media.json')
    sheets=read(ROOT/(trial+'_sheets')/'sheets.json')
    candidate=sha(build['candidate'])
    assert candidate==build['candidate_sha256']
    assert sha(build['source'])==build['source_sha256']
    assert all(r['candidate_sha256']==candidate for r in (audit,protection,media,sheets))
    assert audit['samples']==protection['samples']==145
    extension=audit['extension']
    assert extension['flex_degrees']<40 and extension['reach_ratio']>.94
    assert extension['maximum_drive_outward']<.36 and extension['elbow_below_hand']>0
    assert not audit['failures'] and not audit['original_asset_deficits']
    assert audit['maximum_half_frame_degrees']<15
    assert audit['maximum_mount_matrix_error']<2e-5
    assert audit['recovery_world_error']<2e-6
    assert protection['maximum_protected_raw_control_difference']<2e-6
    assert len(protection['negative_native_fixtures'])==3
    assert all(r['rejected'] for r in protection['negative_native_fixtures'])
    # The inherited numerical ankle defect is not silently waived by art review.
    assert audit['status']=='FAIL equipped motion'
    assert 2e-5<audit['maximum_donor_ankle_target_error']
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
    old=read(ROOT/'body_c/audit_motion.json')
    old_peak=next(r for r in old['rows'] if r['frame']==153)
    result=dict(date='2026-10-15',work_item='X-ORDERS-03',
        status='PROPOSED ELBOW/EXTENSION BODY REVIEW; COMPLETE GATE FAIL; NOT EXPORTABLE',
        author_reports=["No, he stops stabbing at the end, his arm doesn't extend to thrust",
            "The angle of the elbow is obvious, his arm doesn't stretch out to stab.",
            "His elbow awkwardly goes out to the side too."],
        candidate_sha256=candidate,source_sha256=build['source_sha256'],
        baseline_flex_degrees=old_peak['anatomy']['signed_flex'],candidate_extension=audit['extension'],
        author_accepted=False,physical_grasp_unchanged=True,fingers_unchanged=True,
        wrist_animated_within_original_bounds=True,native_limits_unchanged=True,
        action=[121,193],fps=30,motion_duration_seconds=2.4,
        whole_body_timing_scope=build.get('timing_scope','Original C raw body/step/time unchanged; only three right-arm control rotations authored.'),
        maximum_protected_raw_control_difference=protection['maximum_protected_raw_control_difference'],
        native_rejection_fixtures=protection['negative_native_fixtures'],
        contact_failures=0,maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],
        equipped_state=audit['status'],ankle_error=audit['maximum_donor_ankle_target_error'],
        unchanged_ankle_gate=2e-5,recovery_world_error=audit['recovery_world_error'],
        visual_review=dict(sheets=sheets['outputs'],
            coverage='All37 chronological phases/six native RGB views inspected through preparation, drive and recovery.',
            limitation='Self-review of chronological image sheets; not independent review or full-speed playback.'),
        animation=animation,exportable=False,fresh_cloth=False,installed=False,
        evidence=[record(ROOT/name) for name in ('endpoint_lower.json','endpoint_windup_b.json',f'{trial}/build.json',
            f'{trial}/audit_motion.json',f'{trial}/audit_preservation.json',f'{trial}_proof/media.json',
            f'{trial}_sheets/sheets.json',f'{trial}_console.log',f'{trial}_audit_console.log',
            f'{trial}_preservation_console.log',f'{trial}_render_console.log',
            'body_d/audit_motion.json','body_e/audit_motion.json','body_f/audit_motion.json',
            'body_g/audit_motion.json','body_g_sheets/sheets.json','body_h/audit_motion.json',
            'body_i/audit_motion.json','body_j/audit_motion.json','body_k/audit_motion.json','body_m/audit_motion.json',
            'body_o_console.log','body_p_console.log','body_q_console.log')],
        open=['Author motion, wrist comfort and timing verdict',
            'Full-drive blade alignment remains failed' if extension['minimum_drive_blade_forward_dot']<=.8 else 'Full-drive blade target sampled; human motion verdict pending',
            'Actual shallow downward blade is adapted, not exact Icon source fidelity',
            'Existing donor ankle numerical gate','Common-ready joins','Fresh cloak/mantle',
            'Other shields/cosmetics','Native bank/export/runtime/game QA'])
    Path(__file__).with_name('checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Verified artifact readbacks;',result['status'])


if __name__=='__main__':
    main()
