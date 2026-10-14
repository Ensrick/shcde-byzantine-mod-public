"""Actual measured source axes reproduce the world/local grip-mapping defect."""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_chop import grip_frame, Matrix, Quaternion, Vector, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--sha', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.reference) == args.sha
    data = json.loads(args.reference.read_text())
    first = data['source'][0]
    slot0 = Matrix(first['slot']).to_quaternion()
    hand0 = Matrix(data['target']['hand']).to_quaternion()
    native_axis = Vector(data['target']['hand_local_axis'])
    local, alignment = grip_frame(slot0, Vector(first['slot_local_axis']), hand0, native_axis)
    start_error = math.degrees((slot0 @ Quaternion() @ local).rotation_difference(hand0).angle)
    assert min(start_error, 360 - start_error) < .001
    old_alignment = Vector(first['blade_axis']).rotation_difference(Vector(data['target']['blade_axis']))
    errors, old_errors = [], []
    for row in data['source']:
        slot = Matrix(row['slot']).to_quaternion()
        expected = Vector(row['blade_axis'])
        actual = (slot @ alignment @ local) @ native_axis
        old = (old_alignment.inverted() @ slot @ slot0.inverted() @ hand0) @ native_axis
        errors.append((actual - expected).length)
        old_errors.append((old - expected).length)
    assert max(errors) < 1e-5
    assert max(old_errors) > .1, 'Old world-frame defect was not reproduced'
    result = dict(status='PASS actual measured grip-frame regression', samples=len(errors),
                  reference_sha256=args.sha, start_orientation_error_degrees=start_error,
                  maximum_axis_error=max(errors), old_world_frame_maximum_axis_error=max(old_errors),
                  limitation='Production calibration math only; not native joint, contact or appearance proof.')
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(result, flush=True)


if __name__ == '__main__':
    main()
