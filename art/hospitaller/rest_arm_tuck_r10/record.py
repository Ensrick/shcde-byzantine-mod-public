"""A fail-closed static review receipt, not an author or animation approval."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def validate(fit,render,publish):
    assert fit['candidate_sha256'] == render['source_sha256'] == publish['candidate_sha256']
    assert fit['source_sha256'] == publish['before_source_sha256']
    for key in ('original_assets_preserved','original_constraints_IK_preserved',
                'other_mesh_matrices_preserved','fingers_and_left_chain_preserved',
                'native_right_collision_proxy_mounts_preserved'):
        assert fit[key], key
    assert fit['original_actions_preserved'] >= 105
    assert [row['frame'] for row in fit['static_samples']] == [1,60.5,135,269.5,270]
    assert len(fit['negative_tests']) == 2
    assert all(row['rejected'] and row['exact_rollback'] for row in fit['negative_tests'])
    assert fit['full_motion_checked'] is False
    for row in fit['static_samples']:
        contact = row['contacts']
        assert contact['mantle']['Right']['selection']['triangles'] > 0
        assert contact['mantle']['Left']['selection']['triangles'] > 0
        assert contact['right_forearm_torso']['forearm']['triangles'] > 0
        assert contact['right_forearm_torso']['torso']['triangles'] > 0
        assert contact['right_forearm_torso']['crossings'] == 0
        assert contact['mantle']['Right']['crossings'] == contact['mantle']['Left']['crossings'] == 0
        assert contact['mantle']['Foot R1 | body'] == contact['mantle']['Helmet'] == 0
        assert not any(v for counts in contact['sword'].values() for v in counts.values())
        assert set(row['shields']) == {'templar_heater','medieval_heater','crusader_kite','triangular_kite'}
        assert not any(v for counts in row['shields'].values() for v in counts.values())
        assert row['measured']['socket_gap'] < 2e-5
        assert row['measured']['wrist_bend'] <= 30
    assert render['static_only'] and render['modes']['arms'] == ['front','right','oblique']
    assert len(publish['published']) == 4
    assert publish['panels'] and all(p['margin'] >= 8 and p['alpha_identical'] and p['nonblank_pixels'] > 1000
                                    for p in publish['panels'])
    before,after = fit['baseline_positions'],fit['candidate_positions']
    assert abs(after['elbow'][0]-after['shoulder'][0]) < abs(before['elbow'][0]-before['shoulder'][0])-.025


def main():
    parser = argparse.ArgumentParser()
    for name in ('candidate','views','publish','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    fit_path,render_path,publish_path = args.candidate.with_name('fit.json'),args.views/'render.json',args.publish/'checks.json'
    fit,render,publish = [json.loads(p.read_text()) for p in (fit_path,render_path,publish_path)]
    validate(fit,render,publish)
    assert sha(args.candidate) == fit['candidate_sha256']
    assert sha(fit['source']) == fit['source_sha256']
    for row in publish['published']:
        assert sha(row['path']) == row['sha256']
    assert not args.out.exists()
    result = dict(issue='X-ORDERS-03',status='proposed static rest; author review pending',
        source=dict(path=fit['source'],sha256=fit['source_sha256']),
        candidate=dict(path=str(args.candidate),sha256=fit['candidate_sha256']),tuck_degrees=fit['tuck_degrees'],
        positions=dict(before=fit['baseline_positions'],after=fit['candidate_positions']),
        evidence=[dict(path=str(p),sha256=sha(p)) for p in (fit_path,render_path,publish_path)],
        protected_counts=fit['protected_counts'],original_actions_preserved=fit['original_actions_preserved'],
        checks='Five reopened static phases; four shields each; unchanged native limits; nonempty actual contacts; two rollback negatives; native-palette pixel checks.',
        downloads=publish['published'],open_debt=fit['open_debt'],full_motion_checked=False,
        deployment='No sprite, runtime, install, game or desktop changes.')
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print('STATIC RECEIPT PASS',str(args.out))


if __name__ == '__main__':
    main()
