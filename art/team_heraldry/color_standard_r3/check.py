"""Region-specific color regression on the actual source preview images.

Numeric guidance never grants author approval. The native alpha/tint tests
cover these source poses, not an installed complete animation bank.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image

import compose as colors
import reference as ref

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('paired_alpha', ROOT / 'runtime/team-heraldry/pair_white_atlas.py')
paired = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paired)


def arrays(path):
    return np.array(Image.open(path).convert('RGBA'))


def native(unit, facing, shape=None):
    if unit == 'Hoplite':
        folder = colors.P1 / 'Hoplite/raw/chi_rho/native'
        name = f'p22_f{facing}'
        return folder / 'gold' / (name + '.png'), folder / 'white' / (name + '.png'), folder / 'gold' / (name + '_raw_m.png'), folder / 'gold' / (name + '_raw_m.png')
    if unit == 'Sentinel':
        folder = colors.P4 / f'Sentinel/raw/chi_rho/native{facing}'
        region = folder / 'mask.png'
    elif unit == 'Vanguard':
        folder = colors.P1 / f'Vanguard/native/{shape}/f{facing}'
        region = folder / 'regions_bound.png'
    else:
        folder = colors.P3 / f'IconBearer/raw/eagle/native{facing}'
        region = folder / 'regions_bound.png'
    return folder / 'gold.png', folder / 'white.png', folder / 'mask.png', region


def main():
    standard = json.loads((HERE / 'standard.json').read_text())
    center = json.loads((HERE / 'reference.json').read_text())['combined']['neutral_median']
    low, high = [center * value for value in standard['canonical_neutral_range_factor']]
    cases = [('Hoplite shield', 'Hoplite', None, 3, 1, 'lower'),
             ('Sentinel shield', 'Sentinel', None, 6, 1, 'higher'),
             ('Vanguard kite', 'Vanguard', 'kite', 3, 1, 'higher'),
             ('Vanguard triangular', 'Vanguard', 'triangular', 3, 1, 'lower'),
             ('Icon Bearer cloth', 'IconBearer', None, 3, 2, 'higher'),
             ('Icon Bearer banner', 'IconBearer', None, 3, 1, 'higher')]
    rows = []
    for label, unit, shape, facing, region_channel, direction in cases:
        now = native(unit, facing, shape)
        view = 'native6' if unit == 'Sentinel' else 'native3' if unit == 'IconBearer' else 'native'
        old = colors.before_sources(unit, view, shape)
        before = ref.stats([(old[0], old[2], now[3])], region_channel)
        after = ref.stats([(now[0], now[2], now[3])], region_channel)
        all_views = ref.stats([(a, m, r) for a, _, m, r in (native(unit, f, shape) for f in range(8))], region_channel)
        b, a = before['neutral_median'], after['neutral_median']
        in_range = low <= a <= high
        direction_ok = a < b if direction == 'lower' else a > b
        aggregate_low, aggregate_high = [center * value for value in standard['all_facings_neutral_range_factor']]
        aggregate_ok = aggregate_low <= all_views['neutral_median'] <= aggregate_high
        assert in_range, (label, a, (low, high))
        assert direction_ok, (label, direction, b, a)
        assert aggregate_ok, (label, 'eight-facing range', all_views['neutral_median'], (aggregate_low, aggregate_high))
        rows.append({'region': label, 'canonical_facing': facing, 'semantic_channel': region_channel,
                     'before': before, 'after': after, 'all_eight_facings': all_views,
                     'desired_direction': direction, 'direction_pass': direction_ok,
                     'canonical_reference_range_pass': in_range,
                     'all_eight_facings_reference_range_pass': aggregate_ok,
                     'baseline_within_numeric_guidance': low <= b <= high})
        print(label, 'before', round(b, 1), 'after', round(a, 1), '8-facing', round(all_views['neutral_median'], 1), 'PASS')
    matte_rows = []
    for unit, shape in [('Hoplite', None), ('Sentinel', None), ('Vanguard', 'kite'), ('Vanguard', 'triangular'), ('IconBearer', None)]:
        for f in range(8):
            normal, white, mask, region = native(unit, f, shape)
            a, b = arrays(normal), arrays(white)
            protected, matte = paired.freeze_matte(a, b)
            assert np.array_equal(protected[:, :, 3], a[:, :, 3])
            if unit != 'Hoplite':
                assert np.array_equal(arrays(mask)[:, :, (0, 3)], arrays(region)[:, :, (0, 3)]), (unit, shape, f, 'diagnostic must use authoritative team R and matte')
            matte_rows.append({'unit': unit, 'shape': shape, 'facing': f, **matte,
                               'normal_sha256': ref.sha(normal), 'white_sha256': ref.sha(white), 'mask_sha256': ref.sha(mask), 'regions_sha256': ref.sha(region)})
    report = {'status': 'Source calibration regression PASS; author visual verdict pending; not full animation export/install',
              'reference_target': center, 'canonical_reference_range': [low, high],
              'limits': 'Actual named regions/poses and eight facings. Guidance is not an acceptance verdict. Unchanged Vanguard clothing belongs to its current owner.',
              'regions': rows, 'paired_native_mattes': matte_rows,
              'native_reference_sha256': ref.sha(HERE / 'reference.json'),
              'current_native_extraction_sha256': ref.sha(HERE / 'native_extraction.json')}
    report['region_binding_sha256'] = ref.sha(HERE / 'region_binding.json')
    (HERE / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
    (ref.OUT / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 6 named regions, author-requested directions, 8 native facings each; 40 paired native mattes.')


if __name__ == '__main__':
    main()
