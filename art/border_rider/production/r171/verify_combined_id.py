"""Read back the two-pass native ID probe against frozen original RGB masks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from coat_finish import BASE, HERE, read_rgba


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path)
    args = parser.parse_args()
    trial = args.probe.resolve()
    if not trial.is_relative_to((HERE / '_work').resolve()) or trial.name != 'combined_id':
        parser.error('Expected an owned combined_id diagnostic directory')
    origin = BASE / '_work/raw/moving_aim_0'
    reference_data = (origin / 'frames.json').read_bytes()
    reference = json.loads(reference_data)
    tested = json.loads((trial / 'frames.json').read_bytes())
    assert not tested['complete'] and tested['action'] == reference['action'] == 'moving_aim_0'
    for field in ('input_sha256', 'inputs_sha256', 'camera', 'lighting', 'lower_objects', 'upper_objects'):
        assert tested[field] == reference[field], field
    frames = tested['frames']
    assert len(frames) == 8 and {f['key'] for f in frames} == {f'000_{i}' for i in range(8)}
    expected = {f['key']: f for f in reference['frames']}
    size = tuple(tested['camera']['canvas'])
    results = []
    for frame in frames:
        key = frame['key']
        old = expected[key]
        for field in ('seat_anchor_px', 'source_frame', 'target_facing', 'slot'):
            assert old[field] == frame[field], (key, field)
        for layer in ('lower_id', 'upper_id'):
            before = old['images'][layer]
            after = frame['images'][layer]
            a = np.asarray(read_rgba(origin, before['path'], before['sha256'], size))
            b = np.asarray(read_rgba(trial, after['path'], after['sha256'], size))
            changed = int(((a[:, :, 0] != b[:, :, 0]) | (a[:, :, 3] != b[:, :, 3])).sum())
            opaque = b[:, :, 3] > 32
            upper = (b[:, :, 1] > 128) & (b[:, :, 2] < 64) & opaque
            lower = (b[:, :, 2] > 128) & (b[:, :, 1] < 64) & opaque
            results.append(dict(frame=key, layer=layer, changed_team_or_alpha_pixels=changed,
                                upper_class_pixels=int(upper.sum()), lower_class_pixels=int(lower.sum())))
    passed = all(r['changed_team_or_alpha_pixels'] == 0 and
                 (r['upper_class_pixels'] == 0 and r['lower_class_pixels'] > 0
                  if r['layer'] == 'lower_id' else r['upper_class_pixels'] > 0 and r['lower_class_pixels'] == 0)
                 for r in results)
    receipt = dict(probe_passed=passed, four_channel_frames=16,
                   reference_receipt_sha256=sha256(reference_data).hexdigest(), observations=results,
                   full_action_verified=False, ready_for_install=False)
    (trial.parent / 'COMBINED_ID_VERIFICATION.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'observations'}, indent=2))
    if not passed:
        raise SystemExit('Combined render changed team/alpha pixels or layer classification')


if __name__ == '__main__':
    main()
