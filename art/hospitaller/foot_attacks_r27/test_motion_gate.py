"""The actual failed receipt must not be promoted by a surface-only PASS label."""
import argparse
import json
from motion_gate import complete_motion


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--failed-report', required=True)
    args = parser.parse_args()
    with open(args.failed_report) as stream:
        report = json.load(stream)
    assert report['status'] == 'PASS equipped motion' and not report['failures']
    actual = (report['maximum_half_frame_degrees'], report['maximum_mount_matrix_error'],
              report['maximum_planted_ankle_error'], report['recovery_world_error'])
    assert not complete_motion(report['original_asset_deficits'], report['failures'], *actual)
    assert complete_motion([], [], 1., 0., 0., 0.)
    for values in ((15., 0., 0., 0.), (1., 2e-5, 0., 0.), (1., 0., 2e-5, 0.),
                   (1., 0., 0., 2e-6), (float('nan'), 0., 0., 0.)):
        assert not complete_motion([], [], *values)
    assert not complete_motion(['asset drift'], [], 1., 0., 0., 0.)
    assert not complete_motion([], ['contact'], 1., 0., 0., 0.)
    print('PASS: actual failed receipt rejected; finite, boundary, asset and contact cases guarded. No motion/geometry approval.')


if __name__ == '__main__':
    main()
