"""Read-only checks of final native tint and matched R10 silhouettes."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

scratch, baseline, report = map(Path, sys.argv[1:4])
assert not report.exists()
results = []
for team in ('black', 'red'):
    folder = scratch / (team + '-a')
    rgb = np.array(json.loads((folder / 'build_receipt.json').read_text())['native_rgb'])
    views = []
    for path in sorted((folder / 'tinted').glob('*.png')):
        beauty = np.array(Image.open(folder / 'render' / ('neutral_' + path.name)).convert('RGBA'))
        mask = np.array(Image.open(folder / 'render' / ('mask_' + path.name)).convert('RGBA'))
        result = np.array(Image.open(path).convert('RGBA'))
        coverage = mask[:, :, 0:1].astype(float) / 255
        expected = np.rint(beauty[:, :, :3] * (1 + coverage * (rgb - 1))).astype(np.uint8)
        assert np.array_equal(result[:, :, :3], expected)
        assert np.array_equal(result[:, :, 3], beauty[:, :, 3])
        assert np.array_equal(result[:, :, :3][coverage[:, :, 0] == 0], beauty[:, :, :3][coverage[:, :, 0] == 0])
        source = baseline / 'templar-c' / 'render' / path.name
        previous_alpha_delta = None
        if source.exists():
            before = np.array(Image.open(source).convert('RGBA'))
            assert before.shape == result.shape
            previous_alpha_delta = int(np.abs(before[:, :, 3].astype(int) - result[:, :, 3].astype(int)).max())
        else:
            assert path.stem == 'mounted_close'
        views.append({'view': path.stem, 'native_formula_rgb_delta': 0, 'tint_alpha_delta': 0,
                      'zero_mask_rgb_delta': 0, 'matched_R10_alpha_max_delta': previous_alpha_delta})
    assert len(views) == 9
    results.append({'team': team, 'views': views})
report.write_text(json.dumps({'state': 'PROPOSED', 'checks': results,
                             'coverage': 'Nine final tint views per team; eight matched R10 cameras and one new detail view'}, indent=2))
print(json.dumps(results), flush=True)
