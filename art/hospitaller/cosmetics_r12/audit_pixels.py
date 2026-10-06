"""Re-read native tinted files independently of sheet composition."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('review', type=Path)
parser.add_argument('baseline', type=Path)
parser.add_argument('palette', type=Path)
parser.add_argument('report', type=Path)
args = parser.parse_args()
assert not args.report.exists()
palette = json.loads(args.palette.read_text())
checks = []
for folder in (args.review / 'matrix', args.review / 'details', args.review / 'riders'):
    for beauty_path in sorted(folder.glob('neutral_*.png')):
        name = beauty_path.stem.removeprefix('neutral_')
        b = np.array(Image.open(beauty_path).convert('RGBA'))
        m = np.array(Image.open(folder / ('mask_' + name + '.png')).convert('RGBA'))
        coverage = m[:, :, 0:1].astype(float) / 255
        for team, index in (('red', 1), ('blue', 2)):
            rgb = np.array(next(p['rgb'] for p in palette['colours'] if p['index'] == index))
            t = np.array(Image.open(folder / 'tinted' / (team + '_' + name + '.png')).convert('RGBA'))
            expected = np.rint(b[:, :, :3] * (1 + coverage * (rgb - 1))).astype(np.uint8)
            error = int(abs(expected.astype(int)-t[:, :, :3].astype(int)).max())
            alpha = int(abs(b[:, :, 3].astype(int)-t[:, :, 3].astype(int)).max())
            zero = int(abs(b[:, :, :3].astype(int)-t[:, :, :3].astype(int))[coverage[:, :, 0] == 0].max())
            pair = int(abs(b[:, :, 3].astype(int)-m[:, :, 3].astype(int)).max())
            assert error == alpha == zero == pair == 0
            checks.append(dict(view=name, team=team, formula_error=error, alpha_error=alpha,
                               zero_mask_rgb_error=zero, paired_alpha_error=pair))
assert len(checks) == 84

def median_team_red(beauty, mask, tinted):
    b, m, t = [np.array(Image.open(p).convert('RGBA')) for p in (beauty, mask, tinted)]
    selected = (m[:, :, 0] > 250) & (b[:, :, 3] > 250)
    assert selected.sum() > 500
    return float(np.median(t[:, :, 0][selected]))

old = args.baseline / 'red-a'
new = args.review / 'matrix'
before = median_team_red(old / 'render/neutral_construction_left.png', old / 'render/mask_construction_left.png', old / 'tinted/construction_left.png')
after = median_team_red(new / 'neutral_hospitaller_white_on_team_side.png', new / 'mask_hospitaller_white_on_team_side.png', new / 'tinted/red_hospitaller_white_on_team_side.png')
assert after > before
black = args.baseline / 'black-a/hospitaller_black_current_barding_r11.blend'
black_sha = hashlib.sha256(black.read_bytes()).hexdigest()
assert black_sha == '3d7d2e1fa54cd3354f732254514ee90e3f538d1ded62ed0a6edce24ae3fb2b19'
result = dict(state='PROPOSED', static_tinted_views=len(checks), checks=checks,
              red_side_team_pixel_median_before=before, red_side_team_pixel_median_after=after,
              brightness_limit='Pixel median over solid team regions, not calibrated perceptual brightness; resolutions differ.',
              black_source_unchanged_sha256=black_sha)
args.report.write_text(json.dumps(result, indent=2))
print(json.dumps({k:v for k,v in result.items() if k != 'checks'}), flush=True)
