"""Retain the original wear under darker team paint and fixed gold emblems."""
import sys

import numpy as np
from PIL import Image

from common import *

sys.path.insert(0,str(VAR/'shield_patterns'))
import make_textures as original

folder = WORK/'textures'
folder.mkdir(exist_ok=False)
original.PATTERNS = PATTERNS
tone, roughness = original.wood_grain()
records = {}
previous_red = original.field_rgb('red').tolist()
fields = {'red':(141,27,36),'blue':original.field_rgb('blue'),'neutral':(166,166,166)}
original.field_rgb = lambda team: np.asarray(fields[team],dtype=np.float32)
for pattern, icon in PATTERNS.items():
    records[pattern] = {'icon':icon,'source_sha256':sha(original.ICONS/f'{icon}.png')}
    for team in ('red','blue','neutral'):
        # Reuse the measured RGB grain, alpha and roughness in the Varangian recipe.
        result, mask, rough = original.paint(pattern,team,tone,roughness)
        result.save(folder/f'{pattern}_{team}.png')
        if team == 'neutral':
            mask.save(folder/f'{pattern}_team_mask.png')
            rough.save(folder/f'{pattern}_roughness.png')
    alpha = np.array(Image.open(original.ICONS/f'{icon}.png').convert('RGBA'))[:,:,3]
    mask = np.asarray(mask)
    assert (mask[alpha==0]==255).all() and mask[alpha==255].mean()<24
    records[pattern]['mask_sha256'] = sha(folder/f'{pattern}_team_mask.png')
write('texture_receipt.json',dict(patterns=records,red_field_srgb=[141,27,36],
      original_red_field_srgb=previous_red,wood_source_sha256=sha(original.SOURCE)))
