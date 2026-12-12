"""Freeze the author's chosen 50mm R10 icon and prepare its installed states."""
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
from PIL import Image
from finish_gui_r1 import finish_body, hover, shadow

HERE = Path(__file__).resolve().parent
REVIEW = HERE/'review/gui_r10'
OUT = HERE/'gui/r10'
BUTTONS = HERE/'_native/gui_r10/approved'
OUT.mkdir(parents=True, exist_ok=True)
BUTTONS.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
render = json.loads((HERE/'gui_r10_render_receipt.json').read_text())
view = next(v for v in render['views'] if v['name']=='normal_50mm')
assert view['lens_mm']==50 and abs(view['horizontal_fov_degrees']-39.59775)<.001
assert view['yaw_degrees']==30 and abs(view['elevation_degrees']-6)<.001
raw = Image.open(REVIEW/'normal_50mm_raw.png').convert('RGBA')
model = finish_body(raw.resize((100,100), Image.Resampling.LANCZOS),
                    midtone_gamma=1, saturation=1, sharp_amount=.65)
normal = shadow(model)
normal.alpha_composite(model)
assert np.array_equal(np.asarray(normal), np.asarray(Image.open(REVIEW/'normal_50mm_normal.png')))
inventory_hover = shadow(model)
inventory_hover.alpha_composite(hover(model))
assert np.array_equal(np.asarray(normal)[:,:,3], np.asarray(inventory_hover)[:,:,3])
images = {'normal':normal, 'hover':inventory_hover,
          'selected':Image.open(REVIEW/'normal_50mm_selected.png').convert('RGBA')}
assets = []
for state, im in images.items():
    file = f'medium_armor_{state}.png'
    path = OUT/file
    im.save(path)
    im.resize((50,50), Image.Resampling.LANCZOS).save(OUT/f'medium_armor_{state}_50.png')
    assert not any(np.array(im.getchannel('A'))[edge].any() for edge in [0,-1])
    assets.append({'path':'assets/'+file, 'source':str(path.relative_to(HERE)).replace('\\','/'),
                   'sha256':sha(path), 'dimensions':[100,100]})
for name in ['medium','heavy']:
    for state in ['normal','hover','selected']:
        source = HERE/('_native/gui_r10/normal_50mm_button_'+state+'.png' if name=='medium'
                       else '_native/gui_r9/heavy_button_'+state+'.png')
        path = BUTTONS/f'{name}_button_{state}.png'
        shutil.copyfile(source,path)
        assert sha(source)==sha(path)
        assets.append({'path':'assets/'+path.name, 'source':str(path.relative_to(HERE)).replace('\\','/'),
                       'review_source':str(source.relative_to(HERE)).replace('\\','/'),
                       'sha256':sha(path), 'dimensions':[114,114]})
    assert sha(BUTTONS/f'{name}_button_normal.png')==sha(BUTTONS/f'{name}_button_hover.png')
scene = HERE/'local_blends/medium_gui_r10_normal_50mm.blend'
(OUT/'manifest.json').write_text(json.dumps({
    'status':'author-approved GUI R10 normal-perspective appearance', 'date':'2026-10-02',
    'author_verdict':"36.9 is good, let's use that and those look good. We'll see it in-game",
    'selection_interpretation':'The selected comparison column is the 50mm normal lens labeled 39.6 degrees; 36.9 is treated as a transposition, not a new render request.',
    'revision':'GUI R10', 'selected_view':'normal_50mm', 'camera':view,
    'source_scene':str(scene.relative_to(HERE)).replace('\\','/'), 'source_scene_sha256':sha(scene),
    'render_receipt_sha256':sha(HERE/'gui_r10_render_receipt.json'),
    'icon_receipt_sha256':sha(HERE/'gui_r10_icon_receipt.json'),
    'scope':'Restored symmetric shoulders, 50mm perspective, 6-degree elevation, 30-degree turn, centered 5% smaller full silhouette. Actual native N017/N018 button backgrounds and reviewed pale selected contour.',
    'production_hover':'Identical to normal, matching native production radio controls',
    'inventory_hover':'Existing inventory convention: model RGB 1.16x + 2, same alpha and unchanged shadow',
    'assets':assets, 'installation_receipt':'runtime/economy/armorer_ui_installed.json',
    'live_game_verdict':'pending'}, indent=2)+'\n')
print('Author-approved R10 50mm assets frozen: 9 package images; original R3 approval retained.')
