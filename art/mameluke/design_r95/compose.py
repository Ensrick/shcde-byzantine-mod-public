"""Review all corrected native finishes and matched before/after on dark grey."""
from pathlib import Path
import hashlib, html, json
from PIL import Image, ImageDraw, ImageFont
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text())
R=json.loads((H/'render_receipt.json').read_text())
P=json.loads((H/'proof_receipt.json').read_text())
def sha(p):
    with Path(p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
assert sha(S['scene'])==S['scene_sha256']==R['scene_sha256']==P['scene_sha256']
rows={(r['key'],r['view']):r for r in R['images']}
assert len(rows)==20
for row in list(rows.values())+P['images']:
    assert sha(row['path'])==row['sha256']
    with Image.open(row['path']) as im:im.load();assert im.getbbox()
out=Path(S['scene']).parent/'review_dark';assert not out.exists();out.mkdir()
bg=(75,78,82);fg=(239,240,242)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
outputs=[]
def save(im,name):
    dest=out/name;im.save(dest,quality=96)
    outputs.append(dict(path=str(dest),sha256=sha(dest),pixels=list(im.size)))
def tile(key,view,size=800):
    entry=S['registry'][key]
    tile=Image.new('RGB',(size,size+48),bg)
    im=Image.open(rows[key,view]['path']).convert('RGBA')
    if size!=im.width:im=im.resize((size,size),Image.Resampling.LANCZOS)
    tile.paste(im,(0,48),im)
    ImageDraw.Draw(tile).text((12,10),entry['palette']['label']+' / '+entry['trim']+' trim',
        font=font if size>=700 else small,fill=fg)
    return tile
for view in ['mounted','upper']:
    grid=Image.new('RGB',(1120,3040),bg)
    for n,finish in enumerate(['warm','blue_grey','ruddy','brass','charcoal']):
        pair=Image.new('RGB',(1600,848),bg)
        for c,trim in enumerate(['gold','silver']):
            key=finish+'_'+trim
            pair.paste(tile(key,view),(c*800,0));grid.paste(tile(key,view,560),(c*560,n*608))
        save(pair,finish+'_'+view+'_gold_silver.jpg')
    save(grid,'all_'+view+'_finishes.jpg')
# The extra proof frames use exactly the matched 900px camera; keep this
# independent of the all-ten family gallery, rather than silently replacing it.
extras=[r for r in P['images'] if not r['name'].startswith(('before_','after_'))]
assert len(extras)==3
canvas=Image.new('RGB',(2700,948),bg)
for n,row in enumerate(extras):
    im=Image.open(row['path']).convert('RGBA');assert im.size==(900,900)
    canvas.paste(im,(n*900,48),im)
    entry=S['registry'][row['key']]
    ImageDraw.Draw(canvas).text((n*900+14,10),entry['palette']['label']+' / '+entry['trim'],font=font,fill=fg)
save(canvas,'extra_proof_finishes.jpg')
metadata={key:dict(label=e['palette']['label']+' / '+e['trim'],
    mounted='../native_palettes/'+key+'_mounted.png',upper='../native_palettes/'+key+'_upper.png') for key,e in S['registry'].items()}
options=''.join('<option value="'+key+'">'+html.escape(e['label'])+'</option>' for key,e in metadata.items())
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mameluke R95 — corrected armor color and shield</title><style>
body{margin:0;background:#232529;color:#eff0f2;font:16px system-ui}main{max-width:1700px;margin:auto;padding:20px}
h1{font-size:24px}p{max-width:95ch}a{color:#b6d7ff}select{font:inherit;padding:8px;max-width:100%;background:#36393e;color:#eff0f2;border:1px solid #777c84}
.pictures{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:12px 0}img{width:100%;object-fit:contain;background:#4b4e52}figcaption{padding:8px 0}
details{margin-top:20px}@media(max-width:850px){.pictures{grid-template-columns:1fr}}</style>
<main><h1>Mameluke R95: corrected scale finishes and shield angle</h1>
<p>The scale metal now takes the chosen finish across its metal regions, while retaining the original worn detail and leather. The shield returns to its pre-transfer angle. Accepted R93 head/neck, all anatomy, source texture maps, cloth/team assignments and original actions remain unchanged. Static candidate for author review; not installed.</p>
<label>Finish and trim <select id="appearance">OPTIONS</select></label>
<div class="pictures"><figure><img id="mounted"><figcaption>Complete rider and matching horse</figcaption></figure><figure><img id="upper"><figcaption>Armor, helmet and shield close-up</figcaption></figure></div>
<p><a href="all_mounted_finishes.jpg">All ten complete appearances</a> · <a href="all_upper_finishes.jpg">All ten close-ups</a></p>
<details open><summary>Matched before/after: original on the left, corrected candidate on the right</summary>
<figure><a href="../proof_review/upper_before_after.jpg"><img src="../proof_review/upper_before_after.jpg" alt="Matched close-up before and after"></a></figure>
<p><a href="../proof_review/mounted_before_after.jpg">Complete model</a> · <a href="../proof_review/front_before_after.jpg">Front and shield grip</a> · <a href="../proof_review/side_before_after.jpg">Side and shield grip</a></p></details>
<p>Remaining: author color/shield verdict, motion on the new scale body, full team/coat/loadout and mounted-bow coverage, sprite export and game integration. The retained action bank is not proof of animation readiness.</p></main>
<script>const variants=METADATA;const picker=document.getElementById('appearance');function show(){const row=variants[picker.value];for(const view of ['mounted','upper']){const im=document.getElementById(view);im.src=row[view];im.alt=row.label+' — '+view;}}picker.value='ruddy_gold';picker.addEventListener('change',show);show();</script></html>'''
page=page.replace('OPTIONS',options).replace('METADATA',json.dumps(metadata))
dest=out/'index.html';dest.write_text(page,encoding='utf-8')
outputs.append(dict(path=str(dest),sha256=sha(dest),kind='local native review gallery'))
(H/'media_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,background_rgb=bg,
    method='Original native alpha over dark grey, labels/arrangement/resampling only. No raster tinting or retouching.',
    author_review='pending'),indent=2))
print('Prepared corrected finish pairs, grids and native before/after gallery.')
