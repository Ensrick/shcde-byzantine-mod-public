"""Median team luma after the game's TeamColour multiply: Icon Bearer raw frames vs the vanilla Archer (system Python).

Method as art/hoplite/sprites/candidates/archer_colour: Rec.709 luma of sRGB bytes, alpha >= 250, mask red >= 128,
palette from spriteLoader.defaultColours, multiply colour x ((1 - m) + m x palette), m = mask red x strength / 255.
  py -3 team_luma_r96.py <raw block dir> <key glob> [strength]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'runtime/preview/tools'))
from preview_hoplite_team_colour import PALETTE  # noqa: E402
NATIVE = Path('C:/Users/danjo/source/repos/ranger-sprite-prototype/output/color-detail-review/native-military')
TEAMS = {'red': 1, 'blue': 2, 'yellow': 4, 'green': 8, 'grey/black': 6}
Y = np.array([0.2126, 0.7152, 0.0722])


def pairs_ours(folder, pattern):
    for c in sorted(Path(folder).glob(pattern)):
        if c.name.endswith('_m.png'):
            continue
        yield c, c.with_name(c.stem + '_raw_m.png') if c.with_name(c.stem + '_raw_m.png').exists() else c.with_name(c.stem + '_m.png')


def stats(pairs, strength):
    base, out = [], {t: [] for t in TEAMS}
    for cp, mp in pairs:
        c = np.asarray(Image.open(cp).convert('RGBA'), float)
        m = np.asarray(Image.open(mp).convert('RGBA'), float)
        sel = (c[..., 3] >= 250) & (m[..., 0] >= 128)
        rgb, r = c[sel][:, :3], np.rint(m[sel][:, 0:1] * strength) / 255.0
        base.append(rgb @ Y)
        for t, i in TEAMS.items():
            out[t].append(np.rint(rgb * ((1 - r) + r * np.array(PALETTE[i]))) @ Y)
    return float(np.median(np.concatenate(base))), {t: round(float(np.median(np.concatenate(v))), 1) for t, v in out.items()}


if __name__ == '__main__':
    folder, pattern = sys.argv[1], sys.argv[2]
    s = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    archer = [(NATIVE / f'body_archer-{f}.png', NATIVE / f'body_archer-{f}_m.png') for f in range(8)]
    for name, pr, st in (('vanilla archer', archer, 1.0), ('Icon Bearer', list(pairs_ours(folder, pattern)), s)):
        b, t = stats(pr, st)
        print(f'{name:15s} team base luma {b:6.1f}  after shader {t}')
