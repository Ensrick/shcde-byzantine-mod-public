"""Inspect actual gear renders and make a review sheet; refuse empty images.

This only composites preview PNGs. Team masks are rendered from 3D materials,
and no production image or approved source scene is edited.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--input', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--additional',type=Path,action='append',default=[])
a = ap.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
keys = ['chevrons_white', 'chevrons_gold', 'diagonal_white', 'diagonal_gold',
        'cross_bs_gold', 'four_discs_gold', 'chi_rho_gold', 'flower_border', 'crescent_star']
rows = []
sheet = Image.new('RGB', (3*300, len(keys)*330), (37, 39, 43))
draw = ImageDraw.Draw(sheet)
for i, key in enumerate(keys):
    for j, view in enumerate(['front', 'quarter', 'edge']):
        files=[d/(key+'_'+view+'.png') for d in [a.input,*a.additional]
               if (d/(key+'_'+view+'.png')).exists()]
        assert len(files)<=1,('Ambiguous actual review source',key,view)
        if not files:
            draw.text((j*300+10, i*330+15), key+' / '+view+': NOT RENDERED', fill='white')
            continue
        p=files[0]
        m = p.with_name(key+'_'+view+'_m.png')
        beauty = Image.open(p).convert('RGBA')
        mask = Image.open(m).convert('RGBA')
        assert beauty.size == mask.size == (384, 512)
        bounds = beauty.getchannel('A').getbbox()
        assert bounds is not None, ('Empty actual native image', p)
        pixels = np.asarray(beauty).astype(np.float64)
        maskpixels = np.asarray(mask)
        amount = maskpixels[:, :, 0:1].astype(np.float64)/255
        assert np.any((maskpixels[:, :, 0] > 0) & (pixels[:, :, 3] > 0)), ('No team pixels', m)
        color = np.asarray([.800, .109, .219])[None, None, :]
        pixels[:, :, :3] *= 1-amount+amount*color
        result = Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
        assert result.getchannel('A').tobytes() == beauty.getchannel('A').tobytes()
        target = a.out/(key+'_'+view+'_red.png')
        result.save(target)
        thumb = result.copy(); thumb.thumbnail((260, 280))
        sheet.paste(thumb, (j*300+(300-thumb.width)//2, i*330+40), thumb)
        draw.text((j*300+10, i*330+10), key+' / '+view, fill='white')
        rows.append({'key': key, 'view': view, 'alphaBounds': bounds,
                     'beautySHA256': hashlib.sha256(p.read_bytes()).hexdigest(),
                     'maskSHA256': hashlib.sha256(m.read_bytes()).hexdigest(),
                     'previewSHA256': hashlib.sha256(target.read_bytes()).hexdigest()})
sheet.save(a.out/'triangular_shields_red.png')
(a.out/'inspection.json').write_text(json.dumps({
    'scope': 'Isolated gear only; not full actor/action or installed acceptance.',
    'actualViews': len(rows), 'expectedViews': 27,
    'complete': len(rows) == 27, 'palette': [.800, .109, .219], 'rows': rows}, indent=2)+'\n')
print(json.dumps({'actualViews': len(rows), 'expectedViews': 27, 'output': str(a.out)}))
