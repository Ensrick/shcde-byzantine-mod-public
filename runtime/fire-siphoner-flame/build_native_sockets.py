"""Embed firing sockets from the installed/reviewed sprite export; no image edits."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'runtime/preview/out/identity_units/FireSiphoner/siphon_attachments.json'
DEST = ROOT / 'runtime/units/assets/fire_siphoner_sockets.tsv'
SOURCE_SHA = '9b760635e9e50b3148bd98bf1c490eaa6b59baeb7c7565e721b35342a63967fa'

def content():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Nozzle metadata changed: review atlas/socket compatibility before regenerating.'
    data = json.loads(raw)
    assert data['identity'] == 'byzantine:fire_siphoner' and data['separate_effect']
    assert not data['fire_baked_into_sprites']
    assert len(data['frames']) == 3496
    lines = ['# Generated from runtime/preview/out/identity_units/FireSiphoner/siphon_attachments.json; source SHA-256 '+SOURCE_SHA,
             '# slot\talt\tx\ty\taxis_x\taxis_y\taim_held']
    keys = set()
    for frame in data['frames']:
        if frame['block'] not in ('aim', 'private_aim_low', 'private_aim_high'):
            continue
        key = (frame['slot'], frame['alt'])
        assert key not in keys
        keys.add(key)
        values = [frame['slot'], int(frame['alt']), *frame['offset_sprite_units'],
                  *frame['axis_screen'], int(frame['aim_held'])]
        lines.append('\t'.join(map(str, values)))
    assert len(keys) == 768
    for first in (384, 2856, 3112):
        assert all((first+8*phase+facing, False) in keys for phase in range(32) for facing in range(8))
    return '\n'.join(lines)+'\n'

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    expected = content()
    if args.check:
        assert DEST.read_text(encoding='utf-8') == expected, 'Embedded socket table differs from approved export.'
    else:
        DEST.write_text(expected, encoding='utf-8', newline='\n')
    print('PASS: 768 exact displayed-slot firing sockets, all eight facings, three aim banks; pinned export.')
