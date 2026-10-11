"""Measure frozen stock Archer/Spearman team pixels, without touching the game."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path('C:/CodexArtReviews/team_color_standard_r3')
NATIVE = OUT / 'current_native'
PALETTE_PATH = ROOT / 'art/sentinel/review/team_depth_r65/native_palette.json'
PALETTE = {i['index']: i['rgb'] for i in json.loads(PALETTE_PATH.read_text())['colours']}
NAMES = dict(zip(range(1, 9), ('red', 'blue', 'orange', 'yellow', 'purple', 'black', 'light_blue', 'green')))
LUMA = np.array((.2126, .7152, .0722))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def shader(beauty, mask, index):
    result = beauty.copy()
    m = mask[:, :, :1].astype(float) / 255
    result[:, :, :3] = np.rint(beauty[:, :, :3] * (1 - m + m * PALETTE[index])).astype(np.uint8)
    return result


def stats(pairs, region_channel=None):
    colors = {i: [] for i in range(1, 9)}
    neutral = []
    coverage = []
    hashes = {}
    for pair in pairs:
        cp, mp = pair[:2]
        c, m = [np.array(Image.open(p).convert('RGBA')) for p in (cp, mp)]
        # Solid, strongly team-marked pixels. Keep the actual native mask in
        # the shader; do not pretend partly marked pixels are fully marked.
        sel = (c[:, :, 3] >= 250) & (m[:, :, 0] >= 230)
        if region_channel is not None:
            rp = pair[2] if len(pair) == 3 else mp
            region = np.array(Image.open(rp).convert('RGBA'))
            assert region.shape == c.shape
            sel &= region[:, :, region_channel] >= 230
            hashes[str(rp)] = sha(rp)
        if not sel.any():
            coverage.append(0)
            continue
        coverage.append(int(sel.sum()))
        neutral.append(c[:, :, :3][sel] @ LUMA)
        for i in colors:
            colors[i].append(shader(c, m, i)[:, :, :3][sel] @ LUMA)
        for p in (cp, mp):
            hashes[str(p)] = sha(p)
    assert neutral, 'No solid semantic team-region pixels in any supplied view'
    return {'neutral_median': float(np.median(np.concatenate(neutral))),
            'neutral_p10_p90': np.percentile(np.concatenate(neutral), (10, 90)).tolist(),
            'team_medians': {NAMES[i]: float(np.median(np.concatenate(a))) for i, a in colors.items()},
            'solid_team_pixels_per_view': coverage, 'inputs': hashes}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    units = {}
    all_pairs = []
    for unit in ('archer', 'spearman'):
        pairs = [(NATIVE / f'body_{unit}-{f}.png', NATIVE / f'body_{unit}-{f}_m.png') for f in range(8)]
        units[unit] = stats(pairs)
        all_pairs += pairs
    combined = stats(all_pairs)
    report = {'status': 'Read-only extracted stock references; no game mutation',
              'selection': 'alpha>=250 AND maskR>=230; actual mask retained for shader',
              'palette_path': str(PALETTE_PATH), 'palette_sha256': sha(PALETTE_PATH),
              'shader': 'encoded RGB * ((1-maskR/255) + maskR/255 * native resolved team RGB)',
              'units': units, 'combined': combined}
    (HERE / 'reference.json').write_text(json.dumps(report, indent=2) + '\n')
    (OUT / 'reference.json').write_text(json.dumps(report, indent=2) + '\n')
    for name, row in {**units, 'combined': combined}.items():
        print(name, 'neutral', round(row['neutral_median'], 2), 'range', [round(v, 2) for v in row['neutral_p10_p90']],
              'teams', {k: round(v, 1) for k, v in row['team_medians'].items()})


if __name__ == '__main__':
    main()
