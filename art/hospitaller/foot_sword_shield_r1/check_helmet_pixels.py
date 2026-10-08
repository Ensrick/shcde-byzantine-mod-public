"""Bounded black-helmet regression on actual projected mesh interiors."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('render', type=Path)
p.add_argument('--images', type=Path)
a = p.parse_args()
r = json.loads((a.render / 'render.json').read_text())
images = a.images or a.render
rows = []
for sample in r['helmet_bounds']:
    rgba = np.array(Image.open(images / f"neutral_{sample['view']}_{sample['frame']:03d}.png").convert('RGBA'))
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = np.array(sample['bounds']) * (w, h, w, h)
    dx, dy = (x1 - x0) * .2, (y1 - y0) * .2
    interior = rgba[int(np.ceil(y0 + dy)):int(np.floor(y1 - dy)),
                    int(np.ceil(x0 + dx)):int(np.floor(x1 - dx))]
    pixels = interior[interior[:, :, 3] > 200, :3]
    assert len(pixels) >= 15, (sample, len(pixels))
    luminance = pixels @ np.array((.2126, .7152, .0722))
    rows.append(dict(view=sample['view'], frame=sample['frame'], pixels=len(pixels),
                     mean_luminance=float(luminance.mean()), passed=bool(luminance.mean() > 15)))
report = dict(candidate_sha256=r['candidate_sha256'], samples=rows,
              passed=all(s['passed'] for s in rows),
              failed_frames=sorted({s['frame'] for s in rows if not s['passed']}),
              scope='Black neutral helmet regression only, not a universal metal/shading approval')
(images / 'helmet_pixels.json').write_text(json.dumps(report, indent=2))
print(json.dumps({k: v for k, v in report.items() if k != 'samples'}))
assert report['passed'], report['failed_frames']
