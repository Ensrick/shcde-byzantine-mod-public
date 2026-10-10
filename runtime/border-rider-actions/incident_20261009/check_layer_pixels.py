"""Pixel regression for the reproduced duplicated rider, with no game launch.

The baseline and candidate renders share source frame, camera and materials.
Independent semantic passes label upper geometry red and lower geometry blue.
No red surface may appear in a lower export. This does not certify all playback.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[3]
O = Path(__file__).resolve().parent
W = R / 'runtime/border-rider-actions/_work/incident_20261009_capture'
B = W / 'export_visibility_probe/moving_aim_0'
C = W / 'export_visibility_corrected/moving_aim_0'

def rgba(path):
    return np.array(Image.open(path).convert('RGBA'))

rows = []
for facing in (1, 5):
    key = f'016_{facing}'
    old = rgba(B / (key + '_lower.png'))
    new = rgba(C / (key + '_lower.png'))
    old_labels = rgba(B / (key + '_lower_classification.png'))
    new_labels = rgba(C / (key + '_lower_classification.png'))
    def red_pixels(labels):
        return int(((labels[:,:,0]>128)&(labels[:,:,2]<64)&(labels[:,:,3]>32)).sum())
    old_leak = red_pixels(old_labels)
    new_leak = red_pixels(new_labels)
    assert old_leak > 150, 'Old production exporter did not reproduce this defect'
    assert new_leak == 0, 'Corrected lower layer still contains rider pixels'
    rows.append(dict(facing=facing, detection='independent red-upper/blue-lower emission classification; all image pixels',
                     baseline_duplicate_pixels=old_leak, candidate_duplicate_pixels=new_leak))

# Deliberately compare distinct gait/shot phases. A same-phase composite concealed
# the original duplicate. Keep the unchanged source size and common ground pivot.
canvas = Image.new('RGB', (1536, 768), '#303238')
draw = ImageDraw.Draw(canvas)
for y, facing in enumerate((1, 5)):
    old = Image.open(B / f'016_{facing}_lower.png').convert('RGBA')
    new = Image.open(C / f'016_{facing}_lower.png').convert('RGBA')
    shot = Image.open(C / f'000_{facing}_upper.png').convert('RGBA')
    panels = (old, new, Image.alpha_composite(old, shot), Image.alpha_composite(new, shot))
    labels = ('OLD lower: duplicate rider', 'CORRECTED lower: horse/legs',
              'OLD: gait16 + shot0', 'CORRECTED: gait16 + shot0')
    for x, (panel, label) in enumerate(zip(panels, labels)):
        canvas.paste(panel, (x*384, y*384), panel)
        draw.text((x*384+8, y*384+8), label, fill='white')
canvas.save(O / 'layer-isolation-correction.png')
report = dict(schema='border-rider-layer-pixel-regression/1',
              scope='moving aim0, phase16, horse facings1/5; independent phase0 composition',
              baseline='RED: duplicated rider pixels reproduced', candidate='GREEN',
              rows=rows, source_geometry_changed=False, installed=False,
              remaining='complete bank/facings and runtime playback; spear clearance; variants; gameplay')
(O / 'layer-pixel-regression.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
