"""Read the measured greeting tables; no Blender, game launch or source mutation."""
from pathlib import Path
import hashlib
import json

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
SOURCE = REPO / 'art/lord/NATIVE_REQUIREMENTS_SURVEY_2026-10-02.json'


def manifest():
    data = json.loads(SOURCE.read_text(encoding='utf-8-sig'))
    rows = {}
    for i in range(5):
        key = f'greet_{i}'
        row = data['tables'][key]
        order = row['phase_order']
        assert len(order) == row['entries'] and order
        assert set(order) <= set(range(1, 49))
        assert row['delay'] == 3
        seconds = len(order) * (row['delay'] + 1) / 40
        assert abs(seconds - row['duration_seconds_at_40Hz']) < 1e-10
        rows[key] = {
            'order': order,
            'entries': len(order),
            'updates_per_entry': 4,
            'entry_seconds': .1,
            'seconds_at_default_40Hz': seconds,
            'preview_fps': 30,
            'preview_repeat_frames_per_entry': 3,
            'native_return_phase': 1,
            'review_join_pairs': sorted(set(zip(order, order[1:] + [1])))
        }
    return {
        'source': str(SOURCE),
        'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'scope': 'Measured native48-pose greeting tables only; no live cadence trace or animation acceptance.',
        'phase_count': 48,
        'native_slots': [256, 639],
        'facings': 8,
        'tables': rows,
        'source_donor_seconds': 88 / 30,
        'source_donor_action': 'Quaternius UAL1 Idle_Talking_Loop',
        'timing_policy': 'Do not mistake the donor2.933s source or48pose forward bank for all five native playback orders. Final review must explicitly display each native entry/hold/reverse section.',
        'author_acceptance': 'pending'
    }


if __name__ == '__main__':
    result = manifest()
    destination = OWN / 'NATIVE_TIMING.json'
    assert not destination.exists(), 'Keep existing timing receipt immutable'
    with destination.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(destination)
