"""Read-only extraction of the remaining native production-button references."""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'ranger-sprite-prototype/.deps'))
import UnityPy
from PIL import Image, ImageDraw

GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
ASSET = GAME / 'Stronghold Crusader Definitive Edition_Data/globalgamemanagers.assets'
XAML = GAME / 'BepInEx/plugins/000shcdese/Override/Assets/GUI/Sprites/UI-MasterAtlas.xaml'
OUT = HERE / '_native/gui_r9'
OUT.mkdir(parents=True, exist_ok=True)
rects = {
    n.attrib['{http://schemas.microsoft.com/winfx/2006/xaml}Key']:
    tuple(map(int, n.attrib['SourceRect'].split(',')))
    for n in ET.parse(XAML).getroot() if 'SourceRect' in n.attrib
}
env = UnityPy.load(str(ASSET))
atlas = next(o.read().image.convert('RGBA') for o in env.objects
             if o.type.name == 'Texture2D' and o.peek_name() == 'UI-MasterAtlas')
sheet = Image.new('RGBA', (520, 285), (61, 57, 52, 255))
draw = ImageDraw.Draw(sheet)
records = []
for j, index in enumerate([17, 18]):
    key = f'UI-Buttons N{index:03}'
    x, y, w, h = rects[key]
    im = atlas.crop((x, y, x+w, y+h))
    path = OUT / f'UI-Buttons_N{index:03}.png'
    im.save(path)
    sheet.alpha_composite(im.resize((228, 228), Image.Resampling.NEAREST), (j*260+12, 40))
    draw.text((j*260+12, 10), key, fill='white')
    records.append({'key': key, 'rect': [x, y, w, h], 'file': path.name,
                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
sheet.save(OUT / 'extra_native_buttons.png')
(OUT / 'native_extra_receipt.json').write_text(json.dumps({
    'asset': str(ASSET), 'asset_sha256': hashlib.sha256(ASSET.read_bytes()).hexdigest(),
    'xaml': str(XAML), 'xaml_sha256': hashlib.sha256(XAML.read_bytes()).hexdigest(),
    'sprites': records, 'installed': False}, indent=2))
print('Extracted native N017/N018 references; game files unchanged.')
