"""Arrange original native renders for comparison; do not tint or retouch them."""
from pathlib import Path
import argparse, hashlib, html, json
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--theme', choices=['original', 'dark'], default='original')
args = parser.parse_args()
dark = args.theme == 'dark'
source = json.loads((HERE/'scene_receipt.json').read_text(encoding='utf-8'))
render = json.loads((HERE/'render_receipt.json').read_text(encoding='utf-8'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


assert sha(source['scene']) == source['scene_sha256'] == render['scene_sha256']
rows = {(row['key'], row['view']): row for row in render['images']}
for row in rows.values():
    assert sha(row['path']) == row['sha256']
    with Image.open(row['path']) as image:
        assert image.size == (row['pixels'], row['pixels']) and image.getbbox()
output = Path(source['scene']).parent/('review_dark' if dark else 'review')
assert not output.exists()
output.mkdir()
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 23)
small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)
finishes = ['warm', 'blue_grey', 'ruddy', 'brass', 'charcoal']
labels = ['Warm dark metal', 'Blue-grey', 'Dark ruddy red', 'Muted brass', 'Charcoal']
background = (75, 78, 82) if dark else (235, 231, 220)
foreground = (239, 240, 242) if dark else (25, 25, 25)
secondary = (205, 208, 212) if dark else (55, 55, 55)
outputs = []


def tile(key, view, size):
    row = rows[key, view]
    result = Image.new('RGB', (size, size+48), background)
    image = Image.open(row['path']).convert('RGBA')
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    result.paste(image, (0, 48), image)
    label = source['registry'][key]['palette']['label'] + ' / ' + source['registry'][key]['trim'] + ' trim'
    ImageDraw.Draw(result).text((12, 11), label, font=font if size >= 700 else small, fill=foreground)
    return result


def save(image, name):
    path = output/name
    image.save(path, quality=95)
    outputs.append(dict(path=str(path), sha256=sha(path), pixels=list(image.size)))


for view in ['mounted', 'upper']:
    grid = Image.new('RGB', (1120, 5*608), background)
    for number, finish in enumerate(finishes):
        pair = Image.new('RGB', (1600, 848), background)
        for column, trim in enumerate(['gold', 'silver']):
            key = finish + '_' + trim
            pair.paste(tile(key, view, 800), (column*800, 0))
            grid.paste(tile(key, view, 560), (column*560, number*608))
        save(pair, finish + '_' + view + '_gold_silver.jpg')
    save(grid, 'all_' + view + '_finishes.jpg')

minis = {}
for finish in finishes:
    for trim in ['gold','silver']:
        key = finish+'_'+trim
        image = Image.open(rows[key,'native_density']['path']).convert('RGBA')
        bounds = image.getbbox()
        minis[key] = image.crop((max(0,bounds[0]-6),max(0,bounds[1]-6),min(image.width,bounds[2]+6),min(image.height,bounds[3]+6)))
mini_width = max(700,max(image.width*4+24 for image in minis.values()))
mini_height = max(820,max(90+image.height*5 for image in minis.values()))
mini_grid = Image.new('RGB', (mini_width*2, 5*mini_height), background)
for number, finish in enumerate(finishes):
    for column, trim in enumerate(['gold', 'silver']):
        key = finish + '_' + trim
        image = minis[key]
        enlarged = image.resize((image.width*4,image.height*4), Image.Resampling.NEAREST)
        tile_image = Image.new('RGB', (mini_width,mini_height), background)
        drawer = ImageDraw.Draw(tile_image)
        drawer.text((12,10), source['registry'][key]['palette']['label']+' / '+trim, font=font, fill=foreground)
        drawer.text((12,42),'1x native pixel density; 4x nearest-neighbor below',font=small,fill=secondary)
        tile_image.paste(image, (12,72),image)
        assert enlarged.width <= mini_width-24 and 78+image.height+enlarged.height <= mini_height
        tile_image.paste(enlarged,(12,78+image.height),enlarged)
        mini_grid.paste(tile_image,(column*mini_width,number*mini_height))
save(mini_grid,'native_density_1x_4x.jpg')

# Local review browser: original full-resolution PNGs, finish/trim selector,
# containing frames so nothing is cropped. No server or desktop is launched.
metadata = {key: {
    'label': source['registry'][key]['palette']['label'] + ' / ' + source['registry'][key]['trim'],
    'mounted': '../native_palettes/' + key + '_mounted.png',
    'upper': '../native_palettes/' + key + '_upper.png',
} for key in source['registry']}
options = ''.join('<option value="' + key + '">' + html.escape(row['label']) + '</option>' for key, row in metadata.items())
document = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mameluke scale armor: color and trim review</title>
<style>body{margin:0;background:#eae6dc;color:#24211e;font:16px system-ui}main{max-width:1500px;margin:auto;padding:20px}h1{font-size:24px}select{font:inherit;padding:8px;max-width:100%}.pictures{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:12px 0}img{width:100%;object-fit:contain;background:#d8d4c8}figcaption{padding:8px 0}p{max-width:80ch}a{color:#294667}@media(max-width:800px){.pictures{grid-template-columns:1fr}}</style>
<main><h1>Mameluke scale armor: color and trim</h1><p>Accepted R93 head/neck fit. Original worn metal maps and cloth colors retained. Static color review; motion, other teams/coats/loadouts and game integration remain pending.</p>
<label>Appearance <select id="appearance">OPTIONS</select></label>
<div class="pictures"><figure><img id="mounted"><figcaption>Complete rider and matching horse</figcaption></figure><figure><img id="upper"><figcaption>Helmet, shield and scale armor close-up</figcaption></figure></div>
<p><a href="all_mounted_finishes.jpg">All ten complete appearances</a> · <a href="all_upper_finishes.jpg">All ten close-ups</a> · <a href="native_density_1x_4x.jpg">Native pixel-density color checks (1x/4x)</a></p>
<p>Ruddy outfit opposite-view checks: <a href="../native_palettes/ruddy_gold_front.png">gold front</a> · <a href="../native_palettes/ruddy_gold_side.png">gold side</a> · <a href="../native_palettes/ruddy_gold_back.png">gold back</a> · <a href="../native_palettes/ruddy_silver_front.png">silver front</a> · <a href="../native_palettes/ruddy_silver_side.png">silver side</a> · <a href="../native_palettes/ruddy_silver_back.png">silver back</a></p></main>
<script>const variants=METADATA;const picker=document.querySelector('#appearance');function show(){const row=variants[picker.value];for(const name of ['mounted','upper']){const image=document.getElementById(name);image.src=row[name];image.alt=row.label+' — '+name;}}picker.value='ruddy_gold';picker.addEventListener('change',show);show();</script>'''
document = document.replace('OPTIONS', options).replace('METADATA', json.dumps(metadata))
if dark:
    document = document.replace('#eae6dc', '#232529').replace('#24211e', '#eff0f2')
    document = document.replace('#d8d4c8', '#4b4e52').replace('#294667', '#b6d7ff')
    document = document.replace('</style>', 'select{background:#36393e;color:#eff0f2;border:1px solid #777c84}option{background:#36393e}</style>')
page = output/'index.html'
page.write_text(document, encoding='utf-8')
outputs.append(dict(path=str(page), sha256=sha(page), kind='local native review gallery'))
(HERE/('media_dark_receipt.json' if dark else 'media_receipt.json')).write_text(json.dumps(dict(scene_sha256=source['scene_sha256'], outputs=outputs,
    theme=args.theme, background_rgb=background,
    method='Original native alpha images over neutral background; labels, arrangement and size resampling only. No image tinting or retouching.', author_review='pending'), indent=2), encoding='utf-8')
print('Prepared', len(outputs), 'static comparison/gallery files.')
