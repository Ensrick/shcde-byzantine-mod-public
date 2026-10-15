"""Verify actual path/equipment/media while retaining the failed export gate."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
CANDIDATE='0246d8caa566e9d775b00688922d5e774255a2b7c24f49387272d5f5038326e5'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def record(path):
    p=Path(path)
    return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)


def main():
    build=read(ROOT/'body_c/build.json')
    audit=read(ROOT/'body_c/audit_motion.json')
    axis=read(ROOT/'body_c/audit_axis.json')
    path=read(ROOT/'body_c/audit_path.json')
    media=read(ROOT/'body_c_proof/media.json')
    sheets=read(ROOT/'body_c_sheets/sheets.json')
    assert sha(build['candidate'])==CANDIDATE
    assert sha(build['source'])==build['source_sha256']
    assert all(r['candidate_sha256']==CANDIDATE for r in (audit,axis,path,media,sheets))
    assert audit['samples']==axis['samples']==path['samples']==145
    assert path['status']=='PASS scoped straight hand path'
    assert path['baseline']['hand_lateral_range']>.5
    assert path['candidate']['hand_lateral_range']<2e-5
    assert path['candidate']['tip_lateral_range']<.6*path['baseline']['tip_lateral_range']
    assert path['candidate']['tip_lateral_range']>.5  # Remaining blade arc is not waived.
    assert path['maximum_protected_raw_body_difference']==0
    assert axis['status']=='PASS actual blade axis' and axis['raw_hands_unchanged']
    assert not any(axis['upperarm_torso_maximum'].values())
    assert not audit['failures'] and not audit['original_asset_deficits']
    assert audit['status']=='FAIL equipped motion' and audit['maximum_donor_ankle_target_error']>2e-5
    assert audit['maximum_half_frame_degrees']<15 and audit['maximum_mount_matrix_error']<2e-5
    assert audit['recovery_world_error']<2e-6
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
        status='PROPOSED STRAIGHTER BODY TRIAL; EQUIPPED GATE FAIL; NOT EXPORTABLE',
        author_report="That's not right, but it's workable keep the stab straighter, he's moving his arm out to the side while stabbing, rather than direction it in front of him",
        source_status='R30 workable checkpoint, correction required; exact source/media preserved',
        candidate_sha256=CANDIDATE,source_sha256=build['source_sha256'],
        author_accepted=False,grip_unchanged=True,native_limits_unchanged=True,
        action=[121,193],fps=30,motion_duration_seconds=2.4,
        baseline_path=path['baseline'],candidate_path=path['candidate'],
        protected_raw_body_difference=path['maximum_protected_raw_body_difference'],
        blade_vector_difference_from_r30=path['maximum_blade_vector_difference'],
        actual_blade_vector_difference_from_icon=axis['maximum_blade_vector_error'],
        contact_failures=0,upperarm_torso_maximum=axis['upperarm_torso_maximum'],
        maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],
        equipped_state=audit['status'],ankle_error=audit['maximum_donor_ankle_target_error'],
        unchanged_ankle_gate=2e-5,recovery_world_error=audit['recovery_world_error'],
        visual_review=dict(sheets=sheets['outputs'],
            coverage='All37 chronological phases/six native RGB views opened and inspected, preparation/drive/recovery.',
            limitation='Self-review of image sheets; not full-speed playback or independent review.'),
        animation=animation,exportable=False,fresh_cloth=False,installed=False,
        evidence=[record(ROOT/name) for name in ('r31_probe/report.json','body_c/build.json',
            'body_c/fit.json','body_c/audit_motion.json','body_c/audit_axis.json','body_c/audit_path.json',
            'body_c_proof/media.json','body_c_sheets/sheets.json','body_c_console.log',
            'body_c_audit_console.log','body_c_axis_console.log','body_c_path_console.log',
            'body_c_render_console.log')],
        open=['Actual sword-tip lateral arc remains0.51761 scene units, not a perfectly straight blade path',
              'Author motion/timing verdict','Existing ankle numerical gate','Common-ready joins',
              'Fresh cloak/mantle','Other shields/cosmetics','Native bank/export/runtime/game QA'])
    Path(__file__).with_name('checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Artifact readbacks verified;',result['status'])


if __name__=='__main__':
    main()
