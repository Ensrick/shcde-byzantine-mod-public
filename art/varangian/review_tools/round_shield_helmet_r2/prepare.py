"""Adapt selected donor artwork to the Varangian shield's weathered paint."""
import sys

import numpy as np
from PIL import Image

from common import *

sys.path.insert(0,str(VAR/'shield_patterns'))
from make_textures import wood_grain, GOLD

sentinel = ROOT/'art/sentinel'
icons = ROOT/'art/shared_gear/shield_icons'
sources = {
    'petals': icons/'varangian_petals.png',
    'chi_rho': sentinel/'shield_patterns_r11/_source/Red_Chi_Rho_sign.png',
    'crescent': sentinel/'shield_patterns_r12/artwork/crescent_star.png',
    'four_discs': sentinel/'shield_patterns_r12/artwork/four_discs_cross.png',
    'diamond': sentinel/'shield_patterns_r15/artwork/diamond_ring.png',
}
textures = WORK/'textures'
textures.mkdir(exist_ok=False)
tone, roughness = wood_grain()
records = {}


def linear(value):
    return np.where(value <= .04045, value/12.92, ((value+.055)/1.055)**2.4)


for key, file in sources.items():
    image = Image.open(file).convert('RGBA')
    if key == 'chi_rho':
        rgb = np.asarray(image)[:,:,:3]/255.
        # Same green-key extraction and uniform scaling as the approved Sentinel.
        fraction = json.loads((file.parent.parent/'chi_layout.json').read_text())['uv_uniform_scale']
        pixels = np.clip((linear(rgb[:,:,1])-.025)/(.055-.025),0,1)
        source = Image.fromarray(np.rint(255*pixels).astype(np.uint8))
        side = round(1024/fraction)
        pad = (side-1024)//2
        alpha = np.asarray(source.resize((side,side),Image.Resampling.LANCZOS).crop((pad,pad,pad+1024,pad+1024)))/255.
        pigment = GOLD
    else:
        assert image.size == (1024,1024)
        rgba = np.asarray(image,dtype=np.float32)
        alpha = rgba[:,:,3]/255
        pigment = GOLD if key=='petals' else rgba[:,:,:3]
    coverage = alpha*np.clip(.96+tone/250,.87,1)
    fixed = pigment + (.55*tone[:,:,None])
    palette = {**COLORS,'before_red':(141,27,36)} if key=='petals' else COLORS
    files = {}
    for team, rgb in palette.items():
        color = (np.asarray(rgb) + tone[:,:,None])*(1-coverage[:,:,None]) + fixed*coverage[:,:,None]
        path = textures/f'{key}_{team}.png'
        Image.fromarray(np.uint8(np.rint(np.clip(color,0,255)))).save(path)
        files[path.name] = sha(path)
    for suffix, data in [('mask',1-coverage),('roughness',np.clip(roughness-.035*coverage,.69,.91))]:
        path = textures/f'{key}_{suffix}.png'
        value = np.uint8(np.rint(255*data))
        Image.fromarray(value).save(path)
        files[path.name] = sha(path)
        if suffix=='mask':
            assert (value[alpha==0]==255).all() and value[alpha>.99].mean()<24
    records[key] = dict(art=file.relative_to(ROOT).as_posix(),art_sha256=sha(file),
                        files=files,boss=key=='petals')
save('textures.json',dict(variants=records,palette=COLORS,prior_srgb_red=[141,27,36]))
