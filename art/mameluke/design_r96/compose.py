"""Readable dark review of unretouched native lamellar/scale render pairs."""
from pathlib import Path
import hashlib,json,html
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt_v2.json').read_text())
receipt=H/'render_receipt.json' if (H/'render_receipt.json').exists() else H/'prototype_receipt.json'
R=json.loads(receipt.read_text());assert R['scene_sha256']==S['scene_sha256']
rows={(r['kind'],r['key'],r['view']):r for r in R['images']}
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
bg=(75,78,82);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);fg=(239,240,242)
root=Path(S['scene']).parent
out=root/('review_dark' if receipt.name=='render_receipt.json' else 'prototype_dark')
assert not out.exists();out.mkdir();outputs=[]
for r in R['images']:
    assert sha(r['path'])==r['sha256']
    with Image.open(r['path']) as im:im.load();assert im.getbbox()
def save(im,name):
    path=out/name;im.save(path,quality=96);outputs.append(dict(path=str(path),sha256=sha(path),pixels=list(im.size)))
def tile(row,label):
    im=Image.open(row['path']).convert('RGBA');a=Image.new('RGB',(im.width,im.height+48),bg)
    a.paste(im,(0,48),im);ImageDraw.Draw(a).text((12,10),label,font=font,fill=fg);return a
for key in S['registry']:
    for view in ['upper','mounted']:
        if ('lamellar',key,view) not in rows or ('scale',key,view) not in rows:continue
        canvas=Image.new('RGB',(1440,768),bg)
        for x,kind in enumerate(['lamellar','scale']):canvas.paste(tile(rows[kind,key,view],kind.title()+' / '+key.replace('_',' ')),(720*x,0))
        save(canvas,key+'_'+view+'_actual_reference.jpg')
    if ('scale',key,'native_density') in rows:
        im=Image.open(rows['scale',key,'native_density']['path']).convert('RGBA');crop=im.crop(im.getbbox())
        canvas=Image.new('RGB',(max(720,crop.width*5+48),max(384,crop.height*4+90)),bg)
        canvas.paste(crop,(16,70),crop);up=crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST)
        canvas.paste(up,(crop.width+40,70),up);ImageDraw.Draw(canvas).text((12,10),key.replace('_',' ')+' / game density, 1x and 4x',font=font,fill=fg)
        save(canvas,key+'_native_density.jpg')
for finish in ['warm','blue_grey','ruddy','brass','charcoal']:
    for view in ['upper','mounted']:
        keys=[finish+'_gold',finish+'_silver']
        if not all(('scale',key,view) in rows for key in keys):continue
        canvas=Image.new('RGB',(1440,768),bg)
        for x,key in enumerate(keys):canvas.paste(tile(rows['scale',key,view],key.replace('_',' ')),(720*x,0))
        save(canvas,finish+'_'+view+'_gold_silver.jpg')
for view in ['front','side','back']:
    k=('scale','ruddy_gold',view)
    if k in rows:save(tile(rows[k],'Scale / '+view),view+'.jpg')
meta={}
for key,e in S['registry'].items():
    if ('scale',key,'upper') not in rows:continue
    meta[key]=dict(label=e['palette']['label']+' / '+e['trim']+' trim',
        lamellar='../matched_native_v5/lamellar_'+key+'_upper.png',scale='../matched_native_v5/scale_'+key+'_upper.png',
        mounted='../matched_native_v5/scale_'+key+'_mounted.png',density=key+'_native_density.jpg')
options=''.join('<option value="'+k+'">'+html.escape(v['label'])+'</option>' for k,v in meta.items())
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mameluke R96 — actual lamellar finishes on scale</title><style>
body{margin:0;background:#232529;color:#eff0f2;font:16px system-ui}main{max-width:1600px;margin:auto;padding:20px}
h1{font-size:24px}p{max-width:100ch}select{font:inherit;padding:8px;background:#36393e;color:#eff0f2;border:1px solid #777c84}a{color:#b6d7ff}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:10px 0}img{display:block;width:100%;background:#4b4e52;object-fit:contain}figcaption{padding:8px}
@media(max-width:800px){.pair{grid-template-columns:1fr}}</style><main>
<h1>Mameluke R96 — lamellar reference and scale candidate</h1>
<p>The left image is the actual saved lamellar variant. The right is the accepted fitted scale body with its matching finish and trim. Both are rendered at the same frame, resolution, camera and lighting. Their original body shapes and poses differ; scale anatomy has not been edited in this pass.</p>
<label>Armor and trim <select id="variant">OPTIONS</select></label>
<div class="pair"><figure><img id="lamellar"><figcaption>Actual lamellar reference</figcaption></figure><figure><img id="scale"><figcaption>Scale material candidate</figcaption></figure></div>
<div class="pair"><figure><img id="mounted"><figcaption>Full scale rider and matching horse</figcaption></figure><figure><img id="density"><figcaption>Game pixel density, 1x and 4x</figcaption></figure></div>
<p><a href="front.jpg">Front</a> · <a href="side.jpg">Side</a> · <a href="back.jpg">Back</a></p>
<p>Original scale maps and relief retained. Accepted head/neck, model, shield angle, grips, cloth/team assignments and original actions unchanged. Static art candidate, pending author review. No sprite export or game installation.</p></main>
<script>const data=METADATA;const picker=document.getElementById('variant');function show(){const r=data[picker.value];for(const k of ['lamellar','scale','mounted','density']){const im=document.getElementById(k);im.src=r[k];im.alt=r.label+' / '+k;}}picker.value='ruddy_gold';picker.addEventListener('change',show);show();</script></html>'''
path=out/'index.html';path.write_text(page.replace('OPTIONS',options).replace('METADATA',json.dumps(meta)),encoding='utf-8')
outputs.append(dict(path=str(path),sha256=sha(path),kind='local native review gallery'))
name='media_receipt.json' if receipt.name=='render_receipt.json' else 'prototype_media_receipt.json'
assert not (H/name).exists();(H/name).write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,
    background_rgb=bg,method='Native alpha compositing on dark grey, labels and 4x nearest only; no color editing.',author_review='pending'),indent=2))
print('R96 dark actual-reference comparison sheets created.')
