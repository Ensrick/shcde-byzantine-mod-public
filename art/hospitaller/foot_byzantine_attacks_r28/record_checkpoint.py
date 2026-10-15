"""Bind the actual source, native audit and reviewed output; never infer approval."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    build_path = a.root/'body_e/build.json'
    audit_path = a.root/'body_e/audit_motion.json'
    build, audit = [json.loads(p.read_text()) for p in (build_path,audit_path)]
    assert sha(build['candidate']) == build['candidate_sha256'] == audit['candidate_sha256']
    assert audit['status'] == 'PASS equipped motion' and not audit['failures'] and not audit['original_asset_deficits']
    assert audit['samples'] == 193 and audit['recovery_world_error'] == 0
    feet = {s:min(r['actual_feet'][s]['minimum_z'] for r in audit['rows']) for s in ('Right','Left')}
    assert all(z >= -.005 for z in feet.values())
    assert all(r['actual_feet'][s]['selected_vertices'] > 20 for r in audit['rows'] for s in feet)
    media_path = a.root/'body_e_dense_proof/media.json'
    media = json.loads(media_path.read_text())
    assert media['candidate_sha256'] == build['candidate_sha256'] and not media['author_accepted']
    for r in media['outputs']+media['animations']:
        assert sha(r['path']) == r['sha256']
    assert len(media['outputs']) == 49 and len(media['animations']) == 1
    diagnostic_path = a.root/'body_e_arms_proof/media.json'
    diagnostic = json.loads(diagnostic_path.read_text())
    assert diagnostic['candidate_sha256'] == build['candidate_sha256'] and len(diagnostic['outputs']) == 5
    for r in diagnostic['outputs']:
        assert sha(r['path']) == r['sha256']
    arm = [r['arm'] for r in build['samples'] if r['arm']]
    record = dict(state='PROPOSED complete body-motion audition; author verdict pending',
        previous_R27='AUTHOR REJECTED 2026-10-15: No good; preserve R27 source/media/cloth failures unchanged',
        candidate=build['candidate'], candidate_sha256=build['candidate_sha256'],
        source_sha256=build['source_sha256'],donor=build['donor_spec'], donor_sha256=build['donor_sha256'],
        rig_compatibility='Different rigs: source65/target78; not a direct action copy',
        receipts={str(p):sha(p) for p in (build_path,audit_path,media_path,diagnostic_path)},
        source_fidelity=dict(status='NOT an exact-motion fidelity pass',
            maximum_hand_target_projection_scene_units=max(r['projected_position_error'] for r in arm),
            mean_hand_target_projection_scene_units=sum(r['projected_position_error'] for r in arm)/len(arm),
            preserved='Complete source body phases and donor-derived core thrust blade axis; existing native grip/fingers/gear and bounds',
            differences='Adapted native arm path, original left forearm retained, 1.5x source duration and additional24-frame native return connector'),
        saved_checks=dict(samples=audit['samples'], half_frame_degrees=audit['maximum_half_frame_degrees'],
            mount_matrix_error=audit['maximum_mount_matrix_error'], ankle_target_error=audit['maximum_donor_ankle_target_error'],
            ready_return_error=audit['recovery_world_error'], original_asset_deficits=[], sampled_equipped_failures=[],
            minimum_actual_sole_z=feet,ground_review_tolerance_scene_units=.005),
        media=media['animations'],
        self_review=dict(type='Single-agent saved numerical and chronological image-sheet review; not independent review or full-speed playback',
            coverage='Complete source side/quarter sheets; target49 phases/six native RGB views plus unobstructed arm diagnostics',
            observations=['Preparation/step/body turn/thrust and guard recovery are visible.',
                'Shield occludes some left-arm phases in equipped views; unobstructed diagnostic supplied.',
                'Hand reach is substantially shortened from the donor; source holds/tempo and physical garment joins need further review.']),
        open=['Author body verdict','Closer source hand-path/technique fidelity','Attack cadence and holds','Fresh cloth and current-look fit',
            'Other shields/variants','Full action bank and joins','Sprites/runtime/install/game'],
        unchanged=['R26 run','R23 alert source','R11 gear and R16 colours','Native anatomical limits','Existing Byzantine donors'],
        scripts={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')})
    a.out.write_text(json.dumps(record,indent=2)+'\n')
    print('CHECKPOINT body audition only',build['candidate_sha256'],feet)


if __name__=='__main__':
    main()
