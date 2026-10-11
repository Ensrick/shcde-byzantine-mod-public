"""Bind auxiliary region labels to the authoritative native tint mask.

The raw colored diagnostic pass is retained. It is not a second authority for
team red or alpha: changing the other emission channels can change its render
output. This operation takes only its G/B labels, never its R or matte.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import compose as colors
import reference as ref

HERE = Path(__file__).resolve().parent


def main():
    folders = [colors.P1 / f'Vanguard/native/{shape}/f{f}'
               for shape in ('kite', 'triangular') for f in range(8)]
    folders += [colors.P3 / f'IconBearer/raw/eagle/native{f}' for f in range(8)]
    rows = []
    for folder in folders:
        native, raw = folder / 'mask.png', folder / 'regions.png'
        a, b = [np.array(Image.open(p).convert('RGBA')) for p in (native, raw)]
        assert a.shape == b.shape
        delta = np.abs(a[:, :, 0].astype(int) - b[:, :, 0].astype(int))
        bound = b.copy()
        bound[:, :, 0] = a[:, :, 0]
        bound[:, :, 3] = a[:, :, 3]
        target = folder / 'regions_bound.png'
        Image.fromarray(bound).save(target)
        assert np.array_equal(bound[:, :, (0, 3)], a[:, :, (0, 3)])
        assert np.array_equal(bound[:, :, 1:3], b[:, :, 1:3])
        rows.append({'native_mask': str(native), 'raw_region_pass': str(raw),
                     'bound_regions': str(target), 'native_sha256': ref.sha(native),
                     'raw_sha256': ref.sha(raw), 'bound_sha256': ref.sha(target),
                     'raw_red_max_difference': int(delta.max()),
                     'raw_red_changed_opaque_pixels': int(((delta > 2) & (a[:, :, 3] >= 250)).sum()),
                     'raw_alpha_changed_pixels': int((a[:, :, 3] != b[:, :, 3]).sum())})
    report = {'status': '24 auxiliary region masks bound; native mask files unchanged',
              'contract': 'R and alpha exclusively from actual native mask; G/B exclusively from raw source region pass. Diagnostic only, never game cutaway.',
              'limit': 'Raw diagnostic Red differs from native Red. Active-output node selection did not resolve it; render/denoising cause is not established. Preserve raw evidence rather than claim identical render output.',
              'pairs': rows}
    for path in (HERE / 'region_binding.json', ref.OUT / 'region_binding.json'):
        path.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 24 diagnostic labels bound to exact authoritative native Red/alpha; raw passes retained.')


if __name__ == '__main__':
    main()
