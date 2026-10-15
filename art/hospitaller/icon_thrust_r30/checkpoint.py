"""Read back the fixed-grip preview without promoting its failed ankle gate."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
CANDIDATE='7800d7a6e3a2237432783759e25be43da9af3db8d963f4a5882e800abfdb15e7'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def record(path):
    p=Path(path)
    return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)


def main():
    old=read(ROOT/'body_a/audit_motion.json')
    old_axis=read(ROOT/'body_a/audit_source.json')
    build=read(ROOT/'body_b/build.json')
    audit=read(ROOT/'body_b/audit_motion.json')
    axis=read(ROOT/'body_b/audit_axis.json')
    media=read(ROOT/'body_b_proof/media.json')
    sheets=read(ROOT/'body_b_sheets/sheets.json')
    assert sha(build['candidate'])==CANDIDATE
    assert all(r['candidate_sha256']==CANDIDATE for r in (build,audit,axis,media,sheets))
    assert old_axis['maximum_blade_axis_difference_degrees']>55 and len(old['failures'])==6
    assert old['candidate_sha256']==old_axis['candidate_sha256']
    assert sha(ROOT/'body_a/inspection_precloth.blend')==old['candidate_sha256']
    assert axis['samples']==audit['samples']==145
    assert axis['status']=='PASS actual blade axis' and axis['maximum_blade_vector_error']<2e-5
    assert axis['raw_hands_unchanged'] and not any(axis['upperarm_torso_maximum'].values())
    assert not audit['failures'] and not audit['original_asset_deficits']
    assert audit['status']=='FAIL equipped motion'
    assert audit['maximum_donor_ankle_target_error']>2e-5
    assert audit['maximum_half_frame_degrees']<15
    assert audit['maximum_mount_matrix_error']<2e-5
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
        status='FIXED-GRIP BODY TRIAL; EQUIPPED GATE FAIL; NOT EXPORTABLE',
        author_constraint='Keep the existing grip unchanged',author_accepted=False,
        candidate_sha256=CANDIDATE,source_sha256=build['source_sha256'],
        donor_sha256=build['donor_sha256'],action=[121,193],fps=30,source_duration_seconds=2.4,
        grip=dict(raw_wrist_and_fingers='UNCHANGED',physical_mount_and_socket='UNCHANGED',
                  original_assets='UNCHANGED',native_limits='UNCHANGED'),
        axis_state=axis['status'],blade_vector_error=axis['maximum_blade_vector_error'],
        source_arm_vector_difference=axis['maximum_arm_vector_difference'],
        contact_failures=0,upperarm_torso_maximum=axis['upperarm_torso_maximum'],
        maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
        maximum_mount_error=audit['maximum_mount_matrix_error'],
        equipped_state=audit['status'],ankle_error=audit['maximum_donor_ankle_target_error'],
        unchanged_ankle_gate=2e-5,recovery_world_error=audit['recovery_world_error'],
        regression=dict(old_actual_contact_failures=len(old['failures']),
                        old_actual_axis_degrees=old_axis['maximum_blade_axis_difference_degrees'],
                        boundary='Retained SHA-bound R29 native reports, not a new rerun or synthetic fixture'),
        visual_review=dict(sheets=sheets['outputs'],
                           coverage='All37 chronological phases in six native RGB sheets opened and inspected.',
                           observations=['Blade no longer crosses shield during windup in checked views.',
                                         'Native source anticipation and contact holds retained; timing verdict OPEN.',
                                         'Shield occludes portions of left arm; sampled actual geometry checked separately.'],
                           limitation='Self-review of sheets, not full-speed playback or independent review'),
        animation=animation,exportable=False,fresh_cloth=False,installed=False,
        evidence=[record(ROOT/name) for name in ('rigid_arm_probe.json','body_b/build.json',
            'body_b/audit_motion.json','body_b/audit_axis.json','body_b_proof/media.json',
            'body_b_sheets/sheets.json','body_b_console.log','body_b_audit_console.log',
            'body_b_axis_console.log','body_b_render_console.log')],
        open=['Existing ankle numerical gate','Author body/timing verdict',
              'Common-ready joins','Fresh cloak/mantle','Other shields/cosmetics',
              'Complete native bank/export/runtime/game QA'])
    Path(__file__).with_name('checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Artifact readbacks verified;',result['status'])


if __name__=='__main__':
    main()
