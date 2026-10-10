"""Fail-closed receipt gate; static measurements do not certify author acceptance."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def validate(fit,render,publish):
    assert fit['candidate_sha256']==render['source_sha256']==publish['candidate_sha256']
    assert fit['source_sha256']==publish['before_source_sha256']
    assert fit['heater_1_unchanged'] and fit['fingers_left_chain_unchanged']
    assert fit['width_thickness_and_grip_unchanged'] and fit['original_constraints_IK_preserved']
    assert fit['original_actions_preserved']==106
    blade = fit['blade']
    assert blade['factor']==.9 and blade['transverse_coordinates_exact'] and blade['root_fixed']
    assert abs(blade['after_length']/blade['before_length']-.9)<1e-6
    assert set(fit['shields'])=={'medieval_heater','crusader_kite','triangular_kite'}
    for shape in fit['shields'].values():
        assert shape['factor']==1.15 and shape['ground_gap']>.3
        assert len(shape['connectors'])==4 and not any(shape['history'][-1]['contacts'].values())
    assert [r['frame'] for r in fit['static_samples']]==[1,60.5,135,269.5,270]
    for row in fit['static_samples']:
        c = row['contacts']
        for side in ('Right','Left'):
            assert c['mantle'][side]['selection']['triangles']>0
            assert c['mantle'][side]['crossings']==0
        assert c['mantle']['Foot R1 | body']==c['mantle']['Helmet']==0
        assert not any(v for d in c['sword'].values() for v in d.values())
        assert c['right_forearm_torso']['forearm']['triangles']>0
        assert c['right_forearm_torso']['torso']['triangles']>0
        assert c['right_forearm_torso']['crossings']==0
        assert set(row['shields'])=={'templar_heater','medieval_heater','crusader_kite','triangular_kite'}
        assert not any(v for d in row['shields'].values() for v in d.values())
        assert row['guard']['wrist_bend']<=30 and abs(row['guard']['wrist_twist'])<=15
        assert row['guard']['socket_gap']<2e-5 and row['sword_mount_error']<2e-5
        assert row['protected_matrix_error']<1e-5
    before,after = fit['before_positions'],fit['after_positions']
    assert max(abs(after[n][i]-before[n][i]) for n in before for i in range(3))<1e-5
    assert fit['arm_tuck_status'].startswith('unfinished;')
    assert len(fit['negative_tests'])==2
    assert all(r['rejected'] and r['exact_rollback'] for r in fit['negative_tests'])
    assert not any(fit['changed_source_assets'][k] for k in ('materials','images','rig'))
    intended = {'Foot R6 | Blade_low'} | {f'R9 support | {shape} | {role} {i}'
        for shape in ('medieval_heater','crusader_kite','triangular_kite') for role in ('Handle','Strap') for i in (0,1)}
    assert set(fit['changed_source_assets']['meshes'])==intended
    assert fit['cape_fit']['changed'] is False and fit['cape_fit']['source_cloak_preserved']
    assert fit['full_motion_checked'] is False and render['static_only']
    assert len(publish['published'])==7 and len(publish['panels'])==33
    assert all(p['margin']>=8 and p['alpha_identical'] and p['nonblank_pixels']>1000 for p in publish['panels'])


def main():
    parser = argparse.ArgumentParser()
    for name in ('candidate','views','publish','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    paths = (args.candidate.with_name('fit.json'),args.views/'render.json',args.publish/'checks.json')
    fit,render,publish = [json.loads(p.read_text()) for p in paths]
    validate(fit,render,publish)
    assert sha(args.candidate)==fit['candidate_sha256'] and sha(fit['source'])==fit['source_sha256']
    for row in publish['published']:
        assert sha(row['path'])==row['sha256']
    assert not args.out.exists()
    result = dict(issue='X-ORDERS-03',status='proposed static equipment; extra arm tuck unfinished; author review pending',
        source=dict(path=fit['source'],sha256=fit['source_sha256']),
        candidate=dict(path=str(args.candidate),sha256=fit['candidate_sha256']),blade=fit['blade'],
        shield_factor=1.15,tuck_degrees=fit['tuck_degrees'],forearm_delta_degrees=fit['forearm_delta_degrees'],
        upper_rotation_quaternion=fit['upper_rotation_quaternion'],
        cape_fit=fit['cape_fit'],
        arm_tuck_status=fit['arm_tuck_status'],
        positions=dict(before=fit['before_positions'],after=fit['after_positions']),
        evidence=[dict(path=str(p),sha256=sha(p)) for p in paths],downloads=publish['published'],
        protected_counts=fit['protected_counts'],original_actions_preserved=fit['original_actions_preserved'],
        intended_mesh_changes=fit['changed_source_assets']['meshes'],full_motion_checked=False,
        open_debt=fit['open_debt'],deployment='No sprites, runtime, install, game or desktop changes.')
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print('STATIC RECEIPT PASS',str(args.out))


if __name__ == '__main__':
    main()
