"""Separate complete601-sample fold-viscosity consumer; mass diagnosis stays frozen."""
import argparse
from pathlib import Path
import json
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
OLDER = OWN.parent / 'pattern_native_force'
sys.path.insert(0, str(OLDER))
import compare_material_trials as c

BASE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1')
EXPECTED_PARENT_RAW = '37f6a074280a7e5defbe6e4663853af9e46f230e1b878f9b1875e79ca2c71b88'
EXPECTED_PARENT_SCENE = '48a17bb7d19b54ff79c5eed3bf10ffa7efc32eec2268e84d497da9a8f59befe0'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trial', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); assert not args.output.exists()
    # The exact older file digest is checked through its original frozen receipt;
    # no weakening/replacing of its production assertions is performed.
    previous = json.loads((OLDER / 'FREEZE.json').read_text())
    for p, expected in previous['owned_files'].items(): assert c.sha(p) == expected, ('Frozen descriptor changed', p)
    assert c.sha(c.INPUT) == c.EXPECTED[c.INPUT] and c.sha(c.SOURCE) == c.EXPECTED[c.SOURCE]
    assert c.sha(BASE / 'native_samples.npz') == EXPECTED_PARENT_RAW
    assert c.sha(BASE / 'Lord_R38_Tailored_Cape_Walk.blend') == EXPECTED_PARENT_SCENE
    paths = [c.INPUT, c.SOURCE, OLDER / 'FREEZE.json']
    for folder in [BASE, args.trial]:
        paths += [folder / n for n in ['native_samples.npz', 'build.json', 'setup.json', 'source_actor_phases.json']]
    before = {str(p): c.sha(p) for p in paths}
    data = c.read(c.INPUT)
    parent, setup0, build0, pins0 = c.load_native(BASE, 4 * 2.6825 / 1413, data)
    trial, setup1, build1, pins1 = c.load_native(args.trial, 4 * 2.6825 / 1413, data)
    assert c.sha(BASE / 'source_actor_phases.json') == c.sha(args.trial / 'source_actor_phases.json')
    assert np.isclose(setup0['profile']['bending_damping'], .02, atol=1e-9)
    assert np.isclose(setup1['profile']['bending_damping'], .002, atol=1e-9)
    for key in setup0['profile']:
        if key != 'bending_damping': assert setup0['profile'][key] == setup1['profile'][key], ('Unexpected material difference', key)
    for key in ['pins', 'vertices', 'warmup', 'final_step', 'binding_clock', 'wind', 'rest', 'colliders']:
        assert setup0[key] == setup1[key], ('Unexpected physical/input difference', key)
    windows = {'mass4_parent': c.descriptor(parent, setup0, data), 'fold002': c.descriptor(trial, setup1, data)}
    after = {str(p): c.sha(p) for p in paths}; assert before == after
    report = {'status': 'READ-ONLY SAME-CLOCK FOLD MATERIAL COMPARISON; VISUAL/CONTACT ACCEPTANCE OPEN',
        'recipe_sha256': c.sha(__file__), 'older_descriptor_sha256': c.sha(OLDER / 'compare_material_trials.py'),
        'input_before': before, 'input_after': after, 'raw_pin_world_errors_m': [pins0, pins1],
        'verified_only_profile_change': 'bending damping0.02 to0.002, both mass4',
        'original_actor_phase_record_exact': True, 'windows': windows,
        'parent_contact_scope': 'Five saved phases: zero body crossings; four local Solidify sheet/rim self pairs at330. Not continuous or121-frame clearance.',
        'limits': ['No native substep force or velocity readback; numerical/frame derivatives are descriptors only.',
                   'No new saved whole-state/material/contact proof or visual softness/weight/author verdict.',
                   'No native solve/source or raw writes, copies, filtering or synthetic loop closure.']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'receipt': str(args.output), 'sha256': c.sha(args.output),
        'final': {name: {'strain': w['480_600']['strain_absolute_p50_p95_p99_max'],
                         'fold_range': w['480_600']['angular_fold_range_degrees_p50_p95_p99_max'],
                         'boundary': w['480_600']['separate_endpoints']} for name, w in windows.items()}}, indent=2))


if __name__ == '__main__': main()
