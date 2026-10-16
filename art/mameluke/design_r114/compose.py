from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;T=json.loads((H/'TASK.json').read_text());O=Path(T['output']);V=O/'review';assert not V.exists();V.mkdir();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def picture(path,size):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(35,40,48,255));bg.alpha_composite(im);return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
images=[];natives=[]
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        r=json.loads((H/(style+'_'+mode+'_selected_render.json')).read_text());assert len(r['images'])==889 and r['readback_aims']==7;images+=r['images'];natives.append(r['native'])
assert len(images)==3556 and all(sha(r['path'])==r['sha256'] for r in images)
entries=[];sheets=[]
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        for aim in range(1,8):
            subset=[r for r in images if r['style']==style and r['mode']==mode and r['aim']==aim];entry={'style':style,'mode':mode,'aim':aim,'name':T['aims'][str(aim)] if isinstance(T['aims'],dict) else T['aims'][aim],'clips':{},'proofs':[]}
            for weapon,view in [('lance','quarter'),('lance','back'),('saber','quarter')]:
                rows=sorted([r for r in subset if r['kind']=='loop' and r['weapon']==weapon and r['view']==view],key=lambda r:r['index']);assert [r['index'] for r in rows]==list(range(0,120,3));name=f'{style}_{mode}_{aim}_{weapon}_{view}';panels=[];sheet=Image.new('RGB',(224*8,248*5),(20,24,30));d=ImageDraw.Draw(sheet)
                for j,row in enumerate(rows):
                    panel=Image.new('RGB',(448,480),(35,40,48));panel.paste(picture(row['path'],(448,448)),(0,24));pd=ImageDraw.Draw(panel);pd.text((8,3),f'{style.title()} / {mode} / {entry["name"].replace("_"," ")}',font=font,fill='white');pd.text((8,458),f'{row["index"]/30:.1f}s / 4.0s',font=font,fill='white');panels.append(panel);x=j%8*224;y=j//8*248;sheet.paste(picture(row['path'],(224,224)),(x,y));d.text((x+5,y+225),f'{j:02} / {row["index"]/30:.1f}s',font=font,fill='white')
                gif=V/(name+'.gif');panels[0].save(gif,save_all=True,append_images=panels[1:],duration=100,loop=0,optimize=False,disposal=2)
                with Image.open(gif) as im:
                    assert im.n_frames==40;duration=0
                    for j in range(40):im.seek(j);im.convert('RGB').load();duration+=im.info['duration']
                assert duration==4000;timeline=V/(name+'_timeline.jpg');sheet.save(timeline,quality=94);sheets.append(str(timeline));entry['clips'][weapon+'_'+view]={'file':gif.name,'sha256':sha(gif),'timeline':timeline.name,'frames':40,'duration_ms':duration,'pngs':[Path(r['path']).relative_to(O).as_posix() for r in rows]}
            proof=[r for r in subset if r['kind']=='proof'];assert len(proof)==7;sheet=Image.new('RGB',(320*4,352*2),(20,24,30));d=ImageDraw.Draw(sheet)
            for j,row in enumerate(proof):
                name=f'{style}_{mode}_{aim}_{row["weapon"]}_{row["view"]}_proof.jpg';file=V/name;picture(row['path'],(640,640)).save(file,quality=95);entry['proofs'].append({'view':row['view'],'weapon':row['weapon'],'file':name,'sha256':sha(file)});x=j%4*320;y=j//4*352;sheet.paste(picture(row['path'],(320,320)),(x,y));d.text((x+6,y+324),row['weapon']+' / '+row['view'],font=font,fill='white')
            path=V/(f'{style}_{mode}_{aim}_angles.jpg');sheet.save(path,quality=94);entry['proof_sheet']=path.name
            # One chronological sheet contains all three complete rendered
            # streams, so the reviewer can inspect every phase without opening
            # three duplicate timelines separately. Detailed angle proofs stay
            # separate and all448px frames/GIFs remain available.
            combined=Image.new('RGB',(1920,1840),(20,24,30));d=ImageDraw.Draw(combined)
            for j in range(40):
                x=j%4*480;y=j//4*184
                for k,key in enumerate(['lance_quarter','lance_back','saber_quarter']):combined.paste(picture(O/entry['clips'][key]['pngs'][j],(160,160)),(x+k*160,y))
                d.text((x+4,y+163),f'{j:02} / {j/10:.1f}s | lance front / rear / saber',font=font,fill='white')
            timeline=V/(f'{style}_{mode}_{aim}_complete_timeline.jpg');combined.save(timeline,quality=95);entry['complete_timeline']=timeline.name;sheets.extend([str(timeline),str(path)]);entries.append(entry)
page=r'''<!doctype html><html><head><meta charset="utf-8"><title>Mameluke · all shooting directions</title><style>body{background:#171b23;color:#e8ecf2;font:16px system-ui;margin:0}main{max-width:1400px;margin:auto;padding:24px}p{max-width:1100px;line-height:1.5;color:#c4cdd8}select,button{background:#303a49;color:white;border:1px solid #7c8798;padding:9px;margin:8px 15px 12px 5px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}article{background:#232a35;padding:14px;border-radius:8px}article img{width:100%;max-height:650px;object-fit:contain}a{color:#bcd7ff;display:inline-block;margin:7px 12px 7px 0}.aims{display:flex;gap:10px;flex-wrap:wrap}.aims button{margin:4px;padding:6px;max-width:150px}.aims img{width:120px;display:block}.selected{outline:2px solid #c3a471}.note{border-left:3px solid #b79048;padding-left:14px}@media(max-width:750px){.grid{grid-template-columns:1fr}}</style></head><body><main><h1>Mameluke · seven additional shooting directions</h1><p>Standing and riding, with scale mail and lamellar. The horse keeps its facing while the rider turns to aim. The lance loadout carries its lance on the back; the saber loadout has no back lance.</p><p class="note">Complete four-second draw, shot and recovery loops at original speed. These are native 3D previews sampled at 10fps from the 30fps source. Forward shooting remains in the accepted R113 review. Sprite export and game integration have not been done.</p><label>Armor <select id="style"><option value="scale">Scale mail</option><option value="lamellar">Lamellar</option></select></label><label>Movement <select id="mode"><option value="stationary">Standing</option><option value="riding">Riding</option></select></label><label>Loadout <select id="weapon"><option value="lance">Lance carried on back</option><option value="saber">Saber — no back lance</option></select></label><label>Aiming <select id="aim"></select></label><div id="aims" class="aims"></div><div id="grid" class="grid"></div><div id="proofs"></div><p><a href="FORWARD" target="_blank">Accepted forward shooting</a> · Author review pending for these seven directions.</p></main><script>const data=ENTRIES;const q=s=>document.querySelector(s);const pretty=s=>s.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());q('#aim').innerHTML=data.slice(0,7).map(e=>`<option value="${e.aim}">${pretty(e.name)}</option>`).join('');function show(){const e=data.find(x=>x.style===q('#style').value&&x.mode===q('#mode').value&&x.aim===+q('#aim').value);const weapon=q('#weapon').value;const left=e.clips[weapon+'_quarter'];const back=e.clips.lance_back;const still=e.proofs.find(p=>p.weapon==='saber'&&p.view==='back');q('#grid').innerHTML=`<article><h2>${pretty(e.name)} · front quarter</h2><img src="${left.file}"><a target="_blank" href="${left.timeline}">Complete timeline</a></article><article><h2>${weapon==='lance'?'Rear · lance support':'Rear · saber loadout'}</h2><img src="${weapon==='lance'?back.file:still.file}">${weapon==='lance'?`<a target="_blank" href="${back.timeline}">Complete timeline</a>`:'<p>Full-draw view; same shooting action, back lance and supports hidden.</p>'}</article>`;q('#proofs').innerHTML=`<p><a target="_blank" href="${e.proof_sheet}">Six viewing angles and loadout comparison</a>${e.proofs.map(p=>`<a target="_blank" href="${p.file}">${p.weapon} / ${p.view}</a>`).join('')}</p>`;q('#aims').innerHTML=data.filter(x=>x.style===e.style&&x.mode===e.mode).map(x=>`<button class="${x.aim===e.aim?'selected':''}" data-aim="${x.aim}"><img loading="lazy" src="${x.proofs.find(p=>p.view==='quarter'&&p.weapon===weapon)?.file||x.proofs[0].file}">${pretty(x.name)}</button>`).join('');q('#aims').querySelectorAll('button').forEach(b=>b.onclick=()=>{q('#aim').value=b.dataset.aim;show()})}document.querySelectorAll('select').forEach(s=>s.onchange=show);show();</script></body></html>'''.replace('ENTRIES',json.dumps(entries)).replace('FORWARD',(O.parent/'design_r113/fitted/review/index.html').as_uri())
# Keep the original per-view timelines available to the author; the combined
# chronology sheets cover the exact same native PNGs for self-review.
sheets=[str(V/e[k]) for e in entries for k in ['complete_timeline','proof_sheet']]
page=page.replace('\x08','\\b')
old_thumb='''${x.proofs.find(p=>p.view==='quarter'&&p.weapon===weapon)?.file||x.proofs[0].file}'''
new_thumb='''../${x.clips[weapon+'_quarter'].pngs[18]}'''
assert page.count(old_thumb)==1;page=page.replace(old_thumb,new_thumb)
(V/'index.html').write_text(page,encoding='utf8');receipt={'review':str(V/'index.html'),'native_images':len(images),'complete_loops':84,'duration_seconds':4,'preview_fps':10,'relative_aims':7,'source_fps':30,'entries':entries,'native_banks':natives,'self_review_sheets':sheets,'author_review':'pending','installed':False};(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['review'])
