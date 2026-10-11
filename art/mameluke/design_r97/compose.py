"""Dark alpha-composite native review, with exact R96 before frames."""
from pathlib import Path
import json,hashlib,html,shutil
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text())
name='render_receipt.json' if (H/'render_receipt.json').exists() else 'prototype_receipt.json'
R=json.loads((H/name).read_text());B=json.loads((H.parent/'design_r96/render_receipt.json').read_text())
assert R['scene_sha256']==S['scene_sha256'];assert B['scene_sha256']==S['source_sha256']
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);bg=(75,78,82);fg=(240,241,243)
root=Path(S['scene']).parent
out=root/('review_dark' if name=='render_receipt.json' else 'prototype_dark');out.mkdir(exist_ok=False)
outputs=[]
def save(im,name):
    p=out/name;im.save(p,quality=96);outputs.append(dict(path=str(p),sha256=sha(p),pixels=list(im.size)))
def tile(path,label):
    im=Image.open(path).convert('RGBA');t=Image.new('RGB',(im.width,im.height+48),bg);t.paste(im,(0,48),im)
    ImageDraw.Draw(t).text((12,10),label,font=font,fill=fg);return t
for a in R['images']:
    assert sha(a['path'])==a['sha256']
    b=next(r for r in B['images'] if r['kind']=='scale' and r['key']==a['key'] and r['view']==a['view'])
    assert sha(b['path'])==b['sha256']
    # Before is copied without modification; every source remains intact.
    before=root/'before'/Path(a['path']).name;before.parent.mkdir(exist_ok=True)
    if not before.exists():shutil.copy2(b['path'],before)
    assert sha(before)==b['sha256']
    left=tile(before,'Before / '+a['key'].replace('_',' '));right=tile(a['path'],'Leather belts + gold rim / '+a['key'].replace('_',' '))
    canvas=Image.new('RGB',(left.width+right.width,left.height),bg);canvas.paste(left,(0,0));canvas.paste(right,(left.width,0))
    save(canvas,a['key']+'_'+a['view']+'_before_after.jpg')
    if a['view']=='native_density':
        im=Image.open(a['path']).convert('RGBA');im=im.crop(im.getbbox());up=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST)
        canvas=Image.new('RGB',(max(720,im.width+up.width+48),max(384,up.height+90)),bg)
        canvas.paste(im,(16,70),im);canvas.paste(up,(im.width+36,70),up)
        ImageDraw.Draw(canvas).text((12,10),a['key'].replace('_',' ')+' / 1x and 4x game density',font=font,fill=fg)
        save(canvas,a['key']+'_density.jpg')
    outputs.append(dict(path=str(before),sha256=b['sha256'],kind='exact prior R96 native frame'))
keys=[k for k in S['registry'] if any(r['key']==k and r['view']=='upper' for r in R['images'])]
options=''.join('<option value="'+k+'">'+html.escape(k.replace('_',' '))+'</option>' for k in keys)
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mameluke R97 — leather belts and gold-rim chest</title><style>body{margin:0;background:#232529;color:#eff0f2;font:16px system-ui}main{max-width:1480px;margin:auto;padding:20px}h1{font-size:24px}select{font:inherit;padding:8px;background:#36393e;color:white}img{display:block;width:100%;background:#4b4e52}a{color:#b6d7ff}p{max-width:100ch}</style><main>
<h1>Leather belts and armor-colored chest centerpiece</h1><p>Left: preserved R96. Right: new R97 native material correction. Belts retain the original engraved brown leather; the chest center follows the armor finish, with a gold rim in every variant. Other gold/silver trim is unchanged.</p>
<label>Armor finish <select id="variant">OPTIONS</select></label><img id="pair">
<p>Same saved geometry, poses, frame, camera and production lighting. Original relief texture preserved. Pending your review; no game install.</p>
<p><a href="ruddy_gold_front_before_after.jpg">Front</a> · <a href="ruddy_gold_side_before_after.jpg">Side</a> · <a href="ruddy_gold_back_before_after.jpg">Back</a> · <a href="ruddy_gold_mounted_before_after.jpg">Full mounted model</a> · <a href="ruddy_gold_density.jpg">Game density</a></p></main>
<script>const p=document.getElementById('variant'),i=document.getElementById('pair');function show(){i.src=p.value+'_upper_before_after.jpg';i.alt=p.value+' native before/after'}p.value='ruddy_gold';p.addEventListener('change',show);show();</script></html>'''
p=out/'index.html';p.write_text(page.replace('OPTIONS',options),encoding='utf-8');outputs.append(dict(path=str(p),sha256=sha(p)))
dest=H/('media_receipt.json' if name=='render_receipt.json' else 'prototype_media_receipt.json');assert not dest.exists()
dest.write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],outputs=outputs,background_rgb=bg,
    method='Native alpha compositing and labels only; no recolor or painted sprites.',author_review='pending'),indent=2))
print('Native before/after dark review written:',out)
